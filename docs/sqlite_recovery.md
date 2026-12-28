# SQLite backup and restore

This drill uses the ten-student [measurement fixture](measurement.md) in a new
fictional database. For the approved build, use a [clean clone](release_artifact.md#clean-installation-from-a-clone)
at `8361a6cdaa691db1f3b25f6009edc8412bb141ea`. Follow [local setup](../README.md#local-setup)
through installing the pinned dependencies only. The drill runs migrations itself.
[The Sprint 5 handoff](https://github.com/TugraDuygulu/gnosis/issues/57) and the
[approved revision’s Windows drill](https://github.com/TugraDuygulu/gnosis/pull/99#issuecomment-8067432383)
cover different revisions.

## Independent drill

Create a new private workspace **outside the checkout**. In macOS/Linux:

```sh
work=$(mktemp -d)
rev=$(git rev-parse HEAD)
```

In Windows PowerShell:

```powershell
$work = (New-Item -ItemType Directory -Path (Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString()))).FullName
$rev = git rev-parse HEAD
```

Run these commands from the clone root with the virtual environment’s Python. In PowerShell, substitute `.\.venv\Scripts\python.exe` for `python` if the environment is inactive. Keep the source, backup and restore directories distinct. A line that fails must be investigated before continuing.

```sh
python -m docs.tools.recovery_fixture seed "$work/source"
python -m docs.tools.recovery_fixture verify "$work/source/pilot.sqlite3"
python -m docs.tools.sqlite_recovery backup "$work/source/pilot.sqlite3" "$work/backup" --app-revision "$rev"
python -m docs.tools.sqlite_recovery restore "$work/backup" "$work/restored"
python -m docs.tools.recovery_fixture verify "$work/restored/pilot.sqlite3"
```

Record the commit, OS, Python/Django/SQLite versions, initial fixture digest, backup checksum, timings and final output for your own run. Use `python -c "import sys, django, sqlite3; print(sys.version, django.get_version(), sqlite3.sqlite_version)"`. Keep the JSON manifest with the snapshot. Share only fictional, non-sensitive results.

### Expected results

- The fixture digest **before** the instructor correction is `968270a4bf3f5586d3623ddca9329d4f858db3f127263b89f44979d8bd592e62`. Each new seed includes real creation/audit timestamps and randomized unusable password hashes, so its database-file checksum may vary. The file checksum must match within one backup/restore pair.
- Both SQLite checks report `integrity=ok foreign_key_violations=0`. The manifest lists every table with its row count and the applied migrations, checked on restore. At the initial handoff there were 27 tables and 29 applied migrations, including `core.0011_grade_import_receipt`. The fixture verifier also checks for unapplied migrations against the checked-out code.
- The restored database has 10 students, 10 enrollments, 2 assessments, 17 grade rows, 4 users, and 1 Django Admin log entry. The four academic roles resolve through the normal access helpers. Student `perf-student` sees only their own enrollment, instructor `perf-instructor` is linked to the assigned offering, and the coordinator and administrator see all ten enrollments. Fixture accounts have unusable passwords. These checks exercise role associations and query scope without creating browser sessions.
- PERF0001 Midterm is a recorded **0/100**. Project is **35/50**, with exactly one history entry for a change from 36 to 35 by `perf-instructor` (source `Recovery drill`). PERF0002 Project has a SQL NULL score; PERF0003 has no Project grade row.
- The application calculators produce the following percentages. Score and coverage are separate values.

| Student | Outcome | Score | Coverage | State |
| --- | --- | ---: | ---: | --- |
| PERF0001 | LO1 | 28 | 100 | Complete |
| PERF0001 | Course PO3 and cumulative PO3 | 50 | 100 | Complete |
| PERF0002 | LO1 | 44 | 60 | Provisional |
| PERF0004 | LO1 | unavailable | 0 | No data |

The final line on each verified database is `Fictional recovery checks passed.` An author run with Python 3.14.4, Django 6.1.2 and SQLite 3.53.0 on macOS produced a 368,640-byte snapshot. Backup and restore each took 0.018 seconds in that run, including SQLite checks and inventory. This is one local ten-student timing. Environment setup, transfer, human inspection and service restart take additional time.

## Operator procedure and limits

1. Identify the actual SQLite database path, the revision of the application using it, and its settings and dependency versions. Supply that full application SHA with `--app-revision`; it is operator-provided provenance. The database carries its applied migration history. Stop if the revision or configuration is unknown. Use a trusted private local filesystem and enough space for the source, backup, and restore.
2. Run the same `backup` command with the explicit source file and a new directory. It opens the source read-only and invokes SQLite’s online backup API. SQLite reads committed pages consistently, including committed WAL content. The output is a closed standalone database in rollback-journal mode. Writers can delay a backup. The command bounds retries and rejects snapshots that fail integrity or foreign-key checks. A rejected or interrupted attempt can leave an output directory; keep it for diagnosis and retry with a new name. [SQLite online backup documentation](https://sqlite.org/backup.html)
3. Store the completed directory (database and UTF-8 manifest) together, separately from the source’s failure domain. Restrict reads and writes to authorized operators. The tool requests private POSIX directory/file permissions. On Windows verify the inherited ACL on the parent. The snapshot contains academic records, identity links, password hashes, permissions, sessions, migration history, audit log and any import receipts. Keep it out of Git and shared report attachments. The SHA-256 detects accidental changes; an attacker able to replace both files can replace the checksum. Use trusted access-controlled storage and encryption appropriate to the data.
4. Use `restore` only with a closed, trusted backup bundle and a **new** destination directory. It copies the finalized image, verifies the bytes against the manifest, runs SQLite integrity/FK checks and checks all row counts and migrations before publishing `pilot.sqlite3`. It refuses existing destinations. The restore never switches a running application to the restored file or runs migrations against it. For the drill, the read-only verifier opens exactly the named file. For a real recovery, validate the matching application revision/settings against the separate restored copy and plan any cutover with the operator.
5. The backup covers the one database. Keep the code, pinned dependencies, configuration and secrets separately. It excludes private report drafts, uploads and other filesystem content. Preserve the matching Django secret externally when session continuity matters. Writes committed after the snapshot require a later backup. Off-host transfer, encryption, retention, automatic scheduling, service cutover and crash/failover recovery require separate operational arrangements. This procedure demonstrates recovery from a snapshot; it provides no replication, high availability or continuous recovery guarantee.
