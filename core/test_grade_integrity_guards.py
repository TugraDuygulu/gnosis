"""Evidence ownership and revision-checked deletion through actual Admin forms."""

import csv
import json
import re
from decimal import Decimal
from io import StringIO
from unittest.mock import patch

from django.contrib.admin.models import LogEntry
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse

from .access import COORDINATOR_GROUP
from .grade_history import history_entries, history_row, record_grade_change
from .models import (
    Assessment, AssessmentLOMapping, CourseCurriculum, CourseOffering, Enrollment,
    Grade, GradeImportReceipt, Instructor, LearningOutcome, Student,
)


def records():
    return tuple(list(model.objects.order_by("pk").values()) for model in (
        Enrollment, CourseOffering, CourseCurriculum, Assessment, LearningOutcome,
        AssessmentLOMapping, Grade, LogEntry, GradeImportReceipt,
    ))


class PilotAdminCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_pilot", stdout=StringIO())
        cls.offering = CourseOffering.objects.get(course__code="PILOT311")
        cls.other = CourseOffering.objects.get(course__code="PILOT321")
        cls.enrollment = cls.offering.enrollments.get(student__student_number="PILOT002")
        cls.project = cls.offering.assessments.get(name="Project")
        users = get_user_model().objects
        cls.admin = users.create_superuser("pilot-admin")
        cls.teacher = users.create_user("teacher")
        instructor = cls.offering.instructor
        instructor.user = cls.teacher
        instructor.save()
        cls.student = cls.enrollment.student
        cls.student.user = users.create_user("student-b")
        cls.student.save()
        cls.third = Student.objects.create(student_number="PILOT003", full_name="Student C",
                                           program=cls.student.program, user=users.create_user("student-c"))

    def setUp(self):
        self.client.force_login(self.admin)
        self.instructor = Client()
        self.instructor.force_login(self.teacher)
        self.correct("20")
        self.grade = self.enrollment.grades.get(assessment=self.project)
        self.sibling = self.enrollment.grades.get(assessment__name="Midterm")
        self.assertEqual((self.grade.score, self.sibling.score), (20, 70))

    def correct(self, score):
        url = reverse("enrollment_grade_editor", args=[self.enrollment.pk])
        data = {f.name: f.value() if f.value() is not None else ""
                for f in self.instructor.get(url).context["form"]}
        data[f"score_{self.project.pk}"] = score
        self.assertEqual(self.instructor.post(url, data).status_code, 302)

    def outcomes(self):
        url = reverse("enrollment_outcomes", args=[self.enrollment.pk])
        learner = Client()
        learner.force_login(self.third.user)
        self.assertEqual(learner.get(url).status_code, 404)
        learner.force_login(self.student.user)
        detail = learner.get(url)
        self.assertContains(detail, "Project")
        lo = [(x["outcome"].code, x["score"], x["coverage"]) for x in detail.context["lo_results"]]
        args = [self.offering.pk]
        report = self.client.get(reverse("offering_report", args=args))
        self.assertContains(report, "Pilot Student B")
        download = self.client.get(reverse("offering_report_csv", args=args))
        self.assertEqual(download.status_code, 200)
        rows = csv.DictReader(StringIO(download.content.decode(), newline=""))
        csv_data = [(r["student_number"], r["outcome_code"], r["state"], r["score_pct"], r["coverage_pct"])
                    for r in rows if r["row_type"] == "detail"]
        return lo, report.context["report"].details, csv_data


class ParentGuardTests(PilotAdminCase):
    def change(self, obj, site="admin", **edits):
        url = reverse(f"{site}:core_{obj._meta.model_name}_change", args=[obj.pk])
        form = self.client.get(url).context["adminform"].form
        data = {f.name: f.value() if f.value() is not None else "" for f in form}
        self.assertTrue(edits.keys() <= data.keys())
        return self.client.post(url, {**data, **edits, "_save": "Save"})

    def rejected(self, obj, field, value, site="admin"):
        before = records()
        scores = self.outcomes()
        self.assertEqual(scores[0][0], ("LO1", 58, 100))
        self.assertEqual(history_entries(self.enrollment.pk).get().user, self.teacher)
        response = self.change(obj, site, **{field: value})
        self.assertEqual(records(), before)
        self.assertEqual(response.status_code, 200)
        self.assertIn(field, response.context["adminform"].form.errors)
        for child in [*Grade.objects.all(), *AssessmentLOMapping.objects.all()]:
            child.full_clean()
        self.assertEqual(self.outcomes(), scores)

    def test_enrollment_reassignment_keeps_grades_and_history_with_original_learner(self):
        self.rejected(self.enrollment, "student", self.third.pk)

    def test_assessment_move_in_admin(self):
        self.rejected(self.project, "offering", self.other.pk)

    def test_assessment_move_in_academic_configuration(self):
        self.rejected(self.project, "offering", self.other.pk, "academic_admin")

    def test_offering_cannot_switch_curricula_under_existing_mappings(self):
        curriculum = CourseCurriculum.objects.create(course=self.offering.course, version_number=2)
        self.rejected(self.offering, "curriculum", curriculum.pk)

    def test_mapped_outcome_cannot_switch_curricula(self):
        curriculum = CourseCurriculum.objects.create(course=self.offering.course, version_number=2)
        self.rejected(self.offering.curriculum.learning_outcomes.first(), "curriculum", curriculum.pk, "academic_admin")

    def test_curriculum_cannot_move_out_from_under_offering(self):
        curriculum = self.offering.curriculum
        curriculum.course = self.other.course
        curriculum.version_number = 2
        with self.assertRaises(ValidationError):
            curriculum.save()

    def test_mapping_only_requires_matching_curriculum_but_allows_compatible_ungraded_move(self):
        mapped = Assessment.objects.create(offering=self.offering, name="Extra", max_score=20)
        mapping = AssessmentLOMapping.objects.create(
            assessment=mapped, learning_outcome=self.offering.curriculum.learning_outcomes.first(), weight=5,
        )
        response = self.change(mapped, offering=self.other.pk)
        self.assertEqual(response.status_code, 200)
        self.assertIn("offering", response.context["adminform"].form.errors)
        sibling = CourseOffering.objects.create(
            course=self.offering.course, curriculum=self.offering.curriculum,
            instructor=self.offering.instructor, year=2026, term="Fall", section="B",
        )
        self.assertEqual(self.change(mapped, offering=sibling.pk).status_code, 302)
        mapped.refresh_from_db()
        self.assertEqual(mapped.offering, sibling)
        mapping.refresh_from_db()
        mapping.full_clean()

    def test_history_only_and_missing_grade_are_distinct_from_unused_setup(self):
        # Clearing retains a NULL grade. Even deleting all the rows retains their audit history.
        self.correct("")
        self.assertIsNone(Grade.objects.get(pk=self.grade.pk).score)
        self.enrollment.grades.exclude(pk=self.grade.pk).delete()
        self.enrollment.student = self.third
        with self.assertRaises(ValidationError):
            self.enrollment.save()
        self.enrollment.grades.all().delete()
        self.assertTrue(history_entries(self.enrollment.pk).exists())
        with self.assertRaises(ValidationError):
            self.enrollment.save(update_fields=["student_id"])
        self.project.grades.all().delete()
        self.project.lo_mappings.all().delete()
        self.project.offering = self.other
        with self.assertRaises(ValidationError):
            self.project.save(update_fields=["offering"])

    def test_save_rechecks_after_validation_and_rejects_stale_cached_children(self):
        temp = Assessment.objects.create(offering=self.offering, max_score=10, name="Unused")
        pending = Grade(assessment=temp, enrollment=self.enrollment, score=0)
        moved = Assessment.objects.get(pk=temp.pk)
        moved.offering = self.other
        moved.full_clean()
        pending.save()
        with self.assertRaises(ValidationError):
            moved.save()
        extra = Enrollment.objects.create(offering=self.other, student=self.third)
        stale = Grade(enrollment=extra, assessment=self.other.assessments.first(), score=1)
        reloaded = Enrollment.objects.get(pk=extra.pk)
        reloaded.offering = self.offering
        reloaded.save()
        with self.assertRaises(ValidationError):
            stale.save()
        lo = self.offering.curriculum.learning_outcomes.first()
        unused = Assessment.objects.create(offering=self.offering, max_score=50, name="Unmapped")
        mapping = AssessmentLOMapping(assessment=unused, learning_outcome=lo, weight=1)
        changed = Assessment.objects.get(pk=unused.pk)
        changed.offering = self.other
        changed.save()
        with self.assertRaises(ValidationError):
            mapping.save()

    def test_metadata_assignment_and_safe_setup_allowed(self):
        new = Instructor.objects.create(full_name="Other Pilot", email="other@example.invalid")
        self.assertEqual(self.change(self.offering, status="active", instructor=new.pk).status_code, 302)
        self.assertEqual(self.change(self.project, name="Project revised").status_code, 302)
        self.assertEqual(self.change(self.enrollment, status="withdrawn").status_code, 302)
        self.offering.refresh_from_db()
        self.enrollment.refresh_from_db()
        self.project.refresh_from_db()
        self.assertEqual((self.offering.status, self.offering.instructor, self.enrollment.status, self.project.name),
                         ("active", new, "withdrawn", "Project revised"))
        coordinator = get_user_model().objects.create_user("coordinator")
        coordinator.groups.add(Group.objects.create(name=COORDINATOR_GROUP))
        self.client.force_login(coordinator)
        url = reverse("academic_admin:core_assessment_change", args=[self.project.pk])
        self.assertNotIn("offering", self.client.get(url).context["adminform"].form.fields)
        self.client.post(url, {"name": "Allowed", "course_grade_weight": 60, "offering": self.other.pk})
        self.project.refresh_from_db()
        self.assertEqual((self.project.name, self.project.offering), ("Allowed", self.offering))


class DeleteGuardTests(PilotAdminCase):
    def confirmation(self, bulk):
        if bulk:
            url = reverse("admin:core_grade_changelist")
            data = {"action": "delete_selected", "_selected_action": [self.grade.pk, self.sibling.pk]}
            page = self.client.post(url, data)
            self.assertContains(page, "70.00")
        else:
            url = reverse("admin:core_grade_delete", args=[self.grade.pk])
            data = {}
            page = self.client.get(url)
        self.assertContains(page, "20.00")
        self.assertContains(page, "cancel-link")
        data.update(re.findall(r'name="(delete_revision)" value="([^"]+)"', page.content.decode()))
        return url, {**data, "post": "yes"}

    def assert_rejected(self, url, data):
        before = records()
        outcomes = self.outcomes()
        response = self.client.post(url, data, follow=True)
        self.assertEqual(records(), before)
        self.assertContains(response, "Nothing was deleted")
        self.assertEqual(self.outcomes(), outcomes)

    def changed_confirmation(self, bulk, restore=False):
        url, data = self.confirmation(bulk)
        n = history_entries(self.enrollment.pk).count()
        self.correct("33")
        if restore:
            self.correct("20")
        self.assertEqual(Grade.objects.get(pk=self.grade.pk).score, 20 if restore else 33)
        self.assertEqual(history_entries(self.enrollment.pk).count(), n + (2 if restore else 1))
        self.assert_rejected(url, data)

    def test_single_cannot_delete_newer_correction(self):
        self.changed_confirmation(False)

    def test_bulk_cannot_delete_newer_correction_or_unmodified_sibling(self):
        self.changed_confirmation(True)

    def test_single_rejects_aba(self):
        self.changed_confirmation(False, restore=True)

    def test_bulk_rejects_aba(self):
        self.changed_confirmation(True, restore=True)

    def test_assessment_changes_invalidate_single_and_bulk_delete(self):
        single = self.confirmation(False)
        self.project.name = "Project revised"
        self.project.save(update_fields=["name"])
        self.assert_rejected(*single)
        bulk = self.confirmation(True)
        self.project.max_score = 100
        self.project.save(update_fields=["max_score"])
        self.assert_rejected(*bulk)

    def test_fresh_popup_returns_the_deleted_grade_id(self):
        url = reverse("admin:core_grade_delete", args=[self.grade.pk])
        page = self.client.get(url, {"_popup": "1"})
        self.assertContains(page, 'name="_popup"')
        response = self.client.post(url, {
            "post": "yes", "_popup": "1", "delete_revision": page.context["delete_revision"],
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(json.loads(response.context["popup_response_data"]),
                         {"action": "delete", "value": str(self.grade.pk)})
        self.assertFalse(Grade.objects.filter(pk=self.grade.pk).exists())
        self.assertTrue(Grade.objects.filter(pk=self.sibling.pk).exists())
        self.assertEqual(history_row(history_entries(self.enrollment.pk).first())["operation"], "delete")

    def test_repeating_a_fully_deleted_batch_warns_without_relogging(self):
        url, data = self.confirmation(True)
        self.assertEqual(self.client.post(url, data).status_code, 302)
        self.assertFalse(self.enrollment.grades.exists())
        self.assert_rejected(url, data)

    def test_changed_selection(self):
        url, data = self.confirmation(True)
        self.assert_rejected(url, {**data, "_selected_action": [self.grade.pk]})

    def test_select_across_confirms_exact_ids_and_cannot_silently_expand(self):
        url = reverse("admin:core_grade_changelist")
        response = self.client.post(url, {
            "action": "delete_selected", "_selected_action": [self.grade.pk], "select_across": "1",
        })
        ids = re.findall(r'name="_selected_action" value="([0-9]+)"', response.content.decode())
        self.assertCountEqual(ids, [str(pk) for pk in Grade.objects.values_list("pk", flat=True)])
        data = {"action": "delete_selected", "_selected_action": ids, "post": "yes"}
        data.update(re.findall(r'name="(delete_revision)" value="([^"]+)"', response.content.decode()))
        self.assert_rejected(url, {**data, "_selected_action": [*ids, "999999"]})
        extra = Assessment.objects.create(offering=self.offering, name="New", max_score=10)
        survivor = Grade.objects.create(enrollment=self.enrollment, assessment=extra, score=0)
        self.assert_rejected(url, {**data, "select_across": "1"})
        self.assertEqual(self.client.post(url, data).status_code, 302)
        self.assertEqual(Grade.objects.get(), survivor)

    def test_disappearing_grade(self):
        url, data = self.confirmation(True)
        Grade.objects.get(pk=self.grade.pk).delete()
        self.assert_rejected(url, data)

    def test_missing_tampered_wrong_actor_and_expired_confirmation(self):
        url, data = self.confirmation(False)
        self.assert_rejected(url, {"post": "yes"})
        self.assert_rejected(url, {**data, "delete_revision": data["delete_revision"] + "x"})
        with patch("django.core.signing.time.time", return_value=100):
            _, expired = self.confirmation(False)
        self.assert_rejected(url, expired)
        self.client.force_login(get_user_model().objects.create_superuser("other-admin"))
        self.assert_rejected(url, data)

    def test_cancel_then_fresh_batch_and_rollback_at_second_log(self):
        before = records()
        self.confirmation(False)
        url, data = self.confirmation(True)
        self.client.get(url)
        self.assertEqual(records(), before)
        calls = []

        def fail_second(*args, **kwargs):
            calls.append(args[1].pk)
            if len(calls) == 2:
                raise RuntimeError("Audit write failed")
            return record_grade_change(*args, **kwargs)

        with patch("core.admin.record_grade_change", side_effect=fail_second):
            with self.assertRaisesRegex(RuntimeError, "Audit write failed"):
                self.client.post(url, data)
        self.assertCountEqual(calls, data["_selected_action"])
        self.assertEqual(records(), before)
        self.assertEqual(self.client.post(url, data).status_code, 302)
        self.assertFalse(self.enrollment.grades.exists())
        rows = [history_row(entry) for entry in history_entries(self.enrollment.pk)[:2]]
        self.assertCountEqual([(r["actor"], r["operation"], Decimal(r["old"])) for r in rows],
                              [(self.admin.username, "delete", 20), (self.admin.username, "delete", 70)])
