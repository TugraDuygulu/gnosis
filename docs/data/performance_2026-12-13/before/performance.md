# Gnosis measurement baseline

Source `6339cc6b8bc6a381b163e3e79b1b7617946b3941`; measured 2026-12-12T21:35:09+00:00; fixture `core.perf_fixture` v1.
Runtime: Python 3.14.6, Django 6.1.2, SQLite 3.53.1, Linux-6.18.44-fc-v1607-x86_64-with-glibc2.39, 2 CPUs.
Method: 1 warm-up and 5 timed requests per endpoint through `django.test.Client` (in-process, DEBUG off, fresh temporary SQLite database per size). Times are single-request wall clock on this machine, not HTTP or concurrent-load benchmarks.

## SQL statements per request

| Endpoint | 10 students | 100 students | 333 students | 334 students | 350 students |
| --- | ---: | ---: | ---: | ---: | ---: |
| `overview_html` | 352 | 3322 | 11011 | 11044 | 11572 |
| `overview_csv` | 344 | 3314 | 11003 | 11036 | 11564 |
| `offering_report_html` | 217 | 2017 | 6677 | 6697 | 7017 |
| `offering_report_csv` | 216 | 2016 | 6676 | 6696 | 7016 |
| `student_report_html` | 56 | 56 | 56 | 56 | 56 |
| `gradebook_get` | 28 | 208 | 674 | 676 | 708 |
| `gradebook_post_unchanged` | 31 | 211 | 677 | 11 (HTTP 400) | 11 (HTTP 400) |
| `gradebook_post_one_change` | 45 | 225 | 691 | 11 (HTTP 400) | 11 (HTTP 400) |
| `student_list` | 7 | 7 | 7 | 7 | 7 |
| `search_name` | 7 | 7 | 7 | 7 | 7 |
| `search_number` | 7 | 7 | 7 | 7 | 7 |

## Median request time (ms)

| Endpoint | 10 students | 100 students | 333 students | 334 students | 350 students |
| --- | ---: | ---: | ---: | ---: | ---: |
| `overview_html` | 223.5 | 2184.6 | 7188.6 | 7235.4 | 7588.2 |
| `overview_csv` | 216.1 | 2057.2 | 6915.0 | 6965.6 | 7156.9 |
| `offering_report_html` | 104.4 | 955.0 | 3097.8 | 3137.8 | 3207.8 |
| `offering_report_csv` | 99.2 | 881.1 | 3004.2 | 3058.6 | 3085.7 |
| `student_report_html` | 33.8 | 34.4 | 33.5 | 32.9 | 34.1 |
| `gradebook_get` | 20.4 | 166.6 | 553.7 | 519.6 | 554.1 |
| `gradebook_post_unchanged` | 15.0 | 125.0 | 389.4 | 43.8 | 43.0 |
| `gradebook_post_one_change` | 21.1 | 118.4 | 396.1 | 43.2 | 43.5 |
| `student_list` | 6.0 | 15.7 | 40.4 | 41.1 | 44.3 |
| `search_name` | 5.0 | 5.7 | 8.6 | 8.2 | 8.9 |
| `search_number` | 4.8 | 4.9 | 5.3 | 5.2 | 5.3 |

## Gradebook submissions

| Students | Request | Submitted fields | HTTP status |
| ---: | --- | ---: | --- |
| 10 | `gradebook_post_unchanged` | 31 | 302 |
| 10 | `gradebook_post_one_change` | 31 | 302 |
| 100 | `gradebook_post_unchanged` | 301 | 302 |
| 100 | `gradebook_post_one_change` | 301 | 302 |
| 333 | `gradebook_post_unchanged` | 1000 | 302 |
| 333 | `gradebook_post_one_change` | 1000 | 302 |
| 334 | `gradebook_post_unchanged` | 1003 | 400 |
| 334 | `gradebook_post_one_change` | 1003 | 400 |
| 350 | `gradebook_post_unchanged` | 1051 | 400 |
| 350 | `gradebook_post_one_change` | 1051 | 400 |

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
