"""Backend acceptance examples for #46. The role/route matrix also covers all downloads."""

import csv
from decimal import Decimal
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from .models import (Assessment, AssessmentLOMapping, Course, CourseCurriculum, CourseOffering,
                     CoursePOContribution, Enrollment, Grade, Instructor, LearningOutcome,
                     LOPOMapping, POFramework, Program, ProgramOutcome, Student)
from .report_csv import HEADER, spreadsheet_text


class ReportTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.manager = get_user_model().objects.create_superuser("report-reader")
        program = Program.objects.create(code="P")
        cls.framework = POFramework.objects.create(program=program, version_number=2)
        cls.po = ProgramOutcome.objects.create(framework=cls.framework, code="PO1")
        ProgramOutcome.objects.create(framework=cls.framework, code="PO2")
        instructor = Instructor.objects.create(full_name="Instructor", email="pilot@example.invalid")
        offerings = []
        for code in ("A", "B"):
            course = Course.objects.create(code=code, credits=3)
            curriculum = CourseCurriculum.objects.create(course=course, version_number=1)
            offering = CourseOffering.objects.create(course=course, curriculum=curriculum, po_framework=cls.framework,
                                                      instructor=instructor, year=2026, term="Fall")
            lo = LearningOutcome.objects.create(curriculum=curriculum, code="LO1")
            LOPOMapping.objects.create(learning_outcome=lo, program_outcome=cls.po, strength=1)
            CoursePOContribution.objects.create(curriculum=curriculum, program_outcome=cls.po, weight=1)
            for name in ("Quiz", "Exam"):
                a = Assessment.objects.create(offering=offering, name=name, max_score=100)
                AssessmentLOMapping.objects.create(assessment=a, learning_outcome=lo, weight=1)
            offerings.append(offering)
        cls.a, cls.b = offerings
        cls.students = [Student.objects.create(program=program, full_name=name, student_number=number)
                        for name, number in [('Işık, "Ada"', '0007'), ('Deniz', '0008'), ('Ece', '0009')]]
        for student, offering, scores in [(cls.students[0], cls.a, (0, 0)), (cls.students[1], cls.a, (80, None)),
                                          (cls.students[2], cls.a, (None, None)), (cls.students[0], cls.b, (20, 20))]:
            e = Enrollment.objects.create(student=student, offering=offering)
            for assessment, score in zip(offering.assessments.order_by("pk"), scores, strict=True):
                if score is not None:
                    Grade.objects.create(enrollment=e, assessment=assessment, score=score)

    def setUp(self):
        self.client.force_login(self.manager)

    def page(self, kind):
        if kind == "program":
            return self.client.get(reverse("program_overview"), {"framework": self.framework.pk, "offering": self.a.pk})
        return self.client.get(reverse("offering_report", args=[self.a.pk]))

    def read_csv(self, url):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/csv; charset=utf-8")
        self.assertTrue(response["Content-Disposition"].startswith("attachment;"))
        self.assertTrue(response.content.startswith(b"row_type,report_type,"))
        reader = csv.DictReader(StringIO(response.content.decode("utf-8"), newline=""))
        self.assertEqual(tuple(reader.fieldnames), HEADER)
        return list(reader)

    def test_one_roster_two_calculation_scopes_and_read_only_download(self):
        def reject_writes(execute, sql, params, many, context):
            self.assertNotIn(sql.lstrip().split()[0].upper(), {"INSERT", "DELETE", "UPDATE", "REPLACE"})
            return execute(sql, params, many, context)

        with connection.execute_wrapper(reject_writes):
            for kind, score, average in [("offering", 0, 40), ("program", 10, 45)]:
                page = self.page(kind)
                report = page.context["report"]
                zero, partial, missing = [next(r for r in report.details if r.student_id == s.pk and r.outcome_id == self.po.pk)
                                          for s in self.students]
                self.assertEqual((zero.state, zero.score_pct, zero.coverage_pct), ("full", score, 100))
                self.assertEqual((partial.state, partial.score_pct, partial.coverage_pct), ("some", 80, 50))
                self.assertEqual((missing.state, missing.score_pct, missing.coverage_pct), ("none", None, 0))
                summary, unmapped = report.summaries
                self.assertEqual((summary.average_pct, summary.measured_count, summary.excluded_count), (average, 2, 1))
                self.assertEqual((unmapped.average_pct, unmapped.state_counts["unmeasured"]), (None, 3))
                records = self.read_csv(page.context["report_csv_url"])
                row = next(r for r in records if r["student_number"] == "0007" and r["outcome_code"] == "PO1")
                self.assertEqual((row["student_name"], Decimal(row["score_pct"])), ('Işık, "Ada"', score))
                self.assertEqual(len(row["source_enrollment_ids"].split("|")), 2 if kind == "program" else 1)
                self.assertEqual(records[0]["row_type"], "report")
                self.assertEqual(Decimal(records[-2]["score_pct"]), average)
                self.assertEqual(records[-2]["coverage_pct"], "")

    def test_repeated_mapped_course_excludes_cell_with_unknown_coverage(self):
        self.a.pk = None
        self.a.section = "repeat"
        self.a.save()
        Enrollment.objects.create(offering=self.a, student=self.students[1])
        rows = self.read_csv(reverse("program_report_csv", query={"framework": self.framework.pk}))
        affected = next(r for r in rows if r["student_number"] == "0008" and r["outcome_code"] == "PO1")
        self.assertEqual([affected[k] for k in ("state", "score_pct", "coverage_pct", "error_code")],
                         ["error", "", "", "calculation_error"])
        summary = rows[-2]
        self.assertEqual((Decimal(summary["score_pct"]), summary["excluded_count"], summary["error_count"]), (10, "2", "1"))

    def test_explicit_bad_filters_never_default_or_expand_scope(self):
        other = POFramework.objects.create(program=self.framework.program, version_number=3)
        for name in ("program_report_csv", "program_overview"):
            url = reverse(name)
            for query in ("?framework=", "?framework=abc", "?framework=0", "?framework=1&framework=2",
                          "?offering=1", "?student=1", "?framework=9223372036854775808"):
                self.assertEqual(self.client.get(url + query).status_code, 400)
            self.assertEqual(self.client.get(url, {"framework": other.pk, "offering": self.a.pk}).status_code, 404)
            self.assertEqual(self.client.get(url, {"framework": 99999}).status_code, 404)
        self.assertEqual(self.client.get(reverse("program_report_csv")).status_code, 400)
        self.assertEqual(self.client.get(reverse("program_overview")).status_code, 200)
        for name in ("student_outcomes", "student_report_csv"):
            url = reverse(name, args=[self.students[0].pk, other.pk])
            self.assertEqual(self.client.get(url, {"offering": self.a.pk}).status_code, 400)
        rows = self.read_csv(reverse("student_report_csv", args=[self.students[0].pk, other.pk]))
        self.assertEqual([r["row_type"] for r in rows], ["report"])

    def test_empty_roster_and_limits_apply_before_calculation(self):
        url = reverse("offering_report_csv", args=[self.a.pk])
        for constant, size in [("MAX_STUDENTS", 3), ("MAX_OUTCOMES", 2), ("MAX_CELLS", 6), ("MAX_SOURCE_PAIRS", 6)]:
            with self.subTest(constant=constant), patch("core.reporting." + constant, size):
                self.assertEqual(self.client.get(url).status_code, 200)
            with patch("core.reporting." + constant, size - 1), patch("core.reporting.calculate_course_po_achievement") as calc:
                self.assertContains(self.client.get(url), "narrower selection", status_code=400)
                calc.assert_not_called()
        self.a.enrollments.update(status="withdrawn")
        meta, *summaries = self.read_csv(url)
        self.assertEqual(meta["row_type"], "report")
        self.assertEqual(len(summaries), 2)
        for row in summaries:
            self.assertEqual((row["row_type"], row["score_pct"], row["excluded_count"]), ("summary", "", "0"))

    def test_spreadsheet_safety_after_whitespace_and_controls(self):
        for prefix in ("=", "+", "-", "@", "＝", "＋", "－", "＠"):
            for pad in ("", "  ", "\x01", "\u200b "):
                text = pad + prefix + "12"
                self.assertEqual(spreadsheet_text(text), "'" + text)
        for prefix in ("\r", "\n", "\t"):
            self.assertEqual(spreadsheet_text(prefix + "text"), "'" + prefix + "text")
        self.students[0].full_name = " \u200b＝2"
        self.students[0].save()
        rows = self.read_csv(reverse("student_report_csv", args=[self.students[0].pk, self.framework.pk]))
        self.assertEqual(rows[1]["student_name"], "' \u200b＝2")

    def test_framework_isolation_for_matching_course_and_outcome_codes(self):
        version = POFramework.objects.create(program=self.framework.program, version_number=3)
        other_po = ProgramOutcome.objects.create(framework=version, code="PO1")
        self.b.po_framework = version
        self.b.save()
        CoursePOContribution.objects.create(curriculum=self.b.curriculum, program_outcome=other_po, weight=1)
        rows = self.read_csv(reverse("program_report_csv", query={"framework": self.framework.pk, "offering": self.a.pk}))
        first = next(row for row in rows if row["student_number"] == "0007" and row["outcome_code"] == "PO1")
        self.assertEqual(Decimal(first["score_pct"]), 0)
        self.assertEqual(first["source_enrollment_ids"], str(self.students[0].enrollments.get(offering=self.a).pk))

    def test_unexpected_calculator_failure_is_visible(self):
        url = reverse("program_report_csv", query={"framework": self.framework.pk})
        with patch("core.reporting.calculate_student_po_achievement", side_effect=ValueError("unexpected")):
            with self.assertRaisesMessage(ValueError, "unexpected"):
                self.client.get(url)

    def test_cohort_options_remain_switchable_and_match_selection_validation(self):
        version = POFramework.objects.create(program=self.framework.program, version_number=3)
        for section, framework in (("v3", version), ("no-frame", None),
                                   ("bad-curr", self.framework)):
            offering = CourseOffering.objects.create(course=self.a.course, curriculum=self.a.curriculum,
                                                     instructor=self.a.instructor, po_framework=framework,
                                                     term="Fall", year=2026, section=section)
            if section == "bad-curr":
                CourseOffering.objects.filter(pk=offering.pk).update(curriculum=self.b.curriculum)
            for route in ("program_overview", "program_report_csv"):
                response = self.client.get(reverse(route), {"framework": self.framework.pk, "offering": offering.pk})
                self.assertEqual(response.status_code, 404)

        # B still appears when A is selected, including when B is an empty cohort.
        self.b.enrollments.update(status="withdrawn")
        query = {"framework": self.framework.pk}
        for selected in (None, self.a, self.b):
            if selected:
                query["offering"] = selected.pk
            response = self.client.get(reverse("program_overview"), query)
            self.assertEqual(response.status_code, 200)
            context = response.context
            self.assertEqual(list(context["cohort_offerings"]), [self.a, self.b])
            self.assertEqual(context["selected_cohort_offering_id"], selected.pk if selected else None)
            self.assertEqual([row["offering"] for row in context["classes"]], [selected] if selected else [self.a, self.b])
        self.assertEqual(response.context["report"].details, ())

    def test_program_limit_response_can_recover_without_calculations(self):
        overview = reverse("program_overview")
        # The default resolves to the same framework as an explicit request.
        with patch("core.reporting.MAX_STUDENTS", 2):
            for query in ({}, {"framework": self.framework.pk, "offering": self.a.pk}):
                with (patch("core.reporting.calculate_student_po_achievement") as calculate,
                      CaptureQueriesContext(connection) as queries):
                    response = self.client.get(overview, query)
                    self.assertContains(response, "narrower selection", status_code=400)
                    self.assertEqual(response.context["framework"], self.framework)
                    self.assertEqual(response.context["selected_cohort_offering_id"], query.get("offering"))
                    self.assertEqual(list(response.context["cohort_offerings"]), [self.a, self.b])
                    self.assertIsNone(response.context["report"])
                    self.assertIsNone(response.context["report_csv_url"])
                    self.assertContains(response, f"framework={self.framework.pk}&amp;offering={self.b.pk}", status_code=400)
                calculate.assert_not_called()
                self.assertFalse(any('"core_grade"' in q["sql"] for q in queries))

            csv_response = self.client.get(reverse("program_report_csv"), {"framework": self.framework.pk})
            self.assertEqual(csv_response.status_code, 400)
            self.assertFalse(csv_response.has_header("Content-Disposition"))
            narrowed = self.client.get(overview, {"framework": self.framework.pk, "offering": self.b.pk})
            self.assertEqual(narrowed.status_code, 200)
            self.assertEqual(narrowed.context["report"].students, (self.students[0],))
            self.read_csv(narrowed.context["report_csv_url"])

    def test_source_limit_in_cohort_counts_other_contributing_classes(self):
        # B has just one member, active in both A and B, with two framework POs.
        query = {"framework": self.framework.pk, "offering": self.b.pk}
        with (patch("core.reporting.MAX_SOURCE_PAIRS", 3),
              patch("core.reporting.calculate_student_po_achievement") as calculate):
            for route in ("program_report_csv", "program_overview"):
                self.assertContains(self.client.get(reverse(route), query), "narrower selection", status_code=400)
            calculate.assert_not_called()
        with patch("core.reporting.MAX_SOURCE_PAIRS", 4):
            report = self.client.get(reverse("program_overview"), query).context["report"]
            self.assertEqual(report.summaries[0].average_pct, 10)

    def test_size_recovery_respects_role_and_object_scope(self):
        User = get_user_model()
        student_user = User.objects.create_user("report-student")
        student = self.students[0]
        student.user = student_user
        student.save()
        extra = POFramework.objects.create(program=self.framework.program, version_number=3)
        other_program = Program.objects.create(code="OTHER")
        foreign = POFramework.objects.create(program=other_program, version_number=1)
        self.client.force_login(student_user)
        with patch("core.reporting.MAX_OUTCOMES", 1):
            response = self.client.get(reverse("student_outcomes", args=[student.pk, self.framework.pk]))
            self.assertContains(response, reverse("student_outcomes", args=[student.pk, extra.pk]), status_code=400)
            self.assertNotIn(foreign, response.context["frameworks"])
            self.assertEqual(self.client.get(reverse("student_outcomes", args=[student.pk, extra.pk])).status_code, 200)
            for args in ([self.students[1].pk, self.framework.pk], [student.pk, foreign.pk]):
                self.assertEqual(self.client.get(reverse("student_outcomes", args=args)).status_code, 404)
            self.assertEqual(self.client.get(reverse("program_overview")).status_code, 403)

        instructor_user = User.objects.create_user("report-instructor")
        instructor = self.a.instructor
        instructor.user = instructor_user
        instructor.save()
        self.b.instructor = Instructor.objects.create(full_name="Other instructor", email="other@example.invalid")
        self.b.save()
        self.client.force_login(instructor_user)
        with patch("core.reporting.MAX_STUDENTS", 2):
            response = self.client.get(reverse("offering_report", args=[self.a.pk]))
            self.assertContains(response, reverse("offering_detail", args=[self.a.pk]), status_code=400)
            self.assertEqual(list(response.context["offering_options"]), [self.a])
            self.assertEqual(self.client.get(reverse("offering_report", args=[self.b.pk])).status_code, 404)
            self.assertEqual(self.client.get(reverse("program_overview")).status_code, 403)

    def test_program_progress_and_outcomes_use_same_program_membership(self):
        outsider = Student.objects.create(program=Program.objects.create(code="OTHER"), student_number="outside")
        enrollment = Enrollment.objects.create(student=outsider, offering=self.b)
        Grade.objects.create(enrollment=enrollment, assessment=self.b.assessments.first(), score=100)
        query = {"framework": self.framework.pk, "offering": self.b.pk}
        page = self.client.get(reverse("program_overview"), query)
        self.assertEqual(page.status_code, 200)
        self.assertEqual(page.context["report"].students, (self.students[0],))
        progress, = page.context["classes"]
        self.assertEqual((progress["students"], progress["graded"], progress["expected"]), (1, 2, 2))
        self.assertEqual(page.context["report"].summaries[0].average_pct, 10)
        records = self.read_csv(page.context["report_csv_url"])
        self.assertNotIn("outside", [r["student_number"] for r in records])
        for name in ("offering_report", "offering_report_csv"):
            self.assertEqual(self.client.get(reverse(name, args=[self.b.pk])).status_code, 404)

    def test_legacy_recovery_exposes_only_existing_html_reports(self):
        self.client.force_login(get_user_model().objects.create_user("legacy-report", is_staff=True))
        with patch("core.reporting.MAX_STUDENTS", 2):
            response = self.page("program")
            self.assertEqual(response.status_code, 400)
            self.assertEqual(list(response.context["cohort_offerings"]), [self.a, self.b])
            self.assertIsNone(response.context["report_csv_url"])
            query = {"framework": self.framework.pk, "offering": self.b.pk}
            narrowed = self.client.get(reverse("program_overview"), query)
            self.assertEqual(narrowed.status_code, 200)
            self.assertIsNone(narrowed.context["report_csv_url"])
            self.assertEqual(self.client.get(reverse("program_report_csv"), query).status_code, 403)

    def test_offering_workspace_explains_mixed_roster_only_to_report_readers(self):
        workspace = reverse("offering_detail", args=[self.a.pk])
        report_url = reverse("offering_report", args=[self.a.pk])
        csv_url = reverse("offering_report_csv", args=[self.a.pk])
        warning = "active enrollments include a student outside the framework’s program"
        assigned = get_user_model().objects.create_user("assigned-reader")
        instructor = self.a.instructor
        instructor.user = assigned
        instructor.save()
        self.client.force_login(assigned)
        self.assertContains(self.client.get(workspace), f'href="{report_url}"')
        outsider = Student.objects.create(program=Program.objects.create(code="X"), student_number="X1")
        foreign = Enrollment.objects.create(student=outsider, offering=self.a)
        for user in (self.manager, assigned):
            self.client.force_login(user)
            page = self.client.get(workspace)
            self.assertContains(page, warning)
            self.assertNotContains(page, f'href="{report_url}"')
            for url in (report_url, csv_url):
                denial = self.client.get(url)
                self.assertNotContains(denial, warning, status_code=404)

        legacy = get_user_model().objects.create_user("staff-reader", is_staff=True)
        self.client.force_login(legacy)
        self.assertNotContains(self.client.get(workspace), warning)
        self.assertNotContains(self.client.get(workspace), f'href="{report_url}"')
        idle = get_user_model().objects.create_user("unassigned-reader")
        Instructor.objects.create(full_name="Unassigned", email="unassigned@example.invalid", user=idle)
        self.client.force_login(idle)
        self.assertNotContains(self.client.get(workspace), warning, status_code=404)
        foreign.status = "withdrawn"
        foreign.save()
        self.client.force_login(assigned)
        self.assertContains(self.client.get(workspace), f'href="{report_url}"')
        self.assertEqual(self.client.get(report_url).status_code, 200)

    def test_zero_padded_query_ids_select_the_same_authorized_objects(self):
        f, a = self.framework.pk, self.a.pk
        query = {"framework": f"{f:019d}", "offering": f"{a:03d}"}
        page = self.client.get(reverse("program_overview"), query)
        self.assertEqual(page.status_code, 200)
        self.assertEqual(page.context["report"].framework_id, f)
        self.assertEqual(page.context["report"].filters.cohort_offering_id, a)
        self.assertEqual(page.context["report_csv_url"], reverse("program_report_csv", query={"framework": f, "offering": a}))
        rows = self.read_csv(reverse("program_report_csv", query=query))
        self.assertEqual({(r["framework_id"], r["cohort_offering_id"]) for r in rows}, {(str(f), str(a))})
        version = POFramework.objects.create(program=self.framework.program, version_number=9)
        for name in ("program_report_csv", "program_overview"):
            url = reverse(name)
            for bad in ("000", f"{f:020d}", "００７"):
                self.assertEqual(self.client.get(url, {"framework": bad}).status_code, 400)
            self.assertEqual(self.client.get(url, {**query, "framework": f"{version.pk:03d}"}).status_code, 404)
            self.assertEqual(self.client.get(url + f"?framework={f}&framework=00{f}").status_code, 400)
        legacy = get_user_model().objects.create_user("legacy-padded", is_staff=True)
        self.client.force_login(legacy)
        self.assertEqual(self.client.get(reverse("program_report_csv"), query).status_code, 403)
