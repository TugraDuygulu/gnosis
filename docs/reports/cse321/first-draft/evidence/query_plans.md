# Query plans for the largest measured class

Source `ed18a985a675ca502c38f84fd60de9d3108ec8dd`, fixture v1. `EXPLAIN QUERY PLAN` for each distinct SELECT statement issued by the endpoint, most frequent first. `SEARCH … USING INDEX` reads an index; `SCAN` reads a whole table or index.

## `overview_html` at 350 students

**2×** `SELECT %s AS "a" FROM "auth_group" INNER JOIN "auth_user_groups" ON ("auth_group"."id" = "auth_user_groups"."group_id") WHERE ("auth_user_groups"."user_id" = %s AND "auth_group"."name" = %s) LIMIT 1`

- SEARCH auth_group USING COVERING INDEX sqlite_autoindex_auth_group_1 (name=?)
- SEARCH auth_user_groups USING COVERING INDEX auth_user_groups_user_id_group_id_94350c0c_uniq (user_id=? AND group_id=?)

**2×** `SELECT %s AS "a" FROM "core_instructor" WHERE "core_instructor"."user_id" = %s LIMIT 1`

- SEARCH core_instructor USING COVERING INDEX sqlite_autoindex_core_instructor_2 (user_id=?)

**2×** `SELECT %s AS "a" FROM "core_student" WHERE "core_student"."user_id" = %s LIMIT 1`

- SEARCH core_student USING COVERING INDEX sqlite_autoindex_core_student_2 (user_id=?)

**2×** `SELECT "core_poframework"."id", "core_poframework"."program_id", "core_poframework"."version_number", "core_poframework"."status" FROM "core_poframework" WHERE "core_poframework"."id" = %s LIMIT 21`

- SEARCH core_poframework USING INTEGER PRIMARY KEY (rowid=?)

**1×** `SELECT "django_session"."session_key", "django_session"."session_data", "django_session"."expire_date" FROM "django_session" WHERE ("django_session"."expire_date" > %s AND "django_session"."session_key" = %s) LIMIT 21`

- SEARCH django_session USING INDEX sqlite_autoindex_django_session_1 (session_key=?)

**1×** `SELECT "auth_user"."id", "auth_user"."password", "auth_user"."last_login", "auth_user"."is_superuser", "auth_user"."username", "auth_user"."first_name", "auth_user"."last_name", "auth_user"."email", "auth_user"."is_staff", "auth_user"."is_active", "auth_user"."date_joined" FROM "auth_user" WHERE "au…`

- SEARCH auth_user USING INTEGER PRIMARY KEY (rowid=?)

**1×** `SELECT "core_student"."id", "core_student"."user_id", "core_student"."program_id", "core_student"."student_number", "core_student"."full_name" FROM "core_student" WHERE "core_student"."program_id" = %s ORDER BY "core_student"."full_name" ASC, "core_student"."id" ASC LIMIT 501`

- SEARCH core_student USING INDEX core_student_program_id_4836c078 (program_id=?)
- USE TEMP B-TREE FOR ORDER BY

**1×** `SELECT "core_programoutcome"."id", "core_programoutcome"."framework_id", "core_programoutcome"."code", "core_programoutcome"."description" FROM "core_programoutcome" WHERE "core_programoutcome"."framework_id" = %s LIMIT 26`

- SEARCH core_programoutcome USING INDEX core_programoutcome_framework_id_e5357323 (framework_id=?)

**1×** `SELECT COUNT(*) AS "__count" FROM "core_enrollment" INNER JOIN "core_courseoffering" ON ("core_enrollment"."offering_id" = "core_courseoffering"."id") WHERE ("core_courseoffering"."po_framework_id" = %s AND "core_enrollment"."status" = %s AND "core_enrollment"."student_id" IN (%s, …))`

- SEARCH core_courseoffering USING COVERING INDEX core_courseoffering_po_framework_id_9729f169 (po_framework_id=?)
- SEARCH core_enrollment USING INDEX sqlite_autoindex_core_enrollment_1 (student_id=? AND offering_id=?)

**1×** `SELECT %s AS "a" FROM "core_enrollment" INNER JOIN "core_courseoffering" ON ("core_enrollment"."offering_id" = "core_courseoffering"."id") INNER JOIN "core_coursecurriculum" ON ("core_courseoffering"."curriculum_id" = "core_coursecurriculum"."id") WHERE ("core_courseoffering"."po_framework_id" = %s …`

- SEARCH core_courseoffering USING INDEX core_courseoffering_po_framework_id_9729f169 (po_framework_id=?)
- SEARCH core_coursecurriculum USING INTEGER PRIMARY KEY (rowid=?)
- SEARCH core_enrollment USING INDEX sqlite_autoindex_core_enrollment_1 (student_id=? AND offering_id=?)

**1×** `SELECT "core_enrollment"."id", "core_enrollment"."student_id", "core_enrollment"."offering_id", "core_enrollment"."status", "core_courseoffering"."id", "core_courseoffering"."course_id", "core_courseoffering"."curriculum_id", "core_courseoffering"."instructor_id", "core_courseoffering"."po_framework…`

- SEARCH core_poframework USING INTEGER PRIMARY KEY (rowid=?)
- SEARCH core_courseoffering USING INDEX core_courseoffering_po_framework_id_9729f169 (po_framework_id=?)
- SEARCH core_course USING INTEGER PRIMARY KEY (rowid=?)
- SEARCH core_coursecurriculum USING INTEGER PRIMARY KEY (rowid=?)
- SEARCH core_enrollment USING INDEX sqlite_autoindex_core_enrollment_1 (student_id=? AND offering_id=?)
- USE TEMP B-TREE FOR ORDER BY

**1×** `SELECT "core_coursepocontribution"."program_outcome_id" AS "program_outcome_id", "core_coursepocontribution"."curriculum_id" AS "curriculum_id", "core_coursepocontribution"."weight" AS "weight" FROM "core_coursepocontribution" WHERE ("core_coursepocontribution"."curriculum_id" IN (SELECT "U1"."curri…`

- SEARCH core_coursepocontribution USING INDEX sqlite_autoindex_core_coursepocontribution_1 (curriculum_id=? AND program_outcome_id=?)
- LIST SUBQUERY 1
- SEARCH U1 USING INDEX core_courseoffering_po_framework_id_9729f169 (po_framework_id=?)
- SEARCH U0 USING INDEX sqlite_autoindex_core_enrollment_1 (student_id=? AND offering_id=?)

**1×** `SELECT "core_lopomapping"."id", "core_lopomapping"."learning_outcome_id", "core_lopomapping"."program_outcome_id", "core_lopomapping"."strength", "core_learningoutcome"."id", "core_learningoutcome"."curriculum_id", "core_learningoutcome"."code", "core_learningoutcome"."description" FROM "core_lopoma…`

- SEARCH core_lopomapping USING INDEX core_lopomapping_program_outcome_id_757c9376 (program_outcome_id=?)
- SEARCH core_learningoutcome USING INTEGER PRIMARY KEY (rowid=?)
- LIST SUBQUERY 1
- SEARCH U1 USING INDEX core_courseoffering_po_framework_id_9729f169 (po_framework_id=?)
- SEARCH U0 USING INDEX sqlite_autoindex_core_enrollment_1 (student_id=? AND offering_id=?)
- CREATE BLOOM FILTER
- USE TEMP B-TREE FOR ORDER BY

**1×** `SELECT "core_assessmentlomapping"."id", "core_assessmentlomapping"."assessment_id", "core_assessmentlomapping"."learning_outcome_id", "core_assessmentlomapping"."weight", "core_assessment"."id", "core_assessment"."offering_id", "core_assessment"."name", "core_assessment"."max_score", "core_assessmen…`

- SEARCH core_assessmentlomapping USING INDEX core_assessmentlomapping_learning_outcome_id_7c0a66b7 (learning_outcome_id=?)
- LIST SUBQUERY 3
- SEARCH V0 USING INDEX core_lopomapping_program_outcome_id_757c9376 (program_outcome_id=?)
- SEARCH V1 USING INTEGER PRIMARY KEY (rowid=?)
- LIST SUBQUERY 2
- SEARCH U1 USING INDEX core_courseoffering_po_framework_id_9729f169 (po_framework_id=?)
- SEARCH U0 USING INDEX sqlite_autoindex_core_enrollment_1 (student_id=? AND offering_id=?)
- CREATE BLOOM FILTER
- SEARCH core_assessment USING INTEGER PRIMARY KEY (rowid=?)
- LIST SUBQUERY 1
- SEARCH U1 USING COVERING INDEX core_courseoffering_po_framework_id_9729f169 (po_framework_id=?)
- SEARCH U0 USING INDEX sqlite_autoindex_core_enrollment_1 (student_id=? AND offering_id=?)
- CREATE BLOOM FILTER
- USE TEMP B-TREE FOR ORDER BY

**1×** `SELECT "core_grade"."enrollment_id" AS "enrollment_id", "core_grade"."assessment_id" AS "assessment_id", "core_grade"."score" AS "score" FROM "core_grade" WHERE ("core_grade"."assessment_id" IN (SELECT "W0"."assessment_id" AS "assessment_id" FROM "core_assessmentlomapping" "W0" INNER JOIN "core_asse…`

- SEARCH core_grade USING INDEX sqlite_autoindex_core_grade_1 (enrollment_id=? AND assessment_id=?)
- LIST SUBQUERY 5
- SEARCH U1 USING COVERING INDEX core_courseoffering_po_framework_id_9729f169 (po_framework_id=?)
- SEARCH U0 USING INDEX sqlite_autoindex_core_enrollment_1 (student_id=? AND offering_id=?)
- LIST SUBQUERY 4
- SEARCH W0 USING INDEX core_assessmentlomapping_learning_outcome_id_7c0a66b7 (learning_outcome_id=?)
- LIST SUBQUERY 3
- SEARCH V0 USING INDEX core_lopomapping_program_outcome_id_757c9376 (program_outcome_id=?)
- SEARCH V1 USING INTEGER PRIMARY KEY (rowid=?)
- LIST SUBQUERY 2
- SEARCH U1 USING INDEX core_courseoffering_po_framework_id_9729f169 (po_framework_id=?)
- SEARCH U0 USING INDEX sqlite_autoindex_core_enrollment_1 (student_id=? AND offering_id=?)
- CREATE BLOOM FILTER
- SEARCH W1 USING INTEGER PRIMARY KEY (rowid=?)
- LIST SUBQUERY 1
- SEARCH U1 USING COVERING INDEX core_courseoffering_po_framework_id_9729f169 (po_framework_id=?)
- SEARCH U0 USING INDEX sqlite_autoindex_core_enrollment_1 (student_id=? AND offering_id=?)
- CREATE BLOOM FILTER

**1×** `SELECT "core_courseoffering"."id", "core_courseoffering"."course_id", "core_courseoffering"."curriculum_id", "core_courseoffering"."instructor_id", "core_courseoffering"."po_framework_id", "core_courseoffering"."year", "core_courseoffering"."term", "core_courseoffering"."section", "core_courseofferi…`

- SEARCH core_poframework USING INTEGER PRIMARY KEY (rowid=?)
- SEARCH core_courseoffering USING INDEX core_courseoffering_po_framework_id_9729f169 (po_framework_id=?)
- SEARCH core_course USING INTEGER PRIMARY KEY (rowid=?)
- SEARCH core_coursecurriculum USING COVERING INDEX core_coursecurriculum_course_id_18a1867e (course_id=? AND rowid=?)
- SEARCH core_instructor USING INTEGER PRIMARY KEY (rowid=?)
- USE TEMP B-TREE FOR ORDER BY

**1×** `SELECT COUNT(*) AS "__count" FROM "core_enrollment" INNER JOIN "core_student" ON ("core_enrollment"."student_id" = "core_student"."id") WHERE ("core_enrollment"."offering_id" = %s AND "core_enrollment"."status" = %s AND "core_student"."program_id" = %s)`

- SEARCH core_enrollment USING INDEX core_enrollment_offering_id_3bc3e4fc (offering_id=?)
- SEARCH core_student USING COVERING INDEX core_student_program_id_4836c078 (program_id=? AND rowid=?)

**1×** `SELECT COUNT(*) AS "__count" FROM "core_assessment" WHERE "core_assessment"."offering_id" = %s`

- SEARCH core_assessment USING COVERING INDEX core_assessment_offering_id_3e279ed1 (offering_id=?)

**1×** `SELECT COUNT(*) AS "__count" FROM "core_grade" INNER JOIN "core_assessment" ON ("core_grade"."assessment_id" = "core_assessment"."id") WHERE ("core_assessment"."offering_id" = %s AND "core_grade"."enrollment_id" IN (SELECT "U0"."id" FROM "core_enrollment" "U0" INNER JOIN "core_student" "U2" ON ("U0"…`

- SEARCH core_assessment USING COVERING INDEX core_assessment_offering_id_3e279ed1 (offering_id=?)
- SEARCH core_grade USING INDEX sqlite_autoindex_core_grade_1 (enrollment_id=? AND assessment_id=?)
- LIST SUBQUERY 1
- SEARCH U0 USING INDEX core_enrollment_offering_id_3bc3e4fc (offering_id=?)
- SEARCH U2 USING COVERING INDEX core_student_program_id_4836c078 (program_id=? AND rowid=?)

**1×** `SELECT "core_poframework"."id", "core_poframework"."program_id", "core_poframework"."version_number", "core_poframework"."status", "core_program"."id", "core_program"."code", "core_program"."name" FROM "core_poframework" INNER JOIN "core_program" ON ("core_poframework"."program_id" = "core_program".…`

- SCAN core_program USING INDEX sqlite_autoindex_core_program_1
- SEARCH core_poframework USING INDEX sqlite_autoindex_core_poframework_1 (program_id=?)

**1×** `SELECT "core_courseoffering"."id", "core_courseoffering"."course_id", "core_courseoffering"."curriculum_id", "core_courseoffering"."instructor_id", "core_courseoffering"."po_framework_id", "core_courseoffering"."year", "core_courseoffering"."term", "core_courseoffering"."section", "core_courseofferi…`

- SEARCH core_poframework USING INTEGER PRIMARY KEY (rowid=?)
- SEARCH core_courseoffering USING INDEX core_courseoffering_po_framework_id_9729f169 (po_framework_id=?)
- SEARCH core_course USING INTEGER PRIMARY KEY (rowid=?)
- SEARCH core_coursecurriculum USING COVERING INDEX core_coursecurriculum_course_id_18a1867e (course_id=? AND rowid=?)
- USE TEMP B-TREE FOR ORDER BY

**1×** `SELECT "core_program"."id", "core_program"."code", "core_program"."name" FROM "core_program" WHERE "core_program"."id" = %s LIMIT 21`

- SEARCH core_program USING INTEGER PRIMARY KEY (rowid=?)

## `overview_csv` at 350 students

**2×** `SELECT %s AS "a" FROM "auth_group" INNER JOIN "auth_user_groups" ON ("auth_group"."id" = "auth_user_groups"."group_id") WHERE ("auth_user_groups"."user_id" = %s AND "auth_group"."name" = %s) LIMIT 1`

- SEARCH auth_group USING COVERING INDEX sqlite_autoindex_auth_group_1 (name=?)
- SEARCH auth_user_groups USING COVERING INDEX auth_user_groups_user_id_group_id_94350c0c_uniq (user_id=? AND group_id=?)

**2×** `SELECT %s AS "a" FROM "core_instructor" WHERE "core_instructor"."user_id" = %s LIMIT 1`

- SEARCH core_instructor USING COVERING INDEX sqlite_autoindex_core_instructor_2 (user_id=?)

**2×** `SELECT %s AS "a" FROM "core_student" WHERE "core_student"."user_id" = %s LIMIT 1`

- SEARCH core_student USING COVERING INDEX sqlite_autoindex_core_student_2 (user_id=?)

**1×** `SELECT "django_session"."session_key", "django_session"."session_data", "django_session"."expire_date" FROM "django_session" WHERE ("django_session"."expire_date" > %s AND "django_session"."session_key" = %s) LIMIT 21`

- SEARCH django_session USING INDEX sqlite_autoindex_django_session_1 (session_key=?)

**1×** `SELECT "auth_user"."id", "auth_user"."password", "auth_user"."last_login", "auth_user"."is_superuser", "auth_user"."username", "auth_user"."first_name", "auth_user"."last_name", "auth_user"."email", "auth_user"."is_staff", "auth_user"."is_active", "auth_user"."date_joined" FROM "auth_user" WHERE "au…`

- SEARCH auth_user USING INTEGER PRIMARY KEY (rowid=?)

**1×** `SELECT "core_poframework"."id", "core_poframework"."program_id", "core_poframework"."version_number", "core_poframework"."status" FROM "core_poframework" WHERE "core_poframework"."id" = %s LIMIT 21`

- SEARCH core_poframework USING INTEGER PRIMARY KEY (rowid=?)

**1×** `SELECT "core_student"."id", "core_student"."user_id", "core_student"."program_id", "core_student"."student_number", "core_student"."full_name" FROM "core_student" WHERE "core_student"."program_id" = %s ORDER BY "core_student"."full_name" ASC, "core_student"."id" ASC LIMIT 501`

- SEARCH core_student USING INDEX core_student_program_id_4836c078 (program_id=?)
- USE TEMP B-TREE FOR ORDER BY

**1×** `SELECT "core_programoutcome"."id", "core_programoutcome"."framework_id", "core_programoutcome"."code", "core_programoutcome"."description" FROM "core_programoutcome" WHERE "core_programoutcome"."framework_id" = %s LIMIT 26`

- SEARCH core_programoutcome USING INDEX core_programoutcome_framework_id_e5357323 (framework_id=?)

**1×** `SELECT COUNT(*) AS "__count" FROM "core_enrollment" INNER JOIN "core_courseoffering" ON ("core_enrollment"."offering_id" = "core_courseoffering"."id") WHERE ("core_courseoffering"."po_framework_id" = %s AND "core_enrollment"."status" = %s AND "core_enrollment"."student_id" IN (%s, …))`

- SEARCH core_courseoffering USING COVERING INDEX core_courseoffering_po_framework_id_9729f169 (po_framework_id=?)
- SEARCH core_enrollment USING INDEX sqlite_autoindex_core_enrollment_1 (student_id=? AND offering_id=?)

**1×** `SELECT %s AS "a" FROM "core_enrollment" INNER JOIN "core_courseoffering" ON ("core_enrollment"."offering_id" = "core_courseoffering"."id") INNER JOIN "core_coursecurriculum" ON ("core_courseoffering"."curriculum_id" = "core_coursecurriculum"."id") WHERE ("core_courseoffering"."po_framework_id" = %s …`

- SEARCH core_courseoffering USING INDEX core_courseoffering_po_framework_id_9729f169 (po_framework_id=?)
- SEARCH core_coursecurriculum USING INTEGER PRIMARY KEY (rowid=?)
- SEARCH core_enrollment USING INDEX sqlite_autoindex_core_enrollment_1 (student_id=? AND offering_id=?)

**1×** `SELECT "core_enrollment"."id", "core_enrollment"."student_id", "core_enrollment"."offering_id", "core_enrollment"."status", "core_courseoffering"."id", "core_courseoffering"."course_id", "core_courseoffering"."curriculum_id", "core_courseoffering"."instructor_id", "core_courseoffering"."po_framework…`

- SEARCH core_poframework USING INTEGER PRIMARY KEY (rowid=?)
- SEARCH core_courseoffering USING INDEX core_courseoffering_po_framework_id_9729f169 (po_framework_id=?)
- SEARCH core_course USING INTEGER PRIMARY KEY (rowid=?)
- SEARCH core_coursecurriculum USING INTEGER PRIMARY KEY (rowid=?)
- SEARCH core_enrollment USING INDEX sqlite_autoindex_core_enrollment_1 (student_id=? AND offering_id=?)
- USE TEMP B-TREE FOR ORDER BY

**1×** `SELECT "core_coursepocontribution"."program_outcome_id" AS "program_outcome_id", "core_coursepocontribution"."curriculum_id" AS "curriculum_id", "core_coursepocontribution"."weight" AS "weight" FROM "core_coursepocontribution" WHERE ("core_coursepocontribution"."curriculum_id" IN (SELECT "U1"."curri…`

- SEARCH core_coursepocontribution USING INDEX sqlite_autoindex_core_coursepocontribution_1 (curriculum_id=? AND program_outcome_id=?)
- LIST SUBQUERY 1
- SEARCH U1 USING INDEX core_courseoffering_po_framework_id_9729f169 (po_framework_id=?)
- SEARCH U0 USING INDEX sqlite_autoindex_core_enrollment_1 (student_id=? AND offering_id=?)

**1×** `SELECT "core_lopomapping"."id", "core_lopomapping"."learning_outcome_id", "core_lopomapping"."program_outcome_id", "core_lopomapping"."strength", "core_learningoutcome"."id", "core_learningoutcome"."curriculum_id", "core_learningoutcome"."code", "core_learningoutcome"."description" FROM "core_lopoma…`

- SEARCH core_lopomapping USING INDEX core_lopomapping_program_outcome_id_757c9376 (program_outcome_id=?)
- SEARCH core_learningoutcome USING INTEGER PRIMARY KEY (rowid=?)
- LIST SUBQUERY 1
- SEARCH U1 USING INDEX core_courseoffering_po_framework_id_9729f169 (po_framework_id=?)
- SEARCH U0 USING INDEX sqlite_autoindex_core_enrollment_1 (student_id=? AND offering_id=?)
- CREATE BLOOM FILTER
- USE TEMP B-TREE FOR ORDER BY

**1×** `SELECT "core_assessmentlomapping"."id", "core_assessmentlomapping"."assessment_id", "core_assessmentlomapping"."learning_outcome_id", "core_assessmentlomapping"."weight", "core_assessment"."id", "core_assessment"."offering_id", "core_assessment"."name", "core_assessment"."max_score", "core_assessmen…`

- SEARCH core_assessmentlomapping USING INDEX core_assessmentlomapping_learning_outcome_id_7c0a66b7 (learning_outcome_id=?)
- LIST SUBQUERY 3
- SEARCH V0 USING INDEX core_lopomapping_program_outcome_id_757c9376 (program_outcome_id=?)
- SEARCH V1 USING INTEGER PRIMARY KEY (rowid=?)
- LIST SUBQUERY 2
- SEARCH U1 USING INDEX core_courseoffering_po_framework_id_9729f169 (po_framework_id=?)
- SEARCH U0 USING INDEX sqlite_autoindex_core_enrollment_1 (student_id=? AND offering_id=?)
- CREATE BLOOM FILTER
- SEARCH core_assessment USING INTEGER PRIMARY KEY (rowid=?)
- LIST SUBQUERY 1
- SEARCH U1 USING COVERING INDEX core_courseoffering_po_framework_id_9729f169 (po_framework_id=?)
- SEARCH U0 USING INDEX sqlite_autoindex_core_enrollment_1 (student_id=? AND offering_id=?)
- CREATE BLOOM FILTER
- USE TEMP B-TREE FOR ORDER BY

**1×** `SELECT "core_grade"."enrollment_id" AS "enrollment_id", "core_grade"."assessment_id" AS "assessment_id", "core_grade"."score" AS "score" FROM "core_grade" WHERE ("core_grade"."assessment_id" IN (SELECT "W0"."assessment_id" AS "assessment_id" FROM "core_assessmentlomapping" "W0" INNER JOIN "core_asse…`

- SEARCH core_grade USING INDEX sqlite_autoindex_core_grade_1 (enrollment_id=? AND assessment_id=?)
- LIST SUBQUERY 5
- SEARCH U1 USING COVERING INDEX core_courseoffering_po_framework_id_9729f169 (po_framework_id=?)
- SEARCH U0 USING INDEX sqlite_autoindex_core_enrollment_1 (student_id=? AND offering_id=?)
- LIST SUBQUERY 4
- SEARCH W0 USING INDEX core_assessmentlomapping_learning_outcome_id_7c0a66b7 (learning_outcome_id=?)
- LIST SUBQUERY 3
- SEARCH V0 USING INDEX core_lopomapping_program_outcome_id_757c9376 (program_outcome_id=?)
- SEARCH V1 USING INTEGER PRIMARY KEY (rowid=?)
- LIST SUBQUERY 2
- SEARCH U1 USING INDEX core_courseoffering_po_framework_id_9729f169 (po_framework_id=?)
- SEARCH U0 USING INDEX sqlite_autoindex_core_enrollment_1 (student_id=? AND offering_id=?)
- CREATE BLOOM FILTER
- SEARCH W1 USING INTEGER PRIMARY KEY (rowid=?)
- LIST SUBQUERY 1
- SEARCH U1 USING COVERING INDEX core_courseoffering_po_framework_id_9729f169 (po_framework_id=?)
- SEARCH U0 USING INDEX sqlite_autoindex_core_enrollment_1 (student_id=? AND offering_id=?)
- CREATE BLOOM FILTER

## `offering_report_html` at 350 students

**2×** `SELECT %s AS "a" FROM "auth_group" INNER JOIN "auth_user_groups" ON ("auth_group"."id" = "auth_user_groups"."group_id") WHERE ("auth_user_groups"."user_id" = %s AND "auth_group"."name" = %s) LIMIT 1`

- SEARCH auth_group USING COVERING INDEX sqlite_autoindex_auth_group_1 (name=?)
- SEARCH auth_user_groups USING COVERING INDEX auth_user_groups_user_id_group_id_94350c0c_uniq (user_id=? AND group_id=?)

**2×** `SELECT %s AS "a" FROM "core_instructor" WHERE "core_instructor"."user_id" = %s LIMIT 1`

- SEARCH core_instructor USING COVERING INDEX sqlite_autoindex_core_instructor_2 (user_id=?)

**2×** `SELECT %s AS "a" FROM "core_student" WHERE "core_student"."user_id" = %s LIMIT 1`

- SEARCH core_student USING COVERING INDEX sqlite_autoindex_core_student_2 (user_id=?)

**1×** `SELECT "django_session"."session_key", "django_session"."session_data", "django_session"."expire_date" FROM "django_session" WHERE ("django_session"."expire_date" > %s AND "django_session"."session_key" = %s) LIMIT 21`

- SEARCH django_session USING INDEX sqlite_autoindex_django_session_1 (session_key=?)

**1×** `SELECT "auth_user"."id", "auth_user"."password", "auth_user"."last_login", "auth_user"."is_superuser", "auth_user"."username", "auth_user"."first_name", "auth_user"."last_name", "auth_user"."email", "auth_user"."is_staff", "auth_user"."is_active", "auth_user"."date_joined" FROM "auth_user" WHERE "au…`

- SEARCH auth_user USING INTEGER PRIMARY KEY (rowid=?)

**1×** `SELECT "core_courseoffering"."id", "core_courseoffering"."course_id", "core_courseoffering"."curriculum_id", "core_courseoffering"."instructor_id", "core_courseoffering"."po_framework_id", "core_courseoffering"."year", "core_courseoffering"."term", "core_courseoffering"."section", "core_courseofferi…`

- SEARCH core_courseoffering USING INTEGER PRIMARY KEY (rowid=?)
- SEARCH core_instructor USING COVERING INDEX sqlite_autoindex_core_instructor_2 (user_id=? AND rowid=?)
- SEARCH core_course USING INTEGER PRIMARY KEY (rowid=?)
- SEARCH core_coursecurriculum USING COVERING INDEX core_coursecurriculum_course_id_18a1867e (course_id=? AND rowid=?)
- SEARCH core_poframework USING INTEGER PRIMARY KEY (rowid=?)
- CORRELATED SCALAR SUBQUERY 1
- SEARCH U0 USING INDEX core_enrollment_offering_id_3bc3e4fc (offering_id=?)
- SEARCH U2 USING INTEGER PRIMARY KEY (rowid=?)

**1×** `SELECT "core_student"."id", "core_student"."user_id", "core_student"."program_id", "core_student"."student_number", "core_student"."full_name" FROM "core_student" INNER JOIN "core_enrollment" ON ("core_student"."id" = "core_enrollment"."student_id") WHERE ("core_enrollment"."offering_id" = %s AND "c…`

- SEARCH core_enrollment USING INDEX core_enrollment_offering_id_3bc3e4fc (offering_id=?)
- SEARCH core_student USING INTEGER PRIMARY KEY (rowid=?)
- USE TEMP B-TREE FOR ORDER BY

**1×** `SELECT "core_programoutcome"."id", "core_programoutcome"."framework_id", "core_programoutcome"."code", "core_programoutcome"."description" FROM "core_programoutcome" WHERE "core_programoutcome"."framework_id" = %s LIMIT 26`

- SEARCH core_programoutcome USING INDEX core_programoutcome_framework_id_e5357323 (framework_id=?)

**1×** `SELECT COUNT(*) AS "__count" FROM "core_enrollment" INNER JOIN "core_courseoffering" ON ("core_enrollment"."offering_id" = "core_courseoffering"."id") WHERE ("core_courseoffering"."po_framework_id" = %s AND "core_enrollment"."status" = %s AND "core_enrollment"."student_id" IN (%s, …) AND "core_enrol…`

- SEARCH core_courseoffering USING COVERING INDEX core_courseoffering_po_framework_id_9729f169 (po_framework_id=? AND rowid=?)
- SEARCH core_enrollment USING INDEX sqlite_autoindex_core_enrollment_1 (student_id=? AND offering_id=?)

**1×** `SELECT %s AS "a" FROM "core_enrollment" INNER JOIN "core_courseoffering" ON ("core_enrollment"."offering_id" = "core_courseoffering"."id") INNER JOIN "core_coursecurriculum" ON ("core_courseoffering"."curriculum_id" = "core_coursecurriculum"."id") WHERE ("core_courseoffering"."po_framework_id" = %s …`

- SEARCH core_courseoffering USING INTEGER PRIMARY KEY (rowid=?)
- SEARCH core_coursecurriculum USING INTEGER PRIMARY KEY (rowid=?)
- SEARCH core_enrollment USING INDEX sqlite_autoindex_core_enrollment_1 (student_id=? AND offering_id=?)

**1×** `SELECT "core_enrollment"."id", "core_enrollment"."student_id", "core_enrollment"."offering_id", "core_enrollment"."status", "core_courseoffering"."id", "core_courseoffering"."course_id", "core_courseoffering"."curriculum_id", "core_courseoffering"."instructor_id", "core_courseoffering"."po_framework…`

- SEARCH core_courseoffering USING INTEGER PRIMARY KEY (rowid=?)
- SEARCH core_poframework USING INTEGER PRIMARY KEY (rowid=?)
- SEARCH core_course USING INTEGER PRIMARY KEY (rowid=?)
- SEARCH core_coursecurriculum USING INTEGER PRIMARY KEY (rowid=?)
- SEARCH core_enrollment USING INDEX core_enrollment_offering_id_3bc3e4fc (offering_id=?)

**1×** `SELECT "core_lopomapping"."id", "core_lopomapping"."learning_outcome_id", "core_lopomapping"."program_outcome_id", "core_lopomapping"."strength", "core_learningoutcome"."id", "core_learningoutcome"."curriculum_id", "core_learningoutcome"."code", "core_learningoutcome"."description" FROM "core_lopoma…`

- SEARCH core_lopomapping USING INDEX core_lopomapping_program_outcome_id_757c9376 (program_outcome_id=?)
- SEARCH core_learningoutcome USING INTEGER PRIMARY KEY (rowid=?)
- LIST SUBQUERY 1
- SEARCH U1 USING INTEGER PRIMARY KEY (rowid=?)
- SEARCH U0 USING INDEX sqlite_autoindex_core_enrollment_1 (student_id=? AND offering_id=?)
- CREATE BLOOM FILTER
- USE TEMP B-TREE FOR ORDER BY

**1×** `SELECT "core_assessmentlomapping"."id", "core_assessmentlomapping"."assessment_id", "core_assessmentlomapping"."learning_outcome_id", "core_assessmentlomapping"."weight", "core_assessment"."id", "core_assessment"."offering_id", "core_assessment"."name", "core_assessment"."max_score", "core_assessmen…`

- SEARCH core_assessmentlomapping USING INDEX core_assessmentlomapping_learning_outcome_id_7c0a66b7 (learning_outcome_id=?)
- LIST SUBQUERY 3
- SEARCH V0 USING INDEX core_lopomapping_program_outcome_id_757c9376 (program_outcome_id=?)
- SEARCH V1 USING INTEGER PRIMARY KEY (rowid=?)
- LIST SUBQUERY 2
- SEARCH U1 USING INTEGER PRIMARY KEY (rowid=?)
- SEARCH U0 USING INDEX sqlite_autoindex_core_enrollment_1 (student_id=? AND offering_id=?)
- CREATE BLOOM FILTER
- SEARCH core_assessment USING INTEGER PRIMARY KEY (rowid=?)
- LIST SUBQUERY 1
- SEARCH U1 USING COVERING INDEX core_courseoffering_po_framework_id_9729f169 (po_framework_id=? AND rowid=?)
- SEARCH U0 USING INDEX sqlite_autoindex_core_enrollment_1 (student_id=? AND offering_id=?)
- CREATE BLOOM FILTER
- USE TEMP B-TREE FOR ORDER BY

**1×** `SELECT "core_grade"."enrollment_id" AS "enrollment_id", "core_grade"."assessment_id" AS "assessment_id", "core_grade"."score" AS "score" FROM "core_grade" WHERE ("core_grade"."assessment_id" IN (SELECT "W0"."assessment_id" AS "assessment_id" FROM "core_assessmentlomapping" "W0" INNER JOIN "core_asse…`

- SEARCH core_grade USING INDEX sqlite_autoindex_core_grade_1 (enrollment_id=? AND assessment_id=?)
- LIST SUBQUERY 5
- SEARCH U1 USING COVERING INDEX core_courseoffering_po_framework_id_9729f169 (po_framework_id=? AND rowid=?)
- SEARCH U0 USING INDEX sqlite_autoindex_core_enrollment_1 (student_id=? AND offering_id=?)
- LIST SUBQUERY 4
- SEARCH W0 USING INDEX core_assessmentlomapping_learning_outcome_id_7c0a66b7 (learning_outcome_id=?)
- LIST SUBQUERY 3
- SEARCH V0 USING INDEX core_lopomapping_program_outcome_id_757c9376 (program_outcome_id=?)
- SEARCH V1 USING INTEGER PRIMARY KEY (rowid=?)
- LIST SUBQUERY 2
- SEARCH U1 USING INTEGER PRIMARY KEY (rowid=?)
- SEARCH U0 USING INDEX sqlite_autoindex_core_enrollment_1 (student_id=? AND offering_id=?)
- CREATE BLOOM FILTER
- SEARCH W1 USING INTEGER PRIMARY KEY (rowid=?)
- LIST SUBQUERY 1
- SEARCH U1 USING COVERING INDEX core_courseoffering_po_framework_id_9729f169 (po_framework_id=? AND rowid=?)
- SEARCH U0 USING INDEX sqlite_autoindex_core_enrollment_1 (student_id=? AND offering_id=?)
- CREATE BLOOM FILTER

**1×** `SELECT "core_courseoffering"."id", "core_courseoffering"."course_id", "core_courseoffering"."curriculum_id", "core_courseoffering"."instructor_id", "core_courseoffering"."po_framework_id", "core_courseoffering"."year", "core_courseoffering"."term", "core_courseoffering"."section", "core_courseofferi…`

- SEARCH core_courseoffering USING INTEGER PRIMARY KEY (rowid=?)
- SEARCH core_course USING INTEGER PRIMARY KEY (rowid=?)
- SEARCH core_poframework USING INTEGER PRIMARY KEY (rowid=?) LEFT-JOIN
- SEARCH core_program USING INTEGER PRIMARY KEY (rowid=?) LEFT-JOIN

## `gradebook_get` at 350 students

**51×** `SELECT "core_assessment"."id", "core_assessment"."offering_id", "core_assessment"."name", "core_assessment"."max_score", "core_assessment"."course_grade_weight" FROM "core_assessment" WHERE "core_assessment"."offering_id" = %s ORDER BY "core_assessment"."id" ASC`

- SEARCH core_assessment USING INDEX core_assessment_offering_id_3e279ed1 (offering_id=?)

**50×** `SELECT "core_grade"."id", "core_grade"."enrollment_id", "core_grade"."assessment_id", "core_grade"."score", (SELECT "U0"."id" AS "pk" FROM "django_admin_log" "U0" WHERE ("U0"."content_type_id" = %s AND "U0"."object_repr" = %s) ORDER BY 1 DESC LIMIT 1) AS "last_edit" FROM "core_grade" WHERE "core_gra…`

- SEARCH core_grade USING INDEX core_grade_enrollment_id_022947b3 (enrollment_id=?)
- SCALAR SUBQUERY 1
- SEARCH U0 USING INDEX django_admin_log_content_type_id_c4bce8eb (content_type_id=?)

**1×** `SELECT "django_session"."session_key", "django_session"."session_data", "django_session"."expire_date" FROM "django_session" WHERE ("django_session"."expire_date" > %s AND "django_session"."session_key" = %s) LIMIT 21`

- SEARCH django_session USING INDEX sqlite_autoindex_django_session_1 (session_key=?)

**1×** `SELECT "auth_user"."id", "auth_user"."password", "auth_user"."last_login", "auth_user"."is_superuser", "auth_user"."username", "auth_user"."first_name", "auth_user"."last_name", "auth_user"."email", "auth_user"."is_staff", "auth_user"."is_active", "auth_user"."date_joined" FROM "auth_user" WHERE "au…`

- SEARCH auth_user USING INTEGER PRIMARY KEY (rowid=?)

**1×** `SELECT %s AS "a" FROM "auth_group" INNER JOIN "auth_user_groups" ON ("auth_group"."id" = "auth_user_groups"."group_id") WHERE ("auth_user_groups"."user_id" = %s AND "auth_group"."name" = %s) LIMIT 1`

- SEARCH auth_group USING COVERING INDEX sqlite_autoindex_auth_group_1 (name=?)
- SEARCH auth_user_groups USING COVERING INDEX auth_user_groups_user_id_group_id_94350c0c_uniq (user_id=? AND group_id=?)

**1×** `SELECT %s AS "a" FROM "core_instructor" WHERE "core_instructor"."user_id" = %s LIMIT 1`

- SEARCH core_instructor USING COVERING INDEX sqlite_autoindex_core_instructor_2 (user_id=?)

**1×** `SELECT %s AS "a" FROM "core_student" WHERE "core_student"."user_id" = %s LIMIT 1`

- SEARCH core_student USING COVERING INDEX sqlite_autoindex_core_student_2 (user_id=?)

**1×** `SELECT "core_courseoffering"."id", "core_courseoffering"."course_id", "core_courseoffering"."curriculum_id", "core_courseoffering"."instructor_id", "core_courseoffering"."po_framework_id", "core_courseoffering"."year", "core_courseoffering"."term", "core_courseoffering"."section", "core_courseofferi…`

- SEARCH core_courseoffering USING INTEGER PRIMARY KEY (rowid=?)
- SEARCH core_instructor USING INTEGER PRIMARY KEY (rowid=?)
- SEARCH core_course USING INTEGER PRIMARY KEY (rowid=?)

**1×** `SELECT COUNT(*) AS "__count" FROM "core_enrollment" WHERE "core_enrollment"."offering_id" = %s`

- SEARCH core_enrollment USING COVERING INDEX core_enrollment_offering_id_3bc3e4fc (offering_id=?)

**1×** `SELECT "core_enrollment"."id", "core_enrollment"."student_id", "core_enrollment"."offering_id", "core_enrollment"."status", "core_student"."id", "core_student"."user_id", "core_student"."program_id", "core_student"."student_number", "core_student"."full_name" FROM "core_enrollment" INNER JOIN "core_…`

- SEARCH core_enrollment USING INDEX core_enrollment_offering_id_3bc3e4fc (offering_id=?)
- SEARCH core_student USING INTEGER PRIMARY KEY (rowid=?)
- USE TEMP B-TREE FOR ORDER BY

## `search_name` at 350 students

**1×** `SELECT "django_session"."session_key", "django_session"."session_data", "django_session"."expire_date" FROM "django_session" WHERE ("django_session"."expire_date" > %s AND "django_session"."session_key" = %s) LIMIT 21`

- SEARCH django_session USING INDEX sqlite_autoindex_django_session_1 (session_key=?)

**1×** `SELECT "auth_user"."id", "auth_user"."password", "auth_user"."last_login", "auth_user"."is_superuser", "auth_user"."username", "auth_user"."first_name", "auth_user"."last_name", "auth_user"."email", "auth_user"."is_staff", "auth_user"."is_active", "auth_user"."date_joined" FROM "auth_user" WHERE "au…`

- SEARCH auth_user USING INTEGER PRIMARY KEY (rowid=?)

**1×** `SELECT %s AS "a" FROM "auth_group" INNER JOIN "auth_user_groups" ON ("auth_group"."id" = "auth_user_groups"."group_id") WHERE ("auth_user_groups"."user_id" = %s AND "auth_group"."name" = %s) LIMIT 1`

- SEARCH auth_group USING COVERING INDEX sqlite_autoindex_auth_group_1 (name=?)
- SEARCH auth_user_groups USING COVERING INDEX auth_user_groups_user_id_group_id_94350c0c_uniq (user_id=? AND group_id=?)

**1×** `SELECT %s AS "a" FROM "core_instructor" WHERE "core_instructor"."user_id" = %s LIMIT 1`

- SEARCH core_instructor USING COVERING INDEX sqlite_autoindex_core_instructor_2 (user_id=?)

**1×** `SELECT %s AS "a" FROM "core_student" WHERE "core_student"."user_id" = %s LIMIT 1`

- SEARCH core_student USING COVERING INDEX sqlite_autoindex_core_student_2 (user_id=?)

**1×** `SELECT "core_student"."id", "core_student"."user_id", "core_student"."program_id", "core_student"."student_number", "core_student"."full_name", COUNT("core_enrollment"."id") FILTER (WHERE "core_enrollment"."status" = %s) AS "active_courses", "core_program"."id", "core_program"."code", "core_program"…`

- SCAN core_student
- SEARCH core_program USING INTEGER PRIMARY KEY (rowid=?)
- SEARCH core_enrollment USING INDEX core_enrollment_student_id_e42e49b3 (student_id=?) LEFT-JOIN
- USE TEMP B-TREE FOR ORDER BY

**1×** `SELECT "core_poframework"."id", "core_poframework"."program_id", "core_poframework"."version_number", "core_poframework"."status" FROM "core_poframework" WHERE "core_poframework"."program_id" IN (%s)`

- SEARCH core_poframework USING INDEX core_poframework_program_id_867444d4 (program_id=?)
