# Before/after comparison

Before `6339cc6b8bc6a381b163e3e79b1b7617946b3941` → after `ac6a5c72bd0096438865b3e5cf6a87d27d178141`.

Same fixture version, runtime, warmup and repetitions.

A row whose check is not `same` changed or failed functionally. Do not read its query or time difference as an optimization.

| Students | Endpoint | HTTP before | HTTP after | Queries before | Queries after | Median ms before | Median ms after | Check |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| 10 | `overview_html` | 200 | 200 | 352 | 27 | 170.3 | 21.7 | same |
| 10 | `overview_csv` | 200 | 200 | 344 | 19 | 178.2 | 10.2 | same |
| 10 | `offering_report_html` | 200 | 200 | 217 | 19 | 71.8 | 15.2 | same |
| 10 | `offering_report_csv` | 200 | 200 | 216 | 18 | 79.3 | 10.9 | same |
| 10 | `student_report_html` | 200 | 200 | 56 | 28 | 32.5 | 14.2 | same |
| 10 | `gradebook_get` | 200 | 200 | 28 | 29 | 19.8 | 27.5 | same |
| 10 | `gradebook_post_unchanged` | 302 | 302 | 31 | 32 | 15.9 | 26.9 | same |
| 10 | `gradebook_post_one_change` | 302 | 302 | 45 | 46 | 20.3 | 21.1 | same |
| 10 | `student_list` | 200 | 200 | 7 | 7 | 7.0 | 4.2 | same |
| 10 | `search_name` | 200 | 200 | 7 | 7 | 6.1 | 3.5 | same |
| 10 | `search_number` | 200 | 200 | 7 | 7 | 5.8 | 3.4 | same |
| 100 | `overview_html` | 200 | 200 | 3322 | 27 | 2251.7 | 87.6 | same |
| 100 | `overview_csv` | 200 | 200 | 3314 | 19 | 1911.8 | 40.2 | same |
| 100 | `offering_report_html` | 200 | 200 | 2017 | 19 | 933.7 | 64.5 | same |
| 100 | `offering_report_csv` | 200 | 200 | 2016 | 18 | 667.9 | 46.2 | same |
| 100 | `student_report_html` | 200 | 200 | 56 | 28 | 25.9 | 22.7 | same |
| 100 | `gradebook_get` | 200 | 200 | 208 | 109 | 120.5 | 131.6 | same |
| 100 | `gradebook_post_unchanged` | 302 | 302 | 211 | 112 | 127.6 | 99.7 | same |
| 100 | `gradebook_post_one_change` | 302 | 302 | 225 | 126 | 143.1 | 105.4 | same |
| 100 | `student_list` | 200 | 200 | 7 | 7 | 12.8 | 20.1 | same |
| 100 | `search_name` | 200 | 200 | 7 | 7 | 4.8 | 7.2 | same |
| 100 | `search_number` | 200 | 200 | 7 | 7 | 4.2 | 5.9 | same |
| 333 | `overview_html` | 200 | 200 | 11011 | 27 | 6761.4 | 249.0 | same |
| 333 | `overview_csv` | 200 | 200 | 11003 | 19 | 6612.0 | 111.5 | same |
| 333 | `offering_report_html` | 200 | 200 | 6677 | 19 | 3167.3 | 260.4 | same |
| 333 | `offering_report_csv` | 200 | 200 | 6676 | 18 | 4275.2 | 147.2 | same |
| 333 | `student_report_html` | 200 | 200 | 56 | 28 | 55.1 | 20.3 | same |
| 333 | `gradebook_get` | 200 | 200 | 674 | 109 | 765.2 | 109.8 | same |
| 333 | `gradebook_post_unchanged` | 302 | 302 | 677 | 112 | 523.3 | 66.0 | same |
| 333 | `gradebook_post_one_change` | 302 | 302 | 691 | 126 | 509.7 | 100.0 | same |
| 333 | `student_list` | 200 | 200 | 7 | 7 | 49.4 | 51.1 | same |
| 333 | `search_name` | 200 | 200 | 7 | 7 | 8.3 | 9.5 | same |
| 333 | `search_number` | 200 | 200 | 7 | 7 | 6.0 | 5.7 | same |
| 334 | `overview_html` | 200 | 200 | 11044 | 27 | 7664.9 | 301.0 | same |
| 334 | `overview_csv` | 200 | 200 | 11036 | 19 | 7018.5 | 80.2 | same |
| 334 | `offering_report_html` | 200 | 200 | 6697 | 19 | 3047.0 | 125.1 | same |
| 334 | `offering_report_csv` | 200 | 200 | 6696 | 18 | 3080.2 | 75.4 | same |
| 334 | `student_report_html` | 200 | 200 | 56 | 28 | 37.1 | 17.2 | same |
| 334 | `gradebook_get` | 200 | 200 | 676 | 109 | 525.8 | 88.3 | same |
| 334 | `gradebook_post_unchanged` | 400 | 302 | 11 | 112 | 35.0 | 69.7 | **status changed 400 → 302; unexpected before (expected 302)** |
| 334 | `gradebook_post_one_change` | 400 | 302 | 11 | 126 | 36.5 | 79.4 | **status changed 400 → 302; unexpected before (expected 302)** |
| 334 | `student_list` | 200 | 200 | 7 | 7 | 33.7 | 32.7 | same |
| 334 | `search_name` | 200 | 200 | 7 | 7 | 7.0 | 7.5 | same |
| 334 | `search_number` | 200 | 200 | 7 | 7 | 4.4 | 4.5 | same |
| 350 | `overview_html` | 200 | 200 | 11572 | 27 | 7315.7 | 290.5 | same |
| 350 | `overview_csv` | 200 | 200 | 11564 | 19 | 8099.0 | 122.9 | same |
| 350 | `offering_report_html` | 200 | 200 | 7017 | 19 | 2132.2 | 194.9 | same |
| 350 | `offering_report_csv` | 200 | 200 | 7016 | 18 | 3270.6 | 79.3 | same |
| 350 | `student_report_html` | 200 | 200 | 56 | 28 | 36.9 | 23.1 | same |
| 350 | `gradebook_get` | 200 | 200 | 708 | 109 | 519.6 | 118.5 | same |
| 350 | `gradebook_post_unchanged` | 400 | 302 | 11 | 112 | 33.6 | 63.5 | **status changed 400 → 302; unexpected before (expected 302)** |
| 350 | `gradebook_post_one_change` | 400 | 302 | 11 | 126 | 34.9 | 68.3 | **status changed 400 → 302; unexpected before (expected 302)** |
| 350 | `student_list` | 200 | 200 | 7 | 7 | 42.4 | 49.7 | same |
| 350 | `search_name` | 200 | 200 | 7 | 7 | 9.4 | 9.8 | same |
| 350 | `search_number` | 200 | 200 | 7 | 7 | 7.2 | 5.8 | same |
