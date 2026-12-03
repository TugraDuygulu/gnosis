"""Turkish-language usability and search regression checks.

Acıbadem is the pilot customer, so staff will type Turkish names (ç ğ ı İ ö ş ü)
into forms and search boxes. These tests verify that stored spellings are
preserved and that Turkish case-folding search works across upper/lower case
while keeping i/İ distinct from ı/I.
"""
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from core.models import CourseOffering, Program, Student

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

    def search_names(self, query):
        response = self.client.get(reverse("student_list"), {"q": query})
        self.assertEqual(response.status_code, 200)
        return [student.full_name for student in response.context["students"]]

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

    def test_search_folds_all_turkish_pairs_and_keeps_i_and_dotless_i_distinct(self):
        Student.objects.create(
            full_name="Çağrı Güneş Öztekin Ünal", student_number="TR0010", program=self.program,
        )
        Student.objects.create(
            full_name="İrem İnce", student_number="TR0011", program=self.program,
        )
        Student.objects.create(
            full_name="Irmak Işık", student_number="TR0012", program=self.program,
        )

        # All Turkish pairs match across upper/lower case
        for query in ("çağrı", "ÇAĞRI", "güneş", "GÜNEŞ", "öztekin", "ÖZTEKİN", "ünal", "ÜNAL"):
            with self.subTest(query=query):
                self.assertIn("Çağrı Güneş Öztekin Ünal", self.search_names(query))

        # Dotted i / İ matches İrem İnce, NOT Irmak Işık (including decomposed NFD input)
        for query in ("irem", "İREM", "ince", "İNCE", "I\u0307rem"):
            with self.subTest(query=query):
                results = self.search_names(query)
                self.assertIn("İrem İnce", results)
                self.assertNotIn("Irmak Işık", results)

        # Dotless ı / I matches Irmak Işık, NOT İrem İnce
        for query in ("ırmak", "IRMAK", "ışık", "IŞIK"):
            with self.subTest(query=query):
                results = self.search_names(query)
                self.assertIn("Irmak Işık", results)
                self.assertNotIn("İrem İnce", results)

        # Original stored spelling is preserved untouched
        self.assertEqual(Student.objects.get(student_number="TR0011").full_name, "İrem İnce")
        self.assertEqual(Student.objects.get(student_number="TR0012").full_name, "Irmak Işık")

    def test_search_identifiers_negative_queries_and_length_bound(self):
        # Identifier and program code ASCII matching
        for query in ("tr0001", "TR0001", "pilot001", "PILOT001"):
            with self.subTest(query=query):
                self.assertTrue(len(self.search_names(query)) >= 1)

        # Negative / empty result and SQL LIKE characters treated literally
        for query in ("Olmayan Öğrenci", "%", "_"):
            with self.subTest(query=query):
                self.assertEqual(self.search_names(query), [])

        # Overly long query is bounded and returns empty cleanly
        self.assertEqual(self.search_names("ç" * 250), [])
