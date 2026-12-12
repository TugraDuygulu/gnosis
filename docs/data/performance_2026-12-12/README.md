# Sprint 4 integrated comparison (#52) · 12 December 2026

Before/after measurements of the Sprint 4 changes together, taken one after the other on the
same machine with the #52 fixture and tool.

- **Before:** `main` at `6339cc6b8bc6a381b163e3e79b1b7617946b3941` (#83 merged; reporting and
  grade book code as in the [7 December baseline](../performance_2026-12-07/)).
- **After:** disposable QA candidate `ac6a5c72bd0096438865b3e5cf6a87d27d178141`, which is
  `6339cc6` plus #81 (`c3f3b2c`), #82 (`8d5f6f7`), #84 (`fc77884`) and #85 (`8f67f96`).
- **Data:** `core.perf_fixture` v1 at 10, 100, 333, 334 and 350 students. Both sides produced the
  same fixture digests: `968270a4bf3f…` (10), `2d0ff8eae266…` (100), `10de0231a43e…` (333),
  `acb2314ad505…` (334) and `c32650b4c663…` (350). The full digests are in both `performance.json`
  files.
- **Method:** `docs/tools/measure_performance.py` (identical on both revisions, SHA-256
  `6e6a57d49bb5…`), one warm-up and five timed requests per endpoint through the in-process Django
  test client, DEBUG off, a fresh temporary SQLite database for each size. Each side ran from a
  clean export of its revision.
- **Runtime:** Python 3.14.6, Django 6.1.2, SQLite 3.53.1, Linux x86_64, 2 CPUs.

```sh
# In a clean checkout of each revision; add --compare before/performance.json to the second run
python docs/tools/measure_performance.py --sizes 10 100 333 334 350 --details \
    --source-ref <full revision> --output-dir <before|after>
```

## Results

All 55 endpoint and size pairs are in [comparison.md](comparison.md). Every report, list and
search request returned HTTP 200 on both sides.

| Request | Students | HTTP before → after | Fields submitted | SQL statements | Median ms |
| --- | ---: | --- | --- | --- | --- |
| Program overview HTML | 350 | 200 → 200 | | 11,572 → 27 | 7,315.7 → 290.5 |
| Program CSV | 350 | 200 → 200 | | 11,564 → 19 | 8,099.0 → 122.9 |
| Class report HTML | 350 | 200 → 200 | | 7,017 → 19 | 2,132.2 → 194.9 |
| Class report CSV | 350 | 200 → 200 | | 7,016 → 18 | 3,270.6 → 79.3 |
| Student report HTML | 350 | 200 → 200 | | 56 → 28 | 36.9 → 23.1 |
| Open grade book | 350 | 200 → 200 | | 708 → 109 | 519.6 → 118.5 |
| Save, unchanged | 333 | 302 → 302 | 1,000 → 151 | 677 → 112 | 523.3 → 66.0 |
| Save, one change | 333 | 302 → 302 | 1,000 → 151 | 691 → 126 | 509.7 → 100.0 |
| Save, one change | 334 | **400 → 302** | 1,003 → 151 | 11 → 126 | 36.5 → 79.4 |
| Save, one change | 350 | **400 → 302** | 1,051 → 151 | 11 → 126 | 34.9 → 68.3 |

- **Reports (#50):** statement counts no longer grow with class size: 27, 19, 19, 18 and 28 at
  every measured size. They match the [#50 evidence](../reporting_2026-12-08/) for 10, 100 and 350.
- **Grade book (#51):** from 100 students up, opening and saving cover one page of 50 students
  (151 submitted fields), so the cost stays at 109, 112 and 126 statements. At 334 and 350 students
  the save changes from HTTP 400 to 302. That is restored functionality, not a speed-up: the
  "before" figures are cheap only because Django refused the request before the view ran. At 10
  students each grade book request has one more statement (the page count).
- **Lists and search:** unchanged at 7 statements.
- Times are single requests on this machine. Small differences at 10 students are within its
  run-to-run variation.

## New grades and #78's validation

The tool's "one change" save updates an existing score. [create_path_probe.py](create_path_probe.py)
also saves page 1 after filling one blank cell and after filling every blank cell, on the
baseline, on #85 alone and on the candidate. Each save follows one unchanged warm-up save and is
rolled back. [Results](create_path.json):

| Save of page 1 | Students | `6339cc6` | #85 alone `8f67f96` | Candidate `ac6a5c7` |
| --- | ---: | ---: | ---: | ---: |
| Insert one grade | 100 | 227 | 128 | 130 |
| Update one grade | 100 | 224 | 125 | 125 |
| Fill every blank cell (12 inserts, 16 updates of empty grades) | 100 | | 417 | 453 |
| Fill every blank cell (3 inserts) | 10 | 98 | 99 | 108 |

#78 does affect the combined create path. `Grade.save()` now runs in an atomic block and re-reads
the assessment with `select_for_update()` before validating the score against its maximum. Each
inserted grade row therefore costs three more statements: a savepoint, the assessment read and the
release. Updates of existing grades use the conditional update and are unchanged. In the candidate
the content-type lookup for the first history entry is already cached by #79's revision snapshot,
so a single insert shows +2 rather than +3. The added cost is constant per inserted row and is
bounded by the page size. On SQLite `select_for_update()` takes no lock; on a server database it
would serialize the insert with a concurrent maximum change, which is its purpose.

## Limits

- The candidate is disposable. Confirm these figures on `main` once #84 and #85 are merged; the
  commands above give the same statement counts, and the counts are deterministic.
- In-process single requests only: no HTTP stack, concurrency, memory or browser rendering.
- The fixture has one class, two assessments and eleven POs.

## Files

- `before/` and `after/`: `performance.json` (digests, statuses, statement counts, timings,
  submitted fields and runtime) and `performance.md`.
- `comparison.md`: the tool's before/after table.
- `create_path_probe.py` and `create_path.json`: the insert-path probe and its results.
