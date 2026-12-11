<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Repository governance

This record describes how changes reach `main` in OpenTLV/opentlv-corpus
and which GitHub settings maintainers have verified. It applies the
organization [governance baseline] and [adoption guide]. Dated entries are
evidence from the stated day, not a guarantee of current settings.

## Repository

On 2026-12-11, the [repository API] reported a public, non-archived
repository with `main` as the default branch, and a clone reported the
`sha1` object format. GitHub detected the license as `MIT`.

## Community defaults

The repository inherits the organization's contribution, conduct, security,
and support policies, all five issue forms, and the pull request template.
There are no local overrides. Adding a local community file or any local
`.github/ISSUE_TEMPLATE` content replaces the inherited default, so record
such a change here.

On 2026-12-11, the [community profile] linked the shared code of conduct,
contribution guidelines, and pull request template, and the local README and
license.

| Issue form | Default in this repository |
| --- | --- |
| Bug report | `bug` label |
| Feature request | `enhancement` label |
| Task | `Task` organization issue type |
| Chore | `chore` label |
| Epic | `Epic` organization issue type |

On 2026-12-11, the [repository labels] included `bug`, `enhancement`, and
`documentation`, but not `chore`. The maintainer created the `chore` label
later that day, so the Chore form can apply its default label. The
remaining GitHub default labels are kept for triage.

The issue chooser, the form defaults, and the organization issue types have
not been inspected in this repository yet. Record the result here.

## Merging to main

Use a pull request with signed commits and resolve review conversations
before merging. The required checks must pass on a branch that is up to
date with `main`. Use a regular merge commit to preserve the branch history.

### Ruleset

Earlier on 2026-12-11, the [ruleset inventory including organization rules]
was empty. After the `quality` and `workflow-analyzers` checks had passed on
pull request #10, the maintainer approved and created the repository
ruleset `main-protection` ([ruleset 29331347]) at 2026-12-11T22:59:34Z. Its
configuration, read from the ruleset API by the maintainer on 2026-12-11:

| Rule | Setting |
| --- | --- |
| Enforcement | Active |
| Target | `refs/heads/main` only |
| Bypass list | Empty |
| Signed commits | Required |
| Pull request | Required, with zero approving reviews under the solo-maintainer policy, and conversation resolution required |
| Merge method | Merge commits only |
| Force pushes and deletion | Blocked |
| Required status checks | `quality` and `workflow-analyzers`, each from the GitHub Actions app (integration ID `15368`), with the branch up to date with `main` |

On 2026-12-12, the [ruleset inventory including organization rules] listed
only this ruleset, active and with the repository as its source. The
[effective rules for main] could not be read: the maintainer's connector
did not offer the endpoint, and later unauthenticated requests hit the API
rate limit. Read it once and record the result here.

The check names and app ID were taken from the successful runs on pull
request #10. A required check from another app or a renamed job does not
satisfy the rule, so pull requests stay blocked; see
[check names](ci.md#check-names).

### Merge history

On 2026-12-12, the history of `main` showed:

| Commit | Change | Signature | Merged under the ruleset |
| --- | --- | --- | --- |
| `49885b5` | Bootstrap commit of pull request #10 | SSH signature by the author | Not a merge |
| `1248f77` | Regular merge of pull request #10 at 2026-12-11T22:45:44Z; parents `6118435` and `49885b5` | PGP signature by GitHub | No |
| `5fc1747` | Dependabot update of pull request #11 | PGP signature by GitHub | Not a merge |
| `13428b0` | Regular merge of pull request #11 at 2026-12-11T23:00:42Z; parents `1248f77` and `5fc1747` | PGP signature by GitHub | Yes |

Both pull requests were merged with merge commits that keep the branch
commits as second parents, so the history of each branch is preserved.
Pull request #11 merged 68 seconds after the ruleset was created, the first
merge under it. The signature column records the signature headers in the
commit objects. Whether GitHub shows each commit as verified was not checked;
inspect the commits on GitHub and record the result here.

No enforcement test was performed. The evidence covers the ruleset
configuration and one compliant merge, not a rejected push, an unsigned
commit, or a stale branch. Such tests need a separate maintainer approval
and an agreed scope.

## Actions and dependency security

| Control | Setting | Evidence |
| --- | --- | --- |
| Workflows | `Quality` and `Workflow analyzers`; see [continuous integration](ci.md) | Passed on pull request #10 and on the push of its merge to `main`: [Quality run] and [Workflow analyzers run], including the online zizmor audits |
| Allowed actions, default `GITHUB_TOKEN`, fork workflows | Expected: organization policy, read-only token, approval for external contributors | Not verified |
| Dependency graph | Enabled | Maintainer settings screenshots on 2026-12-11 |
| Automatic dependency submission | Disabled | Maintainer settings screenshots on 2026-12-11. The requirements files and workflows are static manifests, so the dependency graph needs no submission |
| Dependabot alerts | Enabled | Maintainer settings screenshots on 2026-12-11 |
| Dependabot security updates | Enabled; grouped security updates disabled | Maintainer settings screenshots on 2026-12-11 |
| Dependabot malware alerts | Disabled | Maintainer settings screenshots on 2026-12-11 |
| Dependabot version updates | Monthly for GitHub Actions and pip; see [Dependabot updates](development.md#dependabot-updates) | Configured in `.github/dependabot.yml`. Pull request #11 proposed the first update, and its lock files matched the output of the pinned generator |
| Secret scanning and push protection | Enabled through Secret Protection | Maintainer settings screenshots on 2026-12-11 |
| Private vulnerability reporting | Enabled | Maintainer settings screenshots on 2026-12-11, after the [private vulnerability reporting] API had returned `enabled: false` earlier that day. Opening the reporting form as a signed-in non-maintainer remains unverified |
| CodeQL code scanning | Not enabled | See [CodeQL code scanning](#codeql-code-scanning) |

Changes made after the screenshots were taken were not verified. Most of
these settings require authenticated access to inspect. Follow the
[secret protection procedure], the [private reporting routes], and the
[adoption guide] when checking them. Change a setting only with maintainer
approval, and record the date and the result here.

### CodeQL code scanning

The repository is public, so CodeQL is available, but it is not enabled.
CodeQL does not analyze JSON or JSON Schema, so its only applicable language
here is GitHub Actions. actionlint and zizmor already check every workflow
on each pull request and push to `main`, so CodeQL would duplicate that
coverage without analyzing the corpus data. Revisit this decision when the
repository gains executable code or a language that CodeQL supports. If
CodeQL is enabled later, use default setup and do not add a CodeQL workflow
file while default setup is enabled.

## Licensing

The repository is distributed under the [MIT License](../LICENSE) with the
notice `Copyright (c) 2026 Marek Cingel`. Contributors keep the copyright in
their contributions. The repository contains no third-party material; see
[licensing metadata](licensing.md#third-party-material).

[adoption guide]: https://github.com/OpenTLV/.github/blob/main/docs/adoption.md
[governance baseline]: https://github.com/OpenTLV/.github/blob/main/docs/governance.md
[secret protection procedure]: https://github.com/OpenTLV/.github/blob/main/docs/adoption.md#secret-scanning-and-push-protection
[private reporting routes]: https://github.com/OpenTLV/.github/blob/main/docs/adoption.md#private-reporting-routes-and-verification
[repository API]: https://api.github.com/repos/OpenTLV/opentlv-corpus
[community profile]: https://api.github.com/repos/OpenTLV/opentlv-corpus/community/profile
[repository labels]: https://github.com/OpenTLV/opentlv-corpus/labels
[ruleset inventory including organization rules]: https://api.github.com/repos/OpenTLV/opentlv-corpus/rulesets?includes_parents=true
[effective rules for main]: https://api.github.com/repos/OpenTLV/opentlv-corpus/rules/branches/main
[private vulnerability reporting]: https://api.github.com/repos/OpenTLV/opentlv-corpus/private-vulnerability-reporting
[ruleset 29331347]: https://github.com/OpenTLV/opentlv-corpus/rules/29331347
[Quality run]: https://github.com/OpenTLV/opentlv-corpus/actions/runs/48891957940
[Workflow analyzers run]: https://github.com/OpenTLV/opentlv-corpus/actions/runs/48891958026
