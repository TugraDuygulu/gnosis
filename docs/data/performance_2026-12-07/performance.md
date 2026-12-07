# Gnosis measurement baseline

Source `26c4d32acdd1c91738245297b8b5088555adab3c` with uncommitted application changes; measured 2026-12-07T18:09:19+00:00; fixture `core.perf_fixture` v1.
Runtime: Python 3.14.6, Django 6.1.2, SQLite 3.53.1, Linux-6.18.44-fc-v1300-x86_64-with-glibc2.39, 2 CPUs.
Method: 1 warm-up and 5 timed requests per endpoint through `django.test.Client` (in-process, DEBUG off, fresh temporary SQLite database per size). Times are single-request wall clock on this machine, not HTTP or concurrent-load benchmarks.

## SQL statements per request

| Endpoint | 10 students | 100 students | 350 students |
| --- | ---: | ---: | ---: |
| `overview_html` | 352 | 3322 | 11572 |
| `overview_csv` | 344 | 3314 | 11564 |
| `offering_report_html` | 217 | 2017 | 7017 |
| `offering_report_csv` | 216 | 2016 | 7016 |
| `student_report_html` | 56 | 56 | 56 |
| `gradebook_get` | 28 | 208 | 708 |
| `gradebook_post_unchanged` | 31 | 211 | 11 (HTTP 400) |
| `gradebook_post_one_change` | 45 | 225 | 11 (HTTP 400) |
| `student_list` | 7 | 7 | 7 |
| `search_name` | 7 | 7 | 7 |
| `search_number` | 7 | 7 | 7 |

## Median request time (ms)

| Endpoint | 10 students | 100 students | 350 students |
| --- | ---: | ---: | ---: |
| `overview_html` | 360.1 | 3080.5 | 9151.4 |
| `overview_csv` | 339.6 | 2767.9 | 8333.1 |
| `offering_report_html` | 108.3 | 1018.1 | 3828.7 |
| `offering_report_csv` | 112.9 | 1235.0 | 4242.4 |
| `student_report_html` | 36.2 | 51.9 | 33.6 |
| `gradebook_get` | 27.1 | 165.9 | 606.5 |
| `gradebook_post_unchanged` | 25.9 | 112.8 | 44.4 |
| `gradebook_post_one_change` | 32.0 | 121.1 | 44.9 |
| `student_list` | 8.4 | 15.9 | 44.7 |
| `search_name` | 7.4 | 5.9 | 8.9 |
| `search_number` | 6.6 | 5.0 | 5.5 |

## Gradebook submissions

| Students | Request | Submitted fields | HTTP status |
| ---: | --- | ---: | --- |
| 10 | `gradebook_post_unchanged` | 31 | 302 |
| 10 | `gradebook_post_one_change` | 31 | 302 |
| 100 | `gradebook_post_unchanged` | 301 | 302 |
| 100 | `gradebook_post_one_change` | 301 | 302 |
| 350 | `gradebook_post_unchanged` | 1051 | 400 |
| 350 | `gradebook_post_one_change` | 1051 | 400 |

## Fixture digests

| Students | SHA-256 |
| ---: | --- |
| 10 | `968270a4bf3f5586d3623ddca9329d4f858db3f127263b89f44979d8bd592e62` |
| 100 | `2d0ff8eae26641b272ee71c61876b0257b866d3879733938f46d065e2098a7a2` |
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
