# CSE321 · evidence and reproduction record

[Preview](preview.pdf) · [Source](report.html) · [96 requirements](COVERAGE.md) · [Limitations](RELEASE-CHECKS.md)

[Sprint 5 candidate](https://github.com/TugraDuygulu/gnosis/commit/bf9c793942635dff1473dc9040763598c2efc34d) · `bf9c793942635dff1473dc9040763598c2efc34d` · [#36 candidate record](https://github.com/TugraDuygulu/gnosis/issues/36#issuecomment-7890488571)

The team integrated [recovery](https://github.com/TugraDuygulu/gnosis/pull/90), [interface fixes](https://github.com/TugraDuygulu/gnosis/pull/94), [delivery](https://github.com/TugraDuygulu/gnosis/pull/92), [CSE311](https://github.com/TugraDuygulu/gnosis/pull/91), [CSE321](https://github.com/TugraDuygulu/gnosis/pull/93) and [UI evidence](https://github.com/TugraDuygulu/gnosis/pull/95) in that order. The two published drafts reflect 19 December. These refreshed sources incorporate the subsequent verification without changing the application. Peer approvals apply to the revisions named in the reviews.

- [Django](https://github.com/TugraDuygulu/gnosis/actions/runs/50651460699) ran all 313 tests on Linux. [Delivery](https://github.com/TugraDuygulu/gnosis/actions/runs/50651460737) passed 305 tests in the extracted package and skipped eight that require Git metadata. Emir checked [Ubuntu](https://github.com/TugraDuygulu/gnosis/issues/56#issuecomment-7890585082) and [Windows](https://github.com/TugraDuygulu/gnosis/issues/56#issuecomment-7890686145) installation, migrations, checksums, startup and both login pages. Omar ran 313/313 in a Windows clone without forcing UTF-8. The earlier Windows failure at d829bba and its targeted rerun remain historical.
- [Omar’s UI evidence](https://github.com/TugraDuygulu/gnosis/issues/55#issuecomment-7891614325) covers 64 release checks and a separate 97 browser input checks. [Ramazan’s recovery evidence](https://github.com/TugraDuygulu/gnosis/issues/57#issuecomment-7890623943) covers the ten-student fixture, access scopes, history, derived scores, timings and limits. Neither rehearsal nor production deployment follows from these results.
- [Emir](https://github.com/TugraDuygulu/gnosis/issues/36#issuecomment-7870154996) and [Omar](https://github.com/TugraDuygulu/gnosis/issues/36#issuecomment-7886735694) confirmed their work in both earlier drafts. [Ramazan](https://github.com/TugraDuygulu/gnosis/pull/91#issuecomment-7890887385) confirmed 0a25720 including Figure 4. His [technical review](https://github.com/TugraDuygulu/gnosis/pull/93#pullrequestreview-6430938293) covers bec3e14. Tuğra confirmed his own CSE311 and CSE321 contributions on 20 December. Subsequent changes to individual accounts should be checked with the member concerned.

## Measurements and historical comparisons

| Evidence | Scope |
|---|---|
| [16 December snapshot](evidence/probe.json) | ed18a98. Includes the original unconfigured-class defect. |
| [19 December snapshot](evidence/307670c/probe.json) | 307670c. The UI fix had landed. Logical and SQLite record payload were 55,774 and 31,500 bytes. |
| [20 December inventory](evidence/bf9c793/table_metrics.md) and [probe](evidence/bf9c793/probe.json) | bf9c793. Logical and record payload are 55,777 and 31,503 bytes. The only three-byte difference at 350 students is in django_session. File allocation remains 434,176 bytes. |
| [Performance](evidence/bf9c793/performance.md), [raw summary](evidence/bf9c793/performance.json) and [plans](evidence/bf9c793/query_plans.md) | Local Python 3.14.4, Django 6.1.2, macOS arm64, SQLite 3.53.0. Request statuses, query counts and both fixture digests match 307670c. Query-plan text matches after replacing its source SHA. |
| [Original 55 comparisons](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/docs/data/performance_2026-12-13/comparison.md) | Emir’s Linux pair 6339cc6 and d829bba under #87. A rejected HTTP 400 and successful 302 represent different behavior. No throughput or cross-machine speedup claim. |
| [#53 experiments](https://github.com/TugraDuygulu/gnosis/issues/53#issuecomment-7655626028) and [final readback](https://github.com/TugraDuygulu/gnosis/issues/53#issuecomment-7674954648) | Earlier ac6a5c7 and d829bba tests, plus [technical assessment](https://github.com/TugraDuygulu/gnosis/issues/53#issuecomment-7657672678). The RC’s two-connection experiment is separate. |

## Recovery provenance

The [initial independent drill](https://github.com/TugraDuygulu/gnosis/issues/57#issuecomment-7699929583) on 68902e9 took 0.080 s for backup and 0.106 s for restore. At bf9c793, [Ramazan’s Windows run](https://github.com/TugraDuygulu/gnosis/issues/57#issuecomment-7890623943) took 0.047 s and 0.046 s. The backup and restored files both matched the SHA-256 **value recorded inside the manifest**, `fef67aa10696e4f86623acc4380f4d3ef4fc330c4ffa94239d2c1a6662763713`. This value identifies database bytes, not the JSON file itself. Five focused tests passed.

The [local backup](evidence/bf9c793/backuplog.txt) and [restore](evidence/bf9c793/restorelog.txt) took 0.023 s and 0.030 s on macOS. [Source](evidence/bf9c793/before.txt) and [restored results](evidence/bf9c793/after.txt) matched byte for byte. Separate seeds can differ because hashes and timestamps vary. Use the [runbook](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/docs/sqlite_recovery.md) with new private directories. Never add database files or account secrets to the evidence.

## Reproduce the 17 pages

From the relevant course folder, use an unused output directory. The build uses system Chrome with Playwright 1.62.1 and the local SVG files. Open the PDF at 125% and check every page. Browser printing should use A4 at 100%, no margins, no browser headers or footers and background graphics enabled. Font substitutions can affect page fit.

```sh
work=$(mktemp -d)
npm install --prefix "$work" playwright@1.62.1
NODE_PATH="$work/node_modules" node render.cjs "$work/proof.pdf"
pdfinfo "$work/proof.pdf"
pdftoppm -png -r 90 "$work/proof.pdf" "$work/page"
```

## Reproduce the inventory and local controls

Run the following from the folder containing this draft. The probe opens only the harness-created fictional 350-student database read-only and works on a temporary copy. Use a fresh checkout and keep all generated database files outside it.

```sh
set -eu
draft="$PWD"
work=$(mktemp -d)
git clone https://github.com/TugraDuygulu/gnosis.git "$work/gnosis"
cd "$work/gnosis"
git switch --detach bf9c793942635dff1473dc9040763598c2efc34d
git status --short
python3.14 -m venv "$work/venv"
py="$work/venv/bin/python"
"$py" -m pip install -r requirements.txt
"$py" -m pip check
"$py" manage.py check
"$py" manage.py makemigrations --check --dry-run
"$py" docs/tools/measure_performance.py --sizes 10 350 --warmup 1 --repeat 5 --details --output-dir "$work/run" --keep-databases "$work/fixtures"
"$py" "$draft/probe.py" "$work/fixtures/fixture-350.sqlite3" > "$work/probe.json"
"$py" manage.py test --verbosity 1
git diff --check
```

Both v1 digests are in performance.json. The harness uses DEBUG off, four test clients and 11 endpoints, with POST writes rolled back. The inventory includes 16 application tables, ten Django tables and sqlite_sequence. The six catalog pages are counted separately. Session values change between runs. Recheck the actual final dataset under #61.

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
| 14 | [Runbook](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/docs/sqlite_recovery.md) and [Windows drill](https://github.com/TugraDuygulu/gnosis/issues/57#issuecomment-7890623943) | 27 tables, 29 migrations, scopes, grades, single correction and LO/PO checks. The ten-student data include a deliberate correction. |
| 15-16 | `core/grade_editor.py:29,110,140,169`, `core/grade_import.py:196`, `core/grade_history.py:25`, `core/admin.py:55`, `core/reporting.py:183` | Write boundaries, signed snapshots, comparison against stored grade, audit watermark, nonce and error paths. See independent #53 records above and the focused commands below. |
| 17 | `git log --first-parent --oneline`, `git log --no-merges --format="%h %an %s" -- core docs`, linked PRs, [#36](https://github.com/TugraDuygulu/gnosis/issues/36) | Distinguish individual delivery from review, current responsibility and release approval. |

To reproduce the named failure controls alone, run the following in the same isolated clone. The eight selected cases passed in a separate local run in 0.618 s. CI also covers these cases in the full 313-test suite.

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
