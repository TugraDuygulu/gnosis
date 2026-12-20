# Release UI check · 18 December 2026 (#55)

This is the release UI evidence for [#55](https://github.com/TugraDuygulu/gnosis/issues/55). It covers:

- every role's screens at desktop and phone widths;
- keyboard use and the main flows;
- the coordinator overview's grading-progress states;
- the request paths behind each screen;
- the review of the report figures.

All data is fictional.

| | |
| --- | --- |
| Application | `main` at `307670c` (after [#94](https://github.com/TugraDuygulu/gnosis/pull/94) and [#90](https://github.com/TugraDuygulu/gnosis/pull/90)). Its templates, styles and views match `792a9a5`, which is #94's reviewed head. #90 adds the recovery tools only. |
| Before the fixes | `ed18a98`, main before #94 |
| Browser | Microsoft Edge 156.0.4314.58 through Playwright 1.58.0 for Python, on Windows 11 |
| Accessibility rules | axe-core 4.10.2: WCAG 2.0/2.1/2.2 A and AA, plus best practice. sha256 `b511cd9dec01c76f4b2ad1723b66b6db37d4c2eb4ed199076e1829d9ee7b75e3` |
| Runtime | Python 3.14.2, Django 6.1.2, SQLite 3.50.4 |
| Data | `seed_pilot` with one login per role. PILOT331 has two active students and no assessments. #52's `build_fixture(350)` provides the large class. |

## Repeat it

```
python docs/tools/release_ui_check.py <new-directory> --axe <axe.min.js> [--channel msedge] [--django-python .venv/Scripts/python.exe]
```

A relative `<new-directory>` is taken from where you run the command. The directory must not exist yet, and the tool refuses to migrate or seed a database file that already exists. Add `--prepare-only` to create the two databases and stop.

The tool:
- creates both databases in the new directory and gives the logins a random password that is never printed;
- runs two local servers on the current checkout and runs the checks;
- writes `results.json`, full-page screenshots and the servers' log;
- exits with status 1 if any check fails.

Use `--django-python` when Playwright isn't installed in the project's virtual environment.

## Result

| Revision | Checks passed | Results |
| --- | ---: | --- |
| `ed18a98`, before #94 | 47 / 64 | [results-ed18a98.json](results-ed18a98.json) |
| `307670c` | **64 / 64** | [results-307670c.json](results-307670c.json) |

The 64 checks cover the following:

- **Every screen:** 29 screens and states, each at 1366, 390 and 320 px.
  - The 22 role pages: admin 6, coordinator 7, instructor 7, student 2.
  - Seven more states: sign-in, the no-role page, grade history after a save, the import preview, an import rejection, the student refusal page and the 350-student grade book.
  - Each one passes axe with no violations and has no sideways scroll. A role page also returns HTTP 200 and marks exactly one sidebar section.
- **Each role:** it lands on its own page and sees only its own sidebar links. Tab reaches "Skip to content" first, and the focus ring stays visible.
- **Instructor:**
  - Enter moves down a column.
  - A grade book save is confirmed and appears in grade history.
  - A CSV upload shows a preview, and **Import** returns to the grade book.
  - A semicolon file says "Nothing was saved".
  - Another instructor's grade book is refused.
- **Coordinator:**
  - The Students picker narrows to one class, and a heat-map cell opens that student's PO row.
  - The class CSV downloads.
  - Django Admin isn't offered.
- **Student:** another student's record, a grade book and the overview are refused.
- **Overview, as admin** (#55's acceptance item):
  - PILOT331 reads **No assessments** in the alert colour, and the summary names it.
  - Picked on its own, it never says "Done" or "All grades are in".
  - After every missing pilot grade is entered as a real 0, the program still isn't "All grades are in", because PILOT331 has nothing to grade.
- **350 students:** the grade book shows "Students 1–50 of 350" and a 7-page pager. `IŞIL` finds only Işıl students.
- **Console:** no errors, apart from the 403/404 responses of the deliberate refusals.

**Found at `ed18a98` and fixed in #94:**

| Finding | Where | Fix |
| --- | --- | --- |
| A class with students and no assessments reads "Done", and the overview says "All grades are in" | Coordinator overview | "No assessments" in the alert colour; "All grades are in" only when some grade was expected ([#89's finding](https://github.com/TugraDuygulu/gnosis/blob/5e0f31b5e9769545ad1e880a68fb0bd887deb5cb/docs/reports/cse321/first-draft/RELEASE-CHECKS.md)) |
| axe `color-contrast`, serious: scores of 54–62% at 4.36:1 on the heat-map tint | Overview and class report | That text is 8% darker on the tint. The minimum is now 4.96:1, and a test checks every half percent. |
| axe `scrollable-region-focusable`, serious, at 390 and 320 px | Grade history, a course's grades table, the score flow | Named regions with `tabindex="0"` |
| axe `landmark-unique`, moderate | Pages with their own `<aside>` | The sidebar is labelled "Sidebar" |
| No sidebar section is marked | Class report and CSV import | They mark **Courses** / **My courses** |

**Not covered here:**
- Safari and Firefox;
- a real screen reader;
- browser zoom on the application pages (the report figures were checked at 125%, see below);
- a physical print;
- two people saving the same page at once. That case is #53's [independent evidence](https://github.com/TugraDuygulu/gnosis/issues/53#issuecomment-7674954648).

## Screens

These come from fictional data on `307670c`, captured at 1366 px unless the name says phone (390 px).

| Screen | What it shows |
| --- | --- |
| [Sign-in](screens/01-sign-in.png) | The single sign-in page for every role |
| [Instructor: my courses](screens/02-instructor-my-courses.png) | The instructor's two assigned classes, PILOT311 and PILOT331. PILOT321, another instructor's class, isn't listed, and the sidebar shows "My courses" alone. |
| [Grade book](screens/03-grade-book.png) | Students × assessments with compact inputs. An ungraded cell is hatched "Not graded". The recorded 0 appears in screens 04 and 05. |
| [CSV import preview](screens/04-import-preview.png) | Current score beside the score in the file, "a real 0" kept apart from "Not graded", one confirm for the whole file |
| [Grade history](screens/05-grade-history.png) | Each change with time (UTC), actor, previous and new score and source. Here the import's 0 replaced an ungraded Project. |
| [350 students, page 3](screens/06-large-class-page-3.png) | "Students 101–150 of 350" and "Save this page"; each save covers one page |
| [Program overview](screens/07-program-overview.png) | PO averages, the student × PO heat map, and grading progress with PILOT331 "No assessments" |
| [Class report](screens/08-class-report.png) | One class's averages and heat map, with CSV download and print |
| [Student: own outcomes](screens/09-student-outcomes.png) | The student's PO scores and the grades they still need |
| [Phone: grade book](screens/10-phone-grade-book.png) | The table scrolls inside its box; the page doesn't |
| [Phone: course evidence](screens/11-phone-course-evidence.png) | Grades table, score flow (a named, keyboard-scrollable region) and LO/PO results |
| [Phone: grading progress](screens/12-phone-grading-progress.png) | Done, 1 missing and No assessments side by side |

### How the screens were made

The 12 screens come from a fresh `seed_pilot` with PILOT331 added and nothing else changed. They were captured in order, 01 to 12. Screen 04's import confirmed two changes: Pilot Student A's Midterm became 61.25, and Pilot Student B's Project became a recorded 0. Screens 05–12 therefore show those values. In 07 and 12, PILOT311 reads **Done** (its only missing grade was that Project), PILOT321 reads **1 missing** (Pilot Student A's Lab) and PILOT331 reads **No assessments**.

**To add PILOT331 by hand,** sign in as a coordinator on a disposable copy of the pilot:

1. In **Academic management → Courses**, add `PILOT331`, "Pilot Seminar (no assessments yet)", 3 credits.
2. In curriculum configuration (`/configuration/`), add a course curriculum for PILOT331, version 1.
3. In **Academic management → Offerings**, add PILOT331 with that curriculum, the Fictional Pilot Instructor, the PILOT framework v1, 2026, Fall, section PILOT.
4. Under **Students**, enroll Pilot Student A and Pilot Student B in PILOT331. Add no assessment.

The release check tool builds the same class itself. Its `screens/admin-overview-1366.png` and `-390.png` show the mixed state on a fresh pilot, before the tool fills the missing grades: PILOT311 and PILOT321 each read **1 missing**, and PILOT331 reads **No assessments**. The admin then enters every missing grade as 0, so later screenshots show PILOT311 and PILOT321 as **Done**.

## Request paths: browser → Django → services/ORM → SQLite

File references are at `307670c`. Every page is server-rendered HTML. The browser runs one script, `gnosis.js`. It handles:

- the grade book's keyboard movement, the unsaved-change guard and live percentage previews;
- outcome filters, and opening an outcome row from the address;
- print and the busy state on submit buttons.

No browser code decides access or computes a score.

1. **Sign-in and access.**
   - Django's `LoginView` checks the password and stores the session in SQLite (`django_session`, the default database backend).
   - `core/access.py` derives one role from the user (`role_for`).
   - Views are wrapped in `require_roles`, or in `report_request` for reports. Both refuse an account without exactly one active role, or the wrong role, with the "No access" page.
   - The role also picks the sidebar through the `academic_navigation` context processor, and scopes queries through `offerings_for`, `enrollments_for` and `students_for`.
   - Hiding a link is never the protection.
2. **Grade book page save.**
   - `offering_gradebook` (`core/views.py`) builds one page of at most 50 students, fewer with many assessments, so a save stays under 1,000 form fields.
   - Each row carries a signed revision token from `revision_token`.
   - On POST, every changed row goes through `save_grades` (`core/grade_editor.py`) inside one `transaction.atomic()`.
   - `_checked_snapshot` re-reads the offering and enrollment and verifies the token against the current grades. It uses `select_for_update`, which is a no-op on SQLite, where the first write serializes writers instead.
   - `write_grade` creates a `Grade`, or updates it with a compare-and-swap (`filter(pk, score=old).update(...)`).
   - `record_grade_change` (`core/grade_history.py`) writes a `django_admin_log` row in the same transaction.
   - Any stale row, invalid cell or logging failure rolls back the whole page.
3. **Single-student editor.** `enrollment_grade_editor` uses the same form, token and `save_grades` for one enrollment.
4. **CSV import.**
   - **Preview:** `preview_grades` (`core/grade_import.py`) parses and validates the file against the roster, assessments and current grades. It stores nothing.
   - The page carries the file (base64) and a `TimestampSigner` token. The token is keyed with the instructor's session auth hash, which comes from their password. It names the actor, the offering, the file's SHA-256, a nonce and a digest of the current state, and it expires after 2 hours.
   - **Confirm:** `confirm_grades` re-checks the token, then opens one transaction. It first inserts a `GradeImportReceipt` with that nonce; a replayed confirmation hits its primary key. Because that insert is a write, it also makes this transaction SQLite's single writer.
   - It then re-validates and refuses if anything changed since the preview. Each change goes through `write_grade`, so it is audited like an editor save.
5. **Reports, HTML or CSV.**
   - `report_views.py` calls `build_report` (`core/reporting.py`).
   - `_authorized_selection` resolves the framework, roster and class inside the user's scope. A class outside it is a 404.
   - Limits apply before any calculation: 500 students, 25 POs, 10,000 cells and 50,000 source pairs. Past them, the page explains the limit instead of computing.
   - `ReportInputs` (`core/services/report_inputs.py`) loads enrollments, mappings and grades in batches.
   - The LO, course-PO and student-PO calculators in `core/services/` read only those inputs.
   - The result is one frozen `Report` (`Detail` and `Summary` rows). The HTML templates and `write_report_csv` both render it. The CSV writer prefixes cells that start with `=`, `+`, `-` or `@` so spreadsheets don't run them. Nothing is stored.
6. **Grade history.** `enrollment_grade_history` reads `django_admin_log` rows keyed to the enrollment, newest first, inside the same role scope.
7. **Academic management.**
   - Coordinators' `/manage/` forms (`core/management_views.py`) save records, enrollment status and logins with the ORM inside `transaction.atomic()`.
   - `/configuration/` is a restricted Django Admin site for curriculum settings (`core/admin_sites.py`). These writes go straight from forms to models, with no service in between.
   - Model checks (`clean`, `clean_fields`, database constraints) still apply. One example is `Assessment`'s maximum against recorded grades.

## Report figures (#55 acceptance items 3 and 6)

The CSE321 first draft's figures are the release diagrams. I reviewed them on [#93](https://github.com/TugraDuygulu/gnosis/pull/93#pullrequestreview-6400410301) at `5e0f31b`:

- **Figure 1** (components and request paths, T03–T04) is accurate for the paths it draws. One optional addition: the academic-management write path (item 7 above).
- **Figure 2** (classes and report objects, T05) matches the fields, methods, multiplicities and `Grade.clean`'s same-offering rule.
- **Figures 3a and 3b** (data model, T06) match Django's model metadata:
  - 22 foreign keys, including the nullable one-to-one identity links;
  - every unique and CHECK constraint;
  - the receipt's UUID primary key.
- **125%:** I rendered `report.html` as printed A4 at 1.25 scale in Edge. The smallest figure text is 10.1 pt on paper, and captions are 9.6 pt. Everything is legible with no clipping. A physical print is still to be checked.

#94 changed no model, route or request path, so the figures hold for `307670c`. They need rechecking only if the selected release candidate changes `core/models.py`, the URLs or these paths.

The older diagrams in [docs/diagrams](../../diagrams) are the 1 November 15-model ERD. [database_design.md](../../database_design.md) already labels them historical: they predate the identity links (migration 0010) and the import receipt (0011).
