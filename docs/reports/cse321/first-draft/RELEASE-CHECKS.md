# CSE321 · findings and release dependencies

**19 December 2026 · [#89](https://github.com/TugraDuygulu/gnosis/issues/89) · draft baseline 307670c**

## Class progress corrected on main

The [original probe](evidence/probe.json) on ed18a98 showed “Done” with no assessments for an enrolled class. [#94](https://github.com/TugraDuygulu/gnosis/pull/94) changed [the overview](https://github.com/TugraDuygulu/gnosis/blob/307670c4262e669b2c562068b898c2cc32e9a73b/core/templates/core/program_overview.html#L66). The [same probe](evidence/307670c/probe.json) returned HTTP 200 for each case on 307670c. The probe checks the presence or absence of completion and missing messages. The class labels are independently visible in the template and the #55 browser checks.

| State | Summary | Class |
|---|---|---|
| No assessments | No false completion | No assessments |
| One assessment, no mark | No completion text | 1 missing |
| Same assessment with a recorded 0 | All grades are in | Done |

The mixed selection also reports unconfigured classes. [#95](https://github.com/TugraDuygulu/gnosis/pull/95) remains under review. Its check tool can choose the wrong database when a relative result directory is interpreted from two different working directories. Use only isolated fictional data and new absolute output locations for evaluation. Correct the directory handling and test preservation of an existing repository-relative file before distribution. The report uses the reproduced results and records this separate tool limitation.

## Other boundaries to retain

- **Gradebook recovery.** After the roster shifts, newly visible rows can appear blank and unsaved. Use Reload grades to see the current data. The [independent verification](https://github.com/TugraDuygulu/gnosis/issues/53#issuecomment-7674954648) confirmed the stored grade, audit trail, off-page records and keyboard recovery. The UI wording and data integrity are separate concerns.
- **History retention.** The audit actor is a Django account. Deactivate former graders to preserve attribution. Further deletion protection requires a policy decision. See [role guidance](https://github.com/TugraDuygulu/gnosis/blob/ed18a985a675ca502c38f84fd60de9d3108ec8dd/docs/academic_roles.md).
- **Windows and archive tooling.** The independent Windows clone ran 292/293 tests under cp1254, then the affected test passed separately with UTF-8 mode. The source archive can also fail seven tooling tests requiring Git metadata. These are distinct causes. Keep normal clone CI, packaged-install smoke checks and Windows checks separately attributed. [#53](https://github.com/TugraDuygulu/gnosis/issues/53#issuecomment-7674954648) · [#56](https://github.com/TugraDuygulu/gnosis/issues/56#issuecomment-7709421966).
- **Scope of the pilot.** The 350-student fixture has one offering and two assessments. More classes, denser mappings, a different database backend, simultaneous production users and crash recovery remain outside these measurements. The academic treatment of repeated mapped courses remains unresolved. The report discloses the error rather than selecting an attempt.

## Sprint 5 review path

| Item | Evidence available | Remaining confirmation for this report |
|---|---|---|
| [#54](https://github.com/TugraDuygulu/gnosis/issues/54) | #90 merged. Both the initial restore and a current-main repeat passed. | Select one SHA and record the disposition of blockers with links to checks. |
| [#55](https://github.com/TugraDuygulu/gnosis/issues/55) | #94 merged. Omar reviewed the draft figures. #95 adds evidence and reproduction tooling. | Correct the tool’s output isolation, reconcile captions, verify on the chosen candidate and confirm the changed Figure 1. |
| [#56](https://github.com/TugraDuygulu/gnosis/issues/56) | Installation on ed18a98 and a #92 archive trial. | Resolve exclusion and shell compatibility findings. Confirm clean install, startup, test scope and archive checksum at the selected SHA. |
| [#57](https://github.com/TugraDuygulu/gnosis/issues/57) | Independent Windows drill at 68902e9, technical review at 5e0f31b. | Check affected recovery scenarios on the selected revision and review updated measurement evidence. |
| [#89](https://github.com/TugraDuygulu/gnosis/issues/89) | Six sections, PDF proof and coverage. Omar and Ramazan checked their credits on 5e0f31b. | Confirm new contributions, technical changes and remaining attributions before acceptance. |

Draft assembly belongs to #89. #57 owns independent recovery. The six-week plan’s original assignment was superseded by the [Sprint 5 record](https://github.com/TugraDuygulu/gnosis/issues/36). Nothing in this checklist awards points.

## Sprint 6 and submission

1. [#58](https://github.com/TugraDuygulu/gnosis/issues/58) and [#59](https://github.com/TugraDuygulu/gnosis/issues/59) establish the final build and demonstrate the role, gradebook, import, report and recovery journeys with a fallback.
2. [#61](https://github.com/TugraDuygulu/gnosis/issues/61) requires independent acceptance, refreshed measurements on the exact final dataset, verified diagrams, repetition of relevant recovery checks and final member attribution. Compare table names and keys before carrying any number forward. Rebuild the PDF and update page references after layout changes.
3. Recheck figures and code at 125%, inspect an actual print, and bring the separate CSE321 and CSE311 hardcopies to the 29-30 December demo. Confirm actual hand-in and demo afterward. Historical registration, kickoff and checkpoint evidence remains separately classified in [COVERAGE.md](COVERAGE.md).

**Review status.** These revisions are local proposals against the reviewed first draft. Merge, issue closure and release selection remain separate decisions.
