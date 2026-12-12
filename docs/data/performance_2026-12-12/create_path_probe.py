"""Gradebook saves that insert new grade rows, on the #52 fixture (#52, 12 Dec 2026).

The measurement tool's ``gradebook_post_one_change`` updates an existing score. This probe
also saves page 1 after filling one blank cell, and after filling every blank cell, so the
cost of inserting Grade rows can be compared across revisions. Every save runs inside a
transaction that is rolled back, after one unchanged warm-up save.

Run from the root of a checkout (writes nothing to the project database):

    python docs/data/performance_2026-12-12/create_path_probe.py 100 /path/to/output.json
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path.cwd()
sys.path[:0] = [str(ROOT), str(ROOT / "docs" / "tools")]
import measure_performance as tool  # noqa: E402

size, out = int(sys.argv[1]), Path(sys.argv[2])
holder = tool.configure()

from django.contrib.auth.models import User  # noqa: E402
from django.core.management import call_command  # noqa: E402
from django.db import connection, connections, transaction  # noqa: E402
from django.test import Client  # noqa: E402

from core.models import Grade  # noqa: E402
from core.perf_fixture import build_fixture  # noqa: E402

connections["default"].settings_dict["NAME"] = str(holder / f"probe-{size}.sqlite3")
call_command("migrate", verbosity=0)
fixture = build_fixture(size)
url = tool.endpoints(fixture)["gradebook_get"][2]
client = Client()
client.force_login(User.objects.get(username="perf-instructor"))
parser = tool.FormInputs()
parser.feed(client.get(url).content.decode())
if parser.forms != 1:
    raise SystemExit(f"Expected one grade form, found {parser.forms}.")
fields = parser.fields
blank = [name for name, value in fields if "-score_" in name and not value]
filled = [name for name, value in fields if "-score_" in name and value]


def kind(sql):
    return re.sub(r'"s\d+_x\d+"', '"…"', sql.split(" WHERE ")[0].split(" VALUES ")[0])[:60]


def save(changes):
    data = dict(fields)
    data.update(changes)
    statements = []

    def capture(execute, sql, params, many, context):
        statements.append(sql)
        return execute(sql, params, many, context)

    with transaction.atomic():
        rows = Grade.objects.count()
        with connection.execute_wrapper(capture):
            response = client.post(url, data)
        inserted = Grade.objects.count() - rows
        transaction.set_rollback(True)
    return {"status": response.status_code, "submitted_fields": len(data), "statements": len(statements),
            "inserted_grade_rows": inserted, "statement_kinds": dict(sorted(Counter(map(kind, statements)).items()))}


save({})  # warm-up: caches the content type and compiled templates
result = {
    "students": size, "fixture_digest": fixture.digest, "blank_cells_on_page": len(blank),
    "create_one": save({blank[0]: "7"}),
    "update_one": save({filled[0]: "1" if dict(fields)[filled[0]] != "1" else "2"}),
    "fill_every_blank": save({name: "7" for name in blank}),
}
out.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")
print(json.dumps({key: {k: v for k, v in value.items() if k != "statement_kinds"} if isinstance(value, dict) else value
                  for key, value in result.items()}))
