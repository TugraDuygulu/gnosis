"""Checks for the release-archive guard used by the release-artifact workflow (#56)."""

import io
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

from django.test import SimpleTestCase

ROOT = Path(__file__).resolve().parents[1]
CHECK = ROOT / "docs" / "tools" / "check_release_archive.py"
PREFIX = "gnosis-000000000000/"


def sqlite_files(directory):
    """Return a real database, its WAL and a rollback journal, each as bytes."""
    path = Path(directory) / "pilot.sqlite3"
    wal = sqlite3.connect(path)
    wal.execute("PRAGMA journal_mode=WAL")
    wal.execute("PRAGMA wal_autocheckpoint=0")
    wal.execute("CREATE TABLE grade (score INTEGER)")
    wal.execute("INSERT INTO grade VALUES (35)")
    wal.commit()
    wal_bytes = Path(f"{path}-wal").read_bytes()
    database = path.read_bytes()
    wal.close()

    # A hot journal: a transaction too large for a one-page cache spills to disk,
    # and the journal keeps its header until the transaction ends.
    rollback = Path(directory) / "rollback.sqlite3"
    connection = sqlite3.connect(rollback)
    connection.execute("CREATE TABLE grade (note BLOB)")
    connection.commit()
    connection.execute("PRAGMA cache_size=1")
    connection.execute("BEGIN")
    connection.executemany("INSERT INTO grade VALUES (?)", [(b"x" * 3000,)] * 200)
    journal = Path(f"{rollback}-journal").read_bytes()
    connection.rollback()
    connection.close()
    return database, wal_bytes, journal


class ReleaseArchiveGuardTests(SimpleTestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.database, self.wal, self.journal = sqlite_files(self.directory.name)

    def archive(self, members):
        path = Path(self.directory.name) / "release.tar.gz"
        with tarfile.open(path, "w:gz") as tar:
            for name, data in members.items():
                info = tarfile.TarInfo(PREFIX + name)
                info.size = len(data)
                tar.addfile(info, io.BytesIO(data))
        return path

    def check(self, members):
        return subprocess.run(
            [sys.executable, str(CHECK), str(self.archive(members))],
            capture_output=True, text=True, timeout=60,
        )

    def test_accepts_source_files_that_only_mention_sqlite(self):
        result = self.check({
            "manage.py": b"#!/usr/bin/env python\n",
            "docs/sqlite_recovery.md": b"SQLite format 3 is described here.\n",
            "docs/tools/sqlite_inventory.py": b"import sqlite3\n",
            "docs/environment.md": b"Settings come from the environment.\n",
            "core/static/core/app.css": b"",
        })
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("checked 5 regular files", result.stdout)

    def test_rejects_a_database_whatever_its_name(self):
        for name in ("db.sqlite3", "pilot.sqlite", "test.SQLITE3", "data/fixture.DB",
                     "docs/notes.txt", "core/static/core/logo.png"):
            with self.subTest(name=name):
                result = self.check({"manage.py": b"", name: self.database})
                self.assertEqual(result.returncode, 1)
                self.assertIn(f"rejected {PREFIX}{name}", result.stderr)

    def test_rejects_renamed_wal_and_journal_files_by_header(self):
        self.assertTrue(self.wal and self.journal)
        for name, data, reason in (("cache.bin", self.wal, "WAL header"),
                                   ("state.dat", self.journal, "rollback-journal header")):
            with self.subTest(name=name):
                result = self.check({name: data})
                self.assertEqual(result.returncode, 1)
                self.assertIn(reason, result.stderr)

    def test_rejects_database_and_sidecar_names_without_content(self):
        for name in ("db.sqlite3-journal", "pilot.SQLITE-WAL", "x.db3", "y.s3db",
                     "anything-shm", "local.sl3"):
            with self.subTest(name=name):
                result = self.check({name: b""})
                self.assertEqual(result.returncode, 1)
                self.assertIn("database file name", result.stderr)

    def test_rejects_environment_files_in_any_directory_and_case(self):
        for name in (".env", "config/.env.local", ".ENV", "deploy/.envrc"):
            with self.subTest(name=name):
                result = self.check({name: b"SECRET_KEY=fictional\n"})
                self.assertEqual(result.returncode, 1)
                self.assertIn("environment file name", result.stderr)

    def test_reports_every_rejected_member(self):
        result = self.check({".env": b"", "pilot.sqlite": self.database, "README.md": b"#"})
        self.assertEqual(result.returncode, 1)
        self.assertIn("2 database or environment file(s)", result.stderr)

    def test_unreadable_archive_is_an_error(self):
        broken = Path(self.directory.name) / "broken.tar.gz"
        broken.write_bytes(b"not an archive")
        result = subprocess.run([sys.executable, str(CHECK), str(broken)],
                                capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 2)
        self.assertIn("cannot read", result.stderr)
