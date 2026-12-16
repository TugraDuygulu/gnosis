# CSE321 · findings and release dependencies

**16 December 2026 · [#89](https://github.com/TugraDuygulu/gnosis/issues/89) · draft baseline ed18a98**

## Confirmed application defect under #55

**The coordinator can mistake an unconfigured class for a completed gradebook.** The [progress calculation](https://github.com/TugraDuygulu/gnosis/blob/ed18a985a675ca502c38f84fd60de9d3108ec8dd/core/views.py#L597) multiplies active students by assessment count and subtracts non-NULL grades. The [template](https://github.com/TugraDuygulu/gnosis/blob/ed18a985a675ca502c38f84fd60de9d3108ec8dd/core/templates/core/program_overview.html#L66) uses the result to choose a global message and the line 90 class label. Both conditions treat zero missing as completion even when there is nothing to grade.

The [probe](probe.py) created a separate fictional course, curriculum and offering, assigned one active enrollment, and requested its cohort in the coordinator overview. Every response was HTTP 200. See [overview in probe.json](evidence/probe.json).

| State | Summary | Class | Assessment |
|---|---|---|---|
| No assessments | All grades are in | Done | Incorrect. Display an unconfigured state. |
| One assessment, no mark | No completion text | 1 missing | Correct |
| Same assessment with a recorded 0 | All grades are in | Done | Correct |

**Consequence.** Staff could overlook missing setup. The score calculation and database records were separate from this display error. [#55](https://github.com/TugraDuygulu/gnosis/issues/55) already requires the three-way check. Verify the individual class and overall message, including a mixed selection with both configured and unconfigured classes. No application change accompanies this draft.

## Other boundaries to retain

- **Gradebook recovery.** After the roster shifts, newly visible rows can appear blank and unsaved. Use Reload grades to see the current data. The [independent verification](https://github.com/TugraDuygulu/gnosis/issues/53#issuecomment-7674954648) confirmed the stored grade, audit trail, off-page records and keyboard recovery. The UI wording and data integrity are separate concerns.
- **History retention.** The audit actor is a Django account. Deactivate former graders to preserve attribution. Further deletion protection requires a policy decision. See [role guidance](https://github.com/TugraDuygulu/gnosis/blob/ed18a985a675ca502c38f84fd60de9d3108ec8dd/docs/academic_roles.md).
- **Windows and archive tooling.** The independent Windows clone ran 292/293 tests under cp1254, then the affected test passed separately with UTF-8 mode. The source archive can also fail seven tooling tests requiring Git metadata. These are distinct causes. Keep normal clone CI, packaged-install smoke checks and Windows checks separately attributed. [#53](https://github.com/TugraDuygulu/gnosis/issues/53#issuecomment-7674954648) · [#56](https://github.com/TugraDuygulu/gnosis/issues/56#issuecomment-7709421966).
- **Scope of the pilot.** The 350-student fixture has one offering and two assessments. More classes, denser mappings, a different database backend, simultaneous production users and crash recovery remain outside these measurements. The academic treatment of repeated mapped courses remains unresolved. The report discloses the error rather than selecting an attempt.

## Sprint 5 review path

| Item | Evidence available | Remaining confirmation for this report |
|---|---|---|
| [#54](https://github.com/TugraDuygulu/gnosis/issues/54) | Emir approved the recovery procedure on open #90 at 68902e9. | Integration decision, release blocker triage and one exact candidate SHA after reviewing dependencies. |
| [#55](https://github.com/TugraDuygulu/gnosis/issues/55) | Figures on pp. 3, 5-7 were derived for this draft. Zero-assessment behavior reproduced. | Omar’s design review and updated UI evidence, followed by the agreed reviewer’s checks. Reconcile images and keys with the chosen build. |
| [#56](https://github.com/TugraDuygulu/gnosis/issues/56) | Emir’s clean installation on ed18a98 and source delivery on #92. | Review the open workflow PR and confirm a clean installation, run and artifact checksum on the selected candidate. |
| [#57](https://github.com/TugraDuygulu/gnosis/issues/57) | Ramazan’s successful independent Windows drill at 68902e9. | Recheck affected recovery behavior on the chosen candidate and verify the numbers on pp. 9-16. |
| [#89](https://github.com/TugraDuygulu/gnosis/issues/89) | Local six-section draft, PDF proof and matrix. | Ramazan checks data and verification, Omar checks figures, and each member confirms p. 17. Actual reviews still need recording. |

Draft assembly belongs to #89. #57 owns independent recovery. The six-week plan’s original assignment was superseded by the [Sprint 5 record](https://github.com/TugraDuygulu/gnosis/issues/36). Nothing in this checklist awards points.

## Sprint 6 and submission

1. [#58](https://github.com/TugraDuygulu/gnosis/issues/58) and [#59](https://github.com/TugraDuygulu/gnosis/issues/59) establish the final build and demonstrate the role, gradebook, import, report and recovery journeys with a fallback.
2. [#61](https://github.com/TugraDuygulu/gnosis/issues/61) requires independent acceptance, refreshed measurements on the exact final dataset, verified diagrams, repetition of relevant recovery checks and final member attribution. Compare table names and keys before carrying any number forward. Rebuild the PDF and update page references after layout changes.
3. Recheck figures and code at 125%, inspect an actual print, and bring the separate CSE321 and CSE311 hardcopies to the 29-30 December demo. Confirm actual hand-in and demo afterward. Historical registration, kickoff and checkpoint evidence remains separately classified in [COVERAGE.md](COVERAGE.md).

**Review status.** Tuğra authorized publishing the draft for peer review and individual attribution checks. Merge, issue closure and release selection remain separate decisions.
