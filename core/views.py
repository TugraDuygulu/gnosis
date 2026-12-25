from urllib.parse import urlencode

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.views import LogoutView
from django.core.exceptions import ValidationError
from django.db import IntegrityError, OperationalError, transaction
from django.db.models import Count, Q
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods
from core.turkish_search import MAX_SEARCH_LENGTH
import unicodedata

from core.access import (
    COURSES, DIRECTORY, GRADERS, INSTRUCTOR, MANAGERS, STUDENT, enrollments_for,
    offerings_for, require_roles, students_for,
)
from core.grade_editor import (
    EnrollmentGradeForm, revision_token, save_grades, snapshot, STALE_MESSAGE,
)
from core.grade_history import history_entries, history_row
from core.student_intake import StudentRegistrationForm, StudentEnrollmentForm, enroll_student
from core.score_flow import build_flow

from core.models import (
    AssessmentLOMapping,
    CoursePOContribution,
    LearningOutcome,
    ProgramOutcome,
    Student,
    POFramework,
    Grade,
    LOPOMapping,
    CourseOffering,
)
from core.services.lo_calculator import calculate_lo_achievement
from core.services.po_calculator import calculate_course_po_achievement
from core.reporting import ReportLimitExceeded, build_report, evidence_state, mixed_program_roster, report_frameworks, report_offerings
from core.report_views import csv_url, query_ids, render_report_limit, report_request


class SignOutView(LogoutView):
    """Log out, then confirm it on the sign-in page."""

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        messages.success(request, "You’ve signed out.")
        return response


def missing_assessments(enrollment):
    """Assessments of the enrollment's offering without a recorded score."""
    graded = set(Grade.objects.filter(
        enrollment=enrollment, score__isnull=False,
    ).values_list("assessment_id", flat=True))
    return [
        assessment
        for assessment in enrollment.offering.assessments.order_by("pk")
        if assessment.pk not in graded
    ]

@require_roles(*COURSES, legacy_permission="core.view_grade")
@require_http_methods(["GET"])
def enrollment_grade_history(request, enrollment_id):
    enrollment = get_object_or_404(
        enrollments_for(request).select_related("student", "offering__course"),
        pk=enrollment_id,
    )
    page = Paginator(history_entries(enrollment.pk), 50).get_page(request.GET.get("page"))
    return render(request, "core/enrollment_grade_history.html", {
        "enrollment": enrollment, "page": page,
        "history": [history_row(entry) for entry in page],
    })


@require_roles(*DIRECTORY, legacy_permission="core.add_student")
@require_http_methods(["GET", "POST"])
def student_register(request):
    form = StudentRegistrationForm(request.POST if request.method == "POST" else None, label_suffix="")
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                student = form.save()
        except IntegrityError:
            form.add_error(None, "This student number already exists or the program changed. Review the details.")
        except OperationalError as error:
            if "locked" not in str(error).lower():
                raise
            form.add_error(None, "Another save is in progress. Nothing was saved. Try again.")
        else:
            messages.success(request, "Student registered. Next, enroll them in a class.")
            return redirect("student_detail", student_id=student.pk)
    return render(request, "core/intake_form.html", {
        "form": form, "page_title": "Register student", "submit_label": "Register student",
        "cancel_url": "student_list", "has_choices": form.fields["program"].queryset.exists(),
        "intro": "Adds the student to Gnosis. You can create a login from the student record after registration.",
        "empty_message": "No programs configured yet. Ask an admin to add one in Django Admin.",
    })


@require_roles(*DIRECTORY, STUDENT)
@require_http_methods(["GET"])
def student_detail(request, student_id):
    student = get_object_or_404(students_for(request).select_related("program"), pk=student_id)
    enrollments = student.enrollments.select_related(
        "offering__course", "offering__po_framework",
    ).annotate(
        assessment_total=Count("offering__assessments", distinct=True),
        graded_total=Count("grades", filter=Q(grades__score__isnull=False), distinct=True),
    ).order_by("-offering__year", "offering__term", "offering__course__code", "pk")
    return render(request, "core/student_detail.html", {
        "student": student, "enrollments": enrollments,
        "frameworks": student.program.po_frameworks.order_by("version_number", "pk"),
    })


@require_roles(*DIRECTORY, legacy_permission="core.add_enrollment")
@require_http_methods(["GET", "POST"])
def student_enroll(request, student_id):
    student = get_object_or_404(students_for(request).select_related("program"), pk=student_id)
    form = StudentEnrollmentForm(student, request.POST if request.method == "POST" else None, label_suffix="")
    if request.method == "POST" and form.is_valid():
        try:
            enrollment = enroll_student(student.pk, form.cleaned_data["offering"].pk)
        except (Student.DoesNotExist, CourseOffering.DoesNotExist, IntegrityError):
            form.add_error(None, "The student, offering or enrollment changed. Reload before trying again.")
        except ValidationError as error:
            form.add_error(None, error)
        except OperationalError as error:
            if "locked" not in str(error).lower():
                raise
            form.add_error(None, "Another save is in progress. Nothing was saved. Reload and try again.")
        else:
            messages.success(request, f"Enrolled in {enrollment.offering}. No grades have been recorded yet.")
            return redirect("student_detail", student_id=student.pk)
    return render(request, "core/intake_form.html", {
        "form": form, "student": student, "page_title": "Enroll student",
        "submit_label": "Enroll student", "cancel_url": "student_detail",
        "has_choices": form.fields["offering"].queryset.exists(),
        "intro": "Pick a class for this student. Only classes that use their program’s framework are listed.",
        "empty_message": "No eligible offerings. Classes the student is already taking aren’t listed, "
                         "and a class must use a framework from the student’s program.",
    })


@require_roles(*COURSES, STUDENT)
@require_http_methods(["GET"])
def enrollment_outcomes(request, enrollment_id):
    context = _enrollment_evidence(request, enrollment_id)
    context["flow"] = build_flow(context["assessment_results"], context["lo_results"], context["po_results"])
    return render(request, "core/enrollment_outcomes.html", context)


@transaction.atomic
def _enrollment_evidence(request, enrollment_id):
    """Read the table, explanations and calculators from one SQLite snapshot.

    Load template relationships here so rendering can run outside the read
    transaction without mixing grades from a later instructor save.
    """
    enrollment = get_object_or_404(
        enrollments_for(request).select_related(
            "student", "offering__course", "offering__curriculum", "offering__po_framework",
        ),
        pk=enrollment_id,
    )

    offering = enrollment.offering
    grades_by_assessment = {
        grade.assessment_id: grade
        for grade in Grade.objects.filter(enrollment=enrollment)
    }

    assessment_results = []
    lo_sources = {}
    for assessment in offering.assessments.order_by("pk"):
        grade = grades_by_assessment.get(assessment.pk)
        score = grade.score if grade is not None else None
        mappings = list(assessment.lo_mappings.select_related(
            "learning_outcome"
        ).order_by("learning_outcome__pk"))

        assessment_results.append({
            "assessment": assessment,
            "score": score,
            "mappings": mappings,
        })
        for mapping in mappings:
            lo_sources.setdefault(mapping.learning_outcome_id, []).append({
                "assessment": assessment,
                "score": score,
                "weight": mapping.weight,
            })

    # Weights are relative: the page shows each one as a share of its LO's total.
    lo_weight_totals = {lo_id: sum(source["weight"] for source in sources)
                        for lo_id, sources in lo_sources.items()}
    for row in assessment_results:
        row["links"] = [{"mapping": mapping, "total": lo_weight_totals[mapping.learning_outcome_id]}
                        for mapping in row["mappings"]]

    lo_results = []
    lo_by_id = {}
    for lo in LearningOutcome.objects.filter(
        curriculum=offering.curriculum
    ):
        result = calculate_lo_achievement(enrollment, lo)
        sources = lo_sources.get(lo.pk, [])
        row = {
            "outcome": lo,
            **result,
            "sources": sources,
            "weight_total": lo_weight_totals.get(lo.pk, 0),
            "state": evidence_state(result, bool(sources)),
        }
        lo_results.append(row)
        lo_by_id[lo.pk] = row

    po_results = []
    unmapped_po_count = 0
    if offering.po_framework:
        for po in ProgramOutcome.objects.filter(
            framework=offering.po_framework
        ):
            mappings = list(LOPOMapping.objects.filter(
                program_outcome=po,
                learning_outcome__curriculum=offering.curriculum,
            ).select_related(
                "learning_outcome"
            ).order_by("learning_outcome__pk"))
            if not mappings:
                unmapped_po_count += 1
                continue
            result = calculate_course_po_achievement(enrollment, po)
            po_results.append({
                "outcome": po,
                **result,
                "mappings": mappings,
                "sources": [
                    {"mapping": mapping, "lo": lo_by_id.get(mapping.learning_outcome_id)}
                    for mapping in mappings
                ],
                "strength_total": sum(mapping.strength for mapping in mappings),
                "state": evidence_state(result, True),
            })
    missing = [row["assessment"] for row in assessment_results if row["score"] is None]
    return {
        "enrollment": enrollment,
        "lo_results": lo_results,
        "po_results": po_results,
        "unmapped_po_count": unmapped_po_count,
        "assessment_results": assessment_results,
        "missing": missing,
        "graded_count": len(assessment_results) - len(missing),
    }


@report_request(*DIRECTORY, STUDENT)
def student_outcomes(request, student_id, framework_id):
    query_ids(request)
    try:
        context = _student_evidence(request, student_id, framework_id)
    except ReportLimitExceeded as exc:
        frameworks = report_frameworks().filter(program_id=exc.framework.program_id)
        return render_report_limit(request, exc, report_type="student", student_id=student_id,
                                   frameworks=list(frameworks))
    return render(request, "core/student_outcomes.html", context)


@transaction.atomic
def _student_evidence(request, student_id, framework_id):
    """Keep cumulative scores, missing assessments and course progress on one snapshot."""
    report = build_report(request, report_type="student", delivery="html",
                          student_id=student_id, framework_id=framework_id)
    student = report.students[0]
    framework = get_object_or_404(POFramework, pk=report.framework_id)

    enrollments = list(student.enrollments.filter(
        status="active",
        offering__po_framework=framework,
    ).select_related("offering__course", "offering__instructor").order_by("offering__course__code", "pk"))

    # Missing grades and the program outcomes each one holds back.
    contributions = set(CoursePOContribution.objects.filter(
        program_outcome__framework=framework,
    ).values_list("curriculum_id", "program_outcome_id"))
    attention = []
    missing_by_course_po = {}
    courses = []
    for enrollment in enrollments:
        missing = missing_assessments(enrollment)
        total = enrollment.offering.assessments.count()
        courses.append({
            "enrollment": enrollment,
            "total": total,
            "graded": total - len(missing),
        })
        for assessment in missing:
            po_ids = set(LOPOMapping.objects.filter(
                learning_outcome__assessment_mappings__assessment=assessment,
                program_outcome__framework=framework,
            ).values_list("program_outcome_id", flat=True))
            po_ids = {
                po_id for po_id in po_ids
                if (enrollment.offering.curriculum_id, po_id) in contributions
            }
            for po_id in po_ids:
                missing_by_course_po.setdefault((enrollment.pk, po_id), []).append(assessment)
            attention.append({
                "enrollment": enrollment,
                "assessment": assessment,
                "outcomes": sorted(
                    ProgramOutcome.objects.filter(pk__in=po_ids),
                    key=lambda outcome: (len(outcome.code), outcome.code),
                ),
            })

    po_results = []
    for po, detail, raw in zip(report.outcomes, report.details, report.student_breakdowns, strict=True):
        row = {"outcome": po, **raw, "state": detail.state}
        row["courses"] = [dict(course, missing=missing_by_course_po.get((course["enrollment"].pk, po.pk), []))
                          for course in raw.get("courses", [])]
        row["weight_total"] = sum(course["weight"] for course in row["courses"])
        po_results.append(row)

    states = [row["state"] for row in po_results]
    return {
        "report": report, "report_csv_url": csv_url(report, request),
        "student": student,
        "framework": framework,
        "frameworks": list(student.program.po_frameworks.order_by("version_number", "pk")),
        "enrollments": enrollments,
        "po_results": po_results,
        "courses": courses,
        "attention": attention,
        "attention_courses": len({item["enrollment"].pk for item in attention}),
        "scored_count": states.count("full") + states.count("some"),
        "pending_count": states.count("some") + states.count("none"),
        "unmeasured_count": states.count("unmeasured"),
        "error_count": states.count("error"),
    }


@require_roles(*COURSES, STUDENT)
@require_http_methods(["GET"])
def student_list(request):
    if request.academic_role == INSTRUCTOR:
        return redirect("course_list")
    if request.academic_role == STUDENT:
        student = get_object_or_404(students_for(request))
        return redirect("student_detail", student_id=student.pk)
    query = unicodedata.normalize("NFC", request.GET.get("q", "").strip())
    students = (
        students_for(request)
        .select_related("program")
        .prefetch_related("program__po_frameworks")
        .annotate(active_courses=Count("enrollments", filter=Q(enrollments__status="active")))
        .order_by("full_name", "pk")
    )
    if query:
        if len(query) > MAX_SEARCH_LENGTH:
            students = students.none()
        else:
            students = students.filter(
                Q(full_name__tr_contains=query)
                | Q(student_number__icontains=query)
                | Q(program__name__tr_or_plain_contains=query)
                | Q(program__code__icontains=query)
            )

    return render(request, "core/student_list.html", {
        "students": students,
        "query": query,
    })


@require_roles(*GRADERS, legacy_permission="core.change_grade")
@require_http_methods(["GET", "POST"])
def enrollment_grade_editor(request, enrollment_id):
    enrollment = get_object_or_404(
        enrollments_for(request).select_related("student", "offering__course"),
        pk=enrollment_id,
    )
    assessments, grades, revision = snapshot(enrollment)
    form = EnrollmentGradeForm(
        assessments, grades,
        request.POST if request.method == "POST" else None,
        initial={"revision": revision_token(enrollment, request.user, revision)},
    )
    if request.method == "POST" and form.is_valid():
        try:
            save_grades(enrollment.pk, request.user, form)
        except ValidationError as error:
            form.add_error(None, error)
        except IntegrityError:
            form.add_error(None, STALE_MESSAGE)
        except OperationalError as error:
            if "locked" not in str(error).lower():
                raise
            form.add_error(None, "Another save is in progress. Nothing was saved. "
                           "Reload grades and try again.")
        else:
            messages.success(request, "Grades saved. Scores are updated.")
            return redirect("enrollment_outcomes", enrollment_id=enrollment.pk)
    feeds = {}
    for mapping in AssessmentLOMapping.objects.filter(
        assessment__in=assessments,
    ).select_related("learning_outcome").order_by("learning_outcome__code"):
        feeds.setdefault(mapping.assessment_id, []).append(mapping.learning_outcome.code)
    return render(request, "core/enrollment_grade_editor.html", {
        "enrollment": enrollment,
        "form": form,
        "has_assessments": bool(assessments),
        "rows": [
            {"field": form[f"score_{assessment.pk}"], "assessment": assessment,
             "feeds": feeds.get(assessment.pk, [])}
            for assessment in assessments
        ],
    })


@require_roles(*COURSES)
@require_http_methods(["GET"])
def course_list(request):
    query = unicodedata.normalize("NFC", request.GET.get("q", "").strip())
    offerings = offerings_for(request).select_related(
        "course", "instructor", "po_framework__program",
    ).annotate(
        enrollment_count=Count("enrollments"),
        active_count=Count("enrollments", filter=Q(enrollments__status="active")),
    ).order_by("-year", "term", "course__code", "section", "pk")
    if query:
        if len(query) > MAX_SEARCH_LENGTH:
            offerings = offerings.none()
        else:
            match = (
                Q(course__code__icontains=query)
                | Q(course__title__tr_or_plain_contains=query)
                | Q(instructor__full_name__tr_contains=query)
                | Q(term__icontains=query)
                | Q(section__icontains=query)
            )
            if query.isdecimal() and len(query) <= 4:
                match |= Q(year=int(query))
            offerings = offerings.filter(match)
    return render(request, "core/course_list.html", {
        "offerings": offerings,
        "query": query,
    })


@require_roles(*COURSES)
@require_http_methods(["GET"])
def offering_detail(request, offering_id):
    offerings = offerings_for(request).select_related("course", "instructor", "curriculum", "po_framework__program")
    can_report = request.academic_role in (*MANAGERS, INSTRUCTOR)
    if can_report:
        offerings = offerings.annotate(mixed_program=mixed_program_roster())
    offering = get_object_or_404(offerings, pk=offering_id)
    report_url = None
    report_mixed = False
    if can_report and offering.po_framework_id and offering.curriculum.course_id == offering.course_id:
        report_mixed = offering.mixed_program
        if not report_mixed:
            report_url = reverse("offering_report", args=[offering.pk])
    enrollments = offering.enrollments.select_related(
        "student__program",
    ).annotate(
        graded_total=Count("grades", filter=Q(grades__score__isnull=False)),
    ).order_by("student__full_name", "student__student_number", "pk")
    return render(request, "core/offering_detail.html", {
        "offering_report_url": report_url, "offering_report_mixed": report_mixed,
        "offering": offering,
        "enrollments": enrollments,
        "assessment_total": offering.assessments.count(),
    })


# Students per grade-book page. A class with many assessments gets fewer, so one
# page's form stays under DATA_UPLOAD_MAX_NUMBER_FIELDS (1,000 by default).
GRADEBOOK_PAGE_SIZE = 50


def gradebook_page_size(assessment_count):
    """Each row posts its revision and one score per assessment; the CSRF token is the one extra field."""
    limit = settings.DATA_UPLOAD_MAX_NUMBER_FIELDS
    if limit is None:
        return GRADEBOOK_PAGE_SIZE
    return max(1, min(GRADEBOOK_PAGE_SIZE, (limit - 1) // (assessment_count + 1)))


@require_roles(*GRADERS, legacy_permission="core.change_grade")
@require_http_methods(["GET", "POST"])
def offering_gradebook(request, offering_id):
    """One page of a class's students × assessments. A save covers that page only."""
    offering = get_object_or_404(
        offerings_for(request).select_related("course", "instructor"),
        pk=offering_id,
    )
    assessments = list(offering.assessments.order_by("pk"))
    roster = offering.enrollments.select_related("student").order_by(
        "student__full_name", "student__student_number", "pk",
    )
    query = unicodedata.normalize("NFC", request.GET.get("q", "").strip())
    matches = roster
    if query:
        matches = roster.none() if len(query) > MAX_SEARCH_LENGTH else roster.filter(
            Q(student__full_name__tr_contains=query) | Q(student__student_number__icontains=query)
        )
    # The form posts back to its own address, so a save rebuilds the same page of the same search.
    page = Paginator(matches, gradebook_page_size(len(assessments))).get_page(request.GET.get("page"))
    search = {"q": query} if query else {}
    here = urlencode({**search, **({"page": page.number} if page.number > 1 else {})})
    rows = []
    for enrollment in page:
        enrollment_assessments, grades, revision = snapshot(enrollment)
        form = EnrollmentGradeForm(
            enrollment_assessments, grades,
            request.POST if request.method == "POST" else None,
            prefix=f"e{enrollment.pk}",
            initial={"revision": revision_token(enrollment, request.user, revision)},
        )
        rows.append({
            "enrollment": enrollment,
            "form": form,
            "fields": [form[f"score_{assessment.pk}"] for assessment in enrollment_assessments],
            "graded": sum(1 for grade in grades.values() if grade.score is not None),
        })

    malformed = False
    if request.method == "POST":
        fields = {"csrfmiddlewaretoken"}
        for row in rows:
            form = row["form"]
            fields.update(form.add_prefix(field) for field in form.fields)
        malformed = bool(request.POST.keys() - fields)

    if request.method == "POST" and not malformed and all([row["form"].is_valid() for row in rows]):
        changed = [row for row in rows if set(row["form"].changed_data) - {"revision"}]
        current = None
        try:
            with transaction.atomic():
                for current in changed:
                    save_grades(current["enrollment"].pk, request.user, current["form"])
        except ValidationError as error:
            current["form"].add_error(None, error)
        except IntegrityError:
            current["form"].add_error(None, STALE_MESSAGE)
        except OperationalError as error:
            if "locked" not in str(error).lower():
                raise
            current["form"].add_error(None, "Another save is in progress. Nothing was saved. "
                                      "Reload grades and try again.")
        else:
            on_page = f" on page {page.number}" if page.paginator.num_pages > 1 else ""
            if changed:
                messages.success(request, f"Grades saved for {len(changed)} student{'s' if len(changed) != 1 else ''}"
                                          f"{on_page}. Scores are updated.")
            else:
                messages.success(request, f"No grades changed{on_page}.")
            url = reverse("offering_gradebook", args=[offering.pk])
            return redirect(f"{url}?{here}" if here else url)

    return render(request, "core/offering_gradebook.html", {
        "offering": offering,
        "assessments": assessments,
        "rows": rows,
        "has_errors": any(row["form"].errors for row in rows),
        "malformed": malformed,
        "query": query,
        "page": page,
        "page_numbers": page.paginator.get_elided_page_range(page.number, on_each_side=2, on_ends=1),
        "search": urlencode(search),
        "here": here,
        "roster_total": roster.count() if query else page.paginator.count,
    })


@report_request(*DIRECTORY)
def program_overview(request):
    filters = query_ids(request, "framework", "offering")
    with transaction.atomic():
        frameworks = {f.pk: f for f in report_frameworks()}
        try:
            context = _program_evidence(request, filters, frameworks)
        except ReportLimitExceeded as exc:
            # Reuse the selector's framework with its program already loaded.
            limit = exc
            limit.framework = frameworks[exc.framework.pk]
            options = list(report_offerings(request).filter(po_framework=exc.framework))
        else:
            limit = None
    if limit:
        return render_report_limit(request, limit, report_type="program", frameworks=list(frameworks.values()),
                                   selected_cohort_offering_id=filters.get("offering"), cohort_offerings=options)
    return render(request, "core/program_overview.html", context)


def _program_evidence(request, filters, frameworks):
    """Read the cumulative report and offering-scoped progress in the same transaction."""
    if not filters and not frameworks:
        return {
            "frameworks": [], "cohort_offerings": [], "selected_cohort_offering_id": None,
            "report": None, "report_csv_url": None,
        }
    cohort_id = filters.get("offering")
    report = build_report(request, report_type="program", delivery="html",
                          framework_id=filters.get("framework"), cohort_offering_id=cohort_id)
    framework = frameworks[report.framework_id]
    cohort_offerings = report_offerings(request).filter(po_framework=framework)
    outcomes = report.outcomes
    students = []
    details = iter(report.details)
    for student in report.students:
        cells = []
        for po in outcomes:
            detail = next(details)
            cells.append({"outcome": po, "score": detail.score_pct, "coverage": detail.coverage_pct, "state": detail.state})
        students.append({"student": student, "cells": cells})
    summary = [{"outcome": po, "average": row.average_pct, "scored": row.measured_count,
                "incomplete": row.state_counts["some"] + row.state_counts["none"]}
               for po, row in zip(outcomes, report.summaries, strict=True)]

    classes = []
    progress_offerings = cohort_offerings
    if report.filters.cohort_offering_id:
        progress_offerings = progress_offerings.filter(pk=report.filters.cohort_offering_id)
    for offering in progress_offerings.select_related(
        "course", "instructor",
    ).order_by("course__code", "-year", "section", "pk"):
        members = offering.enrollments.filter(status="active", student__program_id=framework.program_id)
        active = members.count()
        assessments = offering.assessments.count()
        graded = Grade.objects.filter(
            enrollment__in=members, assessment__offering=offering, score__isnull=False,
        ).count()
        classes.append({
            "offering": offering,
            "students": active,
            "assessments": assessments,
            "expected": active * assessments,
            "graded": graded,
            "missing": active * assessments - graded,
        })

    return {
        "report": report, "report_csv_url": csv_url(report, request),
        "frameworks": list(frameworks.values()), "framework": framework,
        "cohort_offerings": list(cohort_offerings), "selected_cohort_offering_id": cohort_id,
        "outcomes": outcomes,
        "students": students,
        "summary": summary,
        "classes": classes,
        "measured_count": sum(1 for item in summary if item["scored"]),
        "missing_total": sum(item["missing"] for item in classes),
        # Zero missing means "all grades are in" only when some grade is expected; a class
        # with students but no assessments has nothing to grade yet.
        "expected_total": sum(item["expected"] for item in classes),
        "without_assessments": sum(1 for item in classes if item["students"] and not item["assessments"]),
    }
