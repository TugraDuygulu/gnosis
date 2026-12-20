# CSE321 · findings and release dependencies

**20 December 2026 · [#89](https://github.com/TugraDuygulu/gnosis/issues/89) · Sprint 5 verification RC bf9c793**

## Class progress corrected on main

The [original probe](evidence/probe.json) on ed18a98 showed “Done” with no assessments for an enrolled class. [#94](https://github.com/TugraDuygulu/gnosis/pull/94) changed [the overview](https://github.com/TugraDuygulu/gnosis/blob/307670c4262e669b2c562068b898c2cc32e9a73b/core/templates/core/program_overview.html#L66). The [intermediate probe](evidence/307670c/probe.json) and the [RC probe](evidence/bf9c793/probe.json) each returned HTTP 200 for all three cases. The probe checks the presence or absence of completion and missing messages. The class labels are independently visible in the template and the #55 browser checks.

| State | Summary | Class |
|---|---|---|
| No assessments | No false completion | No assessments |
| One assessment, no mark | No completion text | 1 missing |
| Same assessment with a recorded 0 | All grades are in | Done |

The [RC check](https://github.com/TugraDuygulu/gnosis/issues/55#issuecomment-7891614325) confirmed all three classes in one coordinator view. It also confirmed correct behavior when filtering to PILOT331 alone. Omar matched the unchanged diagrams to the release code and the earlier [125% review](https://github.com/TugraDuygulu/gnosis/pull/93#pullrequestreview-6430156091).

## Running the UI tool from a different directory

[The correction](https://github.com/TugraDuygulu/gnosis/pull/95#issuecomment-7886570032) resolves the output folder relative to the caller and refuses pre-existing database destinations. The [interpreter option](https://github.com/TugraDuygulu/gnosis/blob/bf9c793942635dff1473dc9040763598c2efc34d/docs/tools/release_ui_check.py#L397-L416) has a different meaning. Child processes start from the repository root. A relative interpreter can point at the wrong environment or fail before seeding. Use an absolute interpreter path when supplying the option. If the active interpreter already has all dependencies, omit the override.

```sh
repo="$(git rev-parse --show-toplevel)"
python "$repo/docs/tools/release_ui_check.py" "$(mktemp -d)/run" --django-python "$repo/.venv/bin/python" --axe "$HOME/tools/axe.min.js" --channel chrome
```

Run the example from inside a fresh checkout with a project .venv, Playwright in the invoking environment, Chrome and an installed axe file at the shown path. Adjust paths for the machine. In PowerShell from the checkout root, capture `$py = (Resolve-Path .venv/Scripts/python.exe).Path` and pass `--django-python "$py"`. Keep an absolute script path if changing working directory. A failed start can leave an empty output folder. Choose a fresh destination for the retry.

An additional outside-directory test reproduced FileNotFoundError with a caller-relative interpreter. The failed output folder contained no files. An absolute interpreter and --prepare-only created both fictional databases in a different fresh output folder. No RC code change is needed. The ordinary 64 checks are reproducible from the [integrated tool and documentation](https://github.com/TugraDuygulu/gnosis/tree/bf9c793942635dff1473dc9040763598c2efc34d/docs/data/ui_release_2026-12-18). Omar’s separate 97 browser-input checks are recorded individually in #55. Keep the extra script, results and screenshots with the verifier for the demo. A separate evidence PR is optional. Browser events and scripted option selection leave physical-device and screen-reader testing outside this result.

## Remaining limitations

- **Shifted gradebook pages.** A changed roster can display blank-looking unsaved cells after rejection. Reload grades to get committed values. The [independent check](https://github.com/TugraDuygulu/gnosis/issues/53#issuecomment-7674954648) verified stored data, history and keyboard recovery.
- **History.** Deactivate former graders to retain attribution. Deleting accounts can remove linked Admin log entries.
- **Single host.** The consistency tests do not demonstrate automatic failover, crash recovery or non-SQLite behavior. The benchmark uses one offering and two assessments. A repeated mapped course raises an explicit calculation error while academic retake policy is unresolved.
- **Delivery.** [#92](https://github.com/TugraDuygulu/gnosis/pull/92) fixed Windows measurement-file encoding and the archive guard. [Emir’s Windows archive](https://github.com/TugraDuygulu/gnosis/issues/56#issuecomment-7890686145) passed 305 tests with eight Git skips. [Omar’s Windows clone](https://github.com/TugraDuygulu/gnosis/issues/55#issuecomment-7891614325) passed all 313 without forcing UTF-8. No production service was deployed.

## Sprint 6

Use #58–61 for the approved release, cold-start demonstration, offline fallback, role checks, final dataset inventory, member confirmation and paper proof. Retain dated earlier evidence and identify any changed code. Print separate reports for the 29–30 December delivery window. Record actual submission only after it occurs.
