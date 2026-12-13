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

On 2026-12-12, a maintainer screenshot of the issue chooser showed all five
inherited issue forms, a blank issue option restricted to maintainers, and
the security reporting and support links. The Epic form defaults to the
`Epic` organization issue type, and the maintainer confirmed the other four
defaults in the table. The shared contribution, security, conduct, and
support policies are linked from the repository.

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
only this ruleset, active and with the repository as its source.

Earlier attempts to read the [effective rules for main] failed: the
maintainer's connector did not offer the endpoint, and unauthenticated
requests hit the API rate limit. At 2026-12-12T21:17:02Z, with `main` at
`3993be69a2cac00f3b796f4fd1c4c767ff2d4e95`, unauthenticated requests
returned both the effective rules and [ruleset 29331347] with HTTP 200:

```sh
curl -s https://api.github.com/repos/OpenTLV/opentlv-corpus/rules/branches/main
curl -s https://api.github.com/repos/OpenTLV/opentlv-corpus/rulesets/29331347
```

Every effective rule for `main` comes from ruleset 29331347, with the
repository as its source, and matches the table above: deletion and
non-fast-forward protection, signed commits, pull requests with zero
approvals, conversation resolution, and the merge method `merge` only, and
strict required checks `quality` and `workflow-analyzers`, each bound to
integration ID `15368`. No rule comes from another source, and the
configured and effective rules do not differ. Both responses also report
`require_extra_approval_for_unattributed_changes: true` for pull requests.
An unauthenticated response does not include the bypass list, so the empty
bypass list rests on the maintainer's reading of 2026-12-11.

The check names and app ID were taken from the successful runs on pull
request #10. A required check from another app or a renamed job does not
satisfy the rule, so pull requests stay blocked; see
[check names](ci.md#check-names).

### Merge history

On 2026-12-12, the history of `main` showed:

| Commit | Change | Signature header | GitHub status | Merged under the ruleset |
| --- | --- | --- | --- | --- |
| `6118435` | Initial commit | PGP signature by GitHub | Verified | Not a merge |
| `49885b5` | Bootstrap commit of pull request #10 | SSH signature by the author | Verified | Not a merge |
| `1248f77` | Regular merge of pull request #10 at 2026-12-11T22:45:44Z; parents `6118435` and `49885b5` | PGP signature by GitHub | Verified | No |
| `5fc1747` | Dependabot update of pull request #11 | PGP signature by GitHub | Verified | Not a merge |
| `13428b0` | Regular merge of pull request #11 at 2026-12-11T23:00:42Z; parents `1248f77` and `5fc1747` | PGP signature by GitHub | Verified | Yes |
| `49ab81b` | Governance record commit of pull request #12 | SSH signature by the author | Verified | Not a merge |
| `3993be6` | Regular merge of pull request #12 at 2026-12-11T23:05:34Z; parents `13428b0` and `49ab81b` | PGP signature by GitHub | Verified | Yes |

All three pull requests were merged with merge commits that keep the branch
commits as second parents, so the history of each branch is preserved.
Pull request #11 merged 68 seconds after the ruleset was created, the first
merge under it.

The signature header column records what the commit objects contain, read
from a local clone. A header alone does not show that the signature is
valid or that GitHub trusts the signing key. The GitHub status column
records the verification that GitHub performed: on 2026-12-12, a maintainer
screenshot of the `main` history showed all seven commits as Verified.

### Enforcement testing

No negative enforcement test was performed. On 2026-12-12, the maintainer
decided not to attempt prohibited operations against `main`, such as a
direct push, a force push, deleting the branch, an unsigned commit, a merge
from a stale branch, or a merge method other than a merge commit.

The evidence therefore shows that the protection is configured as intended
and in effect for `main`, and that compliant pull requests merge under it,
as #11 and #12 did. It does not independently show that GitHub rejects the
prohibited operations. A local Git check or a dry-run push is not evidence
of server-side enforcement. Any later enforcement test needs a separate
maintainer approval and an agreed scope.

## Actions and dependency security

| Control | Setting | Evidence |
| --- | --- | --- |
| Workflows | `Quality` and `Workflow analyzers`; see [continuous integration](ci.md) | Passed on pull request #10 and on the push of its merge to `main`: [Quality run] and [Workflow analyzers run], including the online zizmor audits |
| Allowed actions | Actions from OpenTLV and explicitly allowed external actions only; no blanket allowance for actions created by GitHub or by Marketplace verified creators | Maintainer settings screenshots on 2026-12-12. The individual entries of the external action allowlist were not inspected |
| Action pinning | Full-length commit SHA required for every action | Maintainer settings screenshots on 2026-12-12 |
| Artifact and log retention | 90 days | Maintainer settings screenshots on 2026-12-12 |
| Default `GITHUB_TOKEN` permissions | Read-only | Maintainer settings screenshots on 2026-12-12 |
| GitHub Actions creating or approving pull requests | Not allowed | Maintainer settings screenshots on 2026-12-12 |
| Fork pull request workflows | Approval required for all external contributors | Changed in the settings by the maintainer on 2026-12-12, who confirmed after saving that the setting persisted |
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

## Releases

The [release process](releasing.md) publishes signed, immutable `v*` tags
of commits on `main` through the Release workflow only. Publication needs
the [publisher settings](releasing.md#publisher-settings). Each is a
settings or credentials change that a maintainer approves separately
before it is made, and records here with its date and evidence.

On 2026-12-13 at 21:05Z, unauthenticated requests to the
[ruleset inventory including organization rules], the [environments],
the [tags], and the [releases] returned HTTP 200. The only ruleset was
`main-protection`, and the repository had no environment, tag, or release.
The release App installation, environment variables and secrets, signing
identity, and actions allowlist cannot be read without authentication.

| Setting | Status |
| --- | --- |
| Release App installed on this repository, with its own private key | Not configured |
| `release` environment limited to `main`, with its variables and secrets | Not configured; no environment exists |
| Approved signing fingerprint, owner, approval date, and public key | Not recorded |
| `immutable-tags` and `create-release-tags` tag rulesets | Not configured |
| `actions/create-github-app-token` at the pinned commit in the actions allowlist | Not verified |

Until every setting is configured and verified, no release can be
published. A Release workflow dispatch with `publish` off needs none of
them.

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
[environments]: https://api.github.com/repos/OpenTLV/opentlv-corpus/environments
[tags]: https://api.github.com/repos/OpenTLV/opentlv-corpus/tags
[releases]: https://api.github.com/repos/OpenTLV/opentlv-corpus/releases
[private vulnerability reporting]: https://api.github.com/repos/OpenTLV/opentlv-corpus/private-vulnerability-reporting
[ruleset 29331347]: https://github.com/OpenTLV/opentlv-corpus/rules/29331347
[Quality run]: https://github.com/OpenTLV/opentlv-corpus/actions/runs/48891957940
[Workflow analyzers run]: https://github.com/OpenTLV/opentlv-corpus/actions/runs/48891958026
