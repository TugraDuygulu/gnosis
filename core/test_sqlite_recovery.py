"""Operator-level backup/restore regressions on fresh file-backed SQLite databases."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase

from docs.tools.sqlite_recovery import DATABASE, MANIFEST, backup, restore


REVISION = "a" * 40
ROOT = Path(__file__).resolve().parents[1]


class RecoveryTests(TestCase):
    def setUp(self):
        holder = TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.root = Path(holder.name)
        self.source = self.root / "live.sqlite3"
        self.bundle = self.root / "backup"
        self.target = self.root / "restored"

    def fixture(self, *args):
        return subprocess.run(
            [sys.executable, "-m", "docs.tools.recovery_fixture", *map(str, args)],
            cwd=ROOT, check=True, capture_output=True, text=True,
        ).stdout

    def test_django_round_trip_checks_fixture_roles_history_and_outcomes(self):
        source = self.root / "fictional"
        self.fixture("seed", source)
        expected = self.fixture("verify", source / DATABASE)
        manifest = backup(source / DATABASE, self.bundle, REVISION)
        self.assertEqual(manifest["table_rows"]["core_grade"], 17)
        self.assertEqual(manifest["table_rows"]["django_admin_log"], 1)
        self.assertIn(["core", "0011_grade_import_receipt"], manifest["migrations"])
        restore(self.bundle, self.target)
        self.assertEqual(self.fixture("verify", self.target / DATABASE), expected)

    def open_database(self):
        db = sqlite3.connect(self.source)
        self.addCleanup(db.close)
        db.executescript("""
            CREATE TABLE auth_user(id INTEGER PRIMARY KEY);
            CREATE TABLE django_migrations(app TEXT, name TEXT);
            CREATE TABLE core_grade(id INTEGER PRIMARY KEY, score INTEGER);
            CREATE TABLE django_admin_log(grade_id INTEGER REFERENCES core_grade, score INTEGER);
        """)
        return db

    def test_wal_backup_sees_committed_pair_during_open_writer(self):
        db = self.open_database()
        self.assertEqual(db.execute("PRAGMA journal_mode=WAL").fetchone(), ("wal",))
        db.execute("PRAGMA wal_autocheckpoint=0")
        db.execute("INSERT INTO core_grade VALUES(1,75)")
        db.execute("INSERT INTO django_admin_log VALUES(1,75)")
        db.commit()
        db.execute("BEGIN IMMEDIATE")
        db.execute("UPDATE core_grade SET score=65")
        db.execute("INSERT INTO django_admin_log VALUES(1,65)")
        self.assertTrue(Path(str(self.source) + "-wal").is_file())
        backup(self.source, self.bundle, REVISION)
        db.commit()
        restore(self.bundle, self.target)
        with closing(sqlite3.connect(self.target / DATABASE)) as recovered:
            self.assertEqual(recovered.execute("SELECT score FROM core_grade").fetchall(), [(75,)])
            self.assertEqual(recovered.execute("SELECT score FROM django_admin_log").fetchall(), [(75,)])
        self.assertEqual(db.execute("SELECT score FROM core_grade").fetchone(), (65,))
        self.assertEqual(set(p.name for p in self.bundle.iterdir()), {DATABASE, MANIFEST})

    def test_existing_paths_survive_and_missing_source_is_never_created(self):
        with self.assertRaises(FileNotFoundError):
            backup(self.source, self.bundle, REVISION)
        self.assertFalse(self.source.exists())
        self.open_database()
        backup(self.source, self.bundle, REVISION)
        before = (self.bundle / DATABASE).read_bytes()
        with self.assertRaises(FileExistsError):
            backup(self.source, self.bundle, REVISION)
        self.target.mkdir()
        sentinel = self.target / DATABASE
        sentinel.write_bytes(b"keep me")
        with self.assertRaises(FileExistsError):
            restore(self.bundle, self.target)
        self.assertEqual(sentinel.read_bytes(), b"keep me")
        self.assertEqual((self.bundle / DATABASE).read_bytes(), before)

    def test_corrupt_image_and_inconsistent_manifest_do_not_publish_a_restore(self):
        self.open_database()
        backup(self.source, self.bundle, REVISION)
        manifest = self.bundle / MANIFEST
        data = json.loads(manifest.read_text(encoding="utf-8"))
        data["table_rows"]["core_grade"] += 1
        manifest.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "inventory"):
            restore(self.bundle, self.target)
        self.assertFalse((self.target / DATABASE).exists())
        with (self.bundle / DATABASE).open("ab") as stream:
            stream.write(b"damaged")
        second = self.root / "second"
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            restore(self.bundle, second)
        self.assertFalse((second / DATABASE).exists())

    def test_fk_violation_prevents_publishing_backup(self):
        db = self.open_database()
        db.execute("PRAGMA foreign_keys=OFF")
        db.execute("INSERT INTO django_admin_log VALUES(99,10)")
        db.commit()
        with self.assertRaisesRegex(ValueError, "foreign key"):
            backup(self.source, self.bundle, REVISION)
        self.assertEqual(list(self.bundle.iterdir()), [])
