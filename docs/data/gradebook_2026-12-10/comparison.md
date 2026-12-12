# Before/after comparison

Before `6339cc6b8bc6a381b163e3e79b1b7617946b3941` → after `4e6aecde537b1703a2b7f93d8cb602974dc54624`.

Same fixture version, runtime, warmup and repetitions.

A row whose check is not `same` changed or failed functionally. Do not read its query or time difference as an optimization.

| Students | Endpoint | HTTP before | HTTP after | Queries before | Queries after | Median ms before | Median ms after | Check |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| 10 | `gradebook_get` | 200 | 200 | 28 | 29 | 19.9 | 23.7 | same |
| 10 | `gradebook_post_unchanged` | 302 | 302 | 31 | 32 | 13.3 | 14.3 | same |
| 10 | `gradebook_post_one_change` | 302 | 302 | 45 | 46 | 16.2 | 18.0 | same |
| 100 | `gradebook_get` | 200 | 200 | 208 | 109 | 136.8 | 87.1 | same |
| 100 | `gradebook_post_unchanged` | 302 | 302 | 211 | 112 | 84.7 | 53.3 | same |
| 100 | `gradebook_post_one_change` | 302 | 302 | 225 | 126 | 87.5 | 56.7 | same |
| 333 | `gradebook_get` | 200 | 200 | 674 | 109 | 442.5 | 84.2 | same |
| 333 | `gradebook_post_unchanged` | 302 | 302 | 677 | 112 | 284.7 | 49.2 | same |
| 333 | `gradebook_post_one_change` | 302 | 302 | 691 | 126 | 286.5 | 57.0 | same |
| 334 | `gradebook_get` | 200 | 200 | 676 | 109 | 453.1 | 85.7 | same |
| 334 | `gradebook_post_unchanged` | 400 | 302 | 11 | 112 | 36.4 | 51.2 | **status changed 400 → 302; unexpected before (expected 302)** |
| 334 | `gradebook_post_one_change` | 400 | 302 | 11 | 126 | 37.3 | 56.0 | **status changed 400 → 302; unexpected before (expected 302)** |
| 350 | `gradebook_get` | 200 | 200 | 708 | 109 | 483.0 | 77.2 | same |
| 350 | `gradebook_post_unchanged` | 400 | 302 | 11 | 112 | 50.7 | 48.1 | **status changed 400 → 302; unexpected before (expected 302)** |
| 350 | `gradebook_post_one_change` | 400 | 302 | 11 | 126 | 40.0 | 55.4 | **status changed 400 → 302; unexpected before (expected 302)** |
