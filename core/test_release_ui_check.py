"""docs/tools/release_ui_check.py writes only to the caller's new directory (#55 review).

Its seed and server steps run from the repository root. A relative directory must therefore
be anchored to the caller first, or a same-named database in the checkout gets migrated and seeded.
"""
from contextlib import closing
import hashlib
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import uuid

from django.test import SimpleTestCase

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "docs" / "tools" / "release_ui_check.py"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tables(path):
    with closing(sqlite3.connect(path)) as db:
        return {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}


class ReleaseUICheckPathTests(SimpleTestCase):
    def setUp(self):
        # An existing database in the checkout under the same relative name the caller will use.
        self.name = f"release-ui-collision-{uuid.uuid4().hex[:8]}"
        self.collision = ROOT / self.name
        self.collision.mkdir()
        self.addCleanup(shutil.rmtree, self.collision)
        self.existing = self.collision / "pilot.sqlite3"
        with closing(sqlite3.connect(self.existing)) as db:
            db.execute("CREATE TABLE marker (value INTEGER)")
            db.commit()
        self.before = digest(self.existing)
        self.caller = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.caller)
        self.env = {key: value for key, value in os.environ.items() if key != "DJANGO_SETTINGS_MODULE"}
        self.env["PYTHONUTF8"] = "1"

    def run_tool(self, *arguments, cwd, **env):
        return subprocess.run([sys.executable, str(TOOL), *arguments], cwd=cwd, env={**self.env, **env},
                              capture_output=True, text=True, timeout=600)

    def test_a_relative_directory_belongs_to_the_caller(self):
        created = self.run_tool(self.name, "--prepare-only", cwd=self.caller)
        self.assertEqual(created.returncode, 0, created.stderr)
        self.assertEqual(digest(self.existing), self.before, "the checkout's database was changed")
        self.assertEqual([path.name for path in self.collision.iterdir()], ["pilot.sqlite3"])
        for kind in ("pilot", "large"):
            with self.subTest(database=kind):
                self.assertIn("core_grade", tables(self.caller / self.name / f"{kind}.sqlite3"))
        # The same directory again is refused, and so is the checkout's own directory of that name.
        for cwd in (self.caller, ROOT):
            with self.subTest(run_from=cwd):
                refused = self.run_tool(self.name, "--prepare-only", cwd=cwd)
                self.assertNotEqual(refused.returncode, 0)
                self.assertIn("FileExistsError", refused.stderr)
        self.assertEqual(digest(self.existing), self.before)
        self.assertEqual(tables(self.existing), {"marker"})

    def test_the_seed_step_refuses_an_existing_or_relative_database(self):
        for target, message in ((str(self.existing), "Refusing an existing database"),
                                (f"{self.name}/pilot.sqlite3", "Refusing a relative database path")):
            with self.subTest(target=target):
                refused = self.run_tool("_seed", "pilot", target, cwd=ROOT, RELEASE_UI_PASSWORD="unused-fictional")
                self.assertNotEqual(refused.returncode, 0)
                self.assertIn(message, refused.stderr)
        self.assertEqual(digest(self.existing), self.before)
        self.assertEqual(tables(self.existing), {"marker"})
