# Gnosis measurement baseline

Source `d829bba91838e26388548466f21676842cc7ab56`; measured 2026-12-12T21:35:34+00:00; fixture `core.perf_fixture` v1.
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
| `overview_html` | 25.4 | 86.2 | 249.7 | 244.7 | 247.8 |
| `overview_csv` | 13.3 | 36.5 | 95.7 | 96.7 | 97.1 |
| `offering_report_html` | 19.8 | 56.5 | 162.3 | 159.3 | 165.3 |
| `offering_report_csv` | 14.5 | 34.9 | 85.8 | 88.4 | 93.3 |
| `student_report_html` | 19.2 | 18.0 | 18.5 | 18.1 | 18.2 |
| `gradebook_get` | 26.0 | 116.9 | 114.7 | 107.8 | 118.0 |
| `gradebook_post_unchanged` | 21.4 | 85.8 | 88.1 | 82.8 | 87.4 |
| `gradebook_post_one_change` | 26.0 | 89.6 | 91.9 | 89.2 | 91.4 |
| `student_list` | 7.2 | 15.1 | 41.5 | 40.4 | 45.4 |
| `search_name` | 5.6 | 5.5 | 8.4 | 8.1 | 8.8 |
| `search_number` | 4.9 | 4.5 | 5.2 | 5.1 | 5.7 |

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
