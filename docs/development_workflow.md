# Development workflow and evidence

Use [AGENTS.md](../AGENTS.md), the work issue and any linked sprint control issue for owners, reviewers and acceptance requirements. The original workflow was approved by Tuğra on 31 October 2026. Keep project context in repository Markdown and linked issues or PRs. Keep private notes private. Branch-protection configuration is a separate decision. Record actual reviews and checks at the revision where they occurred.

## One bounded change

1. Agree on the user story and testable acceptance criteria. Create or update
   the relevant GitHub issue before implementation; keep its original history.
2. Inspect the current working tree and relevant code. Use a feature branch
   from current main, preserving unrelated local changes.
3. Implement the agreed scope. Run the checks below and inspect the diff.
4. With explicit approval, commit, push and open a PR linked to the issue.
   State the resulting behavior, actual test commands/results and limitations.
5. Request the assigned reviewer’s review against the acceptance criteria. Document any explicitly approved exception. Tuğra gives final approval for merging.
   An owner review or self-merge must not be described as teammate peer review.
6. After approved merge, close issues whose criteria are met; otherwise record
   the remaining work. Record approved project decisions in the relevant issue/PR
   and shared context; use a [task handoff](handoffs/README.md) for continuation.

Approvals for related commits, pushes, PRs and merges can be requested as one
batch with clear conditions. Approval of implementation alone does not grant
permission for these actions. Assignments, team policy and deployment also
require explicit approval.

## Local checks and CI

Use Python 3.14 and the pinned `requirements.txt` in a virtual environment:

```bash
python -m pip install -r requirements.txt
python -m pip check
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test --verbosity 2
git diff --check
```

[Django checks](../.github/workflows/django.yml) run on pushes, pull requests
and manual dispatch. The Ubuntu job checks dependencies, configuration,
migration drift and tests with SQLite. The suite uses disposable data.
In the [PowerShell setup](../README.md#windows-powershell), replace `python`
in these checks with `.\.venv\Scripts\python.exe`.
[Packaging](release_artifact.md) runs on pushes to `main`, manual dispatch and
PRs changing the release workflow or `requirements.txt`. A documentation-only
PR normally runs Django checks alone. Neither workflow deploys the application.

After pushing, inspect the actual Actions result for the PR's current revision
and attach its run link to the PR or issue. A local pass is not a successful
GitHub CI run. Preserve failed runs and describe fixes truthfully. Do not merge
while required checks fail. Branch protection is not configured by this change.

## Report evidence

Keep links to issues, commits, PR diffs, real reviews and Actions runs as work
happens. Record who actually contributed or reviewed. Never reconstruct sprint
history, velocity, peer approvals or CI results that did not occur. Use closing
keywords such as `Closes #5` only when the PR satisfies the issue on merge;
otherwise use a reference and list the unfinished criteria.
