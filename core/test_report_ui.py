"""Report screens for #47: controls, evidence states, weight wording and contrast.

The fixture is #46's worked example. In offering A, `0007` scores 0/0 (a real 0),
`0008` has 80 and a missing grade, `0009` has no grades, and nothing measures PO2.
"""

import re
from io import StringIO
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils.html import escape

from .models import (Assessment, AssessmentLOMapping, Course, CourseCurriculum, CourseOffering,
                     CoursePOContribution, Enrollment, Grade, Instructor, LearningOutcome,
                     LOPOMapping, POFramework, Program, ProgramOutcome, Student)
from .templatetags.gnosis_ui import score_fill, score_text, share


def outcome_row(page, target):
    """The <details> block of one outcome row on a page, by its fragment (`outcome-12`)."""
    html = page if isinstance(page, str) else page.content.decode()
    match = re.search(rf'<details class="outcome[^"]*" id="{target}".*?</details>', html, re.S)
    assert match, f"no outcome row #{target}"
    return match.group(0)


class ReportScreenTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.manager = get_user_model().objects.create_superuser("report-ui-reader")
        cls.legacy = get_user_model().objects.create_user("report-ui-legacy", is_staff=True)
        cls.teacher = get_user_model().objects.create_user("report-ui-teacher")
        program = Program.objects.create(code="P", name="Pilot Program")
        cls.framework = POFramework.objects.create(program=program, version_number=2)
        cls.po = ProgramOutcome.objects.create(framework=cls.framework, code="PO1")
        cls.po2 = ProgramOutcome.objects.create(framework=cls.framework, code="PO2")
        instructor = Instructor.objects.create(full_name="Instructor", email="pilot@example.invalid", user=cls.teacher)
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
                        for name, number in [("Işık Ada", "0007"), ("Deniz", "0008"), ("Ece", "0009")]]
        for student, offering, scores in [(cls.students[0], cls.a, (0, 0)), (cls.students[1], cls.a, (80, None)),
                                          (cls.students[2], cls.a, (None, None)), (cls.students[0], cls.b, (20, 20))]:
            e = Enrollment.objects.create(student=student, offering=offering)
            for assessment, score in zip(offering.assessments.order_by("pk"), scores, strict=True):
                if score is not None:
                    Grade.objects.create(enrollment=e, assessment=assessment, score=score)
        cls.enrollment = cls.students[0].enrollments.get(offering=cls.a)

    def setUp(self):
        self.client.force_login(self.manager)

    def repeat_course_a(self):
        """#46's error variant: `0008` takes course A twice, so cumulative PO1 can't be calculated."""
        repeat = CourseOffering.objects.create(course=self.a.course, curriculum=self.a.curriculum,
                                               po_framework=self.framework, instructor=self.a.instructor,
                                               year=2026, term="Fall", section="repeat")
        Enrollment.objects.create(offering=repeat, student=self.students[1])

    def test_offering_report_keeps_zero_partial_missing_and_unmeasured_apart(self):
        response = self.client.get(reverse("offering_report", args=[self.a.pk]))
        self.assertContains(response, "<h1>A outcome report</h1>", html=True)
        self.assertContains(response, "Framework v2 · Scores from this class’s grades only · Generated ")
        self.assertContains(response, f'href="{response.context["report_csv_url"]}"')
        self.assertContains(response, "data-print hidden")
        evidence = reverse("enrollment_outcomes", args=[self.enrollment.pk])
        # A recorded zero stays a visible 0; partial, missing and unmeasured each keep their own look.
        self.assertRegex(response.content.decode(),
                         rf'class="cell full" href="{evidence}#outcome-{self.po.pk}"[^>]*>\s*0\s*</a>')
        self.assertContains(response, "Deniz, PO1: 80.00%, 50% graded")
        self.assertContains(response, 'title="Ece, PO1: not graded yet"')
        self.assertContains(response, 'title="Ece, PO2: not measured"')
        self.assertNotContains(response, 'class="cell error"')
        # The class average sits beside who it counts and who it leaves out, and why.
        self.assertContains(response, "<td><span class=\"sc\" style=\"--t:", count=1)
        self.assertContains(response, "40.0%</span></td>")
        self.assertContains(response, '<td class="num">2 of 3</td>')
        self.assertContains(response, '<td class="num">0 of 3</td>')
        self.assertContains(response, "Left out of the averages")
        self.assertContains(response, "PO1 (1 student)")
        self.assertContains(response, "this course doesn’t measure the PO")
        self.assertContains(response, "PO2 (3 students)")
        self.assertNotContains(response, "Can’t calculate")

    def test_course_workspace_links_the_report_only_where_it_opens(self):
        link = reverse("offering_report", args=[self.a.pk])
        page = reverse("offering_detail", args=[self.a.pk])
        for user, shown in [(self.manager, True), (self.teacher, True), (self.legacy, False)]:
            with self.subTest(user=user.username):
                self.client.force_login(user)
                response = self.client.get(page)
                (self.assertContains if shown else self.assertNotContains)(response, f'href="{link}"')
                self.assertEqual(self.client.get(link).status_code, 200 if shown else 403)
        self.client.force_login(self.manager)
        outsider = Student.objects.create(program=Program.objects.create(code="Q"), full_name="Outsider",
                                          student_number="0010")
        Enrollment.objects.create(student=outsider, offering=self.a)
        mixed = self.client.get(page)
        self.assertNotContains(mixed, f'href="{link}"')
        self.assertContains(mixed, "The outcome report is unavailable because active enrollments include a student "
                                   "outside the framework’s program.")
        self.assertEqual(self.client.get(link).status_code, 404)
        self.b.po_framework = None
        self.b.save()
        self.assertNotContains(self.client.get(reverse("offering_detail", args=[self.b.pk])), "Outcome report")

    def test_calculation_error_is_its_own_state_everywhere(self):
        self.repeat_course_a()
        overview = self.client.get(reverse("program_overview"), {"framework": self.framework.pk})
        self.assertContains(overview, 'class="cell error"', count=1)
        self.assertContains(overview, "Deniz, PO1: can’t be calculated")
        self.assertContains(overview, "the student takes a course that counts toward the PO more than once")
        self.assertContains(overview, "10.0%</span></td>")  # only 0007's cumulative 10 is averaged
        self.assertContains(overview, '<td class="num">1 of 3</td>')

        profile = self.client.get(reverse("student_outcomes", args=[self.students[1].pk, self.framework.pk]))
        row = outcome_row(profile, f"outcome-{self.po.pk}")
        self.assertIn('data-kind="error"', row)
        self.assertIn("Can’t calculate", row)
        self.assertIn("Can’t be calculated: a course is taken twice", row)
        self.assertIn("It isn’t a 0 and it isn’t missing grades", row)
        self.assertNotIn("Not measured", row)
        self.assertNotIn("Repeated course enrollments need", row)
        self.assertContains(profile, 'data-filter="error">Can’t calculate<b>1</b>')
        self.assertContains(profile, '<span class="col error"></span>', html=True)
        self.assertContains(profile, "PO1: can’t be calculated")
        self.assertContains(profile, "1 not covered by any course yet; 1 can’t be calculated")
        self.assertIn("Not measured", outcome_row(profile, f"outcome-{self.po2.pk}"))

    def test_profile_without_errors_has_no_error_filter(self):
        profile = self.client.get(reverse("student_outcomes", args=[self.students[0].pk, self.framework.pk]))
        self.assertNotContains(profile, 'data-filter="error"')
        self.assertContains(profile, 'data-filter-status="outcome-list" aria-live="polite"')
        self.assertContains(profile, "data-filter-empty hidden")
        self.assertContains(profile, "Framework v2 · All of the student’s active courses in this framework")

    def test_cohort_picker_says_whose_scores_are_shown(self):
        url = reverse("program_overview")
        everyone = self.client.get(url, {"framework": self.framework.pk})
        self.assertContains(everyone, '<option value="" disabled selected>Everyone in Pilot Program</option>', html=True)
        self.assertContains(everyone, "Framework v2 · Everyone in Pilot Program · Generated ")
        self.assertNotContains(everyone, "Show everyone")
        cohort = self.client.get(url, {"framework": self.framework.pk, "offering": self.a.pk})
        self.assertContains(cohort, f'<option value="{self.a.pk}" selected>Taking A, Fall 2026, section 1</option>',
                            html=True)
        self.assertContains(cohort, f'<option value="{self.b.pk}">Taking B, Fall 2026, section 1</option>', html=True)
        self.assertContains(cohort, "Students taking A (Fall 2026, section 1). Their PO scores still use all their "
                                    "courses in this framework")
        self.assertContains(cohort, f'href="?framework={self.framework.pk}">Show everyone</a>')
        self.assertIn(f"offering={self.a.pk}", cohort.context["report_csv_url"])
        self.assertContains(cohort, f'href="{escape(cohort.context["report_csv_url"])}"')
        # 0007's cumulative score still counts course B: 10, not offering A's 0.
        self.assertContains(cohort, "Işık Ada, PO1: 10.00%")

    def test_legacy_staff_see_no_download_but_can_print(self):
        self.client.force_login(self.legacy)
        for url in (reverse("program_overview"),
                    reverse("student_outcomes", args=[self.students[0].pk, self.framework.pk])):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertIsNone(response.context["report_csv_url"])
                self.assertNotContains(response, "Download CSV")
                self.assertContains(response, "data-print hidden")

    def test_relative_weights_show_their_share(self):
        profile = self.client.get(reverse("student_outcomes", args=[self.students[0].pk, self.framework.pk]))
        row = outcome_row(profile, f"outcome-{self.po.pk}")
        self.assertEqual(row.count("<b>50%</b><small>weight 1</small>"), 2)
        self.assertIn("as a share of the total weight (2)", row)
        self.assertNotIn("Weight 1<", row)

        evidence = self.client.get(reverse("enrollment_outcomes", args=[self.enrollment.pk]))
        self.assertContains(evidence, "50% of its score", count=2)
        self.assertContains(evidence, "(weight 1 of 2)", count=2)
        self.assertContains(evidence, "<b>50%</b><small>weight 1</small>", count=2)
        self.assertContains(evidence, "share of the total weight (2)")
        self.assertContains(evidence, "<b>100%</b><small>strength 1/5</small>")
        self.assertContains(evidence, "share of the total strength (1)")
        self.assertContains(evidence, f'<details class="outcome" id="outcome-{self.po.pk}" data-code="po1">')


class OutcomeLinkTests(TestCase):
    """Every chart bar and heat-map cell lands on exactly one row, and it is the outcome that was picked.

    PO1 and PÖ1 are both legal codes but share the slug "po1". Course C measures them; nothing measures PO2.
    """

    @classmethod
    def setUpTestData(cls):
        cls.manager = get_user_model().objects.create_superuser("report-link-reader")
        program = Program.objects.create(code="L", name="Link Program")
        cls.framework = POFramework.objects.create(program=program, version_number=1)
        outcomes = [ProgramOutcome.objects.create(framework=cls.framework, code=code)
                    for code in ("PO1", "PÖ1", "PO2")]
        course = Course.objects.create(code="C", credits=3)
        curriculum = CourseCurriculum.objects.create(course=course, version_number=1)
        cls.offering = CourseOffering.objects.create(
            course=course, curriculum=curriculum, po_framework=cls.framework, year=2026, term="Fall",
            instructor=Instructor.objects.create(full_name="Link Instructor", email="link@example.invalid"))
        cls.student = Student.objects.create(program=program, full_name="Lale", student_number="0100")
        cls.enrollment = Enrollment.objects.create(student=cls.student, offering=cls.offering)
        for po, score in zip(outcomes[:2], (70, 30)):
            lo = LearningOutcome.objects.create(curriculum=curriculum, code=f"LO-{po.code}")
            LOPOMapping.objects.create(learning_outcome=lo, program_outcome=po, strength=1)
            CoursePOContribution.objects.create(curriculum=curriculum, program_outcome=po, weight=1)
            assessment = Assessment.objects.create(offering=cls.offering, name=f"Task {po.code}", max_score=100)
            AssessmentLOMapping.objects.create(assessment=assessment, learning_outcome=lo, weight=1)
            Grade.objects.create(enrollment=cls.enrollment, assessment=assessment, score=score)

    def setUp(self):
        self.client.force_login(self.manager)

    def landing(self, html, target, code):
        """Exactly one element on the page carries the link's target, and it is `code`'s outcome row."""
        self.assertEqual(html.count(f'id="{target}"'), 1)
        self.assertIn(f'<span class="badge">{code}</span>', outcome_row(html, target))

    def test_chart_bars_open_their_own_outcome(self):
        html = self.client.get(reverse("student_outcomes", args=[self.student.pk, self.framework.pk])).content.decode()
        bars = re.findall(r'<a href="#([^"]+)" aria-label="([^":]+):', html)
        self.assertEqual([code for _, code in bars], ["PO1", "PO2", "PÖ1"])
        for target, code in bars:
            with self.subTest(code=code):
                self.landing(html, target, code)

    def test_heat_map_cells_open_their_own_outcome_on_the_page_they_link_to(self):
        program = (reverse("program_overview"), {"framework": self.framework.pk}, ["PO1", "PO2", "PÖ1"])
        offering = (reverse("offering_report", args=[self.offering.pk]), {}, ["PO1", "PÖ1"])  # PO2: see below
        for url, query, linked in (program, offering):
            html = self.client.get(url, query).content.decode()
            cells = re.findall(r'<a class="cell [a-z]+" href="([^"#]+)#([^"]+)"[^>]*title="Lale, ([^":]+):', html)
            self.assertEqual([code for *_, code in cells], linked)
            for path, target, code in cells:
                with self.subTest(url=url, code=code):
                    self.landing(self.client.get(path).content.decode(), target, code)

    def test_unmeasured_class_cell_is_labelled_text_beside_the_student_link(self):
        html = self.client.get(reverse("offering_report", args=[self.offering.pk])).content.decode()
        self.assertInHTML('<span class="cell unmeasured" title="Lale, PO2: not measured">'
                          '–<span class="sr-only">not measured</span></span>', html)
        evidence = reverse("enrollment_outcomes", args=[self.enrollment.pk])
        self.assertIn(f'<a href="{evidence}"><b>Lale</b></a>', html)
        # There is nothing to link to: the evidence page lists only the POs course C measures.
        self.assertNotIn("PO2", self.client.get(evidence).content.decode())


class PilotWeightTests(TestCase):
    """The instructor example: LO2's weights 40 and 100 are shares of 140, not "40%" and "100%"."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_pilot", stdout=StringIO())
        cls.user = get_user_model().objects.create_superuser("weights-reader")

    def test_relative_lo_weights_read_as_shares(self):
        self.client.force_login(self.user)
        enrollment = Enrollment.objects.get(student__student_number="PILOT001", offering__course__code="PILOT311")
        response = self.client.get(reverse("enrollment_outcomes", args=[enrollment.pk]))
        self.assertContains(response, "29% of its score")
        self.assertContains(response, "(weight 40 of 140)")
        self.assertContains(response, "71% of its score")
        self.assertContains(response, "(weight 100 of 140)")
        self.assertContains(response, "60% of its score")
        self.assertContains(response, "<b>67%</b><small>strength 2/5</small>")  # PO2: LO1 2 of 3
        self.assertNotContains(response, "· weight 40<")


class ShareAndContrastTests(SimpleTestCase):
    def test_share_rounds_relative_weights_to_whole_percentages(self):
        self.assertEqual([share(40, 140), share(100, 140), share(1, 3), share(2, 3), share(1, 300), share(0, 5)],
                         ["29%", "71%", "33%", "67%", "<1%", "0%"])
        self.assertEqual(share(1, 0), "")

    def test_informative_text_is_not_drawn_in_the_faint_decoration_grey(self):
        css = (Path(__file__).parent / "static" / "core" / "gnosis.css").read_text(encoding="utf-8")
        rules = dict(re.findall(r"^([^@/{}\n][^{}\n]*?)\s*\{([^{}]*)\}", css, re.M))
        for selector in (".score .val.na", ".bars .v.na", ".bars .c .n", ".tabs button b",
                         ".heat .cell.unmeasured", ".chev"):
            with self.subTest(selector=selector):
                self.assertIn(selector, rules)
                self.assertNotIn("var(--faint)", rules[selector])

    def test_heat_map_score_text_is_aa_on_its_tinted_cell(self):
        css = (Path(__file__).parent / "static" / "core" / "gnosis.css").read_text(encoding="utf-8")
        rule = re.search(r"^\.heat \.cell\.full, \.heat \.cell\.some \{([^}]*)\}", css, re.M).group(1)
        darker = re.search(r"color: color-mix\(in srgb, var\(--t\) (\d+)%, #000\)", rule)
        keep = int(darker.group(1)) / 100 if darker else 1  # 1 = plain var(--t)
        tint = int(re.search(r"background: color-mix\(in srgb, var\(--c\) (\d+)%, var\(--surface\)\)", rule).group(1)) / 100

        def rgb(hex_colour):
            return [int(hex_colour[i:i + 2], 16) for i in (1, 3, 5)]

        def luminance(colour):
            channels = [c / 255 for c in colour]
            r, g, b = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
            return 0.2126 * r + 0.7152 * g + 0.0722 * b

        for half in range(201):  # every half percent, 0–100
            score = half / 2
            text = [keep * c for c in rgb(score_text(score))]
            cell = [tint * c + (1 - tint) * 255 for c in rgb(score_fill(score))]  # --surface is white
            with self.subTest(score=score):
                self.assertGreaterEqual((luminance(cell) + 0.05) / (luminance(text) + 0.05), 4.5)

    def test_read_only_scrollers_can_be_scrolled_from_the_keyboard(self):
        templates = Path(__file__).parent / "templates" / "core"
        for name, label in (("enrollment_grade_history.html", "Grade history table"),
                            ("enrollment_outcomes.html", "Grades table"), ("_flow.html", "Score flow diagram")):
            with self.subTest(template=name):
                self.assertIn(f'tabindex="0" role="region" aria-label="{label}"',
                              (templates / name).read_text(encoding="utf-8"))

    def test_print_leaves_out_pickers_and_click_hints(self):
        css = (Path(__file__).parent / "static" / "core" / "gnosis.css").read_text(encoding="utf-8")
        printed = css[css.rindex("@media print"):]
        hidden = re.search(r"([^{}]*)\{\s*display:\s*none !important;", printed).group(1)
        for selector in (".program-pick", ".switcher", ".screen-only", ".report-filter", ".report-actions"):
            with self.subTest(selector=selector):
                self.assertIn(selector, [part.strip() for part in hidden.split(",")])
