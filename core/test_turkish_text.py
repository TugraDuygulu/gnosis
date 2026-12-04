"""Turkish-language usability and search regression checks.

Acıbadem is the pilot customer, so staff will type Turkish names (ç ğ ı İ ö ş ü)
into forms and search boxes. These tests verify the field-specific SQLite search
policy:
- Student and instructor names use strict Turkish folding (i/İ distinct from
  ı/I, including stored lowercase and one-character queries).
- Course titles and program names accept Turkish or plain Unicode lowercase
  matching (e.g. intro / introduction -> Introduction to Programming).
- Student numbers and program/course codes keep ASCII icontains, including
  leading zeros.
- Stored spellings are preserved, NFC/NFD normalization works across storage
  and queries, and queries exceeding MAX_SEARCH_LENGTH (200 NFC code points)
  short-circuit before SQL.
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

    def test_student_name_strict_turkish_matching_single_char_nfd_and_program_field(self):
        # Program code/name and numeric IDs contain no i/İ/I/ı so matches among
        # these records can only come from full_name.
        strict_program = Program.objects.create(code="TSTS", name="Test Program")
        Student.objects.create(
            full_name="Çağrı Güneş Öztekin Ünal", student_number="9900", program=strict_program,
        )
        Student.objects.create(
            full_name="İpek", student_number="9901", program=strict_program,
        )
        Student.objects.create(
            full_name="ipek", student_number="9902", program=strict_program,
        )
        Student.objects.create(
            full_name="Ipek", student_number="9903", program=strict_program,
        )
        Student.objects.create(
            full_name="ıpek", student_number="9904", program=strict_program,
        )
        # Decomposed NFD spelling stored in the database
        Student.objects.create(
            full_name="I\u0307lknur Kaya", student_number="9905", program=strict_program,
        )
        Student.objects.create(
            full_name="Isabel Duarte", student_number="9906", program=strict_program,
        )

        def strict_hits(query):
            return [
                s.student_number
                for s in self.search_students(query)
                if s.program_id == strict_program.pk
            ]

        # Non-i Turkish pairs match across upper/lower case
        for query in ("çağrı", "ÇAĞRI", "güneş", "GÜNEŞ", "öztekin", "ÖZTEKİN", "ünal", "ÜNAL"):
            with self.subTest(query=query):
                self.assertEqual(strict_hits(query), ["9900"])

        # Dotted i/İ matches İpek (9901) and ipek (9902), never Ipek (9903) or ıpek (9904)
        for query in ("ipek", "İPEK", "I\u0307pek"):
            with self.subTest(query=query):
                self.assertCountEqual(strict_hits(query), ["9901", "9902"])

        # Dotless ı/I matches Ipek (9903) and ıpek (9904), never İpek (9901) or ipek (9902)
        for query in ("ıpek", "IPEK"):
            with self.subTest(query=query):
                self.assertCountEqual(strict_hits(query), ["9903", "9904"])

        # One-character queries keep dotted i/İ strictly distinct from dotless ı/I
        for query in ("i", "İ"):
            with self.subTest(single_char=query):
                # 9900 (Öztekin), 9901 (İpek), 9902 (ipek), 9905 (I\u0307lknur) have dotted i/İ
                self.assertCountEqual(strict_hits(query), ["9900", "9901", "9902", "9905"])
        for query in ("I", "ı"):
            with self.subTest(single_char=query):
                # 9900 (Çağrı), 9903 (Ipek), 9904 (ıpek), 9906 (Isabel) have dotless ı/I
                self.assertCountEqual(strict_hits(query), ["9900", "9903", "9904", "9906"])

        # Stored decomposed NFD spelling matches precomposed NFC query
        self.assertEqual(strict_hits("ilknur"), ["9905"])

        # Strict name trade-off: Isabel requires capital I or dotless ı at position 0
        self.assertEqual(strict_hits("isabel"), [])
        for query in ("Isabel", "ısabel"):
            with self.subTest(query=query):
                self.assertEqual(strict_hits(query), ["9906"])

        # Program name accepts Turkish or plain Unicode lowercase matching; verify match field
        info_program = Program.objects.create(code="SYST", name="Information Systems")
        info_student = Student.objects.create(
            full_name="Zehra Kara", student_number="0099", program=info_program,
        )
        info_hits = self.search_students("information")
        self.assertEqual([s.student_number for s in info_hits], ["0099"])
        self.assertNotIn("information", info_student.full_name.lower())
        self.assertNotIn("information", info_student.student_number.lower())
        self.assertNotIn("information", info_program.code.lower())
        self.assertIn("information", info_program.name.lower())

        # Identifier matching preserves leading zeros
        self.assertEqual(
            [s.student_number for s in self.search_students("0099")], ["0099"],
        )

        # Original stored spellings are preserved untouched
        self.assertEqual(Student.objects.get(student_number="9901").full_name, "İpek")
        self.assertEqual(Student.objects.get(student_number="9902").full_name, "ipek")
        self.assertEqual(Student.objects.get(student_number="9903").full_name, "Ipek")
        self.assertEqual(Student.objects.get(student_number="9904").full_name, "ıpek")
        self.assertEqual(Student.objects.get(student_number="9905").full_name, "I\u0307lknur Kaya")

    def test_course_search_field_specific_rules(self):
        # Instructor names use strict Turkish folding: "Fictional Pilot Instructor"
        # requires capital I or dotless ı for "Instructor"
        self.assertEqual(self.search_course_codes("instructor"), [])
        for query in ("Instructor", "ınstructor"):
            with self.subTest(query=query):
                hits = self.search_course_codes(query)
                self.assertIn("PILOT311", hits)
                self.assertIn("PILOT321", hits)

        # Course titles accept Turkish or plain Unicode lowercase matching
        course = Course.objects.create(
            code="FIC101", title="Introduction to Programming", credits=3.0,
        )
        curriculum = CourseCurriculum.objects.create(course=course, version_number=1)
        instructor = Instructor.objects.first()
        offering = CourseOffering.objects.create(
            course=course, curriculum=curriculum, instructor=instructor,
            year=2026, term="Fall", section="1",
        )
        for query in ("intro", "introduction"):
            with self.subTest(query=query):
                self.assertEqual(self.search_course_codes(query), ["FIC101"])
                # Verify match came from course.title, not code or instructor name
                self.assertNotIn(query, offering.course.code.lower())
                self.assertNotIn(query, offering.instructor.full_name.lower())
                self.assertIn(query, offering.course.title.lower())

        # Course titles still fold Turkish letters
        tr_course = Course.objects.create(
            code="TR101", title="Ölçme ve Değerlendirme", credits=3.0,
        )
        tr_curriculum = CourseCurriculum.objects.create(course=tr_course, version_number=1)
        CourseOffering.objects.create(
            course=tr_course, curriculum=tr_curriculum, instructor=instructor,
            year=2026, term="Fall", section="1",
        )
        for query in ("ölçme", "ÖLÇME", "değerlendirme", "DEĞERLENDİRME"):
            with self.subTest(query=query):
                self.assertEqual(self.search_course_codes(query), ["TR101"])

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
