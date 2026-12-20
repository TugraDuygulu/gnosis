# Gnosis measurement baseline

Source `ed18a985a675ca502c38f84fd60de9d3108ec8dd`; measured 2026-12-16T17:36:07+00:00; fixture `core.perf_fixture` v1.
Runtime: Python 3.14.4, Django 6.1.2, SQLite 3.53.0, macOS-27.2.1-arm64-arm-64bit-Mach-O, 10 CPUs.
Method: 1 warm-up and 5 timed requests per endpoint through `django.test.Client` (in-process, DEBUG off, fresh temporary SQLite database per size). Times are single-request wall clock on this machine, not HTTP or concurrent-load benchmarks.

## SQL statements per request

| Endpoint | 10 students | 350 students |
| --- | ---: | ---: |
| `overview_html` | 27 | 27 |
| `overview_csv` | 19 | 19 |
| `offering_report_html` | 19 | 19 |
| `offering_report_csv` | 18 | 18 |
| `student_report_html` | 28 | 28 |
| `gradebook_get` | 29 | 109 |
| `gradebook_post_unchanged` | 32 | 112 |
| `gradebook_post_one_change` | 46 | 126 |
| `student_list` | 7 | 7 |
| `search_name` | 7 | 7 |
| `search_number` | 7 | 7 |

## Median request time (ms)

| Endpoint | 10 students | 350 students |
| --- | ---: | ---: |
| `overview_html` | 15.2 | 163.1 |
| `overview_csv` | 8.3 | 74.3 |
| `offering_report_html` | 11.3 | 109.5 |
| `offering_report_csv` | 8.4 | 65.3 |
| `student_report_html` | 10.3 | 9.4 |
| `gradebook_get` | 15.6 | 53.1 |
| `gradebook_post_unchanged` | 11.2 | 38.8 |
| `gradebook_post_one_change` | 13.6 | 40.2 |
| `student_list` | 2.9 | 24.0 |
| `search_name` | 2.5 | 4.7 |
| `search_number` | 2.3 | 3.1 |

## Gradebook submissions

| Students | Request | Submitted fields | HTTP status |
| ---: | --- | ---: | --- |
| 10 | `gradebook_post_unchanged` | 31 | 302 |
| 10 | `gradebook_post_one_change` | 31 | 302 |
| 350 | `gradebook_post_unchanged` | 151 | 302 |
| 350 | `gradebook_post_one_change` | 151 | 302 |

## Fixture digests

| Students | SHA-256 |
| ---: | --- |
| 10 | `968270a4bf3f5586d3623ddca9329d4f858db3f127263b89f44979d8bd592e62` |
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
