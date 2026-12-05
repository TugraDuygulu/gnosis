"""Read-only HTTP adapters for outcome reports."""

from functools import wraps

from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_GET

from .access import INSTRUCTOR, LEGACY, MANAGERS, STUDENT, require_roles
from .models import CourseOffering
from .report_csv import write_report_csv
from .reporting import ReportLimitExceeded, ReportSelectionError, build_report, offering_report_choices


def report_request(*roles):
    def decorate(view):
        @require_roles(*roles)
        @require_GET
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            try:
                return view(request, *args, **kwargs)
            except ReportSelectionError as exc:
                return HttpResponseBadRequest(str(exc), content_type="text/plain; charset=utf-8")
        return wrapped
    return decorate


def query_ids(request, *allowed):
    result = {}
    for name, values in request.GET.lists():
        value = values[0]
        if (name not in allowed or len(values) != 1 or not value.isascii()
                or not value.isdecimal() or len(value) > 19 or not 0 < int(value) < 2**63):
            raise ReportSelectionError("Invalid or repeated report filter.")
        result[name] = int(value)
    return result


def csv_url(report, request):
    if request.academic_role == LEGACY:
        return None
    if report.report_type == "student":
        return reverse("student_report_csv", args=[report.filters.student_id, report.framework_id])
    if report.report_type == "offering":
        return reverse("offering_report_csv", args=[report.filters.offering_id])
    query = {"framework": report.framework_id}
    if report.filters.cohort_offering_id:
        query["offering"] = report.filters.cohort_offering_id
    return reverse("program_report_csv", query=query)


def render_report_limit(request, exc, **selectors):
    return render(request, "core/report_limit.html", {
        "report": None, "report_csv_url": None, "report_limit_message": str(exc),
        "framework": exc.framework, **selectors,
    }, status=400)


def _download(report):
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{report.report_type}-outcomes.csv"'
    write_report_csv(report, response)
    return response


@report_request(*MANAGERS, STUDENT)
def student_report_csv(request, student_id, framework_id):
    query_ids(request)
    return _download(build_report(request, report_type="student", delivery="csv",
                                  student_id=student_id, framework_id=framework_id))


@report_request(*MANAGERS, INSTRUCTOR)
def offering_report(request, offering_id):
    query_ids(request)
    try:
        report = build_report(request, report_type="offering", delivery="html", offering_id=offering_id)
    except ReportLimitExceeded as exc:
        return render_report_limit(request, exc, report_type="offering", offering_id=offering_id,
                                   offering_options=offering_report_choices(request))
    # build_report has authorized this offering; the page only needs its labels.
    offering = CourseOffering.objects.select_related("course", "po_framework__program").get(pk=report.filters.offering_id)
    return render(request, "core/offering_report.html", {
        "report": report, "report_csv_url": csv_url(report, request), "offering": offering,
    })


@report_request(*MANAGERS, INSTRUCTOR)
def offering_report_csv(request, offering_id):
    query_ids(request)
    return _download(build_report(request, report_type="offering", delivery="csv", offering_id=offering_id))


@report_request(*MANAGERS)
def program_report_csv(request):
    filters = query_ids(request, "framework", "offering")
    return _download(build_report(request, report_type="program", delivery="csv",
                                  framework_id=filters.get("framework"), cohort_offering_id=filters.get("offering")))
