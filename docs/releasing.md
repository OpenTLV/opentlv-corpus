<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Releasing the corpus

This document describes what a Corpus release contains, how the Release
workflow validates and publishes it, which settings publication needs, and
how maintainers and consumers verify a release. It applies the organization
[release policy] to OpenTLV/opentlv-corpus. Where this document is silent,
the release policy applies.

## Release contents

A Corpus release is the signed, annotated Git tag `v<version>` of one
commit on protected `main`, and the GitHub Release titled
`OpenTLV Corpus <version>` for that tag, as the
[contract](test-case-contract.md#releases) defines. The tag covers the
whole tree of the commit:

| Path | Role in the release |
| --- | --- |
| `schemas/` | The schemas of the released documents |
| `<domain>/`, such as `fixed/` | The normative domain contracts and the conformance cases |
| `registry.json` and `lifecycle.json` | The shared registry and the conformance lifecycle log |
| `docs/` | The universal test case contract, the architecture, and the integrity rules |
| `examples/` and `tests/` | Illustrative cases and contributor schema fixtures. They are not conformance data |
| `scripts/` and the remaining files | Contributor checks, tool locks, workflows, and licensing metadata |

The release has no assets: no archive, checksum file, or attestation. The
repository is data-only and nothing is built, and Git object IDs already
identify every file of the tagged commit. An archive would add a second
identity to verify without adding content. The source archives that GitHub
offers on a Release page are generated on request and are not part of the
release; verify a release with Git, as in
[verify a release](#verify-a-release).

A release candidate is identified by its full commit SHA. The Release
workflow records the SHA and its tree object ID in the run summary, and the
signed tag object names the commit directly:

```text
object <candidate SHA>
type commit
tag v<version>
```

The release version is the full [SemVer 2.0.0] version of the first dated
`CHANGELOG.md` section, without the `v`. The Release body is that section,
prepared by the organization changelog CLI. The release version is the only
statement about compatibility, as
[versioning](test-case-contract.md#versioning) describes.

## Release workflow

`.github/workflows/release.yml` runs only on a manual dispatch:

| Input | Value |
| --- | --- |
| `candidate-sha` | The full, lowercase SHA of the reviewed candidate. It must be the tip of `main` when the workflow is dispatched |
| `version` | The version of the first dated changelog section, such as `0.1.0-rc.1` |
| `publish` | Off by default. When off, the workflow validates the candidate and stops before publication |

| Order | Job | Runs | Fails or is skipped when |
| --- | --- | --- | --- |
| 1 | `candidate` | Requires a dispatch on protected `main` of the candidate, records its tree, and prepares the release notes with the [pinned release tools](#update-the-release-tools) | The run is not a dispatch on `refs/heads/main`, `main` is not protected, `candidate-sha` is not the full dispatch commit, or the changelog has no valid section for `version` |
| 2 | `full-ci` | [Full CI](ci.md#full-ci) for the same commit: `quality`, then `workflow-analyzers` with the online audits, then the `full-ci` aggregate | Any check fails. Skipped when `candidate` fails |
| 3 | `release-gate` | After any result of the jobs above, unless the run is cancelled. Writes the release evidence to the run summary | `candidate` or `full-ci` did not succeed, or Full CI did not return the candidate SHA as its `candidate-sha` output |
| 4 | `publish` | Only with `publish`, on protected `main`, after `candidate` and `release-gate` succeeded. Enters the `release` environment, rebuilds the notes from the same commit and tool pin, and runs the organization publisher | Skipped unless every condition holds. Fails when the publisher stops |

Every job checks out the commit of the run with no credentials and fails
when the checkout differs. The workflow token is read-only. Only `publish`
uses the `release` environment, so only it can read the App key and the
signing key, and it runs in the single `release-publication` concurrency
group across versions without cancelling a publication in progress.

The publisher, `scripts/publish_release.py` of OpenTLV/.github, creates
the signed tag on the candidate, verifies its signature against
`RELEASE_SIGNING_FINGERPRINT`, its name and its direct commit target, pushes
only that tag without force, and creates the Release with `--verify-tag`,
marked as a prerelease exactly when the version has a prerelease part. A
retry reuses a matching tag and stops on any conflict, as the
[retry rules] describe.

The release evidence in the run summary records the repository, version,
tag, candidate SHA, candidate tree, ref, run URL and attempt, the job
results, and the `publish` input.

## Publisher settings

Publication needs these settings. Each is a change to repository or
organization settings, so a maintainer approves it separately, applies it
as the release policy describes, and records it in the
[governance record](governance.md#releases). Until the App, the
environment variables and secrets, and the allowlist entry are configured,
`publish` fails before it can create a tag or Release. GitHub creates a
missing environment without protection rules when a job first refers to
it, so create and restrict `release` before the first dispatch with
`publish` on.

| Setting | Value |
| --- | --- |
| Release App | The organization release App installed on this repository, with its own App private key, and on no branch bypass list |
| `release` environment | Deployment limited to the single **Branch** rule `main`, with no tag rules. Variables `RELEASE_APP_CLIENT_ID` and `RELEASE_SIGNING_FINGERPRINT`; secrets `RELEASE_APP_PRIVATE_KEY` and `RELEASE_SIGNING_KEY` |
| Signing identity | The approved fingerprint, its owner and approval date, and the public key, retained independently of the tags it verifies. The current key is described in [signing key](#signing-key) |
| Tag rulesets | `immutable-tags`: updates and deletions of all tags restricted, empty bypass list. `create-release-tags`: creation of `refs/tags/v*` restricted, only the release App as an **Always allow** bypass actor |
| Allowed actions | `actions/create-github-app-token` at `f418cff399f7aef4c2f0ad47e25ca7a6abbdd6fc` (v3.4.0) added to the allowlist |
| Default token | Remains read-only |

The ruleset payloads are the reviewed files of OpenTLV/.github at the
release tools pin. Render the creation ruleset with the App's numeric
App ID, inspect the existing rulesets, then create each missing ruleset
once and read both back, as in
[enforce and verify immutable tags]:

```sh
set -e
tools=b1343866b5bd979dcb2abdb7f9712a75f3055ac7
endpoint=repos/OpenTLV/opentlv-corpus/rulesets
mkdir -p build/release
for f in immutable-tags.json create-release-tags.template.json; do
  curl -fsSL "https://raw.githubusercontent.com/OpenTLV/.github/$tools/.github/rulesets/$f" -o "build/release/$f"
done
jq -e --arg id "${APP_ID:?Set numeric App ID}" \
  '($id | select(test("^[1-9][0-9]*$")) | tonumber) as $app | .bypass_actors[0].actor_id = $app' \
  build/release/create-release-tags.template.json > build/release/create-release-tags.json
gh api --paginate "$endpoint?includes_parents=true&per_page=100" --jq '.[] | [.id,.source,.target,.name] | @tsv'
```

## Rehearse without publishing

A dispatch with `publish` off runs every check of a release without
credentials and creates no tag or Release. Use it to test the release
guard safely on `main`:

| Dispatch | Expected result |
| --- | --- |
| A reviewed tip of `main` with a version that the changelog has a dated section for | `candidate`, Full CI, and `release-gate` succeed and record the evidence; `publish` is skipped |
| The same with a `candidate-sha` that is not the tip of `main` | `candidate` fails, Full CI is skipped, `release-gate` fails, `publish` is skipped |
| A version without a dated changelog section, such as any version before the first release is prepared | `candidate` fails at the release notes, and the rest as above |
| On a branch other than `main` | `candidate` fails, and the rest as above |

```sh
repo=OpenTLV/opentlv-corpus
gh workflow run release.yml --repo "$repo" --ref main \
  -f candidate-sha="${candidate:?Set the reviewed commit}" -f version="${version:?Set the version}" -f publish=false
gh run list --repo "$repo" --workflow release.yml --branch main --event workflow_dispatch --commit "$candidate"
```

A rehearsal does not exercise the App token, the signature, the tag
rulesets, or the Release. The organization publisher has its own tests,
and the release policy describes a
[rehearsal in a disposable repository] for the full path.

## Publish a release

1. Confirm the [publisher settings](#publisher-settings) and their record
   in the governance record.
2. Decide the version from the [level of the changes](test-case-contract.md#compatibility-of-a-change).
   A breaking release needs a **Breaking Changes** section and a migration guide that
   names the last pins before the break, the new pin, and the steps for consumers, as
   [migrating to Corpus 0.3.0](migration-0.3.0.md) does. Update the status of the guide
   for the release.
3. Prepare the changelog in a pull request: move the pending entries into
   `## [<version>] - YYYY-MM-DD`, leave `Unreleased` empty, and update the
   link definitions, as the [contribution guidelines] describe. Publish a
   prerelease, such as `0.1.0-rc.1`, before the first stable version.
4. After the pull request is merged, check out the merge commit, confirm
   that it is still the tip of `main`, and review the notes that the pinned
   CLI prepares:

   ```sh
   set -euo pipefail
   repo=OpenTLV/opentlv-corpus
   tools=b1343866b5bd979dcb2abdb7f9712a75f3055ac7
   git fetch origin main
   test "$(git rev-parse origin/main)" = "${candidate:?Set the reviewed merge commit}"
   test -z "$(git status --porcelain)"
   git switch --detach "$candidate"
   mkdir -p build/release
   curl -fsSL "https://raw.githubusercontent.com/OpenTLV/.github/$tools/scripts/release_notes.py" \
     -o build/release/release_notes.py
   GITHUB_REPOSITORY="$repo" python -B build/release/release_notes.py \
     --changelog CHANGELOG.md --version "${version:?Set the version}" --output build/release/notes.md
   cat build/release/notes.md
   ```

5. Dispatch the approved candidate with `publish` on, and follow the run:

   ```sh
   gh workflow run release.yml --repo "$repo" --ref main \
     -f candidate-sha="$candidate" -f version="$version" -f publish=true
   gh run watch "${run_id:?Set the run ID}" --repo "$repo" --exit-status
   ```

6. [Verify the release](#verify-a-release) and record the run, the
   candidate SHA and tree, the tag object ID, and the verification results
   in the release issue. Complete the milestone as the release policy
   describes.

If `main` advanced between review and dispatch, `candidate` fails; review
the new tip instead. To retry an interrupted publication, use **Re-run
failed jobs** on the original run, which keeps its version and candidate,
as the [retry rules] describe. Never create, move, or delete a release tag
by hand.

## Signing key

Release tags are signed by a dedicated Ed25519 key with the fingerprint
`A4642743004F1EBF5C8D3D8179737610B8DF0D4F`, owned by Marek Cingel and
valid from 2026-12-13 until 2027-12-13. Its public key is
[release-signing-key.asc](release-signing-key.asc). Compare the fingerprint
with this page on protected `main`, not with files inside the release
being checked. The [governance record](governance.md#publisher-configuration)
records its approval and verification. When the key is rotated, this
section keeps the earlier fingerprints and their validity periods, so that
earlier tags can still be verified.

## Verify a release

Run these commands in Bash from a clean checkout, with GnuPG, Python, jq,
and an authenticated GitHub CLI. Set `version` and `candidate` from the
release record, `public_key` to a copy of the
[public key](#signing-key) taken from protected `main`, and `fingerprint`
to the approved signing fingerprint.

```sh
set -euo pipefail
repo=OpenTLV/opentlv-corpus
tag="v${version:?Set the version}"
ref="refs/tags/$tag"
mkdir -p build/release
git fetch --no-tags "https://github.com/$repo.git" "+$ref:$ref"
test "$(git cat-file -t "$ref")" = tag
test "$(git cat-file tag "$ref" | sed -n '1,3p')" = \
  "$(printf 'object %s\ntype commit\ntag %s\n' "${candidate:?Set the candidate SHA}" "$tag")"
(
  export GNUPGHOME="$(mktemp -d "$PWD/build/release/gpg.XXXXXX")"
  export MSYS2_ENV_CONV_EXCL=GNUPGHOME
  gpg --import "${public_key:?Set the approved public key}"
  git -c gpg.format=openpgp -c gpg.program=gpg verify-tag --raw "$ref" 2>&1 |
    tee build/release/tag-signature.txt
  grep -F "[GNUPG:] VALIDSIG ${fingerprint:?Set the approved fingerprint} " build/release/tag-signature.txt
)
git rev-parse "$ref^{tree}"
```

The last command prints the tree of the release, which must equal the
candidate tree in the run summary. Check out the tag to read its files;
the files of the tag are the release.

Then compare the Release with the notes that the release tools pinned in
the tagged `release.yml` prepare from the tagged changelog:

```sh
test -z "$(git status --porcelain)"
git switch --detach "$ref"
tools=$(sed -n 's/^ *ref: \([0-9a-f]\{40\}\)$/\1/p' .github/workflows/release.yml | sort -u)
test "$(printf '%s\n' "$tools" | wc -l)" = 1
curl -fsSL "https://raw.githubusercontent.com/OpenTLV/.github/$tools/scripts/release_notes.py" \
  -o build/release/release_notes.py
GITHUB_REPOSITORY="$repo" python -B build/release/release_notes.py \
  --changelog CHANGELOG.md --version "$version" --output build/release/expected-notes.md
gh api "repos/$repo/releases/tags/$tag" > build/release/release.json
case "${version%%+*}" in *-*) prerelease=true ;; *) prerelease=false ;; esac
jq -e --arg tag "$tag" --arg title "OpenTLV Corpus $version" --argjson prerelease "$prerelease" \
  --rawfile notes build/release/expected-notes.md '
  .tag_name == $tag and .name == $title and .draft == false and .prerelease == $prerelease
  and .body == $notes and (.assets | length) == 0
' build/release/release.json
```

Finally, check the publishing run record. Its workflow is
`.github/workflows/release.yml`, its event `workflow_dispatch`, its branch
`main`, and its head SHA the candidate, and every job of the recorded
attempt succeeded. A run without a successful `release-gate` job does not
qualify a release. Retain the run record with the release evidence, because
GitHub deletes run logs after the retention period.

```sh
gh run view "${run_id:?Set the run ID}" --repo "$repo" \
  --json url,attempt,event,headBranch,headSha,workflowName,conclusion,jobs
```

## Update the release tools

The `candidate` and `publish` jobs check out OpenTLV/.github at one
reviewed full commit SHA, `b1343866b5bd979dcb2abdb7f9712a75f3055ac7`.
Dependabot does not update this pin. To update it, review the changes to
`scripts/release_notes.py`, `scripts/publish_release.py`, and the release
policy since the current pin, then replace the SHA in both jobs and in this
document in one pull request. Run the changelog CLI of the new pin on the
current changelog and on a dated rehearsal section before merging, and
rehearse a release with `publish` off after merging.

[release policy]: https://github.com/OpenTLV/.github/blob/main/docs/releases.md
[retry rules]: https://github.com/OpenTLV/.github/blob/main/docs/releases.md#retry-an-interrupted-publication
[enforce and verify immutable tags]: https://github.com/OpenTLV/.github/blob/main/docs/releases.md#enforce-and-verify-immutable-tags
[rehearsal in a disposable repository]: https://github.com/OpenTLV/.github/blob/main/docs/releases.md#test-in-a-disposable-repository
[contribution guidelines]: https://github.com/OpenTLV/.github/blob/main/CONTRIBUTING.md#changelogs
[SemVer 2.0.0]: https://semver.org/spec/v2.0.0.html
