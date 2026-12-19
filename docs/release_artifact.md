# Release artifact and clean installation

Use this page for #56. It describes what the
[release-artifact workflow](../.github/workflows/release-artifact.yml) builds and how to install a
revision from scratch. Nothing here deploys Gnosis: the workflow stops at a downloadable artifact.

## What the workflow does

| Step | What it checks |
| --- | --- |
| Build | `git archive` of the checked-out revision (`gnosis-<12-character SHA>.tar.gz`). Only tracked files are included, so the local `db.sqlite3`, `.venv/` and `.env` files never reach the artifact. [`check_release_archive.py`](tools/check_release_archive.py) then opens every regular file and fails the job if one starts with a SQLite database, WAL or rollback-journal header, whatever it is called. It also rejects SQLite extensions and `-journal`/`-wal`/`-shm` sidecars by name, and any `.env*` path, regardless of case. |
| Record | `SHA256SUMS` and `BUILD-INFO.txt` next to the archive. `BUILD-INFO.txt` holds the revision, ref, event, run URL, file count and the SHA-256 of the uncompressed tar. |
| Install | Checks the checksum, extracts the archive into an empty directory and creates a new virtual environment. Then it runs `pip install -r requirements.txt`, `pip check`, `manage.py check`, `makemigrations --check`, `migrate` on a new database and `seed_demo`. Finally it starts the development server and requires HTTP 200 from `/login/` and `/admin/login/`. |
| Upload | One workflow artifact named after the archive, holding the archive, `SHA256SUMS` and `BUILD-INFO.txt`. It is kept for 14 days. |

It runs on every push to `main`, on pull requests that change the workflow or `requirements.txt`,
and on demand (**Actions → Release artifact → Run workflow**, choosing a branch). The job has
`contents: read` permission only. It uses no secrets, does not persist the checkout token and
publishes nothing outside the run. The full regression suite stays in
[Django checks](../.github/workflows/django.yml), which runs on the same pushes and pull requests.

## Download and verify

Download the artifact from the run page, unzip it, then:

```sh
sha256sum --check SHA256SUMS          # macOS: shasum -a 256 --check SHA256SUMS
cat BUILD-INFO.txt
```

To check that the archive is exactly that revision, rebuild its uncompressed tar from a clone and compare the result with
`tar_sha256` in `BUILD-INFO.txt`. Compare the tar, not the `.tar.gz`: Git versions can compress
the same tar to different bytes. A pull-request run packages GitHub's merge commit, so fetch it
first with `git fetch origin pull/<number>/merge`.

```sh
git archive --format=tar --prefix=gnosis-<12-character SHA>/ <revision> | sha256sum
```

## Clean installation from a clone

Use Python 3.14 and a new directory. Do not copy an existing `db.sqlite3`. macOS/Linux:

```sh
git clone https://github.com/TugraDuygulu/gnosis.git && cd gnosis
git switch --detach <revision>
python3.14 -m venv .venv && . .venv/bin/activate
python -m pip install -r requirements.txt && python -m pip check
python manage.py check && python manage.py makemigrations --check --dry-run
python manage.py migrate && python manage.py test
python manage.py seed_demo && python manage.py runserver
```

Windows (PowerShell 5.1 or later, or Command Prompt), one command per line:

```powershell
git clone https://github.com/TugraDuygulu/gnosis.git
cd gnosis
git switch --detach <revision>
py -3.14 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m pip check
.venv\Scripts\python.exe manage.py check
.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.venv\Scripts\python.exe manage.py migrate
.venv\Scripts\python.exe manage.py test
.venv\Scripts\python.exe manage.py seed_demo
.venv\Scripts\python.exe manage.py runserver
```

## Limits

- The artifact is source code for local installation, not a deployed service. Settings keep
  `DEBUG = True` and the development secret-key fallback, and `runserver` is a development server.
- Run `python manage.py test` from a Git clone. Seven measurement-tool tests in
  `core/test_perf_fixture.py` record the source revision with `git` and fail in an extracted
  archive (286/293 at `ed18a98`). The installation check therefore runs configuration, migration,
  demo-data and HTTP checks on the archive, while Django checks runs the full suite on the same revision.
- Workflow artifacts expire and are visible to people with access to the repository's Actions
  runs. Keep the final selected revision's evidence (run URL, checksum) in the release issue.
