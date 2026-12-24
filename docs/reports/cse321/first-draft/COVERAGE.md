# CSE321 academic coverage · 20 December 2026

The 96 unique IDs, requirement names and source-page references match both the original **Gnosis Academic Requirements Matrix**, Traceability sheet, and its [repository copy](https://github.com/TugraDuygulu/gnosis/blob/307670c4262e669b2c562068b898c2cc32e9a73b/docs/reports/academic-requirements.md). This readback adds current evidence. It preserves the workbook’s original issue references. [#36](https://github.com/TugraDuygulu/gnosis/issues/36) moved draft assembly from #57 to [#89](https://github.com/TugraDuygulu/gnosis/issues/89), with #61 for final acceptance. #57 retains independent recovery verification. The parallel CSE311 route is #88 and #60. Cross-references use the local 20 December 12-page CSE311 draft. The published 0a25720 draft is ten pages.

Page numbers refer to the [17-page PDF](preview.pdf) unless labeled 311. B is the Team Project Brief, G the Team Project Guidelines, and F311/F321 the official course report formats. Source pages count physical PDF pages from one. A covered answer documents the current design. Measured values must be refreshed on the final dataset. Configured outcomes have definitions without necessarily having evidence. Historical and unverified items are kept separate from current delivery. The published draft received scoped reviews at bec3e14. The revisions of 20 December await review.

## Revision key

- **App, Roles, Schema, Math, Read, Write, Pilot** refer to [bf9c793](https://github.com/TugraDuygulu/gnosis/tree/bf9c793942635dff1473dc9040763598c2efc34d), the selected Sprint 5 application. The pilot uses the eleven published outcome descriptions. See the [evidence map](EVIDENCE.md).
- **Run** is the RC [probe](evidence/bf9c793/probe.json), [table inventory](evidence/bf9c793/table_metrics.md) and [endpoint results](evidence/bf9c793/performance.md). **Bench** is the original 6339cc6 to d829bba comparison in #87. **Locks** includes the two RC probe connections and [Ramazan’s experiments](https://github.com/TugraDuygulu/gnosis/issues/53#issuecomment-7655626028).
- **Restore** cites the [independent Windows drill](https://github.com/TugraDuygulu/gnosis/issues/57#issuecomment-7890623943). **QA** includes the [final UI checks](https://github.com/TugraDuygulu/gnosis/issues/55#issuecomment-7891614325) and [prior acceptance](https://github.com/TugraDuygulu/gnosis/issues/53#issuecomment-7674954648).
- **Team** points to p. 17 and [#36](https://github.com/TugraDuygulu/gnosis/issues/36). **History** refers to November evidence. **Release** means final delivery work under #58–61. **311** routes to the [companion draft](../../cse311/COVERAGE.md). **Original issue references** retain the matrix snapshot. Current draft owners use #88 and #89.

## CSE321 report requirements

| ID | Requirement and source | Page | Draft status | Evidence and remaining action | Original issue references |
|---|---|---|---|---|---|
| T01 | Prepare all six prescribed CSE321 sections on the final release (F321 1–2 · G 15–16, 18) | 1-17 | Proof 01 | Six sections refreshed with PR #97 (0c76f4d, 6beabd1) evidence and p. 13 clarification. Final SHA lock pending #58 merge. | #13, #57, #61 |
| T02 | Describe current key features (F321 1 · G 18) | 1-2 | Covered | Read. Operational features, precision and source tracing. | #13, #38–49, #57, #61 |
| T03 | Draw and discuss interactions between actual system components (F321 1 · G 14, 18) | 3-4 | RC checked | Omar confirmed the unchanged interaction paths and figures under #55. | #13, #55, #57, #61 |
| T04 | Account for architecture examples and omitted services (F321 1 · G 14, 18) | 3, 12, 14 | Covered | App. Actual filesystem, SQLite and CSV paths. Explicit absence of optional services. | #55, #57, #61 |
| T05 | Draw a class/object diagram and explain relationships (F321 1 · G 14, 18) | 5 | RC checked | Schema. Focused UML diagram and operations match the selected application. | #13, #55, #57, #61 |
| T06 | Draw the implemented data model and its relationships (F321 1 · G 14, 18) | 6-8 | RC checked | Schema. Two ER panels cover all 22 application foreign keys, including grade/audit boundaries and a separate receipt. | #2, #3, #52, #55, #57, #61 |
| T07 | Name every table and define the final inventory’s scope (F321 1 · G 18) | 9-10 | Measured | Run. 16 application + 10 Django + sqlite_sequence. Catalog bytes separate. | #3, #52, #57, #61 |
| T08 | Measure final row counts for each table (F321 1 · G 18) | 9-10 | Measured | Run. Counts for 27 tables on 350-student data unchanged on bf9c793 and PR #97 (0c76f4d). Re-verify on final #58 SHA. | #52, #57, #61 |
| T09 | Measure final column counts for each table (F321 1 · G 18) | 9-10 | Measured | Run. Physical columns by table, 68 application columns and 114 across the inventory. | #3, #52, #57, #61 |
| T10 | Measure each table’s raw size at the final stage (F321 1 · G 18) | 9-10 | Measured | Run. 434,176 B (106 pages) and logical payload (55,772 B) confirmed on PR #97 (0c76f4d, Windows); per-table dbstat bytes need macOS/Linux refresh on final #58 SHA. | #52, #57, #61 |
| T11 | Classify schema shape and explain normalization (F321 1 · G 18) | 8 | Covered | Schema. Transactional normalization, alternate keys, deliberate redundancy and cross-parent validation. | #2, #3, #57, #61 |
| T12 | Describe index types and demonstrate their use in queries (F321 1 · G 18) | 11 | Measured | Run. Composite lookup, covering search, exact identifier and folded-name scan. | #4, #50, #52, #57, #61 |
| T13 | Discuss materialized views as precomputation (F321 1 · G 18) | 3, 12 | Answered | Read. No materialized results. Batching is local to a report. | #50, #57, #61 |
| T14 | Discuss analytical cubes as precomputation (F321 1 · G 18) | 12 | Answered | Read. No cube. Results are derived on demand. | #57, #61 |
| T15 | State whether data is partitioned (F321 1 · G 18) | 12 | Answered | App. No data partitioning. A gradebook page bounds requests. | #57, #61 |
| T16 | State whether data is replicated (F321 1 · G 18) | 12, 14 | Answered | Restore. Single file and point-in-time recovery. No replica. | #54, #57, #61 |
| T17 | Support scalability claims with measurements and limits (F321 1 · G 18) | 11-13 | Measured | Bench. Paired Linux evidence, bf9c793 macOS checks, and PR #97 (0c76f4d) Windows run (student HTML 28→30, others unchanged). No load inference. | #50–52, #57, #61 |
| T18 | Explain fault tolerance in the different components (F321 1 · G 18) | 13-16 | Covered | QA. Validation, lost response, lock, rollback, single-file risk and fallback. | #35, #53, #54, #57, #61, #78, #79 |
| T19 | Demonstrate evidence for any backup/recovery claim (F321 1 · G 18 (fault-tolerance discussion)) | 14 | Verified on RC + #97 | Restore. Windows backup/restore verified on bf9c793 (0.047/0.046 s) and PR #97 0c76f4d (0.118/0.104 s); repeat on final #58 SHA. | #54, #57, #58, #61 |
| T20 | Explain where and how transactions are used (F321 1 · G 18) | 15-16 | Covered | Write. Correction, page, import, model and read transaction boundaries with failure controls. | #11, #42, #44, #53, #57, #61, #78, #79 |
| T21 | Name the actual isolation level and verified concurrency behavior (F321 1 · G 18) | 16 | Measured | Locks. Private connections, serialized writers, DELETE/WAL probes, and 360/360 tests on PR #97 (0c76f4d, 6beabd1) with snapshot/ABA/delete guards. | #13, #53, #57, #61, #79 |
| T22 | Explain explicit per-member teamwork (F321 2 · G 18) | 17 | Draft covered | Team. Three peer attributions confirmed on bec3e14. Tuğra confirmed his own account on 20 December. | #27, #56, #57, #60, #61 |

## Product requirements

| ID | Requirement and source | Page | Draft status | Evidence and remaining action | Original issue references |
|---|---|---|---|---|---|
| P01 | Maintain individual program-outcome scores in a web application (B 1, 16–17 · G 2, 7) | 1-3, 13 | Covered | Read. Profiles are calculated from current marks at request time. | #5, #8, #38, #46 |
| P02 | Use the Acıbadem CSE outcomes for the first pilot (B 2, 21 · G 2, 4) | 1, 9 | Covered | Pilot. Eleven CSE descriptions on fictional records. No assertion of institutional approval. | #8, #9, #59 |
| P03 | Represent syllabus learning outcomes and assessment criteria separately (B 3–5 · G 5, 8) | 5-7 | Covered | Schema. Curriculum LO, offering assessment and mapping are separate entities. | #2, #3, #5 |
| P04 | Map one or more assessments to each LO with relative weights (B 5–12 · G 5–6) | 1-2, 7 | Covered | Math. Normalize positive relative weights per target LO and offering. | #5, #12 |
| P05 | Calculate course POs from mapped LOs (B 8–16 · G 5–6) | 2, 7 | Covered | Math. Strength is adjusted for coverage before combination. | #5, #8, #12 |
| P06 | Reconcile the two instructor worked examples (B 11–16 · G 6) | 2 | Covered | Math. Reconciles 82/84 schematic and 82.9/85.0 precision example. | #5, #8 |
| P07 | Combine contributing courses using distinct weights 1–5 (B 18–20 · G 7) | 2, 7, 13 | Covered | Math. Active enrollment, exact framework and separate 1-5 weight. | #8, #12, #46 |
| P08 | Produce distinguishable profiles for multiple students and outcomes (B 16–17 · G 4, 7) | 2, 13 | Measured | Run. Three individual profiles, aggregate denominator and cohort control. | #46, #47, #48 |
| P09 | Build in Python and Django and keep code in the team repository (B 22 · G 3, 9, 12, 19) | 1, 3, 16 | Covered | App. Python 3.14, Django 6.1.2, SQLite, team repository. | #1, #7 |
| P10 | Demonstrate a functioning product and a useful differentiator (B 22 · G 9–10, 15) | 1, 13-15 | Partial | Read. Bulk import, tracing and cohort reports demonstrated in tests. Final product demo remains open. No extra feature claimed. | #42–49, #58, #59, #35 |

## Department outcomes

| ID | Requirement and source | Page | Draft status | Evidence and remaining action | Original issue references |
|---|---|---|---|---|---|
| O01 | PO1 — apply mathematics, science and engineering knowledge (B 2 · G 4) | 1, 2, 9 | Configured | Pilot. Engineering foundations. Seeded definition. This performance fixture intentionally lacks a contribution for this PO. | #9, #46 |
| O02 | PO2 — identify, formulate and solve engineering problems (B 2 · G 4) | 1, 2, 9 | Measured | Pilot. Problem solving. Contributing fixture mappings and measured results on pp. 2 and 13. | #9, #46 |
| O03 | PO3 — design a system under realistic constraints (B 2 · G 4) | 1, 2, 9 | Measured | Pilot. Design under constraints. Contributing fixture mappings and measured results on pp. 2 and 13. | #9, #46 |
| O04 | PO4 — use modern engineering tools and information technology (B 2 · G 4) | 1, 2, 9 | Configured | Pilot. Modern tools. Seeded definition. This performance fixture intentionally lacks a contribution for this PO. | #9, #46 |
| O05 | PO5 — design experiments and interpret data (B 2 · G 4) | 1, 2, 9 | Configured | Pilot. Experimentation. Seeded definition. This performance fixture intentionally lacks a contribution for this PO. | #9, #46 |
| O06 | PO6 — work individually and across disciplines (B 2 · G 4) | 1, 2, 9 | Configured | Pilot. Teamwork. Seeded definition. This performance fixture intentionally lacks a contribution for this PO. | #9, #46 |
| O07 | PO7 — communicate orally and in writing, including technical reporting (B 2 · G 4) | 1, 2, 9 | Configured | Pilot. Communication. Seeded definition. This performance fixture intentionally lacks a contribution for this PO. | #9, #46 |
| O08 | PO8 — learn independently and follow developments (B 2 · G 4) | 1, 2, 9 | Configured | Pilot. Independent learning. Seeded definition. This performance fixture intentionally lacks a contribution for this PO. | #9, #46 |
| O09 | PO9 — apply professional ethics, responsibilities and standards (B 2 · G 4) | 1, 2, 9 | Configured | Pilot. Ethics. Seeded definition. This performance fixture intentionally lacks a contribution for this PO. | #9, #46 |
| O10 | PO10 — understand project, risk and change management and entrepreneurship (B 2 · G 4) | 1, 2, 9 | Configured | Pilot. Project and risk management. Seeded definition. This performance fixture intentionally lacks a contribution for this PO. | #9, #46 |
| O11 | PO11 — understand health, safety, environmental and legal effects (B 2 · G 4) | 1, 2, 9 | Configured | Pilot. Health, safety and societal effects. Seeded definition. This performance fixture intentionally lacks a contribution for this PO. | #9, #46 |

## Academic design decisions

| ID | Requirement and source | Page | Draft status | Evidence and remaining action | Original issue references |
|---|---|---|---|---|---|
| Q01 | Who supplies the program outcomes? (B 2, 21 · G 4, 8) | 1, 4 | Answered | Pilot. Department definitions are loaded into a versioned framework. | #9, #38, #40 |
| Q02 | Who creates courses? (B 21 · G 8) | 4, 6 | Answered | Roles. Coordinator or administrator using academic management. | #18, #38, #40 |
| Q03 | Who creates learning outcomes? (B 3, 21 · G 8) | 4, 6 | Answered | Roles. Authorized configuration staff record syllabus LOs per curriculum. | #2, #38, #40 |
| Q04 | Who enters percentages and mappings? (B 6–9, 21 · G 5, 8) | 2, 4, 7 | Answered | Schema. Configured by authorized staff. Assessment weights, strengths and curriculum weights have different targets. | #5, #8, #38 |
| Q05 | Who enters or corrects grades? (B 11, 21 · G 6, 8) | 4, 15 | Answered | Write. Assigned instructors and authorized editors. Full Admin uses the correction service. | #11, #38, #42, #53, #78, #79 |
| Q06 | When and how are grades entered? (B 21 · G 6, 8) | 1, 15 | Answered | Write. On marking or later correction via individual, page or assigned-instructor import flows. | #11, #42–45 |
| Q07 | What academic roles exist? (B 21 · G 8) | 4 | Answered | Roles. Four academic roles with a separate legacy staff compatibility path. | #38–41 |
| Q08 | What can students see? (B 21 · G 8) | 1, 4 | Answered | Roles. Own enrollments, grades and outcomes. | #38–41, #46, #48 |
| Q09 | What can instructors do? (B 21 · G 8) | 4, 15 | Answered | Roles. Assigned classes and grading. No general instructor program export. | #38–44, #46, #48 |
| Q10 | What can the department head do? (B 21 · G 8) | 4 | Answered | Roles. Coordinator represents department oversight. No separate head role or department-level partition. | #38, #40, #57 |
| Q11 | How does a course syllabus relate to POs? (B 3–4, 18–21 · G 7–8) | 2, 6-7 | Answered | Schema. Syllabus to curriculum LO, mappings, versioned POs and curriculum contributions. | #2, #8, #57 |
| Q12 | What external integrations are possible? (B 21 · G 8) | 3-4, 15 | Answered | Read. CSV exchange. An institutional data integration would need a separate agreement. | #42, #46, #55, #57 |
| Q13 | What user interface supports the pilot? (B 21 · G 8) | 1, 3-4, 13 | RC verified | QA. 64 release and 97 additional input checks. Playwright mobile widths and keyboard checks do not establish physical-device or screen-reader acceptance. | #39, #43, #47, #49, #59 |

## Shared process and delivery

| ID | Requirement and source | Page | Draft status | Evidence and remaining action | Original issue references |
|---|---|---|---|---|---|
| D01 | Use one project and the same four students for both courses (B 22 · G 3, 9, 11–12, 19) | 1, 17 | Covered | Team. Same four members and repository for both courses. | #27, #60, #61 |
| D02 | Choose a team name and create the team GitHub repository (G 9, 12, 19) | 1 | Covered | Team. Nous, Gnosis and repository URL. | #1, #27, #60, #61 |
| D03 | Register four names, team name and URL in shared sheet by 13 October (G 3, 12–13, 19) | Process | Unverified | History. A dated registration entry or confirmation would be needed to prove the deadline. | #27 (context) |
| D04 | Choose a backlog tool and form the backlog (G 14, 17, 19 · F311 1) | 311 p. 1 | Cross-report | 311. GitHub Issues and Projects backlog. | #14, #27, #56, #60 |
| D05 | Skim Getting Real and Django documentation in the first week (G 19) | Process | Unverified | History. Subsequent use cannot establish when each person first read the material. | #14, #56 (adjacent) |
| D06 | Attend the 13 and 15 October kickoffs with questions (G 13, 19) | Process | Unverified | History. Kickoff attendance and questions need first-hand evidence. | #27 (context) |
| D07 | CSE311 checkpoint presentation — tooling and tasking (G 3, 11, 13–14) | Checkpoint | Historical | History. Owner confirmed joint presentation on 12 November. | #14, #27 |
| D08 | CSE321 checkpoint presentation — data and system architecture (G 3, 11, 13–14) | Checkpoint | Historical | History. Combined checkpoint included technical material. | #13, #27 |
| D09 | Checkpoint talk content — backlog, allocation, estimation, length, sprint count and velocity (G 14) | Checkpoint | Partial | History. Earlier preparation exists. Exact oral coverage and original numerical estimates cannot be reconstructed. | #14, #27 |
| D10 | Checkpoint talk content — component, class and data-model diagrams (G 14) | Checkpoint | Partial | History. Design drawings exist. Exact slide contents presented still require historical evidence. | #13, #27 |
| D11 | Hand in CSE311 and CSE321 report material at checkpoint (G 3, 11, 13–14) | Checkpoint | Unverified | History. The two-page checkpoint report exists. Physical hand-in requires confirmation. | #13, #14, #27 |
| D12 | Checkpoint-specific limits — later instructor clarification (G 11, 13–14 (original) · later 11 Nov handoff (override)) | Checkpoint | Historical | History. Joint instructions superseded the original split timing. Actual talk duration is unverified. | #13, #14, #27, #59 |
| D13 | Demonstrate the finished product on 29–30 December (G 3, 11, 13, 15) | 17 | Pending | Release. Final demo is scheduled for 29-30 December. Confirm actual presentation separately. | #37, #58, #59 |
| D14 | Deliver a separate printed six-section report for each course at the demo (G 11, 13, 15–18 · F311 1 · F321 1–2) | 1-17 | Pending | Release. Separate six-section draft. Final paper copies and hand-in still due. | #37, #59–61 |
| D15 | No separate cover. Top of page one includes team name, four members and GitHub URL (G 15–16 · F311 1 · F321 1) | 1 | Covered | Team. No standalone cover. Team, members and URL at top. | #56, #57, #60, #61 |
| D16 | Every illustration, graph, chart and image readable at 125% (G 16 · F311 1 · F321 1) | 3, 5-7 | Draft checked | Omar verified the four unchanged diagrams. Rendered and inspected again at 125%. Recheck final print. | #55–57, #60, #61 |
| D17 | Every included code snippet readable at 125% (G 16 · F311 1 · F321 1) | 11, 15 | Draft checked | QA. SQL, command and CSV header legible in the digital proof. Repeat on final print. | #56, #57, #60, #61 |

## Examples and context

| ID | Requirement and source | Page | Draft status | Evidence and remaining action | Original issue references |
|---|---|---|---|---|---|
| E01 | AI assistance is permitted. Demonstrated usefulness and correctness remain evaluated (G 9–10 · B 22) | 1, 17 | Context | Team. AI assistance acknowledged. Team owns verification and demo. | #27, #34, #59 |
| E02 | Student performance reporting is a useful-feature example (G 10) | 1-4, 13 | Implemented example | Read. Scoped report and cohort differentiation. | #46–48, #59 |
| E03 | Bulk grade ingestion is a useful-feature example (G 10) | 1, 15 | Implemented example | Write. Single-use confirmed CSV with explicit limits. | #42–45, #59 |
| E04 | Automatic configuration from syllabus upload is an optional example (B 3–4, 21 · G 8, 10) | 4 | Optional | Roles. Staff enter configurations manually. No automatic syllabus extraction. | #38, #57 (context) |
| E05 | Grading context — one product, separate criteria, project worth 40% per course (B 22 · G 3, 9–11) | 1, 17 | Context | History. One product and two course submissions. The 40% weighting is course context. | #27, #60, #61 |

## CSE311 cross-references

| ID | Requirement and source | Page | Draft status | Evidence and remaining action | Original issue references |
|---|---|---|---|---|---|
| A01 | Prepare the final CSE311 report in its six prescribed sections (F311 1–2 · G 15–17) | 311 pp. 1-12 | Cross-report | 311. Final update under #60. | #14, #56, #60 |
| A02 | State the punchline and key ingredient (F311 1 · G 17) | 311 pp. 1 | Cross-report | 311. Final update under #60. | #14, #56, #60 |
| A03 | Explain initial backlog formation and subsequent management (F311 1 · G 14, 17, 19) | 311 pp. 1 | Cross-report | 311. Final update under #60. | #14, #27, #56, #60 |
| A04 | Attribute actual completed work to each person (F311 1 · G 14, 17) | 17 | Draft covered | Team. Three peer credits confirmed at bec3e14. Tuğra confirmed his account on 20 December. | #32–34, #56, #60 |
| A05 | Explain how difficulty was estimated (F311 1 · G 14, 17) | 311 pp. 3 | Cross-report | 311. Final update under #60. | #32–35, #56, #60 |
| A06 | State sprint duration (F311 1 · G 14, 17) | 311 pp. 3 | Cross-report | 311. Final update under #60. | #27, #32–37, #60 |
| A07 | State how many sprints were completed (F311 1 · G 14, 17) | 311 pp. 3 | Cross-report | 311. Final update under #60. | #27, #32–37, #60 |
| A08 | State velocity and the basis of the measure (F311 1 · G 14, 17) | 311 pp. 3 | Cross-report | 311. Final update under #60. | #32–34, #56, #60 |
| A09 | Include Tuğra Duygulu’s individual GitHub contribution chart (F311 1–2 · G 17) | 311 pp. 4 | Cross-report | 311. Final update under #60. | #14, #56, #60 (#42, #46 evidence) |
| A10 | Include Omar Vali’s individual GitHub contribution chart (F311 1–2 · G 17) | 311 pp. 4 | Cross-report | 311. Final update under #60. | #14, #56, #60 (#43, #47 evidence) |
| A11 | Include Emir Becerik’s individual GitHub contribution chart (F311 1–2 · G 17) | 311 pp. 5 | Cross-report | 311. Final update under #60. | #14, #56, #60 (#44, #48 evidence) |
| A12 | Include Ramazan Öztekin’s individual GitHub contribution chart (F311 1–2 · G 17) | 311 pp. 5 | Cross-report | 311. Final update under #60. | #14, #56, #60 (#45, #49 evidence) |
| A13 | Include the repository code-frequency chart (F311 2 · G 17) | 311 pp. 6 | Cross-report | 311. Final update under #60. | #14, #56, #60 |
| A14 | Explain the actual development and integration branch model (F311 2 · G 17) | 311 pp. 7 | Cross-report | 311. Final update under #60. | #7, #14, #56, #60 |
| A15 | State whether separate development, release or deployment branches were used (F311 2 · G 17) | 311 pp. 7 | Cross-report | 311. Final update under #60. | #7, #56, #58, #60 |
| A16 | Share actual GitHub Actions YAML and distinguish CI, delivery and deployment (F311 2 · G 17) | 311 pp. 8-11 | Cross-report | 311. Final update under #60. | #7, #56, #60 |
| A17 | Synthesize particular workflow runs and their outcomes (F311 2 · G 17) | 311 pp. 8-9 | Cross-report | 311. Final update under #60. | #7, #48, #56, #60 |
| A18 | Discuss genuinely adopted Getting Real practices and cite exact chapters (F311 2 · G 17, 19) | 311 pp. 12 | Cross-report | 311. Final update under #60. | #14, #47, #48, #56, #60 |
