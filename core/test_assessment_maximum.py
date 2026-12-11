import csv
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from io import StringIO

from django.contrib.admin.models import LogEntry
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import OperationalError, connection
from django.test import TestCase, TransactionTestCase
from django.urls import reverse

from .access import COORDINATOR_GROUP
from .models import Assessment, Enrollment, Grade, Student


class AssessmentMaximumTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", stdout=StringIO())
        cls.assessment = Assessment.objects.get(offering__course__code="DEMO311")
        cls.grade = Grade.objects.get(assessment=cls.assessment)
        cls.other = Assessment.objects.get(offering__course__code="DEMO321")
        cls.admin = get_user_model().objects.create_superuser("maximum-admin")
        cls.coordinator = get_user_model().objects.create_user("maximum-coordinator")
        cls.coordinator.groups.add(Group.objects.create(name=COORDINATOR_GROUP))
        cls.instructor = get_user_model().objects.create_user("maximum-instructor")
        teacher = cls.assessment.offering.instructor
        teacher.user = cls.instructor
        teacher.save(update_fields=["user"])

        for number in ("ZERO", "NULL", "ABSENT"):
            student = Student.objects.create(program=cls.grade.enrollment.student.program,
                                             student_number=number, full_name=number)
            enrollment = Enrollment.objects.create(student=student, offering=cls.assessment.offering)
            if number != "ABSENT":
                Grade.objects.create(enrollment=enrollment, assessment=cls.assessment,
                                     score=0 if number == "ZERO" else None)

    def setUp(self):
        self.client.force_login(self.admin)
        # Use the real grade Admin to establish a nonempty audit history for 80 → 65.
        url = reverse("admin:core_grade_change", args=[self.grade.pk])
        form = self.client.get(url).context["adminform"].form
        self.assertEqual(self.client.post(url, {
            "revision": form["revision"].value(), "score": "65", "_save": "Save",
        }).status_code, 302)
        self.assertEqual(LogEntry.objects.count(), 1)

    def post_maximum(self, site, maximum, assessment=None):
        assessment = assessment or self.assessment
        url = reverse(f"{site}:core_assessment_change", args=[assessment.pk])
        return self.client.post(url, {"offering": assessment.offering_id, "name": assessment.name,
                                      "max_score": maximum, "course_grade_weight": assessment.course_grade_weight,
                                      "_save": "Save"})

    def snapshot(self):
        return tuple(list(model.objects.order_by("pk").values()) for model in (Assessment, Grade, LogEntry))

    def assert_report(self):
        offering = self.assessment.offering_id
        page = self.client.get(reverse("offering_report", args=[offering]))
        self.assertContains(page, 'title="Demo Student, PO1: 65.00%"')
        expected = {"DEMO001": ("full", Decimal(65), Decimal(100)),
                    "ZERO": ("full", Decimal(0), Decimal(100)),
                    "NULL": ("none", None, Decimal(0)),
                    "ABSENT": ("none", None, Decimal(0))}
        self.assertEqual({r.student_number: (r.state, r.score_pct, r.coverage_pct)
                          for r in page.context["report"].details}, expected)
        download = self.client.get(reverse("offering_report_csv", args=[offering]))
        self.assertEqual(download.status_code, 200)
        rows = csv.DictReader(StringIO(download.content.decode("utf-8"), newline=""))
        self.assertEqual({r["student_number"]: (r["state"], Decimal(r["score_pct"]) if r["score_pct"] else None,
                                                Decimal(r["coverage_pct"]))
                          for r in rows if r["row_type"] == "detail"}, expected)

    def test_rejected_on_both_admin_sites_preserves_grades_history_and_reports(self):
        before = self.snapshot()
        self.assert_report()
        for site in ("admin", "academic_admin"):
            with self.subTest(site=site):
                response = self.post_maximum(site, "50")
                self.assertEqual(response.status_code, 200)
                self.assertFormError(response.context["adminform"].form, "max_score",
                                     "The maximum cannot be lower than an existing recorded grade.")
                self.assertEqual(self.snapshot(), before)
                form = self.client.get(reverse(f"{site}:core_assessment_change", args=[self.assessment.pk]))
                self.assertEqual(form.context["adminform"].form.initial["max_score"], 100)
                self.assert_report()

    def test_valid_increase_decrease_and_exact_highest_grade(self):
        # An unrelated assessment's grade must not raise the floor for this one.
        other_grade = self.other.grades.get()
        other_grade.score = 95
        other_grade.save()
        grades = list(Grade.objects.order_by("pk").values())
        for site, value in (("admin", "120"), ("academic_admin", "70.25"), ("admin", "65")):
            self.assertEqual(self.post_maximum(site, value).status_code, 302)
            self.assessment.refresh_from_db()
            self.assertEqual(self.assessment.max_score, Decimal(value))
        self.other.refresh_from_db()
        self.assertEqual(self.other.max_score, 100)
        self.assertEqual(list(Grade.objects.order_by("pk").values()), grades)

    def test_ungraded_assessment_and_existing_coordinator_restriction(self):
        self.client.force_login(self.coordinator)
        url = reverse("academic_admin:core_assessment_change", args=[self.assessment.pk])
        self.assertNotIn("max_score", self.client.get(url).context["adminform"].form.fields)
        for attempted in ("50", "120"):
            self.assertEqual(self.post_maximum("academic_admin", attempted).status_code, 302)
            self.assessment.refresh_from_db()
            self.assertEqual(self.assessment.max_score, 100)
        empty = Assessment.objects.create(offering=self.assessment.offering, name="Ungraded", max_score=100)
        self.assertEqual(self.post_maximum("academic_admin", "0.01", empty).status_code, 302)
        empty.refresh_from_db()
        self.assertEqual(empty.max_score, Decimal("0.01"))
        self.assertFalse(empty.grades.exists())
        denied = self.post_maximum("admin", "120")
        self.assertRedirects(denied, reverse("admin:login") + "?next="
                             + reverse("admin:core_assessment_change", args=[self.assessment.pk]),
                             fetch_redirect_response=False)
        self.assessment.refresh_from_db()
        self.assertEqual(self.assessment.max_score, 100)

    def test_instructor_cannot_change_maximum(self):
        self.client.force_login(self.instructor)
        for site in ("admin", "academic_admin"):
            response = self.post_maximum(site, "70", self.other)
            self.assertRedirects(response, reverse(f"{site}:login") + "?next="
                                 + reverse(f"{site}:core_assessment_change", args=[self.other.pk]),
                                 fetch_redirect_response=False)
        self.other.refresh_from_db()
        self.assertEqual(self.other.max_score, 100)

    def test_save_rechecks_grades_after_form_validation_including_withdrawn(self):
        self.assessment.max_score = Decimal(70)
        self.assessment.full_clean()
        # A grade recorded before withdrawal still constrains the maximum.
        self.grade.score = 85
        self.grade.save()
        self.grade.enrollment.status = "withdrawn"
        self.grade.enrollment.save(update_fields=["status"])
        with self.assertRaisesMessage(ValidationError, "existing recorded grade"):
            self.assessment.save(update_fields=["max_score"])
        self.assessment.refresh_from_db()
        self.assertEqual(self.assessment.max_score, 100)
        self.grade.refresh_from_db()
        self.assertEqual(self.grade.score, 85)

    def test_grade_save_rechecks_cached_assessment_after_valid_reduction(self):
        grade = Grade.objects.select_related("assessment").get(pk=self.grade.pk)
        self.assertEqual(grade.assessment.max_score, 100)
        self.assertEqual(self.post_maximum("admin", "65").status_code, 302)
        grade.score = 70
        with self.assertRaisesMessage(ValidationError, "cannot exceed"):
            grade.save(update_fields=["score"])
        grade.refresh_from_db()
        self.assertEqual(grade.score, 65)

    def test_renaming_a_partially_loaded_assessment_preserves_new_maximum(self):
        partial = Assessment.objects.only("name").get(pk=self.assessment.pk)
        self.assertEqual(self.post_maximum("admin", "65").status_code, 302)
        partial.name = "Renamed"
        partial.save()
        self.assertIn("max_score", partial.get_deferred_fields())
        self.assessment.refresh_from_db()
        self.assertEqual((self.assessment.name, self.assessment.max_score), ("Renamed", 65))


class AssessmentMaximumConcurrencyTests(TransactionTestCase):
    def test_full_admin_overlapping_grade_save(self):
        self.check_overlapping_saves("admin")

    def test_academic_configuration_overlapping_grade_save(self):
        self.check_overlapping_saves("academic_admin")

    def check_overlapping_saves(self, site):
        if connection.vendor != "sqlite":
            self.skipTest("This probe exercises SQLite snapshot and writer locking.")
        call_command("seed_demo", stdout=StringIO())
        assessment = Assessment.objects.get(offering__course__code="DEMO311")
        grade = assessment.grades.get()  # 80/100. Either 90/100 or 80/80 is valid.
        actor = get_user_model().objects.create_superuser("maximum-concurrency-reviewer")
        self.client.force_login(actor)
        url = reverse(f"{site}:core_assessment_change", args=[assessment.pk])

        def is_contention(exc):
            code = exc.__cause__.sqlite_errorcode & 0xff
            return code in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED)

        def write_competing_grade():
            try:
                # This thread owns a separate connection. Bound the wait for a writer.
                with connection.cursor() as cursor:
                    cursor.execute("PRAGMA busy_timeout = 250")
                fresh_grade = Grade.objects.get(pk=grade.pk)
                fresh_grade.score = 90
                fresh_grade.save()
                return True
            except OperationalError as exc:
                if not is_contention(exc):
                    raise
                return False
            finally:
                connection.close()

        grade_commits = []

        def before_maximum_update(execute, sql, params, many, context):
            if sql.startswith('UPDATE "core_assessment"'):
                # The save has checked the grades, but has not yet written the new maximum.
                with ThreadPoolExecutor(max_workers=1) as pool:
                    grade_commits.append(pool.submit(write_competing_grade).result(timeout=5))
            return execute(sql, params, many, context)

        with connection.execute_wrapper(before_maximum_update):
            response = self.client.post(url, {"offering": assessment.offering_id, "name": assessment.name,
                                              "max_score": "80", "course_grade_weight": assessment.course_grade_weight,
                                              "_save": "Save"})
        self.assertEqual(len(grade_commits), 1)
        assessment.refresh_from_db()
        grade.refresh_from_db()
        if grade_commits[0]:
            self.assertRedirects(response, url, fetch_redirect_response=False)
            self.assertContains(self.client.get(url), "Another save overlapped this assessment change.")
            self.assertEqual((grade.score, assessment.max_score), (90, 100))
            self.assertFalse(LogEntry.objects.exists())
        else:
            self.assertRedirects(response, reverse(f"{site}:core_assessment_changelist"),
                                 fetch_redirect_response=False)
            self.assertEqual((grade.score, assessment.max_score), (80, 80))
