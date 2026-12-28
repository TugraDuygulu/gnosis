# Academic accounts

Gnosis uses Django authentication. Active superusers administer the system.
An administrator designates coordinators through the `Gnosis Coordinators`
group. An instructor or student signs in with the user linked to their existing
academic record. Email addresses, student numbers and offering IDs do not grant
access.

| Role | Workspace access |
| --- | --- |
| Administrator | Academic management, native grading, grade history, all outcome reports and full Django Admin |
| Coordinator | Programs, courses, offerings, assignments, students, instructors, academic logins, enrollment, curriculum configuration, grade history, and program-wide results |
| Instructor | Assigned offerings only, including rosters, grading, CSV import, history, course evidence and class reports |
| Student | Own enrollments, grades, course LO/PO evidence and student-wide outcomes |

Only the assigned instructor can [import grades](grade_csv_import_guide.md).
Coordinators can inspect grades and history but cannot enter grades.
Administrators and coordinators can download student, class and program
reports as CSV. Instructors can export assigned classes and students can
export their own results.

Unlinked legacy staff retain broad directory access, including student and
program HTML reports. Registration, enrollment, grading and history require
`core.add_student`, `core.add_enrollment`, `core.change_grade` and
`core.view_grade` respectively. Legacy staff cannot export reports or open
the class report. Full Django Admin also requires staff status and applies
model permissions. Only superusers can manage users, groups and identity links
there. Review legacy staff permissions before working with real records.

Coordinators use **Academic management** to create a new dedicated login from
an existing instructor or student record. To link an already existing Django
user, a superuser can select that user on the academic record in full Admin.
Use an account without staff flags, group memberships or direct permissions.
Use a single academic role per account. Superusers always act as administrators.
Coordinators cannot change credentials for privileged or ambiguous logins.
Use a trusted channel to convey initial credentials. In **Manage login**,
**Disable login** clears the password and invalidates prior sessions. To
restore access, use **Reset password** and **Enable login**.

When a grader leaves, **deactivate the account** to end access and retain
attribution. Grade history uses Django Admin log entries tied to the user.
Deleting the user can remove those entries. See the [deactivation decision](https://github.com/TugraDuygulu/gnosis/issues/35#issuecomment-7459341453).

## Registration and enrollment

In **Students → Register student**, enter a full name, unique student number
and existing program. The form trims names and numbers, preserving case and
leading zeros. Registration creates the record. Use **Create login** separately.

On the student record, **Enroll in a course offering** starts an active
enrollment without grades. The form shows the offering status and rechecks
eligibility at save time. The curriculum must match the course and the
framework must belong to the student's program. The form excludes existing
enrollments and a second active offering of the same course in the same
framework. Different framework versions are separate. To withdraw or
reactivate an enrollment, an administrator or coordinator uses **Edit status**.
Reactivation must still satisfy these rules. The enrollment form itself
cannot reactivate a withdrawn record.

Under **Academic management**, coordinators can reassign an offering’s
instructor. **Open curriculum configuration** allows academic changes and
excludes account administration. Existing relationships are restricted.
Only superusers can delete records in curriculum configuration.

### Changing an assessment maximum

In full Django Admin and academic configuration, an authorized editor may set
the maximum to the highest recorded grade or above it. The maximum must still
be positive. Grades on withdrawn enrollments count toward this check. A
recorded zero remains graded evidence. A blank grade or an absent grade row
contributes no score. For coordinators, the existing maximum is read-only as
soon as any grade row exists.

For example, with a grade of 65 out of 100, entering 50 returns an error on the
maximum field. Reopening the assessment still shows 100, and the report and CSV
still use 65/100. Entering 65 instead is a valid edit for an authorized
administrator. Existing grade values and grade-history entries are preserved.

The model checks the recorded grades inside the assessment save transaction.
Grade saves read the current maximum, including when the caller holds an older
copy of the assessment. If a competing SQLite write prevents the assessment
save, the Admin reopens the form with a warning so the editor can review and
resubmit. Direct SQL and bulk ORM updates bypass model validation. For the
database behavior behind the two-connection tests, see
[SQLite isolation](https://www.sqlite.org/isolation.html).

## Navigation by role

| Role | After sign-in | Sidebar | Main routes |
| --- | --- | --- | --- |
| Administrator | Students | Overview, Students, Courses, Register student, Academic management, Django Admin | Native grade editor, reports, `/manage/`, `/configuration/`, `/admin/` |
| Coordinator | Students | Overview, Students, Courses, Register student, Academic management | `/overview/`, `/`, `/students/…`, `/courses/`, `/offerings/<id>/`, `/manage/…`, `/configuration/` |
| Instructor | My courses (`/courses/`) | My courses | Assigned offerings only: roster, grade book, grade editor, grade history, course evidence |
| Student | My courses and outcomes (own record) | My courses and outcomes | Own record, own course evidence, own PO scores |
| Staff (unlinked legacy) | Students | Overview, Students, Courses, Register student (with `core.add_student`), Django Admin | Previous staff routes, gated by model permissions |

The landing pages above assume a direct sign-in without a return URL.
The desktop sidebar shows the signed-in username and role. At widths of
860 px or less the navigation moves above the workspace and hides those labels.
The server checks roles and record access independently of the visible links
([access rules](../core/access.py)).

What each case shows:

- **Action outside the role** (a student opening a grade book, an instructor
  opening Academic management): HTTP 403 with a "No access" page that names the
  account's role and links to the user's workspace or to sign in with another account.
- **Record outside the account's scope** (another student's record, an
  unassigned class): HTTP 404. The development server with `DEBUG=True` shows
  a diagnostic 404 instead of the branded error page.
- **Signed-in non-superuser with no role or more than one role:** protected
  workspace routes return 403 with an explanation and a way to sign out.
  Anonymous requests still redirect to sign-in.
- **Signed-in account without Django Admin access:** the Admin sign-in page says so and links back to the workspace.
- **Sign out:** returns to sign-in with "You’ve signed out."

`core/test_role_navigation.py` checks these screens together with the
server-side denial behind each hidden control.

## Upgrade

[Back up the intended database](sqlite_recovery.md) and run
`python manage.py migrate`. Migration
`core.0010` adds a nullable, unique link to each Instructor and Student table.
Existing unlinked records, enrollments and grades are retained. Removing a
Django user clears their academic link. Public signup and recovery by email
are outside this workflow.

## Fictional walkthrough

Follow the [setup instructions](../README.md) in a fresh checkout with a
disposable SQLite database. Choose `seed_pilot`, create a local superuser
and start the server once. The seed creates academic records without logins.
If you already started the pilot, continue with step 1. Keep credentials
and the database private.

Use **Log out** before switching roles, then use a fresh sign-in form.
Ordinary tabs share one browser session. A login in another tab can leave
an old form with an invalid CSRF token (403). For concurrent roles use
separate browser profiles.

1. As the superuser at `http://127.0.0.1:8000/login/`, open **Django Admin**.
   Under **Groups**, add `Gnosis Coordinators` without extra permissions.
   Under **Users**, create an active non-staff user with a password. On the user’s
   change page add the group under **Groups** and save. Return to the workspace,
   log out and sign in as the coordinator.
2. Open **Academic management → Instructor records → Add instructor**.
   Add a fictional instructor with a unique email and use **Create login**.
   In **Courses → PILOT311 → Edit offering**, assign the new instructor.
   Leave `PILOT321` with the original instructor to check offering isolation.
3. Use **Register student** to add a fictional student in the `PILOT` program.
   Choose **Create login**. Return to the student record via **Students**,
   select **Enroll in a course offering** and choose `PILOT311`.
4. As the instructor, confirm that **My courses** lists only **PILOT311**.
   Open it, select **Open grade book**, enter Midterm `90` and Project `40`
   for the new student and select **Save grades**. Select the student's name
   in the grade book. LO1 shows 86.00% and LO2 shows 82.86%. Inspect
   **Grade-change history** and the [editing options](gradebook_guide.md).
5. As the student, open **Grades and LO/PO evidence → All PO scores**.
   The grade editor and other students' records are inaccessible. To compare
   zero and missing scores, switch back to the instructor and save Midterm
   `0` with Project blank for this new student. The course evidence now
   shows LO1 at 0.00% with 60% coverage.
6. As the coordinator, open **Overview** to inspect program results. Select
   a cell to see the student's PO scores and evidence coverage.

`python manage.py test core.test_academic_roles` exercises the principal role
boundaries and the intake-to-outcomes walkthrough with generated credentials.
