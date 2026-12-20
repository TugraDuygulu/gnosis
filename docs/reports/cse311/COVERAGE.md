# CSE311 first-draft coverage and evidence

**Draft date:** 20 December 2026. **Owner:** Tuğra. **Issue:** [#88](https://github.com/TugraDuygulu/gnosis/issues/88). [Rendered first draft](preview.pdf) · [editable report](report.html) · [canonical 96-item matrix](../academic-requirements.md).

The six-section format follows the official *CSE 311 – Report Format*, physical pp. 1–2. The shared *Team Project Guidelines*, pp. 15–17, give the final presentation/print rules. The *Team Project Brief*, especially pp. 2–22, supplies the product and worked-example context. The supplied *Getting Real* textbook is the authority for the numbered chapter titles. The published 12 November combined checkpoint report supplies the dated initial backlog and attribution narrative; its presentation and length rules were checkpoint-specific. No original artifacts were edited or republished here.

[Sprint 5 candidate](https://github.com/TugraDuygulu/gnosis/commit/bf9c793942635dff1473dc9040763598c2efc34d) · `bf9c793942635dff1473dc9040763598c2efc34d` · [#36 candidate record](https://github.com/TugraDuygulu/gnosis/issues/36#issuecomment-7890488571)

The team integrated [recovery](https://github.com/TugraDuygulu/gnosis/pull/90), [interface fixes](https://github.com/TugraDuygulu/gnosis/pull/94), [delivery](https://github.com/TugraDuygulu/gnosis/pull/92), [CSE311](https://github.com/TugraDuygulu/gnosis/pull/91), [CSE321](https://github.com/TugraDuygulu/gnosis/pull/93) and [UI evidence](https://github.com/TugraDuygulu/gnosis/pull/95) in that order. The two published drafts reflect 19 December. These refreshed sources incorporate the subsequent verification without changing the application. Peer approvals apply to the revisions named in the reviews.

- [Django](https://github.com/TugraDuygulu/gnosis/actions/runs/50651460699) ran all 313 tests on Linux. [Delivery](https://github.com/TugraDuygulu/gnosis/actions/runs/50651460737) passed 305 tests in the extracted package and skipped eight that require Git metadata. Emir checked [Ubuntu](https://github.com/TugraDuygulu/gnosis/issues/56#issuecomment-7890585082) and [Windows](https://github.com/TugraDuygulu/gnosis/issues/56#issuecomment-7890686145) installation, migrations, checksums, startup and both login pages. Omar ran 313/313 in a Windows clone without forcing UTF-8. The earlier Windows failure at d829bba and its targeted rerun remain historical.
- [Omar’s UI evidence](https://github.com/TugraDuygulu/gnosis/issues/55#issuecomment-7891614325) covers 64 release checks and a separate 97 browser input checks. [Ramazan’s recovery evidence](https://github.com/TugraDuygulu/gnosis/issues/57#issuecomment-7890623943) covers the ten-student fixture, access scopes, history, derived scores, timings and limits. Neither rehearsal nor production deployment follows from these results.
- [Emir](https://github.com/TugraDuygulu/gnosis/issues/36#issuecomment-7870154996) and [Omar](https://github.com/TugraDuygulu/gnosis/issues/36#issuecomment-7886735694) confirmed their work in both earlier drafts. [Ramazan](https://github.com/TugraDuygulu/gnosis/pull/91#issuecomment-7890887385) confirmed 0a25720 including Figure 4. His [technical review](https://github.com/TugraDuygulu/gnosis/pull/93#pullrequestreview-6430938293) covers bec3e14. Tuğra confirmed his own CSE311 and CSE321 contributions on 20 December. Subsequent changes to individual accounts should be checked with the member concerned.

The owner accepted [#55](https://github.com/TugraDuygulu/gnosis/issues/55#issuecomment-7892119628), [#56](https://github.com/TugraDuygulu/gnosis/issues/56#issuecomment-7892122683), [#57](https://github.com/TugraDuygulu/gnosis/issues/57#issuecomment-7892123743) and [#54](https://github.com/TugraDuygulu/gnosis/issues/54#issuecomment-7892125114) on 20 December. These four items account for the 26 points shown on page 3. This interim sum excludes #88 and #89. Update the final sprint totals under #60.

## Chart and workflow provenance

The [weekly counts](github-activity.csv) are the 20 December snapshot of [GitHub Contributors](https://api.github.com/repos/TugraDuygulu/gnosis/stats/contributors) and [code frequency](https://api.github.com/repos/TugraDuygulu/gnosis/stats/code_frequency). Read both against the same main revision, waiting for the calculated series if GitHub returns 202. Match the contributor login and Sunday UTC epoch to each row. Use the weekly commit field c and plot additions above zero and signed deletions below it. The table gives positive deletion magnitudes. The ten week starts run from 18 October through 20 December. The last week is partial. These four GitHub account totals do not measure individual time or represent every Git author string.

The [19 December data](https://github.com/TugraDuygulu/gnosis/blob/0a25720ce3cf03dccfc3cc729918b34439f7bb12/docs/reports/cse311/github-activity.csv) retain the earlier 147 account commits and +43,047/−3,874 lines. At bf9c793, 158 commits are credited to those accounts and the repository series totals +52,435/−4,160. Refresh at the final cutoff for #60. Keep the measurements separate from issue estimates.

The complete [CI YAML](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/.github/workflows/django.yml) and [delivery YAML](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/.github/workflows/release-artifact.yml) appear on pp. 9–11. Wrapped lines in Listing 2 share one line number. The [original review](https://github.com/TugraDuygulu/gnosis/pull/92#pullrequestreview-6399565568) and [corrections](https://github.com/TugraDuygulu/gnosis/pull/92#issuecomment-7870691316) explain why the workflow checks file signatures. The verified [artifact](https://github.com/TugraDuygulu/gnosis/actions/runs/50651460737/artifacts/17376576023) holds 291 regular source files in the archive. The uncompressed tar SHA-256 was `0e79e76b1255f53a38fe9760526b2d7707c2043a588fdc18b1e40c18c71e78b2`. The download expires, so retain the run, checksums and exact commit. The package is for local installation.

## Reproduce the twelve pages

From the relevant course folder, use an unused output directory. The build uses system Chrome with Playwright 1.62.1 and the local SVG files. Open the PDF at 125% and check every page. Browser printing should use A4 at 100%, no margins, no browser headers or footers and background graphics enabled. Font substitutions can affect page fit.

```sh
work=$(mktemp -d)
npm install --prefix "$work" playwright@1.62.1
NODE_PATH="$work/node_modules" node render.cjs "$work/proof.pdf"
pdfinfo "$work/proof.pdf"
pdftoppm -png -r 90 "$work/proof.pdf" "$work/page"
```

**Before final printing under #60.** Record actual Sprint 5 and 6 outcomes, refresh the figures at the agreed delivery cutoff, confirm chapter interpretations and credits, and proof the final paper copy. The technical result in #35 is separate from its review record.

## Traceability readback

Each canonical ID appears once below. Draft assembly moved from #56/#57 to #88/#89 under #36. The original matrix remains a historical reference. Page numbers refer to the 12-page preview. **Covered** means evidence and prose are present in this draft. **Snapshot** identifies statistics to refresh. **Partial**, **pending** and **unverified** identify remaining deliverables or missing confirmation. **Historical** records a checkpoint without turning it into new delivery. **Context** and **CSE321 only/detail** route another course’s technical treatment to #89/#61. All rows await applicable human review. Source codes use physical PDF pages: B = Brief, G = Guidelines, F311/F321 = the respective Report Format.


### Product

| ID | Requirement | Course source | Draft page | Disposition and evidence |
| --- | --- | --- | --- | --- |
| P01 | Maintain individual program-outcome scores in a web application | B 1, 16–17 · G 2, 7 | 1 | **Covered.** [PR #73](https://github.com/TugraDuygulu/gnosis/pull/73) and [PR #76](https://github.com/TugraDuygulu/gnosis/pull/76) · student reports and drilldowns. |
| P02 | Use the Acıbadem CSE outcomes for the first pilot | B 2, 21 · G 2, 4 | 1 | **Context.** [Pilot seed](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/core/management/commands/seed_pilot.py) · full department-outcome inventory belongs with #89. |
| P03 | Represent syllabus learning outcomes and assessment criteria separately | B 3–5 · G 5, 8 | 1 | **Context.** [Calculation policy](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/docs/calculation_policy.md) · syllabus, LOs and assessments are distinct; formal data design routes to #89. |
| P04 | Map one or more assessments to each LO with relative weights | B 5–12 · G 5–6 | 1 | **Covered.** [Calculation policy](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/docs/calculation_policy.md) · both relative-weight examples appear on p. 1. |
| P05 | Calculate course POs from mapped LOs | B 8–16 · G 5–6 | 1 | **Covered.** [Calculation policy](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/docs/calculation_policy.md) · course PO1 combines two LOs. |
| P06 | Reconcile the two instructor worked examples | B 11–16 · G 6 | 1 | **Covered.** [Calculation policy](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/docs/calculation_policy.md) · 86 and 580/7; PO1 and PO2 reconciled with the brief’s truncated LO2. |
| P07 | Combine contributing courses using distinct weights 1–5 | B 18–20 · G 7 | 1 | **Context.** [Calculation policy](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/docs/calculation_policy.md) · 1–5 course contributions and exact framework; technical detail belongs with #89. |
| P08 | Produce distinguishable profiles for multiple students and outcomes | B 16–17 · G 4, 7 | 1–2 | **Covered.** [PR #73](https://github.com/TugraDuygulu/gnosis/pull/73) · personal and cohort profiles with distinct data and scopes. |
| P09 | Build in Python and Django and keep code in the team repository | B 22 · G 3, 9, 12, 19 | 1, 7–9 | **Covered.** [Django workflow](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/.github/workflows/django.yml) · Python/Django, source and integration. |
| P10 | Demonstrate a functioning product and a useful differentiator | B 22 · G 9–10, 15 | 1–2, 12 | **Partial.** [#35](https://github.com/TugraDuygulu/gnosis/issues/35) and [#59](https://github.com/TugraDuygulu/gnosis/issues/59) · useful import/report workflows delivered; further differentiator unselected, final demo pending. |

### Department outcomes

| ID | Requirement | Course source | Draft page | Disposition and evidence |
| --- | --- | --- | --- | --- |
| O01 | PO1 — apply mathematics, science and engineering knowledge | B 2 · G 4 | 1 | **CSE321 detail.** [Eleven pilot outcomes](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/core/management/commands/seed_pilot.py) · department set acknowledged in §1; individual outcome definition belongs to #89. |
| O02 | PO2 — identify, formulate and solve engineering problems | B 2 · G 4 | 1 | **CSE321 detail.** [Eleven pilot outcomes](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/core/management/commands/seed_pilot.py) · department set acknowledged in §1; individual outcome definition belongs to #89. |
| O03 | PO3 — design a system under realistic constraints | B 2 · G 4 | 1 | **CSE321 detail.** [Eleven pilot outcomes](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/core/management/commands/seed_pilot.py) · department set acknowledged in §1; individual outcome definition belongs to #89. |
| O04 | PO4 — use modern engineering tools and information technology | B 2 · G 4 | 1 | **CSE321 detail.** [Eleven pilot outcomes](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/core/management/commands/seed_pilot.py) · department set acknowledged in §1; individual outcome definition belongs to #89. |
| O05 | PO5 — design experiments and interpret data | B 2 · G 4 | 1 | **CSE321 detail.** [Eleven pilot outcomes](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/core/management/commands/seed_pilot.py) · department set acknowledged in §1; individual outcome definition belongs to #89. |
| O06 | PO6 — work individually and across disciplines | B 2 · G 4 | 1 | **CSE321 detail.** [Eleven pilot outcomes](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/core/management/commands/seed_pilot.py) · department set acknowledged in §1; individual outcome definition belongs to #89. |
| O07 | PO7 — communicate orally and in writing, including technical reporting | B 2 · G 4 | 1 | **CSE321 detail.** [Eleven pilot outcomes](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/core/management/commands/seed_pilot.py) · department set acknowledged in §1; individual outcome definition belongs to #89. |
| O08 | PO8 — learn independently and follow developments | B 2 · G 4 | 1 | **CSE321 detail.** [Eleven pilot outcomes](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/core/management/commands/seed_pilot.py) · department set acknowledged in §1; individual outcome definition belongs to #89. |
| O09 | PO9 — apply professional ethics, responsibilities and standards | B 2 · G 4 | 1 | **CSE321 detail.** [Eleven pilot outcomes](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/core/management/commands/seed_pilot.py) · department set acknowledged in §1; individual outcome definition belongs to #89. |
| O10 | PO10 — understand project, risk and change management and entrepreneurship | B 2 · G 4 | 1 | **CSE321 detail.** [Eleven pilot outcomes](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/core/management/commands/seed_pilot.py) · department set acknowledged in §1; individual outcome definition belongs to #89. |
| O11 | PO11 — understand health, safety, environmental and legal effects | B 2 · G 4 | 1 | **CSE321 detail.** [Eleven pilot outcomes](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/core/management/commands/seed_pilot.py) · department set acknowledged in §1; individual outcome definition belongs to #89. |

### Academic responsibilities and design choices

| ID | Requirement | Course source | Draft page | Disposition and evidence |
| --- | --- | --- | --- | --- |
| Q01 | Who supplies the program outcomes? | B 2, 21 · G 4, 8 | 1 | **Context.** [Access matrix](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/docs/academic_roles.md) · Department supplies pilot outcomes; staff configure the framework. |
| Q02 | Who creates courses? | B 21 · G 8 | 1 | **Context.** [Access matrix](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/docs/academic_roles.md) · Administrators/coordinators maintain courses. |
| Q03 | Who creates learning outcomes? | B 3, 21 · G 8 | 1 | **Context.** [Access matrix](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/docs/academic_roles.md) · Curriculum configuration is a staff responsibility. |
| Q04 | Who enters percentages and mappings? | B 6–9, 21 · G 5, 8 | 1 | **Context.** [Calculation policy](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/docs/calculation_policy.md) · Staff enter the mappings; the calculators consume them. |
| Q05 | Who enters or corrects grades? | B 11, 21 · G 6, 8 | 1 | **Context.** [Access matrix](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/docs/academic_roles.md) · Assigned instructor corrections and audit; see also p. 2. |
| Q06 | When and how are grades entered? | B 21 · G 6, 8 | 1 | **Context.** [Access matrix](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/docs/academic_roles.md) · Individual edits and previewed CSV imports; p. 7 shows integration. |
| Q07 | What academic roles exist? | B 21 · G 8 | 1 | **Context.** [Access matrix](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/docs/academic_roles.md) · Administrator, coordinator, instructor and student. |
| Q08 | What can students see? | B 21 · G 8 | 1 | **Context.** [Access matrix](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/docs/academic_roles.md) · Own record and course evidence. |
| Q09 | What can instructors do? | B 21 · G 8 | 1 | **Context.** [Access matrix](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/docs/academic_roles.md) · Assigned offering grades and outcomes. |
| Q10 | What can the department head do? | B 21 · G 8 | 1 | **Context.** [Access matrix](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/docs/academic_roles.md) · The configured coordinator role supports departmental management; no separate department-head role is asserted. |
| Q11 | How does a course syllabus relate to POs? | B 3–4, 18–21 · G 7–8 | 1 | **Context.** [Calculation policy](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/docs/calculation_policy.md) · Syllabus informs curriculum LOs; mapping and contribution details belong with #89. |
| Q12 | What external integrations are possible? | B 21 · G 8 | 1 | **Context.** [Instructor guide](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/docs/grade_csv_import_guide.md) · File exchange through checked imports and exports; no external student-information-system integration claimed. |
| Q13 | What user interface supports the pilot? | B 21 · G 8 | 1 | **Covered for draft.** Pp. 2 and 12 cover role workflows and keyboard evidence. The [RC check](https://github.com/TugraDuygulu/gnosis/issues/55#issuecomment-7891614325) records the three grading states. |

### Process and delivery

| ID | Requirement | Course source | Draft page | Disposition and evidence |
| --- | --- | --- | --- | --- |
| D01 | Use one project and the same four students for both courses | B 22 · G 3, 9, 11–12, 19 | 1–2 | **Covered.** Team Nous roster and contributions; original joint checkpoint and [#27](https://github.com/TugraDuygulu/gnosis/issues/27). |
| D02 | Choose a team name and create the team GitHub repository | G 9, 12, 19 | 1 | **Covered.** [Team repository](https://github.com/TugraDuygulu/gnosis/) · team name and working URL on first page. |
| D03 | Register four names, team name and URL in shared sheet by 13 October | G 3, 12–13, 19 | — | **Unverified.** 13 Oct registration sheet receipt/owner confirmation absent. Roster is insufficient evidence. |
| D04 | Choose a backlog tool and form the backlog | G 14, 17, 19 · F311 1 | 1 | **Covered.** [#1](https://github.com/TugraDuygulu/gnosis/issues/1) through [#7](https://github.com/TugraDuygulu/gnosis/issues/7), [#27](https://github.com/TugraDuygulu/gnosis/issues/27), [#36](https://github.com/TugraDuygulu/gnosis/issues/36) · issue formation, Project and subsequent scope changes. |
| D05 | Skim Getting Real and Django documentation in the first week | G 19 | 12 | **Unverified.** Book practices evidenced; first-week reading by each member lacks a dated record. |
| D06 | Attend the 13 and 15 October kickoffs with questions | G 13, 19 | — | **Unverified.** October kickoff attendance or questions lack a dated team record. |
| D07 | CSE311 checkpoint presentation — tooling and tasking | G 3, 11, 13–14 | 1 | **Historical.** [#27](https://github.com/TugraDuygulu/gnosis/issues/27) · owner reported the joint talk completed 12 Nov. The original talk was a checkpoint. |
| D08 | CSE321 checkpoint presentation — data and system architecture | G 3, 11, 13–14 | — | **Historical.** [#13](https://github.com/TugraDuygulu/gnosis/issues/13) and [#27](https://github.com/TugraDuygulu/gnosis/issues/27) · same joint checkpoint; technical talk material belongs with #89. |
| D09 | Checkpoint talk content — backlog, allocation, estimation, length, sprint count and velocity | G 14 | 1–3 | **Historical.** 12 Nov combined report records tools, work and absence of point history then. Later sprint data is explicitly dated. [#14](https://github.com/TugraDuygulu/gnosis/issues/14). |
| D10 | Checkpoint talk content — component, class and data-model diagrams | G 14 | — | **Historical.** Preserve checkpoint evidence. The current component, class and ER figures are in #89, pp. 3 and 5–7. |
| D11 | Hand in CSE311 and CSE321 report material at checkpoint | G 3, 11, 13–14 | — | **Unverified.** Joint report PDF exists. Receipt or confirmation of physical checkpoint hand-in remains outstanding. |
| D12 | Checkpoint-specific limits — later instructor clarification | G 11, 13–14 (original) · later 11 Nov handoff (override) | — | **Historical.** Checkpoint used the later combined-report/talk limits. Separate six-section final reports follow F311/F321. |
| D13 | Demonstrate the finished product on 29–30 December | G 3, 11, 13, 15 | 12 | **Pending.** [#59](https://github.com/TugraDuygulu/gnosis/issues/59) · final demo due 29–30 Dec; retain actual demonstration evidence. |
| D14 | Deliver a separate printed six-section report for each course at the demo | G 11, 13, 15–18 · F311 1 · F321 1–2 | 12 | **Pending.** [#60](https://github.com/TugraDuygulu/gnosis/issues/60) / [#61](https://github.com/TugraDuygulu/gnosis/issues/61) · two separate printed reports at the demo. This PDF is an interim preview. |
| D15 | No separate cover. Top of page one includes team name, four members and GitHub URL | G 15–16 · F311 1 · F321 1 | 1 | **Covered.** First page has team, four names, repository URL and report content; no cover leaf. |
| D16 | Every illustration, graph, chart and image readable at 125% | G 16 · F311 1 · F321 1 | 4–6 | **Draft checked.** Five vector charts, labels and code-frequency table inspected at 125%. Recheck after final refresh and in print. |
| D17 | Every included code snippet readable at 125% | G 16 · F311 1 · F321 1 | 9–11 | **Draft checked.** Compared both YAML listings with source. Inspect both again after any workflow change and in physical proof. |

### Examples and course context

| ID | Requirement | Course source | Draft page | Disposition and evidence |
| --- | --- | --- | --- | --- |
| E01 | AI assistance is permitted. Demonstrated usefulness and correctness remain evaluated | G 9–10 · B 22 | 2 | **Covered.** [#34](https://github.com/TugraDuygulu/gnosis/issues/34) · explainable agent-assisted work, ownership, human review and attribution checks. |
| E02 | Student performance reporting is a useful-feature example | G 10 | 1–2 | **Example delivered.** [PR #73](https://github.com/TugraDuygulu/gnosis/pull/73) and [PR #76](https://github.com/TugraDuygulu/gnosis/pull/76) · student performance reporting. |
| E03 | Bulk grade ingestion is a useful-feature example | G 10 | 1–2, 7 | **Example delivered.** [PR #69](https://github.com/TugraDuygulu/gnosis/pull/69) and [PR #70](https://github.com/TugraDuygulu/gnosis/pull/70) · assigned-instructor CSV ingestion. |
| E04 | Automatic configuration from syllabus upload is an optional example | B 3–4, 21 · G 8, 10 | 1, 12 | **Optional.** [#46](https://github.com/TugraDuygulu/gnosis/issues/46) · staff configure mappings; automatic syllabus upload is an optional unimplemented example. |
| E05 | Grading context — one product, separate criteria, project worth 40% per course | B 22 · G 3, 9–11 | 1, 12 | **Context.** G 3, 9–11 · one product, two separate sets of grading criteria; 40% per course is course context. |

### CSE311 report

| ID | Requirement | Course source | Draft page | Disposition and evidence |
| --- | --- | --- | --- | --- |
| A01 | Prepare the final CSE311 report in its six prescribed sections | F311 1–2 · G 15–17 | 1–12 | **Covered.** Exactly six numbered sections in the preview. |
| A02 | State the punchline and key ingredient | F311 1 · G 17 | 1 | **Covered.** [#5](https://github.com/TugraDuygulu/gnosis/issues/5) · traceable outcomes and evidence coverage. |
| A03 | Explain initial backlog formation and subsequent management | F311 1 · G 14, 17, 19 | 1 | **Covered.** [#1](https://github.com/TugraDuygulu/gnosis/issues/1), [#27](https://github.com/TugraDuygulu/gnosis/issues/27), [#36](https://github.com/TugraDuygulu/gnosis/issues/36) · concrete initial and revised scope. |
| A04 | Attribute actual completed work to each person | F311 1 · G 14, 17 | 2 | **Draft covered.** All four members confirmed their respective contributions. See the dated revision references above. |
| A05 | Explain how difficulty was estimated | F311 1 · G 14, 17 | 3 | **Covered.** [#32](https://github.com/TugraDuygulu/gnosis/issues/32), [#33](https://github.com/TugraDuygulu/gnosis/issues/33), [#34](https://github.com/TugraDuygulu/gnosis/issues/34), [#35](https://github.com/TugraDuygulu/gnosis/issues/35), [#36](https://github.com/TugraDuygulu/gnosis/issues/36) · methods, exceptions and uncertainty. |
| A06 | State sprint duration | F311 1 · G 14, 17 | 3 | **Covered.** [#27](https://github.com/TugraDuygulu/gnosis/issues/27) · one-week iterations and exact windows. |
| A07 | State how many sprints were completed | F311 1 · G 14, 17 | 3 | **To date.** Four delivered increments, three closed controls, #35 meeting record outstanding. #36 awaits acceptance. #37 is scheduled. |
| A08 | State velocity and the basis of the measure | F311 1 · G 14, 17 | 3 | **To date.** Sprint 1 retrospective 16 is excluded. Sprints 2–4 yielded 16, 21 and 34, mean 23.7. Sprint 5 has 26 accepted points at this cutoff. Final velocity and carryover await closeout. |
| A09 | Include Tuğra Duygulu’s individual GitHub contribution chart | F311 1–2 · G 17 | 4 | **Snapshot.** [20 December weekly counts](github-activity.csv) · Fig. 1, TugraDuygulu, 52 commits. |
| A10 | Include Omar Vali’s individual GitHub contribution chart | F311 1–2 · G 17 | 4 | **Snapshot.** [20 December weekly counts](github-activity.csv) · Fig. 2, OmerV7, 56 commits. |
| A11 | Include Emir Becerik’s individual GitHub contribution chart | F311 1–2 · G 17 | 5 | **Snapshot.** [20 December weekly counts](github-activity.csv) · Fig. 3, emirbecerik, 26 commits. |
| A12 | Include Ramazan Öztekin’s individual GitHub contribution chart | F311 1–2 · G 17 | 5 | **Snapshot.** [20 December weekly counts](github-activity.csv) · Fig. 4, RA2127, 24 commits. |
| A13 | Include the repository code-frequency chart | F311 2 · G 17 | 6 | **Snapshot.** [20 December series](github-activity.csv) · Fig. 5, +52,435/−4,160 lines. Refresh at final cutoff. |
| A14 | Explain the actual development and integration branch model | F311 2 · G 17 | 7 | **Covered.** [PR #69](https://github.com/TugraDuygulu/gnosis/pull/69), [PR #74](https://github.com/TugraDuygulu/gnosis/pull/74) · dependent branches, synchronization, review and main. |
| A15 | State whether separate development, release or deployment branches were used | F311 2 · G 17 | 7 | **Covered.** [#7](https://github.com/TugraDuygulu/gnosis/issues/7) · task/integration branches; no persistent release/deployment branch evidenced at cutoff. |
| A16 | Share actual GitHub Actions YAML and distinguish CI, delivery and deployment | F311 2 · G 17 | 8–11 | **Covered.** Listings 1–2 contain both complete workflows at bf9c793. The release job builds and checks an installable archive. No deployment. |
| A17 | Synthesize particular workflow runs and their outcomes | F311 2 · G 17 | 8–9 | **Covered.** #74 failure, synchronization and reruns, #90/#94 on main and RC checkout vs package. See workflow links above. |
| A18 | Discuss genuinely adopted Getting Real practices and cite exact chapters | F311 2 · G 17, 19 | 12 | **Covered.** Chapters 4, 19, 30, 34 paired with traceable choices in [PR #73](https://github.com/TugraDuygulu/gnosis/pull/73), [PR #84](https://github.com/TugraDuygulu/gnosis/pull/84), [PR #71](https://github.com/TugraDuygulu/gnosis/pull/71) and [#43](https://github.com/TugraDuygulu/gnosis/issues/43). |

### CSE321 routing

| ID | Requirement | Course source | Draft page | Disposition and evidence |
| --- | --- | --- | --- | --- |
| T01 | Prepare all six prescribed CSE321 sections on the final release | F321 1–2 · G 15–16, 18 | — | **CSE321 only.** [#89](https://github.com/TugraDuygulu/gnosis/issues/89) / [#61](https://github.com/TugraDuygulu/gnosis/issues/61). |
| T02 | Describe current key features | F321 1 · G 18 | — | **CSE321 only.** [#89](https://github.com/TugraDuygulu/gnosis/issues/89) / [#61](https://github.com/TugraDuygulu/gnosis/issues/61). |
| T03 | Draw and discuss interactions between actual system components | F321 1 · G 14, 18 | — | **CSE321 only.** [#89](https://github.com/TugraDuygulu/gnosis/issues/89) / [#61](https://github.com/TugraDuygulu/gnosis/issues/61) · diagrams and design evidence [#55](https://github.com/TugraDuygulu/gnosis/issues/55). |
| T04 | Account for architecture examples and omitted services | F321 1 · G 14, 18 | — | **CSE321 only.** [#89](https://github.com/TugraDuygulu/gnosis/issues/89) / [#61](https://github.com/TugraDuygulu/gnosis/issues/61) · diagrams and design evidence [#55](https://github.com/TugraDuygulu/gnosis/issues/55). |
| T05 | Draw a class/object diagram and explain relationships | F321 1 · G 14, 18 | — | **CSE321 only.** [#89](https://github.com/TugraDuygulu/gnosis/issues/89) / [#61](https://github.com/TugraDuygulu/gnosis/issues/61) · diagrams and design evidence [#55](https://github.com/TugraDuygulu/gnosis/issues/55). |
| T06 | Draw the implemented data model and its relationships | F321 1 · G 14, 18 | — | **CSE321 only.** [#89](https://github.com/TugraDuygulu/gnosis/issues/89) / [#61](https://github.com/TugraDuygulu/gnosis/issues/61) · diagrams and design evidence [#55](https://github.com/TugraDuygulu/gnosis/issues/55). |
| T07 | Name every table and define the final inventory’s scope | F321 1 · G 18 | — | **CSE321 only.** [#89](https://github.com/TugraDuygulu/gnosis/issues/89) / [#61](https://github.com/TugraDuygulu/gnosis/issues/61) · inventory and measurements [#52](https://github.com/TugraDuygulu/gnosis/issues/52). |
| T08 | Measure final row counts for each table | F321 1 · G 18 | — | **CSE321 only.** [#89](https://github.com/TugraDuygulu/gnosis/issues/89) / [#61](https://github.com/TugraDuygulu/gnosis/issues/61) · inventory and measurements [#52](https://github.com/TugraDuygulu/gnosis/issues/52). |
| T09 | Measure final column counts for each table | F321 1 · G 18 | — | **CSE321 only.** [#89](https://github.com/TugraDuygulu/gnosis/issues/89) / [#61](https://github.com/TugraDuygulu/gnosis/issues/61) · inventory and measurements [#52](https://github.com/TugraDuygulu/gnosis/issues/52). |
| T10 | Measure each table’s raw size at the final stage | F321 1 · G 18 | — | **CSE321 only.** [#89](https://github.com/TugraDuygulu/gnosis/issues/89) / [#61](https://github.com/TugraDuygulu/gnosis/issues/61) · inventory and measurements [#52](https://github.com/TugraDuygulu/gnosis/issues/52). |
| T11 | Classify schema shape and explain normalization | F321 1 · G 18 | — | **CSE321 only.** [#89](https://github.com/TugraDuygulu/gnosis/issues/89) / [#61](https://github.com/TugraDuygulu/gnosis/issues/61). |
| T12 | Describe index types and demonstrate their use in queries | F321 1 · G 18 | — | **CSE321 only.** [#89](https://github.com/TugraDuygulu/gnosis/issues/89) / [#61](https://github.com/TugraDuygulu/gnosis/issues/61) · inventory and measurements [#52](https://github.com/TugraDuygulu/gnosis/issues/52). |
| T13 | Discuss materialized views as precomputation | F321 1 · G 18 | — | **CSE321 only.** [#89](https://github.com/TugraDuygulu/gnosis/issues/89) / [#61](https://github.com/TugraDuygulu/gnosis/issues/61). |
| T14 | Discuss analytical cubes as precomputation | F321 1 · G 18 | — | **CSE321 only.** [#89](https://github.com/TugraDuygulu/gnosis/issues/89) / [#61](https://github.com/TugraDuygulu/gnosis/issues/61). |
| T15 | State whether data is partitioned | F321 1 · G 18 | — | **CSE321 only.** [#89](https://github.com/TugraDuygulu/gnosis/issues/89) / [#61](https://github.com/TugraDuygulu/gnosis/issues/61). |
| T16 | State whether data is replicated | F321 1 · G 18 | — | **CSE321 only.** [#89](https://github.com/TugraDuygulu/gnosis/issues/89) / [#61](https://github.com/TugraDuygulu/gnosis/issues/61). |
| T17 | Support scalability claims with measurements and limits | F321 1 · G 18 | — | **CSE321 only.** [#89](https://github.com/TugraDuygulu/gnosis/issues/89) / [#61](https://github.com/TugraDuygulu/gnosis/issues/61) · inventory and measurements [#52](https://github.com/TugraDuygulu/gnosis/issues/52). |
| T18 | Explain fault tolerance in the different components | F321 1 · G 18 | — | **CSE321 only.** [#89](https://github.com/TugraDuygulu/gnosis/issues/89) / [#61](https://github.com/TugraDuygulu/gnosis/issues/61) · [Independent sign-off](https://github.com/TugraDuygulu/gnosis/issues/53#issuecomment-7674954648). |
| T19 | Demonstrate evidence for any backup/recovery claim | F321 1 · G 18 (fault-tolerance discussion) | — | **CSE321.** [Windows verification](https://github.com/TugraDuygulu/gnosis/issues/57#issuecomment-7890623943) on bf9c793 and CSE321 p. 14. |
| T20 | Explain where and how transactions are used | F321 1 · G 18 | — | **CSE321 only.** [#89](https://github.com/TugraDuygulu/gnosis/issues/89) / [#61](https://github.com/TugraDuygulu/gnosis/issues/61) · [Independent sign-off](https://github.com/TugraDuygulu/gnosis/issues/53#issuecomment-7674954648). |
| T21 | Name the actual isolation level and verified concurrency behavior | F321 1 · G 18 | — | **CSE321 only.** [#89](https://github.com/TugraDuygulu/gnosis/issues/89) / [#61](https://github.com/TugraDuygulu/gnosis/issues/61) · [Independent sign-off](https://github.com/TugraDuygulu/gnosis/issues/53#issuecomment-7674954648). |
| T22 | Explain explicit per-member teamwork | F321 2 · G 18 | 2 | **CSE321 only.** [#89](https://github.com/TugraDuygulu/gnosis/issues/89) / [#61](https://github.com/TugraDuygulu/gnosis/issues/61) · §2 of this draft supplies attribution context. |
