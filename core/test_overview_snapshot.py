"""A single overview must not mix a cumulative report with later progress."""

import csv
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.db import connection, connections, transaction
from django.shortcuts import render
from django.test import Client, TransactionTestCase
from django.urls import reverse

from core.access import COORDINATOR_GROUP
from core.grade_history import history_entries, history_row
from core.models import Enrollment, Grade, Student


class OverviewSnapshotTests(TransactionTestCase):
    def setUp(self):
        if connection.vendor != "sqlite":
            self.skipTest("Exercises SQLite journal modes.")
        call_command("seed_pilot", stdout=StringIO())
        # Copy only the test DB. SQLite cannot enable WAL in memory.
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
        self.teacher, self.manager = Client(), Client()
        for actor, client, name in [(student, self.client, "learner"), (instructor, self.teacher, "teacher")]:
            actor.user = get_user_model().objects.create_user(name)
            actor.save(update_fields=["user"])
            client.force_login(actor.user)
        manager = get_user_model().objects.create_user("coordinator")
        manager.groups.add(Group.objects.get_or_create(name=COORDINATOR_GROUP)[0])
        self.manager.force_login(manager)
        # In the program, outside both cohorts. Never counted in class progress.
        Student.objects.create(program=student.program, student_number="OUTSIDE", full_name="Unenrolled")
        self.courses = {e.offering.course.code: e for e in student.enrollments.all()}
        self.framework = self.enrollment.offering.po_framework_id
        self.student_url = reverse("student_outcomes", args=[student.pk, self.framework])

    def read_during_save(self, client, url, mode, project):
        edit = reverse("enrollment_grade_editor", args=[self.enrollment.pk])
        form = self.teacher.get(edit).context["form"]
        payload = {"revision": form["revision"].value()}
        scores = {"Midterm": "90", "Project": "" if project is None else str(project)}
        for a in self.enrollment.offering.assessments.all():
            payload[f"score_{a.pk}"] = scores[a.name]
        reader = connections["default"]
        written = Event()
        pending = None
        reads = 0

        def save():
            connections["default"] = reader.copy()
            try:
                with transaction.atomic():
                    self.assertIsNot(connection.connection, reader.connection)
                    self.assertEqual(connection.connection.execute("PRAGMA journal_mode").fetchone(), (mode,))
                    result = self.teacher.post(edit, payload)
                    self.assertRedirects(result, reverse("enrollment_outcomes", args=[self.enrollment.pk]),
                                         fetch_redirect_response=False)
                    written.set()
            finally:
                written.set()
                connection.close()

        def pause(execute, sql, params, many, context):
            nonlocal pending, reads
            if 'FROM "core_grade"' in sql:
                reads += 1
                # The report has read grades. Pause before the first independent
                # grade read for missing assessments or class progress.
                if reads == 2:
                    pending = pool.submit(save)
                    if mode == "delete" and reader.connection.in_transaction:
                        # Commit needs this reader to finish. Wait only for the writes.
                        self.assertTrue(written.wait(timeout=10))
                    else:
                        pending.result(timeout=10)
            return execute(sql, params, many, context)

        count = history_entries(self.enrollment.pk).count()
        with ThreadPoolExecutor(max_workers=1) as pool:
            with reader.execute_wrapper(pause):
                response = client.get(url)
            self.assertIsNotNone(pending)
            pending.result(timeout=10)
        self.assertEqual(Grade.objects.get(enrollment=self.enrollment, assessment__name="Project").score, project)
        event, = [history_row(entry) for entry in history_entries(self.enrollment.pk).order_by("pk")[count:]]
        self.assertEqual((event["assessment"], event["actor"], event["operation"], event["source"]),
                         ("Project", "teacher", "change", "native editor"))
        self.assertEqual(tuple(Decimal(event[k]) if event[k] is not None else None for k in ("old", "new")),
                         (40 if project is None else None, project))
        return response

    def snapshot(self, response):
        """Include all unrounded outcomes, explanations and per-class counters."""
        self.assertEqual(response.status_code, 200)
        ctx = response.context
        report = ctx["report"]
        po2, = [r for r in report.details if r.student_id == self.enrollment.student_id and r.outcome_code == "PO2"]
        self.assertCountEqual(po2.source_enrollment_ids, [e.pk for e in self.courses.values()])
        self.assertContains(response, f"PO2: {po2.score_pct:.2f}%")
        if report.report_type == "student":
            fields = ("po_results", "courses", "attention", "attention_courses",
                      "scored_count", "pending_count", "unmeasured_count", "error_count")
            missing = len(ctx["attention"])
        else:
            fields = ("students", "summary", "classes", "measured_count", "expected_total",
                      "without_assessments", "selected_cohort_offering_id")
            missing = ctx["missing_total"]
        self.assertContains(response, f'<div class="k">Missing grades</div><div class="v num">{missing}</div>')
        return (f"{po2.score_pct:.2f}/{po2.coverage_pct:.2f}", missing,
                report.details, report.summaries, *(ctx[key] for key in fields))

    def verify_reference(self, client, response, target, graded):
        state = self.snapshot(response)
        ctx = response.context
        if target == "student":
            expected = ["Lab"] if graded else ["Project", "Lab"]
            self.assertEqual([r["assessment"].name for r in ctx["attention"]], expected)
            self.assertEqual([(r["graded"], r["total"]) for r in ctx["courses"]], [(2 if graded else 1, 2), (1, 2)])
            missing = len(expected)
        else:
            progress = {"PILOT311": 1 if graded else 2, "PILOT321": 1}
            if target != "program":
                progress = {target: progress[target]}
            self.assertEqual({r["offering"].course.code: (r["graded"], r["expected"], r["missing"])
                              for r in ctx["classes"]}, {code: (4 - n, 4, n) for code, n in progress.items()})
            self.assertEqual(len(ctx["students"]), 3 if target == "program" else 2)
            missing = sum(progress.values())
        self.assertEqual(state[:2], ("60.68/87.50" if graded else "49.79/55.95", missing))
        csv_response = client.get(ctx["report_csv_url"])
        self.assertEqual(csv_response.status_code, 200)
        rows = csv.DictReader(StringIO(csv_response.content.decode()))
        details = [(r["student_number"], r["outcome_code"],
                    Decimal(r["score_pct"]) if r["score_pct"] else None,
                    Decimal(r["coverage_pct"]) if r["coverage_pct"] else None)
                   for r in rows if r["row_type"] == "detail"]
        self.assertEqual(details, [(r.student_number, r.outcome_code, r.score_pct, r.coverage_pct)
                                   for r in ctx["report"].details])
        return state

    def check_overviews(self, mode):
        with connection.cursor() as cursor:
            cursor.execute(f"PRAGMA journal_mode={mode}")
            self.assertEqual(cursor.fetchone(), (mode,))
        # Last case updates PILOT311 while PILOT321 alone scopes progress.
        for target, project in (("student", None), ("program", 40), ("PILOT311", None), ("PILOT321", 40)):
            with self.subTest(target=target):
                client, url = self.client, self.student_url
                if target != "student":
                    query = {"framework": self.framework}
                    if target in self.courses:
                        query["offering"] = self.courses[target].offering_id
                    client, url = self.manager, reverse("program_overview", query=query)
                before = self.verify_reference(client, client.get(url), target, graded=project is None)
                during = self.snapshot(self.read_during_save(client, url, mode, project))
                after = self.verify_reference(client, client.get(url), target, graded=project is not None)
                self.assertTrue(during in (before, after),
                                f"Mixed overview: before={before[:2]}, during={during[:2]}, reload={after[:2]}")

    def test_delete_journal_overviews(self):
        self.check_overviews("delete")

    def test_wal_overviews(self):
        self.check_overviews("wal")

    def test_render_after_read_without_lazy_queries(self):
        def render_page(*args, **kwargs):
            self.assertFalse(connection.in_atomic_block)
            with self.assertNumQueries(0):
                return render(*args, **kwargs)

        for client, url in ((self.client, self.student_url), (self.manager, reverse("program_overview"))):
            with self.subTest(url=url), patch("core.views.render", side_effect=render_page) as view:
                self.assertEqual(client.get(url).status_code, 200)
                view.assert_called_once()
            with (self.subTest(url=url, limit=True), patch("core.reporting.MAX_STUDENTS", 0),
                  patch("core.report_views.render", side_effect=render_page) as view):
                self.assertEqual(client.get(url).status_code, 400)
                view.assert_called_once()
