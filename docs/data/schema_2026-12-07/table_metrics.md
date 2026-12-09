# Measured SQLite inventory

Source `26c4d32acdd1c91738245297b8b5088555adab3c`, core migrations through `0011_grade_import_receipt`. Recipe: migrate, then seed_pilot (once). Fictional data only; a fresh temporary database.
Runtime: Python 3.14.6, Django 6.1.2, SQLite 3.53.1.

Discovered 27 tables: 16 application, 10 Django infrastructure, 1 SQLite internal. The installed `core` app has 16 models, each with one table.

Measures (bytes or pages, defined in `docs/tools/sqlite_inventory.py`): **logical payload** is the stored size of every value (TEXT/BLOB bytes, 8 per INTEGER/REAL, 0 per NULL) without record or page overhead; **record payload** is SQLite `dbstat` payload of the table B-tree; **table** and **index** pages/bytes are whole allocated pages, with indexes counted separately.

| Scope | Table | Columns | Rows | Logical payload | Record payload | Table pages | Table bytes | Index pages | Index bytes |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| application | `core_assessment` | 5 | 4 | 152 | 58 | 1 | 4096 | 1 | 4096 |
| application | `core_assessmentlomapping` | 4 | 6 | 192 | 44 | 1 | 4096 | 3 | 12288 |
| application | `core_course` | 4 | 2 | 116 | 96 | 1 | 4096 | 1 | 4096 |
| application | `core_coursecurriculum` | 4 | 2 | 58 | 21 | 1 | 4096 | 2 | 8192 |
| application | `core_courseoffering` | 9 | 2 | 124 | 54 | 1 | 4096 | 5 | 20480 |
| application | `core_coursepocontribution` | 4 | 5 | 160 | 38 | 1 | 4096 | 3 | 12288 |
| application | `core_enrollment` | 4 | 4 | 120 | 48 | 1 | 4096 | 3 | 12288 |
| application | `core_grade` | 4 | 8 | 240 | 57 | 1 | 4096 | 3 | 12288 |
| application | `core_gradeimportreceipt` | 2 | 0 | 0 | 0 | 1 | 4096 | 1 | 4096 |
| application | `core_instructor` | 4 | 1 | 66 | 63 | 1 | 4096 | 2 | 8192 |
| application | `core_learningoutcome` | 4 | 4 | 266 | 224 | 1 | 4096 | 2 | 8192 |
| application | `core_lopomapping` | 4 | 7 | 224 | 53 | 1 | 4096 | 3 | 12288 |
| application | `core_poframework` | 4 | 1 | 29 | 10 | 1 | 4096 | 2 | 8192 |
| application | `core_program` | 3 | 1 | 49 | 45 | 1 | 4096 | 1 | 4096 |
| application | `core_programoutcome` | 4 | 11 | 2335 | 2225 | 1 | 4096 | 2 | 8192 |
| application | `core_student` | 5 | 2 | 78 | 58 | 1 | 4096 | 3 | 12288 |
| Django infrastructure | `auth_group` | 2 | 0 | 0 | 0 | 1 | 4096 | 1 | 4096 |
| Django infrastructure | `auth_group_permissions` | 3 | 0 | 0 | 0 | 1 | 4096 | 3 | 12288 |
| Django infrastructure | `auth_permission` | 4 | 88 | 4732 | 3848 | 3 | 12288 | 2 | 8192 |
| Django infrastructure | `auth_user` | 11 | 0 | 0 | 0 | 1 | 4096 | 1 | 4096 |
| Django infrastructure | `auth_user_groups` | 3 | 0 | 0 | 0 | 1 | 4096 | 3 | 12288 |
| Django infrastructure | `auth_user_user_permissions` | 3 | 0 | 0 | 0 | 1 | 4096 | 3 | 12288 |
| Django infrastructure | `django_admin_log` | 8 | 0 | 0 | 0 | 1 | 4096 | 2 | 8192 |
| Django infrastructure | `django_content_type` | 3 | 22 | 515 | 427 | 1 | 4096 | 1 | 4096 |
| Django infrastructure | `django_migrations` | 4 | 29 | 1978 | 1891 | 1 | 4096 | 0 | 0 |
| Django infrastructure | `django_session` | 3 | 0 | 0 | 0 | 1 | 4096 | 2 | 8192 |
| SQLite internal | `sqlite_sequence` | 2 | 21 | 504 | 414 | 1 | 4096 | 0 | 0 |

Database file 368640 B; page size 4096 B; 90 pages; 0 free pages; journal mode delete. dbstat available.

Excluded: the `sqlite_schema` catalog is not listed as a table; its pages appear under `other_dbstat_objects` in the JSON. No views, virtual tables or `sqlite_stat*` tables exist because the tools never run ANALYZE. Exact columns, indexes, foreign keys and DDL are in `schema_inventory.json`. These are fixture measurements, not production sizes.
