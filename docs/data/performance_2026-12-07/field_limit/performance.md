# Gnosis measurement baseline

Source `26c4d32acdd1c91738245297b8b5088555adab3c` with uncommitted application changes; measured 2026-12-07T18:09:36+00:00; fixture `core.perf_fixture` v1.
Runtime: Python 3.14.6, Django 6.1.2, SQLite 3.53.1, Linux-6.18.44-fc-v1300-x86_64-with-glibc2.39, 2 CPUs.
Method: 1 warm-up and 5 timed requests per endpoint through `django.test.Client` (in-process, DEBUG off, fresh temporary SQLite database per size). Times are single-request wall clock on this machine, not HTTP or concurrent-load benchmarks.

## SQL statements per request

| Endpoint | 333 students | 334 students |
| --- | ---: | ---: |
| `gradebook_get` | 674 | 676 |
| `gradebook_post_unchanged` | 677 | 11 (HTTP 400) |
| `gradebook_post_one_change` | 691 | 11 (HTTP 400) |

## Median request time (ms)

| Endpoint | 333 students | 334 students |
| --- | ---: | ---: |
| `gradebook_get` | 731.7 | 644.5 |
| `gradebook_post_unchanged` | 422.5 | 42.8 |
| `gradebook_post_one_change` | 574.8 | 43.3 |

## Gradebook submissions

| Students | Request | Submitted fields | HTTP status |
| ---: | --- | ---: | --- |
| 333 | `gradebook_post_unchanged` | 1000 | 302 |
| 333 | `gradebook_post_one_change` | 1000 | 302 |
| 334 | `gradebook_post_unchanged` | 1003 | 400 |
| 334 | `gradebook_post_one_change` | 1003 | 400 |

## Fixture digests

| Students | SHA-256 |
| ---: | --- |
| 333 | `10de0231a43e0da3ecf5220e9aeb840bf1340f758b8d62c208754aac4e800547` |
| 334 | `acb2314ad505896286a1be3a883ce3890bcc7659003e0844d7e58b11e47b52f6` |

## Limits in force

- `DATA_UPLOAD_MAX_NUMBER_FIELDS`: 1000
- `gradebook_fields_formula`: 1 CSRF token + students × (assessments + 1 revision)
- `gradebook_max_students_one_submission_with_2_assessments`: 333
- `report_MAX_STUDENTS`: 500
- `report_MAX_OUTCOMES`: 25
- `report_MAX_CELLS`: 10000
- `report_MAX_SOURCE_PAIRS`: 50000
- `largest_measured_class`: 334
