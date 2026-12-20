#!/usr/bin/env python3
"""Measure query counts and in-process response times on disposable fixtures (#52).

For each requested class size the tool creates a new temporary SQLite
database, applies migrations, builds ``core.perf_fixture`` and requests the
report, gradebook and search pages through Django's test client as the
fixture's coordinator, instructor or student. It never opens the project's
configured database.

Every request is repeated after a warm-up. Query counts come from a
connection execute wrapper (no 9,000-query cap). Times are wall-clock
``perf_counter`` durations of single in-process requests with DEBUG off: no
web server, network, browser rendering or concurrent users. They compare
revisions on the same machine; they are not load benchmarks.

    python docs/tools/measure_performance.py --output-dir /tmp/gnosis-perf
    python docs/tools/measure_performance.py --sizes 333 334 \
        --endpoints gradebook_post_unchanged --output-dir /tmp/gnosis-fields
    python docs/tools/measure_performance.py --output-dir /tmp/after \
        --compare docs/data/performance_2026-12-07/performance.json
"""

import argparse
import hashlib
import importlib
import json
import logging
import os
import platform
import re
import shutil
import sqlite3
import statistics
import subprocess
import sys
import tempfile
import time
from collections import Counter
from datetime import datetime, timezone
from html.parser import HTMLParser
from io import StringIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOOLS = Path(__file__).resolve().parent
ENDPOINT_NAMES = ("overview_html", "overview_csv", "offering_report_html", "offering_report_csv",
                  "student_report_html", "gradebook_get", "gradebook_post_unchanged", "gradebook_post_one_change",
                  "student_list", "search_name", "search_number")
PLAN_ENDPOINTS = ("overview_html", "overview_csv", "offering_report_html", "gradebook_get", "search_name")


def endpoints(fixture):
    from django.urls import reverse
    framework, offering, student = fixture.framework_id, fixture.offering_id, fixture.first_student_id
    overview = reverse("program_overview") + f"?framework={framework}"
    program_csv = reverse("program_report_csv") + f"?framework={framework}"
    gradebook = reverse("offering_gradebook", args=[offering])
    return {
        "overview_html": ("coordinator", "GET", overview, 200),
        "overview_csv": ("coordinator", "GET", program_csv, 200),
        "offering_report_html": ("instructor", "GET", reverse("offering_report", args=[offering]), 200),
        "offering_report_csv": ("instructor", "GET", reverse("offering_report_csv", args=[offering]), 200),
        "student_report_html": ("student", "GET", reverse("student_outcomes", args=[student, framework]), 200),
        "gradebook_get": ("instructor", "GET", gradebook, 200),
        "gradebook_post_unchanged": ("instructor", "POST", gradebook, 302),
        "gradebook_post_one_change": ("instructor", "POST", gradebook, 302),
        "student_list": ("coordinator", "GET", reverse("student_list"), 200),
        "search_name": ("coordinator", "GET", reverse("student_list") + "?q=I%C5%9F%C4%B1l", 200),
        "search_number": ("coordinator", "GET", reverse("student_list") + "?q=0007", 200),
    }


class FormInputs(HTMLParser):
    """Collect what a browser submits from the page's grade form (``data-grade-form``)."""

    def __init__(self):
        super().__init__()
        self.inside, self.forms, self.fields = False, 0, []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "form" and attrs.get("method", "").lower() == "post" and "data-grade-form" in attrs:
            self.inside = True
            self.forms += 1
        elif self.inside and tag in ("input", "textarea", "select") and attrs.get("name") \
                and "disabled" not in attrs and attrs.get("type") not in ("submit", "button", "image", "reset"):
            self.fields.append([attrs["name"], attrs.get("value") or ""])

    def handle_endtag(self, tag):
        if tag == "form":
            self.inside = False


def template(sql):
    sql = re.sub(r"\((?:%s, )+%s\)", "(%s, …)", sql)
    return re.sub(r"\s+", " ", sql).strip()


def configure():
    import django
    from django.conf import settings
    base = importlib.import_module("config.settings")
    config = {name: getattr(base, name) for name in dir(base) if name.isupper()}
    holder = Path(tempfile.mkdtemp(prefix="gnosis-perf-"))
    config.update(
        DEBUG=False, ALLOWED_HOSTS=["testserver"],
        DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": str(holder / "unused.sqlite3")}},
    )
    settings.configure(**config)
    django.setup()
    logging.disable(logging.CRITICAL)   # expected 400s must not flood the output
    return holder


def measure_size(size, args, holder, keep_dir):
    from django.contrib.auth.models import User
    from django.core.management import call_command
    from django.db import connection, transaction
    from django.test import Client
    from core.perf_fixture import build_fixture, fixture_digest
    import sqlite_inventory

    path = holder / f"fixture-{size}.sqlite3"
    connection.close()
    connection.settings_dict["NAME"] = str(path)
    call_command("migrate", verbosity=0, stdout=StringIO())
    fixture = build_fixture(size)
    clients = {}
    for role, user_id in fixture.users.items():
        clients[role] = Client()
        clients[role].force_login(User.objects.get(pk=user_id))

    statements = Counter()
    samples = {}

    def count(execute, sql, params, many, context):
        statements[template(sql)] += 1
        if args.plans and sql.lstrip().upper().startswith("SELECT"):
            samples.setdefault(template(sql), (sql, params))
        return execute(sql, params, many, context)

    form_fields = None
    results = {}
    selected = endpoints(fixture)
    assert tuple(selected) == ENDPOINT_NAMES
    for name, (role, method, url, expected) in selected.items():
        if args.endpoints and name not in args.endpoints:
            continue
        client = clients[role]
        data = None
        if method == "POST":
            if form_fields is None:
                parser = FormInputs()
                parser.feed(clients["instructor"].get(selected["gradebook_get"][2]).content.decode())
                if parser.forms != 1:
                    raise SystemExit(f"Expected one grade form on the gradebook page, found {parser.forms}.")
                form_fields = parser.fields
            data = {key: value for key, value in form_fields}
            if name == "gradebook_post_one_change":
                key = next(k for k, v in form_fields if "-score_" in k and v)
                data[key] = "1" if data[key] != "1" else "2"

        def request():
            if method == "GET":
                return client.get(url)
            with transaction.atomic():   # keep the fixture identical between repetitions
                response = client.post(url, data)
                transaction.set_rollback(True)
            return response

        for _ in range(args.warmup):
            request()
        runs = []
        for repetition in range(args.repeat):
            statements.clear()
            samples.clear()
            with connection.execute_wrapper(count):
                started = time.perf_counter()
                response = request()
                elapsed = time.perf_counter() - started
            runs.append({"status": response.status_code, "queries": sum(statements.values()),
                         "ms": round(elapsed * 1000, 2), "bytes": len(response.content)})
        result = {
            "role": role, "method": method, "url": url, "expected_status": expected,
            "statuses": sorted({run["status"] for run in runs}),
            "queries": sorted({run["queries"] for run in runs}),
            "ms_min": min(run["ms"] for run in runs),
            "ms_median": round(statistics.median(run["ms"] for run in runs), 2),
            "ms_max": max(run["ms"] for run in runs),
            "response_bytes": runs[-1]["bytes"],
            "runs": runs,
            "top_statements": [{"count": n, "sql": sql[:300] + ("…" if len(sql) > 300 else "")}
                               for sql, n in statements.most_common(args.top)],
        }
        if data is not None:
            result["submitted_fields"] = len(data)
        if args.plans and name in PLAN_ENDPOINTS and size == max(args.sizes):
            result["plans"] = explain(connection, statements, samples)
        results[name] = result

    after = fixture_digest()
    if after != fixture.digest:
        raise SystemExit(f"Fixture changed during measurement at {size} students; results discarded.")
    tables = sqlite_inventory.inventory(connection)
    connection.close()
    if keep_dir:
        shutil.copy2(path, keep_dir / path.name)
    path.unlink()
    return {
        "students": size, "fixture_digest": fixture.digest,
        "ids": {"framework": fixture.framework_id, "offering": fixture.offering_id,
                "first_student": fixture.first_student_id, "users": fixture.users},
        "endpoints": results, "tables": tables,
    }


def explain(connection, statements, samples):
    plans = []
    with connection.cursor() as cursor:
        for sql_template, count in statements.most_common():
            if sql_template not in samples:
                continue
            sql, params = samples[sql_template]
            cursor.execute("EXPLAIN QUERY PLAN " + sql, params)
            plans.append({"count": count, "sql": sql_template, "plan": [row[-1] for row in cursor.fetchall()]})
    return plans


def runtime():
    import django
    return {
        "python": platform.python_version(), "django": django.get_version(), "sqlite": sqlite3.sqlite_version,
        "os": platform.platform(), "machine": platform.machine(), "cpu_count": os.cpu_count(),
        "client": "django.test.Client, in-process, DEBUG=False", "timer": "time.perf_counter",
    }


def limits(results):
    from django.conf import settings
    from core import reporting
    field_cap = settings.DATA_UPLOAD_MAX_NUMBER_FIELDS
    assessments = 2   # every fixture class has exactly two assessments
    return {
        "DATA_UPLOAD_MAX_NUMBER_FIELDS": field_cap,
        "gradebook_fields_formula": "1 CSRF token + students × (assessments + 1 revision)",
        "gradebook_max_students_one_submission_with_2_assessments": (field_cap - 1) // (assessments + 1),
        "report_MAX_STUDENTS": reporting.MAX_STUDENTS, "report_MAX_OUTCOMES": reporting.MAX_OUTCOMES,
        "report_MAX_CELLS": reporting.MAX_CELLS, "report_MAX_SOURCE_PAIRS": reporting.MAX_SOURCE_PAIRS,
        "largest_measured_class": max(r["students"] for r in results),
    }


def summary_markdown(result):
    sizes = [r["students"] for r in result["sizes"]]
    names = list(dict.fromkeys(name for r in result["sizes"] for name in r["endpoints"]))
    out = [
        "# Gnosis measurement baseline", "",
        f"Source `{result['source_revision']}`{' with uncommitted application changes' if result['source_dirty'] else ''}; "
        f"measured {result['measured_at_utc']}; fixture `core.perf_fixture` v{result['fixture_version']}.",
        f"Runtime: Python {result['runtime']['python']}, Django {result['runtime']['django']}, "
        f"SQLite {result['runtime']['sqlite']}, {result['runtime']['os']}, {result['runtime']['cpu_count']} CPUs.",
        f"Method: {result['warmup']} warm-up and {result['repeat']} timed requests per endpoint through "
        "`django.test.Client` (in-process, DEBUG off, fresh temporary SQLite database per size). "
        "Times are single-request wall clock on this machine, not HTTP or concurrent-load benchmarks.", "",
        "## SQL statements per request", "",
        "| Endpoint | " + " | ".join(f"{n} students" for n in sizes) + " |",
        "| --- |" + " ---: |" * len(sizes),
    ]
    for name in names:
        cells = []
        for r in result["sizes"]:
            e = r["endpoints"].get(name)
            cells.append("—" if e is None else (
                "/".join(map(str, e["queries"])) + ("" if e["statuses"] == [e["expected_status"]]
                                                    else f" (HTTP {'/'.join(map(str, e['statuses']))})")))
        out.append(f"| `{name}` | " + " | ".join(cells) + " |")
    out += ["", "## Median request time (ms)", "",
            "| Endpoint | " + " | ".join(f"{n} students" for n in sizes) + " |",
            "| --- |" + " ---: |" * len(sizes)]
    for name in names:
        cells = [("—" if (e := r["endpoints"].get(name)) is None else f"{e['ms_median']:.1f}") for r in result["sizes"]]
        out.append(f"| `{name}` | " + " | ".join(cells) + " |")
    posts = [(r["students"], name, e) for r in result["sizes"] for name, e in r["endpoints"].items()
             if "submitted_fields" in e]
    if posts:
        out += ["", "## Gradebook submissions", "", "| Students | Request | Submitted fields | HTTP status |",
                "| ---: | --- | ---: | --- |"]
        out += [f"| {n} | `{name}` | {e['submitted_fields']} | {'/'.join(map(str, e['statuses']))} |"
                for n, name, e in posts]
    out += ["", "## Fixture digests", "", "| Students | SHA-256 |", "| ---: | --- |"]
    out += [f"| {r['students']} | `{r['fixture_digest']}` |" for r in result["sizes"]]
    out += ["", "## Limits in force", ""]
    out += [f"- `{key}`: {value}" for key, value in result["limits"].items()]
    out.append("")
    return "\n".join(out)


def plans_markdown(result):
    out = ["# Query plans for the largest measured class", "",
           f"Source `{result['source_revision']}`, fixture v{result['fixture_version']}. "
           "`EXPLAIN QUERY PLAN` for each distinct SELECT statement issued by the endpoint, most frequent first. "
           "`SEARCH … USING INDEX` reads an index; `SCAN` reads a whole table or index.", ""]
    largest = max(result["sizes"], key=lambda r: r["students"])
    for name, e in largest["endpoints"].items():
        if "plans" not in e:
            continue
        out += [f"## `{name}` at {largest['students']} students", ""]
        for item in e["plans"]:
            out += [f"**{item['count']}×** `{item['sql'][:300]}{'…' if len(item['sql']) > 300 else ''}`", "",
                    *[f"- {line}" for line in item["plan"]], ""]
    return "\n".join(out)


def tables_markdown(result):
    import sqlite_inventory
    out = ["# Table metrics for each fixture", "",
           "Measured after the requests (read-only, POSTs rolled back). Units are bytes or SQLite pages; "
           "definitions are in `docs/tools/sqlite_inventory.py`.", ""]
    for r in result["sizes"]:
        p = r["tables"]["pragmas"]
        out += [f"## {r['students']} students", "",
                f"Page size {p['page_size']} B, {p['page_count']} pages, {p['freelist_count']} free; "
                f"dbstat {'available' if r['tables']['dbstat_available'] else 'unavailable'}.", "",
                *sqlite_inventory.markdown_table(r["tables"]["tables"]), ""]
    return "\n".join(out)


def compact(result):
    """What --compare needs: counts, statuses, times and digests. Plans and tables live in the Markdown."""
    keep = ("method", "expected_status", "statuses", "queries", "ms_min", "ms_median", "ms_max",
            "response_bytes", "submitted_fields")
    return {**{key: value for key, value in result.items() if key != "sizes"}, "sizes": [
        {"students": r["students"], "fixture_digest": r["fixture_digest"], "ids": r["ids"],
         "endpoints": {name: {key: e[key] for key in keep if key in e} for name, e in r["endpoints"].items()}}
        for r in result["sizes"]]}


COMPARED_SETTINGS = ("fixture_version", "warmup", "repeat", "runtime")


def _statuses(endpoint):
    return "/".join(map(str, endpoint["statuses"]))


def outcome_check(before, after):
    """Why a row's numbers are not a like-for-like comparison; "same" when nothing changed."""
    notes = []
    if len(before["statuses"]) > 1 or len(after["statuses"]) > 1:
        notes.append("mixed status")
    if before["statuses"] != after["statuses"]:
        notes.append(f"status changed {_statuses(before)} → {_statuses(after)}")
    for side, endpoint in (("before", before), ("after", after)):
        if endpoint["statuses"] != [endpoint["expected_status"]]:
            notes.append(f"unexpected {side} (expected {endpoint['expected_status']})")
    return "**" + "; ".join(notes) + "**" if notes else "same"


def setting_differences(before, after):
    """(name, before, after) for each measurement setting that differs, runtime split by field."""
    for key in COMPARED_SETTINGS:
        old, new = before.get(key), after.get(key)
        if isinstance(old, dict) and isinstance(new, dict):
            for field in sorted(old.keys() | new.keys()):
                if old.get(field) != new.get(field):
                    yield f"{key}.{field}", old.get(field), new.get(field)
        elif old != new:
            yield key, old, new


def comparison_markdown(before, after):
    out = ["# Before/after comparison", "",
           f"Before `{before['source_revision']}` → after `{after['source_revision']}`.", ""]
    changed = [f"{key} {old!r} → {new!r}" for key, old, new in setting_differences(before, after)]
    out += [("**Settings differ:** " + "; ".join(changed) + "." if changed
             else "Same fixture version, runtime, warmup and repetitions."), "",
            "A row whose check is not `same` changed or failed functionally. Do not read its query or "
            "time difference as an optimization.", ""]
    previous = {r["students"]: r for r in before["sizes"]}
    out += ["| Students | Endpoint | HTTP before | HTTP after | Queries before | Queries after "
            "| Median ms before | Median ms after | Check |",
            "| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | --- |"]
    for r in after["sizes"]:
        old = previous.get(r["students"])
        if old is None:
            out.append(f"| {r['students']} | not comparable: size not in the baseline | | | | | | | |")
            continue
        if old["fixture_digest"] != r["fixture_digest"]:
            out.append(f"| {r['students']} | not comparable: different fixture digest | | | | | | | |")
            continue
        for name, e in r["endpoints"].items():
            o = old["endpoints"].get(name)
            if o is None:
                out.append(f"| {r['students']} | `{name}` | not measured | {_statuses(e)} | "
                           f"| {'/'.join(map(str, e['queries']))} | | {e['ms_median']:.1f} | **no baseline** |")
                continue
            out.append(f"| {r['students']} | `{name}` | {_statuses(o)} | {_statuses(e)} | "
                       f"{'/'.join(map(str, o['queries']))} | {'/'.join(map(str, e['queries']))} | "
                       f"{o['ms_median']:.1f} | {e['ms_median']:.1f} | {outcome_check(o, e)} |")
    return "\n".join(out) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output-dir", type=Path, required=True, help="New directory for the results.")
    parser.add_argument("--sizes", type=int, nargs="+", default=[10, 100, 350])
    parser.add_argument("--warmup", type=int, default=1)
    parser.add_argument("--repeat", type=int, default=5)
    parser.add_argument("--endpoints", nargs="+", help="Measure only these endpoint names.")
    parser.add_argument("--top", type=int, default=8, help="Most frequent statements kept per endpoint.")
    parser.add_argument("--no-plans", dest="plans", action="store_false")
    parser.add_argument("--keep-databases", type=Path,
                        help="New directory that receives a copy of each fixture database.")
    parser.add_argument("--compare", type=Path, help="Earlier performance.json to compare against.")
    parser.add_argument("--details", action="store_true",
                        help="Also write details.json with every run, statement template, plan and table.")
    parser.add_argument("--source-ref", help="Explicit source revision when measuring a source-only copy.")
    args = parser.parse_args(argv)
    if args.output_dir.exists():
        parser.error("Choose a new output directory; existing measurements are not overwritten.")
    if args.keep_databases and args.keep_databases.exists():
        parser.error("--keep-databases must name a new directory.")
    known = set(ENDPOINT_NAMES)
    if args.endpoints and set(args.endpoints) - known:
        parser.error(f"Unknown endpoints: {', '.join(sorted(set(args.endpoints) - known))}. Known: {', '.join(sorted(known))}.")
    if min(args.sizes) < 1 or args.repeat < 1 or args.warmup < 0:
        parser.error("sizes and --repeat must be positive and --warmup non-negative.")
    sys.path[:0] = [str(ROOT), str(TOOLS)]
    revision = args.source_ref or subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    dirty = bool(subprocess.run(["git", "status", "--porcelain", "--untracked-files=no", "--", ".", ":!docs"],
                                cwd=ROOT, capture_output=True, text=True).stdout.strip()) \
        if not args.source_ref else None

    holder = configure()
    try:
        if args.keep_databases:
            args.keep_databases.mkdir(parents=True)
        sizes = [measure_size(size, args, holder, args.keep_databases) for size in args.sizes]
    finally:
        shutil.rmtree(holder, ignore_errors=True)
    from core.perf_fixture import FIXTURE_VERSION
    result = {
        "measured_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source_revision": revision, "source_dirty": dirty, "fixture_version": FIXTURE_VERSION,
        "tool_sha256": {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in (
            ROOT / "core/perf_fixture.py", TOOLS / "measure_performance.py", TOOLS / "sqlite_inventory.py")},
        "runtime": runtime(), "warmup": args.warmup, "repeat": args.repeat,
        "limits": limits(sizes), "sizes": sizes,
    }
    args.output_dir.mkdir(parents=True)
    (args.output_dir / "performance.json").write_text(
        json.dumps(compact(result), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    if args.details:
        (args.output_dir / "details.json").write_text(
            json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (args.output_dir / "performance.md").write_text(summary_markdown(result), encoding="utf-8")
    (args.output_dir / "table_metrics.md").write_text(tables_markdown(result), encoding="utf-8")
    if args.plans:
        (args.output_dir / "query_plans.md").write_text(plans_markdown(result), encoding="utf-8")
    if args.compare:
        (args.output_dir / "comparison.md").write_text(
            comparison_markdown(json.loads(args.compare.read_text(encoding="utf-8")), result),
            encoding="utf-8")
    print(json.dumps({"output": str(args.output_dir), "sizes": [
        {"students": r["students"], "digest": r["fixture_digest"][:12],
         **{name: e["queries"] for name, e in r["endpoints"].items()}} for r in sizes]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
