"""Independent regression tests for outcome reports and CSV export (#48).

These tests build their own fictional fixture and check the #46 interface v1
(issue #46, comment 7278109634) as a black box. Expected values come from the
hand calculations in that contract, and every detail row is also compared with the
shared calculators. A rendered page is never taken as proof of a number.

Who is counted in an average: each selected student contributes at most one score
per outcome, and only when the cell state is ``full`` or ``some`` (a recorded zero
counts). ``none``, ``unmeasured`` and ``error`` cells are excluded and reported in
``excluded_count``; there is no coverage weighting of the mean.
"""
import csv
import re
from decimal import Decimal
from io import StringIO
from unittest.mock import patch

from django.contrib.admin.models import LogEntry
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils.html import escape

from core.access import COORDINATOR_GROUP
from core.models import (
    Assessment, AssessmentLOMapping, Course, CourseCurriculum, CourseOffering, CoursePOContribution,
    Enrollment, Grade, Instructor, LearningOutcome, LOPOMapping, POFramework, Program,
    ProgramOutcome, Student,
)
from core.services.po_calculator import calculate_course_po_achievement
from core.services.student_po_calculator import calculate_student_po_achievement

# The CSV v1 column list, copied from the #46 contract rather than imported.
CONTRACT_HEADER = [
    "row_type", "report_type", "generated_at_utc", "program_id", "framework_id", "framework_version",
    "student_filter_id", "offering_id", "cohort_offering_id", "student_id", "student_number",
    "student_name", "outcome_id", "outcome_code", "source_enrollment_ids", "unmapped_enrollment_ids",
    "state", "score_pct", "coverage_pct", "error_code", "measured_count", "excluded_count",
    "full_count", "some_count", "none_count", "unmeasured_count", "error_count",
]
STATES = ("full", "some", "none", "unmeasured", "error")
D = Decimal


def db_state():
    """Rows a report download must never change."""
    User = get_user_model()
    tables = (Grade, Enrollment, Student, CourseOffering, Assessment, LogEntry, ProgramOutcome,
              CoursePOContribution, LOPOMapping, AssessmentLOMapping)
    return ([list(m.objects.order_by("pk").values_list()) for m in tables]
            + [list(User.objects.order_by("pk").values_list("pk", "password", "is_active", "is_staff"))])


class ReportFixture(TestCase):
    """Program P, framework F (v2) with PO1 mapped and PO2 unmapped, plus distractors.

    Offering A (course A48) and B (course B48) each have one LO mapped to PO1 (strength 1),
    two equally weighted assessments out of 100 and curriculum contribution weight 1.
    0007: A 0/0, B 20/20.  0008: A 80/missing.  0009: A missing/NULL.  0010: no classes.
    Distractors for 0007 that must never contribute to F: B48v1 in F v1 (100/100) and an
    inactive enrollment in D48 (100/100). Program Q has its own framework G and student.
    """

    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.program = Program.objects.create(code="P48", name="Pilot report program")
        cls.other_program = Program.objects.create(code="Q48", name="Other program")
        cls.F = POFramework.objects.create(program=cls.program, version_number=2)
        cls.F1 = POFramework.objects.create(program=cls.program, version_number=1)
        cls.G = POFramework.objects.create(program=cls.other_program, version_number=1)
        cls.po1 = ProgramOutcome.objects.create(framework=cls.F, code="PO1", description="Mapped")
        cls.po2 = ProgramOutcome.objects.create(framework=cls.F, code="PO2", description="Unmapped")
        cls.v1_po1 = ProgramOutcome.objects.create(framework=cls.F1, code="PO1", description="Old version")
        cls.g_po1 = ProgramOutcome.objects.create(framework=cls.G, code="PO1", description="Other program")

        cls.ins_a_user = users.create_user("r48-instructor-a")
        cls.ins_b_user = users.create_user("r48-instructor-b")
        cls.idle_user = users.create_user("r48-instructor-idle")
        ins_a = Instructor.objects.create(full_name="A", email="r48a@example.invalid", user=cls.ins_a_user)
        ins_b = Instructor.objects.create(full_name="B", email="r48b@example.invalid", user=cls.ins_b_user)
        Instructor.objects.create(full_name="Idle", email="r48idle@example.invalid", user=cls.idle_user)
        cls.staff_instructor = Instructor.objects.create(full_name="Staff", email="r48staff@example.invalid")

        cls.A = cls.offering("A48", cls.F, cls.po1, ins_a)
        cls.B = cls.offering("B48", cls.F, cls.po1, ins_b)
        cls.Bv1 = cls.offering("C48", cls.F1, cls.v1_po1, cls.staff_instructor)
        cls.D = cls.offering("D48", cls.F, cls.po1, cls.staff_instructor)
        cls.Gq = cls.offering("G48", cls.G, cls.g_po1, cls.staff_instructor)
        course = Course.objects.create(code="N48", title="No framework", credits=3)
        cls.no_framework = CourseOffering.objects.create(
            course=course, curriculum=CourseCurriculum.objects.create(course=course, version_number=1),
            instructor=ins_a, po_framework=None, year=2026, term="Fall")

        def student(number, name, program=None):
            return Student.objects.create(program=program or cls.program, student_number=number, full_name=name)
        cls.s7 = student("0007", 'Işık, "Ada"')
        cls.s8 = student("0008", " =SUM(A1)")
        cls.s9 = student("0009", "Ömer Çağrı Şen")
        cls.s10 = student("0010", "Zeynep Kayıtsız")
        cls.sq = student("Q001", "Other program student", cls.other_program)

        cls.e = {}
        for s, offering, scores, status in [
            (cls.s7, cls.A, (0, 0), "active"), (cls.s8, cls.A, (80, "absent"), "active"),
            (cls.s9, cls.A, ("absent", None), "active"), (cls.s7, cls.B, (20, 20), "active"),
            (cls.s7, cls.Bv1, (100, 100), "active"), (cls.s7, cls.D, (100, 100), "dropped"),
            (cls.sq, cls.Gq, (50, 50), "active"),
        ]:
            enrollment = Enrollment.objects.create(student=s, offering=offering, status=status)
            cls.e[(s.student_number, offering.course.code)] = enrollment
            for assessment, score in zip(offering.assessments.order_by("pk"), scores, strict=True):
                if score != "absent":
                    Grade.objects.create(enrollment=enrollment, assessment=assessment, score=score)

        cls.admin = users.create_superuser("r48-admin")
        cls.coordinator = users.create_user("r48-coordinator")
        cls.coordinator.groups.add(Group.objects.get_or_create(name=COORDINATOR_GROUP)[0])
        cls.legacy = users.create_user("r48-legacy", is_staff=True)
        cls.student_user = users.create_user("r48-student-0007")
        Student.objects.filter(pk=cls.s7.pk).update(user=cls.student_user)
        cls.no_role = users.create_user("r48-no-role")
        cls.inactive = users.create_user("r48-inactive", is_staff=True, is_active=False)

    @classmethod
    def offering(cls, code, framework, po, instructor):
        course = Course.objects.create(code=code, title=code, credits=3)
        curriculum = CourseCurriculum.objects.create(course=course, version_number=1)
        offering = CourseOffering.objects.create(course=course, curriculum=curriculum, instructor=instructor,
                                                 po_framework=framework, year=2026, term="Fall")
        lo = LearningOutcome.objects.create(curriculum=curriculum, code="LO1", description=code)
        LOPOMapping.objects.create(learning_outcome=lo, program_outcome=po, strength=1)
        CoursePOContribution.objects.create(curriculum=curriculum, program_outcome=po, weight=1)
        for name in ("Quiz", "Exam"):
            assessment = Assessment.objects.create(offering=offering, name=name, max_score=100)
            AssessmentLOMapping.objects.create(assessment=assessment, learning_outcome=lo, weight=1)
        return offering

    # ------------------------------------------------------------------ helpers
    def urls(self):
        return {
            "student html": reverse("student_outcomes", args=[self.s7.pk, self.F.pk]),
            "student csv": reverse("student_report_csv", args=[self.s7.pk, self.F.pk]),
            "offering html": reverse("offering_report", args=[self.A.pk]),
            "offering csv": reverse("offering_report_csv", args=[self.A.pk]),
            "program html": reverse("program_overview") + f"?framework={self.F.pk}&offering={self.A.pk}",
            "program csv": reverse("program_report_csv") + f"?framework={self.F.pk}&offering={self.A.pk}",
        }

    def get(self, user, url):
        self.client.logout()
        if user is not None:
            self.client.force_login(user)
        return self.client.get(url)

    def read_csv(self, response):
        self.assertEqual(response.status_code, 200, response.content[:200])
        self.assertEqual(response["Content-Type"], "text/csv; charset=utf-8")
        self.assertRegex(response["Content-Disposition"], r'^attachment; filename="[a-z-]+\.csv"$')
        raw = response.content
        self.assertFalse(raw.startswith(b"\xef\xbb\xbf"), "CSV must not start with a BOM")
        self.assert_crlf_records(raw.decode("utf-8"))
        rows = list(csv.reader(StringIO(raw.decode("utf-8"), newline="")))
        self.assertEqual(rows[0], CONTRACT_HEADER)
        return [dict(zip(CONTRACT_HEADER, row, strict=True)) for row in rows[1:]]

    def assert_crlf_records(self, text):
        """Every record ends in CRLF; line breaks inside quoted fields are data, not separators."""
        self.assertTrue(text.endswith("\r\n"))
        quoted, previous = False, ""
        for char in text:
            if char == '"':
                quoted = not quoted      # a doubled quote toggles twice, so it stays inside the field
            elif char == "\n" and not quoted:
                self.assertEqual(previous, "\r", "a record must end with CRLF")
            previous = char
        self.assertFalse(quoted, "unterminated quoted field")

    def csv_rows(self, user, url):
        return self.read_csv(self.get(user, url))

    @staticmethod
    def number(text):
        return None if text == "" else D(text)


class AccessTests(ReportFixture):
    """Acceptance 1: who may read or download which report, with tampered IDs and filters."""

    def test_role_and_object_matrix_for_pages_and_downloads(self):
        u = self.urls()
        other_student = {
            "student html": reverse("student_outcomes", args=[self.s8.pk, self.F.pk]),
            "student csv": reverse("student_report_csv", args=[self.s8.pk, self.F.pk]),
        }
        unassigned_offering = {
            "offering html": reverse("offering_report", args=[self.B.pk]),
            "offering csv": reverse("offering_report_csv", args=[self.B.pk]),
        }
        expected = {
            # actor: {route: status}; 302 means the login redirect.
            "anonymous": (None, dict.fromkeys(u, 302)),
            "inactive staff": (self.inactive, dict.fromkeys(u, 302)),
            "active without a role": (self.no_role, dict.fromkeys(u, 403)),
            "own student": (self.student_user, {"student html": 200, "student csv": 200, "offering html": 403,
                                                "offering csv": 403, "program html": 403, "program csv": 403}),
            "assigned instructor": (self.ins_a_user, {"student html": 403, "student csv": 403, "offering html": 200,
                                                      "offering csv": 200, "program html": 403, "program csv": 403}),
            "coordinator": (self.coordinator, dict.fromkeys(u, 200)),
            "administrator": (self.admin, dict.fromkeys(u, 200)),
            "legacy staff": (self.legacy, {"student html": 200, "student csv": 403, "offering html": 403,
                                           "offering csv": 403, "program html": 200, "program csv": 403}),
        }
        for actor, (user, statuses) in expected.items():
            for route, status in statuses.items():
                with self.subTest(actor=actor, route=route):
                    response = self.get(user, u[route])
                    self.assertEqual(response.status_code, status)
                    if status == 302:
                        self.assertTrue(response["Location"].startswith(reverse("login")))
                    if status != 200:   # no report data or download on any refusal
                        self.assertNotIn("Ömer Çağrı Şen".encode(), response.content)
                        self.assertNotEqual(response.get("Content-Type"), "text/csv; charset=utf-8")
        for route, url in other_student.items():
            with self.subTest(actor="student, other record", route=route):
                self.assertEqual(self.get(self.student_user, url).status_code, 404)
        for user, label in ((self.ins_b_user, "instructor of B"), (self.idle_user, "idle instructor")):
            for route in ("offering html", "offering csv"):
                with self.subTest(actor=label, route=route):
                    self.assertEqual(self.get(user, u[route]).status_code, 404)
        for route, url in unassigned_offering.items():
            with self.subTest(actor="instructor of A on B", route=route):
                self.assertEqual(self.get(self.ins_a_user, url).status_code, 404)

    def test_tampered_framework_and_offering_ids(self):
        bad_paths = {
            "student report, framework of another program": ("student_report_csv", [self.s7.pk, self.G.pk]),
            "student page, framework of another program": ("student_outcomes", [self.s7.pk, self.G.pk]),
            "student report, missing framework": ("student_report_csv", [self.s7.pk, 999999]),
            "student report, missing student": ("student_report_csv", [999999, self.F.pk]),
            "offering without a framework": ("offering_report_csv", [self.no_framework.pk]),
            "offering page without a framework": ("offering_report", [self.no_framework.pk]),
            "missing offering": ("offering_report_csv", [999999]),
        }
        for user in (self.student_user, self.coordinator):
            for label, (name, args) in bad_paths.items():
                if user is self.student_user and name.startswith("offering"):
                    continue
                with self.subTest(user=user.username, case=label):
                    self.assertEqual(self.get(user, reverse(name, args=args)).status_code, 404)

    def test_program_filters_never_default_or_widen(self):
        csv_url, html_url = reverse("program_report_csv"), reverse("program_overview")
        F, A = self.F.pk, self.A.pk
        bad_requests = {   # query -> status for both HTML and CSV unless noted
            f"framework={F}&offering={self.Gq.pk}": 404,       # cohort of another framework
            f"framework={F}&offering={self.Bv1.pk}": 404,      # cohort of another version
            f"framework={F}&offering={self.no_framework.pk}": 404,
            "framework=999999": 404,
            "framework=0": 400, "framework=-1": 400, "framework=abc": 400, "framework=": 400,
            "framework=1.0": 400, "framework=%201": 400, "framework=%D9%A3": 400,
            f"framework={F}&framework={F}": 400, f"framework={F}&student={self.s7.pk}": 400,
            f"framework={F}&offering={A}&offering={A}": 400, f"offering={A}": 400,
            "framework=99999999999999999999": 400,
        }
        for query, status in bad_requests.items():
            for label, base in (("csv", csv_url), ("html", html_url)):
                with self.subTest(query=query, route=label):
                    response = self.get(self.coordinator, f"{base}?{query}")
                    self.assertEqual(response.status_code, status)
                    self.assertNotEqual(response.get("Content-Type"), "text/csv; charset=utf-8")
        for label, base in (("csv", csv_url), ("html", html_url)):
            with self.subTest(route=label, case="zero-padded IDs normalise (#73 owner decision)"):
                response = self.get(self.coordinator, f"{base}?framework=00{F}&offering=000{A}")
                self.assertEqual(response.status_code, 200)
                if label == "csv":
                    meta = self.read_csv(response)[0]
                    self.assertEqual((meta["framework_id"], meta["cohort_offering_id"]), (str(F), str(A)))
                else:
                    self.assertEqual(response.context["report"].framework_id, F)
                for bad in ("000", "-007", "+7", "０７"):
                    self.assertEqual(self.get(self.coordinator, f"{base}?framework={bad}").status_code, 400, bad)
        with self.subTest("CSV requires an explicit framework"):
            self.assertEqual(self.get(self.coordinator, csv_url).status_code, 400)
        for name, args in (("student_report_csv", [self.s7.pk, F]), ("offering_report_csv", [A]),
                           ("offering_report", [A])):
            with self.subTest(route=name, case="unexpected query parameter"):
                self.assertEqual(self.get(self.coordinator, reverse(name, args=args) + "?x=1").status_code, 400)


    def test_offering_with_a_student_from_another_program_fails_closed(self):
        """#73 owner decision: no partial offering report; the workspace explains, direct URLs 404."""
        Enrollment.objects.create(student=self.sq, offering=self.A)
        report, download = reverse("offering_report", args=[self.A.pk]), reverse("offering_report_csv", args=[self.A.pk])
        for user in (self.coordinator, self.ins_a_user):
            with self.subTest(user=user.username):
                for url in (report, download):
                    self.assertEqual(self.get(user, url).status_code, 404)
                workspace = self.get(user, reverse("offering_detail", args=[self.A.pk]))
                self.assertContains(workspace, "include a student outside the framework")
                self.assertNotContains(workspace, f'href="{report}"')
        cohort = self.csv_rows(self.coordinator,
                               reverse("program_report_csv") + f"?framework={self.F.pk}&offering={self.A.pk}")
        self.assertNotIn("Q001", {r["student_number"] for r in cohort}, "another program never joins F's roster")
        Enrollment.objects.filter(student=self.sq, offering=self.A).update(status="withdrawn")
        self.assertEqual(self.get(self.ins_a_user, report).status_code, 200)


class CalculationTests(ReportFixture):
    """Acceptance 2: hand-derived values, shared-calculator agreement and averaging rules."""

    def by_cell(self, rows):
        return {(r["student_number"], r["outcome_code"]): r for r in rows if r["row_type"] == "detail"}

    def summaries(self, rows):
        return {r["outcome_code"]: r for r in rows if r["row_type"] == "summary"}

    def assert_cell(self, row, state, score, coverage, sources, unmapped=()):
        self.assertEqual(row["state"], state)
        self.assertEqual(self.number(row["score_pct"]), score)
        self.assertEqual(self.number(row["coverage_pct"]), coverage)
        self.assertEqual(row["source_enrollment_ids"], "|".join(str(e.pk) for e in sorted(sources, key=lambda e: e.pk)))
        self.assertEqual(row["unmapped_enrollment_ids"], "|".join(str(e.pk) for e in sorted(unmapped, key=lambda e: e.pk)))
        self.assertEqual(row["error_code"], "calculation_error" if state == "error" else "")

    def assert_summary(self, row, average, measured, excluded, counts):
        self.assertEqual(self.number(row["score_pct"]), average)
        self.assertEqual((int(row["measured_count"]), int(row["excluded_count"])), (measured, excluded))
        self.assertEqual({s: int(row[f"{s}_count"]) for s in STATES}, {s: counts.get(s, 0) for s in STATES})
        self.assertEqual(row["coverage_pct"], "", "a summary has no coverage percentage")

    def test_offering_report_uses_course_results(self):
        rows = self.csv_rows(self.coordinator, reverse("offering_report_csv", args=[self.A.pk]))
        cells, e = self.by_cell(rows), self.e
        self.assert_cell(cells["0007", "PO1"], "full", D(0), D(100), [e["0007", "A48"]])        # recorded zero
        self.assert_cell(cells["0008", "PO1"], "some", D(80), D(50), [e["0008", "A48"]])
        self.assert_cell(cells["0009", "PO1"], "none", None, D(0), [e["0009", "A48"]])          # missing / NULL
        for number in ("0007", "0008", "0009"):
            self.assert_cell(cells[number, "PO2"], "unmeasured", None, D(0), [e[number, "A48"]])
        self.assertEqual(len(cells), 6, "only A's active roster, one row per framework PO")
        summary = self.summaries(rows)
        self.assert_summary(summary["PO1"], D(40), 2, 1, {"full": 1, "some": 1, "none": 1})
        self.assert_summary(summary["PO2"], None, 0, 3, {"unmeasured": 3})

    def test_program_cohort_report_uses_cumulative_results(self):
        url = reverse("program_report_csv") + f"?framework={self.F.pk}&offering={self.A.pk}"
        rows = self.csv_rows(self.coordinator, url)
        cells, e = self.by_cell(rows), self.e
        # 0007: (0 x 1 + 20 x 1) / 2 = 10; the v1 class and the dropped class do not contribute.
        self.assert_cell(cells["0007", "PO1"], "full", D(10), D(100), [e["0007", "A48"], e["0007", "B48"]])
        self.assert_cell(cells["0008", "PO1"], "some", D(80), D(50), [e["0008", "A48"]])
        self.assert_cell(cells["0009", "PO1"], "none", None, D(0), [e["0009", "A48"]])
        self.assert_cell(cells["0007", "PO2"], "unmeasured", None, D(0), [], [e["0007", "A48"], e["0007", "B48"]])
        self.assertNotIn(("0010", "PO1"), cells, "the cohort filters people to A's active roster")
        summary = self.summaries(rows)
        self.assert_summary(summary["PO1"], D(45), 2, 1, {"full": 1, "some": 1, "none": 1})
        self.assert_summary(summary["PO2"], None, 0, 3, {"unmeasured": 3})

    def test_unfiltered_program_includes_students_without_classes(self):
        rows = self.csv_rows(self.coordinator, reverse("program_report_csv") + f"?framework={self.F.pk}")
        cells = self.by_cell(rows)
        self.assert_cell(cells["0010", "PO1"], "unmeasured", None, D(0), [])
        self.assertNotIn(("Q001", "PO1"), cells, "another program's student is never in F's roster")
        self.assert_summary(self.summaries(rows)["PO1"], D(45), 2, 2,
                            {"full": 1, "some": 1, "none": 1, "unmeasured": 1})

    def test_student_report_and_framework_versions(self):
        rows = self.csv_rows(self.student_user, reverse("student_report_csv", args=[self.s7.pk, self.F.pk]))
        cells = self.by_cell(rows)
        self.assertEqual(set(cells), {("0007", "PO1"), ("0007", "PO2")})
        self.assert_cell(cells["0007", "PO1"], "full", D(10), D(100), [self.e["0007", "A48"], self.e["0007", "B48"]])
        self.assertEqual(self.summaries(rows), {}, "a student report has no summaries")
        old = self.by_cell(self.csv_rows(self.student_user,
                                         reverse("student_report_csv", args=[self.s7.pk, self.F1.pk])))
        self.assert_cell(old["0007", "PO1"], "full", D(100), D(100), [self.e["0007", "C48"]])

    def test_repeated_course_is_an_isolated_error_not_a_zero(self):
        # A second active enrollment of A's course for 0008 makes the cumulative result ambiguous.
        repeat = CourseOffering.objects.create(course=self.A.course, curriculum=self.A.curriculum,
                                               instructor=self.staff_instructor, po_framework=self.F,
                                               year=2027, term="Spring")
        Enrollment.objects.create(student=self.s8, offering=repeat)
        program = self.csv_rows(self.coordinator,
                                reverse("program_report_csv") + f"?framework={self.F.pk}&offering={self.A.pk}")
        cells = self.by_cell(program)
        self.assert_cell(cells["0008", "PO1"], "error", None, None, [])
        self.assert_cell(cells["0007", "PO1"], "full", D(10), D(100), [self.e["0007", "A48"], self.e["0007", "B48"]])
        self.assert_summary(self.summaries(program)["PO1"], D(10), 1, 2, {"full": 1, "none": 1, "error": 1})
        offering = self.by_cell(self.csv_rows(self.coordinator, reverse("offering_report_csv", args=[self.A.pk])))
        self.assert_cell(offering["0008", "PO1"], "some", D(80), D(50), [self.e["0008", "A48"]])

    def test_every_detail_matches_the_shared_calculators(self):
        reports = {
            "offering": reverse("offering_report_csv", args=[self.A.pk]),
            "program": reverse("program_report_csv") + f"?framework={self.F.pk}",
            "student": reverse("student_report_csv", args=[self.s7.pk, self.F.pk]),
        }
        for kind, url in reports.items():
            for row in self.csv_rows(self.coordinator, url):
                if row["row_type"] != "detail":
                    continue
                student = Student.objects.get(pk=row["student_id"])
                po = ProgramOutcome.objects.get(pk=row["outcome_id"])
                if kind == "offering":
                    result = calculate_course_po_achievement(self.e[student.student_number, "A48"], po)
                else:
                    result = calculate_student_po_achievement(student, po)
                with self.subTest(report=kind, student=student.student_number, outcome=po.code):
                    self.assertEqual(self.number(row["score_pct"]), result["score"])
                    self.assertEqual(self.number(row["coverage_pct"]), result["coverage"])

    def test_counts_reconcile_and_details_are_ordered(self):
        rows = self.csv_rows(self.coordinator, reverse("program_report_csv") + f"?framework={self.F.pk}")
        details = [r for r in rows if r["row_type"] == "detail"]
        roster = list(Student.objects.filter(program=self.program).order_by("full_name", "pk"))
        outcomes = sorted(self.F.program_outcomes.all(), key=lambda po: (len(po.code), po.code, po.pk))
        self.assertEqual([(int(r["student_id"]), int(r["outcome_id"])) for r in details],
                         [(s.pk, po.pk) for s in roster for po in outcomes])
        self.assertEqual([r["row_type"] for r in rows], ["report"] + ["detail"] * len(details) + ["summary"] * 2)
        for summary in (r for r in rows if r["row_type"] == "summary"):
            counts = {s: int(summary[f"{s}_count"]) for s in STATES}
            self.assertEqual(sum(counts.values()), len(roster))
            self.assertEqual(int(summary["measured_count"]), counts["full"] + counts["some"])
            self.assertEqual(int(summary["excluded_count"]), counts["none"] + counts["unmeasured"] + counts["error"])
            same = [r for r in details if r["outcome_id"] == summary["outcome_id"]]
            for state in STATES:
                self.assertEqual(sum(r["state"] == state for r in same), counts[state])

    def test_empty_selections(self):
        empty = CourseOffering.objects.create(course=self.B.course, curriculum=self.B.curriculum,
                                              instructor=self.staff_instructor, po_framework=self.F,
                                              year=2027, term="Spring")
        rows = self.csv_rows(self.coordinator, reverse("offering_report_csv", args=[empty.pk]))
        self.assertEqual([r["row_type"] for r in rows], ["report", "summary", "summary"])
        for summary in rows[1:]:
            self.assert_summary(summary, None, 0, 0, {})
        bare = POFramework.objects.create(program=self.program, version_number=9)
        rows = self.csv_rows(self.coordinator, reverse("program_report_csv") + f"?framework={bare.pk}")
        self.assertEqual([r["row_type"] for r in rows], ["report"])
        self.assertEqual((rows[0]["framework_id"], rows[0]["framework_version"]), (str(bare.pk), "9"))


class ProgramHtmlTests(ReportFixture):
    """Review P2: the program overview heatmap context, not only the canonical report or CSV."""

    def page(self, query):
        response = self.get(self.coordinator, reverse("program_overview") + f"?{query}")
        self.assertEqual(response.status_code, 200)
        return response

    def cells(self, response):
        return {(row["student"].student_number, cell["outcome"].code): (cell["score"], cell["state"])
                for row in response.context["students"] for cell in row["cells"]}

    def summary(self, response):
        return {item["outcome"].code: (item["average"], item["scored"], item["incomplete"])
                for item in response.context["summary"]}

    def title(self, student, text):
        return f'title="{escape(student.full_name)}, PO1: {text}"'

    def test_heatmap_keeps_zero_partial_and_missing_apart(self):
        Grade.objects.filter(enrollment=self.e["0007", "B48"]).update(score=0)    # cumulative 0007 = 0
        response = self.page(f"framework={self.F.pk}&offering={self.A.pk}")
        self.assertEqual(self.cells(response), {
            ("0007", "PO1"): (D(0), "full"), ("0008", "PO1"): (D(80), "some"), ("0009", "PO1"): (None, "none"),
            ("0007", "PO2"): (None, "unmeasured"), ("0008", "PO2"): (None, "unmeasured"),
            ("0009", "PO2"): (None, "unmeasured"),
        })
        for (number, code), (score, _state) in self.cells(response).items():
            result = calculate_student_po_achievement(Student.objects.get(student_number=number),
                                                      ProgramOutcome.objects.get(framework=self.F, code=code))
            self.assertEqual(score, result["score"], (number, code))
        # (0 + 80) / 2 = 40 over the two measured students; the missing one is incomplete, not zero.
        self.assertEqual(self.summary(response), {"PO1": (D(40), 2, 2), "PO2": (None, 0, 0)})
        self.assertEqual(response.context["measured_count"], 1)
        self.assertContains(response, self.title(self.s7, "0.00%"))
        self.assertContains(response, self.title(self.s9, "not graded yet"))

    def test_heatmap_shows_the_repeated_course_error_as_unscored(self):
        repeat = CourseOffering.objects.create(course=self.A.course, curriculum=self.A.curriculum,
                                               instructor=self.staff_instructor, po_framework=self.F,
                                               year=2027, term="Spring")
        Enrollment.objects.create(student=self.s8, offering=repeat)
        response = self.page(f"framework={self.F.pk}&offering={self.A.pk}")
        cells = self.cells(response)
        self.assertEqual(cells["0008", "PO1"], (None, "error"))
        self.assertEqual(cells["0007", "PO1"], (D(10), "full"))
        self.assertEqual(cells["0009", "PO1"], (None, "none"))
        self.assertEqual(self.summary(response)["PO1"], (D(10), 1, 1))   # error is neither scored nor zero
        error_title = re.search(re.escape(f'title="{escape(self.s8.full_name)}, PO1: ') + r'([^"]*)"',
                                response.content.decode())
        self.assertIsNotNone(error_title)
        self.assertNotRegex(error_title.group(1), r"\d", "an error cell must not render a number")

    def test_unfiltered_heatmap_matches_hand_derived_cohort(self):
        response = self.page(f"framework={self.F.pk}")
        cells = self.cells(response)
        self.assertEqual(cells["0007", "PO1"], (D(10), "full"))
        self.assertEqual(cells["0010", "PO1"], (None, "unmeasured"))
        self.assertEqual(self.summary(response)["PO1"], (D(45), 2, 2))
        self.assertEqual([row["student"].pk for row in response.context["students"]],
                         [s.pk for s in response.context["report"].students])


class CsvContractTests(ReportFixture):
    """Acceptance 3: quoting, Turkish text, leading zeros, formula-like text, no sensitive fields."""

    def test_metadata_is_repeated_and_filters_are_effective(self):
        rows = self.csv_rows(self.coordinator,
                             reverse("program_report_csv") + f"?framework={self.F.pk}&offering={self.A.pk}")
        meta = rows[0]
        self.assertEqual(meta["row_type"], "report")
        self.assertRegex(meta["generated_at_utc"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?Z$")
        expected = {"report_type": "program", "program_id": str(self.program.pk), "framework_id": str(self.F.pk),
                    "framework_version": "2", "student_filter_id": "", "offering_id": "",
                    "cohort_offering_id": str(self.A.pk)}
        for row in rows:
            for key, value in {**expected, "generated_at_utc": meta["generated_at_utc"]}.items():
                self.assertEqual(row[key], value, (row["row_type"], key))
        self.assertTrue(all(v == "" for k, v in meta.items() if k not in expected and k not in
                            ("row_type", "generated_at_utc")))

    def test_turkish_text_quotes_and_leading_zero_identifiers_survive(self):
        response = self.get(self.coordinator, reverse("offering_report_csv", args=[self.A.pk]))
        text = response.content.decode("utf-8")
        self.assertIn('"Işık, ""Ada"""', text, "comma and quotes need standard CSV quoting")
        self.assertIn("Ömer Çağrı Şen", text)
        rows = self.read_csv(response)
        numbers = {r["student_number"] for r in rows if r["row_type"] == "detail"}
        self.assertEqual(numbers, {"0007", "0008", "0009"})
        names = {r["student_name"] for r in rows if r["row_type"] == "detail"}
        self.assertIn('Işık, "Ada"', names)

    def test_formula_like_text_is_neutralised_without_changing_the_database(self):
        cases = {
            " =SUM(A1)": "' =SUM(A1)", "=1+2": "'=1+2", "+90 555": "'+90 555", "-2": "'-2", "@cmd": "'@cmd",
            "\t=x": "'\t=x", "\r=x": "'\r=x", "\u200b=x": "'\u200b=x", "\u00a0@x": "'\u00a0@x",
            "＝1": "'＝1", "＋1": "'＋1", "－1": "'－1", "＠1": "'＠1", " \x07-1": "' \x07-1",
            "Ayşe-Nur": "Ayşe-Nur", "a=b": "a=b", "'=quoted": "'=quoted", "": "",
        }
        students = [Student.objects.create(program=self.program, student_number=f"F{i:02d}", full_name=name)
                    for i, name in enumerate(cases)]
        formula_code = ProgramOutcome.objects.create(framework=self.F, code="-PO", description="x")
        number_case = Student.objects.create(program=self.program, student_number="=7", full_name="Number")
        rows = self.csv_rows(self.coordinator, reverse("program_report_csv") + f"?framework={self.F.pk}")
        by_id = {}
        for row in rows:
            if row["row_type"] == "detail":
                by_id[int(row["student_id"])] = row
                if row["outcome_id"] == str(formula_code.pk):
                    self.assertEqual(row["outcome_code"], "'-PO")
        summary_codes = {r["outcome_code"] for r in rows if r["row_type"] == "summary"}
        self.assertIn("'-PO", summary_codes)
        for student, (name, exported) in zip(students, cases.items()):
            with self.subTest(name=repr(name)):
                self.assertEqual(by_id[student.pk]["student_name"], exported)
                self.assertEqual(Student.objects.get(pk=student.pk).full_name, name)
        self.assertEqual(by_id[number_case.pk]["student_number"], "'=7")
        self.assertEqual(ProgramOutcome.objects.get(pk=formula_code.pk).code, "-PO")

    def test_quoted_multiline_field_round_trips(self):
        multiline = Student.objects.create(program=self.program, student_number="0011",
                                           full_name='Line one\nLine "two", end')
        response = self.get(self.coordinator, reverse("program_report_csv") + f"?framework={self.F.pk}")
        self.assertIn('"Line one\nLine ""two"", end"', response.content.decode("utf-8"))
        rows = self.read_csv(response)       # quote-aware CRLF check accepts the embedded LF
        names = {r["student_name"] for r in rows if r["student_id"] == str(multiline.pk)}
        self.assertEqual(names, {'Line one\nLine "two", end'})
        with self.assertRaises(AssertionError):
            self.assert_crlf_records('a,b\r\nc,d\ne,f\r\n')   # a bare LF between records still fails

    def test_no_sensitive_fields(self):
        for url in self.urls().values():
            if not url.split("?")[0].endswith(".csv"):
                continue
            response = self.get(self.coordinator, url)
            body = response.content.decode("utf-8")
            self.assertEqual(self.read_csv(response) and body.splitlines()[0].split(","), CONTRACT_HEADER)
            for secret in ("@example.invalid", "r48-", "pbkdf2", "password", "email", "username"):
                self.assertNotIn(secret, body, (url, secret))


class ReadOnlyAndHonestyTests(ReportFixture):
    """Acceptance 4: downloads are read-only, and missing or failed evidence is never shown as zero."""

    def test_downloads_and_pages_are_read_only(self):
        for label, url in self.urls().items():
            with self.subTest(route=label):
                before = db_state()
                self.client.force_login(self.admin)
                with CaptureQueriesContext(connection) as queries:
                    self.assertEqual(self.client.get(url).status_code, 200)
                writes = [q["sql"] for q in queries.captured_queries
                          if re.match(r"\s*(INSERT|UPDATE|DELETE)", q["sql"], re.I) and "django_session" not in q["sql"]]
                self.assertEqual(writes, [])
                self.assertEqual(db_state(), before)
                for method in ("post", "put", "patch", "delete"):
                    before = db_state()
                    self.assertEqual(getattr(self.client, method)(url).status_code, 405, method)
                    self.assertEqual(db_state(), before)

    def test_repeated_requests_differ_only_in_timestamp(self):
        url = reverse("program_report_csv") + f"?framework={self.F.pk}&offering={self.A.pk}"
        first, second = (self.csv_rows(self.coordinator, url) for _ in range(2))
        strip = lambda rows: [{k: v for k, v in r.items() if k != "generated_at_utc"} for r in rows]
        self.assertEqual(strip(first), strip(second))

    def test_page_and_download_share_one_report(self):
        self.client.force_login(self.coordinator)
        page = self.client.get(reverse("offering_report", args=[self.A.pk]))
        report = page.context["report"]
        self.assertEqual(page.context["report_csv_url"], reverse("offering_report_csv", args=[self.A.pk]))
        rows = [r for r in self.csv_rows(self.coordinator, page.context["report_csv_url"]) if r["row_type"] == "detail"]
        self.assertEqual([(d.student_id, d.outcome_id, d.state, d.score_pct, d.coverage_pct) for d in report.details],
                         [(int(r["student_id"]), int(r["outcome_id"]), r["state"], self.number(r["score_pct"]),
                           self.number(r["coverage_pct"])) for r in rows])
        missing = next(d for d in report.details if d.student_number == "0009" and d.outcome_code == "PO1")
        self.assertEqual((missing.state, missing.score_pct), ("none", None))

    def test_unexpected_calculation_failures_are_not_swallowed(self):
        urls = {"program": reverse("program_report_csv") + f"?framework={self.F.pk}",
                "offering": reverse("offering_report_csv", args=[self.A.pk])}
        targets = {"program": "core.reporting.calculate_student_po_achievement",
                   "offering": "core.reporting.calculate_course_po_achievement"}
        for kind, url in urls.items():
            for error in (ValueError("unexpected domain failure"), RuntimeError("database glitch")):
                with self.subTest(report=kind, error=type(error).__name__):
                    self.client.force_login(self.coordinator)
                    with patch(targets[kind], side_effect=error):
                        with self.assertRaises(type(error)):
                            self.client.get(url)

    def test_limits_reject_before_any_calculation(self):
        url = reverse("program_report_csv") + f"?framework={self.F.pk}"   # 4 students x 2 POs, 4 F enrollments
        limits = {"MAX_STUDENTS": 4, "MAX_OUTCOMES": 2, "MAX_CELLS": 8, "MAX_SOURCE_PAIRS": 8}
        self.client.force_login(self.coordinator)
        for name, exact in limits.items():
            for value, status in ((exact, 200), (exact - 1, 400)):
                with self.subTest(limit=name, value=value), patch(f"core.reporting.{name}", value), \
                        patch("core.reporting.calculate_student_po_achievement",
                              wraps=calculate_student_po_achievement) as calculator:
                    response = self.client.get(url)
                    self.assertEqual(response.status_code, status)
                    if status == 400:
                        self.assertEqual(calculator.call_count, 0)
                        self.assertNotIn("attachment", response.get("Content-Disposition", ""))
