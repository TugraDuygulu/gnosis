# Gnosis

## Shared project context

Team Nous: start with [AGENTS.md](AGENTS.md), then the dated
[project snapshot](docs/PROJECT_CONTEXT.md) and the relevant GitHub issue.
See the [delivery roadmap](https://github.com/TugraDuygulu/gnosis/issues/27) for sprint goals and the [Project](https://github.com/users/TugraDuygulu/projects/1) for status, iteration, points and target dates. Each sprint control issue records its original commitment, estimation method and delivery evidence.

Use [task handoffs](docs/handoffs/README.md) to preserve unfinished work.
Tool-specific entry points link to these shared files rather than duplicate them.
No access to a personal Notion workspace or another sprint app is required.

## About

Gnosis is a web application for managing course assessments,
learning outcomes (LOs), and program outcomes (POs).

It aims to help instructors and coordinators track student
performance and evaluate achievement of educational outcomes.

## Tech Stack

- Python 3.14
- Django 6.1
- SQLite (development database)
- Git and GitHub

## Local Setup

### 1. Clone the repository

```bash
git clone https://github.com/TugraDuygulu/gnosis.git
cd gnosis
```

### 2. Create a virtual environment

```bash
python3.14 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Initialize the database

```bash
python manage.py migrate
```

### 5. Start the development server

```bash
python manage.py runserver
```

Open the local address shown in the terminal.

### Windows setup notes

The commands above are for macOS/Linux. On Windows (PowerShell in VS Code):

```powershell
py -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python manage.py test
```
## Running the demo (for teammates)

After completing Local Setup:

1. Run `python manage.py migrate`.
2. Run `python manage.py seed_demo`.
3. Create your own local admin account with `python manage.py createsuperuser`.
4. Start the server with `python manage.py runserver`.
5. Open http://127.0.0.1:8000/, sign in with that account,
   and select Demo Student → Framework v1.

On a fresh database, the fictional demo combines DEMO311
(80%, contribution weight 5) and DEMO321 (60%, weight 3),
giving PO1 achievement of 72.50% with 100% evidence coverage.
Open a course and select **Edit course grades** to change raw assessment
scores. Save returns to course evidence with recalculated results.

Running `seed_demo` again preserves existing grade edits,
so your results may differ from the initial example.
This small demo contains one fictional PO, not the full
eleven-outcome departmental framework.

## SQLite backup and restore

Follow the [SQLite recovery runbook](docs/sqlite_recovery.md) to back up a consistent database and verify a fresh fictional restore.

## Release UI check

`python docs/tools/release_ui_check.py <new-directory> --axe <axe.min.js>` builds new fictional databases, starts local servers and checks every role's screens and flows in a browser at desktop and phone widths, including axe-core accessibility rules. See [the 18 December results, screens and request paths](docs/data/ui_release_2026-12-18/README.md), and [design inputs for the final reports](docs/reports/design_inputs.md).

## Teammate verification

Use [the fresh setup and short review checklist](docs/teammate_verification.md)
to independently reproduce v0.1 with your own account and fictional database.
Record the actual commit, results and any blockers in issues #9/#6. Assistant
checks do not substitute for independent teammate verification.

## Release artifact and clean installation

The [release artifact guide](docs/release_artifact.md) explains the packaged source that
GitHub Actions builds for each revision, how to verify it and how to install a revision from scratch.

## Register and enroll students

From **Students**, authorized staff can select **Register student**, enter a
full name, unique student number and existing program, then open the student's
record and select **Enroll in a course offering**. Registration creates an
academic record, not a login. Names and numbers are trimmed; numbers preserve
case and leading zeros and use the existing exact database uniqueness rule.

Coordinators and administrators manage intake. Legacy staff access uses the relevant model permissions. See [Academic accounts](docs/academic_roles.md) for record visibility and login provisioning.

New enrollment is active and starts
without grades. Existing enrollment records cannot be duplicated or reactivated
by this form. Offerings must have a matching course/curriculum and a same-program
PO framework. A second active offering of the same course/exact framework is
excluded while retake policy remains unresolved; another framework version is
kept separate. Eligibility is rechecked inside the save transaction.

The offering displays its recorded status. Coordinators manage academic configuration, assignments and enrollment status through the academic management workspace. The native intake checks apply to the documented forms.

## Course workspace

Instructors open **My courses** to see their assigned offerings and gradebooks. Students see their own evidence. The course roster includes recorded enrollment statuses; student-wide calculations use active enrollments. The [role matrix](docs/academic_roles.md) describes coordinator, administrator and legacy staff access.

## Native grade editor

Open the gradebook or an authorized enrollment’s grade editor. Instructor access is scoped to the assigned offering. The [grade book guide](docs/gradebook_guide.md) explains pages, what each save covers and how to recover from an error in a large class. The [CSV import guide](docs/grade_csv_import_guide.md) covers the separate assigned-instructor workflow. A blank CSV score preserves the existing value.

In the native editor, zero is a recorded grade and a blank can clear a previous
score. Negative, above-maximum and invalid decimal scores are rejected.
All assessment fields must be submitted, and all changes save together.
An expired or stale page saves nothing and offers a reload link. Cancel
returns without saving. The Django Admin link remains available.

For the representative fictional pilot, run `python manage.py seed_pilot`.
Open Pilot Student A, Framework v1, then PILOT321. On fresh pilot data,
Midterm is 0/100 and Lab is blank. Saving Lab as 35/50 gives LO2 and PO5
70% achievement with complete evidence. Restore Lab to blank after review
if you want the original no-evidence example. Seed reruns preserve edits.
The pilot uses the eleven official PO descriptions with fictional course
mappings, students and grades.

When correcting an existing grade in Django Admin, open the grade’s change
form and review its current score. If another editor changes grades or grading
settings for that enrollment, submitting the old form reopens the current
record with a warning. Review the displayed value before entering a fresh
correction. A rejected edit leaves the grade and its history intact. A blank
clears a score, and entering `0` records zero.

## Grade-change history

Authorized users can open **Grade-change history** from a
student's course evidence or grade editor. History is scoped to that enrollment,
newest first, with 50 entries per page. It records actor, UTC time, assessment,
score maximum at the time, old/new values and source. Zero is distinct from
ungraded. Creates, changes, clears and single/bulk Admin deletions are recorded;
unchanged saves and rejected/rolled-back writes produce no history. Existing
Admin grade identities are read-only: clear a wrong record and create the
correct one rather than moving it to a different enrollment or assessment.

History uses Django's existing `admin.LogEntry`; no application model or
migration is added. It starts with this feature and cannot reconstruct earlier
scores. Native-editor, Grade Admin and confirmed CSV import changes use grade history. Seeds, shell scripts and direct SQL can bypass it.

This is not an immutable audit ledger: database administrators can change logs,
and deleting an auth user cascades to their entries. Usernames shown are current
login names. History and grade writes share a transaction; a logging failure
aborts the write. See the role matrix for current access.

## Development Status

Gnosis supports role-scoped workspaces, enrollment, LO/PO calculations and coverage, native grade editing, bounded CSV grade imports and transactional grade history. [Sprint 3](https://github.com/TugraDuygulu/gnosis/issues/34) delivered scoped student, offering and program reports, CSV export, print views and Turkish-aware search. The [Sprint 4 plan](docs/sprints/SPRINT_04.md) covers reporting performance, large-class grade entry and two administrative grade protections.

The fictional two-course demo currently covers one PO.
The separate representative pilot contains all eleven official PO definitions;
some outcomes intentionally have no configured or graded evidence.
Further frontend improvements, REST API and external deployment remain
future work. The Django checks workflow verifies the development setup;
successful CI results must be confirmed in GitHub Actions.

## Development workflow

See [development workflow and evidence](docs/development_workflow.md) for the
issue-to-PR process, local checks and CI scope. Sprint owners and reviewers are recorded in the current sprint control issue.

## Running tests

Run `python manage.py test` from the project root.

See [implemented calculation policy](docs/calculation_policy.md) for the
missing-versus-zero rules, relative weights and exact instructor examples.


## Reproducible CSE321 SQL evidence

See [the three SQL questions and verification guide](sql/README.md) for student assessment grades, weighted LO attainment and an explicitly defined course-offering summary. Run the saved statements and edge-case checks in a fresh temporary fictional database with:

```sh
.venv/bin/python sql/verify_queries.py --output-dir /tmp/gnosis-sql-review
```

Choose a new output directory. The verifier never reseeds or opens the development database.

## CSE321 report workspace

The [November 12 working report workspace](docs/reports/cse321/README.md) contains the six-section draft, architecture/class diagrams, verified model alignment, SQLite consistency evidence and remaining information checklist. It is a review draft, not a final submission.

## Academic accounts

See [Academic accounts](docs/academic_roles.md) for permissions, database
migration, account provisioning, and the fictional demonstration walkthrough.
