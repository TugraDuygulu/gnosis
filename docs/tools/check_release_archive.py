"""Refuse a release archive that contains a database or an environment file (#56).

The release-artifact workflow runs this on the archive it has just built:

    python docs/tools/check_release_archive.py dist/gnosis-<12-character SHA>.tar.gz

A file name is not proof of what a file holds, so every regular member is opened.
A member is rejected when its first bytes are a SQLite database, WAL or rollback-journal
header, whatever it is called. Members are also rejected by name, without regard to case:
common SQLite extensions with or without a ``-journal``/``-wal``/``-shm`` suffix, any
``-journal``/``-wal``/``-shm`` sidecar, and any path component that starts with ``.env``.
Exit status: 0 for a clean archive, 1 when something is rejected, 2 when the archive
cannot be read.
"""

import argparse
import re
import sys
import tarfile

SQLITE_HEADER = b"SQLite format 3\x00"
WAL_HEADERS = (b"\x37\x7f\x06\x82", b"\x37\x7f\x06\x83")
JOURNAL_HEADER = bytes.fromhex("d9d505f920a163d7")
DATABASE_NAME = re.compile(
    r"\.(sqlite3?|db3?|s3db|sl3|sdb)(-journal|-wal|-shm)?$|-(journal|wal|shm)$",
    re.IGNORECASE,
)
ENVIRONMENT_NAME = re.compile(r"^\.env", re.IGNORECASE)


def content_reason(head):
    if head.startswith(SQLITE_HEADER):
        return "SQLite database header"
    if head[:4] in WAL_HEADERS:
        return "SQLite WAL header"
    if head.startswith(JOURNAL_HEADER):
        return "SQLite rollback-journal header"
    return None


def name_reason(path):
    if any(ENVIRONMENT_NAME.match(part) for part in path.split("/")):
        return "environment file name"
    if DATABASE_NAME.search(path.rsplit("/", 1)[-1]):
        return "database file name"
    return None


def problems(archive):
    """Return the rejected members as (path, reasons) and the number of regular files."""
    found = []
    regular = 0
    with tarfile.open(archive, "r:*") as tar:
        for member in tar:
            reasons = []
            reason = name_reason(member.name)
            if reason:
                reasons.append(reason)
            if member.isfile():
                regular += 1
                with tar.extractfile(member) as stream:
                    reason = content_reason(stream.read(len(SQLITE_HEADER)))
                if reason:
                    reasons.append(reason)
            if reasons:
                found.append((member.name, reasons))
    return found, regular


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("archive")
    args = parser.parse_args(argv)
    try:
        found, regular = problems(args.archive)
    except (OSError, tarfile.TarError) as error:
        print(f"cannot read {args.archive}: {error}", file=sys.stderr)
        return 2
    for name, reasons in found:
        print(f"rejected {name}: {', '.join(reasons)}", file=sys.stderr)
    if found:
        print(f"{len(found)} database or environment file(s) in {args.archive}", file=sys.stderr)
        return 1
    print(f"checked {regular} regular files: no database or environment files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
