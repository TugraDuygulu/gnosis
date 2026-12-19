#!/usr/bin/env python3
"""Inventory and measure a fresh, disposable SQLite database (#13, #52).

Run with the project's virtualenv Python from any directory. The tool
creates a temporary database, applies every migration and loads one fictional
recipe: ``pilot`` (``seed_pilot`` once, the 1 November 2026 recipe) or ``perf``
(``core.perf_fixture`` with ``--students``). It never connects to the
development database and writes only schema metadata and aggregate sizes.

Tables are discovered from ``sqlite_schema`` and classified by the installed
model that owns them (``docs/tools/sqlite_inventory.py``): application
(``core``), Django infrastructure (auth, admin log, content types, sessions,
migration recorder) or SQLite internal. The number of models is observed, not
required. A table that no rule classifies stops the run.

    python docs/tools/measure_schema.py --output-dir /tmp/gnosis-schema
    python docs/tools/measure_schema.py --recipe perf --students 350 --output-dir /tmp/schema-350
"""

import argparse
import hashlib
import importlib
import json
import platform
import sqlite3
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from io import StringIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOOLS = Path(__file__).resolve().parent


def field_metadata(model):
    return [{
        "name": field.name, "column": field.column,
        "django_type": type(field).__name__, "null": field.null,
        "primary_key": field.primary_key, "unique": field.unique,
        "db_index": field.db_index, "max_length": field.max_length,
        "max_digits": getattr(field, "max_digits", None),
        "decimal_places": getattr(field, "decimal_places", None),
        "related_table": field.remote_field.model._meta.db_table if field.is_relation else None,
        "on_delete": field.remote_field.on_delete.__name__ if field.is_relation else None,
        "python_default": str(field.default) if field.has_default() else None,
    } for field in model._meta.concrete_fields]


def calculation_trace():
    """Pilot-only spot check that the measured data still calculates as documented."""
    from core.models import Enrollment, LearningOutcome, ProgramOutcome, Student
    from core.services.lo_calculator import calculate_lo_achievement
    from core.services.po_calculator import calculate_course_po_achievement
    from core.services.student_po_calculator import calculate_student_po_achievement
    student = Student.objects.get(student_number="PILOT001")
    po = ProgramOutcome.objects.get(code="PO2", framework__program=student.program)
    trace = {}
    for code in ("PILOT311", "PILOT321"):
        enrollment = Enrollment.objects.get(student=student, offering__course__code=code)
        for lo in LearningOutcome.objects.filter(curriculum=enrollment.offering.curriculum).order_by("code"):
            trace[f"{code}.{lo.code}"] = calculate_lo_achievement(enrollment, lo)
        trace[f"{code}.PO2"] = calculate_course_po_achievement(enrollment, po)
    aggregate = calculate_student_po_achievement(student, po)
    trace["student.PO2"] = {key: aggregate[key] for key in ("score", "coverage", "status")}
    return {label: {key: str(value) if value is not None else None for key, value in values.items()}
            for label, values in trace.items()}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--recipe", choices=("pilot", "perf"), default="pilot")
    parser.add_argument("--students", type=int, default=350, help="Class size for --recipe perf.")
    parser.add_argument("--source-ref", help="Explicit source revision when using a source-only copy.")
    args = parser.parse_args(argv)
    if args.output_dir.exists():
        parser.error("Choose a new output directory; existing measurements are not overwritten.")
    if args.students < 1:
        parser.error("--students must be positive.")
    sys.path[:0] = [str(ROOT), str(TOOLS)]
    revision = args.source_ref or subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()

    import django
    from django.conf import settings

    base = importlib.import_module("config.settings")
    config = {name: getattr(base, name) for name in dir(base) if name.isupper()}
    with tempfile.TemporaryDirectory(prefix="gnosis-schema-") as temporary:
        db = Path(temporary) / "measure.sqlite3"
        config["DATABASES"] = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": str(db)}}
        settings.configure(**config)
        django.setup()
        from django.apps import apps
        from django.core.management import call_command
        from django.db import connection
        from django.db.migrations.executor import MigrationExecutor
        import sqlite_inventory

        call_command("migrate", verbosity=0, stdout=StringIO())
        if args.recipe == "pilot":
            call_command("seed_pilot", stdout=StringIO())
            recipe = ["migrate", "seed_pilot (once)"]
            digest = None
        else:
            from core.perf_fixture import FIXTURE_VERSION, build_fixture
            digest = build_fixture(args.students).digest
            recipe = ["migrate", f"core.perf_fixture.build_fixture({args.students}) v{FIXTURE_VERSION}"]

        executor = MigrationExecutor(connection)
        assert not executor.migration_plan(executor.loader.graph.leaf_nodes()), "unapplied migrations"
        migrated = executor.loader.project_state().apps
        models = list(apps.get_app_config("core").get_models())
        for model in models:
            old = migrated.get_model("core", model.__name__)
            # Migration column order can differ from class declaration order.
            assert {f.name: f.deconstruct()[1:] for f in old._meta.local_fields} == {
                f.name: f.deconstruct()[1:] for f in model._meta.local_fields
            }, f"{model.__name__} differs from its migrations"

        measured = sqlite_inventory.inventory(connection)
        by_table = {model._meta.db_table: model for model in models}
        missing = set(by_table) - {t["table"] for t in measured["tables"]}
        assert not missing, f"core models without a physical table: {sorted(missing)}"
        with connection.cursor() as cursor:
            for table in measured["tables"]:
                cursor.execute("SELECT sql FROM sqlite_schema WHERE type='table' AND name=%s", [table["table"]])
                table["ddl"] = cursor.fetchone()[0]
                cursor.execute(f"PRAGMA foreign_key_list({connection.ops.quote_name(table['table'])})")
                keys = [column[0] for column in cursor.description]
                table["foreign_keys"] = [dict(zip(keys, row)) for row in cursor.fetchall()]
                model = by_table.get(table["table"])
                table["model"] = model.__name__ if model else None
                if model:
                    assert {f.column for f in model._meta.concrete_fields} == set(table["columns"]), model.__name__
                    table["fields"] = field_metadata(model)
            cursor.execute("PRAGMA integrity_check")
            integrity = cursor.fetchone()[0]
            cursor.execute("PRAGMA foreign_key_check")
            foreign_key_problems = cursor.fetchall()
            cursor.execute("SELECT name FROM django_migrations WHERE app='core' ORDER BY name")
            core_migrations = [row[0] for row in cursor.fetchall()]
        assert integrity == "ok" and not foreign_key_problems
        assert measured["pragmas"]["foreign_keys"] == 1

        files = [ROOT / "core/models.py", ROOT / "core/perf_fixture.py",
                 ROOT / "core/management/commands/seed_pilot.py",
                 *sorted((ROOT / "core/migrations").glob("*.py")), *sorted((ROOT / "core/services").glob("*.py"))]
        scopes = {scope: sum(1 for t in measured["tables"] if t["scope"] == scope) for scope in sqlite_inventory.SCOPES}
        result = {
            "measured_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "source_revision": revision, "recipe": recipe, "fixture_digest": digest,
            "runtime": {"python": platform.python_version(), "django": django.get_version(),
                        "sqlite": sqlite3.sqlite_version, "os": platform.platform()},
            "application_models": len(models), "tables_by_scope": scopes,
            "applied_core_migrations": core_migrations,
            "integrity_check": integrity, "foreign_key_check": [],
            "database_file_bytes": db.stat().st_size,
            "source_sha256": {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
            "calculation_trace": calculation_trace() if args.recipe == "pilot" else None,
            **measured,
        }
        connection.close()

    args.output_dir.mkdir(parents=True)
    (args.output_dir / "schema_inventory.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    p = result["pragmas"]
    lines = [
        "# Measured SQLite inventory", "",
        f"Source `{revision}`, core migrations through `{core_migrations[-1]}`. Recipe: {', then '.join(recipe)}. "
        "Fictional data only; a fresh temporary database.",
        f"Runtime: Python {result['runtime']['python']}, Django {result['runtime']['django']}, "
        f"SQLite {result['runtime']['sqlite']}.", "",
        f"Discovered {len(result['tables'])} tables: "
        + ", ".join(f"{count} {scope}" for scope, count in scopes.items())
        + f". The installed `core` app has {len(models)} models, each with one table.", "",
        "Measures (bytes or pages, defined in `docs/tools/sqlite_inventory.py`): **logical payload** is the "
        "stored size of every value (TEXT/BLOB bytes, 8 per INTEGER/REAL, 0 per NULL) without record or page "
        "overhead; **record payload** is SQLite `dbstat` payload of the table B-tree; **table** and **index** "
        "pages/bytes are whole allocated pages, with indexes counted separately.", "",
        *sqlite_inventory.markdown_table(result["tables"]), "",
        f"Database file {result['database_file_bytes']} B; page size {p['page_size']} B; {p['page_count']} pages; "
        f"{p['freelist_count']} free pages; journal mode {p['journal_mode']}. "
        f"dbstat {'available' if result['dbstat_available'] else 'unavailable: ' + str(result['dbstat_error'])}.", "",
        "Excluded: the `sqlite_schema` catalog is not listed as a table; its pages appear under "
        "`other_dbstat_objects` in the JSON. No views, virtual tables or `sqlite_stat*` tables exist "
        "because the tools never run ANALYZE. Exact columns, indexes, foreign keys and DDL are in "
        "`schema_inventory.json`. These are fixture measurements, not production sizes.", "",
    ]
    (args.output_dir / "table_metrics.md").write_text("\n".join(lines), encoding="utf-8")
    index_lines = [
        "# Physical index inventory", "",
        f"Source `{revision}`, core migrations through `{core_migrations[-1]}`; recipe: {', then '.join(recipe)}. "
        "Every index SQLite holds for application and Django infrastructure tables. Origin `u` is a UNIQUE "
        "constraint autoindex, `c` an explicit CREATE INDEX (Django FK and declared indexes), `pk` a separate "
        "primary-key index. Rowid-alias integer primary keys are the table B-tree itself and have no entry.", "",
        "| Scope | Table | Index | Unique | Origin | Columns, in order | Pages | Bytes |",
        "| --- | --- | --- | --- | --- | --- | ---: | ---: |",
    ]
    for table in result["tables"]:
        for index in table["indexes"]:
            index_lines.append(
                f"| {table['scope']} | `{table['table']}` | `{index['name']}` | {'yes' if index['unique'] else 'no'} | "
                f"{index['origin']} | {', '.join('`' + c + '`' for c in index['columns'])} | "
                f"{'unavailable' if index['pages'] is None else index['pages']} | "
                f"{'unavailable' if index['allocated_bytes'] is None else index['allocated_bytes']} |")
    application = [i for t in result["tables"] if t["scope"] == "application" for i in t["indexes"]]
    index_lines += ["", f"Application tables: {len(application)} indexes, "
                    f"{sum(i['unique'] for i in application)} unique and {sum(not i['unique'] for i in application)} non-unique.", ""]
    (args.output_dir / "index_inventory.md").write_text("\n".join(index_lines), encoding="utf-8")
    print(json.dumps({"output": str(args.output_dir), "tables": len(result["tables"]), "by_scope": scopes,
                      "application_models": len(models), "dbstat": result["dbstat_available"],
                      "file_bytes": result["database_file_bytes"]}))


if __name__ == "__main__":
    main()
