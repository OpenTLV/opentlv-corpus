<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Keyed lookup coverage

This document describes the conformance cases for
[Fixed TLV edition 2](../fixed/keyed-lookup.md), keyed lookup (#58, #63, #74):
what they cover, what they leave out and why, and how they were reviewed.
[Fixed TLV coverage](fixed-coverage.md) describes the strict decode cases of
edition 1. The two are counted separately.

**Status.** This record describes its pinned revision, which has the numbered layout.
Edition numbers, numbered identities, and definition digests below are those of the
pin. The [table of requests](../fixed/README.md#identity-and-requests) shows what each
edition is called now, and the [migration guide](migration-0.3.0.md) how to find the
current digests. The cases, their IDs, and their expected results did not change.

## Dataset

The [pinned corpus revision] is `ce52c807c41fd7b0b9d6ad01575b60ae6d67d034`,
the merge of #62. It fixes both the cases and the contract that they test:

| Member | Value at the pin |
| --- | --- |
| Normative edition | `urn:opentlv:corpus:standard:fixed:2`, rule set `flat` |
| Contract | [`fixed/keyed-lookup.md`][pinned contract] |
| Payload schema | `urn:opentlv:corpus:schema:fixed:2` |
| Requests | `lookup`, `strict`, and `first`, `last`, or `any` |
| Lookup cases | 77 active cases with 231 checks |
| All conformance cases | 487 active cases with 641 checks, of which 410 are the decode checks of edition 1 |

[Quality] and [Workflow analyzers] passed on GitHub at this revision. A
statement about lookup results names this edition, the view, and the Corpus
revision that was run.

After the pin, #63 added 12 cases with 36 checks. The edition 2 contract and
the 77 cases at the pin are unchanged, so the collection then had 89 active
lookup cases with 267 checks, and 499 active conformance cases with 677
checks. The [strict encoding cases](strict-encoding-coverage.md) of edition 3
and the [round-trip cases](round-trip-coverage.md) of edition 4, which followed,
are counted separately.

Later, #74 added 7 lookup cases with 21 checks. The edition 2 contract and the
89 earlier lookup cases are unchanged, so the collection then had 96 active
lookup cases with 288 checks, and 712 active conformance cases with 904
checks. The rest of this document describes these 96 cases.

Cases `fixed.flat.000411` to `fixed.flat.000499` and `fixed.flat.000706` to
`fixed.flat.000712` are the edition 2 cases. All serials below belong to
`fixed.flat`. Each case has one configuration, input,
and queried tag, and three checks: `lookup-first`, `lookup-last`, and
`lookup-any`.

| Expected result | Cases | Checks |
| --- | ---: | ---: |
| The tag occurs once | 38 | 114 |
| The tag occurs several times | 17 | 51 |
| The tag is absent | 13 | 39 |
| The input is rejected | 28 | 84 |
| Total | 96 | 288 |

Every case has all three views, because an adapter can declare only one of
them, and a result for one view never counts for another. An implementation
with one view therefore gets 96 checks.

The rejected inputs end inside a tag in 6 cases, inside a length in 7, and
inside a value in 15. All 20 clauses of edition 2 are cited. The largest input
has 773 octets.

## Targets

A configuration is written as tag / length, where B is big-endian, L is
little-endian, and `1` is a one-octet field. *w* is the width of a field in
octets.

| Target | Conditions | Case serials |
| --- | --- | --- |
| K1 Presence | The first, a middle, and the last element of one sequence; an absent tag in the same sequence; the empty sequence with the narrowest and widest fields; a single element with an empty value | 411–417 |
| K2 Only element tags match | The queried tag occurs only as a length and value octet, or only in an element-like value; an element follows a long element-like value, or a zero tag with an empty value; the selected value contains every octet | 418–422 |
| K3 Queried tag | For each of the 15 [representative pairs](fixed-coverage-targets.md#selection-rules), the queried tag stands among tags with the octets reversed, the highest bit changed, and the lowest bit changed; an absent tag is the byte-reversed form of a 2B or 2L tag, or shares its low 32 bits with an 8B tag | 423–440 |
| K4 Boundary tags | The tags 0, 2^(8*w* − 1) − 1, 2^(8*w* − 1), and 2^(8*w*) − 1 at widths 1, 4, and 8; an absent zero tag; an absent tag of all ones; the tag 2^53 + 1 beside 2^53 | 441–455 |
| K5 Repeated tags | See [repeated tags](#repeated-tags) | 456–466 |
| K6 Incomplete input | See [incomplete input](#incomplete-input) | 467–478 |
| K7 Declared length | After a complete occurrence, 2^(8*w* − 1) with no octet available for 1, 2L, 4B, and 8L; 2^32 with no octet available for 8B; 2^(8*w*) − 1 with one octet available for 1, 2B, 4L, and 8B | 479–487 |
| K8 Four-octet little-endian fields | See [four-octet little-endian fields](#four-octet-little-endian-fields) | 488–499 |
| K9 One-octet tag and four-octet big-endian length | See [one-octet tag and four-octet big-endian length](#one-octet-tag-and-four-octet-big-endian-length) | 706–712, with 481 of K7 |

In K7, a lookup that shortens the declared length or stops at the match
returns the earlier occurrence instead of a rejection.

Cases with the same configuration and octets, but different queried tags, list
each other in `informative.related`.

### Repeated tags

| Case serial | Occurrences of the queried tag | `first` | `last` | `any` |
| --- | --- | --- | --- | --- |
| 456 | Two, separated by another tag | `ab` | `cd` | `ab` or `cd` |
| 457 | One, between two occurrences of another tag | `ee` | `ee` | `ee` |
| 458 | Two, adjacent | `ab` | `cd` | `ab` or `cd` |
| 459 | Three, with descending values of different lengths | `cc0102` | `aa` | `cc0102`, `bb01`, or `aa` |
| 460 | Two, neither at an end of the sequence | `ab` | `cd` | `ab` or `cd` |
| 461 | Two, the first with an empty value | (empty) | `ab` | (empty) or `ab` |
| 462 | Two, the last with an empty value | `ab` | (empty) | `ab` or (empty) |
| 463 | Two with equal values | `ab` | `ab` | `ab` |
| 464 | Three; the first and last have equal values | `ab` | `ab` | `ab` or `cd` |
| 465 | Two of an 8L tag above 2^63 | `aa01` | `bb` | `aa01` or `bb` |
| 466 | Two, at the ends of 257 elements | `aa` | `bb` | `aa` or `bb` |

In the eight cases 456, 458 to 462, 465, and 466, `first` and `last` have
different results, so these cases show which end was selected. Cases 457, 463,
and 464 do not. Cases 492 and 493 of K8, and 706 to 709 of K9, also show it.

### Incomplete input

| Position of the incomplete element | Ends in tag | Ends in length | Ends in value |
| --- | ---: | ---: | ---: |
| First element, with the queried tag or a part of it | 467 | 471 | 475 |
| After an occurrence, with another tag | 468 | 472 | 476 |
| After another tag; the queried tag does not occur | 469 | 473 | 477 |
| After an occurrence, repeating the queried tag or a part of it | 470 | 474 | 478 |

### Four-octet little-endian fields

An implementation can have fields that are fixed to one layout. The pair
4L / 4L is not a representative pair, so K8 repeats the basic conditions with
it:

| Condition | Case serials |
| --- | --- |
| A present tag among tags with the octets reversed, the highest bit changed, and the lowest bit changed | 488 |
| An empty value, in a middle element | 489 |
| An absent tag that is the byte-reversed form of an element tag | 490 |
| The empty sequence | 491 |
| Two occurrences with the values `ab` and `cd`, separated by another tag | 492 |
| Three occurrences with the values `cc0102`, `bb01`, and `aa` | 493 |
| Ends in the tag: in the first element, and after an occurrence | 494, 495 |
| Ends in the length: in the first element, and after an occurrence | 496, 497 |
| Ends in the value: in the first element, and after an occurrence | 498, 499 |

### One-octet tag and four-octet big-endian length

The pair 1 / 4B is not a representative pair either. K9 shows which occurrence
of a repeated tag an implementation with this fixed layout selects:

| Case serial | Condition | `first` | `last` | `any` |
| --- | --- | --- | --- | --- |
| 706 | Two occurrences, adjacent | `ab` | `cd` | `ab` or `cd` |
| 707 | Two occurrences, separated by another tag | `ab` | `cd` | `ab` or `cd` |
| 708 | Two occurrences, the first with an empty value | (empty) | `ab` | (empty) or `ab` |
| 709 | Two occurrences, the last with an empty value | `ab` | (empty) | `ab` or (empty) |
| 710 | An absent tag, with the octets of case 708 | Absent | Absent | Absent |
| 711 | Three occurrences; the first and last have equal values | `ab` | `ab` | `ab` or `cd` |
| 712 | Ends in the length, after an occurrence | Rejected | Rejected | Rejected |
| 481 | Ends in the value, after an occurrence | Rejected | Rejected | Rejected |

Case 481 belongs to K7 and is reused here. A one-octet tag cannot be
incomplete, so no input ends in the tag.

A selected empty value is `[""]` and an absent tag is `[]`. Cases 708 and 709
fail if the selected empty value is reported as absent, and case 710 fails if
the absent tag is reported as an empty value.

Case 711 does not show which end was selected, or that all three occurrences
were retained. An implementation that keeps only one element with the value
`ab` passes all three views. Observing every occurrence needs a request that
edition 2 does not have; #71 proposes one.

## Exclusions

| Not covered | Reason |
| --- | --- |
| All 225 interpretations, or every behavior in each configuration | The fields are independent. K3 uses every tag and every length interpretation once with a lookup |
| Both spellings of a one-octet field | They describe the same field. The edition 1 cases compare them |
| Repeated tags and incomplete input for every width and byte order | Selection and rejection do not depend on how the queried tag is read, which K3 tests at every width |
| Boundary tags at widths 2, 3, 5, 6, and 7 | Widths 1, 4, and 8 include the limits of 32-bit and 64-bit integers. K3 tests the highest and lowest bit at every width |
| Every cut position and every length boundary | The strict decode cases have them, and both editions reject the same octets. K6 and K7 test what lookup adds: an earlier match or an absent tag |
| Values longer than 258 octets, and sequences longer than 257 elements | They would mostly test implementation limits |
| Every pair of a tag and a length interpretation | The fields are independent, so K3 pairs them once. An implementation with fixed fields can therefore have no applicable check. K8 and K9 add two such pairs, 4L / 4L and 1 / 4B |
| Boundary tags, opaque values, long sequences, and large declared lengths with 4L / 4L | K8 has only the conditions that show a basic lookup. K2, K4, K5, and K7 test the others in other configurations, so an implementation fixed to 4L / 4L gets no check of them |
| Similar, boundary, and opaque tags and values, the empty sequence, long sequences, and an incomplete first element with 1 / 4B | K9 has only the conditions that show the selection among repeated tags, and rejection after a match. The other targets test the rest in other configurations |
| A queried tag of another width | The case document would be invalid. It is not a lookup result |
| All occurrences, counts, positions, and lookup that stops at a match | [Edition 2 does not define them](../fixed/keyed-lookup.md#not-part-of-these-requests) |

## What the cases cannot show

The contract defines what a lookup [can show](../fixed/keyed-lookup.md#observability).
For these cases, this means:

- **Loss of occurrences.** No check shows whether an implementation kept,
  discarded, or overwrote the occurrences that it did not return. This is
  unknown, neither a pass nor a failure.
- **Number of occurrences.** No check observes it. A pass of case 463 looks
  the same for an implementation that kept one of the two equal elements.
- **Middle occurrences.** In cases 459, 464, 493, and 711, `any` permits the middle
  value, but no view requires it. An implementation can lose it and pass.
- **Order.** `first` and `last` show only that the selected occurrence comes
  first or last among those with the same tag, and only where the values
  differ. The order of different tags is never observed.
- **Selection with `any`.** Every occurrence is correct, so a pass does not
  show which one the implementation prefers.

Passing all 96 cases for a view establishes conformance with those checks
only. It [never establishes](../fixed/keyed-lookup.md#lookup-conformance-and-decode-conformance)
strict sequence decoding or full Fixed TLV conformance.
[Reporting lookup and decode separately](keyed-lookup-compatibility.md#reporting-lookup-and-decode-separately)
describes how a consumer presents such a result.

## Review

The review of #58 covered its 77 cases, the review of #63 the 12 cases of K8,
and the review of #74 the 7 cases of K9, with the same method. The results
below are for all 96 cases. No library output was used to write or check an
expectation.

| Area | Result |
| --- | --- |
| Expectations | They were written for each case from the contract. A separately written decoder and lookup, which read only the case files, derived the same result for all 288 checks |
| Alternatives | `one_of` occurs in 16 cases, only for `any`, with one result for each distinct value in order of first occurrence |
| Rationales | Each rationale names exactly the clauses that the case cites |
| Fault detection | Lookups with one deliberate error each, listed below, fail at least one check. Within K9 alone, the wrong end fails cases 706 to 709, an empty value reported as absent fails 708 and 709, and stopping at a match fails 712 |
| Identities | Serials 1 to 712 are contiguous and equal the registry high-water mark. No two cases have the same subject, and all definition digests are distinct |
| Digests | A separate implementation of the [definition digest](test-case-contract.md#definition-digest) agrees with `scripts/integrity.py` for all 712 cases |
| History | The 705 earlier cases, the schemas, and the Fixed contracts are unchanged. The lifecycle log has no events. In the registry, only the high-water mark changed |
| Inputs | All inputs are synthetic and were written for the Corpus from the contract. None comes from a finding about an implementation. The configurations of K8 and K9 were chosen for the need of a consumer, but their inputs and expectations were not |

The deliberate errors were: the wrong end for `first` and `last`; selection by
greatest or longest value; an empty value reported as absent; stopping at a
match; ignoring an incomplete end; reversing the queried tag; comparing only
the low 8, 16, or 32 bits of tags, all but the top bit, or tags as binary64
numbers; keeping only the low 8, 16, or 32 bits or all but the top bit of an
eight-octet length; treating a zero element as an end; padding an incomplete
length; and reading at most 256 elements. These lookups are not an oracle and
are not part of the repository.

The oracle records are `self-reviewed`, because their only reviewer is the
author of the cases. The review checked the definitions. It is not execution
evidence.

[pinned corpus revision]: https://github.com/OpenTLV/opentlv-corpus/tree/ce52c807c41fd7b0b9d6ad01575b60ae6d67d034
[pinned contract]: https://github.com/OpenTLV/opentlv-corpus/blob/ce52c807c41fd7b0b9d6ad01575b60ae6d67d034/fixed/keyed-lookup.md
[Quality]: https://github.com/OpenTLV/opentlv-corpus/actions/runs/52309921098
[Workflow analyzers]: https://github.com/OpenTLV/opentlv-corpus/actions/runs/52309921147
