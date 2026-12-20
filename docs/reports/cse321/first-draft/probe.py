"""Read the #52 disposable fixture and run two independent, temporary controls.

Run from a Gnosis checkout after the #52 harness. Print JSON to stdout.
No source records, credentials, database images or session values are exported.
"""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import time

ROOT = Path.cwd()
if not (ROOT / 'core/perf_fixture.py').is_file():
    raise SystemExit('Run from the Gnosis repository root.')
sys.path.insert(0, str(ROOT))


def writer_probe(scope, journal):
    path = scope / f"probe-{journal}.sqlite3"
    with closing(sqlite3.connect(path, isolation_level=None)) as first, closing(
        sqlite3.connect(path, isolation_level=None, timeout=0.2)
    ) as second:
        mode = first.execute(f"PRAGMA journal_mode={journal}").fetchone()[0]
        assert mode == journal.lower()
        first.execute("CREATE TABLE marks (value INTEGER)")
        first.execute("INSERT INTO marks VALUES (80)")
        first.execute("BEGIN IMMEDIATE")
        first.execute("UPDATE marks SET value=75")
        previous = second.execute("SELECT value FROM marks").fetchone()[0]
        start = time.perf_counter()
        try:
            second.execute("BEGIN IMMEDIATE")
        except sqlite3.OperationalError as error:
            code = error.sqlite_errorname
            assert code == "SQLITE_BUSY"
        else:
            raise AssertionError("A second writer unexpectedly acquired the lock")
        elapsed = round((time.perf_counter() - start) * 1000, 2)
        first.commit()
        committed = second.execute("SELECT value FROM marks").fetchone()[0]
        assert (previous, committed) == (80, 75)
        return dict(journal=mode, timeout_ms=200, blocked_ms=elapsed,
                    before_commit=previous, competing_writer=code, after_commit=committed)


def observe(snapshot, scope):
    import django
    from django.conf import settings
    from config import settings as base
    config = {key: getattr(base, key) for key in dir(base) if key.isupper()}
    config.update(DEBUG=False, ALLOWED_HOSTS=["testserver"], DATABASES={
        "default": {"ENGINE": "django.db.backends.sqlite3", "NAME": str(scope / "lab.sqlite3")}
    })
    settings.configure(**config)
    django.setup()
    from django.core.management import call_command
    from django.contrib.auth.models import User
    from django.db import connection
    from django.db.migrations.executor import MigrationExecutor
    from django.test import Client
    from django.urls import reverse
    from core.perf_fixture import build_fixture
    from core.models import Assessment, Course, CourseCurriculum, CourseOffering, Enrollment, Grade
    from docs.tools.sqlite_inventory import inventory

    # Copy only a harness-created fictional fixture into this empty temp directory.
    with closing(sqlite3.connect(snapshot.as_uri() + "?mode=ro", uri=True)) as source:
        assert snapshot.name == "fixture-350.sqlite3"
        assert source.execute("SELECT code FROM core_program").fetchall() == [("PERF",)]
        assert source.execute("SELECT count(*) FROM core_student").fetchone()[0] == 350
        connection.ensure_connection()
        source.backup(connection.connection)
    measured = inventory(connection)
    loader = MigrationExecutor(connection)
    pending = loader.migration_plan(loader.loader.graph.leaf_nodes())
    assert not pending
    records = {"inventory": measured, "pending_migrations": len(pending),
               "autocommit": connection.get_autocommit(),
               "atomic_requests": connection.settings_dict["ATOMIC_REQUESTS"],
               "has_select_for_update": connection.features.has_select_for_update}
    with connection.cursor() as c:
        for key in ("read_uncommitted", "synchronous", "busy_timeout", "foreign_keys", "journal_mode", "integrity_check"):
            c.execute("PRAGMA " + key)
            records[key] = c.fetchone()[0]
        c.execute("PRAGMA foreign_key_check")
        records["foreign_key_violations"] = len(c.fetchall())
        c.execute("SELECT app,name FROM django_migrations ORDER BY app,name")
        records["migrations"] = c.fetchall()
        c.execute("SELECT count(*),count(score),sum(score=0) FROM core_grade")
        records["grades_rows_scored_zero"] = c.fetchone()
        records["relationships"] = []
        for table in measured["tables"]:
            name = table["table"]
            c.execute("PRAGMA foreign_key_list(" + connection.ops.quote_name(name) + ")")
            for fk in c.fetchall():
                records["relationships"].append([name, fk[3], fk[2], fk[4]])
        c.execute("SELECT name FROM sqlite_schema WHERE type='view'")
        records["views"] = c.fetchall()
        records["plans"] = {}
        for sql, params in [
            ("SELECT score FROM core_grade WHERE enrollment_id=%s AND assessment_id=%s", (1, 1)),
            ("SELECT id FROM core_enrollment WHERE offering_id=%s", (1,)),
            ("SELECT id FROM core_student WHERE student_number=%s", ("PERF0007",)),
            ("SELECT id FROM core_student WHERE instr(tr_fold(full_name),tr_fold(%s)) > 0", ("Işıl",)),
        ]:
            c.execute("EXPLAIN QUERY PLAN " + sql, params)
            records["plans"][sql] = [row[-1] for row in c.fetchall()]
    from django.test import RequestFactory
    from core.reporting import build_report
    request = RequestFactory().get("/")
    request.user = User.objects.get(username="perf-coordinator")
    report = build_report(request, report_type="program", delivery="html",
                          framework_id=CourseOffering.objects.get().po_framework_id)
    records["outcome_controls"] = [
        [row.student_number, row.outcome_code, row.state, str(row.score_pct), str(row.coverage_pct)]
        for row in report.details if row.student_number in ("PERF0001", "PERF0002", "PERF0004")
        and row.outcome_code in ("PO1", "PO2", "PO3")
    ]
    records["summaries"] = [
        [row.outcome_code, str(row.average_pct), row.measured_count, row.excluded_count, dict(row.state_counts)]
        for row in report.summaries if row.outcome_code in ("PO1", "PO2", "PO3")
    ]
    # Distinct scratch file: verify the unconfigured-class edge without touching the inventory.
    connection.close()
    connection.settings_dict["NAME"] = str(scope / "ui-control.sqlite3")
    call_command("migrate", verbosity=0)
    fixture = build_fixture(10)
    client = Client()
    client.force_login(User.objects.get(pk=fixture.users["coordinator"]))
    offering = CourseOffering.objects.get(pk=fixture.offering_id)
    course = Course.objects.create(code="LAB", title="Configuration control", credits=3)
    curriculum = CourseCurriculum.objects.create(course=course, version_number=1)
    isolated = CourseOffering.objects.create(course=course, curriculum=curriculum,
        po_framework=offering.po_framework, instructor=offering.instructor,
        section="control", year=2026, term="Fall")
    enrollment = Enrollment.objects.create(offering=isolated,
        student=Enrollment.objects.get(offering=offering,student_id=fixture.first_student_id).student)
    # Only the control offering's roster is selected for the progress panel.
    url = reverse("program_overview")
    samples = []
    for state in ("zero_assessments", "missing", "recorded_zero"):
        if state == "missing":
            item = Assessment.objects.create(offering=isolated, name="Control", max_score=100)
        if state == "recorded_zero":
            Grade.objects.create(enrollment=enrollment, assessment=item, score=0)
        response = client.get(url, {"framework": fixture.framework_id, "offering": isolated.pk})
        body = response.content.decode()
        assert response.status_code == 200
        samples.append(dict(state=state, status=response.status_code, done=">Done</span>" in body,
                            all_in="All grades are in" in body, one_missing="1 missing" in body))
    records["overview"] = samples
    connection.close()
    return records


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="gnosis-report-") as temp:
        work = Path(temp)
        result = observe(Path(sys.argv[1]).resolve(strict=True), work)
        result["contention"] = [writer_probe(work, mode) for mode in ("DELETE", "WAL")]
        print(json.dumps(result, indent=2, ensure_ascii=False))
