"""#51: the class grade book in pages, so a 350-student class saves without an oversized request.

A page posts the CSRF token plus, per student, a revision and one score per assessment.
Django still refuses any request with more than DATA_UPLOAD_MAX_NUMBER_FIELDS (1,000) fields.
"""
import re

from django.conf import settings
from django.contrib.admin.models import LogEntry
from django.contrib.auth import get_user_model
from django.db import connection
from django.test import SimpleTestCase, TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from core.models import (Assessment, Course, CourseCurriculum, CourseOffering, Enrollment, Grade, Instructor,
                         Program, Student)
from core.views import GRADEBOOK_PAGE_SIZE, gradebook_page_size


def build_class(code, students, assessments):
    """A fictional class of `students` named "Student 001"… with `assessments` out of 100."""
    program = Program.objects.get_or_create(code="BIG", defaults={"name": "Large Class Program"})[0]
    course = Course.objects.create(code=code, credits=3)
    offering = CourseOffering.objects.create(
        course=course, curriculum=CourseCurriculum.objects.create(course=course, version_number=1),
        instructor=Instructor.objects.create(full_name=f"{code} Instructor", email=f"{code.lower()}@example.invalid"),
        year=2026, term="Fall")
    Assessment.objects.bulk_create(Assessment(offering=offering, name=f"Task {n}", max_score=100)
                                   for n in range(1, assessments + 1))
    people = Student.objects.bulk_create(Student(program=program, full_name=f"Student {n:03}",
                                                 student_number=f"{code}{n:03}") for n in range(1, students + 1))
    Enrollment.objects.bulk_create(Enrollment(offering=offering, student=student) for student in people)
    return offering


def page_data(response):
    """What the browser posts for the page in `response`, CSRF token included."""
    data = {"csrfmiddlewaretoken": "token"}
    for row in response.context["rows"]:
        for field in row["form"]:
            value = field.value()
            data[field.html_name] = "" if value is None else str(value)
    return data


class PageSizeTests(SimpleTestCase):
    def test_a_full_page_stays_within_the_field_limit(self):
        self.assertEqual(settings.DATA_UPLOAD_MAX_NUMBER_FIELDS, 1000)  # the protection itself is unchanged
        self.assertEqual(GRADEBOOK_PAGE_SIZE, 50)
        self.assertEqual([gradebook_page_size(n) for n in (1, 2, 19, 20, 40, 998)], [50, 50, 49, 47, 24, 1])
        for count in (1, 2, 10, 19, 20, 40, 100, 998):
            size = gradebook_page_size(count)
            with self.subTest(assessments=count, students=size):
                self.assertLessEqual(1 + size * (count + 1), 1000)
                # Either the usual 50, or one more student would not fit.
                self.assertTrue(size == GRADEBOOK_PAGE_SIZE or 1 + (size + 1) * (count + 1) > 1000)


class LargeClassGradebookTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.offering = build_class("BIG350", 350, 2)
        cls.quiz, cls.exam = cls.offering.assessments.order_by("pk")
        cls.enrollments = list(cls.offering.enrollments.order_by("student__full_name"))
        # Every student has a quiz grade (Student n scores n % 100, so some are a recorded 0); no exam is graded.
        Grade.objects.bulk_create(Grade(enrollment=e, assessment=cls.quiz, score=n % 100)
                                  for n, e in enumerate(cls.enrollments, start=1))
        cls.teacher = get_user_model().objects.create_user("big-class-teacher")
        Instructor.objects.filter(pk=cls.offering.instructor_id).update(user=cls.teacher)
        cls.admin = get_user_model().objects.create_superuser("big-class-admin")

    def setUp(self):
        self.client.force_login(self.teacher)
        self.url = reverse("offering_gradebook", args=[self.offering.pk])

    def grades(self):
        return {(g.enrollment_id, g.assessment_id): g.score for g in Grade.objects.all()}

    def test_350_students_open_in_pages_of_50_with_bounded_queries(self):
        with CaptureQueriesContext(connection) as queries:
            first = self.client.get(self.url)
        self.assertEqual(len(first.context["rows"]), 50)
        self.assertLess(len(queries), 2 * 50 + 25)  # two per student shown, not per student enrolled
        self.assertContains(first, "Students 1–50 of 350")
        self.assertContains(first, "Each save covers the students on this page.")
        self.assertContains(first, '<button class="btn btn-primary" type="submit">Save this page</button>', html=True)
        self.assertContains(first, '<a href="?page=2" rel="next">Next →</a>', html=True)
        self.assertLessEqual(len(page_data(first)), settings.DATA_UPLOAD_MAX_NUMBER_FIELDS)
        last = self.client.get(self.url, {"page": 7})
        self.assertEqual([row["enrollment"] for row in last.context["rows"]], self.enrollments[300:])
        self.assertContains(last, "Students 301–350 of 350")
        self.assertContains(last, '<a href="?page=7" aria-current="page" aria-label="Page 7"><b>7</b></a>', html=True)
        self.assertEqual(self.client.get(self.url, {"page": 99}).context["page"].number, 7)

    def test_a_page_saves_alone_and_returns_to_the_same_page(self):
        before = self.grades()
        data = page_data(self.client.get(self.url, {"page": 3}))
        first, last = self.enrollments[100], self.enrollments[149]
        data[f"e{first.pk}-score_{self.exam.pk}"] = "88"  # a new grade
        data[f"e{last.pk}-score_{self.quiz.pk}"] = "0"  # 50 becomes a recorded 0
        saved = self.client.post(f"{self.url}?page=3", data, follow=True)
        self.assertRedirects(saved, f"{self.url}?page=3")
        self.assertContains(saved, "Grades saved for 2 students on page 3. Scores are updated.")
        self.assertEqual(self.grades(), {**before, (first.pk, self.exam.pk): 88, (last.pk, self.quiz.pk): 0})
        self.assertEqual(LogEntry.objects.count(), 2)

    def test_the_whole_class_in_one_request_is_still_refused(self):
        before = self.grades()
        # What the one-page grade book posted for this class: 1 + 350 × 3 = 1,051 fields.
        data = {"csrfmiddlewaretoken": "token"}
        for enrollment in self.enrollments:
            data[f"e{enrollment.pk}-revision"] = "x"
            data[f"e{enrollment.pk}-score_{self.quiz.pk}"] = "1"
            data[f"e{enrollment.pk}-score_{self.exam.pk}"] = "1"
        self.assertEqual(len(data), 1051)
        with self.assertLogs("django.security.TooManyFieldsSent", "ERROR"):
            self.assertEqual(self.client.post(self.url, data).status_code, 400)
        self.assertEqual(self.grades(), before)
        self.assertEqual(LogEntry.objects.count(), 0)

    def test_page_boundary_with_many_assessments(self):
        wide = build_class("WIDE40", 30, 40)
        url = reverse("offering_gradebook", args=[wide.pk])
        self.client.force_login(self.admin)
        response = self.client.get(url)
        self.assertEqual(len(response.context["rows"]), 24)
        data = page_data(response)
        self.assertEqual(len(data), 1 + 24 * 41)  # 985 fields
        self.assertContains(self.client.post(url, data, follow=True), "No grades changed on page 1.")
        # One more student's fields cross the limit, and Django refuses the request before the view saves.
        extra = wide.enrollments.order_by("student__full_name")[24]
        data[f"e{extra.pk}-revision"] = "x"
        for assessment in wide.assessments.all():
            data[f"e{extra.pk}-score_{assessment.pk}"] = "1"
        self.assertEqual(len(data), 1 + 25 * 41)  # 1,026 fields
        with self.assertLogs("django.security.TooManyFieldsSent", "ERROR"):
            self.assertEqual(self.client.post(url, data).status_code, 400)
        self.assertFalse(Grade.objects.filter(enrollment__offering=wide).exists())

    def test_stale_row_rolls_back_the_whole_page(self):
        data = page_data(self.client.get(self.url, {"page": 2}))
        a, b = self.enrollments[50], self.enrollments[51]
        data[f"e{a.pk}-score_{self.exam.pk}"] = "70"
        data[f"e{b.pk}-score_{self.exam.pk}"] = "71"
        Grade.objects.filter(enrollment=b, assessment=self.quiz).update(score=99)  # a newer save elsewhere
        before = self.grades()
        stale = self.client.post(f"{self.url}?page=2", data)
        self.assertContains(stale, "Nothing was saved on this page. Fix the highlighted cells and save again.")
        self.assertContains(stale, "changed since you opened this page")
        self.assertContains(stale, '<a href="?page=2" data-discard>Reload grades (discards unsaved entries)</a>',
                            html=True)
        self.assertEqual(stale.context["page"].number, 2)
        self.assertEqual(self.grades(), before)  # a's 70 was written first and rolled back with b
        self.assertEqual(LogEntry.objects.count(), 0)

    def test_invalid_cell_keeps_the_search_page_and_typed_values(self):
        query = {"q": "Student 1", "page": 2}  # Student 100–199: two pages
        response = self.client.get(self.url, query)
        self.assertContains(response, "100 of 350 students match")
        self.assertEqual(response.context["rows"][0]["enrollment"].student.full_name, "Student 150")
        target = response.context["rows"][0]["enrollment"]
        data = page_data(response)
        data[f"e{target.pk}-score_{self.exam.pk}"] = "101"  # above the maximum of 100
        before = self.grades()
        invalid = self.client.post(f"{self.url}?q=Student+1&page=2", data)
        self.assertContains(invalid, "Nothing was saved on this page.")
        self.assertContains(invalid, 'value="Student 1"')
        # The typed 101 is shown again, and the page still knows the stored score (blank), so it counts as unsaved.
        cell = re.search(rf'<input[^>]*name="e{target.pk}-score_{self.exam.pk}"[^>]*>', invalid.content.decode())
        self.assertIn('value="101"', cell.group(0))
        self.assertIn('data-initial=""', cell.group(0))
        self.assertEqual((invalid.context["query"], invalid.context["page"].number), ("Student 1", 2))
        self.assertEqual(self.grades(), before)
        data[f"e{target.pk}-score_{self.exam.pk}"] = "100"
        fixed = self.client.post(f"{self.url}?q=Student+1&page=2", data, follow=True)
        self.assertRedirects(fixed, f"{self.url}?q=Student+1&page=2")
        self.assertContains(fixed, "Grades saved for 1 student on page 2.")
        self.assertEqual(self.grades()[(target.pk, self.exam.pk)], 100)

    def test_class_list_change_between_opening_and_saving_saves_nothing(self):
        data = page_data(self.client.get(self.url, {"page": 2}))
        data[f"e{self.enrollments[60].pk}-score_{self.exam.pk}"] = "50"
        newcomer = Student.objects.create(program=self.enrollments[0].student.program, full_name="Student 000",
                                          student_number="BIG350000")
        Enrollment.objects.create(offering=self.offering, student=newcomer)  # sorts first: every page shifts by one
        before = self.grades()
        shifted = self.client.post(f"{self.url}?page=2", data)
        self.assertContains(shifted, "do not match this roster page, for example because the class list changed")
        self.assertEqual(self.grades(), before)
        self.assertEqual(LogEntry.objects.count(), 0)

    def test_a_search_that_loses_its_only_match_still_says_nothing_was_saved(self):
        target = self.enrollments[0]
        response = self.client.get(self.url, {"q": "Student 001"})
        self.assertEqual([row["enrollment"] for row in response.context["rows"]], [target])
        data = page_data(response)
        data[f"e{target.pk}-score_{self.exam.pk}"] = "64"
        Student.objects.filter(pk=target.student_id).update(full_name="Renamed Student")  # in a second session
        before = self.grades()
        rejected = self.client.post(f"{self.url}?q=Student+001", data)
        self.assertContains(rejected, "No students match “Student 001”")
        self.assertContains(rejected, "Nothing was saved. The submitted grade fields do not match this roster page")
        self.assertContains(rejected, 'role="alert"')
        recover = f"{self.url}?q=Student+001"
        self.assertContains(rejected, f'<a href="{recover}" data-discard>Reload grades (discards unsaved entries)</a>',
                            html=True)
        self.assertEqual(self.grades(), before)
        self.assertEqual(LogEntry.objects.count(), 0)
        # The link reloads the same search, which is now an ordinary empty search: its empty state and nothing else.
        reloaded = self.client.get(recover)
        self.assertContains(reloaded, "No students match “Student 001”")
        self.assertNotContains(reloaded, "Nothing was saved")
        self.assertNotContains(reloaded, 'role="alert"')
        self.assertNotContains(reloaded, "data-grade-form")

    def test_a_save_into_an_emptied_class_still_says_nothing_was_saved(self):
        self.client.force_login(self.admin)
        for code, empty in (("NOSTUDENTS", "No students enrolled"), ("NOTASKS", "No assessments configured")):
            with self.subTest(empty):
                small = build_class(code, 1, 1)
                url = reverse("offering_gradebook", args=[small.pk])
                data = page_data(self.client.get(url))
                (small.enrollments if code == "NOSTUDENTS" else small.assessments).all().delete()
                rejected = self.client.post(url, data)
                self.assertContains(rejected, empty)
                self.assertContains(rejected, "Nothing was saved. The submitted grade fields do not match")
                self.assertContains(rejected, f'<a href="{url}" data-discard>Reload grades (discards unsaved entries)</a>',
                                    html=True)

    def test_search_by_turkish_name_or_number(self):
        Student.objects.filter(student_number="BIG350007").update(full_name="Student 007 Işıl")
        for query in ("ışıl", "IŞIL", "BIG350007", "350007"):
            with self.subTest(query=query):
                rows = self.client.get(self.url, {"q": query}).context["rows"]
                self.assertEqual([row["enrollment"].student.student_number for row in rows], ["BIG350007"])
        self.assertEqual(self.client.get(self.url, {"q": "isil"}).context["rows"], [])  # documented ASCII limitation
        nobody = self.client.get(self.url, {"q": "nobody"})
        self.assertContains(nobody, "No students match “nobody”")
        self.assertNotContains(nobody, "data-grade-form")

    def test_a_small_class_stays_on_one_page(self):
        small = build_class("SMALL", 3, 2)
        self.client.force_login(self.admin)
        response = self.client.get(reverse("offering_gradebook", args=[small.pk]))
        self.assertContains(response, "3 students")
        self.assertNotContains(response, "Pages of students")
        self.assertNotContains(response, "Each save covers")
        self.assertContains(response, '<button class="btn btn-primary" type="submit">Save grades</button>', html=True)
