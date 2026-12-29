<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Migrating to Corpus 0.3.0

Corpus 0.3.0 removes the numbered schemas and Fixed TLV editions. This is a
**breaking change** for every program that reads Corpus files. This guide is for
the maintainers of such programs: it names the last pins with the old layout and
the first one with the new layout, and lists the steps between them.

**Status.** The tag `v0.3.0` is the first release with the new layout. It also adds
BER-TLV as the second format, which does not change the Fixed TLV data. The
[Releases page](https://github.com/OpenTLV/opentlv-corpus/releases) shows whether the
tag is published. The [release-scoped contract](release-scoped-contract.md) defines the
layout and gives the reasons for it.

## Stay or move

You do not have to move now. A pin never changes, and published tags stay available.
Moving is a decision that you make for the Corpus pin and its consumer together,
because no program reads both layouts by an alias or a fallback.

| Snapshot | Commit | Tree | Content |
| --- | --- | --- | --- |
| **Last release with the old layout**, `v0.2.0` | `ec448c7021138d6cb1159bcf07990ad88a4dead6` | `8e6f4e90cfac8e2376d282043cc56c368c422cba` | 282 cases, only the strict decode |
| **Last commit with the old layout** | `cdae3e72d27352200f5e15d0036792328e6eb1a9` | `e112049eb2dc6dacd69afbc4b4b3797167c5bc9c` | 1,173 cases with 1,596 checks, all 14 requests |
| **First commit with the new layout** | `08f8de2cfd68fd50843d77780705dc3639d1d51f` | `f5030727e75e1b2275f3688cc2084ffa340ea9de` | The same 1,173 cases and 1,596 checks |
| **First release with the new layout**, `v0.3.0` | The commit of the signed tag, see below | Printed by the same steps | The same Fixed TLV cases, and 796 BER-TLV cases with 861 checks. Together 1,969 cases, 2,457 checks, 24 requests |

A file cannot name the commit that contains it. Take the commit and the tree of `v0.3.0`
from the tag, as in [verify a release](releasing.md#verify-a-release).

To stay, keep the whole set of pins, not only that of the Corpus:

| Pins | Use |
| --- | --- |
| Corpus `v0.2.0` with Probe `v0.1.0`, as pinned by TestLab `v0.2.0` | Reproduce published results |
| Corpus `cdae3e72d27352200f5e15d0036792328e6eb1a9` with Probe `v0.1.0`, or with Probe at `4aa412a7dbb5371dc606980f51f619b266b8b82b` | Run every request with the old layout |

To move, pin Corpus `v0.3.0`, and use Probe at
`45acf36b596d3ef0c4b5e8357dbc1f8d72c0750f` or later. Probe `v0.1.0`
cannot read the new layout; see [consumer status](#consumer-status).

## What changed

| | Old layout | New layout |
| --- | --- | --- |
| Schema files | `schemas/case-1.schema.json`, `registry-1`, `lifecycle-1`, and `fixed-1` to `fixed-8` | `schemas/case.schema.json`, `registry`, `lifecycle`, and `fixed` |
| Schema identity | `urn:opentlv:corpus:schema:case:1` | `urn:opentlv:corpus:schema:case` |
| Format of a case, `normative.standard.ref` | `urn:opentlv:corpus:standard:fixed:1` to `fixed:8` | `urn:opentlv:corpus:standard:fixed` |
| Registry | One entry of `standards` for each edition, with its requests and shared lists of clauses, reasons, and capabilities | One entry for the format. `rules` holds rule sets, `requests` their requests, and each request its own lists |
| What identifies the meaning of a check | The edition and the request | The format, the rule set, and the request: `operation`, `strictness`, and `view` |
| Definition digests | | All different, because they cover the identities |
| Compatibility | Stated by each number | Stated only by the version of the release |

These did not change: case IDs, assertion keys, check IDs, configurations, inputs,
requests, clauses, expected results, lifecycle states, and the way to compute a
digest.

## Steps for a consumer

1. **Change the pin and the consumer together.** Record the full commit SHA, or the
   release tag and the commit it names. Without Git, use the
   [offline archive](releasing.md#use-the-archive-offline), and record its SHA-256 too. A schema identity does not tell which
   snapshot you have.
2. **Load the five schemas by name:** `case`, `registry`, `lifecycle`, `fixed`, and `ber`.
   Read them from the same snapshot as the cases.
   Remove the resolution of `<name>-<version>.schema.json`.
3. **Reject the old layout and any mixture.** Check the whole snapshot before you
   select a case or start an adapter: no `schema`, `$id`, `payload_schema`, or `ref`
   ends in a number, and `schemas/` has exactly the expected files. Do not skip
   single files. [Old and mixed snapshots](release-scoped-contract.md#old-and-mixed-snapshots)
   lists the findings.
4. **Select by request.** Replace each edition with its requests, from the
   [table below](#requests-and-expected-counts). Read clauses, reasons, and
   capabilities from the entry of the request in `registry.json`.
5. **Declare support for each request.** An adapter states the configurations of each
   request separately. Do not derive writing from reading, or `strict` from
   `valid-input`, as [independent support](release-scoped-contract.md#independent-support)
   explains.
6. **Update stored digests on purpose.** Declarations of known defects, baselines,
   and other data with a digest no longer match. [Map them](#map-old-digests), review
   each one, and record the new digest. Never convert them automatically.
7. **Keep old reports as they are.** A report belongs to its pins. To compare an old
   and a new run, match the check IDs, and use the mapping to show that the definition
   is equivalent.
8. **Decide about BER-TLV.** The 796 BER-TLV cases are an addition. A consumer that does
   not know the format `urn:opentlv:corpus:standard:ber` does not execute them, and
   reports them as unsupported if it selects them. They never count as passed.
9. **Compare the counts** of your selection with the tables below.

### Requests and expected counts

Every case is active, and each count is the number of checks. The Fixed TLV requests
have the same checks in the two commits above and in `v0.3.0`:

| Old edition | Request | Checks |
| ---: | --- | ---: |
| 1 | `decode`, `strict`, `sequence` | 410 |
| 2 | `lookup`, `strict`, `first` | 96 |
| 2 | `lookup`, `strict`, `last` | 96 |
| 2 | `lookup`, `strict`, `any` | 96 |
| 3 | `encode`, `strict`, `sequence` | 82 |
| 4 | `decode-encode`, `strict`, `sequence` | 62 |
| 4 | `encode-decode`, `strict`, `sequence` | 62 |
| 5 | `lookup`, `valid-input`, `first` | 68 |
| 5 | `lookup`, `valid-input`, `last` | 68 |
| 5 | `lookup`, `valid-input`, `any` | 68 |
| 6 | `lookup`, `strict`, `all` | 144 |
| 6 | `lookup`, `valid-input`, `all` | 95 |
| 7 | `decode`, `valid-input`, `sequence` | 122 |
| 8 | `encode`, `valid-input`, `sequence` | 127 |
| | Total | 1,596 |

BER-TLV is new in `v0.3.0`. Its rule set is `framing`, and it has no old edition:

| Request | Checks |
| --- | ---: |
| `decode`, `strict`, `sequence` | 150 |
| `decode`, `strict`, `tree` | 226 |
| `encode`, `strict`, `sequence` | 149 |
| `encode`, `strict`, `tree` | 59 |
| `decode-encode`, `strict`, `sequence` | 41 |
| `decode-encode`, `strict`, `tree` | 41 |
| `encode-decode`, `strict`, `sequence` | 32 |
| `encode-decode`, `strict`, `tree` | 33 |
| `lookup`, `strict`, `first` | 65 |
| `lookup`, `strict`, `all` | 65 |
| Total | 861 |

If you move from `v0.2.0`, your selection also grows: it had only the first 282
cases of the strict decode. Record this apart from the change of the layout. You can
do so by running `cdae3e72d27352200f5e15d0036792328e6eb1a9` with your old consumer
first.

### Map old digests

`lifecycle.json` has one `migration` event for each case, with the old digest in
`digest` and the new one in `revised_digest`. This command prints all of them:

```sh
python -c "import json; [print(e['case'], e['digest'], e['revised_digest']) for e in json.load(open('lifecycle.json', encoding='utf-8'))['events'] if e['reason'] == 'migration']"
```

For example, `fixed.flat.000001` changed from
`sha256:2d75aee751e1de7f5a68fd822c681cc930c7f3c03d3b551b650e744568a968fd` to
`sha256:0b06fa00c1f212d6ec2820c1effae827732470f43ad7f6130cc76fec75153e2b`. The digests
of the cases in `v0.2.0` are the old ones of this mapping. Test your own computation
with the [example digests](release-scoped-contract.md#example-digests).

BER-TLV cases have no `migration` event, because they never had an old layout.

## After the move

The version of a release now tells whether you can take it:

| Release | Before 1.0.0 | From 1.0.0 |
| --- | --- | --- |
| Breaking | Minor version, with **Breaking Changes** in the changelog | Major version, with **Breaking Changes** |
| New cases, requests, or formats | Minor version | Minor version |
| Fixes, such as a corrected case | Patch version | Patch version |

A new minor version before 1.0.0 can therefore be breaking, so read the
[changelog](../CHANGELOG.md) before you take one. A commit between two releases makes
no promise at all. The [versioning rules](test-case-contract.md#versioning) are
complete.

## Consumer status

The number of cases says what the Corpus covers, not what an implementation passes. This
section keeps the two apart.

| Consumer | State on 2026-12-29 |
| --- | --- |
| Probe | Reads the new layout since OpenTLV/opentlv-probe#83. No Probe release contains this change yet, so pin a commit. The [Probe upgrade guide](https://github.com/OpenTLV/opentlv-probe/blob/main/docs/release-scoped-upgrade.md) has the steps for adapters and reports |
| TestLab | `main` pins Corpus `44a0a7e36f51ed8c184e5421658b55aca58b0a82` with Probe `45acf36b596d3ef0c4b5e8357dbc1f8d72c0750f`. No TestLab release has these pins yet. Its [migration guide](https://github.com/OpenTLV/opentlv-testlab/blob/main/docs/migration-0.3.0.md#what-was-verified) records the results of concrete libraries for Fixed TLV |

- **Fixed TLV.** From the Corpus commit that TestLab pins to `v0.3.0`, no Fixed TLV case,
  contract, or schema changed, nor did `lifecycle.json`. The registry has only additions.
  The TestLab results therefore apply to the same definitions, but TestLab has not run
  with `v0.3.0` yet. Most runs cover only the strict sequence decode, or a part of it.
- **BER-TLV.** No implementation has a conformance result yet. TestLab has no BER-TLV
  adapter; OpenTLV/opentlv-testlab#109 tracks it. The
  [coverage audit](ber-coverage-audit.md) describes the data, not an implementation.

### Probe with the new layout

Measured on 2026-12-29 on Windows with CPython 3.11, with `opentlv-probe select` of Probe
`45acf36b596d3ef0c4b5e8357dbc1f8d72c0750f`. This command loads and verifies a snapshot
and selects its checks, but runs no adapter:

| Corpus snapshot | Result |
| --- | --- |
| `08f8de2cfd68fd50843d77780705dc3639d1d51f` and `44a0a7e36f51ed8c184e5421658b55aca58b0a82` | 1,596 checks of 1,173 cases selected, exit code 0 |
| The data of `v0.3.0`, unpacked from an offline archive of `b1b392c0781acffa996ddec01587e8fa3a664c88` | 2,457 checks of 1,969 cases selected, exit code 0 |
| `v0.2.0` and `cdae3e72d27352200f5e15d0036792328e6eb1a9` | Rejected, exit code 1: `snapshot.numbered-identity` |
| The new snapshot with one case of the old layout, and the reverse | Both rejected in the same way |

Probe `3cf1fba8efc67dc0ad9a864a05b36dd3e8a6a30b`, the tip of `main` on that day, gave the
same results for the archive, the two old snapshots, and the new snapshot with one old case.

With the same archive, `opentlv-probe run` and the TestLab adapter for tlv-rs 0.3.0
passed 226 checks of the Fixed TLV strict sequence decode, as in the TestLab record. The
other 2,231 checks, including all 861 of BER-TLV, were reported as unsupported.

### Probe with the old layout

Measured on 2026-12-29 on Windows with CPython 3.11, with the conformance collection
and a synthetic adapter that supports all requests of the old layout. The two Probe
versions gave the same results:

| Corpus snapshot | Probe `v0.1.0` (`e216e60f4790777e44b1ae5d013dd9c90da312bf`) and `main` at `4aa412a7dbb5371dc606980f51f619b266b8b82b` |
| --- | --- |
| `v0.2.0` | 282 checks passed, exit code 0 |
| `cdae3e72d27352200f5e15d0036792328e6eb1a9` | 1,596 checks passed, exit code 0 |
| `08f8de2cfd68fd50843d77780705dc3639d1d51f` | Rejected before the adapter started, exit code 1: `schema identity urn:opentlv:corpus:schema:registry is not supported` |
| The new snapshot with one case of the old layout | Rejected in the same way |
| The old snapshot with one case of the new layout | **Not rejected.** The case is excluded as unsupported, the other 1,595 checks passed, exit code 0 |

- **Old tools with the new layout fail safely.** They run no check.
- **One mixture passes unnoticed in these versions.** The last row is why step 3 asks for
  a check of the whole snapshot. Probe has this check since OpenTLV/opentlv-probe#83.

## Readiness for the release

This is the state on 2026-12-29, when the release was prepared:

| Condition | State |
| --- | --- |
| The new layout is on `main`, and hosted checks passed | Met: [Quality] and [Workflow analyzers] at `08f8de2cfd68fd50843d77780705dc3639d1d51f` |
| Every case is equivalent to its old definition | Met: a separate script compared all 1,173 cases and both digests of each event |
| Published tags are unchanged | Met: `v0.1.0-rc.1`, `v0.1.0`, and `v0.2.0` name the same tag objects on GitHub and in an earlier clone |
| The changelog has a dated `0.3.0` section with **Breaking Changes** and names this guide | Met |
| Probe verified all Fixed TLV requests with the new layout | Met: the tests of OpenTLV/opentlv-probe#83 check the counts of all 14 requests at `44a0a7e36f51ed8c184e5421658b55aca58b0a82`, and run and replay each request with the example cases and a scripted adapter |
| A rehearsal without publishing passed for the exact commit of the release | Done after the merge, so the result is in OpenTLV/opentlv-corpus#143 |

[Quality]: https://github.com/OpenTLV/opentlv-corpus/actions/runs/52510156439
[Workflow analyzers]: https://github.com/OpenTLV/opentlv-corpus/actions/runs/52510156628
