# Release artifact and clean installation

The [course demonstration decision](https://github.com/TugraDuygulu/gnosis/issues/58#issuecomment-8120969983)
pins [`8361a6cdaa691db1f3b25f6009edc8412bb141ea`](https://github.com/TugraDuygulu/gnosis/commit/8361a6cdaa691db1f3b25f6009edc8412bb141ea).
Use a [separate clone](#clean-installation-from-a-clone) to inspect it even after the
Actions download expires. [Checkout CI](https://github.com/TugraDuygulu/gnosis/actions/runs/51761627251)
passed 360 tests. [Archive CI](https://github.com/TugraDuygulu/gnosis/actions/runs/51761627244)
passed 352 and skipped eight tests that need Git metadata.

## What the workflow does

| Step | What it checks |
| --- | --- |
| Build | `git archive` of the checked-out revision (`gnosis-<12-character SHA>.tar.gz`). Untracked databases, virtual environments and configuration stay local. [`check_release_archive.py`](tools/check_release_archive.py) then opens every regular file and fails the job if one starts with a SQLite database, WAL or rollback-journal header, whatever it is called. It also rejects common SQLite extensions and `-journal`/`-wal`/`-shm` sidecars by name, and any `.env*` path, regardless of case. |
| Record | `SHA256SUMS` and `BUILD-INFO.txt` next to the archive. `BUILD-INFO.txt` holds the revision, ref, event, run URL, file count and the SHA-256 of the uncompressed tar. |
| Install | Checks the checksum, extracts the archive into an empty directory and creates a new virtual environment. Then it runs `pip install -r requirements.txt`, `pip check`, `manage.py check`, `makemigrations --check`, the full `manage.py test` suite, `migrate` on a new database and `seed_demo`. Finally it starts the development server and requires HTTP 200 from `/login/` and `/admin/login/`. |
| Upload | One workflow artifact named after the archive stem, holding the archive, `SHA256SUMS` and `BUILD-INFO.txt`. It is kept for 14 days. |

[Release artifact](../.github/workflows/release-artifact.yml) runs on pushes to `main`, manual dispatch
and PRs that change `.github/workflows/release-artifact.yml` or `requirements.txt`.
The [Django checks workflow](../.github/workflows/django.yml) runs on pushes, PRs and manual dispatch
without those filters. A documentation PR normally runs only Django checks. Merging
it into `main` builds a separate package with its own revision and checksum. Neither
workflow deploys Gnosis or changes the approved demonstration build. Both jobs
request only `contents: read` and disable checkout credential persistence.

## Download and verify

For the approved build, get [artifact 17839690659](https://github.com/TugraDuygulu/gnosis/actions/runs/51761627244/artifacts/17839690659)
(`gnosis-8361a6cdaa69`, 14-day retention, scheduled expiry 8 January 2027 UTC).
Check the ZIP against the [recorded digests](https://github.com/TugraDuygulu/gnosis/issues/58#issuecomment-8068491855)
before extracting it into a new directory. To hash a file use `shasum -a 256` on
macOS, `sha256sum` on Linux or `Get-FileHash -Algorithm SHA256` in PowerShell,
followed by its filename. Inside the extracted directory, check the full
revision and run URL in `BUILD-INFO.txt` and verify the inner archive against both
`SHA256SUMS` and the recorded digest. Stop on any mismatch.

On macOS or Linux, expect an `OK` result for the archive.

```sh
cat BUILD-INFO.txt
shasum -a 256 --check SHA256SUMS  # Linux can use sha256sum --check SHA256SUMS
```

In PowerShell, compare the two displayed hashes manually.

```powershell
Get-Content BUILD-INFO.txt
Get-FileHash -Algorithm SHA256 gnosis-8361a6cdaa69.tar.gz
Get-Content SHA256SUMS
```

To install the verified package, extract `gnosis-8361a6cdaa69.tar.gz` into an
empty directory. Enter its `gnosis-8361a6cdaa69` folder, then start at virtual
environment creation in the [local setup](../README.md#local-setup). There is
no need to clone or run a second server.

## Clean installation from a clone

Run one command at a time in a new empty directory on macOS, Linux or
Windows PowerShell. Stop on any error.
Check that the last command prints the full approved SHA.

```sh
git clone https://github.com/TugraDuygulu/gnosis.git gnosis-review
cd gnosis-review
git switch --detach 8361a6cdaa691db1f3b25f6009edc8412bb141ea
git rev-parse HEAD
```

To compare source bytes with the original package, run this optional command
inside that clone, keeping the output outside it. Compare the SHA-256 of
`rebuilt.tar` with `tar_sha256` in the build record. Git versions can compress
the same input differently. Using `-o` avoids passing binary output through a
PowerShell text pipeline.

```sh
git archive --format=tar --prefix=gnosis-8361a6cdaa69/ -o ../rebuilt.tar HEAD
```

Follow [local setup](../README.md#local-setup) from virtual environment creation
using Python 3.14 and a fresh database. For the [local checks](development_workflow.md#local-checks-and-ci),
use the virtual environment's Python. The measurement tools write UTF-8 explicitly,
including on Windows.

## Optional browser check

[The UI tool](tools/release_ui_check.py) requires Playwright for Python, an installed
Edge (`msedge`, default) or Chrome (`chrome`) browser and a trusted local copy of
`axe.min.js`. These extras are separate from the application requirements.
[The selected package test](https://github.com/TugraDuygulu/gnosis/issues/59#issuecomment-8077647456)
used Playwright 1.58.0 and axe-core 4.10.2. Check `axe.min.js` against the
[recorded SHA-256](data/ui_release_2026-12-18/README.md) before running it.

From the project root, use a Python environment with Playwright and the pinned
dependencies. Put the axe file in the parent directory and choose an unused output name.

```sh
python -X utf8 docs/tools/release_ui_check.py ../ui-results --axe ../axe.min.js --channel msedge
```

If Playwright is in a separate environment, run that environment's Python and
pass the **absolute** path to the project's Python with `--django-python`.
Child processes start in the project root. The tool creates two disposable
fictional databases, starts two loopback servers and writes results, screenshots
and logs. Keep the output private. To build just the databases with Django,
replace the options after the directory with `--prepare-only` and use a new
directory. This path requires no browser, Playwright or axe.

The 64 checks include reflow and automated accessibility checks at 1366, 390
and 320 pixels. These viewport tests cannot establish physical phone, Safari
or screen-reader behavior. [The other browser probes](https://github.com/TugraDuygulu/gnosis/issues/59#issuecomment-8120970849)
have separate results.

## Limits

- The artifact is source code for local installation, not a deployed service. Settings keep
  `DEBUG = True` and the development secret-key fallback, and `runserver` is a development server.
- Eight tests in [the measurement suite](../core/test_perf_fixture.py) need the Git
  executable and the project root must be a Git checkout. An archive skips
  these tests with “needs a Git checkout”.
- The guard reads only the first bytes of each regular file. It cannot
  detect a database compressed inside a nested archive.
- Actions downloads require access to the run and expire. For other revisions,
  use that run’s build information and archive name. A PR run can package a
  temporary merge commit. Check the full SHA before comparing two builds.
