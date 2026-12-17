import re
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse

from core.models import (Assessment, Course, CourseCurriculum, CourseOffering, Enrollment, Grade, Instructor,
                         POFramework, Program, Student)
from core.services.student_po_calculator import calculate_student_po_achievement


class ProgramOverviewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_pilot", stdout=StringIO())
        cls.framework = POFramework.objects.get(program__code="PILOT")
        cls.user = get_user_model().objects.create_user(username="head", is_staff=True)

    def setUp(self):
        self.client.force_login(self.user)
        self.url = reverse("program_overview") + f"?framework={self.framework.pk}"

    def test_averages_match_the_student_calculator(self):
        response = self.client.get(self.url)
        self.assertContains(response, "Pilot Student A")
        self.assertContains(response, "Pilot Student B")
        po3 = self.framework.program_outcomes.get(code="PO3")
        scores = [
            calculate_student_po_achievement(student, po3)["score"]
            for student in Student.objects.filter(program=self.framework.program)
        ]
        scores = [score for score in scores if score is not None]
        item = next(row for row in response.context["summary"] if row["outcome"] == po3)
        self.assertEqual(item["scored"], len(scores))
        self.assertEqual(item["average"], sum(scores) / len(scores))

    def test_unmeasured_outcomes_have_no_average_and_missing_grades_are_counted(self):
        response = self.client.get(self.url)
        po11 = next(row for row in response.context["summary"] if row["outcome"].code == "PO11")
        self.assertIsNone(po11["average"])
        expected = sum(row["expected"] - row["graded"] for row in response.context["classes"])
        self.assertEqual(response.context["missing_total"], expected)
        self.assertGreaterEqual(expected, 1)  # Pilot Student A's Lab is ungraded

    def test_staff_only(self):
        self.assertEqual(Client().get(self.url).status_code, 302)
        self.assertContains(self.client.get(reverse("student_list")), reverse("program_overview"))


class GradingProgressTests(TestCase):
    """#55: a class with nothing to grade is never reported as done, and never makes "All grades are in"."""

    @classmethod
    def setUpTestData(cls):
        program = Program.objects.create(code="PROG", name="Progress Program")
        cls.framework = POFramework.objects.create(program=program, version_number=1)
        instructor = Instructor.objects.create(full_name="Progress Instructor", email="progress@example.invalid")
        student = Student.objects.create(program=program, full_name="Progress Student", student_number="PRG001")

        def offering(code, enrolled=True):
            course = Course.objects.create(code=code, title=f"{code} course", credits=3)
            item = CourseOffering.objects.create(
                course=course, curriculum=CourseCurriculum.objects.create(course=course, version_number=1),
                instructor=instructor, po_framework=cls.framework, year=2026, term="Fall")
            return item, enrolled and Enrollment.objects.create(offering=item, student=student)

        cls.unset, _ = offering("NOSET101")  # an active student, no assessments yet
        cls.missing, cls.missing_enrollment = offering("MISS101")
        cls.quiz = Assessment.objects.create(offering=cls.missing, name="Quiz", max_score=100)
        cls.graded, enrollment = offering("ZERO101")
        Grade.objects.create(enrollment=enrollment, score=0,  # a real 0 is a recorded grade
                             assessment=Assessment.objects.create(offering=cls.graded, name="Quiz", max_score=100))
        cls.empty, _ = offering("EMPTY101", enrolled=False)
        cls.user = get_user_model().objects.create_user(username="progress-head", is_staff=True)

    def setUp(self):
        self.client.force_login(self.user)

    def overview(self, offering=None):
        query = {"framework": self.framework.pk, **({"offering": offering.pk} if offering else {})}
        return self.client.get(reverse("program_overview"), query)

    def label(self, response, code):
        return re.search(rf'<b>{code}</b>.*?<span class="g( warn)?">([^<]*)</span>', response.content.decode(), re.S)

    def test_each_class_states_what_is_left(self):
        everyone = self.overview()
        labels = {code: self.label(everyone, code).groups() for code in ("NOSET101", "MISS101", "ZERO101", "EMPTY101")}
        self.assertEqual(labels, {"NOSET101": (" warn", "No assessments"), "MISS101": (" warn", "1 missing"),
                                  "ZERO101": (None, "Done"), "EMPTY101": (None, "No students")})
        self.assertContains(everyone, "across 4 classes; 1 class has no assessments yet")
        # Grading the last missing quiz leaves only the class without assessments: still not "All grades are in".
        Grade.objects.create(enrollment=self.missing_enrollment, assessment=self.quiz, score=55)
        graded = self.overview()
        self.assertEqual(graded.context["missing_total"], 0)
        self.assertContains(graded, "1 class has no assessments yet")
        self.assertNotContains(graded, "All grades are in")
        self.assertEqual(self.label(graded, "MISS101").groups(), (None, "Done"))

    def test_one_class_at_a_time(self):
        for offering, label, summary in (
            (self.unset, (" warn", "No assessments"), "NOSET101 has no assessments yet"),
            (self.missing, (" warn", "1 missing"), "in MISS101"),
            (self.graded, (None, "Done"), "All grades are in"),
            (self.empty, (None, "No students"), "No grades to enter yet"),
        ):
            with self.subTest(offering.course.code):
                response = self.overview(offering)
                self.assertEqual(self.label(response, offering.course.code).groups(), label)
                self.assertContains(response, f'<div class="d">{summary}</div>', html=True)
                if offering != self.graded:
                    self.assertNotContains(response, "All grades are in")
