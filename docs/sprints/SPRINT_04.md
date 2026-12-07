# Sprint 4 commitment · 7–13 December 2026

The team met on Monday, 7 December, immediately after the Computer Architecture
lecture. It accepted the [Sprint 3 goal](https://github.com/TugraDuygulu/gnosis/issues/34).
All four issues (#46–49) closed, delivering **21/21 points, velocity 21 and zero
carryover**. The [integrated application](https://github.com/TugraDuygulu/gnosis/actions/runs/47661322080)
passed 232 tests with no expected failures. Reviewers agreed to follow changed
navigation to its actual destination and verify keyboard behavior where relevant.
Each reviewer owns that check for the changes they review. The project leader
confirmed the shared responsibility and closed the Sprint 3 record on 7 December.

## Goal and original commitment

Measure reporting performance and support safe, bounded grade entry for a large
fictional class. Verify that administrative changes preserve grades and their
history. The team discussed the scope and difficulty of each issue and agreed
on **34 points with zero incoming carryover**.

| Work item | Implementation or verification owner | Original points |
| --- | --- | ---: |
| [#50 Reporting performance](https://github.com/TugraDuygulu/gnosis/issues/50) | Tuğra | 8 |
| [#51 Large-class gradebook](https://github.com/TugraDuygulu/gnosis/issues/51) | Omar | 8 |
| [#52 Shared measurement fixtures and baseline](https://github.com/TugraDuygulu/gnosis/issues/52) | Emir | 5 |
| [#53 Independent consistency verification](https://github.com/TugraDuygulu/gnosis/issues/53) | Ramazan | 5 |
| [#78 Assessment maximum protection](https://github.com/TugraDuygulu/gnosis/issues/78) | Tuğra | 3 |
| [#79 Stale administrative grade edits](https://github.com/TugraDuygulu/gnosis/issues/79) | Tuğra | 5 |

## Handoffs and acceptance

1. Emir plans to start #52 on Monday evening. First publish the deterministic
   10/100/350-student fixtures and a reproducible baseline. Tuğra and Omar use
   those same inputs throughout #50 and #51 so before/after comparisons measure
   application changes. Ramazan can prepare independent cases in parallel.
2. Both Admin fixes block release. For #78, every supported administrative
   surface must reject a maximum below a recorded grade. For #79, an older
   administrative correction must preserve a newer grade and its audit trail.
   Prefer the existing revision-checked editor and atomic grade/history service.
   Preserve existing permissions and use disposable fictional data.
3. Ramazan verifies rejected and valid edits, grade history and rollback
   independently under #53. Use the integrated gradebook and both Admin fixes
   for final evidence. The two implementation estimates are counted only on
   #78 and #79. Capture the revision, fixture and observed SQLite behavior for
   the [academic requirements checklist](../reports/academic-requirements.md).

The [control issue](https://github.com/TugraDuygulu/gnosis/issues/35) records
the approved handoffs and target dates. Omar reviews #78 and Emir reviews #79. The
[Project](https://github.com/users/TugraDuygulu/projects/1/views/2) holds live
assignments and status. The team will continue discussing a distinctive new
feature. It has selected no feature or estimate for the 34-point commitment.
