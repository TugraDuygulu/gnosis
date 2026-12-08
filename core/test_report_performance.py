"""Query growth and full-precision calculator parity on the shared Sprint 4 fixture."""
from django.contrib.auth import get_user_model
from django.db import connection
from django.test import RequestFactory, TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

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
