# Reproducible measurement fixtures and baseline (#52)

## Which numbers to use

- **Approved application [`8361a6c`](https://github.com/TugraDuygulu/gnosis/commit/8361a6cdaa691db1f3b25f6009edc8412bb141ea).**
  The [Mac inventory and measurements](https://github.com/TugraDuygulu/gnosis/issues/61#issuecomment-8069811955)
  and [independent Windows run](https://github.com/TugraDuygulu/gnosis/pull/99#issuecomment-8067432383)
  agree on SQL counts at 10 and 350 students. Overview HTML/CSV used 27/19
  statements, class HTML/CSV 19/18 and student HTML 30 at both sizes.
  Processing more rows still takes time. CSE321 uses the Mac inventory because
  the Windows installation lacked `dbstat`.
- **Sprint 4 [before/after comparison](data/performance_2026-12-13/README.md)** for
  [#52](https://github.com/TugraDuygulu/gnosis/issues/52). This compares two clean
  revisions on one machine. Student HTML used 28 statements after that change.
  At 334 and 350 students, grade book saves went from HTTP 400 to 302.
  The later requests succeeded where earlier ones failed, so their times are incomparable.

These are sequential Django test-client requests on fictional data. They exclude
network and browser time and do not measure concurrent load.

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
timestamps excluded) and selected account fields including group names.
It excludes session data and login times. Use the digests below to check the
fixture inputs across runs.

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

Run from the root of a clean Git checkout in the pinned Python 3.14 environment.
Choose new output directories outside the repository. In a source archive without
Git metadata, pass `--source-ref` with the verified full commit SHA to either tool.
The flag records your supplied value without checking the source.

To repeat the CSE321 request and inventory procedure, run the following at
`8361a6c`. Read the 350-student entry in `details.json`. The tool signs in
four accounts before timing requests. Running `measure_schema.py` alone omits those session rows.

```sh
python docs/tools/measure_performance.py --sizes 10 350 --warmup 1 --repeat 5 --details --output-dir ../gnosis-cse321
```

### Other examples for macOS and Linux

```sh
# Default sizes 10/100/350 with 1 warm-up and 5 timed requests per page
python docs/tools/measure_performance.py --output-dir /tmp/gnosis-perf

# Check both sides of the former whole-class field limit
python docs/tools/measure_performance.py --sizes 333 334 --no-plans \
    --endpoints gradebook_get gradebook_post_unchanged gradebook_post_one_change \
    --output-dir /tmp/gnosis-fields

# Compare counts and statuses with the historical baseline. Check runtime before comparing times.
python docs/tools/measure_performance.py --output-dir /tmp/gnosis-after \
    --compare docs/data/performance_2026-12-07/performance.json

# Keep private copies of the fictional databases for further checks
python docs/tools/measure_performance.py --sizes 350 --repeat 1 \
    --keep-databases /tmp/gnosis-fixture-db --output-dir /tmp/gnosis-perf-350

# Schema inventory and table statistics: pilot recipe (comparable with 1 November) or a fixture
python docs/tools/measure_schema.py --output-dir /tmp/gnosis-schema
python docs/tools/measure_schema.py --recipe perf --students 350 --output-dir /tmp/gnosis-schema-350
```

`performance.json` holds the counts, statuses, times and digests that `--compare` needs. Add
`--details` for a `details.json` with individual runs, the most frequent statement
templates, sampled query plans and the table inventory. `--compare` writes `comparison.md`. It marks a size as "not comparable" when the
baseline lacks that size or its fixture digest differs, and an endpoint as "not measured" when
the baseline did not measure it. Each row shows the HTTP status before and after. The check
column reads `same` only when both runs returned one, unchanged, expected status. Otherwise it
names the problem: mixed status, a changed status (for example the #51 gradebook POST at 334
students going from 400 to 302), or an unexpected status on either side. Such a row describes a
functional change, so its query and time differences are not an optimization. A line above the
table names any difference in fixture version, runtime, warmup or repetitions.

Treat kept databases as private because they contain sessions. The fixture
accounts have no usable passwords. To browse a copy, point a disposable settings
module at it and set a password there. Never repoint an existing server.

## Method

- **Requests:** each page is requested through `django.test.Client` as the role that would use it.
  Requests run in-process with `DEBUG=False`, with no web server, network, browser rendering or
  concurrent users.
- **Statements:** counted with a connection execute wrapper. This includes session, role and
  transaction statements and has no 9,000-query cap.
- **Times:** wall-clock `time.perf_counter()` around one request, after a warm-up. The JSON keeps
  the min/median/max (`details.json` keeps every run). Compare timings only
  across matched runs on the same machine.
- **Gradebook POSTs:** the tool submits every field the page's form contains, as a browser would.
  The one-change submission edits one score. Each POST runs inside a transaction that is rolled
  back, so its statement count includes that transaction's `BEGIN`, and the view's own
  transaction runs as a savepoint. After all requests the tool recomputes the fixture
  digest and discards the run if the digest changed.
- **Query plans:** the tool runs `EXPLAIN QUERY PLAN` on a sample of each SELECT
  template from the last timed request for overview HTML, program CSV, class
  HTML, grade book GET and name search at the largest size, unless disabled.

## Historical baseline · 7 December 2026

The run started from `26c4d32`. Its JSON records `source_dirty: true`, so use the
[13 December comparison](data/performance_2026-12-13/README.md) for a clean baseline.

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
  The statement count grew linearly on both fixtures, at different rates.
- **Gradebook page: 2 statements per student** (each row's revision snapshot).
- **Student list and search: constant statements.** Search scans `core_student`, because a
  contains-match cannot use the student-number index. The list's time grows with the rows rendered.

## Gradebook field limit

On **7 December** the form submitted the whole class. It sent
`1 + students × (assessments + 1)` fields, including a CSRF token and one revision
per student. Django's `DATA_UPLOAD_MAX_NUMBER_FIELDS` is 1,000.

| Students (2 assessments) | Fields | Result |
| ---: | ---: | --- |
| 100 | 301 | saved (302) |
| 333 | 1,000 | saved (302) |
| 334 | 1,003 | HTTP 400 before any save |
| 350 | 1,051 | HTTP 400 before any save |

The fixture digest was unchanged after the rejected submissions. Results:
[field_limit/performance.md](data/performance_2026-12-07/field_limit/performance.md).

## Supported limits in the approved application

- **Grade book:** a [page](gradebook_guide.md#pages) now contains at most 50
  students, fewer for many assessments. With two assessments, 350 students
  need seven pages of 151 fields each. The tool's
  `gradebook_max_students_one_submission_with_2_assessments` value of 333
  describes Django's theoretical field budget. The [view](../core/views.py)
  applies the smaller page limit. Each save covers only the submitted page.
- **Reports:** at most 500 students, 25 outcomes, 10,000 student × outcome
  cells and 50,000 enrollment × outcome pairs. The [report builder](../core/reporting.py)
  rejects larger selections before calculating scores.
- **Measured range:** up to 350 students in one class with two assessments
  and two mapped POs. Other workloads need separate measurements.

## Table statistics

`docs/tools/measure_schema.py` discovers every table from the migrated database. It classifies
each table by the installed app that owns it:

- **application:** the `core` app.
- **Django infrastructure:** auth, admin log, content types, sessions and Django's
  `django_migrations` recorder.
- **SQLite internal:** `sqlite_*` tables.

A table that matches none of these rules stops the run. Model and table counts are observed, not
required. All sizes are in bytes or SQLite pages (`docs/tools/sqlite_inventory.py`):

- **Logical payload:** a comparison convention. TEXT/BLOB count their bytes,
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
