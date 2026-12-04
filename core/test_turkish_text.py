"""Turkish-language usability and search regression checks.

Acıbadem is the pilot customer, so staff will type Turkish names (ç ğ ı İ ö ş ü)
into forms and search boxes. These tests verify that stored spellings are
preserved, explicit İ vs ı/I stay strict while plain lowercase i still matches
capital-I English words and names (e.g. instructor, introduction), NFC/NFD
normalization works across storage and queries, and queries exceeding
MAX_SEARCH_LENGTH (200 NFC code points) short-circuit before SQL.
"""
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from core.models import Course, CourseCurriculum, CourseOffering, Instructor, Program, Student
from core.turkish_search import MAX_SEARCH_LENGTH

TURKISH_NAME = "Ramazan Öztekin Çağrı Işıl Şükrü Güneş İnce"


class TurkishTextTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_pilot", stdout=StringIO())
        cls.program = Program.objects.get(code="PILOT")
        cls.admin = get_user_model().objects.create_superuser("turkish_text_admin")
        cls.student = Student.objects.create(
            full_name="Şule Çelik", student_number="TR0001", program=cls.program,
        )

    def setUp(self):
        self.client.force_login(self.admin)

    def search_students(self, query):
        response = self.client.get(reverse("student_list"), {"q": query})
        self.assertEqual(response.status_code, 200)
        return list(response.context["students"])

    def search_names(self, query):
        return [student.full_name for student in self.search_students(query)]

    def search_course_codes(self, query):
        response = self.client.get(reverse("course_list"), {"q": query})
        self.assertEqual(response.status_code, 200)
        return [offering.course.code for offering in response.context["offerings"]]

    def test_registration_keeps_every_turkish_letter(self):
        response = self.client.post(reverse("student_register"), {
            "full_name": f"  {TURKISH_NAME}  ",
            "student_number": "TR0002",
            "program": self.program.pk,
        }, follow=True)
        student = Student.objects.get(student_number="TR0002")
        self.assertEqual(student.full_name, TURKISH_NAME)
        self.assertContains(response, TURKISH_NAME)

    def test_turkish_name_appears_on_roster_after_enrollment(self):
        offering = CourseOffering.objects.get(course__code="PILOT321")
        self.client.post(
            reverse("student_enroll", args=[self.student.pk]), {"offering": offering.pk},
        )
        roster = self.client.get(reverse("offering_detail", args=[offering.pk]))
        self.assertContains(roster, "Şule Çelik")

    def test_search_with_the_same_spelling_finds_the_student(self):
        for query in ("Şule", "Çelik", "Şule Çelik", "ule"):
            with self.subTest(query=query):
                self.assertIn("Şule Çelik", self.search_names(query))

    def test_search_ignores_case_for_ascii_letters(self):
        Student.objects.create(full_name="Pilot Ramazan", student_number="TR0003",
                               program=self.program)
        for query in ("ramazan", "RAMAZAN", "Ramazan"):
            with self.subTest(query=query):
                self.assertIn("Pilot Ramazan", self.search_names(query))

    def test_search_ignores_case_for_turkish_letters(self):
        for query in ("çelik", "şule", "ÇELİK", "ŞULE"):
            with self.subTest(query=query):
                self.assertIn("Şule Çelik", self.search_names(query))

    def test_search_minimal_pairs_keep_explicit_i_variants_strict_and_normalize_nfd(self):
        Student.objects.create(
            full_name="Çağrı Güneş Öztekin Ünal", student_number="TR0010", program=self.program,
        )
        # Minimal pairs differing ONLY in dotted İ vs dotless I
        Student.objects.create(
            full_name="İpek Şahin", student_number="TR0011", program=self.program,
        )
        Student.objects.create(
            full_name="Ipek Şahin", student_number="TR0012", program=self.program,
        )
        # Decomposed NFD spelling stored in the database
        Student.objects.create(
            full_name="I\u0307lknur Kaya", student_number="TR0013", program=self.program,
        )
        Student.objects.create(
            full_name="Isabel Duarte", student_number="TR0014", program=self.program,
        )

        # All other Turkish pairs match across upper/lower case
        for query in ("çağrı", "ÇAĞRI", "güneş", "GÜNEŞ", "öztekin", "ÖZTEKİN", "ünal", "ÜNAL"):
            with self.subTest(query=query):
                self.assertIn("Çağrı Güneş Öztekin Ünal", self.search_names(query))

        # Explicit dotted İ matches ONLY TR0011 (İpek), never TR0012 (Ipek)
        for query in ("İPEK", "I\u0307pek"):
            with self.subTest(query=query):
                numbers = [s.student_number for s in self.search_students(query)]
                self.assertEqual(numbers, ["TR0011"])

        # Explicit dotless ı / I matches ONLY TR0012 (Ipek), never TR0011 (İpek)
        for query in ("ıpek", "IPEK"):
            with self.subTest(query=query):
                numbers = [s.student_number for s in self.search_students(query)]
                self.assertEqual(numbers, ["TR0012"])

        # Plain lowercase i matches both dotted İ and capital-I forms
        lowercase_i_numbers = [s.student_number for s in self.search_students("ipek")]
        self.assertCountEqual(lowercase_i_numbers, ["TR0011", "TR0012"])
        self.assertEqual(
            [s.student_number for s in self.search_students("isabel")], ["TR0014"],
        )

        # Stored decomposed NFD spelling matches precomposed NFC query
        nfd_numbers = [s.student_number for s in self.search_students("ilknur")]
        self.assertEqual(nfd_numbers, ["TR0013"])

        # Original stored spellings are preserved untouched
        self.assertEqual(Student.objects.get(student_number="TR0011").full_name, "İpek Şahin")
        self.assertEqual(Student.objects.get(student_number="TR0012").full_name, "Ipek Şahin")
        self.assertEqual(Student.objects.get(student_number="TR0013").full_name, "I\u0307lknur Kaya")

    def test_course_search_keeps_english_capital_i_queries_working(self):
        # Seeded instructor "Fictional Pilot Instructor" teaches PILOT311 and PILOT321
        instructor_hits = self.search_course_codes("instructor")
        self.assertIn("PILOT311", instructor_hits)
        self.assertIn("PILOT321", instructor_hits)

        # English course title starting with capital I matches lowercase queries
        course = Course.objects.create(
            code="FIC101", title="Introduction to Programming", credits=3.0,
        )
        curriculum = CourseCurriculum.objects.create(course=course, version_number=1)
        instructor = Instructor.objects.first()
        CourseOffering.objects.create(
            course=course, curriculum=curriculum, instructor=instructor,
            year=2026, term="Fall", section="1",
        )
        for query in ("introduction", "intro"):
            with self.subTest(query=query):
                self.assertIn("FIC101", self.search_course_codes(query))

    def test_search_identifiers_negative_queries_and_length_bound(self):
        # Identifier and program code ASCII matching
        for query in ("tr0001", "TR0001", "pilot001", "PILOT001"):
            with self.subTest(query=query):
                self.assertTrue(len(self.search_names(query)) >= 1)

        # Negative / empty result and SQL LIKE characters treated literally
        for query in ("Olmayan Öğrenci", "%", "_"):
            with self.subTest(query=query):
                self.assertEqual(self.search_names(query), [])

        # Exact 200-char boundary matches; 201-char query short-circuits without search SQL
        max_name = "Ş" * MAX_SEARCH_LENGTH
        Student.objects.create(
            full_name=max_name, student_number="TR0200", program=self.program,
        )
        course = Course.objects.create(code="TR200", title=max_name, credits=3.0)
        curriculum = CourseCurriculum.objects.create(course=course, version_number=1)
        instructor = Instructor.objects.first()
        CourseOffering.objects.create(
            course=course, curriculum=curriculum, instructor=instructor,
            year=2026, term="Fall", section="1",
        )

        # 200 NFC code points: finds both student and course offering
        self.assertEqual(self.search_names(max_name), [max_name])
        course_resp_ok = self.client.get(reverse("course_list"), {"q": max_name})
        self.assertEqual(course_resp_ok.status_code, 200)
        self.assertEqual(len(course_resp_ok.context["offerings"]), 1)

        # 201 NFC code points: returns empty on both endpoints without executing search SQL
        over_limit = max_name + "ş"
        for url_name, context_key in (("student_list", "students"), ("course_list", "offerings")):
            with self.subTest(endpoint=url_name):
                with CaptureQueriesContext(connection) as ctx:
                    resp = self.client.get(reverse(url_name), {"q": over_limit})
                self.assertEqual(resp.status_code, 200)
                self.assertEqual(list(resp.context[context_key]), [])
                executed_sql = "\n".join(q["sql"] for q in ctx.captured_queries)
                self.assertNotIn("tr_fold", executed_sql)
                self.assertNotIn("plain_fold", executed_sql)
                self.assertNotIn("INSTR", executed_sql)
