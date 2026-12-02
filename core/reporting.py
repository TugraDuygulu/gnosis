"""Authorized, read-only report data shared by the HTML and CSV adapters."""

from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from types import MappingProxyType

from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Count, Exists, F, OuterRef, Q
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils.timezone import now

from .access import INSTRUCTOR, LEGACY, MANAGERS, STUDENT, offerings_for, role_for, students_for
from .models import Enrollment, LOPOMapping, POFramework, ProgramOutcome, Student
from .services.po_calculator import calculate_course_po_achievement
from .services.student_po_calculator import RepeatedCourseError, calculate_student_po_achievement

STATES = ("full", "some", "none", "unmeasured", "error")
MAX_STUDENTS = 500
MAX_OUTCOMES = 25
MAX_CELLS = 10_000
MAX_SOURCE_PAIRS = 50_000


class ReportSelectionError(ValueError):
    """An invalid or over-limit selection, suitable for a client-facing 400."""


class ReportLimitExceeded(ReportSelectionError):
    """A valid, authorized selection exceeded a size limit before calculation."""

    def __init__(self, framework):
        super().__init__("This report exceeds the pilot limits. Choose a narrower selection.")
        self.framework = framework


@dataclass(frozen=True)
class Filters:
    student_id: int | None
    offering_id: int | None
    cohort_offering_id: int | None


@dataclass(frozen=True)
class Detail:
    student_id: int
    student_number: str
    student_name: str
    outcome_id: int
    outcome_code: str
    source_enrollment_ids: tuple[int, ...]
    unmapped_enrollment_ids: tuple[int, ...]
    state: str
    score_pct: Decimal | None
    coverage_pct: Decimal | None
    error_code: str | None


@dataclass(frozen=True)
class Summary:
    outcome_id: int
    outcome_code: str
    average_pct: Decimal | None
    measured_count: int
    excluded_count: int
    state_counts: MappingProxyType


@dataclass(frozen=True)
class Report:
    report_type: str
    generated_at_utc: datetime
    program_id: int
    framework_id: int
    framework_version: int
    filters: Filters
    details: tuple[Detail, ...]
    summaries: tuple[Summary, ...]
    # Page adapters also need the roster for zero-PO reports and original course
    # breakdowns for student drilldowns. These never become CSV columns.
    students: tuple[Student, ...] = field(default=(), repr=False)
    outcomes: tuple[ProgramOutcome, ...] = field(default=(), repr=False)
    student_breakdowns: tuple = field(default=(), repr=False)


def evidence_state(result, has_source):
    if result.get("error"):
        return "error"
    if not has_source:
        return "unmeasured"
    if result["score"] is None:
        return "none"
    return "full" if result["status"] == "complete" else "some"


def report_frameworks():
    return POFramework.objects.select_related("program").order_by("program__code", "version_number", "pk")


def report_offerings(request):
    return offerings_for(request).filter(
        curriculum__course_id=F("course_id"), po_framework__isnull=False,
    ).select_related("course", "po_framework").order_by("course__code", "-year", "term", "section", "pk")


def offering_report_choices(request):
    # The offering report covers its whole active roster. It cannot mix
    # students from other programs into the offering framework's outcome rows.
    foreign_members = Enrollment.objects.filter(offering_id=OuterRef("pk"), status="active").exclude(
        student__program_id=OuterRef("po_framework__program_id")
    )
    return report_offerings(request).filter(~Exists(foreign_members))


def _summaries(outcomes, details):
    by_outcome = {po.pk: Counter() for po in outcomes}
    totals = {po.pk: Decimal(0) for po in outcomes}
    for row in details:
        by_outcome[row.outcome_id][row.state] += 1
        if row.score_pct is not None:
            totals[row.outcome_id] += row.score_pct
    for po in outcomes:
        counts = by_outcome[po.pk]
        measured = counts["full"] + counts["some"]
        yield Summary(po.pk, po.code, totals[po.pk] / measured if measured else None,
                      measured, counts.total() - measured,
                      MappingProxyType({s: counts[s] for s in STATES}))


def _authorized_selection(request, kind, delivery, student_id, framework_id, offering_id, cohort_id):
    roles = {"student": (*MANAGERS, STUDENT), "offering": (*MANAGERS, INSTRUCTOR), "program": MANAGERS}
    if kind not in roles or delivery not in ("html", "csv"):
        raise ReportSelectionError("Unknown report type or delivery.")
    allowed = roles[kind]
    if kind in ("student", "program") and delivery == "html":
        allowed = (*allowed, LEGACY)
    request.academic_role = role_for(request.user)
    if request.academic_role not in allowed:
        raise PermissionDenied

    ids = (student_id, framework_id, offering_id, cohort_id)
    if any(v is not None and (type(v) is not int or not 0 < v < 2**63) for v in ids):
        raise ReportSelectionError("Invalid report identifier.")
    if kind == "student":
        if not student_id or not framework_id or offering_id or cohort_id:
            raise ReportSelectionError("Select one student and one framework.")
        student = get_object_or_404(students_for(request), pk=student_id)
        framework = get_object_or_404(POFramework, pk=framework_id, program_id=student.program_id)
        return framework, Student.objects.filter(pk=student.pk), None

    if kind == "offering":
        if not offering_id or student_id or framework_id or cohort_id:
            raise ReportSelectionError("Select one offering.")
        offering = get_object_or_404(offering_report_choices(request), pk=offering_id)
        students = Student.objects.filter(enrollments__offering=offering, enrollments__status="active")
        return offering.po_framework, students, offering

    if student_id or offering_id or (not framework_id and (delivery == "csv" or cohort_id)):
        raise ReportSelectionError("Select a framework for this report.")
    if framework_id:
        framework = get_object_or_404(POFramework, pk=framework_id)
    else:
        framework = report_frameworks().annotate(
            active_enrollments=Count("offerings__enrollments",
                                     filter=Q(offerings__enrollments__status="active"), distinct=True)
        ).order_by("-active_enrollments", "program__code", "version_number", "pk").first()
        if framework is None:
            raise Http404
    students = Student.objects.filter(program_id=framework.program_id)
    if cohort_id:
        cohort = get_object_or_404(report_offerings(request), pk=cohort_id, po_framework=framework)
        students = students.filter(enrollments__offering=cohort, enrollments__status="active")
    return framework, students, None


@transaction.atomic
def build_report(request, *, report_type, delivery, student_id=None, framework_id=None,
                 offering_id=None, cohort_offering_id=None) -> Report:
    framework, roster, offering = _authorized_selection(
        request, report_type, delivery, student_id, framework_id, offering_id, cohort_offering_id,
    )
    students = tuple(roster.order_by("full_name", "pk")[:MAX_STUDENTS + 1])
    outcomes = tuple(sorted(framework.program_outcomes.all()[:MAX_OUTCOMES + 1],
                            key=lambda po: (len(po.code), po.code, po.pk)))
    if (len(students) > MAX_STUDENTS or len(outcomes) > MAX_OUTCOMES
            or len(students) * len(outcomes) > MAX_CELLS):
        raise ReportLimitExceeded(framework)
    enrollments = Enrollment.objects.filter(student_id__in=[s.pk for s in students],
                                            offering__po_framework=framework, status="active")
    if offering:
        enrollments = enrollments.filter(offering=offering)
    if enrollments.count() * len(outcomes) > MAX_SOURCE_PAIRS:
        raise ReportLimitExceeded(framework)
    if enrollments.exclude(offering__curriculum__course_id=F("offering__course_id")).exists():
        raise Http404

    if offering:
        by_student = {e.student_id: e for e in enrollments.select_related("offering__curriculum")}
        mapped = set(LOPOMapping.objects.filter(learning_outcome__curriculum_id=offering.curriculum_id,
                                                 program_outcome__framework=framework)
                     .values_list("program_outcome_id", flat=True))
    details = []
    breakdowns = []
    for student in students:
        for po in outcomes:
            if offering:
                enrollment = by_student[student.pk]
                result = calculate_course_po_achievement(enrollment, po)
                sources, unmapped = (enrollment.pk,), ()
                has_source = po.pk in mapped
            else:
                try:
                    result = calculate_student_po_achievement(student, po)
                except RepeatedCourseError as error:
                    result = {"error": str(error), "score": None, "coverage": None}
                sources = tuple(sorted(c["enrollment"].pk for c in result.get("courses", [])))
                unmapped = tuple(sorted(e.pk for e in result.get("unmapped_enrollments", [])))
                has_source = bool(sources)
                if report_type == "student" and delivery == "html":
                    breakdowns.append(result)
            state = evidence_state(result, has_source)
            details.append(Detail(student.pk, student.student_number, student.full_name, po.pk,
                                  po.code, sources, unmapped, state, result["score"], result["coverage"],
                                  "calculation_error" if state == "error" else None))
    summaries = () if report_type == "student" else tuple(_summaries(outcomes, details))
    return Report(report_type, now(), framework.program_id, framework.pk, framework.version_number,
                  Filters(student_id, offering_id, cohort_offering_id), tuple(details), summaries,
                  students, outcomes, tuple(breakdowns))
