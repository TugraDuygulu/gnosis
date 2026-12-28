# Gnosis

Gnosis shows how assessment grades contribute to a student's learning outcomes
(LOs) and program outcomes (POs). Open a score to see which grades count, how
much weight they carry and what evidence is still missing.

**Team Nous** · CSE311 Software Engineering · CSE321 Data Systems

Tuğra Duygulu, Omar Vali, Emir Becerik and Ramazan Öztekin

[Try it locally](#local-setup) · [Approved build](https://github.com/TugraDuygulu/gnosis/issues/58#issuecomment-8120969983) · [CSE311 report record](https://github.com/TugraDuygulu/gnosis/issues/60) · [CSE321 report record](https://github.com/TugraDuygulu/gnosis/issues/61)

## What to look for

- **Students** can trace their own scores across active courses. A score measures
  attainment. Coverage measures how much of the configured weight has grades.
  A recorded zero counts as evidence. A missing grade leaves coverage incomplete.
- **Instructors** grade assigned classes, review grade history and preview CSV
  changes before confirming them. A stale edit is rejected. Grade changes and
  their history entries save in the same transaction.
- **Coordinators** manage academic records and accounts, inspect a program or
  cohort and export results. The server checks both role and record access.

## Local setup

Use Git, Python 3.14 and a **fresh clone** for fictional data. The pinned
[dependencies](requirements.txt) include Django 6.1.2. Python supplies SQLite.
The commands below select the [approved classroom source](https://github.com/TugraDuygulu/gnosis/commit/8361a6cdaa691db1f3b25f6009edc8412bb141ea)
in a separate folder. Keep this guide open while you work. The pinned checkout
contains its original documentation.

**Choose one dataset** and a location where `gnosis-review` does not exist.
Run one command at a time and stop on any error. Use another fresh clone to
try the other dataset.

| Command | What you can inspect |
| --- | --- |
| `seed_demo` (shown below) | One student, DEMO311 and DEMO321, one weighted PO. |
| `seed_pilot` (replace `seed_demo`) | Two students, PILOT311 and PILOT321, eleven departmental POs and a [role walkthrough](docs/academic_roles.md#fictional-walkthrough). |

Neither command creates login accounts. Choose private credentials when
prompted. The local administrator has broader access than the academic roles.

### macOS or Linux

```sh
git clone https://github.com/TugraDuygulu/gnosis.git gnosis-review
cd gnosis-review
git switch --detach 8361a6cdaa691db1f3b25f6009edc8412bb141ea
python3.14 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8000
```

### Windows PowerShell

Use the Python launcher and call the virtual environment directly.

```powershell
git clone https://github.com/TugraDuygulu/gnosis.git gnosis-review
cd gnosis-review
git switch --detach 8361a6cdaa691db1f3b25f6009edc8412bb141ea
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

### Check the result

Leave the terminal running. Open [Sign in](http://127.0.0.1:8000/login/) and
use the administrator account you just created. Start on **Students**.

- **Demo** · Select **Demo Student → View outcomes · Framework v1**. Expand
  **PO1**. DEMO311 contributes 80% with weight 5 and DEMO321 contributes 60%
  with weight 3. The result is **72.50%**, **Fully graded** (100% coverage).
- **Pilot** · Select **Pilot Student B → PILOT311**. The midterm is 70/100
  and Project is blank. LO1 shows **70.00%** and **60% graded**. To try the
  academic roles, start at step 1 of the [walkthrough](docs/academic_roles.md#fictional-walkthrough).
  Only the assigned instructor can import grades.

Clearing a score in the editor removes its value. A blank CSV score keeps it.
Rerunning a seed preserves existing grade edits. Neither seed reproduces the
separate CSE 220 classroom scenario. Stop the development
server with **Ctrl+C**. Keep it on loopback and use fictional records only.

## Review the evidence

| Question | Where to look |
| --- | --- |
| How are scores calculated? | [Weighting and coverage](docs/calculation_policy.md) · [Data model](docs/database_design.md) · [Reproducible SQL](sql/README.md) |
| What does a save change? | [Grade book and history](docs/gradebook_guide.md) · [CSV preview and confirmation](docs/grade_csv_import_guide.md) · [Access rules](docs/academic_roles.md) |
| How do I verify a build? | [Installation](docs/release_artifact.md) · [Browser checks](docs/release_artifact.md#optional-browser-check) · [SQLite recovery](docs/sqlite_recovery.md) · [Measurements](docs/measurement.md) |
| What did the team deliver? | [Six-sprint record](https://github.com/TugraDuygulu/gnosis/issues/27) · [Final review](https://github.com/TugraDuygulu/gnosis/issues/37#issuecomment-8120973266) · [Academic evidence and earlier drafts](docs/reports/academic-requirements.md) |

On the approved revision, [checkout CI](https://github.com/TugraDuygulu/gnosis/actions/runs/51761627251)
passed 360 tests. [Archive CI](https://github.com/TugraDuygulu/gnosis/actions/runs/51761627244)
passed 352 and skipped eight that require Git. The package is for local use.
See the [verification record](https://github.com/TugraDuygulu/gnosis/issues/58#issuecomment-7893955118)
for tested environments and limitations.

## Working in this repository

The team kept `main` long-lived and normally used short-lived issue branches,
pull requests, Django checks, assigned review and owner approval. For example,
the CSV work built on [the service](https://github.com/TugraDuygulu/gnosis/pull/69)
→ [the interface](https://github.com/TugraDuygulu/gnosis/pull/70)
→ [independent tests](https://github.com/TugraDuygulu/gnosis/pull/71).
[Recorded exceptions](https://github.com/TugraDuygulu/gnosis/issues/32) matter.
The [workflow](docs/development_workflow.md) describes team practice, including
how to run the tests. GitHub enforcement depends on repository settings.

[Project context](docs/PROJECT_CONTEXT.md) · [Agent instructions](AGENTS.md) · [Handoffs](docs/handoffs/README.md)
