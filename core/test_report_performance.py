"""Query growth and full-precision calculator parity on the shared Sprint 4 fixture."""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import RequestFactory, TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from .models import (
    Assessment, AssessmentLOMapping, Course, CourseCurriculum, CourseOffering,
    CoursePOContribution, Enrollment, Grade, LearningOutcome, ProgramOutcome, Student,
)
from .perf_fixture import build_fixture
from .reporting import build_report
from .services.student_po_calculator import calculate_student_po_achievement


class ReportPerformanceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.fixture = build_fixture(100)
        users = get_user_model().objects
        cls.coordinator = users.get(pk=cls.fixture.users["coordinator"])
        cls.teacher = users.get(pk=cls.fixture.users["instructor"])

    def test_normal_report_endpoints_have_bounded_queries(self):
        # The measured 10/100/350 budgets were 27/19/19/18. Allow three
        # statements of framework/setup overhead, while catching per-row SQL.
        framework, offering = self.fixture.framework_id, self.fixture.offering_id
        routes = (
            (self.coordinator, reverse("program_overview", query={"framework": framework}), 30),
            (self.coordinator, reverse("program_report_csv", query={"framework": framework}), 22),
            (self.teacher, reverse("offering_report", args=[offering]), 22),
            (self.teacher, reverse("offering_report_csv", args=[offering]), 21),
        )
        for actor, url, ceiling in routes:
            self.client.force_login(actor)
            with self.subTest(url=url):
                with CaptureQueriesContext(connection) as captured:
                    response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertLessEqual(len(captured), ceiling)

    def test_shared_inputs_preserve_unrounded_result_and_sources(self):
        req = RequestFactory().get("/")
        req.user = self.coordinator
        report = build_report(req, report_type="program", delivery="csv", framework_id=self.fixture.framework_id)
        # Include every grade pattern (recorded zero, NULL, absent, partial,
        # fractional weights and unmeasured outcomes) without repeating 100 identical shapes.
        students = {s.pk: s for s in report.students if s.student_number <= "PERF0010"}
        outcomes = {p.pk: p for p in report.outcomes}
        for row in report.details:
            if row.student_id in students:
                expected = calculate_student_po_achievement(students[row.student_id], outcomes[row.outcome_id])
                self.assertEqual((row.score_pct, row.coverage_pct), (expected["score"], expected["coverage"]))
                self.assertEqual(row.source_enrollment_ids, tuple(sorted(c["enrollment"].pk for c in expected["courses"])))
                self.assertEqual(row.unmapped_enrollment_ids, tuple(sorted(e.pk for e in expected["unmapped_enrollments"])))


class ReportSourceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        fixture = build_fixture(1)
        cls.offering = CourseOffering.objects.get(pk=fixture.offering_id)
        cls.first = Enrollment.objects.get(offering=cls.offering)
        cls.outcome = ProgramOutcome.objects.get(framework_id=fixture.framework_id, code="PO3")
        cls.coordinator = get_user_model().objects.get(pk=fixture.users["coordinator"])

    def test_shared_curriculum_keeps_assessment_weights_scoped_to_offering(self):
        other = CourseOffering.objects.create(
            course=self.offering.course, curriculum=self.offering.curriculum,
            po_framework=self.offering.po_framework, instructor=self.offering.instructor,
            year=self.offering.year, term=self.offering.term, section="B",
        )
        student = Student.objects.create(
            program=self.first.student.program, student_number="B0001", full_name="Section B Student",
        )
        second = Enrollment.objects.create(student=student, offering=other)
        # PO3 measures LO2 alone. Section A grades every assessment at its maximum.
        for assessment in self.offering.assessments.all():
            Grade.objects.filter(enrollment=self.first, assessment=assessment).update(
                score=assessment.max_score,
            )
        # Section B uses 60:40 weights for that same LO. Only its midterm is graded.
        lo = LearningOutcome.objects.get(curriculum=other.curriculum, code="LO2")
        for name, weight in (("Midterm", 60), ("Project", 40)):
            assessment = Assessment.objects.create(
                offering=other, name=name, max_score=100, course_grade_weight=weight,
            )
            AssessmentLOMapping.objects.create(assessment=assessment, learning_outcome=lo, weight=weight)
            if name == "Midterm":
                Grade.objects.create(enrollment=second, assessment=assessment, score=50)

        request = RequestFactory().get("/")
        request.user = self.coordinator
        report = build_report(
            request, report_type="program", delivery="csv", framework_id=self.outcome.framework_id,
        )
        rows = {row.student_id: row for row in report.details if row.outcome_id == self.outcome.pk}
        self.assertEqual(set(rows), {self.first.student_id, second.student_id})
        for enrollment, score, coverage, state in (
            (self.first, Decimal("100"), Decimal("100"), "full"),
            (second, Decimal("50"), Decimal("60"), "some"),
        ):
            with self.subTest(section=enrollment.offering.section):
                row = rows[enrollment.student_id]
                reference = calculate_student_po_achievement(enrollment.student, self.outcome)
                self.assertEqual((reference["score"], reference["coverage"]), (score, coverage))
                self.assertEqual((row.score_pct, row.coverage_pct), (reference["score"], reference["coverage"]))
                self.assertEqual(row.state, state)
                self.assertEqual(row.source_enrollment_ids, (enrollment.pk,))
                self.assertEqual(row.unmapped_enrollment_ids, ())

    def test_student_html_orders_contributing_courses_by_code(self):
        course = Course.objects.create(code="AAA101", title="Earlier course code", credits=4)
        curriculum = CourseCurriculum.objects.create(course=course, version_number=1)
        CoursePOContribution.objects.create(curriculum=curriculum, program_outcome=self.outcome, weight=1)
        other = CourseOffering.objects.create(
            course=course, curriculum=curriculum, po_framework=self.offering.po_framework,
            instructor=self.offering.instructor, year=self.offering.year, term=self.offering.term,
        )
        later = Enrollment.objects.create(offering=other, student=self.first.student)
        self.assertGreater(later.pk, self.first.pk)
        self.client.force_login(self.first.student.user)
        url = reverse("student_outcomes", args=[self.first.student_id, self.outcome.framework_id])
        response = self.client.get(url)
        self.assertContains(response, "From AAA101, PERF311")
        # Verify the destinations in this outcome's expanded breakdown as well as its summary.
        html = response.content.decode()
        detail = html.split(f'id="outcome-{self.outcome.pk}"', 1)[1].split("</details>", 1)[0]
        first_link = reverse("enrollment_outcomes", args=[later.pk])
        second_link = reverse("enrollment_outcomes", args=[self.first.pk])
        self.assertLess(detail.index(f'href="{first_link}"'), detail.index(f'href="{second_link}"'))
