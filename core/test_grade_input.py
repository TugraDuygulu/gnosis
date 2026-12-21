"""Grade input must preserve unfinished numbers until server validation."""

import re
from decimal import Decimal
from io import StringIO
from unittest.mock import patch

from django.contrib.admin.models import LogEntry
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import transaction
from django.test import TestCase
from django.urls import reverse

from core.models import CourseOffering, Grade, GradeImportReceipt


class GradeInputTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_pilot", stdout=StringIO())
        cls.course = CourseOffering.objects.get(course__code="PILOT311")
        cls.a = cls.course.enrollments.get(student__student_number="PILOT001")
        cls.b = cls.course.enrollments.get(student__student_number="PILOT002")
        cls.mid = cls.course.assessments.get(name="Midterm")
        cls.project = cls.course.assessments.get(name="Project")
        cls.grade = Grade.objects.get(enrollment=cls.b, assessment=cls.mid)
        cls.teacher = get_user_model().objects.create_user("assigned-instructor")
        instructor = cls.course.instructor
        instructor.user = cls.teacher
        instructor.save(update_fields=["user"])
        cls.admin = get_user_model().objects.create_superuser("grade-admin")

    @staticmethod
    def records():
        return tuple(list(model.objects.order_by("pk").values())
                     for model in (Grade, LogEntry, GradeImportReceipt))

    def test_grade_inputs_are_text_even_when_javascript_is_disabled(self):
        # A browser can submit a NumberInput containing "7e" as an empty string.
        # Posting "7e" from the Django client alone misses this failure mode.
        for user, url, name in [
            (self.teacher, reverse("enrollment_grade_editor", args=[self.b.pk]), f"score_{self.mid.pk}"),
            (self.teacher, reverse("offering_gradebook", args=[self.course.pk]),
             f"e{self.b.pk}-score_{self.mid.pk}"),
            (self.admin, reverse("admin:core_grade_add"), "score"),
            (self.admin, reverse("admin:core_grade_change", args=[self.grade.pk]), "score"),
        ]:
            with self.subTest(url=url):
                self.client.force_login(user)
                response = self.client.get(url)
                inputs = re.findall(rf'<input\b[^>]* name="{name}"[^>]*>', response.content.decode())
                self.assertEqual(len(inputs), 1)
                self.assertIn('type="text"', inputs[0])
                self.assertIn('inputmode="decimal"', inputs[0])

    def test_unfinished_score_rejects_other_student_edit_and_retains_raw_values(self):
        self.client.force_login(self.teacher)
        url = reverse("offering_gradebook", args=[self.course.pk])
        data = {field.html_name: "" if field.value() is None else str(field.value())
                for row in self.client.get(url).context["rows"] for field in row["form"]}
        other = f"e{self.a.pk}-score_{self.project.pk}"
        target = f"e{self.b.pk}-score_{self.mid.pk}"
        self.assertEqual((data[other], data[target]), ("40.00", "70.00"))
        before = self.records()
        for raw in ("7e", "-", "7.", "7,", " ", "1_0", "1,000", "7,1.2", "1e-3"):
            with self.subTest(raw=raw), transaction.atomic():
                response = self.client.post(url, {**data, other: "45", target: raw})
                self.assertEqual(self.records(), before)
                self.assertContains(response, "Nothing was saved")
                self.assertContains(response, f'value="{raw}"')
                self.assertContains(response, 'value="45"')

    def test_decimal_separator_and_valid_numbers_survive_the_editor(self):
        self.client.force_login(self.teacher)
        url = reverse("enrollment_grade_editor", args=[self.b.pk])
        for raw, expected in [("7,25", "7.25"), ("+8.50", "8.5"), (".5", "0.5"), ("4e1", "40")]:
            with self.subTest(raw=raw), transaction.atomic():
                form = self.client.get(url).context["form"]
                data = {field.name: "" if field.value() is None else str(field.value()) for field in form}
                data[f"score_{self.mid.pk}"] = raw
                self.assertEqual(self.client.post(url, data).status_code, 302)
                self.grade.refresh_from_db()
                self.assertEqual(self.grade.score, Decimal(expected))

    def test_admin_rejects_partial_numbers_and_accepts_decimal_comma(self):
        self.client.force_login(self.admin)
        url = reverse("admin:core_grade_change", args=[self.grade.pk])
        form = self.client.get(url).context["adminform"].form
        data = {"revision": form["revision"].value(), "_save": "Save"}
        before = self.records()
        for raw in ("7e", "-", "7,", "1,000"):
            with self.subTest(raw=raw), transaction.atomic():
                response = self.client.post(url, {**data, "score": raw})
                self.assertEqual(self.records(), before)
                self.assertTrue(response.context["adminform"].form["score"].errors)
                self.assertContains(response, f'value="{raw}"')
        self.assertEqual(self.client.post(url, {**data, "score": "7,5"}).status_code, 302)
        self.grade.refresh_from_db()
        self.assertEqual(self.grade.score, Decimal("7.5"))
        self.assertEqual(LogEntry.objects.count(), 1)

    def test_admin_clear_requires_one_explicit_score(self):
        self.client.force_login(self.admin)
        url = reverse("admin:core_grade_change", args=[self.grade.pk])
        form = self.client.get(url).context["adminform"].form
        data = {"revision": form["revision"].value(), "_save": "Save"}
        before = self.records()
        for fields in ({}, {"score": ["7e", ""]}):
            with self.subTest(fields=fields), transaction.atomic():
                response = self.client.post(url, {**data, **fields})
                self.assertEqual(self.records(), before)
                self.assertTrue(response.context["adminform"].form["score"].errors)

    def test_pre_upgrade_number_input_cannot_clear_a_grade_from_an_old_tab(self):
        self.client.force_login(self.teacher)
        url = reverse("offering_gradebook", args=[self.course.pk])
        # The old form could have sent 7e and an intentional clear identically.
        with patch("core.grade_editor.SALT", "gnosis.enrollment-grade-editor.v1"):
            data = {field.html_name: "" if field.value() is None else str(field.value())
                    for row in self.client.get(url).context["rows"] for field in row["form"]}
        data[f"e{self.a.pk}-score_{self.project.pk}"] = "45"
        data[f"e{self.b.pk}-score_{self.mid.pk}"] = ""
        before = self.records()
        response = self.client.post(url, data)
        self.assertEqual(self.records(), before)
        self.assertContains(response, "invalid or expired")
        self.assertContains(response, "Reload grades")
