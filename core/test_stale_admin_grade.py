import csv
import sqlite3
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from io import StringIO
from unittest.mock import patch

from django.contrib.admin.models import LogEntry
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.exceptions import PermissionDenied
from django.core.management import call_command
from django.db import connection
from django.test import Client, TestCase, TransactionTestCase
from django.urls import reverse

from .grade_editor import revision_token, save_admin_grade, snapshot
from .grade_history import history_entries, history_row
from .models import Assessment, Grade, Instructor


def prepare_editors():
    call_command("seed_demo", stdout=StringIO())
    grade = Grade.objects.get(enrollment__offering__course__code="DEMO311")
    admin = get_user_model().objects.create_superuser("correction-admin")
    instructor = get_user_model().objects.create_user("correction-instructor")
    teacher = grade.enrollment.offering.instructor
    teacher.user = instructor
    teacher.save(update_fields=["user"])
    return grade, admin, instructor


def native_payload(client, url, assessment_id, score):
    form = client.get(url).context["form"]
    data = {field.name: field.value() for field in form}
    data[f"score_{assessment_id}"] = score
    return data


def admin_revision(client, url):
    return client.get(url).context["adminform"].form["revision"].value()


def all_records():
    return tuple(list(model.objects.order_by("pk").values()) for model in (Grade, LogEntry))


class StaleAdminGradeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.grade, cls.admin, cls.instructor = prepare_editors()

    def setUp(self):
        self.client.force_login(self.admin)
        self.teacher = Client()
        self.teacher.force_login(self.instructor)
        self.url = reverse("admin:core_grade_change", args=[self.grade.pk])
        self.native = reverse("enrollment_grade_editor", args=[self.grade.enrollment_id])

    def correct_as_instructor(self, score):
        data = native_payload(self.teacher, self.native, self.grade.assessment_id, score)
        self.assertRedirects(self.teacher.post(self.native, data), reverse(
            "enrollment_outcomes", args=[self.grade.enrollment_id]), fetch_redirect_response=False)

    def submit(self, revision, score="65"):
        return self.client.post(self.url, {"revision": revision, "score": score, "_save": "Save"})

    def assert_history(self, expected):
        events = list(history_entries(self.grade.enrollment_id).order_by("pk"))
        self.assertEqual(len(events), len(expected))
        for event, (actor, source, old, new) in zip(events, expected):
            row = history_row(event)
            self.assertEqual((event.object_id, event.user_id, row["source"], row["operation"]),
                             (str(self.grade.pk), actor.pk, source, "change"))
            self.assertEqual((Decimal(row["old"]), Decimal(row["new"])), (old, new))

    def test_stale_form_preserves_newer_grade_audit_and_reports_then_fresh_save(self):
        form = self.client.get(self.url).context["adminform"].form
        self.assertEqual(form["score"].value(), 80)
        other_grades = list(Grade.objects.exclude(pk=self.grade.pk).order_by("pk").values())
        self.correct_as_instructor("75")
        after_instructor = all_records()
        response = self.submit(form["revision"].value())
        self.assertRedirects(response, self.url, fetch_redirect_response=False)
        fresh = self.client.get(self.url)
        self.assertContains(fresh, "Review the current grade below.")
        form = fresh.context["adminform"].form
        self.assertEqual(form["score"].value(), 75)
        self.assertEqual(all_records(), after_instructor)
        first = (self.instructor, "native editor", 80, 75)
        self.assert_history([first])

        args = [self.grade.assessment.offering_id]
        self.assertContains(self.client.get(reverse("offering_report", args=args)),
                            'title="Demo Student, PO1: 75.00%"')
        download = self.client.get(reverse("offering_report_csv", args=args))
        self.assertEqual(download.status_code, 200)
        rows = csv.DictReader(StringIO(download.content.decode("utf-8"), newline=""))
        self.assertEqual([(r["student_number"], r["state"], Decimal(r["score_pct"]),
                           Decimal(r["coverage_pct"])) for r in rows if r["row_type"] == "detail"],
                         [("DEMO001", "full", 75, 100)])

        self.assertRedirects(self.submit(form["revision"].value()), reverse("admin:core_grade_changelist"),
                             fetch_redirect_response=False)
        self.grade.refresh_from_db()
        self.assertEqual(self.grade.score, 65)
        self.assert_history([first, (self.admin, "Django Admin", 75, 65)])
        self.assertEqual(list(Grade.objects.exclude(pk=self.grade.pk).order_by("pk").values()), other_grades)

    def test_missing_malformed_expired_and_wrong_scope_revisions(self):
        second = Assessment.objects.create(offering=self.grade.assessment.offering, name="Second", max_score=100)
        sibling = Grade.objects.create(assessment=second, enrollment=self.grade.enrollment, score=10)
        other_admin = Client()
        other_admin.force_login(get_user_model().objects.create_superuser("other-correction-admin"))
        valid = admin_revision(self.client, self.url)
        with patch("django.core.signing.time.time", return_value=100):
            expired = admin_revision(self.client, self.url)
        tokens = {
            "malformed": "invalid", "altered": valid + "x", "expired": expired,
            "other grade": admin_revision(self.client, reverse("admin:core_grade_change", args=[sibling.pk])),
            "other actor": admin_revision(other_admin, self.url),
            "native form": self.client.get(self.native).context["form"]["revision"].value(),
        }
        before = all_records()
        for case, token in {"missing": None, **tokens}.items():
            with self.subTest(case=case):
                data = {"score": "65", "_save": "Save"}
                if token is not None:
                    data["revision"] = token
                self.assertRedirects(self.client.post(self.url, data), self.url, fetch_redirect_response=False)
                fresh = self.client.get(self.url)
                self.assertContains(fresh, "Nothing was saved.")
                self.assertEqual(fresh.context["adminform"].form["score"].value(), 80)
                self.assertEqual(all_records(), before)

    def test_replay_and_change_back_to_original_invalidate_old_form(self):
        original = admin_revision(self.client, self.url)
        self.correct_as_instructor("75")
        self.correct_as_instructor("80")
        after = all_records()
        self.assertRedirects(self.submit(original), self.url, fetch_redirect_response=False)
        self.assertEqual(all_records(), after)
        fresh = admin_revision(self.client, self.url)
        self.submit(fresh)
        after = all_records()
        self.assertRedirects(self.submit(fresh), self.url, fetch_redirect_response=False)
        self.assertEqual(all_records(), after)

    def test_zero_clear_and_noop(self):
        for score, expected, count in [("0", 0, 1), ("0", 0, 1), ("", None, 2), ("", None, 2)]:
            self.assertRedirects(self.submit(admin_revision(self.client, self.url), score),
                                 reverse("admin:core_grade_changelist"), fetch_redirect_response=False)
            self.grade.refresh_from_db()
            self.assertEqual(self.grade.score, expected)
            self.assertEqual(LogEntry.objects.count(), count)
        rows = [history_row(e) for e in history_entries(self.grade.enrollment_id).order_by("pk")]
        self.assertEqual(Decimal(rows[0]["new"]), 0)
        self.assertEqual(Decimal(rows[1]["old"]), 0)
        self.assertIsNone(rows[1]["new"])

    def test_role_and_record_permissions_are_rechecked(self):
        staff = get_user_model().objects.create_user("legacy-corrector", is_staff=True)
        permission = Permission.objects.get(codename="change_grade")
        staff.user_permissions.add(permission)
        self.client.force_login(staff)
        self.submit(admin_revision(self.client, self.url), "78")
        self.assert_history([(staff, "Django Admin", 80, 78)])
        token = admin_revision(self.client, self.url)
        staff.user_permissions.remove(permission)
        staff.user_permissions.add(Permission.objects.get(codename="view_grade"))
        before = all_records()
        self.assertEqual(self.submit(token).status_code, 403)
        self.assertNotIn("revision", self.client.get(self.url).context["adminform"].form.fields)
        self.assertRedirects(self.teacher.post(self.url, {"score": "65", "revision": token}),
                             reverse("admin:login") + "?next=" + self.url, fetch_redirect_response=False)
        data = native_payload(self.teacher, self.native, self.grade.assessment_id, "70")
        offering = self.grade.assessment.offering
        offering.instructor = Instructor.objects.create(full_name="Other Teacher", email="other@example.invalid")
        offering.save(update_fields=["instructor"])
        self.assertEqual(self.teacher.post(self.native, data).status_code, 404)
        self.assertEqual(all_records(), before)

    def test_admin_service_rejects_assigned_staff_instructor_with_valid_revision(self):
        # Call beneath the Admin site gate with an otherwise valid signed revision.
        self.instructor.is_staff = True
        self.instructor.save(update_fields=["is_staff"])
        enrollment = self.grade.enrollment
        _, _, revision = snapshot(enrollment)
        token = revision_token(enrollment, self.instructor, revision, grade_id=self.grade.pk)
        before = all_records()
        with self.assertRaises(PermissionDenied):
            save_admin_grade(self.grade, self.instructor, Decimal("65"), token)
        self.assertEqual(all_records(), before)

    def test_new_assessment_maximum_invalidates_old_revision(self):
        token = admin_revision(self.client, self.url)
        assessment = self.grade.assessment
        assessment.max_score = 80
        assessment.save(update_fields=["max_score"])
        before = all_records()
        self.assertRedirects(self.submit(token, "60"), self.url, fetch_redirect_response=False)
        response = self.submit(admin_revision(self.client, self.url), "81")
        self.assertFormError(response.context["adminform"].form, "score",
                             "A grade cannot exceed the assessment's maximum score.")
        self.assertEqual(all_records(), before)


class OverlappingAdminCorrectionTests(TransactionTestCase):
    def test_admin_reopens_unchanged_grade_while_another_connection_holds_writer_lock(self):
        if connection.vendor != "sqlite":
            self.skipTest("Exercises SQLite writer locking.")
        grade, admin, _ = prepare_editors()
        self.client.force_login(admin)
        url = reverse("admin:core_grade_change", args=[grade.pk])
        data = {"revision": admin_revision(self.client, url), "score": "65", "_save": "Save"}
        before = all_records()
        # Both connections are controlled by this thread: the lock is acquired
        # before POST and cannot be released early by a worker or a timeout.
        with connection.cursor() as cursor:
            cursor.execute("PRAGMA busy_timeout")
            previous_timeout = cursor.fetchone()[0]
            try:
                cursor.execute("PRAGMA busy_timeout = 100")
                with closing(sqlite3.connect(connection.settings_dict["NAME"], uri=True,
                                             timeout=0.1)) as writer:
                    writer.execute("BEGIN IMMEDIATE")
                    try:
                        response = self.client.post(url, data)
                    finally:
                        writer.rollback()
            finally:
                cursor.execute(f"PRAGMA busy_timeout = {previous_timeout}")
        self.assertRedirects(response, url, fetch_redirect_response=False)
        reopened = self.client.get(url)
        self.assertContains(reopened, "Another grade save overlapped this correction. Nothing was saved.")
        self.assertEqual(reopened.context["adminform"].form["score"].value(), 80)
        self.assertEqual(all_records(), before)

    def test_instructor_and_admin_transactions_share_one_winning_grade_and_audit(self):
        if connection.vendor != "sqlite":
            self.skipTest("Exercises the SQLite writer/snapshot boundary.")
        grade, admin, instructor = prepare_editors()
        self.client.force_login(admin)
        teacher = Client()
        teacher.force_login(instructor)
        admin_url = reverse("admin:core_grade_change", args=[grade.pk])
        admin_data = {"revision": admin_revision(self.client, admin_url), "score": "65", "_save": "Save"}
        native_url = reverse("enrollment_grade_editor", args=[grade.enrollment_id])
        teacher_data = native_payload(teacher, native_url, grade.assessment_id, "75")

        def submit_instructor_correction():
            try:
                with connection.cursor() as cursor:
                    cursor.execute("PRAGMA busy_timeout = 250")
                return teacher.post(native_url, teacher_data)
            finally:
                connection.close()

        competing = []

        def before_admin_update(execute, sql, params, many, context):
            if sql.startswith('UPDATE "core_grade"'):
                # The Admin's transaction has already validated the original revision.
                with ThreadPoolExecutor(max_workers=1) as pool:
                    competing.append(pool.submit(submit_instructor_correction).result(timeout=10))
            return execute(sql, params, many, context)

        with connection.execute_wrapper(before_admin_update):
            response = self.client.post(admin_url, admin_data)
        self.assertEqual(len(competing), 1)
        grade.refresh_from_db()
        event = history_entries(grade.enrollment_id).get()
        row = history_row(event)
        if competing[0].status_code == 302:
            self.assertRedirects(response, admin_url, fetch_redirect_response=False)
            self.assertContains(self.client.get(admin_url), "Another grade save overlapped")
            winner, source, score = instructor, "native editor", 75
        else:
            self.assertContains(competing[0], "Another save is in progress")
            self.assertRedirects(response, reverse("admin:core_grade_changelist"), fetch_redirect_response=False)
            winner, source, score = admin, "Django Admin", 65
        self.assertEqual((grade.score, event.user_id, event.object_id), (score, winner.pk, str(grade.pk)))
        self.assertEqual((row["source"], Decimal(row["old"]), Decimal(row["new"])), (source, 80, score))
