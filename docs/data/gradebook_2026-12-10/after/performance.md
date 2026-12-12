# Gnosis measurement baseline

Source `4e6aecde537b1703a2b7f93d8cb602974dc54624`; measured 2026-12-10T09:57:21+00:00; fixture `core.perf_fixture` v1.
Runtime: Python 3.14.2, Django 6.1.2, SQLite 3.50.4, Windows-11-10.0.26200-SP0, 24 CPUs.
Method: 1 warm-up and 5 timed requests per endpoint through `django.test.Client` (in-process, DEBUG off, fresh temporary SQLite database per size). Times are single-request wall clock on this machine, not HTTP or concurrent-load benchmarks.

## SQL statements per request

| Endpoint | 10 students | 100 students | 333 students | 334 students | 350 students |
| --- | ---: | ---: | ---: | ---: | ---: |
| `gradebook_get` | 29 | 109 | 109 | 109 | 109 |
| `gradebook_post_unchanged` | 32 | 112 | 112 | 112 | 112 |
| `gradebook_post_one_change` | 46 | 126 | 126 | 126 | 126 |

## Median request time (ms)

| Endpoint | 10 students | 100 students | 333 students | 334 students | 350 students |
| --- | ---: | ---: | ---: | ---: | ---: |
| `gradebook_get` | 23.7 | 87.1 | 84.2 | 85.7 | 77.2 |
| `gradebook_post_unchanged` | 14.3 | 53.3 | 49.2 | 51.2 | 48.1 |
| `gradebook_post_one_change` | 18.0 | 56.7 | 57.0 | 56.0 | 55.4 |

## Gradebook submissions

| Students | Request | Submitted fields | HTTP status |
| ---: | --- | ---: | --- |
| 10 | `gradebook_post_unchanged` | 31 | 302 |
| 10 | `gradebook_post_one_change` | 31 | 302 |
| 100 | `gradebook_post_unchanged` | 151 | 302 |
| 100 | `gradebook_post_one_change` | 151 | 302 |
| 333 | `gradebook_post_unchanged` | 151 | 302 |
| 333 | `gradebook_post_one_change` | 151 | 302 |
| 334 | `gradebook_post_unchanged` | 151 | 302 |
| 334 | `gradebook_post_one_change` | 151 | 302 |
| 350 | `gradebook_post_unchanged` | 151 | 302 |
| 350 | `gradebook_post_one_change` | 151 | 302 |

## Fixture digests

| Students | SHA-256 |
| ---: | --- |
| 10 | `968270a4bf3f5586d3623ddca9329d4f858db3f127263b89f44979d8bd592e62` |
| 100 | `2d0ff8eae26641b272ee71c61876b0257b866d3879733938f46d065e2098a7a2` |
| 333 | `10de0231a43e0da3ecf5220e9aeb840bf1340f758b8d62c208754aac4e800547` |
| 334 | `acb2314ad505896286a1be3a883ce3890bcc7659003e0844d7e58b11e47b52f6` |
| 350 | `c32650b4c6638513aa281bd5884ac5d76d66001cbf2f97acabdc89b7d15cdbc0` |

## Limits in force

- `DATA_UPLOAD_MAX_NUMBER_FIELDS`: 1000
- `gradebook_fields_formula`: 1 CSRF token + students × (assessments + 1 revision)
- `gradebook_max_students_one_submission_with_2_assessments`: 333
- `report_MAX_STUDENTS`: 500
- `report_MAX_OUTCOMES`: 25
- `report_MAX_CELLS`: 10000
- `report_MAX_SOURCE_PAIRS`: 50000
- `largest_measured_class`: 350
