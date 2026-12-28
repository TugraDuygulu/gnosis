---
# gstack: design-md-format=spec
name: Gnosis
description: A calm academic workspace in navy and paper white where every result says how complete its evidence is and what to do next.
colors:
  primary: "#1F3A68"
  primary-hover: "#172C50"
  primary-soft: "#E8EDF6"
  on-primary: "#FFFFFF"
  sidebar: "#13254A"
  sidebar-text: "#C5D0E4"
  accent: "#C9A44C"
  background: "#F4F5F8"
  surface: "#FFFFFF"
  subtle: "#F8F9FB"
  border: "#E1E5EC"
  border-strong: "#C7CFDB"
  text: "#121C2E"
  text-muted: "#586276"
  text-faint: "#8F9AAD"
  alert: "#8A5A0B"
  alert-soft: "#FBF3E2"
  error: "#A12C2C"
  error-soft: "#FBEAEA"
  score-0: "#A63D3D"
  score-40: "#C2652A"
  score-60: "#C08A2B"
  score-75: "#7D8B35"
  score-85: "#3E7B55"
  score-100: "#2D6A4F"
typography:
  display:
    fontFamily: Source Serif 4
    fontWeight: 700
    fontSize: 2rem
    letterSpacing: -0.01em
  heading:
    fontFamily: Source Serif 4
    fontWeight: 700
    fontSize: 1.1875rem
  body:
    fontFamily: Source Sans 3
    fontSize: 1rem
    lineHeight: 1.5
  label:
    fontFamily: Source Sans 3
    fontWeight: 700
    fontSize: 0.8125rem
  mono:
    fontFamily: Source Sans 3
    fontFeature: tnum
rounded:
  sm: 6px
  md: 9px
  lg: 12px
  full: 9999px
spacing:
  xs: 4px
  sm: 8px
  md: 16px
  lg: 24px
  xl: 32px
  2xl: 48px
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    rounded: "{rounded.md}"
  button-primary-hover:
    backgroundColor: "{colors.primary-hover}"
  button-ghost:
    backgroundColor: "{colors.surface}"
    borderColor: "{colors.border-strong}"
    textColor: "{colors.text}"
    rounded: "{rounded.md}"
  input:
    borderColor: "{colors.border-strong}"
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.md}"
  card:
    backgroundColor: "{colors.surface}"
    borderColor: "{colors.border}"
    rounded: "{rounded.lg}"
  nav-link:
    textColor: "{colors.sidebar-text}"
  nav-link-active:
    textColor: "#FFFFFF"
    indicatorColor: "{colors.accent}"
  status-fully-graded:
    backgroundColor: "{colors.primary-soft}"
    textColor: "{colors.primary-hover}"
    rounded: "{rounded.full}"
---

# Gnosis

## Overview

**Creative North Star:** A university office tool that reads like a well-kept faculty report: navy, paper white, serif headings. Each outcome shows its score, how complete its evidence is and what to do next.
**Product context:** Server-rendered Django workspace for CSE311 and CSE321. Coordinators and administrators manage academic records. Assigned instructors enter grades, and students can inspect their own learning outcome (LO) and program outcome (PO) scores and evidence coverage. See [academic roles](docs/academic_roles.md) for permissions.
**Mode per surface:** Operate (student and course lists, roster, grade editor, forms). Read (student outcome profile, course evidence, grade history).

**Design references**

- [Blackboard Outcomes](https://www.blackboard.com/solutions/outcomes) and the [gradebook grid](https://www.blackboard.com/blog/how-your-feedback-shaped-the-new-gradebook-grid-view)
- [ASEE paper on learning outcomes dashboards](https://peer.asee.org/a-learning-outcomes-assessment-level-dashboard-based-on-standard-terminology) (2013, paper 19074)
- [Data-dense interfaces](https://trends.daisyui.com/trend/data-dense-utilitarian-ui/)

**Key characteristics:**
- Navy sidebar with a gold active marker; light content area; one white panel per task.
- Achievement percentages are coloured by value on a muted academic scale (brick, burnt orange, ochre, olive, forest green).
- Grading completeness is a separate, labelled status pill, never mixed with the score colour.
- A missing grade is distinct from a recorded zero. The student PO page points to the relevant course or grade editor, depending on permissions.
- Open an outcome row to inspect the contributing evidence or find out why a score is unavailable.

## Colors

**Strategy:** Full palette with a strict split. Navy (`primary`) is the interface colour: buttons, links, navigation, completeness pills. The `score-*` stops are reserved for achievement values only (bars, chart columns, the percentage text), interpolated by `core/templatetags/gnosis_ui.py` (`score_fill`, `score_text`) and mirrored in `gnosis.js` for the live grade preview. `alert` (ochre-brown) marks things that need attention, such as missing grades. `error` is for form validation and for an outcome that can't be calculated. `accent` gold marks the brand, active navigation and keyboard focus in the sidebar. `text-faint` (2.8:1 on white) is for decoration only, such as breadcrumb separators; use `text-muted` (6.1:1) or darker for secondary text on white.
**Light or dark:** Light. Dark text on a light ground is intended for office use and classroom projection.
Neutrals are cool greys derived from the navy. Hatching (`--hatch`) marks ungraded evidence. A dashed chart column means no course measures that PO on the student page or no student has a score in the class or program average.

## Typography

Source Serif 4 (headings and big figures) and Source Sans 3 (everything else) are one Adobe family designed together, so the academic serif headings sit naturally on a highly legible sans. Numbers use Source Sans 3 tabular figures so percentages align in tables. The workspace, login and error pages use local WOFF2 files in `core/static/core/fonts/` so a stalled internet connection cannot hold up the demo. Keep both SIL OFL notices with the fonts.
Base scale: page title 32px serif, panel heading 19px serif, body 16px. Screen layouts adjust type size for prominent chart headings, score labels and grade entry.

## Layout

The 248px sidebar contains role-specific navigation and Log out. A sticky search bar appears where available. Content is at most 1260px wide with 36px side padding. At 860px and below, the sidebar becomes a top bar and padding drops to 16px. The student PO chart groups the score count and "Missing grades" with the bars. The outcome list and course progress sit side by side above 1140px and stack on narrower screens.

## Elevation & Depth

Flat panels with a 1px border and a very soft shadow (`0 1px 2px` + `0 1px 3px`, 4-5% alpha). Tooltips and the "?" explanations are dark popovers with a larger soft shadow. Gradients supply the score legend and hatching.

## Shapes

Panels 12px radius, buttons and inputs 9px, small chips 6px, status pills fully rounded. Bars are 8px tall pills; chart columns 6px radius.

## Components

Workspace templates live in [core/templates/core/](core/templates/core/).

- **Status pill (completeness):** Fully graded (navy soft, check icon), Some grades missing (white with navy outline, half-circle icon), Not graded yet (grey, dashed-circle icon), Not measured (outlined, dash icon), Can’t calculate (error soft, alert icon). Rendered by `_state.html`.
- **Score:** bar plus percentage in the score colour, with a coverage note for partial scores or "All graded" for complete ones. Missing evidence shows a hatched track and "No graded evidence"; quiet unmeasured rows hide the score; a calculation error shows an error-tinted track, "No score" and "Left out of averages". Rendered by `_score.html`.
- **Outcome row:** a `<details>` element; the summary shows code badge, description (two lines), score and status; the open state lists contributing courses, LOs or assessments with a grade editor link for permitted users where a grade is missing. Weights are relative, so each line shows its share of the total ("29%") with the raw weight under it ("weight 40"), and a footnote says what the total is and that partly graded evidence counts less until it's complete. A PO that can't be calculated says why in plain words (a course taken twice) and that it is neither a 0 nor missing grades.
- **Student outcome overview:** one column per PO, height = achievement, colour = score scale; hatched column = not graded yet; dashed = not measured; error-tinted column with an alert icon = can't calculate; hover and keyboard focus reveal a tooltip on wider screens with up to 12 POs. With JavaScript, a bar opens its outcome row. If a filter tab hides the row, the filter goes back to "All", the row opens and takes focus. Outcome rows are named by key (`#outcome-12`), never by code, since two codes can share a slug (PO1 and PÖ1); arriving with that in the address opens the row, and an older `#po3` link still does while only one row has that code.
- **Filter tabs:** All, Scored, Incomplete, Not measured, plus Can’t calculate when there is one. JavaScript enables the tabs. Partly graded results appear under both Scored and Incomplete. A polite live status line ("Showing 2 of 11 outcomes: Can’t calculate.") announces the result and prints when a filter is active.
- **Report bar:** on the student PO scores, program overview and class outcome report: one context line (framework version, whose scores, "Generated … UTC") with Download CSV (roles that may export) and Print (shown only with JavaScript). Rendered by `_report_bar.html`.
- **Print:** The report context and active outcome filter summary remain visible while navigation and controls disappear. JavaScript expands visible outcome rows except "Not measured" for printing, then restores their previous state. Check print preview for wide heat maps and long labels.
- **Missing grades panel:** The student PO page lists the course, missing assessment and affected POs where applicable. "Enter grade" targets the relevant field (`#id_score_N`) for permitted graders. Other readers get "Open course".
- **Quiet outcome row:** POs no course measures yet stay in PO order but collapse to one muted line with a "Not measured" pill.
- **Grade book:** A roster table becomes one card per student at 680px and below. With JavaScript, Enter and Down move to the next student in the column and Up moves to the previous one. Search by name or number. A page holds at most 50 students, fewer for many assessments. "Save this page" ("Save grades" for a single page) submits one page. Changed rows and their history save together. A roster mismatch shows a warning and "Reload grades", even on an empty page. See [grade book limits and recovery](docs/gradebook_guide.md).
- **Score flow diagram:** When an enrollment has assessments and LOs, [the SVG layout](core/score_flow.py) connects assessments to LOs and, where available, POs. Hatched nodes have no score and dashed lines start there. Labels show each assessment’s share of an LO and the LO’s strength toward a PO (out of 5). With four or more assessments or four or more inputs to one outcome, the labels move to a key grouped by receiving outcome.
- **Program overview:** a "Students" picker (the program or one class’s active cohort, with scores across active enrollments in the selected framework), average score per PO (bars with n linking to the heat map), a student × PO heat map (cells tinted with the score colour, hatched when not graded, dash when not measured, error tint and alert icon when it can't be calculated) with Average and "Students counted" footer rows, a "Left out of the averages" list by reason, and grading progress for active students in that program, restricted to the selected class when filtering. A class reads "3 missing", "Done", "No assessments" (alert colour: it has students but nothing to grade yet) or "No students"; the "Missing grades" fact says "All grades are in" only when some grade was expected and none is missing, and flags classes with students but no assessments.
- **Class outcome report:** "Outcome report" on the course workspace (only where the report opens) leads to the same averages chart and heat map for one class, using that class's grades only; cells open that PO on the student's course evidence. A "Not measured" cell is plain text, since the evidence page lists only the POs the course measures; the student's name still links.
- **Sign-in page:** `login.html` at `/login/`, also used by Django Admin (navy brand panel, form on paper white). It shows messages such as "You’ve signed out.", says why a signed-in account without one role can’t open the workspace, and says when a signed-in account can’t open Django Admin.
- **Role label:** under the username in the desktop sidebar (Administrator, Coordinator, Instructor, Student, Staff). The navigation shows only the role’s own items, and the item for the current section is marked. The top bar hides itself when a role has nothing to put in it.
- **Error pages:** Workspace permission denials use a branded 403 with links to the workspace and sign-in. Out-of-scope records use 404. With `DEBUG=True`, Django shows a diagnostic 404. Failed CSRF checks use a separate 403 response.
- **Management cards:** one card per record type with its count, a one-line description and, for people, how many have linked accounts, including disabled ones. Record tables show the sign-in account (Active, Disabled or "None yet").
- **Grade import (CSV):** reached from the grade book's "Import from CSV" (assigned instructor only). The upload page lists the class's assessment IDs with per-assessment templates, the limits and the blank/0/number rules. No template file is longer than the import's row limit: a larger class gets "Students 1–100", "Students 101–…" parts. Templates leave out a student number that starts with =, +, - or @ (a spreadsheet may interpret it as a formula) and name those students with a pointer to the grade book. The preview counts changes, unchanged rows and rows with a problem. Each row shows the current score and the score in the file, keeping "Not graded" (hatched chip), "Blank" (muted text) and "0.00 · a real 0" apart; changed rows are tinted navy. Row problems name the line and its values, shortened with "…" past 40 characters. One sticky bar confirms the whole file, and Cancel is a plain link. With JavaScript, while a request is on its way the button reads "Importing…" (or "Checking the file…") and a second click does nothing. Stale or expired confirmations offer a fresh preview. An invalid confirmation requires another upload. See [CSV import recovery](docs/grade_csv_import_guide.md#recovering-from-rejected-stale-or-failed-imports). On phones each preview row becomes a card.
- **Grade editor:** One row per assessment lists the LOs it counts toward. Text inputs retain unfinished numbers for validation. An empty field displays "Not graded". With JavaScript, the live column previews percentages or flags input errors. The sticky bar counts edited fields and leaving with unsaved edits can trigger a warning.
- **Buttons:** primary (navy), ghost (white with border), small variant for inline actions. The default focus indicator is a 3px navy ring at 45% alpha. Sidebar controls use gold.

## Do's and Don'ts

- Do keep score colour and completeness status as two separate signals on every result.
- Do turn every missing grade into a named next step with a link to the grade editor (permission-gated).
- Do show a recorded zero as `0.00%` in an outcome row. A fully graded zero also says "a real 0". Keep the coverage note on a partial zero.
- Do write copy the way an instructor talks: short, plain, no "evidence/configured" jargon; say what to do next.
- Do keep the texts that tests rely on ("No graded evidence", two-decimal percentages, "Nothing was saved", "Out of 50.00").
- Don't use the score colours for buttons, links or status pills, or navy for scores.
- Don't add inline `<style>` blocks to templates; extend `core/base.html` and use `core/static/core/gnosis.css`.
- Don't put `type="submit"` buttons in the shared layout (the enroll page must render none when nothing is eligible).

## Motion

- **Approach:** minimal-functional
- **Easing:** enter(ease-out) exit(ease-in) move(ease-in-out)
- **Duration:** micro(50-100ms) short(150-250ms) medium(250-400ms) long(400-700ms)
- **The one authored moment:** opening an outcome row slides its "where this comes from" detail in (180ms) while the chevron turns; disabled under `prefers-reduced-motion`.

## Decisions Log
| Date | Decision | Rationale |
|------|----------|-----------|
| 2026-11-01 | Initial design system created | Created by /design-consultation from the product brief, web research on outcome tools and gradebooks, and an independent Claude subagent proposal (Codex unavailable). |
| 2026-11-01 | Two-ink "Evidence Sheet" direction rejected | User found it hard to use; asked for something more user friendly. |
| 2026-11-01 | Modern workspace layout (sidebar, overview chart, needs-attention panel) chosen | User picked direction A of three HTML directions and asked for an improved version. |
| 2026-11-01 | Achievement coloured by value | User asked for different colours per percentage; implemented as a muted academic scale separate from completeness. |
| 2026-11-01 | Navy, gold accent and Source Serif 4 / Source Sans 3 | User asked for colours more suitable for an academic setting. |
| 2026-11-01 | Design review: 24 findings fixed | /design-review; design score B → A-. |
| 2026-11-02 | Plain-language copy pass; grade book, score flow, program overview, sign-in page | User asked to remove artificial-sounding text and push the frontend further; screens answer the Brief's FAQ (how grades are entered, what a department head sees) and mirror its flow slides. |
| 2026-11-19 | Role-specific navigation and account screens (#39) | Finished the gaps in PR #25's role screens: role label, marked navigation, error pages, sign-in feedback and management cards, using the existing tokens. |
| 2026-11-26 | Grade CSV import screens (#43) | Upload, preview and confirmation on #42's service, built from existing tokens and components; the preview keeps missing, blank and zero apart as the grade editor does. |
| 2026-12-02 | Outcome reports, evidence states, weight shares and print (#47) | On #46's report data: report bar, class report, cohort picker, "Can’t calculate" as its own state, weights shown as shares, filter-aware chart navigation, print layout. Informative text moved from `text-faint` (2.8:1) to `text-muted` (6.1:1); no new tokens. On phones the meta lists stack one fact per line. |
| 2026-12-10 | Grade book in pages with a student search (#51) | A 334-student class exceeded Django's 1,000-field request limit. Pages keep each save bounded without raising the limit; the existing toolbar, search and pager components carry it, with no new tokens. |
| 2026-12-17 | Grading progress says when a class has nothing to grade (#55) | A class with students and no assessments showed "Done" and could make the overview say "All grades are in" (found in the #89 report draft). It now reads "No assessments" in the alert colour, like missing grades, because someone has to set it up; no new tokens. |
| 2026-12-17 | Release accessibility pass (#55) | axe-core at 1366/390/320 px found heat-map scores of 54–62% at 4.36:1 on their 18% tint, so that text is 8% darker there (the tint and the scale are unchanged). Read-only scrollers (grade history, a course's grades, the score flow) became named tab stops so a keyboard can scroll them on a phone; the sidebar is named so it stays distinct from a page's own aside; the class report and CSV import mark "Courses". |
