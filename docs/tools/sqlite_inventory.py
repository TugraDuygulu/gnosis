"""Physical SQLite inventory shared by the measurement tools (#52).

Call ``inventory(connection)`` on an open Django connection to a disposable,
migrated SQLite database. Tables are discovered from ``sqlite_schema`` and
classified by the installed model that owns them, never by a fixed count.

Size measures, all in bytes:

* ``logical_payload_bytes``: the sum of every stored value's own size.
  TEXT and BLOB count their stored bytes (TEXT as UTF-8), INTEGER and REAL
  count 8 bytes, NULL counts 0. It excludes record headers, rowid storage,
  page and B-tree overhead and indexes. It is defined here, not by SQLite.
* ``record_payload_bytes``: SQLite ``dbstat`` payload of the table B-tree,
  i.e. the encoded records as SQLite stores them (headers and varints).
* ``table_pages``/``table_allocated_bytes``: whole pages of the table B-tree.
* ``index_pages``/``index_allocated_bytes``: whole pages of the table's
  separate index B-trees. A rowid-alias primary key has no separate index.

``dbstat`` needs SQLite compiled with SQLITE_ENABLE_DBSTAT_VTAB. If Python's
SQLite lacks it, a system ``sqlite3`` CLI reads the file read-only instead;
if neither has it, the page and record-payload measures are "unavailable".
"""

DJANGO_INFRASTRUCTURE_APPS = {"admin", "auth", "contenttypes", "sessions"}
SCOPES = ("application", "Django infrastructure", "SQLite internal")


def _rows(cursor, sql, params=()):
    cursor.execute(sql, params)
    keys = [column[0] for column in cursor.description]
    return [dict(zip(keys, row)) for row in cursor.fetchall()]


def classify(table, owners):
    """Scope of a physical table: application, Django infrastructure or SQLite internal."""
    if table.startswith("sqlite_"):
        return "SQLite internal"
    if table == "django_migrations":   # Django's migration recorder, not a model
        return "Django infrastructure"
    app_label = owners.get(table)
    if app_label == "core":
        return "application"
    if app_label in DJANGO_INFRASTRUCTURE_APPS:
        return "Django infrastructure"
    raise ValueError(f"Unclassified table {table!r}; extend the classification deliberately.")


def table_owners():
    from django.apps import apps
    owners = {}
    for model in apps.get_models(include_auto_created=True):
        owners[model._meta.db_table] = model._meta.app_label
    return owners


DBSTAT_QUERY = ("SELECT name, COUNT(*) AS pages, SUM(pgsize) AS allocated_bytes, "
                "SUM(payload) AS payload_bytes, SUM(unused) AS unused_bytes FROM dbstat GROUP BY name")


def dbstat(connection):
    """Per-object page statistics and the reader used, or (None, reason).

    Some Python SQLite builds omit dbstat. Then a system ``sqlite3`` CLI that
    has it reads the same database file in read-only mode.
    """
    import json
    import shutil
    import sqlite3
    import subprocess
    with connection.cursor() as cursor:
        try:
            stats = _rows(cursor, DBSTAT_QUERY)
            return {row["name"]: row for row in stats}, {"engine": "Python sqlite3", "version": sqlite3.sqlite_version}
        except Exception as error:  # noqa: BLE001 - any failure means "try the CLI"
            reason = f"Python sqlite3 {sqlite3.sqlite_version}: {error}"
    cli = shutil.which("sqlite3")
    path = connection.settings_dict["NAME"]
    if not cli:
        return None, reason + "; no sqlite3 CLI on PATH"
    connection.close()   # the CLI must see every committed page
    try:
        stats = json.loads(subprocess.check_output([cli, "-readonly", "-json", str(path), DBSTAT_QUERY], text=True)
                           or "[]")
        version = subprocess.check_output([cli, "-readonly", str(path), "SELECT sqlite_version()"], text=True).strip()
    except (subprocess.SubprocessError, ValueError, OSError) as error:
        return None, f"{reason}; sqlite3 CLI: {error}"
    return {row["name"]: row for row in stats}, {"engine": "read-only sqlite3 CLI", "version": version}


def inventory(connection):
    quote = connection.ops.quote_name
    owners = table_owners()
    stats, reader = dbstat(connection)
    dbstat_error = reader if stats is None else None
    tables = []
    with connection.cursor() as cursor:
        names = [row["name"] for row in _rows(
            cursor, "SELECT name FROM sqlite_schema WHERE type='table' ORDER BY name")]
        for name in names:
            columns = _rows(cursor, f"PRAGMA table_xinfo({quote(name)})")
            hidden = [column["name"] for column in columns if column["hidden"]]
            physical = [column for column in columns if not column["hidden"]]
            size_terms = " + ".join(
                f"COALESCE(SUM(CASE typeof({quote(c['name'])}) WHEN 'null' THEN 0 "
                f"WHEN 'integer' THEN 8 WHEN 'real' THEN 8 "
                f"ELSE length(CAST({quote(c['name'])} AS BLOB)) END), 0)"
                for c in physical
            ) or "0"
            cursor.execute(f"SELECT COUNT(*), {size_terms} FROM {quote(name)}")
            row_count, logical = cursor.fetchone()
            indexes = []
            for index in _rows(cursor, f"PRAGMA index_list({quote(name)})"):
                index_columns = [c["name"] for c in _rows(cursor, f"PRAGMA index_info({quote(index['name'])})")]
                storage = (stats or {}).get(index["name"])
                indexes.append({
                    "name": index["name"], "unique": bool(index["unique"]), "origin": index["origin"],
                    "partial": bool(index["partial"]), "columns": index_columns,
                    "pages": storage["pages"] if storage else None,
                    "allocated_bytes": storage["allocated_bytes"] if storage else None,
                })
            storage = (stats or {}).get(name)
            tables.append({
                "table": name,
                "scope": classify(name, owners),
                "app_label": owners.get(name),
                "row_count": row_count,
                "column_count": len(physical),
                "hidden_columns": hidden,
                "columns": [c["name"] for c in physical],
                "logical_payload_bytes": int(logical),
                "record_payload_bytes": storage["payload_bytes"] if storage else None,
                "table_pages": storage["pages"] if storage else None,
                "table_allocated_bytes": storage["allocated_bytes"] if storage else None,
                "index_pages": sum(i["pages"] for i in indexes) if stats is not None else None,
                "index_allocated_bytes": sum(i["allocated_bytes"] for i in indexes) if stats is not None else None,
                "indexes": indexes,
            })
        pragmas = {pragma: _rows(cursor, f"PRAGMA {pragma}")[0][pragma]
                   for pragma in ("page_size", "page_count", "freelist_count", "journal_mode", "foreign_keys")}
    accounted = {t["table"] for t in tables} | {i["name"] for t in tables for i in t["indexes"]}
    return {
        "pragmas": pragmas,
        "dbstat_available": stats is not None,
        "dbstat_reader": reader if stats is not None else None,
        "dbstat_error": dbstat_error,
        "other_dbstat_objects": sorted(
            (row for key, row in (stats or {}).items() if key not in accounted),
            key=lambda row: row["name"]),
        "tables": tables,
    }


def markdown_table(tables):
    """Markdown rows for the inventory; unavailable measures are written out."""
    def show(value):
        return "unavailable" if value is None else str(value)
    lines = [
        "| Scope | Table | Columns | Rows | Logical payload | Record payload | Table pages | Table bytes | Index pages | Index bytes |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for scope in SCOPES:
        for t in (t for t in tables if t["scope"] == scope):
            lines.append(
                f"| {scope} | `{t['table']}` | {t['column_count']} | {t['row_count']} | "
                f"{t['logical_payload_bytes']} | {show(t['record_payload_bytes'])} | {show(t['table_pages'])} | "
                f"{show(t['table_allocated_bytes'])} | {show(t['index_pages'])} | {show(t['index_allocated_bytes'])} |")
    return lines
