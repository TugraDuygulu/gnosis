# Reproducible measurement fixtures and baseline (#52)

Shared inputs and a repeatable method for Sprint 4 performance work
([#35](https://github.com/TugraDuygulu/gnosis/issues/35)). #50 and #51 compare their before/after
results on these fixtures; #53 can use the same data for independent checks. The results describe
fictional fixtures on one machine. They are not production performance promises, and final
counts are refreshed in Sprint 6 (#57, #61).

## What the fixture contains

`core/perf_fixture.py` builds one deterministic class in an empty, migrated database:

- **Program and outcomes:** program `PERF` with framework v1 and the eleven official POs.
- **Course:** course `PERF311` with one offering, two assessments (Midterm /100, Project /50) and
  two LOs. The LOs map to PO2 and PO3 with the pilot's PILOT311 weights. This is the "one class,
  two assessments, eleven POs (two mapped)" shape of the Sprint 3 review measurements.
- **Students:** `students` fictional students `PERF0001`… (names mix Turkish letters), all
  enrolled and active.
- **Grades, by student number modulo 10:** 1 records a **zero**, 2 leaves a blank (NULL) Project,
  3 has no Project row, 4 has **no grade rows**, 5 has two blank rows, 7 records a zero Project.
  The rest record scores between 35% and 99% of the maximum. Reports therefore mix full, partial
  and no-evidence cells, and a recorded zero stays distinct from a missing grade.
- **Accounts:** `perf-admin` (superuser), `perf-coordinator` (Gnosis Coordinators group),
  `perf-instructor` (the offering's instructor) and `perf-student` (linked to `PERF0001`).
  None of them has a usable password; the tools sign in with `force_login`.

The builder refuses a database in which any application (`core`) table or the user table holds a
row, and leaves such a database unchanged. It therefore cannot reseed a developer's working
database, even one that holds only an import receipt. The tools below
create a new temporary SQLite file for every class size and never open the configured
`DATABASES` entry. The fixture writes no grade-history entries, so `django_admin_log` stays
empty.

`fixture_digest()` is a SHA-256 over every `core` row (primary keys included, creation
timestamps excluded) and the fixture accounts. Equal digests mean identical inputs:

| Students | Fixture v1 digest |
| ---: | --- |
| 10 | `968270a4bf3f5586d3623ddca9329d4f858db3f127263b89f44979d8bd592e62` |
| 100 | `2d0ff8eae26641b272ee71c61876b0257b866d3879733938f46d065e2098a7a2` |
| 350 | `c32650b4c6638513aa281bd5884ac5d76d66001cbf2f97acabdc89b7d15cdbc0` |
| 333 | `10de0231a43e0da3ecf5220e9aeb840bf1340f758b8d62c208754aac4e800547` |
| 334 | `acb2314ad505896286a1be3a883ce3890bcc7659003e0844d7e58b11e47b52f6` |

`core/test_perf_fixture.py` pins the 10-student digest. Change the fixture only together with
`FIXTURE_VERSION`, and announce it, because a changed fixture invalidates before/after comparisons.

## Commands

Use the project's Python 3.14 environment from a checkout. Every output directory must be new;
existing results are never overwritten.

```sh
# Baseline: 10/100/350 students, 1 warm-up and 5 timed requests per page (about 4 minutes)
python docs/tools/measure_performance.py --output-dir /tmp/gnosis-perf

# Gradebook field-count boundary
python docs/tools/measure_performance.py --sizes 333 334 --no-plans \
    --endpoints gradebook_get gradebook_post_unchanged gradebook_post_one_change \
    --output-dir /tmp/gnosis-fields

# After a change (#50/#51): same fixtures, plus a comparison table
python docs/tools/measure_performance.py --output-dir /tmp/gnosis-after \
    --compare docs/data/performance_2026-12-07/performance.json

# Keep copies of the fixture databases for a browser walkthrough or #53's probes
python docs/tools/measure_performance.py --sizes 350 --repeat 1 \
    --keep-databases /tmp/gnosis-fixture-db --output-dir /tmp/gnosis-perf-350

# Schema inventory and table statistics: pilot recipe (comparable with 1 November) or a fixture
python docs/tools/measure_schema.py --output-dir /tmp/gnosis-schema
python docs/tools/measure_schema.py --recipe perf --students 350 --output-dir /tmp/gnosis-schema-350
```

`performance.json` holds the counts, statuses, times and digests that `--compare` needs. Add
`--details` for a `details.json` with every run, statement template, query plan and table
inventory. `--compare` writes `comparison.md`. It marks a size as "not comparable" when the
baseline lacks that size or its fixture digest differs, and an endpoint as "not measured" when
the baseline did not measure it. Each row shows the HTTP status before and after. The check
column reads `same` only when both runs returned one, unchanged, expected status. Otherwise it
names the problem: mixed status, a changed status (for example the #51 gradebook POST at 334
students going from 400 to 302), or an unexpected status on either side. Such a row describes a
functional change, so its query and time differences are not an optimization. A line above the
table names any difference in fixture version, runtime, warmup or repetitions. The fixture accounts in a kept database copy have no usable
password. To browse a copy, point a disposable settings module at it and set a password there.
Never repoint a server whose database you want to keep.

## Method

- **Requests:** each page is requested through `django.test.Client` as the role that would use it.
  Requests run in-process with `DEBUG=False`, with no web server, network, browser rendering or
  concurrent users.
- **Statements:** counted with a connection execute wrapper. This includes session, role and
  transaction statements and has no 9,000-query cap.
- **Times:** wall-clock `time.perf_counter()` around one request, after a warm-up. The JSON keeps
  the min/median/max (`details.json` keeps every run). Repeat runs on the same machine differed by about 10%. These
  numbers compare revisions on the same machine and are not HTTP or load benchmarks.
- **Gradebook POSTs:** the tool submits every field the page's form contains, as a browser would.
  The one-change submission edits one score. Each POST runs inside a transaction that is rolled
  back, so its statement count includes that transaction's `BEGIN`, and the view's own
  transaction runs as a savepoint. After all requests the tool recomputes the fixture digest and discards the run if
  anything changed.
- **Query plans:** `EXPLAIN QUERY PLAN` for every distinct SELECT issued by the overview, program
  CSV, class report, gradebook and name search at the largest size.

## Baseline at `26c4d32` (main, 7 December 2026)

Measured with Python 3.14.6, Django 6.1.2 and SQLite 3.53.1 on Linux x86_64 (2 CPUs). The full
results are in [performance.md](data/performance_2026-12-07/performance.md) and
[performance.json](data/performance_2026-12-07/performance.json), the plans in
[query_plans.md](data/performance_2026-12-07/query_plans.md) and the per-size table sizes in
[table_metrics.md](data/performance_2026-12-07/table_metrics.md).

| Page (role) | Statements at 10 / 100 / 350 | Median ms at 350 |
| --- | --- | ---: |
| Program overview HTML (coordinator) | 352 / 3,322 / 11,572 | 9,151 |
| Program report CSV (coordinator) | 344 / 3,314 / 11,564 | 8,333 |
| Class report HTML (instructor) | 217 / 2,017 / 7,017 | 3,829 |
| Class report CSV (instructor) | 216 / 2,016 / 7,016 | 4,242 |
| Student report (student) | 56 / 56 / 56 | 34 |
| Gradebook page (instructor) | 28 / 208 / 708 | 607 |
| Student list and searches (coordinator) | 7 / 7 / 7 | 45 list, 6–9 search |

- **Overview and program CSV: 33 statements per student.** For each student and each of the 11
  POs, one curriculum-contribution and one enrollment lookup make 22. The grade (6),
  assessment-mapping (3) and LO→PO (2) lookups for the two mapped POs make the remaining 11.
  Each statement uses an index (the composite `(enrollment, assessment)` grade index, FK indexes or
  rowids). Response time grows with the number of statements, not with table scans. The class
  report grows by 20 statements per student.
- **Comparison with the Sprint 3 review.** That review recorded 296 / 2,816 / 9,816 overview
  statements, 28 per student, and 2.91 s at 350 on another machine and an unpublished fixture.
  The growth has the same linear form; the constants differ. From now on, compare against this
  fixture's numbers.
- **Gradebook page: 2 statements per student** (each row's revision snapshot).
- **Student list and search: constant statements.** Search scans `core_student`, because a
  contains-match cannot use the student-number index. The list's time grows with the rows rendered.

## Gradebook field limit

A full gradebook submission sends one CSRF token, plus each student's scores and revision field:
`1 + students × (assessments + 1)` fields. Django's `DATA_UPLOAD_MAX_NUMBER_FIELDS` is 1,000.

| Students (2 assessments) | Fields | Result |
| ---: | ---: | --- |
| 100 | 301 | saved (302) |
| 333 | 1,000 | saved (302) |
| 334 | 1,003 | HTTP 400 before any save |
| 350 | 1,051 | HTTP 400 before any save |

The fixture digest was unchanged after the rejected submissions. Results:
[field_limit/performance.md](data/performance_2026-12-07/field_limit/performance.md).

## Supported limits at this revision

- **Full-gradebook save:** at most `⌊999 / (assessments + 1)⌋` students per submission (333 with
  two assessments). Larger classes cannot save from the full page; #51 addresses this.
- **Reports:** at most 500 students, 25 outcomes, 10,000 student×outcome cells and 50,000 source
  pairs (`core/reporting.py`). Larger requests get the "report too large" page. In this
  environment a 350-student program report took about 8–9 s in-process, before any network or
  browser time.
- **Measured range:** classes up to 350 students. Larger classes, several classes, more mapped
  POs and concurrent users have not been measured.

## Table statistics

`docs/tools/measure_schema.py` discovers every table from the migrated database. It classifies
each table by the installed app that owns it:

- **application:** the `core` app.
- **Django infrastructure:** auth, admin log, content types, sessions and Django's
  `django_migrations` recorder.
- **SQLite internal:** `sqlite_*` tables.

A table that matches none of these rules stops the run. Model and table counts are observed, not
required. All sizes are in bytes or SQLite pages (`docs/tools/sqlite_inventory.py`):

- **Logical payload:** the stored size of every value. TEXT/BLOB count their bytes,
  INTEGER/REAL count 8 and NULL counts 0. It excludes record headers and page overhead.
- **Record payload:** SQLite `dbstat` payload of the table B-tree.
- **Table and index pages/bytes:** whole allocated pages, with indexes counted separately.

When Python's SQLite lacks `dbstat`, a read-only `sqlite3` CLI reads the same file. If neither
has `dbstat`, those columns read "unavailable".

The [7 December snapshot](data/schema_2026-12-07/table_metrics.md) uses the November recipe
(`migrate`, then `seed_pilot` once):

- **Tables:** 27 in total. 16 are application tables (`core_gradeimportreceipt` is new, and
  `core_student` and `core_instructor` gained `user_id`), 10 are Django infrastructure and 1 is SQLite internal.
- **Indexes:** application tables have 37 (17 unique, 20 non-unique), listed in the
  [index inventory](data/schema_2026-12-07/index_inventory.md).
- **Earlier snapshot:** the [1 November snapshot](data/pilot_2026-11-01/table_metrics.md) (15
  models, 26 tables) is kept unchanged.
