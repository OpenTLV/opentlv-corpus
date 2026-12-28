<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Valid-input lookup coverage

This document describes the conformance cases for
[Fixed TLV edition 5](../fixed/valid-input-lookup.md), keyed lookup on
guaranteed valid input (#90): what they cover, what they leave out and why,
and how they were reviewed. The [strict lookup](keyed-lookup-coverage.md)
cases of edition 2 are counted separately, even where the subjects are the
same.

## Dataset

Cases `fixed.flat.000713` to `fixed.flat.000780` are the edition 5 cases. All
serials below belong to `fixed.flat`. Each case has one configuration, input,
and queried tag, and three checks: `lookup-first`, `lookup-last`, and
`lookup-any`.

| Expected result | Cases | Checks |
| --- | ---: | ---: |
| The tag occurs once | 38 | 114 |
| The tag occurs several times | 17 | 51 |
| The tag is absent | 13 | 39 |
| Total | 68 | 204 |

Every case has all three views, so an implementation with one view gets 68
checks. No case expects a rejection. The largest input has 773 octets.

With them, the collection has 780 active conformance cases with 1108 checks:
410 decode, 288 strict lookup, 82 encode, 62 in each round-trip direction, and
204 valid-input lookup.

The cases cite 19 of the 20 clauses of edition 5. The other one,
`lookup.subject`, defines what a subject is and has no result of its own.

No revision is pinned here. #91 reviews the dataset and records its pin.

### Selection of the subjects

The source is the 96 edition 2 lookup cases, including those of #74. Each input
was read from its first to its last octet under its configuration, without
regard to the queried tag or the expected result. The 68 complete inputs were
taken, with their queried tags and in the same order. The 28 others end inside
an element, are outside the domain of this edition, and remain strict cases
only: 467 to 487, 494 to 499, and 712.

| Edition 2 cases | Edition 5 cases | Difference of the serials |
| --- | --- | ---: |
| 411–466 | 713–768 | 302 |
| 488–493 | 769–774 | 281 |
| 706–711 | 775–780 | 69 |

Each case names its edition 2 counterpart first in `informative.related`,
followed by the edition 5 cases with the same configuration and octets. The
counterparts are separate cases with separate results.
[Neither replaces the other](../fixed/valid-input-lookup.md#evidence-and-reporting).

## Targets

A configuration is written as tag / length, where B is big-endian, L is
little-endian, and `1` is a one-octet field. *w* is the width of a field in
octets.

| Target | Conditions | Case serials |
| --- | --- | --- |
| G1 Presence | The first, a middle, and the last element of one sequence; an absent tag in the same sequence; the empty sequence with the narrowest and widest fields; a single element with an empty value | 713–719 |
| G2 Only element tags match | The queried tag occurs only as a length and value octet, or only in an element-like value; an element follows a long element-like value, or a zero tag with an empty value; the selected value contains every octet | 720–724 |
| G3 Queried tag | For each of the 15 [representative pairs](fixed-coverage-targets.md#selection-rules), the queried tag stands among similar tags; an absent tag is the byte-reversed form of a 2B or 2L tag, or shares its low 32 bits with an 8B tag | 725–742 |
| G4 Boundary tags | The tags 0, 2^(8*w* − 1) − 1, 2^(8*w* − 1), and 2^(8*w*) − 1 at widths 1, 4, and 8; an absent zero tag; an absent tag of all ones; the tag 2^53 + 1 beside 2^53 | 743–757 |
| G5 Repeated tags | See [repeated tags](#repeated-tags) | 758–768 |
| G6 Four-octet little-endian fields, 4L / 4L | A present tag among similar tags, an empty value, an absent byte-reversed tag, the empty sequence, and two and three occurrences | 769–774 |
| G7 One-octet tag and four-octet big-endian length, 1 / 4B | Repeated tags, and an absent tag beside a repeated one with an empty value | 775–780 |

The cases use 23 configurations, with all 15 tag and all 15 length
interpretations.

### Absent tags and empty values

| Condition | Case serials |
| --- | --- |
| The tag is absent, `selected` is `[]` | 716–718, 720, 721, 740–742, 755, 756, 771, 772, 779 |
| Of these, the input is empty | 717, 718, 772 |
| An empty value is selected by at least one view, `selected` is `[""]` | 714, 719, 763, 764, 770, 777, 778 |

Cases 714 and 716, 770 and 771, and 777 and 779 have the same octets. One case
of each pair expects an empty value and the other an absent tag.

### Repeated tags

| Case serials | Occurrences of the queried tag | `first` | `last` | `any` |
| --- | --- | --- | --- | --- |
| 758, 773, 776 | Two, separated by another tag | `ab` | `cd` | `ab` or `cd` |
| 759 | One, between two occurrences of another tag | `ee` | `ee` | `ee` |
| 760, 775 | Two, adjacent | `ab` | `cd` | `ab` or `cd` |
| 761, 774 | Three, with descending values of different lengths | `cc0102` | `aa` | `cc0102`, `bb01`, or `aa` |
| 762 | Two, neither at an end of the sequence | `ab` | `cd` | `ab` or `cd` |
| 763, 777 | Two, the first with an empty value | (empty) | `ab` | (empty) or `ab` |
| 764, 778 | Two, the last with an empty value | `ab` | (empty) | `ab` or (empty) |
| 765 | Two with equal values | `ab` | `ab` | `ab` |
| 766, 780 | Three; the first and last have equal values | `ab` | `ab` | `ab` or `cd` |
| 767 | Two of an 8L tag above 2^63 | `aa01` | `bb` | `aa01` or `bb` |
| 768 | Two, at the ends of 257 elements | `aa` | `bb` | `aa` or `bb` |

In 14 cases, `first` and `last` have different results, so these cases show
which end was selected: 758, 760 to 764, 767, 768, and 773 to 778. Cases 765,
766, and 780 repeat the queried tag but do not show it.

## Exclusions

| Not covered | Reason |
| --- | --- |
| Incomplete input, also after a match | It is outside the [guarantee](../fixed/valid-input-lookup.md#the-guarantee). The strict cases of editions 1 and 2 test its rejection |
| Subjects that edition 2 does not have | The selection rules are the same in both editions, so the [reasons there](keyed-lookup-coverage.md#exclusions) for leaving out complete inputs also apply here |
| Declared lengths above 258 | A complete input needs as many value octets as the length declares. Large lengths would mostly test implementation limits |

## What the cases cannot show

- **Malformed input.** No check shows whether the implementation rejects it,
  handles it safely, or examined the input after the match.
- **High octets of a wide length.** They are zero in every case. A lookup that
  reads only the low 16 or 32 bits of a longer length field passes all 204
  checks. The strict cases 481 to 483 expose such errors, but only apply to an
  implementation that supports strict lookup.
- **Absence alone.** A lookup that always reports the tag as absent passes the
  39 checks of absent tags. They count as evidence only beside the checks of
  present tags.
- **Selection with `any`.** Every occurrence is correct, so a pass does not
  show which one the implementation prefers.
- **Loss, number, and order.** As for
  [edition 2](keyed-lookup-coverage.md#what-the-cases-cannot-show), no check
  shows whether the other occurrences were kept, how many there are, or the
  order of different tags.
- **Fixed layouts.** An implementation that supports only one configuration
  gets few checks, or none if no case uses it.

Passing all 68 cases for a view establishes conformance with those checks
only. It never establishes strict lookup, sequence decoding, or full Fixed TLV
conformance.

## Review

No library output was used to write or check an expectation.

| Area | Result |
| --- | --- |
| Guarantee | Each rationale lists the elements with their offsets up to the end of the input. The integrity check and a separately written decoder confirm that all 68 inputs are complete |
| Expectations | They were derived for each view from the list of elements, without reading the expectations of edition 2. A second, separately written decoder and lookup derived the same result for all 204 checks from the case files |
| Counterparts | The 68 cases correspond one to one to the accepted edition 2 cases. Afterwards, the expectations of each pair were compared, and all are equal, as the [contract](../fixed/valid-input-lookup.md#result) requires |
| Alternatives | `one_of` occurs in 16 cases, only for `any`, with one result for each distinct value in order of first occurrence |
| Rationales | Each rationale names exactly the clauses that the case cites |
| Incomplete input | The inputs have 3,444 proper prefixes. The integrity check reports exactly the 2,941 that end inside an element, of which 1,296 have a complete occurrence of the queried tag before the end |
| Fault detection | 36 of 38 lookups with one deliberate error, listed below, fail at least one check. The other two are the length errors in [what the cases cannot show](#what-the-cases-cannot-show) |
| Identities | Serials 1 to 780 are contiguous and equal the registry high-water mark. All definition digests are distinct, and a separate implementation of the digest agrees with `scripts/integrity.py` |
| History | The 712 earlier cases, the schemas, and the Fixed contracts are unchanged. The lifecycle log has no events. In the registry, only the high-water mark changed |
| Inputs | All inputs are synthetic and were written for the Corpus. None comes from a finding about an implementation |

The deliberate errors that fail were:

- **Selection.** Always the first, the last, or a middle occurrence; the
  greatest, least, or longest value; and the joined values of all occurrences.
  Except for the joined values, these errors fail only `first` or `last`,
  because `any` permits every occurrence.
- **Absence and empty values.** An empty value reported as absent, an absent
  tag reported as an empty value, elements with empty values skipped, and
  every tag reported as absent.
- **Refusal.** Rejecting absent tags, repeated tags, empty values, the empty
  input, or every input.
- **Field layout.** Reversing the queried tag, and a fixed byte order for
  either field.
- **Changed tags, lengths, and values.** Comparing only the low 8, 16, or 32
  bits of tags, all but the highest or lowest bit, or tags as binary64
  numbers; keeping the low 8 bits of a length; and cutting a value at a zero
  octet or after 255 octets.
- **Reading.** Treating a zero element as an end; losing the first or last
  element, or all but the first; reading at most 256 elements; and searching
  the raw octets for the tag.

These lookups are not an oracle and are not part of the repository.

The oracle records are `self-reviewed`, because their only reviewer is the
author of the cases. The review checked the definitions. It is not execution
evidence.
