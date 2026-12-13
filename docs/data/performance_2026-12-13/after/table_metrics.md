# Table metrics for each fixture

Measured after the requests (read-only, POSTs rolled back). Units are bytes or SQLite pages; definitions are in `docs/tools/sqlite_inventory.py`.

## 10 students

Page size 4096 B, 90 pages, 0 free; dbstat available.

| Scope | Table | Columns | Rows | Logical payload | Record payload | Table pages | Table bytes | Index pages | Index bytes |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| application | `core_assessment` | 5 | 2 | 78 | 30 | 1 | 4096 | 1 | 4096 |
| application | `core_assessmentlomapping` | 4 | 4 | 128 | 28 | 1 | 4096 | 3 | 12288 |
| application | `core_course` | 4 | 1 | 53 | 43 | 1 | 4096 | 1 | 4096 |
| application | `core_coursecurriculum` | 4 | 1 | 29 | 10 | 1 | 4096 | 2 | 8192 |
| application | `core_courseoffering` | 9 | 1 | 61 | 25 | 1 | 4096 | 5 | 20480 |
| application | `core_coursepocontribution` | 4 | 2 | 64 | 14 | 1 | 4096 | 3 | 12288 |
| application | `core_enrollment` | 4 | 10 | 300 | 119 | 1 | 4096 | 3 | 12288 |
| application | `core_grade` | 4 | 17 | 520 | 134 | 1 | 4096 | 3 | 12288 |
| application | `core_gradeimportreceipt` | 2 | 0 | 0 | 0 | 1 | 4096 | 1 | 4096 |
| application | `core_instructor` | 4 | 1 | 79 | 69 | 1 | 4096 | 2 | 8192 |
| application | `core_learningoutcome` | 4 | 2 | 105 | 83 | 1 | 4096 | 2 | 8192 |
| application | `core_lopomapping` | 4 | 3 | 96 | 22 | 1 | 4096 | 3 | 12288 |
| application | `core_poframework` | 4 | 1 | 29 | 10 | 1 | 4096 | 2 | 8192 |
| application | `core_program` | 3 | 1 | 43 | 39 | 1 | 4096 | 1 | 4096 |
| application | `core_programoutcome` | 4 | 11 | 2335 | 2225 | 1 | 4096 | 2 | 8192 |
| application | `core_student` | 5 | 10 | 424 | 317 | 1 | 4096 | 3 | 12288 |
| Django infrastructure | `auth_group` | 2 | 1 | 27 | 22 | 1 | 4096 | 1 | 4096 |
| Django infrastructure | `auth_group_permissions` | 3 | 0 | 0 | 0 | 1 | 4096 | 3 | 12288 |
| Django infrastructure | `auth_permission` | 4 | 88 | 4732 | 3848 | 3 | 12288 | 2 | 8192 |
| Django infrastructure | `auth_user` | 11 | 4 | 553 | 473 | 1 | 4096 | 1 | 4096 |
| Django infrastructure | `auth_user_groups` | 3 | 1 | 24 | 5 | 1 | 4096 | 3 | 12288 |
| Django infrastructure | `auth_user_user_permissions` | 3 | 0 | 0 | 0 | 1 | 4096 | 3 | 12288 |
| Django infrastructure | `django_admin_log` | 8 | 0 | 0 | 0 | 1 | 4096 | 2 | 8192 |
| Django infrastructure | `django_content_type` | 3 | 22 | 515 | 427 | 1 | 4096 | 1 | 4096 |
| Django infrastructure | `django_migrations` | 4 | 29 | 1978 | 1891 | 1 | 4096 | 0 | 0 |
| Django infrastructure | `django_session` | 3 | 4 | 1141 | 1161 | 1 | 4096 | 2 | 8192 |
| SQLite internal | `sqlite_sequence` | 2 | 22 | 528 | 431 | 1 | 4096 | 0 | 0 |

## 100 students

Page size 4096 B, 90 pages, 0 free; dbstat available.

| Scope | Table | Columns | Rows | Logical payload | Record payload | Table pages | Table bytes | Index pages | Index bytes |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| application | `core_assessment` | 5 | 2 | 78 | 30 | 1 | 4096 | 1 | 4096 |
| application | `core_assessmentlomapping` | 4 | 4 | 128 | 28 | 1 | 4096 | 3 | 12288 |
| application | `core_course` | 4 | 1 | 53 | 43 | 1 | 4096 | 1 | 4096 |
| application | `core_coursecurriculum` | 4 | 1 | 29 | 10 | 1 | 4096 | 2 | 8192 |
| application | `core_courseoffering` | 9 | 1 | 61 | 25 | 1 | 4096 | 5 | 20480 |
| application | `core_coursepocontribution` | 4 | 2 | 64 | 14 | 1 | 4096 | 3 | 12288 |
| application | `core_enrollment` | 4 | 100 | 3000 | 1199 | 1 | 4096 | 3 | 12288 |
| application | `core_grade` | 4 | 170 | 5200 | 1379 | 1 | 4096 | 3 | 12288 |
| application | `core_gradeimportreceipt` | 2 | 0 | 0 | 0 | 1 | 4096 | 1 | 4096 |
| application | `core_instructor` | 4 | 1 | 79 | 69 | 1 | 4096 | 2 | 8192 |
| application | `core_learningoutcome` | 4 | 2 | 105 | 83 | 1 | 4096 | 2 | 8192 |
| application | `core_lopomapping` | 4 | 3 | 96 | 22 | 1 | 4096 | 3 | 12288 |
| application | `core_poframework` | 4 | 1 | 29 | 10 | 1 | 4096 | 2 | 8192 |
| application | `core_program` | 3 | 1 | 43 | 39 | 1 | 4096 | 1 | 4096 |
| application | `core_programoutcome` | 4 | 11 | 2335 | 2225 | 1 | 4096 | 2 | 8192 |
| application | `core_student` | 5 | 100 | 4141 | 3134 | 1 | 4096 | 3 | 12288 |
| Django infrastructure | `auth_group` | 2 | 1 | 27 | 22 | 1 | 4096 | 1 | 4096 |
| Django infrastructure | `auth_group_permissions` | 3 | 0 | 0 | 0 | 1 | 4096 | 3 | 12288 |
| Django infrastructure | `auth_permission` | 4 | 88 | 4732 | 3848 | 3 | 12288 | 2 | 8192 |
| Django infrastructure | `auth_user` | 11 | 4 | 553 | 473 | 1 | 4096 | 1 | 4096 |
| Django infrastructure | `auth_user_groups` | 3 | 1 | 24 | 5 | 1 | 4096 | 3 | 12288 |
| Django infrastructure | `auth_user_user_permissions` | 3 | 0 | 0 | 0 | 1 | 4096 | 3 | 12288 |
| Django infrastructure | `django_admin_log` | 8 | 0 | 0 | 0 | 1 | 4096 | 2 | 8192 |
| Django infrastructure | `django_content_type` | 3 | 22 | 515 | 427 | 1 | 4096 | 1 | 4096 |
| Django infrastructure | `django_migrations` | 4 | 29 | 1978 | 1891 | 1 | 4096 | 0 | 0 |
| Django infrastructure | `django_session` | 3 | 4 | 1141 | 1161 | 1 | 4096 | 2 | 8192 |
| SQLite internal | `sqlite_sequence` | 2 | 22 | 528 | 432 | 1 | 4096 | 0 | 0 |

## 333 students

Page size 4096 B, 105 pages, 0 free; dbstat available.

| Scope | Table | Columns | Rows | Logical payload | Record payload | Table pages | Table bytes | Index pages | Index bytes |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| application | `core_assessment` | 5 | 2 | 78 | 30 | 1 | 4096 | 1 | 4096 |
| application | `core_assessmentlomapping` | 4 | 4 | 128 | 28 | 1 | 4096 | 3 | 12288 |
| application | `core_course` | 4 | 1 | 53 | 43 | 1 | 4096 | 1 | 4096 |
| application | `core_coursecurriculum` | 4 | 1 | 29 | 10 | 1 | 4096 | 2 | 8192 |
| application | `core_courseoffering` | 9 | 1 | 61 | 25 | 1 | 4096 | 5 | 20480 |
| application | `core_coursepocontribution` | 4 | 2 | 64 | 14 | 1 | 4096 | 3 | 12288 |
| application | `core_enrollment` | 4 | 333 | 9990 | 4201 | 3 | 12288 | 3 | 12288 |
| application | `core_grade` | 4 | 566 | 17312 | 4991 | 3 | 12288 | 9 | 36864 |
| application | `core_gradeimportreceipt` | 2 | 0 | 0 | 0 | 1 | 4096 | 1 | 4096 |
| application | `core_instructor` | 4 | 1 | 79 | 69 | 1 | 4096 | 2 | 8192 |
| application | `core_learningoutcome` | 4 | 2 | 105 | 83 | 1 | 4096 | 2 | 8192 |
| application | `core_lopomapping` | 4 | 3 | 96 | 22 | 1 | 4096 | 3 | 12288 |
| application | `core_poframework` | 4 | 1 | 29 | 10 | 1 | 4096 | 2 | 8192 |
| application | `core_program` | 3 | 1 | 43 | 39 | 1 | 4096 | 1 | 4096 |
| application | `core_programoutcome` | 4 | 11 | 2335 | 2225 | 1 | 4096 | 2 | 8192 |
| application | `core_student` | 5 | 333 | 13773 | 10436 | 4 | 16384 | 5 | 20480 |
| Django infrastructure | `auth_group` | 2 | 1 | 27 | 22 | 1 | 4096 | 1 | 4096 |
| Django infrastructure | `auth_group_permissions` | 3 | 0 | 0 | 0 | 1 | 4096 | 3 | 12288 |
| Django infrastructure | `auth_permission` | 4 | 88 | 4732 | 3848 | 3 | 12288 | 2 | 8192 |
| Django infrastructure | `auth_user` | 11 | 4 | 553 | 473 | 1 | 4096 | 1 | 4096 |
| Django infrastructure | `auth_user_groups` | 3 | 1 | 24 | 5 | 1 | 4096 | 3 | 12288 |
| Django infrastructure | `auth_user_user_permissions` | 3 | 0 | 0 | 0 | 1 | 4096 | 3 | 12288 |
| Django infrastructure | `django_admin_log` | 8 | 0 | 0 | 0 | 1 | 4096 | 2 | 8192 |
| Django infrastructure | `django_content_type` | 3 | 22 | 515 | 427 | 1 | 4096 | 1 | 4096 |
| Django infrastructure | `django_migrations` | 4 | 29 | 1978 | 1891 | 1 | 4096 | 0 | 0 |
| Django infrastructure | `django_session` | 3 | 4 | 1144 | 1164 | 1 | 4096 | 2 | 8192 |
| SQLite internal | `sqlite_sequence` | 2 | 22 | 528 | 434 | 1 | 4096 | 0 | 0 |

## 334 students

Page size 4096 B, 105 pages, 0 free; dbstat available.

| Scope | Table | Columns | Rows | Logical payload | Record payload | Table pages | Table bytes | Index pages | Index bytes |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| application | `core_assessment` | 5 | 2 | 78 | 30 | 1 | 4096 | 1 | 4096 |
| application | `core_assessmentlomapping` | 4 | 4 | 128 | 28 | 1 | 4096 | 3 | 12288 |
| application | `core_course` | 4 | 1 | 53 | 43 | 1 | 4096 | 1 | 4096 |
| application | `core_coursecurriculum` | 4 | 1 | 29 | 10 | 1 | 4096 | 2 | 8192 |
| application | `core_courseoffering` | 9 | 1 | 61 | 25 | 1 | 4096 | 5 | 20480 |
| application | `core_coursepocontribution` | 4 | 2 | 64 | 14 | 1 | 4096 | 3 | 12288 |
| application | `core_enrollment` | 4 | 334 | 10020 | 4214 | 3 | 12288 | 3 | 12288 |
| application | `core_grade` | 4 | 566 | 17312 | 4991 | 3 | 12288 | 9 | 36864 |
| application | `core_gradeimportreceipt` | 2 | 0 | 0 | 0 | 1 | 4096 | 1 | 4096 |
| application | `core_instructor` | 4 | 1 | 79 | 69 | 1 | 4096 | 2 | 8192 |
| application | `core_learningoutcome` | 4 | 2 | 105 | 83 | 1 | 4096 | 2 | 8192 |
| application | `core_lopomapping` | 4 | 3 | 96 | 22 | 1 | 4096 | 3 | 12288 |
| application | `core_poframework` | 4 | 1 | 29 | 10 | 1 | 4096 | 2 | 8192 |
| application | `core_program` | 3 | 1 | 43 | 39 | 1 | 4096 | 1 | 4096 |
| application | `core_programoutcome` | 4 | 11 | 2335 | 2225 | 1 | 4096 | 2 | 8192 |
| application | `core_student` | 5 | 334 | 13816 | 10469 | 4 | 16384 | 5 | 20480 |
| Django infrastructure | `auth_group` | 2 | 1 | 27 | 22 | 1 | 4096 | 1 | 4096 |
| Django infrastructure | `auth_group_permissions` | 3 | 0 | 0 | 0 | 1 | 4096 | 3 | 12288 |
| Django infrastructure | `auth_permission` | 4 | 88 | 4732 | 3848 | 3 | 12288 | 2 | 8192 |
| Django infrastructure | `auth_user` | 11 | 4 | 553 | 473 | 1 | 4096 | 1 | 4096 |
| Django infrastructure | `auth_user_groups` | 3 | 1 | 24 | 5 | 1 | 4096 | 3 | 12288 |
| Django infrastructure | `auth_user_user_permissions` | 3 | 0 | 0 | 0 | 1 | 4096 | 3 | 12288 |
| Django infrastructure | `django_admin_log` | 8 | 0 | 0 | 0 | 1 | 4096 | 2 | 8192 |
| Django infrastructure | `django_content_type` | 3 | 22 | 515 | 427 | 1 | 4096 | 1 | 4096 |
| Django infrastructure | `django_migrations` | 4 | 29 | 1978 | 1891 | 1 | 4096 | 0 | 0 |
| Django infrastructure | `django_session` | 3 | 4 | 1136 | 1156 | 1 | 4096 | 2 | 8192 |
| SQLite internal | `sqlite_sequence` | 2 | 22 | 528 | 434 | 1 | 4096 | 0 | 0 |

## 350 students

Page size 4096 B, 106 pages, 0 free; dbstat available.

| Scope | Table | Columns | Rows | Logical payload | Record payload | Table pages | Table bytes | Index pages | Index bytes |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| application | `core_assessment` | 5 | 2 | 78 | 30 | 1 | 4096 | 1 | 4096 |
| application | `core_assessmentlomapping` | 4 | 4 | 128 | 28 | 1 | 4096 | 3 | 12288 |
| application | `core_course` | 4 | 1 | 53 | 43 | 1 | 4096 | 1 | 4096 |
| application | `core_coursecurriculum` | 4 | 1 | 29 | 10 | 1 | 4096 | 2 | 8192 |
| application | `core_courseoffering` | 9 | 1 | 61 | 25 | 1 | 4096 | 5 | 20480 |
| application | `core_coursepocontribution` | 4 | 2 | 64 | 14 | 1 | 4096 | 3 | 12288 |
| application | `core_enrollment` | 4 | 350 | 10500 | 4422 | 3 | 12288 | 3 | 12288 |
| application | `core_grade` | 4 | 595 | 18200 | 5250 | 3 | 12288 | 9 | 36864 |
| application | `core_gradeimportreceipt` | 2 | 0 | 0 | 0 | 1 | 4096 | 1 | 4096 |
| application | `core_instructor` | 4 | 1 | 79 | 69 | 1 | 4096 | 2 | 8192 |
| application | `core_learningoutcome` | 4 | 2 | 105 | 83 | 1 | 4096 | 2 | 8192 |
| application | `core_lopomapping` | 4 | 3 | 96 | 22 | 1 | 4096 | 3 | 12288 |
| application | `core_poframework` | 4 | 1 | 29 | 10 | 1 | 4096 | 2 | 8192 |
| application | `core_program` | 3 | 1 | 43 | 39 | 1 | 4096 | 1 | 4096 |
| application | `core_programoutcome` | 4 | 11 | 2335 | 2225 | 1 | 4096 | 2 | 8192 |
| application | `core_student` | 5 | 350 | 14479 | 10972 | 5 | 20480 | 5 | 20480 |
| Django infrastructure | `auth_group` | 2 | 1 | 27 | 22 | 1 | 4096 | 1 | 4096 |
| Django infrastructure | `auth_group_permissions` | 3 | 0 | 0 | 0 | 1 | 4096 | 3 | 12288 |
| Django infrastructure | `auth_permission` | 4 | 88 | 4732 | 3848 | 3 | 12288 | 2 | 8192 |
| Django infrastructure | `auth_user` | 11 | 4 | 553 | 473 | 1 | 4096 | 1 | 4096 |
| Django infrastructure | `auth_user_groups` | 3 | 1 | 24 | 5 | 1 | 4096 | 3 | 12288 |
| Django infrastructure | `auth_user_user_permissions` | 3 | 0 | 0 | 0 | 1 | 4096 | 3 | 12288 |
| Django infrastructure | `django_admin_log` | 8 | 0 | 0 | 0 | 1 | 4096 | 2 | 8192 |
| Django infrastructure | `django_content_type` | 3 | 22 | 515 | 427 | 1 | 4096 | 1 | 4096 |
| Django infrastructure | `django_migrations` | 4 | 29 | 1978 | 1891 | 1 | 4096 | 0 | 0 |
| Django infrastructure | `django_session` | 3 | 4 | 1141 | 1161 | 1 | 4096 | 2 | 8192 |
| SQLite internal | `sqlite_sequence` | 2 | 22 | 528 | 434 | 1 | 4096 | 0 | 0 |
