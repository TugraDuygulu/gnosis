"""The grade must belong to the target offered on the original Admin form."""

import sqlite3
from contextlib import closing
from decimal import Decimal
from io import StringIO
from unittest.mock import patch

from django.contrib.admin.models import LogEntry
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import connection, transaction
from django.test import Client, TestCase, TransactionTestCase
from django.urls import reverse

from .grade_history import history_entries, history_row
from .models import Assessment, CourseOffering, Enrollment, Grade, Student


def fixture():
    call_command("seed_pilot", stdout=StringIO())
    offering = CourseOffering.objects.get(course__code="PILOT311")
    learner = Student.objects.create(student_number="PILOT003", full_name="Pilot C",
                                     program=offering.po_framework.program)
    return (get_user_model().objects.create_superuser("creator"),
            Enrollment.objects.create(student=learner, offering=offering),
            offering.assessments.get(name="Project"))


def add_data(client, enrollment, assessment, score="20"):
    page = client.get(reverse("admin:core_grade_add"))
    form = page.context["adminform"].form
    data = {field.name: field.value() for field in form.hidden_fields()}
    return dict(data, enrollment=enrollment.pk, assessment=assessment.pk, score=score, _save="Save")


def records():
    return tuple(list(model.objects.order_by("pk").values()) for model in (Grade, LogEntry))


class GradeAddTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin, cls.row, cls.project = fixture()
        cls.d = Student.objects.create(student_number="PILOT004", full_name="Pilot D",
                                       program=cls.row.student.program)

    def setUp(self):
        self.url = reverse("admin:core_grade_add")
        self.client.force_login(self.admin)
        self.data = add_data(self.client, self.row, self.project)

    def rejected(self, data):
        before = records()
        response = self.client.post(self.url, data, follow=True)
        self.assertEqual(records(), before)
        self.assertContains(response, "Nothing was saved")
        self.assertNotContains(response, "was added successfully")

    def created(self, data, learner, expected):
        self.assertEqual(self.client.post(self.url, data).status_code, 302)
        grade = Grade.objects.get(enrollment=self.row, assessment=self.project)
        self.assertEqual((grade.enrollment.student, grade.score), (learner, expected))
        event = history_entries(self.row.pk).get()
        self.assertEqual((event.user_id, event.object_id), (self.admin.pk, str(grade.pk)))
        row = history_row(event)
        self.assertEqual((row["source"], row["operation"], row["assessment"], row["old"]),
                         ("Django Admin", "create", "Project", None))
        self.assertEqual(Decimal(row["new"]) if row["new"] is not None else None, expected)

    def test_reassignment_rejects_original_form_then_fresh_add_is_deliberate(self):
        second = Client()
        second.force_login(get_user_model().objects.create_superuser("second"))
        result = second.post(reverse("admin:core_enrollment_change", args=[self.row.pk]), {
            "student": self.d.pk, "offering": self.row.offering_id, "status": "active", "_save": "Save",
        })
        self.assertEqual(result.status_code, 302)
        self.row.refresh_from_db()
        self.assertEqual(self.row.student, self.d)
        self.rejected(self.data)
        self.created(add_data(self.client, self.row, self.project), self.d, 20)

    def test_changed_offering_label_and_student_number_invalidate_the_displayed_choices(self):
        for obj, field, value in [(self.row.offering, "section", "C2"),
                                  (self.row.student, "student_number", "PILOT099")]:
            with self.subTest(field=field), transaction.atomic():
                setattr(obj, field, value)
                obj.save(update_fields=[field])
                self.rejected(self.data)
                transaction.set_rollback(True)

    def test_both_parents_can_move_together_but_old_form_cannot_follow_them(self):
        other = CourseOffering.objects.get(course__code="PILOT321")
        extra = Assessment.objects.create(offering=self.row.offering, name="Extra", max_score=40,
                                          course_grade_weight=0)
        pending = add_data(self.client, self.row, extra)
        self.row.offering = extra.offering = other
        self.row.save()
        extra.save()
        self.rejected(pending)

    def test_renamed_or_reweighted_maximum_rejected_even_when_score_still_fits(self):
        for field, value in (("name", "Different"), ("max_score", 60)):
            with self.subTest(field=field), transaction.atomic():
                setattr(self.project, field, value)
                self.project.save(update_fields=[field])
                self.rejected(self.data)
                transaction.set_rollback(True)

    def test_invalid_score_redisplay_is_bound_to_the_redisplayed_learner(self):
        # Move an unselected enrollment while the form is open. It can
        # become the chosen one on a second attempt after a field error.
        student = self.row.student
        self.row.student = self.d
        self.row.save()
        other = self.row.offering.enrollments.get(student__student_number="PILOT002")
        page = self.client.post(self.url, dict(self.data, enrollment=other.pk, score="7e"))
        form = page.context["adminform"].form
        self.assertTrue(form["score"].errors)
        self.assertIn(self.d.student_number, str(form["enrollment"]))
        retry = {field.name: field.value() for field in form.hidden_fields()}
        self.row.student = student
        self.row.save()
        self.rejected({**self.data, **retry})

    def test_grade_add_choices_cannot_be_relabelled_by_admin_edit_popups(self):
        page = self.client.get(self.url)
        for field in ("enrollment", "assessment"):
            self.assertNotContains(page, f'id="change_id_{field}"')
        self.assertContains(page, "max 50.00")
        self.assertEqual(self.client.get(reverse(
            "admin:core_enrollment_change", args=[self.row.pk],
        )).status_code, 200)

    def test_cancel_and_unrelated_setup_do_not_prevent_ordinary_first_grade(self):
        self.client.get(reverse("admin:core_grade_changelist"))
        self.assertFalse(self.row.grades.exists())
        self.assertFalse(history_entries(self.row.pk).exists())
        data = add_data(self.client, self.row, self.project)
        Enrollment.objects.create(student=self.d, offering=self.row.offering)
        self.created(data, self.row.student, 20)

    def test_competing_first_grade_and_repeated_submission_leave_one_event(self):
        other = Client()
        creator = get_user_model().objects.create_superuser("other")
        other.force_login(creator)
        earlier = add_data(other, self.row, self.project, "19")
        self.created(self.data, self.row.student, 20)
        before = records()
        for who, data in ((other, earlier), (self.client, self.data)):
            response = who.post(self.url, data, follow=True)
            self.assertEqual(records(), before)
            self.assertContains(response, "Nothing was saved")

    def test_replay_after_later_delete_cannot_recreate_a_grade(self):
        self.created(self.data, self.row.student, 20)
        url = reverse("admin:core_grade_delete", args=[self.row.grades.get().pk])
        token = self.client.get(url).context["delete_revision"]
        self.assertEqual(self.client.post(url, {"post": "yes", "delete_revision": token}).status_code, 302)
        self.assertFalse(self.row.grades.exists())
        self.rejected(self.data)

    def test_blank_zero_and_exactly_one_score(self):
        for fields in ({}, {"score": ["7e", ""]}, {"score": ["5", "7"]}):
            with self.subTest(fields=fields), transaction.atomic():
                data = self.data.copy()
                del data["score"]
                before = records()
                response = self.client.post(self.url, {**data, **fields})
                self.assertEqual(records(), before)
                self.assertTrue(response.context["adminform"].form["score"].errors)
                transaction.set_rollback(True)
        for raw, expected in (("0", 0), ("", None), ("2,5", Decimal("2.5"))):
            with self.subTest(raw=raw), transaction.atomic():
                self.created(dict(self.data, score=raw), self.row.student, expected)
                transaction.set_rollback(True)

    def test_old_form_and_duplicate_inputs_are_rejected(self):
        old = {k: v for k, v in self.data.items() if k in ("enrollment", "assessment", "score", "_save")}
        self.rejected(old)
        for key in ("enrollment", "assessment", "choice_revision"):
            with self.subTest(key=key):
                self.rejected({**self.data, key: [self.data[key], self.data[key]]})

    def test_wrong_editor_tampering_expiry_and_lost_permission(self):
        self.rejected(dict(self.data, choice_revision="invalid"))
        with patch("django.core.signing.time.time", return_value=1):
            expired = add_data(self.client, self.row, self.project)
        self.rejected(expired)
        self.client.force_login(get_user_model().objects.create_superuser("another"))
        self.rejected(self.data)
        self.admin.is_superuser = False
        self.admin.save()
        self.client.force_login(self.admin)
        before = records()
        self.assertEqual(self.client.post(self.url, self.data).status_code, 403)
        self.assertEqual(before, records())

    def test_failed_history_rolls_back_created_grade(self):
        before = records()
        with patch("core.admin.record_grade_change", side_effect=RuntimeError("History unavailable")):
            with self.assertRaisesMessage(RuntimeError, "History unavailable"):
                self.client.post(self.url, self.data)
        self.assertEqual(records(), before)


class GradeAddContentionTests(TransactionTestCase):
    def test_competing_sqlite_writer_rolls_back_and_allows_fresh_retry(self):
        if connection.vendor != "sqlite":
            self.skipTest("Exercises SQLite writer locking.")
        editor, row, assessment = fixture()
        self.client.force_login(editor)
        url = reverse("admin:core_grade_add")
        data = add_data(self.client, row, assessment)
        before = records()
        with connection.cursor() as cursor:
            cursor.execute("PRAGMA busy_timeout")
            prior = cursor.fetchone()[0]
            try:
                cursor.execute("PRAGMA busy_timeout=100")
                with closing(sqlite3.connect(connection.settings_dict["NAME"], uri=True, timeout=0.1)) as writer:
                    writer.execute("BEGIN IMMEDIATE")
                    try:
                        response = self.client.post(url, data)
                    finally:
                        writer.rollback()
            finally:
                cursor.execute(f"PRAGMA busy_timeout={prior}")
        self.assertRedirects(response, url, fetch_redirect_response=False)
        self.assertEqual(before, records())
        retry = self.client.get(url)
        self.assertContains(retry, "Another grade save overlapped")
        self.assertContains(retry, "Nothing was saved")
        self.assertNotContains(retry, "was added successfully")
        self.assertEqual(self.client.post(url, add_data(self.client, row, assessment)).status_code, 302)
        self.assertEqual(row.grades.get().score, 20)
        self.assertEqual(history_entries(row.pk).count(), 1)
