<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# BER coverage audit

This document audits the BER-TLV conformance cases of all ten registered requests (#133). It counts cases, checks,
and results separately, maps every target to its cases or to an exclusion, and states which evidence exists and
which is missing. The [coverage matrix](ber-coverage-matrix.md) defines the targets, and the four
[coverage records](#targets) describe the cases.

**Status.** The audit of the definitions is complete. **No pinned conformance run of BER-TLV exists**, so this
document reports no verdict of an implementation. [Conformance evidence](#conformance-evidence) states what is
missing.

## Audited revision

| Member | Value |
| --- | --- |
| Corpus commit | `14f10bf13398fb57ebf9b89c64d29a5c6ab43601`, the merge of #139 |
| Snapshot digest, as Probe calculates it | `b1045142bfd9357e52ae931209d72feb3d090675072169c7ef66a7e3d54f7786` |
| Format | `urn:opentlv:corpus:standard:ber`, rule set `framing` |
| Cases | `ber.framing.000001` to `ber.framing.000796`, without a gap |
| Hosted checks of this commit | [Quality] and [Workflow analyzers] passed |

The digests of the reviewed definitions in the four coverage records were calculated again and are unchanged.

## Cases and checks

A case is one input with its configuration. A check is one assertion of a case. Only the lookup cases have two.

| Measure | Count |
| --- | ---: |
| Distinct cases | 796 |
| Checks | 861 |
| Registered requests with cases | 10 of 10 |
| Expected acceptances and rejections, by check | 536 and 325 |
| Active, deprecated, and invalid cases | 796, 0, and 0 |
| Lifecycle events of BER cases | 0 |
| Checks that require a capability | 0 |

The epic #40 estimated 800 to 1,200 cases before the matrix existed. The estimate is no quality gate. Coverage is decided
by the targets, and no case was added to reach a number.

| Request | Short name | Cases | Accept | Reject | Clauses cited | Leaf reasons expected |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `decode`, `strict`, `sequence` | D-seq | 150 | 67 | 83 | 24 of 24 | 9 of 9 |
| `decode`, `strict`, `tree` | D-tree | 226 | 99 | 127 | 27 of 27 | 10 of 10 |
| `encode`, `strict`, `sequence` | E-seq | 149 | 88 | 61 | 33 of 33 | 1 of 1 |
| `encode`, `strict`, `tree` | E-tree | 59 | 59 | 0 | 24 of 27 | None registered |
| `decode-encode`, `strict`, `sequence` | DE-seq | 41 | 41 | 0 | 17 of 35 | 0 of 2 |
| `decode-encode`, `strict`, `tree` | DE-tree | 41 | 41 | 0 | 17 of 34 | 0 of 2 |
| `encode-decode`, `strict`, `sequence` | ED-seq | 32 | 32 | 0 | 16 of 33 | 0 of 2 |
| `encode-decode`, `strict`, `tree` | ED-tree | 33 | 33 | 0 | 17 of 33 | 0 of 2 |
| `lookup`, `strict`, `first` | L-first | 65 | 38 | 27 | 31 of 31 | 10 of 10 |
| `lookup`, `strict`, `all` | L-all | 65 | 38 | 27 | 31 of 31 | 10 of 10 |

The cases of the two lookups are the same 65, so the column of cases adds up to the number of checks. The
[uncited clauses](#uncited-clauses) and the reasons of a round trip have a documented exclusion.

## Targets

All 107 targets of the matrix have at least the number of cases that it requires. Every case belongs to exactly one
target, and its expected outcome is that of the target.

| Targets | Request | Class | Cases | Record |
| --- | --- | --- | ---: | --- |
| A1–A15 | D-seq | Valid | 67 | [Sequence decode](ber-sequence-coverage.md#targets) |
| B1–B11 | D-seq | Malformed or incomplete | 83 | [Sequence decode](ber-sequence-coverage.md#targets) |
| C1–C11 | D-tree | Valid | 99 | [Structural decode](ber-structural-coverage.md#targets) |
| D1–D9 | D-tree | Malformed or incomplete | 127 | [Structural decode](ber-structural-coverage.md#targets) |
| E1–E10 | E-seq | Valid | 88 | [Encoding](ber-writing-coverage.md#targets) |
| F1–F5 | E-seq | Invalid contents | 61 | [Encoding](ber-writing-coverage.md#targets) |
| G1–G10 | E-tree | Valid | 59 | [Encoding](ber-writing-coverage.md#targets) |
| H1–H4, I1–I4 | DE-seq, DE-tree | Valid | 41 + 41 | [Round trips](ber-writing-coverage.md#targets) |
| J1–J7, K1–K7 | ED-seq, ED-tree | Valid | 32 + 33 | [Round trips](ber-writing-coverage.md#targets) |
| L1–L10 | L-first, L-all | Valid | 38 | [Lookups](ber-lookup-coverage.md#targets) |
| M1–M4 | L-first, L-all | Malformed or incomplete | 27 | [Lookups](ber-lookup-coverage.md#targets) |

B8 has six cases, and the matrix requires five. Every other target has exactly the required number.

## Boundaries

Each number counts the accepted checks whose subject has an element with this property. Elements at every depth
count, except in D-seq, which does not read the contents of a definite element. For a request whose input is
`elements`, the shortest encoding of the input was examined. Zero octets that end an indefinite element are no element.

| Boundary | D-seq | D-tree | E-seq | E-tree | DE-seq | DE-tree | ED-seq | ED-tree | L-first | L-all |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Tag number 0 | 7 | 17 | 11 | 10 | 4 | 4 | 5 | 6 | 6 | 6 |
| Tag number 30 | 2 | 2 | 2 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| Tag number 31 | 2 | 2 | 2 | 1 | 0 | 0 | 1 | 1 | 1 | 1 |
| Tag number 127 | 2 | 2 | 2 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| Tag number 128 | 2 | 3 | 3 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| Tag number 16383 | 2 | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Tag number 16384 | 3 | 3 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Tag number 2^32 − 1 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Tag number 2^32 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Tag number 2^64 − 1 | 1 | 1 | 2 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| Tag number 2^64 | 1 | 1 | 2 | 1 | 1 | 1 | 1 | 1 | 3 | 3 |
| Length 0 | 8 | 32 | 35 | 30 | 13 | 13 | 9 | 12 | 12 | 12 |
| Length 1 | 30 | 49 | 32 | 8 | 15 | 15 | 9 | 7 | 29 | 29 |
| Length 127 | 2 | 3 | 2 | 5 | 1 | 1 | 2 | 2 | 0 | 0 |
| Length 128 | 2 | 3 | 3 | 5 | 3 | 3 | 2 | 2 | 0 | 0 |
| Length 255 | 1 | 2 | 2 | 2 | 1 | 1 | 2 | 2 | 0 | 0 |
| Length 256 | 1 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 0 | 0 |
| Length 65535 | 1 | 1 | 2 | 2 | 0 | 0 | 1 | 1 | 0 | 0 |
| Length 65536 | 1 | 1 | 2 | 2 | 3 | 3 | 1 | 1 | 0 | 0 |
| Indefinite form | 15 | 31 | 25 | 23 | 10 | 10 | 10 | 10 | 10 | 10 |
| Longer length than necessary | 6 | 11 | 12 | 0 | 23 | 23 | 2 | 0 | 1 | 1 |
| 126 count octets | 1 | 2 | 1 | 0 | 1 | 1 | 0 | 0 | 0 | 0 |
| 32 or more open elements | 1 | 3 | 2 | 3 | 1 | 1 | 1 | 2 | 0 | 0 |

The zeros are intended:

| Not covered | Reason |
| --- | --- |
| Most tag number limits in round trips and lookups, and 16383, 16384, 2^32 − 1, and 2^32 in E-tree | The decodes and E-seq test the limits. J5, K5, G4, and L7 take representatives |
| 2^32 − 1 and 2^32 in E-seq | E3 excludes the 32-bit limits. An encode copies the identifier octets and converts no number |
| Lengths from 127 in lookups | D-tree tests them, and a lookup accepts the same input. An error of a lookup that depends on the length is not found |
| Length 65535 in the inputs of decode→encode | It occurs in the expected output of case 665 (I4), where a parent moves from 65536 to 65535 |
| Longer lengths than necessary in E-tree and ED-tree | The nested elements cannot state length octets |

## Clauses

Each number counts the checks that cite the clause. `—` means that the clause is not registered for the request, and
0 that no check cites it.

| Clause | D-seq | D-tree | E-seq | E-tree | DE-seq | DE-tree | ED-seq | ED-tree | L-first | L-all |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `decode.subject` | 1 | — | — | — | — | — | — | — | — | — |
| `decode.scan` | 30 | — | — | — | — | — | — | — | — | — |
| `decode.accept` | 67 | — | — | — | — | — | — | — | — | — |
| `decode.reject` | 83 | — | — | — | — | — | — | — | — | — |
| `decode-encode.subject` | — | — | — | — | 41 | 41 | — | — | — | — |
| `decode-encode.shortest` | — | — | — | — | 15 | 23 | — | — | — | — |
| `decode-encode.preserve` | — | — | — | — | 17 | — | — | — | — | — |
| `decode-encode.result` | — | — | — | — | 41 | 41 | — | — | — | — |
| `element.layout` | 3 | 3 | 5 | 8 | 0 | 0 | 0 | 0 | 1 | 1 |
| `element.contents` | 36 | 41 | 17 | 3 | 1 | 1 | 1 | 1 | 5 | 5 |
| `element.extent` | 6 | 5 | 2 | 6 | 0 | 0 | 0 | 0 | 2 | 2 |
| `encode.subject` | — | — | 1 | 1 | — | — | — | — | — | — |
| `encode.identifier` | — | — | 30 | 8 | 2 | 2 | 3 | 3 | — | — |
| `encode.length` | — | — | 29 | 45 | 36 | 38 | 11 | 11 | — | — |
| `encode.indefinite` | — | — | 21 | 23 | 8 | 8 | 0 | 0 | — | — |
| `encode.order` | — | — | 3 | 5 | 0 | 0 | 0 | 0 | — | — |
| `encode.contents` | — | — | 73 | — | — | — | — | — | — | — |
| `encode.preserve` | — | — | 37 | — | 0 | — | 7 | — | — | — |
| `encode.accept` | — | — | 88 | — | — | — | — | — | — | — |
| `encode.reject` | — | — | 61 | — | — | — | — | — | — | — |
| `encode-decode.subject` | — | — | — | — | — | — | 32 | 33 | — | — |
| `encode-decode.result` | — | — | — | — | — | — | 32 | 33 | — | — |
| `encode-tree.contents` | — | — | — | 55 | — | 11 | — | 1 | — | — |
| `encode-tree.accept` | — | — | — | 59 | — | — | — | — | — | — |
| `end-of-contents.octets` | 13 | 25 | 16 | 1 | 0 | 0 | 2 | 2 | 4 | 4 |
| `end-of-contents.match` | 15 | 44 | 9 | — | 0 | 0 | 3 | 2 | 5 | 5 |
| `identifier.class` | 8 | 8 | 8 | 1 | 0 | 0 | 0 | 0 | 1 | 1 |
| `identifier.form` | 8 | 8 | 17 | 0 | 0 | 0 | 0 | 0 | 2 | 2 |
| `identifier.low` | 23 | 24 | 12 | 2 | 0 | 0 | 0 | 0 | 4 | 4 |
| `identifier.high` | 30 | 31 | 21 | 5 | 0 | 0 | 0 | 0 | 7 | 7 |
| `identifier.reserved` | 15 | 26 | 10 | 1 | 0 | 0 | 0 | 0 | 4 | 4 |
| `length.short` | 3 | 6 | 6 | 7 | 0 | 0 | 2 | 2 | 2 | 2 |
| `length.long` | 25 | 37 | 32 | 14 | 10 | 10 | 10 | 8 | 3 | 3 |
| `length.reserved` | 3 | 6 | 3 | — | — | — | — | — | 3 | 3 |
| `length.indefinite` | 10 | 9 | 8 | 0 | 0 | 0 | 0 | 0 | 3 | 3 |
| `lookup.subject` | — | — | — | — | — | — | — | — | 10 | 10 |
| `lookup.scope` | — | — | — | — | — | — | — | — | 9 | 9 |
| `lookup.match` | — | — | — | — | — | — | — | — | 32 | 32 |
| `lookup.accept` | — | — | — | — | — | — | — | — | 19 | 19 |
| `lookup.absent` | — | — | — | — | — | — | — | — | 9 | 9 |
| `lookup.reject` | — | — | — | — | — | — | — | — | 27 | 27 |
| `lookup.first` | — | — | — | — | — | — | — | — | 29 | — |
| `lookup.all` | — | — | — | — | — | — | — | — | — | 29 |
| `representation.octets` | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 | 1 | 1 |
| `representation.identifier` | 16 | 16 | 30 | 8 | 2 | 2 | 3 | 3 | 1 | 1 |
| `representation.length-form` | 5 | 6 | 6 | 12 | 7 | 7 | 9 | 10 | 4 | 4 |
| `representation.result` | 1 | — | — | — | — | — | — | — | — | — |
| `representation.tree` | — | 7 | — | — | — | — | — | — | — | — |
| `representation.sequence` | — | — | 1 | — | — | — | 1 | — | — | — |
| `representation.encoded` | — | — | 6 | 1 | 1 | 1 | — | — | — | — |
| `representation.nested` | — | — | — | 2 | — | — | — | 1 | — | — |
| `representation.query` | — | — | — | — | — | — | — | — | 2 | 2 |
| `representation.selected` | — | — | — | — | — | — | — | — | 12 | 12 |
| `round-trip.steps` | — | — | — | — | 41 | 41 | 32 | 33 | — | — |
| `round-trip.intermediate` | — | — | — | — | 41 | 41 | 0 | 0 | — | — |
| `round-trip.order` | — | — | — | — | 5 | 5 | 4 | 5 | — | — |
| `round-trip.failure` | — | — | — | — | 0 | 0 | 0 | 0 | — | — |
| `sequence.layout` | 6 | 6 | 2 | 2 | 0 | 0 | 0 | 0 | 1 | 1 |
| `sequence.empty` | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| `structure.children` | — | 92 | 60 | 0 | 0 | 0 | 0 | 3 | 7 | 7 |
| `structure.boundary` | — | 91 | 11 | — | 0 | 0 | 0 | 0 | 5 | 5 |
| `structure.no-end-of-contents` | — | 15 | 8 | — | 0 | 0 | 0 | 0 | 3 | 3 |
| `tree.subject` | — | 1 | — | — | — | — | — | — | — | — |
| `tree.read` | — | 11 | — | — | — | — | — | — | — | — |
| `tree.accept` | — | 99 | — | — | — | — | — | — | — | — |
| `tree.reject` | — | 127 | — | — | — | — | — | — | — | — |

### Uncited clauses

Of the 66 clauses, 65 are cited for at least one request. An uncited clause is an exclusion for this request and not
a covered one:

| Request | Uncited | Reason |
| --- | --- | --- |
| E-tree | `identifier.form`, `length.indefinite`, `structure.children` | The input already states the form and the children. `encode.indefinite` and `encode-tree.contents` decide the output |
| Round trips | Clauses of identifiers, lengths, end-of-contents octets, elements, sequences, and structure, each where the column has 0 | They apply to a step. The checks of the single decodes and encodes cite them |
| Round trips | `encode.order`, `encode.preserve`, `encode.indefinite`, `representation.octets`, and `round-trip.intermediate`, each where the column has 0 | `round-trip.order` and the clause of the result decide the same expectation. The result never shows the intermediate octets or elements |
| Round trips | `round-trip.failure`, never cited | The subject has to be accepted by both steps, so no rejection is expected. Its two leaf reasons occur only in observations |

## Unmatched checks

The [consistency check](expectation-consistency.md) compares expectations of different requests. For BER-TLV, it has
335 pairs and no contradiction. A check without a pair is not compared, which is neither a pass nor a defect:

| Request | Checks | Without a pair |
| --- | ---: | ---: |
| D-seq | 150 | 69 |
| D-tree | 226 | 137 |
| E-seq | 149 | 109 |
| E-tree | 59 | 32 |
| DE-seq, DE-tree | 41 + 41 | 0 + 0 |
| ED-seq, ED-tree | 32 + 33 | 4 + 14 |
| L-first, L-all | 65 + 65 | 35 + 35 |
| Total | 861 | 435 |

## Exclusions

- **Requests.** The [assessment](ber-lookup-valid-input-assessment.md#decision) defers or excludes every other lookup
  and every `valid-input` request. They have no cases and are not part of this audit.
- **Inputs.** The [matrix](ber-coverage-matrix.md#exclusions) lists what no target covers, with the reason.
- **Clauses and boundaries.** The tables above list what a single request does not cover.

## Expectations stay in the data

| Question | Result |
| --- | --- |
| Are the expectations correct? | A new calculation, written for this audit from the contracts, read only the case files. It derived the same result and reason for all 861 checks |
| Does an adapter request contain an expected result? | No. A recording adapter received all 861 BER requests from Probe `45acf36b596d3ef0c4b5e8357dbc1f8d72c0750f`. Each has only `type`, `id`, `standard`, `configuration`, `input`, and `request`, and the last four equal the case |
| Does a script supply a missing expectation? | No. `scripts/integrity.py` and `scripts/consistency.py` write no file. The schemas reject all 75 variants in which one required part of an expectation was removed or `null`, for each request and outcome |
| Is an unsupported check credited? | No. The recording adapter ran no implementation and answered every request as unsupported. Probe reported 0 judged and 0 passed, and failed the run with `no-judged-checks` |
| Is Fixed TLV unchanged? | Yes. `fixed/` and its schema are identical to commit `44a0a7e36f51ed8c184e5421658b55aca58b0a82`, before the first BER change. All 1,173 cases keep their digests |

The calculation and the recording adapter are not part of the repository and are not an oracle. The oracle records of
all 796 cases are `self-reviewed`, because their only reviewer is the author.

## Conformance evidence

### Pinned run

There is none. These parts are missing, and all of them belong to TestLab:

| Part | State on 2026-12-29 |
| --- | --- |
| Corpus pin | TestLab `0cfcf4f` pins Corpus `44a0a7e36f51ed8c184e5421658b55aca58b0a82`, which has no BER cases |
| Adapter | No TestLab adapter declares a BER request |
| Library pin | TestLab pins OpenTLV 0.2.0 and a 0.2.0 candidate. The observations below used later commits, and no released version contains them |
| Tracking | No TestLab issue covers the BER adapter or its run |

Probe is not a missing part: commit `45acf36b596d3ef0c4b5e8357dbc1f8d72c0750f`, which TestLab already pins, selects all
861 BER checks and transports their requests without a change.

A run closes this gap only if its record states all of these:

1. The commits of Corpus, Probe, TestLab, and Library, the revision of the adapter, and the platform and toolchain.
2. The support that the adapter declares, separately for each of the ten requests, and its limits.
3. For each request, the numbers of selected, judged, passed, failed, unsupported, and not applicable checks, and
   of execution errors. An unsupported check is never a pass.
4. The match of reasons, separately from the verdicts.
5. The digest of the report, and where it is kept.

The expanded run needs the same record for all ten requests. A first run may cover fewer.

### Observations before the merge

These local runs are no conformance evidence. They only corroborate the expectations, which were never changed because
of them. The numbers count cases:

| Request | OpenTLV Library | Agree | OpenSSL 3.5.5 agree | OpenSSL differ |
| --- | --- | ---: | ---: | ---: |
| D-seq | `dfba994a9a36b854ab4b285168638d75ca6c28ee`, through Probe and a temporary adapter | 150 of 150 | 121 | 29 |
| D-tree | `dfba994a9a36b854ab4b285168638d75ca6c28ee`, called directly | 226 of 226 | 187, outcome only | 39 |
| Encodes and round trips | `2a95f94a9eef2cf356eec5b466bd3df9ab0d7b97`, called directly | 355 of 355 | Not run | Not run |
| Lookups | `20f31dfd1cecaed0cd4ee9d1be7b320eadf13a14`, called directly | 65 of 65 | Not run | Not run |

### Differences of implementations

The differences describe the implementation and never the expected result:

| Implementation | Difference | Record |
| --- | --- | --- |
| OpenSSL | Limits the tag number, accepts non-minimal identifiers and the reserved tag, reads `ff` as a count, and accepts some missing end-of-contents octets | [Sequence](ber-sequence-coverage.md#observations-of-implementations), [structure](ber-structural-coverage.md#observations-of-implementations) |
| OpenTLV Library | For cases 259, 260, and 368, reports the defect of a later header and not `truncated.value`. The outcome is equal | [Structure](ber-structural-coverage.md#observations-of-implementations) |
| OpenTLV Library | Its default identifier limit was raised for the runs. With the default, checks above the limit are unsupported | [Sequence](ber-sequence-coverage.md#observations-of-implementations) |

## Acceptance criteria of the epic

| Criterion of #40 | Evidence | State |
| --- | --- | --- |
| Inputs and expected outcomes are explicit, and no script supplies them | [Expectations stay in the data](#expectations-stay-in-the-data) | Met |
| Contract, registry, schema, examples, and cases pass the offline and hosted checks, and negative tests catch invalid combinations and contradictions | [Audited revision](#audited-revision); 135 invalid and 69 valid BER fixtures; the tests of both scripts | Met |
| Each target maps to cases or an exclusion, separated by request and class, with the unmatched cases | [Targets](#targets), [boundaries](#boundaries), [clauses](#clauses), [unmatched checks](#unmatched-checks) | Met |
| TestLab declares support for each request, and requests contain no expected results | The requests contain none. No adapter declares BER | Open |
| A reproducible report pins all revisions and records selection, verdicts, and limitations | None | Open |

The issues #40 and #133 can be closed when the two open criteria have a [pinned run](#pinned-run).

## Release readiness

The definitions do not block a release: the hosted checks of the audited commit passed, the lifecycle log is
unchanged, and all definitions are active. The version, the dated changelog section, and the rehearsal are part of
[preparing the release](releasing.md#publish-a-release). This audit authorizes no release.

## Limitations

- Coverage counts targets and not defects. The deliberate faults in the coverage records show which errors the cases
  find.
- The clause table counts citations. A clause that a check relies on without citing it is not counted.
- The new calculation and the cases have the same author, so both can share a misreading of X.690.

[Quality]: https://github.com/OpenTLV/opentlv-corpus/actions/runs/52620726680
[Workflow analyzers]: https://github.com/OpenTLV/opentlv-corpus/actions/runs/52620726482
