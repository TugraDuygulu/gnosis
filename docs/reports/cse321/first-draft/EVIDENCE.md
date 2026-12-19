# Gnosis CSE321 · evidence and reproduction record

**19 December 2026 · Team Nous · [#89](https://github.com/TugraDuygulu/gnosis/issues/89)**

[Read the draft](preview.pdf) · [Edit the HTML](report.html) · [Check the 96 requirements](COVERAGE.md) · [Review limitations and release dependencies](RELEASE-CHECKS.md)

## What each revision supports

| Evidence | Revision and source | Permitted interpretation |
|---|---|---|
| Draft application, schema and fresh local checks | [ed18a985a675ca502c38f84fd60de9d3108ec8dd](https://github.com/TugraDuygulu/gnosis/tree/ed18a985a675ca502c38f84fd60de9d3108ec8dd) | Main includes [#90](https://github.com/TugraDuygulu/gnosis/pull/90) and [#94](https://github.com/TugraDuygulu/gnosis/pull/94). The initial 16 December evidence on ed18a98 stays in evidence/. The current run is separate in [307670c](evidence/307670c/). |
| Paired measurements | [6339cc6b8bc6a381b163e3e79b1b7617946b3941](https://github.com/TugraDuygulu/gnosis/commit/6339cc6b8bc6a381b163e3e79b1b7617946b3941) and [d829bba91838e26388548466f21676842cc7ab56](https://github.com/TugraDuygulu/gnosis/commit/d829bba91838e26388548466f21676842cc7ab56) | Emir’s before/after results, merged through [#87](https://github.com/TugraDuygulu/gnosis/pull/87). [Procedure](https://github.com/TugraDuygulu/gnosis/blob/ed18a985a675ca502c38f84fd60de9d3108ec8dd/docs/data/performance_2026-12-13/README.md) and [55 pairs](https://github.com/TugraDuygulu/gnosis/blob/ed18a985a675ca502c38f84fd60de9d3108ec8dd/docs/data/performance_2026-12-13/comparison.md). |
| Independent consistency | [ac6a5c72bd0096438865b3e5cf6a87d27d178141](https://github.com/TugraDuygulu/gnosis/issues/53#issuecomment-7655626028), [acceptance qualifications](https://github.com/TugraDuygulu/gnosis/issues/53#issuecomment-7657672678) and [d829bba final check](https://github.com/TugraDuygulu/gnosis/issues/53#issuecomment-7674954648) | Ramazan’s two sessions, 94 focused tests and four overlapping probes on the QA candidate. The corrected gradebook journey and clean Windows clone are on d829bba. Keep these distinct. |
| Recovery | [68902e91986c779073c0d2def0e34a4a6b5559f4](https://github.com/TugraDuygulu/gnosis/pull/90) | Merged #90, approved by Emir. [Author run](https://github.com/TugraDuygulu/gnosis/issues/54#issuecomment-7694179357) and [Ramazan’s independent #57 drill](https://github.com/TugraDuygulu/gnosis/issues/57#issuecomment-7699929583). Await final RC. |
| Installation and artifact | [09e683f7e2b96c218e4122432bc8038e90a19f28](https://github.com/TugraDuygulu/gnosis/pull/92), [#56 record](https://github.com/TugraDuygulu/gnosis/issues/56#issuecomment-7709421966) | Open PR. Clean installation tested on ed18a98. [Delivery run](https://github.com/TugraDuygulu/gnosis/actions/runs/49358558757) packaged the test merge 3a99d55bdd40582f31c42c8b383d9caa7ed562f2. The archive exclusion issue remains open. No deployment. |
| Presentation precedent | [bdb0756cb1e6420d6067c3fc4d17d66b625b8234](https://github.com/TugraDuygulu/gnosis/pull/91) | Reviewed CSE311 HTML source, vector figures, A4 print rules, provenance and coverage method. Emir’s first approval covered that draft. The subsequent 69915d9 revision awaits renewed review. |

**Academic sources.** The two-page CSE321 Report Format controls the six headings, first-page roster, illustration/code readability and physical delivery. The Team Project Guidelines, especially physical pp. 4-8 and 15-18, and the Team Project Brief, pp. 1-22, supply the outcome sequence, pilot, design questions, worked examples and final-demo requirements. The November 1 local working preview and November 12 joint checkpoint were read as dated records. Their earlier 15-model scope predates identity links and import receipts. The December matrix and its [repository version](https://github.com/TugraDuygulu/gnosis/blob/ed18a985a675ca502c38f84fd60de9d3108ec8dd/docs/reports/academic-requirements.md) agreed for every ID, label and physical source-page field. Live #36 and #89 supersede older draft ownership in the six-week plan.

## Build the PDF from editable sources

The source of truth for this draft is [report.html](report.html) with the four editable SVGs under [figures](figures/). Text, evidence labels and table values are in the HTML. The print stylesheet is inline. Figures use text and vector paths. No network resources or private fonts are fetched. Changes to measurements require an editorial update to the tables and narrative.

Open the HTML in desktop Chrome with the figures in place. Print to PDF using A4, 100% scale, no browser headers or footers, background graphics enabled, no extra margins. The exact proof here used macOS, Georgia/Arial/Menlo, Chrome 159.0.8154.108 and Playwright 1.62.1. Different font metrics can change line wrapping. For the automated checks and the same print path, start in this first-draft folder with Chrome, Node.js and npm installed.

```sh
tools_dir=$(mktemp -d)
npm install --prefix "$tools_dir" playwright@1.62.1
NODE_PATH="$tools_dir/node_modules" node render.cjs "$tools_dir/review.pdf"
pdfinfo "$tools_dir/review.pdf"
pdftoppm -png -r 90 "$tools_dir/review.pdf" "$tools_dir/page"
```

The script decodes each figure, checks page width and footer clearance, and fails on unexpected page count or overflow. For this proof **17 A4 pages** rendered. We inspected all pages digitally at 90 dpi (1.25 pixels per PDF point) and checked width and footer clearance in the print layout. Physical print proof and review of the new material remain pending.

## Checks added on 19 December

- [Omar’s figure readback](https://github.com/TugraDuygulu/gnosis/pull/93#pullrequestreview-6400410301) compared the earlier model and ER panels against the implementation. Figure 1 now includes the staff forms that use the ORM directly. [Ramazan’s review](https://github.com/TugraDuygulu/gnosis/pull/93#pullrequestreview-6412734403) covers pp. 9–17 at 5e0f31b. Neither review covers later edits.
- [#95](https://github.com/TugraDuygulu/gnosis/pull/95) supplied screenshot and design inputs, without replacing the diagrams. Its script at 9cb11de reproduced both supplied summaries in isolated Chrome runs with absolute output paths, 47/64 on ed18a98 and 64/64 on the PR merge tree. The latter has the same application code as 307670c. See [the path limitation](RELEASE-CHECKS.md) before using the tool. The comparison covers 29 states at 1366, 390 and 320 CSS pixels plus specific journeys. No physical-device or comprehensive accessibility claim follows.
- In an additional macOS run of the [recovery procedure](https://github.com/TugraDuygulu/gnosis/blob/307670c4262e669b2c562068b898c2cc32e9a73b/docs/sqlite_recovery.md) on 307670c, SQLite 3.53.0 reported 0.020 s each for backup and restore. Both copies hashed to fbe3c492e74c55e4f1e9075da78c4ad7e5c33a97c9cd6474cab05d1f3b037e66. The two checks returned integrity ok, zero FK violations and identical application readbacks. This run stays separate from Ramazan’s Windows drill.

## Reproduce the inventory and local controls

Start in this folder. The commands create an independent clone and temporary environment. The supplied [probe](probe.py) expects the repository root as its working directory and only the fictional 350-student database produced by this run. It opens that file read-only, checks its identity, copies it through SQLite’s backup interface to its own temporary database, and creates separate temporary files for the UI and locking controls.

```sh
draft="$PWD"
work=$(mktemp -d)
git clone https://github.com/TugraDuygulu/gnosis.git "$work/gnosis"
cd "$work/gnosis"
git switch --detach 307670c4262e669b2c562068b898c2cc32e9a73b
git rev-parse HEAD
git status --short
python3.14 -m venv "$work/venv"
py="$work/venv/bin/python"
"$py" -m pip install -r requirements.txt
"$py" docs/tools/measure_performance.py --sizes 10 350 --warmup 1 --repeat 5 \
  --details --output-dir "$work/run" --keep-databases "$work/fixtures"
"$py" "$draft/probe.py" "$work/fixtures/fixture-350.sqlite3" > "$work/probe.json"
"$py" -m pip check
"$py" manage.py check
"$py" manage.py makemigrations --check --dry-run
"$py" manage.py test --verbosity 1
git diff --check
```

The fresh clone was detached at 307670c with source_dirty=false. Its tool hashes and runtime are in [performance.json](evidence/307670c/performance.json). The run used Python 3.14.4, Django 6.1.2, SQLite 3.53.0 and macOS arm64. Dependency, Django, migration-drift and diff checks passed. **303 tests passed locally.** [Main CI](https://github.com/TugraDuygulu/gnosis/actions/runs/50150197564) passed the same count. This tests the application before the proposed report edits.

The harness migrates a new SQLite file per size, signs four test clients in, measures 11 endpoints with DEBUG disabled, rolls back trial POSTs and checks the fixture digest again. The [performance summary](evidence/307670c/performance.md), [per-table values](evidence/307670c/table_metrics.md), [captured endpoint plans](evidence/307670c/query_plans.md) and [probe results](evidence/307670c/probe.json) contain only fictional or aggregate evidence. Keep database images and login/session contents out of the report.

| Students | Fixture SHA-256 | Local comparison with #87 after |
|---:|---|---|
| 10 | `968270a4bf3f5586d3623ddca9329d4f858db3f127263b89f44979d8bd592e62` | 11/11 endpoint query counts, status sets and submitted fields agree |
| 350 | `c32650b4c6638513aa281bd5884ac5d76d66001cbf2f97acabdc89b7d15cdbc0` | 11/11 agree |

The 350-row fixture’s inventory from the second read equaled the harness inventory including every index and page count. The session row data occupied one byte less in aggregate than on 16 December. No application table changed in size. Repeated runs may vary in session byte length, timestamps, elapsed times and even file allocation. Compare semantics and scope before comparing bytes. The digest deliberately leaves out session contents and randomized authentication fields. Record each run separately. On Windows use Python UTF-8 mode for the known measurement comparison issue.

## Source and experiment map

All repository paths here are rooted at the application revision above unless a PR is specified.

| PDF | What to inspect | What to verify |
|---|---|---|
| 1-2 | `core/management/commands/seed_pilot.py`, `core/perf_fixture.py:110`, `core/tests.py:129`, `core/services/{lo_calculator,po_calculator,student_po_calculator}.py` | Eleven departmental descriptions. Score uses observed weight. Coverage retains total weight. The 3:2 course example on p. 2 is illustrative. The three student rows come from probe.json. |
| 3-5 | `config/settings.py:46`, `core/access.py:21`, `core/reporting.py:137`, `core/report_views.py`, `core/report_csv.py:17`, `core/grade_editor.py` | Role gates, form checks, object selection and common report structure. Figure 2 is a focused UML view of models and report values. |
| 6-8 | `core/models.py:6-450`, `core/migrations/`, probe.json → relationships | Compared all 22 core foreign-key triples against both ER panels. The full JSON also contains nine infrastructure edges, including the Admin actor and content type. The receipt is independent. Django PROTECT and SET_NULL describe ORM deletion behavior. |
| 9-10 | `docs/tools/sqlite_inventory.py`, probe.json → inventory, migrations | 27 enumerated tables, 114 columns, 55 indexes, 29 applied migrations, no pending migrations. dbstat includes six additional catalog pages. Integrity ok, zero FK violations. |
| 11-12 | `core/turkish_search.py`, `core/services/report_inputs.py`, `core/test_report_performance.py:70`, `core/views.py:461` | See the four direct EXPLAIN cases in probe.json and the real endpoint SELECTs in query_plans.md. The displayed SQL uses SQLite ? parameters. Django passes %s placeholders to its adapter. |
| 13 | `core/test_report_independent.py:336`, `core/views.py:597`, `core/templates/core/program_overview.html:66` | Offering mean 40 and cohort mean 45. The separate empty-assessment control is documented in RELEASE-CHECKS.md. |
| 14 | [#90 operator instructions](https://github.com/TugraDuygulu/gnosis/blob/68902e91986c779073c0d2def0e34a4a6b5559f4/docs/sqlite_recovery.md), [#57 independent data](https://github.com/TugraDuygulu/gnosis/issues/57#issuecomment-7699929583) | Independent Windows run. Same SHA-256 within the backup/restore pair, `21fb3bfd914de4486baceb303dff44d951641b71640d82fcae18efa544f9d077`. The drill used a separately corrected fictional fixture. |
| 15-16 | `core/grade_editor.py:29,110,140,169`, `core/grade_import.py:196`, `core/grade_history.py:25`, `core/admin.py:55`, `core/reporting.py:183` | Write boundaries, signed snapshots, comparison against stored grade, audit watermark, nonce and error paths. See independent #53 records above and the focused commands below. |
| 17 | `git log --first-parent --oneline`, `git log --no-merges --format="%h %an %s" -- core docs`, linked PRs, [#36](https://github.com/TugraDuygulu/gnosis/issues/36) | Distinguish individual delivery from review, current responsibility and release approval. |

To reproduce the named failure controls alone, run the following in the same isolated clone. All eight passed separately in 0.622 seconds. They are a subset of the 303 tests above.

```sh
"$py" manage.py test \
  core.test_grade_history.GradeHistoryTests.test_failed_second_log_rolls_back_all_grades_and_history \
  core.test_grade_import.PreviewTests.test_later_audit_failure_rolls_back_grades_events_and_nonce \
  core.test_gradebook_pages.LargeClassGradebookTests.test_stale_row_rolls_back_the_whole_page \
  core.test_stale_admin_grade.StaleAdminGradeTests.test_stale_form_preserves_newer_grade_audit_and_reports_then_fresh_save \
  core.test_stale_admin_grade.OverlappingAdminCorrectionTests \
  core.test_assessment_maximum.AssessmentMaximumConcurrencyTests
```

The fresh lock experiment uses two private SQLite connections and one scratch table per journal mode. A changes 80 to 75 under BEGIN IMMEDIATE. B reads 80, fails to acquire its own immediate write transaction, then reads 75 after A commits. The probe timeout is 200 ms. The migrated application’s observed timeout is 5,000 ms. The probe does not time browser interaction, crash recovery or production concurrency. See [SQLite isolation](https://sqlite.org/isolation.html), [transaction behavior](https://sqlite.org/lang_transaction.html), [online backup](https://sqlite.org/backup.html), [dbstat](https://sqlite.org/dbstat.html) and [query-plan notation](https://sqlite.org/eqp.html).
