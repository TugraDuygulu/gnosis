# Sprint 4 final-main comparison (#52) · 13 December 2026

The [#86 procedure](../performance_2026-12-12/README.md), repeated on the final Sprint 4 `main`
after #84 and the corrected #85 were merged.

- **Before:** `6339cc6b8bc6a381b163e3e79b1b7617946b3941`, the same baseline as on 12 December.
- **After:** `d829bba91838e26388548466f21676842cc7ab56`, final Sprint 4 `main` (#81, #82, #84, #85
  merged; [post-merge CI 293/293](https://github.com/TugraDuygulu/gnosis/actions/runs/49027460865)).
- **Checkouts:** two clean `git worktree` checkouts, `git` 2.43.0. Both runs recorded
  `source_dirty: false`.
- **Data:** `core.perf_fixture` v1 at 10, 100, 333, 334 and 350 students. Both sides, and the
  12 December runs, produced the same digests: `968270a4bf3f…` (10), `2d0ff8eae266…` (100),
  `10de0231a43e…` (333), `acb2314ad505…` (334) and `c32650b4c663…` (350). The full digests are in
  both `performance.json` files.
- **Method:** `docs/tools/measure_performance.py` with `--warmup 1 --repeat 5 --details`, plans on
  (the default), DEBUG off, a fresh temporary SQLite database for each size. The tool, fixture and
  inventory hashes (`6e6a57d49bb5…`, `b98d8ba94e0f…`, `5ed962777d0c…`) are identical on both
  sides and match 12 December. The two runs went one after the other on the same machine.
- **Runtime:** Python 3.14.6, Django 6.1.2, SQLite 3.53.1, Linux x86_64, 2 CPUs. This is the same
  runtime as on 12 December.

```sh
# In each clean checkout
python docs/tools/measure_performance.py --sizes 10 100 333 334 350 --warmup 1 --repeat 5 \
    --details --output-dir <new-directory>          # add --compare <before>/performance.json after
```

## HTTP outcomes and submitted fields

Every report, list and search request returned HTTP 200 on both sides. Saves returned 302, except
the baseline saves at 334 and 350 students: those sent 1,003 and 1,051 fields and Django refused
them with HTTP 400 before the view ran. On final main every save at 100 students and above sends
151 fields and returns 302. Those two rows describe restored functionality, so their statement and
time differences are not a speed-up. [comparison.md](comparison.md) flags them as changed status.

## Results

| Request | Students | HTTP before → after | Fields | SQL statements | Median ms |
| --- | ---: | --- | --- | --- | --- |
| Program overview HTML | 350 | 200 → 200 | | 11,572 → 27 | 7,588.2 → 247.8 |
| Program CSV | 350 | 200 → 200 | | 11,564 → 19 | 7,157.0 → 97.1 |
| Class report HTML | 350 | 200 → 200 | | 7,017 → 19 | 3,207.8 → 165.3 |
| Class report CSV | 350 | 200 → 200 | | 7,016 → 18 | 3,085.7 → 93.3 |
| Student report HTML | 350 | 200 → 200 | | 56 → 28 | 34.1 → 18.2 |
| Open grade book | 350 | 200 → 200 | | 708 → 109 | 554.2 → 118.0 |
| Save, unchanged | 333 | 302 → 302 | 1,000 → 151 | 677 → 112 | 389.4 → 88.1 |
| Save, one change | 333 | 302 → 302 | 1,000 → 151 | 691 → 126 | 396.1 → 91.9 |
| Save, one change | 334 | **400 → 302** | 1,003 → 151 | 11 → 126 | 43.2 → 89.3 |
| Save, one change | 350 | **400 → 302** | 1,051 → 151 | 11 → 126 | 43.5 → 91.4 |

All 55 endpoint and size pairs are in [comparison.md](comparison.md).

**Agreement with the candidate evidence.** For all 55 pairs, the HTTP statuses, statement counts and
submitted fields equal the [12 December](../performance_2026-12-12/) runs: the baseline equals the
12 December baseline, and final main equals candidate `ac6a5c7`. The only application change
between `ac6a5c7` and `d829bba` is #85's corrected rejection notice in the grade book template,
plus its test. That correction changes where the notice renders, not what is read or written. Times
differ from 12 December within this machine's run-to-run variation.

- **Reports (#50):** 27, 19, 19, 18 and 28 statements at every size from 10 to 350.
- **Grade book (#51):** from 100 students up, one page of 50 students: GET 109, saves 112 and 126
  statements. At 10 students each grade book request has one more statement (the page count).
- **Lists and search:** 7 statements, unchanged.
- Single requests on one machine; no concurrency, memory or browser rendering.

## Inserting grades (#78)

[create_path.json](create_path.json) records `create_path_probe.py` from the
[12 December evidence](../performance_2026-12-12/create_path_probe.py), run by absolute path from
the `d829bba` checkout against each checkout. Each save follows one unchanged warm-up save and is
rolled back.

| Save of page 1 | Students | `6339cc6` | `d829bba` |
| --- | ---: | ---: | ---: |
| Insert one grade | 100 | 227 | 130 |
| Update one grade | 100 | 224 | 125 |
| Fill every blank cell | 100 | 890 (30 inserts, whole class) | 453 (12 inserts, page 1) |
| Fill every blank cell (3 inserts) | 10 | 98 | 108 |

The final-main figures equal the candidate's. Each inserted grade row still costs three statements
from #78's validation (savepoint, assessment read with `select_for_update()`, release), and updates
are unchanged. At 10 students the whole class fits on one page, so 108 − 98 = 10 is three inserts
× 3 plus the page count.

## Plans and inventory

- [after/query_plans.md](after/query_plans.md) gives `EXPLAIN QUERY PLAN` for final main at 350
  students. Every report and grade book SELECT searches an index or the integer primary key, with
  two scans that are unchanged from the baseline. The framework picker lists all frameworks by
  walking the `core_program` unique index in order (`SCAN core_program USING INDEX`), and the name
  search scans `core_student` because a substring search cannot use an index.
- The baseline plans are byte-identical to the
  [7 December plans](../performance_2026-12-07/query_plans.md) apart from the source line, so they
  are not repeated here.
- [after/table_metrics.md](after/table_metrics.md) is the SQLite inventory at all five sizes. No
  migration changed since the [7 December schema snapshot](../schema_2026-12-07/): 27 tables, 37
  application indexes. Every application table row is identical before and after; only
  `django_session` differs, by a few bytes of session payload.

## Limits

- The 333-student save is the theoretical two-assessment request limit of the old grade book. The
  shipped grade book submits at most 50 students per save in this fixture.
- Sequential in-process requests support claims about query growth within the measured range only.
  A concurrent-load claim would need a separate experiment.
- The fixture has one class, two assessments and eleven POs.

## Files

- `before/` and `after/`: `performance.json` (digests, statuses, statement counts, timings,
  submitted fields, runtime and tool hashes) and `performance.md`.
- `after/query_plans.md` and `after/table_metrics.md`: final-main plans and SQLite inventory.
- `comparison.md`: the tool's before/after table.
- `create_path.json`: the insert-path probe on both revisions.
