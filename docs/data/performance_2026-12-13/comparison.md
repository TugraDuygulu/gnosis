# Before/after comparison

Before `6339cc6b8bc6a381b163e3e79b1b7617946b3941` → after `d829bba91838e26388548466f21676842cc7ab56`.

Same fixture version, runtime, warmup and repetitions.

A row whose check is not `same` changed or failed functionally. Do not read its query or time difference as an optimization.

| Students | Endpoint | HTTP before | HTTP after | Queries before | Queries after | Median ms before | Median ms after | Check |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| 10 | `overview_html` | 200 | 200 | 352 | 27 | 223.5 | 25.4 | same |
| 10 | `overview_csv` | 200 | 200 | 344 | 19 | 216.1 | 13.3 | same |
| 10 | `offering_report_html` | 200 | 200 | 217 | 19 | 104.4 | 19.8 | same |
| 10 | `offering_report_csv` | 200 | 200 | 216 | 18 | 99.2 | 14.5 | same |
| 10 | `student_report_html` | 200 | 200 | 56 | 28 | 33.8 | 19.2 | same |
| 10 | `gradebook_get` | 200 | 200 | 28 | 29 | 20.4 | 26.0 | same |
| 10 | `gradebook_post_unchanged` | 302 | 302 | 31 | 32 | 15.0 | 21.4 | same |
| 10 | `gradebook_post_one_change` | 302 | 302 | 45 | 46 | 21.1 | 26.0 | same |
| 10 | `student_list` | 200 | 200 | 7 | 7 | 6.0 | 7.2 | same |
| 10 | `search_name` | 200 | 200 | 7 | 7 | 5.0 | 5.6 | same |
| 10 | `search_number` | 200 | 200 | 7 | 7 | 4.8 | 4.9 | same |
| 100 | `overview_html` | 200 | 200 | 3322 | 27 | 2184.6 | 86.2 | same |
| 100 | `overview_csv` | 200 | 200 | 3314 | 19 | 2057.2 | 36.5 | same |
| 100 | `offering_report_html` | 200 | 200 | 2017 | 19 | 955.0 | 56.5 | same |
| 100 | `offering_report_csv` | 200 | 200 | 2016 | 18 | 881.1 | 34.9 | same |
| 100 | `student_report_html` | 200 | 200 | 56 | 28 | 34.4 | 18.0 | same |
| 100 | `gradebook_get` | 200 | 200 | 208 | 109 | 166.6 | 116.9 | same |
| 100 | `gradebook_post_unchanged` | 302 | 302 | 211 | 112 | 125.0 | 85.8 | same |
| 100 | `gradebook_post_one_change` | 302 | 302 | 225 | 126 | 118.4 | 89.6 | same |
| 100 | `student_list` | 200 | 200 | 7 | 7 | 15.7 | 15.1 | same |
| 100 | `search_name` | 200 | 200 | 7 | 7 | 5.7 | 5.5 | same |
| 100 | `search_number` | 200 | 200 | 7 | 7 | 4.9 | 4.5 | same |
| 333 | `overview_html` | 200 | 200 | 11011 | 27 | 7188.6 | 249.7 | same |
| 333 | `overview_csv` | 200 | 200 | 11003 | 19 | 6915.0 | 95.7 | same |
| 333 | `offering_report_html` | 200 | 200 | 6677 | 19 | 3097.8 | 162.3 | same |
| 333 | `offering_report_csv` | 200 | 200 | 6676 | 18 | 3004.2 | 85.8 | same |
| 333 | `student_report_html` | 200 | 200 | 56 | 28 | 33.5 | 18.5 | same |
| 333 | `gradebook_get` | 200 | 200 | 674 | 109 | 553.7 | 114.7 | same |
| 333 | `gradebook_post_unchanged` | 302 | 302 | 677 | 112 | 389.4 | 88.1 | same |
| 333 | `gradebook_post_one_change` | 302 | 302 | 691 | 126 | 396.1 | 91.9 | same |
| 333 | `student_list` | 200 | 200 | 7 | 7 | 40.4 | 41.5 | same |
| 333 | `search_name` | 200 | 200 | 7 | 7 | 8.6 | 8.4 | same |
| 333 | `search_number` | 200 | 200 | 7 | 7 | 5.3 | 5.2 | same |
| 334 | `overview_html` | 200 | 200 | 11044 | 27 | 7235.4 | 244.7 | same |
| 334 | `overview_csv` | 200 | 200 | 11036 | 19 | 6965.6 | 96.7 | same |
| 334 | `offering_report_html` | 200 | 200 | 6697 | 19 | 3137.8 | 159.3 | same |
| 334 | `offering_report_csv` | 200 | 200 | 6696 | 18 | 3058.6 | 88.4 | same |
| 334 | `student_report_html` | 200 | 200 | 56 | 28 | 32.9 | 18.1 | same |
| 334 | `gradebook_get` | 200 | 200 | 676 | 109 | 519.6 | 107.8 | same |
| 334 | `gradebook_post_unchanged` | 400 | 302 | 11 | 112 | 43.8 | 82.8 | **status changed 400 → 302; unexpected before (expected 302)** |
| 334 | `gradebook_post_one_change` | 400 | 302 | 11 | 126 | 43.2 | 89.2 | **status changed 400 → 302; unexpected before (expected 302)** |
| 334 | `student_list` | 200 | 200 | 7 | 7 | 41.1 | 40.4 | same |
| 334 | `search_name` | 200 | 200 | 7 | 7 | 8.2 | 8.1 | same |
| 334 | `search_number` | 200 | 200 | 7 | 7 | 5.2 | 5.1 | same |
| 350 | `overview_html` | 200 | 200 | 11572 | 27 | 7588.2 | 247.8 | same |
| 350 | `overview_csv` | 200 | 200 | 11564 | 19 | 7156.9 | 97.1 | same |
| 350 | `offering_report_html` | 200 | 200 | 7017 | 19 | 3207.8 | 165.3 | same |
| 350 | `offering_report_csv` | 200 | 200 | 7016 | 18 | 3085.7 | 93.3 | same |
| 350 | `student_report_html` | 200 | 200 | 56 | 28 | 34.1 | 18.2 | same |
| 350 | `gradebook_get` | 200 | 200 | 708 | 109 | 554.1 | 118.0 | same |
| 350 | `gradebook_post_unchanged` | 400 | 302 | 11 | 112 | 43.0 | 87.4 | **status changed 400 → 302; unexpected before (expected 302)** |
| 350 | `gradebook_post_one_change` | 400 | 302 | 11 | 126 | 43.5 | 91.4 | **status changed 400 → 302; unexpected before (expected 302)** |
| 350 | `student_list` | 200 | 200 | 7 | 7 | 44.3 | 45.4 | same |
| 350 | `search_name` | 200 | 200 | 7 | 7 | 8.9 | 8.8 | same |
| 350 | `search_number` | 200 | 200 | 7 | 7 | 5.3 | 5.7 | same |
