<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Continuous integration

This document describes the GitHub Actions workflows of the corpus, what
each one checks, how their security is restricted, and how to reproduce
them locally.

## Workflows

| Workflow | File | Triggers | Job (check name) | Checks |
| --- | --- | --- | --- | --- |
| Quality | `.github/workflows/quality.yml` | Pull requests targeting `main`, pushes to `main`, manual dispatch, calls from Full CI | `quality` | Checks that the checkout is the commit of the run, installs the hash-locked contributor tools, runs `pip check`, runs every pre-commit hook on all files, reports the consistency counts, and checks the conformance history against the trusted base |
| Workflow analyzers | `.github/workflows/workflow-analyzers.yml` | Pull requests targeting `main`, pushes to `main`, manual dispatch, calls from Full CI | `workflow-analyzers` | Checks that the checkout is the commit of the run, checks every workflow with actionlint, and every workflow and the Dependabot configuration with zizmor |
| Full CI | `.github/workflows/full-ci.yml` | Manual dispatch, calls from a workflow of this repository | `quality / quality`, `workflow-analyzers / workflow-analyzers`, `full-ci` | Runs the two workflows above for one exact revision, in that order and with the online zizmor audits, then requires both to pass and records the evidence; see [Full CI](#full-ci) |
| Release | `.github/workflows/release.yml` | Manual dispatch on `main` | `candidate`, Full CI, `release-gate`, `publish` | Requires the reviewed candidate, builds the [release assets](releasing.md#release-assets), runs Full CI, fails unless Full CI validated that commit and the assets match it, and only with `publish` signs the tag and publishes the Release; see [releasing](releasing.md#release-workflow) |

Every job runs on a GitHub-hosted Ubuntu 24.04 x86-64 runner. The jobs that
install the tools use CPython 3.11, the oldest release the contributor
tools support. The push runs check the merged commit on `main`.

### Quality

The `quality` job runs the same checks as the
[local checks](development.md#run-the-local-checks):

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install --require-hashes --only-binary=:all: -r requirements-dev.txt
python -m pip check
pre-commit run --all-files --show-diff-on-failure
```

Every hook is a `language: system` hook that runs a tool from the lock,
`scripts/integrity.py`, or `scripts/consistency.py`. The scripts use only the
Python standard library, so the job downloads only the locked wheels from PyPI.
A hook that modifies a file fails the job, and `--show-diff-on-failure` prints
the change it would make.

### Consistency counts

The `consistency` hook fails the job if two expected results
[contradict each other](expectation-consistency.md). pre-commit shows the output
of a hook only if it fails, so a separate step runs the same command again:

```sh
python scripts/consistency.py
```

Its log shows the pairs and the subjects without a counterpart for each
relation, including relations without any pair. Only a contradiction, or a check
that cannot run, fails the step. A lower number of pairs does not, so compare the
counts with the [baseline](expectation-consistency.md#baseline) when cases change.
The step runs no TLV implementation, adapter, or Probe.

### History check

After the hooks and the consistency counts, the `quality` job runs the
[history rules](integrity.md#history-rules) against the trusted base of the
run:

```sh
python scripts/integrity.py history --base "$base"
```

The checkout fetches the full history and every tag, so the base and the
release tags can be read. The base depends on the event:

| Event | Checked-out commit | Trusted base | The step fails when |
| --- | --- | --- | --- |
| `pull_request` | The merge of the pull request head into `main` | The merge commit's first parent: the `main` commit that the pull request merges into | The commit's second parent is not the pull request head, or the base is not on `main` |
| `push` to `main` | The new `main` commit | `github.event.before`, the previous `main` commit | The base is not an ancestor of the new commit, as after a force push |
| `workflow_dispatch` | The branch tip | The first parent on `main`; on another branch, its merge base with `main` | No base can be resolved |

A called workflow sees the event of the run that calls it, so a
[Full CI](#full-ci) run, and a release workflow that calls Full CI, use the
`workflow_dispatch` row. Any other event, or a base that does not resolve,
fails the step, so the history rules are never skipped silently. The check compares every
conformance case, the registry, and the conformance log, not only the
files that the change touches. The ruleset already requires `quality`, so
the history check is required for every pull request.

### Workflow analyzers

The `workflow-analyzers` job checks every `.yml` and `.yaml` file in
`.github/workflows` with two pinned analyzers, and `.github/dependabot.yml`
with zizmor:

| Tool | Version | Installation | Checks |
| --- | --- | --- | --- |
| [actionlint] | 1.7.12 | Release archive for Linux x86-64, verified against a SHA-256 hash in the workflow | Workflow syntax, expressions and their types, action inputs, job dependencies, and untrusted input in `run` scripts |
| [zizmor] | 1.33.1 | Wheel from `requirements-actions.txt`, installed with `--require-hashes` | Security issues such as template injection, credential persistence, excessive permissions, unpinned actions, and dangerous triggers in workflows; a missing or short update cooldown in the Dependabot configuration |

The job runs:

```sh
actionlint -shellcheck= -pyflakes=
zizmor --offline --strict-collection --collect=workflows,dependabot .
```

- **actionlint.** The optional ShellCheck and Pyflakes integrations are
  disabled, so the result does not depend on tools preinstalled on the
  runner. The archive is downloaded from a fixed release URL, and the job
  fails before running it if its hash differs.
- **zizmor offline.** Pull requests and manual runs of this workflow use
  offline mode, so a pull request run makes no GitHub API calls and needs no
  token. `--strict-collection` fails the run when a workflow cannot be
  parsed.
- **zizmor online.** Pushes to `main`, and Full CI through the `online`
  input of the call, run zizmor without `--offline`, with the job's
  read-only `GITHUB_TOKEN`. This adds the audits that query GitHub, such as
  `impostor-commit` and `ref-version-mismatch`, which reject a pinned commit
  outside the action's repository or a version comment that does not match
  the pinned commit.
- **Thresholds.** Both tools fail on any finding at their default settings.
  No option, configuration file, or `continue-on-error` weakens them. The
  only suppressions are the ones listed in [suppressions](#suppressions).

#### Suppressions

Fix a finding instead of suppressing it. If an exception is unavoidable,
use an inline `# zizmor: ignore[<rule>]` comment on the affected line, never
a configuration file or a whole-rule ignore. Record the rationale next to
the comment and in this table.

| Location | Rule | Rationale |
| --- | --- | --- |
| The two `uses:` lines of `.github/workflows/full-ci.yml`, and the `uses:` line of the `full-ci` job in `.github/workflows/release.yml` | `self-repository` | zizmor asks for the `$/` syntax for a reusable workflow of the same repository, and actionlint 1.7.12 rejects that syntax. Both syntaxes load the called workflow from the caller's commit, so `./` runs the same code. Revisit the exception when updating actionlint |

#### Running the analyzers locally

Install zizmor into the activated contributor virtual environment, then run
it from the repository root:

```sh
python -m pip install --require-hashes --only-binary=:all: -r requirements-actions.txt
zizmor --offline --strict-collection --collect=workflows,dependabot .
```

For actionlint, download the archive for your platform from the
[actionlint release], compare its SHA-256 hash with
`actionlint_1.7.12_checksums.txt` from that release, and run
`actionlint -shellcheck= -pyflakes=` from the repository root. On Linux
x86-64, the commands of the `Install actionlint` and
`Check workflow correctness` steps do this. The `.cache/` directory is
ignored by Git.

#### Updating the analyzers

- **actionlint.** Review the release notes. Update the version in the
  archive URL and the SHA-256 hash in the workflow together, taking the hash
  from the release's checksums file. Never install with a mutable installer
  script or trust only a checksum downloaded in the same CI run.
- **zizmor.** Review the release notes. Update the version and replace every
  hash in `requirements-actions.txt` with the wheel hashes that the
  [PyPI JSON API] reports for the new release. Dependabot proposes zizmor
  updates; review them as described in
  [Dependabot updates](development.md#dependabot-updates).

## Full CI

Full CI validates one exact revision with every check of the repository
and records evidence that a release can use. It adds no check of its own:
it calls the `Quality` and `Workflow analyzers` workflows as reusable
workflows, so pull requests and release candidates run the same checks.

### Trigger and candidate

- **Manual dispatch.** In **Actions → Full CI → Run workflow**, select the
  branch. The candidate is the branch tip when the run starts. A later push
  to the branch does not change it.
- **Call.** A workflow of this repository, such as a release workflow, calls
  `./.github/workflows/full-ci.yml`. The candidate is the commit of the
  calling run, and the `candidate-sha` output of the call returns it.

The candidate is `github.sha` of the run. Every job checks out that commit
and fails if the checkout differs, so no job validates another revision.
Full CI does not run on pull requests or pushes, which run the same jobs as
the required checks, or on a schedule, for which the
[history check](#history-check) defines no trusted base.

### Jobs

| Order | Job | Runs | Validates |
| --- | --- | --- | --- |
| 1 | `quality / quality` | `quality.yml` | Every pre-commit hook on all files: the schemas against their meta-schemas; every case, the registry, and both lifecycle logs against their schemas; the positive and negative schema fixtures; the [collection rules](integrity.md#collection-rules), including lifecycle transitions, the projection, and definition digests; the [consistency of expected results](expectation-consistency.md); the tests of the scripts; and the JSON, YAML, Markdown, and REUSE checks. Then the [consistency counts](#consistency-counts), and the [history rules](integrity.md#history-rules) against the trusted base: the first parent on `main`, or the merge base with `main` on another branch |
| 2 | `workflow-analyzers / workflow-analyzers` | `workflow-analyzers.yml` with `online: true`, only after `quality` passes | actionlint, and zizmor with the online audits |
| 3 | `full-ci` | After both, whatever their result | Fails unless both succeeded, then records the evidence |

The required quality gate runs first. A failure there skips the analyzers,
and a failed or skipped job makes `full-ci` fail. A cancelled run has no
successful `full-ci` job. Full CI only reads the candidate: its token is
read-only, the checkout keeps no credentials, and a hook that would change
a file fails the job instead.

### Evidence

After both jobs succeed, the `full-ci` job writes this table to the run
summary:

| Field | Value |
| --- | --- |
| Repository | `OpenTLV/opentlv-corpus` |
| Candidate SHA | The full commit SHA that every job validated |
| Ref | The ref of the run, such as `refs/heads/main` |
| Main candidate | `yes` when the ref is `refs/heads/main`, otherwise `no` |
| Event | The event of the run; a call reports the caller's event |
| Workflow | The workflow of the run and its ref: Full CI when dispatched, the caller when called |
| Run | The run URL and attempt |
| `quality`, `workflow-analyzers` | `success` |

A run qualifies a candidate for release only when every condition holds.
Check them in the run record, not only in the summary:

1. The run belongs to this repository, and its workflow is Full CI or a
   workflow of this repository that calls Full CI.
2. Its head SHA is the candidate SHA, and its `full-ci` job concluded
   `success` in the attempt that you record.
3. Its ref is `refs/heads/main`.

A pull request run, a run of `Quality` or `Workflow analyzers` alone, a run
for another commit or branch, and a run without a successful `full-ci` job
do not qualify the candidate. A run on another branch is a preview only.
With the GitHub CLI, read the record with:

```sh
gh run view <run-id> --repo OpenTLV/opentlv-corpus \
  --json url,attempt,event,headBranch,headSha,workflowName,conclusion,jobs
```

The [Release workflow](releasing.md#release-workflow) calls Full CI in its
own run for the commit it was dispatched on, and publishes only when the
call succeeded and its `candidate-sha` output equals that commit.

### Running Full CI locally

In the activated contributor virtual environment, run the local checks and
the history check, then the analyzers as described in
[running the analyzers locally](#running-the-analyzers-locally):

```sh
pre-commit run --all-files --show-diff-on-failure
git fetch origin
python scripts/integrity.py history --base origin/main
```

A local run is not release evidence. Only a hosted run of the candidate
qualifies it.

## Check names

The job names `quality` and `workflow-analyzers` are the check names that
GitHub reports. Keep them stable: renaming a job changes the check name and
breaks any ruleset that requires it. Before renaming a required job, change
the ruleset in the same pull request, or the pull request cannot merge. The
[governance record](governance.md#merging-to-main) lists the checks that
the `main` ruleset requires.

Full CI reports the called jobs as `quality / quality` and
`workflow-analyzers / workflow-analyzers`, and its own job as `full-ci`.
Full CI does not run on pull requests, so no ruleset requires these names.
The Release workflow reads the `candidate-sha` output of the `full-ci`
job; rename the job or the output only together with that workflow. The
Release workflow reports its own jobs as `candidate`, `release-gate`, and
`publish`, and the called Full CI jobs as `full-ci / quality / quality`,
`full-ci / workflow-analyzers / workflow-analyzers`, and
`full-ci / full-ci`.

## Failure propagation

- Every `run` step uses `bash` with `-e` and `-o pipefail`, set through
  `defaults.run.shell`, so the first failing command ends the step with its
  exit status.
- No step uses `continue-on-error`, and no command masks an exit status.
- pre-commit exits with a non-zero status when any hook fails or modifies a
  file.
- `sha256sum --check --strict` fails when the actionlint archive does not
  match the pinned hash. actionlint fails when it reports an error or cannot
  parse a workflow, and zizmor when it reports a finding or, with
  `--strict-collection`, cannot collect a workflow.
- Every job that checks out the repository fails when the checkout is not
  the commit of the run.
- In Full CI, the `full-ci` job runs after any result of the other jobs and
  fails unless both succeeded, because GitHub does not fail a workflow for
  a skipped job.

## Security controls

| Control | Setting |
| --- | --- |
| Token permissions | `contents: read` at the workflow level; no job requests more. The Release `publish` job writes with a release App token, not the workflow token |
| Checkout credentials | `persist-credentials: false`, so later steps cannot use the token |
| Checked-out commit | `ref: ${{ github.sha }}`, the exact commit of the run, verified after the checkout. The `quality` job fetches the full history and tags for the [history check](#history-check) |
| Action pins | Every action pinned to a full commit SHA, with the release tag in a comment; see [action pins](#action-pins) |
| Triggers | `pull_request` runs contributor code without secrets or write access, including from forks; `pull_request_target` and `workflow_run` are not used |
| Secrets | Only the `publish` job of the Release workflow uses secrets, from the `release` environment, which must be limited to `main`; see [publisher settings](releasing.md#publisher-settings). No other job and no pull request run can read them. The online zizmor step uses only the read-only `GITHUB_TOKEN`, on pushes to `main` and in Full CI |
| Reusable workflows | Full CI and the Release workflow call only workflows of this repository, which run from the same commit; they pass no secrets |
| External code | The Release workflow runs the release tools of OpenTLV/.github from a checkout pinned to a full commit SHA; see [update the release tools](releasing.md#update-the-release-tools) |
| Timeouts | Ten minutes per job; two minutes for `full-ci`, five for `candidate` and `release-gate` |
| Concurrency | Each workflow names its own concurrency group, because a called workflow sees the caller's workflow name and run ID. A new push to a pull request cancels its older runs. Pushes to `main`, manual runs, Full CI, and Release runs keep their own runs. Release publication runs in the single `release-publication` group and is never cancelled |
| Runners and caches | GitHub-hosted ephemeral runners with no dependency cache |

Keep these controls when changing a workflow. Never expose secrets or a
token with write access to a job that runs pull request code.

### Action pins

| Action | Version | Commit |
| --- | --- | --- |
| `actions/checkout` | v7.0.1 | `3d3c42e5aac5ba805825da76410c181273ba90b1` |
| `actions/setup-python` | v7.1.0 | `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` |
| `actions/create-github-app-token` | v3.4.0 | `f418cff399f7aef4c2f0ad47e25ca7a6abbdd6fc` |
| `actions/upload-artifact` | v7.0.2 | `cf430e030ddbb5b0abf93d22962f4752f3646cd9` |
| `actions/download-artifact` | v8.0.2 | `9000827ccba6bdab643e8b6fd33ac0654aef8333` |

On 2026-12-11 for the first two actions, on 2026-12-13 for the first three, and
on 2026-12-29 for the last two, `git ls-remote` showed that each release tag
points to the listed commit.
To update an action, by hand or in a Dependabot pull request, review its
release notes, verify that the new tag resolves to the commit
you pin, then update the SHA and the version comment in every workflow and
this table together:

```sh
git ls-remote https://github.com/actions/checkout refs/tags/v7.0.1
```

## Limits

- CI runs only on Ubuntu 24.04 x86-64. The JSON, YAML, Markdown, and REUSE
  checks do not depend on the platform; local runs on Windows and other
  systems are not repeated in CI.
- actionlint runs without ShellCheck and Pyflakes, so `run` scripts are not
  checked for shell or Python errors.
- A pull request runs the workflows from its own branch, so a change to a
  workflow can weaken the check that the same pull request reports. Review
  workflow changes in the pull request diff.
- Full CI compares the candidate with one trusted base. The earlier commits
  on `main` were compared with their own bases by their push runs.
- The Full CI evidence is the run record and its summary. GitHub deletes
  run logs after the repository's retention period, so record the evidence
  of a release with the release.
- The Release workflow is not exercised by pull requests. Its guard is
  tested by dispatches with `publish` off; see
  [rehearse without publishing](releasing.md#rehearse-without-publishing).

[actionlint]: https://github.com/rhysd/actionlint
[actionlint release]: https://github.com/rhysd/actionlint/releases/tag/v1.7.12
[zizmor]: https://docs.zizmor.sh/
[PyPI JSON API]: https://pypi.org/pypi/zizmor/json
