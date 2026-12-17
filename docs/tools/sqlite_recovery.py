"""Create a consistent SQLite backup or restore one into a new private directory."""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import re
import shutil
import sqlite3
import tempfile
import time

DATABASE = "pilot.sqlite3"
MANIFEST = "manifest.json"


def inspect_database(connection):
    integrity = connection.execute("PRAGMA integrity_check").fetchall()
    if integrity != [("ok",)]:
        raise ValueError("SQLite integrity check failed")
    if connection.execute("PRAGMA foreign_key_check").fetchone() is not None:
        raise ValueError("SQLite foreign key check failed")
    tables = [row[0] for row in connection.execute(
        "SELECT name FROM sqlite_schema WHERE type='table' ORDER BY name"
    )]
    if not {"django_migrations", "core_grade", "django_admin_log", "auth_user"} <= set(tables):
        raise ValueError("Expected a migrated Gnosis database")
    counts = {}
    for name in tables:
        quoted = '"' + name.replace('"', '""') + '"'
        counts[name] = connection.execute(f"SELECT count(*) FROM {quoted}").fetchone()[0]
    migrations = connection.execute("SELECT app, name FROM django_migrations ORDER BY app, name")
    return {"table_rows": counts, "migrations": [list(row) for row in migrations]}


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def backup(source, destination, revision):
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("Supply the full Git SHA of the application that uses the source")
    source = source.resolve(strict=True)
    if not source.is_file():
        raise ValueError("Source must be a SQLite file")
    destination.mkdir(mode=0o700)  # Exclusive, including dangling symlinks.
    with tempfile.TemporaryDirectory(dir=destination) as tmp:
        image = Path(tmp) / DATABASE
        image.touch(mode=0o600, exist_ok=False)
        deadline = time.monotonic() + 60

        def progress(status, remaining, total):
            if status != sqlite3.SQLITE_DONE and time.monotonic() >= deadline:
                raise TimeoutError("Backup exceeded 60 seconds; retry in a quieter window")

        with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as live:
            with closing(sqlite3.connect(image)) as snapshot:
                live.backup(snapshot, pages=128, progress=progress, sleep=0.05)
                # Publish one standalone file, even when the source is in WAL mode.
                if snapshot.execute("PRAGMA journal_mode=DELETE").fetchone() != ("delete",):
                    raise ValueError("Could not finalize a standalone snapshot")
                inventory = inspect_database(snapshot)
        manifest = {"format": 1, "application_revision": revision, "sqlite": sqlite3.sqlite_version,
                    "sha256": sha256(image), **inventory}
        metadata = Path(tmp) / MANIFEST
        metadata.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        image.rename(destination / DATABASE)
        metadata.rename(destination / MANIFEST)  # Only a complete bundle is restorable.
    return manifest


def restore(bundle, destination):
    metadata = json.loads((bundle / MANIFEST).read_text(encoding="utf-8"))
    if metadata["format"] != 1 or not re.fullmatch(r"[0-9a-f]{40}", metadata["application_revision"]):
        raise ValueError("Unsupported backup manifest")
    source = bundle / DATABASE
    if any(Path(str(source) + suffix).exists() for suffix in ("-wal", "-shm", "-journal")):
        raise ValueError("Expected a closed, standalone backup image")
    destination.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory(dir=destination) as tmp:
        image = Path(tmp) / DATABASE
        image.touch(mode=0o600, exist_ok=False)
        # The input is the finalized backup, never the running application's file.
        shutil.copyfile(source, image)
        if sha256(image) != metadata["sha256"]:
            raise ValueError("Backup SHA-256 mismatch")
        with closing(sqlite3.connect(image.resolve().as_uri() + "?mode=ro", uri=True)) as restored:
            inventory = inspect_database(restored)
        if any(value != metadata[key] for key, value in inventory.items()):
            raise ValueError("Restored migration or table inventory differs from manifest")
        image.rename(destination / DATABASE)
    return metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    save = commands.add_parser("backup")
    save.add_argument("source", type=Path)
    save.add_argument("destination", type=Path, help="new backup directory")
    save.add_argument("--app-revision", required=True)
    load = commands.add_parser("restore")
    load.add_argument("bundle", type=Path)
    load.add_argument("destination", type=Path, help="new restore directory")
    args = parser.parse_args()
    start = time.perf_counter()
    try:
        if args.action == "backup":
            manifest = backup(args.source, args.destination, args.app_revision)
        else:
            manifest = restore(args.bundle, args.destination)
    except (OSError, ValueError, KeyError, sqlite3.Error) as error:
        parser.exit(1, f"{args.action} failed: {error}\n")
    print(f"{args.action} OK in {time.perf_counter() - start:.3f}s; "
          f"revision={manifest['application_revision']} sha256={manifest['sha256']} "
          f"tables={len(manifest['table_rows'])} integrity=ok foreign_key_violations=0")


if __name__ == "__main__":
    main()
