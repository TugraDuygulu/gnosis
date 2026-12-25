"""Course evidence must agree with its own grades across a concurrent save."""

import csv
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import connection, connections, transaction
from django.test import Client, TransactionTestCase
from django.urls import reverse

from core.grade_history import history_entries, history_row
from core.models import Enrollment, Grade


class EnrollmentSnapshotTests(TransactionTestCase):
    def setUp(self):
        if connection.vendor != "sqlite":
            self.skipTest("Exercises SQLite journal modes.")
        call_command("seed_pilot", stdout=StringIO())
        # SQLite's in-memory test database cannot use DELETE or WAL. Give each
        # test an independent file, without changing the test runner's settings.
        root = self.enterContext(TemporaryDirectory())
        original = connections["default"]
        reader = original.copy()
        reader.settings_dict["NAME"] = str(Path(root) / "pilot.sqlite3")
        reader.settings_dict["OPTIONS"]["timeout"] = 5
        connections["default"] = reader
        self.addCleanup(connections.__setitem__, "default", original)
        self.addCleanup(reader.close)
        reader.ensure_connection()
        original.connection.backup(reader.connection)

        self.enrollment = Enrollment.objects.get(
            student__student_number="PILOT001", offering__course__code="PILOT311",
        )
        student = self.enrollment.student
        instructor = self.enrollment.offering.instructor
        student.user = get_user_model().objects.create_user("snapshot-student")
        instructor.user = get_user_model().objects.create_user("snapshot-instructor")
        student.save(update_fields=["user"])
        instructor.save(update_fields=["user"])
        self.client.force_login(student.user)
        self.teacher = Client()
        self.teacher.force_login(instructor.user)
        self.url = reverse("enrollment_outcomes", args=[self.enrollment.pk])
        self.edit_url = reverse("enrollment_grade_editor", args=[self.enrollment.pk])
        form = self.teacher.get(self.edit_url).context["form"]
        self.data = {"revision": form["revision"].value()}
        for assessment in self.enrollment.offering.assessments.all():
            self.data[f"score_{assessment.pk}"] = {"Midterm": "40", "Project": "10"}[assessment.name]

    def assert_course(self, response, midterm, project, lo1, lo2, po2):
        self.assertContains(response, f"Midterm: {midterm} / 100.")
        self.assertContains(response, f"Project: {project} / 50.")
        expected = {"LO1": f"{lo1:.2f}", "LO2": lo2, "PO2": po2, "PO3": lo2}
        results = {row["outcome"].code: row for key in ("lo_results", "po_results")
                   for row in response.context[key]}
        self.assertEqual(results.keys(), expected.keys())
        sources = results["LO1"]["sources"]
        self.assertEqual({s["assessment"].name: s["score"] for s in sources},
                         {"Midterm": midterm, "Project": project})
        self.assertEqual(results["LO1"]["score"], lo1)
        self.assertContains(response, f"How {lo1:.2f}% is calculated")
        for code, row in results.items():
            self.assertEqual(row["coverage"], 100)
            self.assertContains(response, f"{code}: {expected[code]}%.")

    def assert_offering_csv(self, po2):
        url = reverse("offering_report_csv", args=[self.enrollment.offering_id])
        response = self.teacher.get(url)
        self.assertEqual(response.status_code, 200)
        rows = csv.DictReader(StringIO(response.content.decode()))
        row, = [r for r in rows if r["row_type"] == "detail" and r["student_number"] == "PILOT001"
                and r["outcome_code"] == "PO2"]
        self.assertEqual(Decimal(row["coverage_pct"]), 100)
        self.assertEqual(round(Decimal(row["score_pct"]), 2), Decimal(po2))

    def check_snapshot(self, mode):
        reader = connections["default"]
        with reader.cursor() as cursor:
            cursor.execute(f"PRAGMA journal_mode={mode}")
            self.assertEqual(cursor.fetchone(), (mode,))
        self.assert_course(self.client.get(self.url), 90, 40, 86, "82.86", "84.95")
        self.assert_offering_csv("84.95")
        written = Event()

        def save():
            connections["default"] = reader.copy()
            try:
                with transaction.atomic():
                    response = self.teacher.post(self.edit_url, self.data)
                    self.assertRedirects(response, self.url, fetch_redirect_response=False)
                    written.set()
            finally:
                written.set()  # Unblock the reader on failure and propagate the writer exception below.
                connection.close()

        reads = 0
        pending = None

        def overlap(execute, sql, params, many, context):
            nonlocal reads, pending
            if 'FROM "core_grade"' in sql:
                reads += 1
                # Grade table and LO1 midterm already read. Change both marks
                # before the calculator fetches the project (formerly 62%).
                if reads == 3:
                    pending = pool.submit(save)
                    if mode == "delete" and reader.connection.in_transaction:
                        # A rollback-journal writer needs this reader to finish
                        # before committing. Wait only for the writes here.
                        self.assertTrue(written.wait(timeout=10))
                    else:
                        pending.result(timeout=10)
            return execute(sql, params, many, context)

        with ThreadPoolExecutor(max_workers=1) as pool:
            with reader.execute_wrapper(overlap):
                during = self.client.get(self.url)
            self.assertIsNotNone(pending)
            pending.result(timeout=10)

        self.assertEqual(dict(Grade.objects.filter(enrollment=self.enrollment).values_list(
            "assessment__name", "score")), {"Midterm": 40, "Project": 10})
        changes = [history_row(entry) for entry in history_entries(self.enrollment.pk)]
        self.assertCountEqual([(r["assessment"], Decimal(r["old"]), Decimal(r["new"])) for r in changes],
                              [("Midterm", 90, 40), ("Project", 40, 10)])
        self.assert_course(self.client.get(self.url), 40, 10, 32, "25.71", "29.90")
        self.assert_offering_csv("29.90")
        self.assert_course(during, 90, 40, 86, "82.86", "84.95")

    def test_course_during_delete_journal_save(self):
        self.check_snapshot("delete")

    def test_course_during_wal_save(self):
        self.check_snapshot("wal")
