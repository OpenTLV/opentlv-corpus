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
`documentation`, but not `chore`, so the Chore form could not apply its
default label. Creating `chore` is pending maintainer approval.

## Merging to main

Use a pull request with signed commits and resolve review conversations
before merging. The required checks must pass on a branch that is up to
date with `main`. Use a regular merge commit to preserve the branch history.

On 2026-12-11, the [ruleset inventory including organization rules] and the
[effective rules for main] were empty: `main` had no ruleset. The
configuration proposed under the governance baseline, to be activated with
maintainer approval after the `quality` and `workflow-analyzers` checks have
run on a pull request, is:

| Rule | Setting |
| --- | --- |
| Target | `refs/heads/main` only |
| Signed commits | Required |
| Pull request | Required, with zero approving reviews under the solo-maintainer policy, and conversation resolution required |
| Merge method | Merge commits only |
| Force pushes and deletion | Blocked |
| Required status checks | `quality` and `workflow-analyzers`, each from the GitHub Actions app, with the branch up to date with `main` |
| Bypass list | Empty |

Take the check names and app IDs from successful pull request runs, not
from the workflow files. Record the ruleset ID, the date, and the effective
rules here after activation. A required check from another app or a renamed
job does not satisfy the rule, so pull requests stay blocked; see
[check names](ci.md#check-names).

## Actions and dependency security

| Control | Setting | Evidence |
| --- | --- | --- |
| Workflows | `Quality` and `Workflow analyzers`; see [continuous integration](ci.md) | Added by the bootstrap; on 2026-12-11 the [workflows] API listed none yet |
| Allowed actions, default `GITHUB_TOKEN`, fork workflows | Expected: organization policy, read-only token, approval for external contributors | Not verified |
| Dependency graph | Expected: enabled | Not verified |
| Dependabot alerts and security updates | Expected: enabled | Not verified |
| Dependabot version updates | Monthly for GitHub Actions and pip; see [Dependabot updates](development.md#dependabot-updates) | Configured in `.github/dependabot.yml` |
| Secret scanning and push protection | Expected: enabled | Not verified |
| Private vulnerability reporting | Expected: enabled | On 2026-12-11 the [private vulnerability reporting] API returned `enabled: false` |
| CodeQL code scanning | Undecided; see [CodeQL eligibility](#codeql-eligibility) | Not verified |

Most of these settings require authenticated access to inspect. Follow the
[secret protection procedure], the [private reporting routes], and the
[adoption guide] when checking them. Change a setting only with maintainer
approval, and record the date and the result here.

### CodeQL eligibility

The repository is public, so CodeQL is available. CodeQL does not analyze
JSON, so the only applicable language is GitHub Actions, which covers the
workflow files that actionlint and zizmor already check. Decide whether
default setup for GitHub Actions adds coverage that justifies a required
code scanning result, and record the decision here. Do not add a CodeQL
workflow file while default setup is enabled.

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
[workflows]: https://api.github.com/repos/OpenTLV/opentlv-corpus/actions/workflows
[private vulnerability reporting]: https://api.github.com/repos/OpenTLV/opentlv-corpus/private-vulnerability-reporting
