# Gnosis measurement baseline

Source `ac6a5c72bd0096438865b3e5cf6a87d27d178141`; measured 2026-12-12T15:52:49+00:00; fixture `core.perf_fixture` v1.
Runtime: Python 3.14.6, Django 6.1.2, SQLite 3.53.1, Linux-6.18.44-fc-v1607-x86_64-with-glibc2.39, 2 CPUs.
Method: 1 warm-up and 5 timed requests per endpoint through `django.test.Client` (in-process, DEBUG off, fresh temporary SQLite database per size). Times are single-request wall clock on this machine, not HTTP or concurrent-load benchmarks.

## SQL statements per request

| Endpoint | 10 students | 100 students | 333 students | 334 students | 350 students |
| --- | ---: | ---: | ---: | ---: | ---: |
| `overview_html` | 27 | 27 | 27 | 27 | 27 |
| `overview_csv` | 19 | 19 | 19 | 19 | 19 |
| `offering_report_html` | 19 | 19 | 19 | 19 | 19 |
| `offering_report_csv` | 18 | 18 | 18 | 18 | 18 |
| `student_report_html` | 28 | 28 | 28 | 28 | 28 |
| `gradebook_get` | 29 | 109 | 109 | 109 | 109 |
| `gradebook_post_unchanged` | 32 | 112 | 112 | 112 | 112 |
| `gradebook_post_one_change` | 46 | 126 | 126 | 126 | 126 |
| `student_list` | 7 | 7 | 7 | 7 | 7 |
| `search_name` | 7 | 7 | 7 | 7 | 7 |
| `search_number` | 7 | 7 | 7 | 7 | 7 |

## Median request time (ms)

| Endpoint | 10 students | 100 students | 333 students | 334 students | 350 students |
| --- | ---: | ---: | ---: | ---: | ---: |
| `overview_html` | 21.7 | 87.6 | 249.0 | 301.0 | 290.5 |
| `overview_csv` | 10.2 | 40.2 | 111.5 | 80.2 | 122.9 |
| `offering_report_html` | 15.2 | 64.5 | 260.4 | 125.1 | 194.9 |
| `offering_report_csv` | 10.9 | 46.2 | 147.2 | 75.4 | 79.3 |
| `student_report_html` | 14.2 | 22.7 | 20.3 | 17.2 | 23.1 |
| `gradebook_get` | 27.5 | 131.6 | 109.8 | 88.3 | 118.5 |
| `gradebook_post_unchanged` | 26.9 | 99.7 | 66.0 | 69.7 | 63.5 |
| `gradebook_post_one_change` | 21.1 | 105.4 | 100.0 | 79.4 | 68.3 |
| `student_list` | 4.2 | 20.1 | 51.1 | 32.7 | 49.7 |
| `search_name` | 3.5 | 7.2 | 9.5 | 7.5 | 9.8 |
| `search_number` | 3.4 | 5.9 | 5.7 | 4.5 | 5.8 |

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
