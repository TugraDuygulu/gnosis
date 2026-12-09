# Physical index inventory

Source `26c4d32acdd1c91738245297b8b5088555adab3c`, core migrations through `0011_grade_import_receipt`; recipe: migrate, then seed_pilot (once). Every index SQLite holds for application and Django infrastructure tables. Origin `u` is a UNIQUE constraint autoindex, `c` an explicit CREATE INDEX (Django FK and declared indexes), `pk` a separate primary-key index. Rowid-alias integer primary keys are the table B-tree itself and have no entry.

| Scope | Table | Index | Unique | Origin | Columns, in order | Pages | Bytes |
| --- | --- | --- | --- | --- | --- | ---: | ---: |
| Django infrastructure | `auth_group` | `sqlite_autoindex_auth_group_1` | yes | u | `name` | 1 | 4096 |
| Django infrastructure | `auth_group_permissions` | `auth_group_permissions_permission_id_84c5c92e` | no | c | `permission_id` | 1 | 4096 |
| Django infrastructure | `auth_group_permissions` | `auth_group_permissions_group_id_b120cbf9` | no | c | `group_id` | 1 | 4096 |
| Django infrastructure | `auth_group_permissions` | `auth_group_permissions_group_id_permission_id_0cd325b0_uniq` | yes | c | `group_id`, `permission_id` | 1 | 4096 |
| Django infrastructure | `auth_permission` | `auth_permission_content_type_id_2f476e4b` | no | c | `content_type_id` | 1 | 4096 |
| Django infrastructure | `auth_permission` | `auth_permission_content_type_id_codename_01ab375a_uniq` | yes | c | `content_type_id`, `codename` | 1 | 4096 |
| Django infrastructure | `auth_user` | `sqlite_autoindex_auth_user_1` | yes | u | `username` | 1 | 4096 |
| Django infrastructure | `auth_user_groups` | `auth_user_groups_group_id_97559544` | no | c | `group_id` | 1 | 4096 |
| Django infrastructure | `auth_user_groups` | `auth_user_groups_user_id_6a12ed8b` | no | c | `user_id` | 1 | 4096 |
| Django infrastructure | `auth_user_groups` | `auth_user_groups_user_id_group_id_94350c0c_uniq` | yes | c | `user_id`, `group_id` | 1 | 4096 |
| Django infrastructure | `auth_user_user_permissions` | `auth_user_user_permissions_permission_id_1fbb5f2c` | no | c | `permission_id` | 1 | 4096 |
| Django infrastructure | `auth_user_user_permissions` | `auth_user_user_permissions_user_id_a95ead1b` | no | c | `user_id` | 1 | 4096 |
| Django infrastructure | `auth_user_user_permissions` | `auth_user_user_permissions_user_id_permission_id_14a6b632_uniq` | yes | c | `user_id`, `permission_id` | 1 | 4096 |
| application | `core_assessment` | `core_assessment_offering_id_3e279ed1` | no | c | `offering_id` | 1 | 4096 |
| application | `core_assessmentlomapping` | `core_assessmentlomapping_learning_outcome_id_7c0a66b7` | no | c | `learning_outcome_id` | 1 | 4096 |
| application | `core_assessmentlomapping` | `core_assessmentlomapping_assessment_id_d56c4af7` | no | c | `assessment_id` | 1 | 4096 |
| application | `core_assessmentlomapping` | `sqlite_autoindex_core_assessmentlomapping_1` | yes | u | `assessment_id`, `learning_outcome_id` | 1 | 4096 |
| application | `core_course` | `sqlite_autoindex_core_course_1` | yes | u | `code` | 1 | 4096 |
| application | `core_coursecurriculum` | `core_coursecurriculum_course_id_18a1867e` | no | c | `course_id` | 1 | 4096 |
| application | `core_coursecurriculum` | `sqlite_autoindex_core_coursecurriculum_1` | yes | u | `course_id`, `version_number` | 1 | 4096 |
| application | `core_courseoffering` | `core_courseoffering_po_framework_id_9729f169` | no | c | `po_framework_id` | 1 | 4096 |
| application | `core_courseoffering` | `core_courseoffering_instructor_id_7a8603ff` | no | c | `instructor_id` | 1 | 4096 |
| application | `core_courseoffering` | `core_courseoffering_curriculum_id_f20e5d4e` | no | c | `curriculum_id` | 1 | 4096 |
| application | `core_courseoffering` | `core_courseoffering_course_id_17cf7317` | no | c | `course_id` | 1 | 4096 |
| application | `core_courseoffering` | `sqlite_autoindex_core_courseoffering_1` | yes | u | `course_id`, `year`, `term`, `section` | 1 | 4096 |
| application | `core_coursepocontribution` | `core_coursepocontribution_program_outcome_id_67c6910c` | no | c | `program_outcome_id` | 1 | 4096 |
| application | `core_coursepocontribution` | `core_coursepocontribution_curriculum_id_df1bff12` | no | c | `curriculum_id` | 1 | 4096 |
| application | `core_coursepocontribution` | `sqlite_autoindex_core_coursepocontribution_1` | yes | u | `curriculum_id`, `program_outcome_id` | 1 | 4096 |
| application | `core_enrollment` | `core_enrollment_student_id_e42e49b3` | no | c | `student_id` | 1 | 4096 |
| application | `core_enrollment` | `core_enrollment_offering_id_3bc3e4fc` | no | c | `offering_id` | 1 | 4096 |
| application | `core_enrollment` | `sqlite_autoindex_core_enrollment_1` | yes | u | `student_id`, `offering_id` | 1 | 4096 |
| application | `core_grade` | `core_grade_enrollment_id_022947b3` | no | c | `enrollment_id` | 1 | 4096 |
| application | `core_grade` | `core_grade_assessment_id_aa4db391` | no | c | `assessment_id` | 1 | 4096 |
| application | `core_grade` | `sqlite_autoindex_core_grade_1` | yes | u | `enrollment_id`, `assessment_id` | 1 | 4096 |
| application | `core_gradeimportreceipt` | `sqlite_autoindex_core_gradeimportreceipt_1` | yes | pk | `nonce` | 1 | 4096 |
| application | `core_instructor` | `sqlite_autoindex_core_instructor_2` | yes | u | `user_id` | 1 | 4096 |
| application | `core_instructor` | `sqlite_autoindex_core_instructor_1` | yes | u | `email` | 1 | 4096 |
| application | `core_learningoutcome` | `core_learningoutcome_curriculum_id_856a4c62` | no | c | `curriculum_id` | 1 | 4096 |
| application | `core_learningoutcome` | `sqlite_autoindex_core_learningoutcome_1` | yes | u | `curriculum_id`, `code` | 1 | 4096 |
| application | `core_lopomapping` | `core_lopomapping_program_outcome_id_757c9376` | no | c | `program_outcome_id` | 1 | 4096 |
| application | `core_lopomapping` | `core_lopomapping_learning_outcome_id_40bbe6c3` | no | c | `learning_outcome_id` | 1 | 4096 |
| application | `core_lopomapping` | `sqlite_autoindex_core_lopomapping_1` | yes | u | `learning_outcome_id`, `program_outcome_id` | 1 | 4096 |
| application | `core_poframework` | `core_poframework_program_id_867444d4` | no | c | `program_id` | 1 | 4096 |
| application | `core_poframework` | `sqlite_autoindex_core_poframework_1` | yes | u | `program_id`, `version_number` | 1 | 4096 |
| application | `core_program` | `sqlite_autoindex_core_program_1` | yes | u | `code` | 1 | 4096 |
| application | `core_programoutcome` | `core_programoutcome_framework_id_e5357323` | no | c | `framework_id` | 1 | 4096 |
| application | `core_programoutcome` | `sqlite_autoindex_core_programoutcome_1` | yes | u | `framework_id`, `code` | 1 | 4096 |
| application | `core_student` | `core_student_program_id_4836c078` | no | c | `program_id` | 1 | 4096 |
| application | `core_student` | `sqlite_autoindex_core_student_2` | yes | u | `user_id` | 1 | 4096 |
| application | `core_student` | `sqlite_autoindex_core_student_1` | yes | u | `student_number` | 1 | 4096 |
| Django infrastructure | `django_admin_log` | `django_admin_log_user_id_c564eba6` | no | c | `user_id` | 1 | 4096 |
| Django infrastructure | `django_admin_log` | `django_admin_log_content_type_id_c4bce8eb` | no | c | `content_type_id` | 1 | 4096 |
| Django infrastructure | `django_content_type` | `django_content_type_app_label_model_76bd3d3b_uniq` | yes | c | `app_label`, `model` | 1 | 4096 |
| Django infrastructure | `django_session` | `django_session_expire_date_a5c62663` | no | c | `expire_date` | 1 | 4096 |
| Django infrastructure | `django_session` | `sqlite_autoindex_django_session_1` | yes | pk | `session_key` | 1 | 4096 |

Application tables: 37 indexes, 17 unique and 20 non-unique.
