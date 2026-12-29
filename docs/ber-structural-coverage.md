<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# BER structural decode coverage

This document describes the conformance cases for the strict structural decode of BER-TLV
(#130): what they cover, what they leave out, and how they were reviewed. The
[structural decode contract](../ber/structural-decode.md) defines the request, and the
[coverage matrix](ber-coverage-matrix.md#coverage-targets-of-the-structural-decode) the
targets.

## Dataset

| Member | Value |
| --- | --- |
| Format | `urn:opentlv:corpus:standard:ber`, rule set `framing` |
| Request | `decode`, `strict`, `tree` |
| Cases | 226 active cases with 226 checks, `ber.framing.000151` to `ber.framing.000376` |
| Expected results | 99 acceptances and 127 rejections, 55 of them with `nesting` |
| Lifecycle | No events. A new case is active without an event |
| Digest of the reviewed definitions | `sha256:2434da5186df5e90c31f90660cd2b94a8717dd27e04d10a16f71a2702f43725c` |

The digest is that of the output of this command, which lists the
[definition digest](test-case-contract.md#definition-digest) and the path of each case:

```sh
python scripts/integrity.py digest $(seq -f 'ber/cases/ber.framing.%06g.json' 151 376) | tr -d '\r' | sha256sum
```

Each case has one input and one check, `<case ID>/decode-tree`. All 226 inputs are distinct,
and the longest one has 65,546 octets. The cases cite all 27 clauses of the request.

## Targets

All serials belong to `ber.framing`.

| Accepted | Case serials | Rejected | Case serials | Reason |
| --- | --- | --- | --- | --- |
| C1 Empty input | 151 | D1 Incomplete, no definite parent | 250–268 | `truncated.*` |
| C2 Adjacent outermost elements | 152–156 | D2 Malformed, no definite parent | 269–291 | `malformed.*` |
| C3 Children of a definite element | 157–161 | D3 Malformed in a definite element | 292–314 | `malformed.*` |
| C4 Children of an indefinite element | 162–164 | D4 Identifier crosses the parent | 315–322 | `nesting` |
| C5 Mixed forms and depth 32 | 165–179 | D5 Length crosses the parent | 323–331 | `nesting` |
| C6 Siblings | 180–184 | D6 Contents cross the parent | 332–350 | `nesting` |
| C7 Elements that end together | 185–188 | D7 End-of-contents octets not in the parent | 351–361 | `nesting` |
| C8 Octets that are no structure | 189–197 | D8 One of several ancestors is crossed | 362–367 | `nesting` |
| C9 Identifiers of a child | 198–227 | D9 Several defects | 368–376 | The first one in wire order |
| C10 Lengths of a child | 228–240 | | | |
| C11 Lengths of a constructed element | 241–249 | | | |

### End-of-contents octets

| Defect | Where | Reason | Case serials |
| --- | --- | --- | --- |
| Missing | At the end of the input | `truncated.end-of-contents` | 264–268 |
| Missing | At the end of a definite parent | `nesting` | 351–361, 365 |
| Malformed | With and without a definite parent | `malformed.end-of-contents` | 287–291, 312–314 |
| Extraneous | Outermost | `malformed.tag.reserved` | 273, 274, 280 |
| Extraneous or misplaced | In a definite element, where they end neither it nor an ancestor | `malformed.tag.reserved` | 298, 301–304, 306 |

## Consistency with the sequence decode

62 cases have the input of a sequence case and name it in `related`. The relation
[`view.decode.strict`](expectation-consistency.md#flat-and-structural-decodes) compares these
pairs and finds no contradiction:

| Expected with `sequence` | Expected with `tree` | Pairs |
| --- | --- | ---: |
| Accept | Accept | 18 |
| Accept | Reject | 4 |
| Reject | Reject | 40 |

The four pairs with different outcomes are cases 50, 52, 63, and 64 with cases 332, 298, 303,
and 364. Case 332 has the input `30 03 04 02 aa`.

The other 164 structural cases and 88 sequence cases have no counterpart. This is a gap of the
comparison and not a defect. The relation never compares children, or the reasons `nesting` and
`malformed` of a structural decode with a flat acceptance.

## Exclusions

The matrix lists the [exclusions](ber-coverage-matrix.md#exclusions) with their reasons. For
this request, they include every combination of the two forms deeper than 3, and nesting deeper
than 32. The identifier and length boundaries at the outermost level belong to the
[sequence decode](ber-sequence-coverage.md). Here they are tested in a child of a definite
element.

## What the cases cannot show

- **Reasons.** The verdict of a rejection depends only on the outcome. A decoder that reports a
  crossed parent as an incomplete input passes, and the reason match is reported separately.
- **Extents.** The result does not state where an element ends. A wrong extent shows only through
  the next element, a wrong parent, or a rejection.
- **Original length octets and end-of-contents octets.** The result does not contain them.
- **Implementation or adapter.** An adapter that builds the tree with a flat decoder tests its own
  traversal.
- **Other requests.** A pass never establishes the sequence decode, an encode, a lookup, or a
  round trip.

### Implementation limits

These are limits of implementations and not rules of BER. An implementation that reaches one is
unsupported for the check:

| Limit | Cases that can reach it |
| --- | --- |
| 32 open elements | 177–179 |
| Tag numbers above 32 or 64 bits | 224–227 |
| 126 count octets | 240, 248 |
| Contents of 65,535 octets or more | 234, 235 |

## Review

No implementation was used to write or change an expectation.

| Area | Result |
| --- | --- |
| Expectations | The input and result of each case were written from the contract. A separately written decoder, which read only the case files, derived the same result and reason for all 226 checks |
| Rationales | Each rationale names exactly the clauses that its check cites |
| Fault detection | See [below](#deliberate-faults) |
| Sequence decode and Fixed TLV | Their cases, requests, and digests are unchanged |
| Inputs | All inputs are synthetic and were written for the Corpus |

The oracle records are `self-reviewed`, because their only reviewer is the author. The second
derivation is a separate calculation and not an approval by another person.

### Deliberate faults

The separate decoder was run with one error at a time. Each number is the count of checks with a
wrong verdict, of 226. A wrong reason alone is not counted.

| Error | Checks |
| --- | ---: |
| Returns definite contents without examining them, or examines only the first level | 136, 34 |
| Limits a child by the input and not by its parent: definite contents, end-of-contents octets, or identifier and length octets | 9, 9, 9 |
| Cuts the contents at the end of the parent or input | 21 |
| Ends an indefinite element at the end of its definite parent, or after half of its end-of-contents octets there | 3, 2 |
| Takes one octet `00`, or `00` with any octet, as the end | 37, 6 |
| Skips `00 00` in a definite element, or at the outermost level | 6, 3 |
| Returns the end-of-contents octets as a child | 31 |
| Reports every length as definite | 31 |
| Accepts non-minimal identifiers | 9 |
| Accepts the reserved tag everywhere, or only in a child | 16, 9 |
| Reads `ff` as 127 count octets | 5 |
| Accepts the indefinite form of a primitive element | 6 |
| Keeps only the low 8, 16, 32, or 64 bits of a length | 12, 8, 5, 2 |
| Keeps only the last of equal identifiers, or sorts the elements | 4, 10 |
| Returns only the first child, or the children in reverse order | 17, 17 |
| Returns a constructed element without children as a primitive one | 14 |
| Returns the children beside their parent and not inside it | 92 |

A first run showed only one failing check for each of the two errors in the fourth row. Three
cases were therefore added to D7. These decoders are not an oracle and are not part of the
repository.

## Observations of implementations

Before the merge, two implementations were run locally on the reviewed definitions. The
observations only corroborate the expectations, and none was changed because of them.

| Implementation | Observation |
| --- | --- |
| OpenTLV Library, commit `dfba994a9a36b854ab4b285168638d75ca6c28ee`, function `opentlv_format_tree_reader_next` | Called directly, without Probe or an adapter. The outcome and the whole tree agree in all 226 cases. The run raised the identifier limit to 1,024 octets and the number of frames to 64 |
| OpenSSL 3.5.5, function `ASN1_parse_dump` | Only the outcome was compared. It agrees in 187 cases and differs in 39 |

The Library reports a crossed parent with its own result code. It reads the children of an
element before the element is complete. For cases 259, 260, and 368, it therefore reports a
defect of a later header, where the contract has `truncated.value`. This is a difference in the
reason and not in the outcome.

The 39 differences of OpenSSL were reviewed again with the contract and do not change an
expectation:

| Cases | OpenSSL | Contract |
| --- | --- | --- |
| 224–227 | Rejects tag numbers that its integer type cannot hold | `identifier.high` has no upper limit |
| 236, 245, 249 | Rejects the length 0 in the long form at the end of the input | `length.long` permits it |
| 264, 265, 267, 268, 351, 353, 354, 365 | Accepts missing end-of-contents octets | `end-of-contents.octets`, `structure.boundary` |
| 269–271, 292–297 | Accepts non-minimal identifiers | `identifier.low`, `identifier.high` |
| 277–279, 298–304, 306, 313 | Accepts the number 0 of the universal class as an element | `identifier.reserved`, `structure.no-end-of-contents`, `end-of-contents.match` |
| 281–283 | Reads `ff` as 127 count octets | `length.reserved` |

These observations are not a pinned conformance run. That run needs a merged Corpus commit and a
TestLab adapter that declares this request separately from the sequence decode.
