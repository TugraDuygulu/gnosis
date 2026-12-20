# Gnosis measurement baseline

Source `bf9c793942635dff1473dc9040763598c2efc34d`; measured 2026-12-20T16:39:06+00:00; fixture `core.perf_fixture` v1.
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
| `overview_html` | 21.4 | 183.2 |
| `overview_csv` | 10.7 | 87.7 |
| `offering_report_html` | 15.1 | 129.7 |
| `offering_report_csv` | 11.2 | 78.6 |
| `student_report_html` | 13.5 | 12.5 |
| `gradebook_get` | 24.4 | 68.3 |
| `gradebook_post_unchanged` | 14.0 | 51.7 |
| `gradebook_post_one_change` | 20.2 | 55.5 |
| `student_list` | 4.3 | 32.1 |
| `search_name` | 3.4 | 6.0 |
| `search_number` | 3.5 | 4.4 |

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
