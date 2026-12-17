"""Seed a new fictional #54 drill or check an explicitly named database read-only."""
import argparse
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

import django
from django.conf import settings

from config import settings as project
from docs.tools.sqlite_recovery import DATABASE


def configure(path, *, read_only):
    config = {k: getattr(project, k) for k in dir(project) if k.isupper()}
    name = path.resolve(strict=True).as_uri() + "?mode=ro" if read_only else str(path.resolve())
    config["DATABASES"] = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": name}}
    settings.configure(**config)
    django.setup()


def seed(directory):
    from django.core.management import call_command

    directory.mkdir(mode=0o700)
    path = directory / DATABASE
    path.touch(mode=0o600, exist_ok=False)
    configure(path, read_only=False)
    from django.db import transaction
    from core.grade_editor import write_grade
    from core.models import Grade
    from core.perf_fixture import build_fixture

    call_command("migrate", interactive=False, verbosity=0)
    with transaction.atomic():
        fixture = build_fixture(10)
        grade = Grade.objects.select_related("assessment", "enrollment__offering__instructor__user").get(
            enrollment__student__student_number="PERF0001", assessment__name="Project",
        )
        write_grade(grade.enrollment, grade.assessment, grade, Decimal("35.00"),
                    grade.enrollment.offering.instructor.user, source="Recovery drill")
    print(f"Base #52 fixture digest before the audited correction: {fixture.digest}")


def expect(label, actual, expected):
    if actual != expected:
        raise ValueError(f"{label}: expected {expected!r}, got {actual!r}")
    print(f"{label}: {actual}")


def verify(path):
    configure(path, read_only=True)
    from django.contrib.auth.models import User
    from django.core.management import call_command
    from django.db import connection
    from core.access import enrollments_for, offerings_for, role_for
    from core.grade_history import history_entries, history_row
    from core.models import Enrollment, Grade, LearningOutcome, ProgramOutcome
    from core.perf_fixture import USERNAMES
    from core.services.lo_calculator import calculate_lo_achievement
    from core.services.po_calculator import calculate_course_po_achievement
    from core.services.student_po_calculator import calculate_student_po_achievement
    from docs.tools.sqlite_recovery import inspect_database

    call_command("migrate", check_unapplied=True, interactive=False, verbosity=0)
    counts = inspect_database(connection.connection)["table_rows"]
    for table, count in {"core_student": 10, "core_enrollment": 10, "core_assessment": 2,
                         "core_grade": 17, "auth_user": 4, "django_admin_log": 1}.items():
        expect(table, counts[table], count)

    enroll = Enrollment.objects.get(student__student_number="PERF0001")
    for role, username in USERNAMES.items():
        user = User.objects.get(username=username)
        expect(username, role_for(user), role)
        request = SimpleNamespace(user=user, academic_role=role_for(user))
        visible = enrollments_for(request)
        if role == "student":
            expect("student can see only own enrollment", list(visible.values_list("pk", flat=True)), [enroll.pk])
        elif role == "instructor":
            expect("instructor assigned to offering", enroll.offering.instructor.user_id, user.pk)
            expect("instructor offering scope", list(offerings_for(request).values_list("pk", flat=True)),
                   [enroll.offering_id])
        else:
            expect(f"{role} enrollment scope", visible.count(), 10)

    def scores(number, assessment):
        return list(Grade.objects.filter(enrollment__student__student_number=number,
                                         assessment__name=assessment).values_list("score", flat=True))

    expect("recorded zero", scores("PERF0001", "Midterm"), [Decimal(0)])
    expect("corrected grade", scores("PERF0001", "Project"), [Decimal(35)])
    expect("NULL grade row", scores("PERF0002", "Project"), [None])
    expect("absent grade row", scores("PERF0003", "Project"), [])
    audit = history_row(history_entries(enroll.pk).get())
    expect("grade history", tuple(audit[k] for k in ("actor", "assessment", "old", "new", "operation", "source")),
           ("perf-instructor", "Project", "36.00", "35.00", "change", "Recovery drill"))

    lo = LearningOutcome.objects.get(code="LO1")
    po = ProgramOutcome.objects.get(code="PO3")
    partial = Enrollment.objects.get(student__student_number="PERF0002")
    missing = Enrollment.objects.get(student__student_number="PERF0004")
    cases = [
        ("PERF0001 LO1", calculate_lo_achievement(enroll, lo), (28, 100, "complete")),
        ("PERF0001 course PO3", calculate_course_po_achievement(enroll, po), (50, 100, "complete")),
        ("PERF0001 cumulative PO3", calculate_student_po_achievement(enroll.student, po), (50, 100, "complete")),
        ("PERF0002 LO1", calculate_lo_achievement(partial, lo), (44, 60, "provisional")),
        ("PERF0004 LO1", calculate_lo_achievement(missing, lo), (None, 0, "no_data")),
    ]
    for label, result, expected in cases:
        expect(label, (result["score"], result["coverage"], result["status"]), expected)
    print("Fictional recovery checks passed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("seed").add_argument("new_directory", type=Path)
    commands.add_parser("verify").add_argument("database", type=Path)
    args = parser.parse_args()
    if args.action == "seed":
        seed(args.new_directory)
    else:
        verify(args.database)


if __name__ == "__main__":
    main()
