# Design inputs for the final reports (#55)

These are Omar's inputs for the CSE311 draft ([#88](https://github.com/TugraDuygulu/gnosis/issues/88)) and the CSE321 draft ([#89](https://github.com/TugraDuygulu/gnosis/issues/89)):

- the design rationale;
- the user journeys to demonstrate;
- contribution links.

They are inputs, not a competing report: each report uses what fits its own section format. The application revision is `main` at `307670c`, and every example uses fictional data. The screens and checks behind them are in [the 18 December release UI check](../data/ui_release_2026-12-18/README.md). The visual rules are in [DESIGN.md](../../DESIGN.md).

## Design rationale

1. **Server-rendered pages with one small script.**
   - Django templates render every page, so access checks, scoping and every LO/PO calculation stay on the server. The CSV export and the HTML report read the same `Report` object.
   - `gnosis.js` adds only conveniences: keyboard movement, the unsaved-change guard, live percentages, filters and print.
   - The workspace runs on a laptop with SQLite and needs no build step.
2. **A missing grade is never a zero.** A recorded 0 is a grade, and an empty cell is "Not graded". Every screen keeps four cases apart:
   - **not graded yet**, shown hatched;
   - **a real 0**, which counts in averages;
   - **not measured**, when no course feeds that PO, shown dashed;
   - **can't calculate**, for example a course taken twice, in the error colour.

   The grade book, editor, CSV preview, reports and CSV export all follow this. It is the brief's central rule: completeness is shown next to the score, never mixed into it.
3. **Two colour systems that never mix.**
   - Navy is the interface: buttons, links, navigation, status pills.
   - A muted brick-to-green scale is used only for achievement values.
   - Ochre-brown marks something to act on, such as missing grades or a class with no assessments.
   - Text that carries information meets WCAG AA. The release check found one place where it didn't (heat-map cells at 54–62%), and #94 fixed it.
4. **Plain instructor language that says what to do next.** For example: "1 grade missing → Enter grade", "Nothing was saved … Reload grades", "No assessments". The words "evidence" and "configured" stay out of the interface.
5. **Every write is bounded and all-or-nothing.**
   - **Grade book:** a page holds 50 students, or fewer when there are many assessments, so one save stays under Django's 1,000-field limit. Each save is one transaction with a revision check and grade history.
   - **CSV import:** 100 rows and 1 MB at most. A preview shows the current score next to the new one, and one confirmation is accepted once.
   - **Recovery:** a rejected write always says "Nothing was saved" and offers a reload.
6. **Roles shape navigation; the server enforces them.** Each account has one role:
   - the sidebar shows only that role's sections;
   - a page outside the role's scope returns a "No access" (403) or "Page not found" (404) page;
   - hiding a link is never the protection.
7. **Keyboard, phone and print are part of the design.**
   - Enter moves down a grade column, and "Skip to content" comes first. A focus ring stays visible.
   - Wide tables scroll inside their own box. A box with nothing focusable inside is a named tab stop.
   - Below 1140 px the layout becomes one column, and on phones the sidebar becomes a top bar.
   - Reports print without the controls.

## User journeys to demonstrate

Use a disposable database with `seed_pilot`. Create one login per role through **Academic management** ([docs/academic_roles.md](../academic_roles.md)), or let [`release_ui_check.py`](../tools/release_ui_check.py) build and check the same data automatically. Times assume a prepared browser.

1. **Instructor enters grades, about 2 minutes.**
   1. Sign in as the PILOT311 instructor. **My courses** is the only section.
   2. Open the class, then **Grade book**.
   3. In the Midterm column, press Enter to move down, and type a score over a "Not graded" cell. The save bar counts "1 unsaved change". **Save grades**.
   4. Open the student, then **Grade-change history**. The change shows with time, actor, old and new score, and source.
   - Point out: the hatched "Not graded" cell versus a typed 0, and that leaving with unsaved changes asks first.
   - Screens: [grade book](../data/ui_release_2026-12-18/screens/03-grade-book.png), [history](../data/ui_release_2026-12-18/screens/05-grade-history.png).
2. **Instructor imports a CSV, about 2 minutes.**
   1. From the grade book, choose **Import from CSV** and download a template.
   2. Upload a file with one change, one unchanged row and one `0`.
   3. The preview counts changes and unchanged rows, and marks the 0 as "a real 0". **Import N grades**.
   4. Upload a semicolon-separated file. It is refused with "Nothing was saved" and a hint.
   - Screen: [preview](../data/ui_release_2026-12-18/screens/04-import-preview.png).
3. **Coordinator reads the program, about 3 minutes.** Add PILOT331 first, as described in [How the screens were made](../data/ui_release_2026-12-18/README.md#how-the-screens-were-made).
   1. Sign in as a coordinator and open **Overview**: PO averages with n, the student × PO heat map, and grading progress.
   2. Show the three progress states: "Done", "1 missing" and "No assessments". A class with students and nothing to grade is not done.
   3. Pick **Taking PILOT311** in the Students picker, then click a heat-map cell. The student's PO row opens and shows which courses and LOs it comes from.
   4. **Download CSV** and **Print**.
   - Screens: [overview](../data/ui_release_2026-12-18/screens/07-program-overview.png), [class report](../data/ui_release_2026-12-18/screens/08-class-report.png).
4. **Student checks their own outcomes, about 1 minute.**
   1. Sign in as Pilot Student A. Only their own record opens.
   2. Show the PO overview, the "Missing grades" panel naming Lab in PILOT321, and the PO filter tabs.
   3. Opening another student's address returns "Page not found".
   - Screen: [student outcomes](../data/ui_release_2026-12-18/screens/09-student-outcomes.png).
5. **Large class, about 1 minute.** Use #52's `build_fixture(350)`.
   1. The grade book shows "Students 1–50 of 350" with a pager and **Save this page**.
   2. Search `IŞIL`: the Turkish case rules find only Işıl.
   3. Saving page 3 leaves other pages untouched.
   - Screen: [page 3](../data/ui_release_2026-12-18/screens/06-large-class-page-3.png).
6. **Phone, about 30 seconds.** At about 390 px, show the grade book, course evidence and grading progress. Wide tables scroll inside their box and the page doesn't move sideways.
   - Screens: [grade book](../data/ui_release_2026-12-18/screens/10-phone-grade-book.png), [course evidence](../data/ui_release_2026-12-18/screens/11-phone-course-evidence.png), [progress](../data/ui_release_2026-12-18/screens/12-phone-grading-progress.png).

## Omar's contribution links

| Sprint | Work | Evidence |
| --- | --- | --- |
| Before sprints (merged 2 Nov) | Frontend redesign and the staff grade book, integrated by Tuğra | [PR #24](https://github.com/TugraDuygulu/gnosis/pull/24) |
| 1 | Role-specific navigation, account screens, error pages (#39) | [PR #62](https://github.com/TugraDuygulu/gnosis/pull/62) |
| 2 | Grade CSV import: upload, preview and confirmation screens (#43) | [PR #70](https://github.com/TugraDuygulu/gnosis/pull/70) |
| 3 | Outcome evidence states, report printing, chart and heat-map drilldowns (#47) | [PR #76](https://github.com/TugraDuygulu/gnosis/pull/76) |
| 4 | Large-class grade book in bounded pages with a student search (#51) | [PR #85](https://github.com/TugraDuygulu/gnosis/pull/85), [measurements](../data/gradebook_2026-12-10/README.md), [guide](../gradebook_guide.md) |
| 5 | Release fixes: classes with nothing to grade, accessibility pass (#55) | [PR #94](https://github.com/TugraDuygulu/gnosis/pull/94) |
| 5 | Release UI check, screens, request paths and these inputs (#55) | [release UI check](../data/ui_release_2026-12-18/README.md), [`release_ui_check.py`](../tools/release_ui_check.py) |

Reviews of teammates' work:

- [#72](https://github.com/TugraDuygulu/gnosis/pull/72), CSV fixtures and instructor guide: changes requested, then approved.
- [#75](https://github.com/TugraDuygulu/gnosis/pull/75), Turkish search: changes requested, then approved.
- [#81](https://github.com/TugraDuygulu/gnosis/pull/81#pullrequestreview-6266321083), assessment maximums: approved after an independent probe.
- [#93](https://github.com/TugraDuygulu/gnosis/pull/93#pullrequestreview-6400410301): figure review against the models at 125%.
- [#91](https://github.com/TugraDuygulu/gnosis/pull/91#pullrequestreview-6400424545): attribution check.
