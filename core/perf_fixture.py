"""Deterministic fictional class for measurement (#52).

One program with eleven POs, one course offering with two assessments and two
learning outcomes mapped to two POs, and ``students`` enrolled students whose
grades mix recorded scores, recorded zeros, blank (NULL) scores and absent
grade rows. The shape matches the Sprint 3 review measurements in #35 so that
before/after comparisons for #50 and #51 use identical inputs.

``build_fixture`` only writes to a database that holds no academic records or
accounts, so it cannot reseed a developer's working database. The measurement
tools in ``docs/tools`` call it inside a temporary database they create.
"""

import hashlib
import json
from dataclasses import dataclass
from decimal import Decimal

from django.apps import apps
from django.contrib.auth.models import Group, User
from django.db import transaction

from core.access import COORDINATOR_GROUP
from core.management.commands.seed_pilot import OFFICIAL_PO_DESCRIPTIONS
from core.models import (
    Assessment, AssessmentLOMapping, Course, CourseCurriculum, CourseOffering,
    CoursePOContribution, Enrollment, Grade, Instructor, LearningOutcome,
    LOPOMapping, POFramework, Program, ProgramOutcome, Student,
)

FIXTURE_VERSION = 1
STANDARD_SIZES = (10, 100, 350)
PROGRAM_CODE = "PERF"
COURSE_CODE = "PERF311"
USERNAMES = {
    "administrator": "perf-admin",
    "coordinator": "perf-coordinator",
    "instructor": "perf-instructor",
    "student": "perf-student",
}
# Twelve fictional first and family names; Turkish letters exercise search.
FIRST_NAMES = ("Ayşe", "Çağrı", "Deniz", "Elif", "Gökhan", "İlker",
               "Işıl", "Mert", "Öykü", "Şule", "Ümit", "Zeynep")
FAMILY_NAMES = ("Akın", "Çetin", "Duru", "Ergin", "Güler", "Işıklı",
                "Kaplan", "Önal", "Sezer", "Şimşek", "Uslu", "Yalın")
# (Midterm out of 100, Project out of 50) by student number modulo 10.
# A score is recorded, 0, "blank" (Grade row with NULL score) or "absent"
# (no Grade row). Scores use the student number so values vary per row.
PATTERNS = {
    0: ("score", "score"),
    1: ("zero", "score"),      # a recorded zero is evidence, not missing
    2: ("score", "blank"),
    3: ("score", "absent"),
    4: ("absent", "absent"),   # no evidence at all
    5: ("blank", "blank"),
    6: ("score", "score"),
    7: ("score", "zero"),
    8: ("score", "score"),
    9: ("score", "score"),
}


class DisposableDatabaseRequired(RuntimeError):
    """The target database already holds academic records or accounts."""


@dataclass(frozen=True)
class Fixture:
    students: int
    program_id: int
    framework_id: int
    offering_id: int
    first_student_id: int
    users: dict
    digest: str


def student_name(number):
    first = FIRST_NAMES[(number - 1) % len(FIRST_NAMES)]
    family = FAMILY_NAMES[((number - 1) * 5) % len(FAMILY_NAMES)]
    return f"{first} {family} {number:04d}"


def planned_score(kind, number, maximum):
    if kind == "zero":
        return Decimal(0)
    if kind == "score":
        # 35%–99% of the maximum; never 0, so zeros come only from "zero".
        return Decimal(maximum) * Decimal(35 + (number * 37) % 65) / 100
    return None


def _require_empty_database():
    """Refuse unless every concrete core table and the user table are empty."""
    tables = [model for model in apps.get_app_config("core").get_models()
              if model._meta.managed and not model._meta.proxy]
    occupied = sorted(model.__name__ for model in tables if model._default_manager.exists())
    if User.objects.exists():
        occupied.append("User")
    if occupied:
        raise DisposableDatabaseRequired(
            "Refusing to build the measurement fixture in a database that already "
            f"contains {', '.join(occupied)} rows. Use a fresh, disposable database."
        )


@transaction.atomic
def build_fixture(students):
    """Create the fixture in an empty, migrated database and return its IDs."""
    if not isinstance(students, int) or students < 1:
        raise ValueError("students must be a positive integer")
    _require_empty_database()

    program = Program.objects.create(code=PROGRAM_CODE, name="Fictional Measurement Programme")
    framework = POFramework.objects.create(program=program, version_number=1)
    outcomes = {
        f"PO{number}": ProgramOutcome.objects.create(
            framework=framework, code=f"PO{number}", description=description)
        for number, description in enumerate(OFFICIAL_PO_DESCRIPTIONS, start=1)
    }

    accounts = {}
    for role, username in USERNAMES.items():
        user = User(username=username, is_staff=role == "administrator",
                    is_superuser=role == "administrator")
        user.set_unusable_password()
        user.save()
        accounts[role] = user
    Group.objects.get_or_create(name=COORDINATOR_GROUP)[0].user_set.add(accounts["coordinator"])
    instructor = Instructor.objects.create(
        user=accounts["instructor"], full_name="Fictional Measurement Instructor",
        email="perf.instructor@example.invalid")

    course = Course.objects.create(code=COURSE_CODE, title="Measurement Course (fictional)", credits=4)
    curriculum = CourseCurriculum.objects.create(course=course, version_number=1)
    offering = CourseOffering.objects.create(
        course=course, curriculum=curriculum, instructor=instructor, po_framework=framework,
        year=2026, term="Fall", section="PERF")
    lo1 = LearningOutcome.objects.create(curriculum=curriculum, code="LO1",
                                         description="Analyze requirements and constraints.")
    lo2 = LearningOutcome.objects.create(curriculum=curriculum, code="LO2",
                                         description="Design to stated requirements.")
    midterm = Assessment.objects.create(offering=offering, name="Midterm",
                                        max_score=100, course_grade_weight=40)
    project = Assessment.objects.create(offering=offering, name="Project",
                                        max_score=50, course_grade_weight=60)
    for assessment, outcome, weight in ((midterm, lo1, 60), (project, lo1, 40),
                                        (midterm, lo2, 40), (project, lo2, 100)):
        AssessmentLOMapping.objects.create(assessment=assessment, learning_outcome=outcome, weight=weight)
    for outcome, code, strength in ((lo1, "PO2", 2), (lo2, "PO2", 1), (lo2, "PO3", 5)):
        LOPOMapping.objects.create(learning_outcome=outcome, program_outcome=outcomes[code], strength=strength)
    for code, weight in (("PO2", 5), ("PO3", 5)):
        CoursePOContribution.objects.create(curriculum=curriculum, program_outcome=outcomes[code], weight=weight)

    roster = Student.objects.bulk_create(
        Student(program=program, student_number=f"PERF{number:04d}", full_name=student_name(number))
        for number in range(1, students + 1)
    )
    enrollments = Enrollment.objects.bulk_create(
        Enrollment(student=student, offering=offering, status="active") for student in roster
    )
    grades = []
    for number, enrollment in enumerate(enrollments, start=1):
        for assessment, kind in zip((midterm, project), PATTERNS[number % 10]):
            if kind != "absent":
                grades.append(Grade(enrollment=enrollment, assessment=assessment,
                                    score=planned_score(kind, number, assessment.max_score)))
    Grade.objects.bulk_create(grades)
    roster[0].user = accounts["student"]
    roster[0].save(update_fields=["user"])

    return Fixture(
        students=students, program_id=program.pk, framework_id=framework.pk,
        offering_id=offering.pk, first_student_id=roster[0].pk,
        users={role: user.pk for role, user in accounts.items()}, digest=fixture_digest(),
    )


def fixture_digest():
    """SHA-256 of every core row and fixture account, ordered by primary key.

    Two databases with the same digest hold the same measurement inputs,
    including primary keys, so query counts and timings are comparable.
    Time-of-creation columns are excluded.
    """
    content = {"version": FIXTURE_VERSION}
    for model in sorted(apps.get_app_config("core").get_models(), key=lambda m: m._meta.db_table):
        fields = [f.attname for f in model._meta.concrete_fields
                  if not getattr(f, "auto_now_add", False) and not getattr(f, "auto_now", False)]
        content[model._meta.db_table] = [
            [str(value) if value is not None else None for value in row]
            for row in model.objects.order_by("pk").values_list(*fields)
        ]
    content["auth_user"] = [
        [user.pk, user.username, user.is_staff, user.is_superuser, user.is_active,
         sorted(user.groups.values_list("name", flat=True))]
        for user in User.objects.order_by("pk")
    ]
    encoded = json.dumps(content, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()
