"""Regression checks for the #52 measurement fixture and tools."""

import json
import os
import subprocess
import sys
import tempfile
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.test import SimpleTestCase, TestCase

from core.access import ADMIN, COORDINATOR, INSTRUCTOR, STUDENT, role_for
from core.models import Grade, Program, ProgramOutcome, Student
from core.perf_fixture import (
    PATTERNS, DisposableDatabaseRequired, build_fixture, fixture_digest, student_name,
)

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "docs" / "tools"
# Fixture v1 at 10 students in a freshly migrated database. Change it only
# together with FIXTURE_VERSION, and say so in the PR: other teams compare
# before/after measurements on these exact inputs.
DIGEST_10_V1 = "968270a4bf3f5586d3623ddca9329d4f858db3f127263b89f44979d8bd592e62"


class FixtureTests(TestCase):
    def test_refuses_a_database_that_already_holds_records(self):
        Program.objects.create(code="KEEP", name="Somebody's data")
        with self.assertRaises(DisposableDatabaseRequired):
            build_fixture(5)
        self.assertEqual(list(Program.objects.values_list("code", flat=True)), ["KEEP"])
        self.assertFalse(Student.objects.exists())

    def test_refuses_a_database_with_accounts(self):
        User.objects.create(username="developer")
        with self.assertRaises(DisposableDatabaseRequired):
            build_fixture(5)
        self.assertFalse(Program.objects.exists())

    def test_rejects_non_positive_sizes(self):
        for size in (0, -1, 2.5, "10"):
            with self.subTest(size=size), self.assertRaises(ValueError):
                build_fixture(size)

    def test_shape_mixes_every_evidence_state(self):
        fixture = build_fixture(20)
        self.assertEqual(Student.objects.count(), 20)
        self.assertEqual(ProgramOutcome.objects.filter(framework_id=fixture.framework_id).count(), 11)
        self.assertEqual(set(ProgramOutcome.objects.filter(lo_mappings__isnull=False)
                             .values_list("code", flat=True)), {"PO2", "PO3"})
        grades = Grade.objects.filter(enrollment__offering_id=fixture.offering_id)
        planned = [kind for number in range(1, 21) for kind in PATTERNS[number % 10]]
        self.assertEqual(grades.count(), sum(kind != "absent" for kind in planned))
        self.assertEqual(grades.filter(score=0).count(), planned.count("zero"))
        self.assertEqual(grades.filter(score__isnull=True).count(), planned.count("blank"))
        for grade in grades.exclude(score__isnull=True).select_related("assessment"):
            self.assertLessEqual(grade.score, grade.assessment.max_score)
            self.assertGreaterEqual(grade.score, Decimal(0))
        # Student 4 and 14 have no grade rows at all.
        self.assertFalse(grades.filter(enrollment__student__student_number__in=["PERF0004", "PERF0014"]).exists())

    def test_accounts_have_the_intended_roles_and_no_passwords(self):
        fixture = build_fixture(3)
        expected = {"administrator": ADMIN, "coordinator": COORDINATOR,
                    "instructor": INSTRUCTOR, "student": STUDENT}
        for role, user_id in fixture.users.items():
            user = User.objects.get(pk=user_id)
            self.assertEqual(role_for(user), expected[role])
            self.assertFalse(user.has_usable_password())
        self.assertEqual(Student.objects.get(pk=fixture.first_student_id).user_id, fixture.users["student"])

    def test_digest_is_stable_and_detects_a_changed_grade(self):
        fixture = build_fixture(10)
        self.assertEqual(fixture_digest(), fixture.digest)
        grade = Grade.objects.exclude(score__isnull=True).order_by("pk").first()
        grade.score += 1
        grade.save()
        self.assertNotEqual(fixture_digest(), fixture.digest)

    def test_names_are_deterministic_and_include_turkish_letters(self):
        self.assertEqual(student_name(1), "Ayşe Akın 0001")
        self.assertEqual(student_name(7), "Işıl Kaplan 0007")
        self.assertTrue(any(ch in "çğıİöşü" for n in range(1, 13) for ch in student_name(n)))


class ClassificationTests(SimpleTestCase):
    def setUp(self):
        sys.path.insert(0, str(TOOLS))
        self.addCleanup(sys.path.remove, str(TOOLS))

    def test_scopes_come_from_owning_apps(self):
        import sqlite_inventory
        owners = sqlite_inventory.table_owners()
        self.assertEqual(sqlite_inventory.classify("core_gradeimportreceipt", owners), "application")
        self.assertEqual(sqlite_inventory.classify("auth_user_groups", owners), "Django infrastructure")
        self.assertEqual(sqlite_inventory.classify("django_admin_log", owners), "Django infrastructure")
        self.assertEqual(sqlite_inventory.classify("django_migrations", owners), "Django infrastructure")
        self.assertEqual(sqlite_inventory.classify("sqlite_sequence", owners), "SQLite internal")
        with self.assertRaises(ValueError):
            sqlite_inventory.classify("unexpected_table", owners)


class DbstatFallbackTests(TestCase):
    """Some Python SQLite builds lack dbstat; sizes then come from the read-only CLI or are unavailable."""

    def setUp(self):
        sys.path.insert(0, str(TOOLS))
        self.addCleanup(sys.path.remove, str(TOOLS))

    def missing_dbstat(self):
        from unittest import mock
        from django.db import connection
        real = connection.cursor

        class Cursor:
            def __init__(self):
                self.inner = real()
            def __enter__(self):
                self.inner.__enter__()
                return self
            def __exit__(self, *exc):
                return self.inner.__exit__(*exc)
            def execute(self, sql, params=()):
                if "FROM dbstat" in sql:
                    raise RuntimeError("no such table: dbstat")
                return self.inner.execute(sql, params)
            def __getattr__(self, name):
                return getattr(self.inner, name)
        return mock.patch.object(connection, "cursor", Cursor)

    def test_cli_fallback_reads_the_same_file(self):
        from unittest import mock
        from django.db import connection
        import sqlite_inventory
        with self.missing_dbstat(), mock.patch("shutil.which", return_value="/usr/bin/sqlite3"), \
                mock.patch("subprocess.check_output", side_effect=[
                    '[{"name": "core_grade", "pages": 2, "allocated_bytes": 8192, "payload_bytes": 10, "unused_bytes": 1}]',
                    "3.54.0\n"]) as cli, mock.patch.object(connection, "close"):
            stats, reader = sqlite_inventory.dbstat(connection)
        self.assertEqual(stats["core_grade"]["pages"], 2)
        self.assertEqual(reader, {"engine": "read-only sqlite3 CLI", "version": "3.54.0"})
        self.assertIn("-readonly", cli.call_args_list[0].args[0])

    def test_without_any_dbstat_sizes_are_unavailable_not_invented(self):
        from unittest import mock
        from django.db import connection
        import sqlite_inventory
        with self.missing_dbstat(), mock.patch("shutil.which", return_value=None):
            measured = sqlite_inventory.inventory(connection)
        self.assertFalse(measured["dbstat_available"])
        self.assertIn("no sqlite3 CLI", measured["dbstat_error"])
        grade = next(t for t in measured["tables"] if t["table"] == "core_grade")
        self.assertIsNone(grade["table_pages"])
        self.assertIsNone(grade["index_allocated_bytes"])
        self.assertIsInstance(grade["logical_payload_bytes"], int)
        self.assertIn("unavailable", "\n".join(sqlite_inventory.markdown_table(measured["tables"])))


class ToolRunTests(SimpleTestCase):
    """Run the tools as an operator would, in a separate process."""

    def run_tool(self, *arguments):
        project_db = Path(settings.BASE_DIR) / "db.sqlite3"
        before = project_db.stat() if project_db.exists() else None
        env = {key: value for key, value in os.environ.items() if key != "DJANGO_SETTINGS_MODULE"}
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "out"
            completed = subprocess.run(
                [sys.executable, *arguments, "--output-dir", str(output)],
                cwd=temporary, env=env, capture_output=True, text=True, timeout=600,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            after = project_db.stat() if project_db.exists() else None
            self.assertEqual(before is None, after is None, "the tool created the project database")
            if before is not None:
                self.assertEqual((before.st_size, before.st_mtime_ns), (after.st_size, after.st_mtime_ns))
            files = {path.name: path.read_text() for path in output.iterdir()}
            refused = subprocess.run([sys.executable, *arguments, "--output-dir", str(output)],
                                     cwd=temporary, env=env, capture_output=True, text=True, timeout=120)
            self.assertNotEqual(refused.returncode, 0)
            self.assertIn("existing measurements are not overwritten", refused.stderr)
            return files

    def test_performance_tool_measures_the_pinned_fixture(self):
        files = self.run_tool(str(TOOLS / "measure_performance.py"), "--sizes", "10", "--warmup", "0",
                              "--repeat", "1", "--details",
                              "--endpoints", "overview_html", "gradebook_post_one_change")
        size = json.loads(files["performance.json"])["sizes"][0]
        self.assertEqual(size["fixture_digest"], DIGEST_10_V1)
        self.assertEqual(size["endpoints"]["overview_html"]["statuses"], [200])
        self.assertEqual(size["endpoints"]["gradebook_post_one_change"]["statuses"], [302])
        self.assertEqual(size["endpoints"]["gradebook_post_one_change"]["submitted_fields"], 31)
        self.assertGreater(size["endpoints"]["overview_html"]["queries"][0], 0)
        details = json.loads(files["details.json"])["sizes"][0]
        self.assertTrue(details["endpoints"]["overview_html"]["plans"])
        self.assertIn("core_grade", {t["table"] for t in details["tables"]["tables"]})
        self.assertIn("SEARCH core_grade USING INDEX", files["query_plans.md"])
        self.assertIn("`core_grade`", files["table_metrics.md"])

    def test_compare_matches_sizes_by_fixture_digest(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            common = [sys.executable, str(TOOLS / "measure_performance.py"), "--warmup", "0", "--repeat", "1",
                      "--no-plans", "--endpoints", "student_list"]
            first = subprocess.run([*common, "--sizes", "4", "--output-dir", str(base / "before")],
                                   capture_output=True, text=True, timeout=300)
            self.assertEqual(first.returncode, 0, first.stderr)
            second = subprocess.run([*common, "--sizes", "4", "5", "--output-dir", str(base / "after"),
                                     "--compare", str(base / "before" / "performance.json")],
                                    capture_output=True, text=True, timeout=300)
            self.assertEqual(second.returncode, 0, second.stderr)
            comparison = (base / "after" / "comparison.md").read_text()
        self.assertRegex(comparison, r"\| 4 \| `student_list` \| \d+ \| \d+ \|")
        self.assertIn("| 5 | not comparable: different fixture digest |", comparison)

    def test_unknown_endpoint_names_are_rejected(self):
        completed = subprocess.run(
            [sys.executable, str(TOOLS / "measure_performance.py"), "--endpoints", "overveiw_html",
             "--output-dir", str(Path(tempfile.gettempdir()) / "gnosis-never-created")],
            capture_output=True, text=True, timeout=120)
        self.assertNotEqual(completed.returncode, 0)
        self.assertIn("Unknown endpoints: overveiw_html", completed.stderr)
        self.assertFalse((Path(tempfile.gettempdir()) / "gnosis-never-created").exists())

    def test_schema_tool_discovers_tables_without_a_fixed_count(self):
        files = self.run_tool(str(TOOLS / "measure_schema.py"))
        inventory = json.loads(files["schema_inventory.json"])
        from django.apps import apps
        core_tables = {model._meta.db_table for model in apps.get_app_config("core").get_models()}
        found = {t["table"]: t for t in inventory["tables"]}
        self.assertEqual({name for name, t in found.items() if t["scope"] == "application"}, core_tables)
        self.assertEqual(found["sqlite_sequence"]["scope"], "SQLite internal")
        self.assertEqual(found["core_gradeimportreceipt"]["row_count"], 0)
        self.assertEqual(found["core_student"]["column_count"], len(found["core_student"]["columns"]))
        self.assertEqual(inventory["application_models"], len(core_tables))
        for table in inventory["tables"]:
            self.assertIsInstance(table["logical_payload_bytes"], int)
            if inventory["dbstat_available"]:
                self.assertGreaterEqual(table["table_pages"], 1)
