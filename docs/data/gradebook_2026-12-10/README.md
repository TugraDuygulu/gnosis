# Grade book pages (#51) · 10 December 2026

Before/after measurements of the class grade book, both taken on the same
machine with #52's shared fixture.

- **Before:** `main` at `6339cc6`. Its grade book code is unchanged since Emir's
  baseline at `26c4d32`.
- **After:** `feature/51-bounded-gradebook` at `4e6aecd`.
- **Data:** `core.perf_fixture` v1 builds one fictional class with two
  assessments (Midterm out of 100, Project out of 50) at 10, 100, 333, 334 and
  350 students. Both runs produced the same fixture digests.
- **Method:** `docs/tools/measure_performance.py` sends 1 warm-up and 5 timed
  requests per endpoint through the in-process Django test client, with DEBUG
  off and a fresh temporary SQLite database for each size.
- **Runtime:** Python 3.14.2, Django 6.1.2, SQLite 3.50.4, Windows 11, 24 CPUs.

The times are single in-process requests on one machine. They are not HTTP or
load benchmarks.

```sh
# Before, on main 6339cc6
PYTHONUTF8=1 python docs/tools/measure_performance.py --sizes 10 100 333 334 350 \
    --endpoints gradebook_get gradebook_post_unchanged gradebook_post_one_change \
    --output-dir before
# After, on this branch
PYTHONUTF8=1 python docs/tools/measure_performance.py --sizes 10 100 333 334 350 \
    --endpoints gradebook_get gradebook_post_unchanged gradebook_post_one_change \
    --output-dir after --compare before/performance.json
```

On Windows, `PYTHONUTF8=1` is needed: the tool writes its files in the platform
encoding (cp1252), which can't encode the → in `comparison.md`.

## Results

| Students | Request | HTTP before → after | SQL statements before → after | Median ms before → after |
| ---: | --- | --- | --- | --- |
| 10 | open the grade book | 200 → 200 | 28 → 29 | 19.9 → 23.7 |
| 100 | open the grade book | 200 → 200 | 208 → 109 | 136.8 → 87.1 |
| 333 | save, one change | 302 → 302 | 691 → 126 | 286.5 → 57.0 |
| 334 | save, one change | **400 → 302** | 11 → 126 | 37.3 → 56.0 |
| 350 | open the grade book | 200 → 200 | 708 → 109 | 483.0 → 77.2 |
| 350 | save, one change | **400 → 302** | 11 → 126 | 40.0 → 55.4 |

The full table is in [comparison.md](comparison.md).

- **Fixed:** from 334 students, saving used to fail with HTTP 400. Now it
  saves. A page of 50 students with two assessments posts 151 fields, well
  under Django's 1,000-field limit, which is unchanged.
- **Cheaper with size:** from 100 students up, opening and saving the grade
  book costs the same, because both cover one page rather than the whole class.
- **Small cost:** at 10 students there is one more statement, the page count.
  The few milliseconds of difference are within run-to-run variation on this
  machine.
- **Not comparable:** in the 400 rows, the "before" figures are cheap only
  because Django refused the request before the view ran.

Compared with Emir's published Linux baseline
(`docs/data/performance_2026-12-07`), the statement counts and HTTP statuses
match this run. The times differ by machine and shouldn't be compared.

## Files

- `before/performance.json`, `before/performance.md`: the run on `6339cc6`.
- `after/performance.json`, `after/performance.md`: the run on `4e6aecd`.
- `comparison.md`: the tool's before/after table.
