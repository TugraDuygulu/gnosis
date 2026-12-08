# Sprint 4 reporting measurements (#50)

The [shared #52 fixture](../../measurement.md) measured the reporting application before at
`afa6f77c3bb22a668bcaa0c1b687ea2e08644a27` and after at
`9395f95af3e39c513385d093910d704a595709dd`. Each run used a clean checkout, fresh
temporary databases and the same measurement tool on the same 10-CPU arm64 Mac, macOS 27.2.1,
Python 3.14.4, Django 6.1.2 and SQLite 3.53.0. The numbers are single in-process Django
test-client requests, DEBUG off, with one warmup and five timed repetitions per endpoint and size.
Every measured response returned HTTP 200. The local raw results include exact fixture and tool
digests, query counts and minimum, median and maximum timings. [Before](before.json) · [After](after.json)

| Endpoint | SQL at 10, before → after | SQL at 100 | SQL at 350 | Median ms at 10 | Median ms at 100 | Median ms at 350 |
|---|---:|---:|---:|---:|---:|---:|
| Program overview HTML | 352 → 27 | 3,322 → 27 | 11,572 → 27 | 118.1 → 15.3 | 1,113.0 → 54.8 | 3,557.8 → 158.0 |
| Program CSV | 344 → 19 | 3,314 → 19 | 11,564 → 19 | 108.1 → 8.1 | 1,048.4 → 27.2 | 3,500.6 → 70.7 |
| Offering HTML | 217 → 19 | 2,017 → 19 | 7,017 → 19 | 55.4 → 11.8 | 477.5 → 40.1 | 1,535.6 → 103.6 |
| Offering CSV | 216 → 18 | 2,016 → 18 | 7,016 → 18 | 51.9 → 8.4 | 467.8 → 24.5 | 1,509.9 → 65.1 |
| Student HTML | 56 → 28 | 56 → 28 | 56 → 28 | 18.2 → 10.1 | 17.8 → 10.3 | 16.6 → 8.8 |

Run this from each revision with a new output directory. For the candidate, append
`--compare /path/to/before/performance.json`. Compare HTTP statuses and digests in the JSON first.
The command also writes the complete EXPLAIN output to `query_plans.md`.

```sh
python docs/tools/measure_performance.py --output-dir /path/to/new-results --details \
  --endpoints overview_html overview_csv offering_report_html offering_report_csv student_report_html
```

## Why the query count fell

At 350 students and 11 POs, the original overview executed 3,850 contribution lookups,
3,850 enrollment lookups, 2,100 grade lookups, 1,050 assessment-mapping lookups and
700 LO-to-PO lookups. EXPLAIN showed indexed searches for these statements, including
`sqlite_autoindex_core_grade_1 (enrollment_id=? AND assessment_id=?)`.

After authorization, selection and size checks, the report now reads the relevant enrollments,
contribution weights, LO mappings, assessment mappings and scores as sets. The cumulative
path loads these in five statements. The offering path uses four because it does not use
cross-course contribution weights. The existing calculators consume these inputs during this
report's transaction. Enrollment ordering preserves course drilldowns and repeated-course
detection. Mapping rows are traversed by primary key for stable Decimal accumulation.
The grade lookup plan still uses the composite index. LO mappings still use the
program-outcome foreign-key index. No new index or migration was needed.

The normal HTTP regression at 100 students permits up to 30, 22, 22 and 21 statements
for program HTML/CSV and offering HTML/CSV respectively. That allows three statements of
fixed framework overhead above the observed counts. Reintroducing queries per student or
outcome would exceed these bounds. Rendering, serializing detail rows and iterating over
enrollment/outcome pairs still take time and memory as the selection grows.

## Correctness and limits

The same-machine before/after runs reproduced the published SHA-256 fixture digests
for 10, 100 and 350. Each tool run recomputed the digest after the requests. A separate
cross-revision check compared the complete rendered HTML and CSV bodies for student,
offering and program reports on each size. Twenty further comparisons used the #48
independent fictional fixture with multiple courses, cohort selection, a prior framework
and a repeated active course. All 38 body comparisons matched byte for byte when the
report timestamp, test CSRF randomness and static-file modification times used for URL
versioning were fixed. This includes full-precision CSV values, source IDs, all five
evidence states, summary averages, measured counts and exclusions.
[Response fingerprints and state counts](output-digests.json)

`core/test_report_performance.py` compares Decimal results directly with the original
query-backed calculator path and checks the request budgets. The existing reporting and
independent tests exercise allowed and denied roles, incompatible IDs and framework/cohort
restrictions, report limits, navigation and HTML/CSV agreement.

The configured ceilings are 500 students, 25 outcomes, 10,000 detail cells and 50,000
source pairs. The measured performance fixture has one class, two assessments and eleven
POs. Large multi-course datasets, concurrent traffic, peak memory and browser rendering
time were not benchmarked. The student HTML page still prepares its own missing-assessment
drilldowns. Gradebook performance belongs to #51.
