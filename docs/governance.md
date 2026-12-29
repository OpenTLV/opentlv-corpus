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

On 2026-12-13 at 21:05Z, before any setting was configured, unauthenticated
requests to the [ruleset inventory including organization rules], the
[environments], the [tags], and the [releases] returned HTTP 200. The only
ruleset was `main-protection`, and the repository had no environment, tag,
or release.

### Publisher configuration

On 2026-12-13, the maintainer approved and configured the publisher. The
settings below come from the maintainer's record of that configuration,
except where the evidence column names a public API response.

| Setting | Configuration | Evidence |
| --- | --- | --- |
| Release App | The organization release App `opentlv-release`, App ID `5832221`, installed on selected repositories only, including this one, with a private key for this repository | Maintainer record. The App is not public, so the [App API] returns HTTP 404 without authentication |
| `release` environment | Deployment limited to the single **Branch** rule `main`, with no tag rules | The [release environment] reports one `branch_policy` protection rule, custom branch policies, and `can_admins_bypass: true`. Its [deployment branch policies] list one policy, the branch `main`. Created at 2026-12-13T21:26:29Z |
| Environment variables | `RELEASE_APP_CLIENT_ID` and `RELEASE_SIGNING_FINGERPRINT` | Maintainer record. Variables require authentication to read |
| Environment secrets | `RELEASE_APP_PRIVATE_KEY` and `RELEASE_SIGNING_KEY` | Maintainer record. Secrets cannot be read |
| Signing identity | A dedicated Ed25519 primary key that signs, owned by Marek Cingel, created on 2026-12-13 and expiring on 2027-12-13, approved by the maintainer on 2026-12-13. Fingerprint `A4642743004F1EBF5C8D3D8179737610B8DF0D4F`. Public key: [release-signing-key.asc](release-signing-key.asc) | A local test signature verified in a public-only keyring; see [signing key verification](#signing-key-verification) |
| `immutable-tags` ([ruleset 29433072]) | Active; all tags (`~ALL`), no exclusions; restricts updates and deletions; empty bypass list | The ruleset API reports the name, enforcement, conditions, and rules. Created at 2026-12-13T21:35:58Z. The maintainer verified the empty bypass list through the authenticated ruleset API |
| `create-release-tags` ([ruleset 29433147]) | Active; `refs/tags/v*`, no exclusions; restricts creations; only the release App as an **Always allow** bypass actor | The ruleset API reports the name, enforcement, conditions, and rules. Created at 2026-12-13T21:37:49Z. The maintainer verified through the authenticated ruleset API that the release App is the only bypass actor, with **Always allow** |
| Allowed actions | `actions/create-github-app-token` at `f418cff399f7aef4c2f0ad47e25ca7a6abbdd6fc` (v3.4.0) allowed | Maintainer record |
| Default `GITHUB_TOKEN` permissions | Read-only | Unchanged; see [actions and dependency security](#actions-and-dependency-security) |

On 2026-12-13 at 21:45Z, unauthenticated requests to the
[ruleset inventory including organization rules] listed three active
rulesets with the repository as their source: `main-protection`,
`immutable-tags`, and `create-release-tags`. The [effective rules for main]
still came only from ruleset 29331347. The [tags] and [releases] were
empty. An unauthenticated response does not include ruleset bypass actors
or environment variables and secrets. The maintainer read the bypass actors
of both tag rulesets through the authenticated ruleset API; the environment
variables and secrets rest on the maintainer's record. The environment
reports `can_admins_bypass: true`, the setting that allows administrators
to bypass its protection rules. GitHub documents that setting and the
deployment branch restriction separately. Neither affects the tag
rulesets.

### Signing key verification

On 2026-12-13, a test file was signed locally with the dedicated signing
key and verified with GnuPG 2.4.8 in a new keyring that held only the
exported public key and no secret key. The status output reported
`VALIDSIG A4642743004F1EBF5C8D3D8179737610B8DF0D4F`, and a changed file
failed verification. The key expires on 2027-12-13; rotate it before then
as the [release policy] describes.

The committed public key carries the user ID
`Marek Cingel (OpenTLV/opentlv-corpus release signing)`, which the owner
added to the key on 2026-12-13 so that the published key contains no email
address. It was exported with only that user ID and its self-signature. A
user ID does not change the fingerprint, so tags signed by the key in the
`release` environment verify against this file. The same test signature
verified against the committed file.

### Hosted release guard evidence

Both runs were dispatched by the maintainer on protected `main` at
`b2b46fe4a93c016103b1173ecc7857d553757e37` with `publish` off:

| Run | Dispatch | Result |
| --- | --- | --- |
| [Release run 49167451500] | `candidate-sha` that is not the dispatch commit | `candidate` failed at **Require the reviewed candidate on protected main**, `full-ci` was skipped, `release-gate` failed, `publish` was skipped |
| [Release run 49167612322] | A version without a dated changelog section | `candidate` failed at **Prepare the release notes from the candidate**, `full-ci` was skipped, `release-gate` failed, `publish` was skipped |

The run and job records, read without authentication on 2026-12-13, show
the workflow `.github/workflows/release.yml`, the event
`workflow_dispatch`, the branch `main`, the head SHA above, attempt 1, and
the failed steps listed. The dispatch inputs are not part of the run
record; they are the maintainer's record. No tag or release exists after
either run.

### Settings for the release assets

Since 0.3.0, a release has [assets](releasing.md#release-assets). No setting was
changed for them. On 2026-12-29, authenticated requests to the repository API
reported:

| Setting | State |
| --- | --- |
| Allowed actions | Only selected actions, with full commit pins required. The list has the commits of `actions/create-github-app-token`, `actions/upload-artifact`, and `actions/download-artifact` in the [action pins](ci.md#action-pins) |
| Immutable releases | Disabled. The Release workflow does not need this: it attaches the assets to a draft, before the Release is public |
| Tag rulesets | `immutable-tags` and `create-release-tags` are active |
| `release` environment | It has the two variables and the two secrets of the [publisher configuration](#publisher-configuration), with the approved fingerprint |

### Limits

These limits describe the state on 2026-12-13:

- The positive path, including the App token, the signed tag, the tag
  rulesets, and the Release, has not run yet. The first rehearsal and
  publication belong to #17.
- No release tag was created, updated, or deleted to test the tag
  rulesets, and no ordinary writer attempted to create a `v*` tag. The
  rulesets are verified as configured, not by enforcement tests.
- The App installation scope, the environment variables and secrets, and
  the actions allowlist rest on the maintainer's record, not on an API
  response.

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
[release environment]: https://api.github.com/repos/OpenTLV/opentlv-corpus/environments/release
[deployment branch policies]: https://api.github.com/repos/OpenTLV/opentlv-corpus/environments/release/deployment-branch-policies
[App API]: https://api.github.com/apps/opentlv-release
[ruleset 29433072]: https://github.com/OpenTLV/opentlv-corpus/rules/29433072
[ruleset 29433147]: https://github.com/OpenTLV/opentlv-corpus/rules/29433147
[Release run 49167451500]: https://github.com/OpenTLV/opentlv-corpus/actions/runs/49167451500
[Release run 49167612322]: https://github.com/OpenTLV/opentlv-corpus/actions/runs/49167612322
[release policy]: https://github.com/OpenTLV/.github/blob/main/docs/releases.md#signing-key-rotation
[private vulnerability reporting]: https://api.github.com/repos/OpenTLV/opentlv-corpus/private-vulnerability-reporting
[ruleset 29331347]: https://github.com/OpenTLV/opentlv-corpus/rules/29331347
[Quality run]: https://github.com/OpenTLV/opentlv-corpus/actions/runs/48891957940
[Workflow analyzers run]: https://github.com/OpenTLV/opentlv-corpus/actions/runs/48891958026
