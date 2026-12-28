<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Round-trip coverage

This document describes the conformance cases for
[Fixed TLV edition 4](../fixed/round-trip.md), round trips in both directions
(#81): what they cover, what they leave out and why, and how they were
reviewed. The [strict decode](fixed-coverage.md) cases of edition 1, the
[keyed lookup](keyed-lookup-coverage.md) cases of edition 2, and the
[strict encoding](strict-encoding-coverage.md) cases of edition 3 are counted
separately.

## Dataset

Cases `fixed.flat.000582` to `fixed.flat.000705` are the edition 4 cases. All
serials below belong to `fixed.flat`. There are 62 subjects, and each one is
a case in both directions:

| Direction | Request | Case serials | Cases and checks |
| --- | --- | --- | ---: |
| Decode→encode | `decode-encode`, `strict`, `sequence` | 582–643 | 62 |
| Encode→decode | `encode-decode`, `strict`, `sequence` | 644–705 | 62 |

Each case has one check, `<case ID>/decode-encode` or
`<case ID>/encode-decode`, which expects the input as the result. The
encode→decode case of a subject has the serial of its decode→encode case
plus 62.

With them, the collection has 705 active conformance cases with 883 checks:
410 decode, 267 lookup, 82 encode, and 62 in each round-trip direction. The
longest value has 258 octets, and the longest wire input has 771.

The cases cite 18 of the 19 clauses of edition 4. The other one,
`round-trip.failure`, defines a rejection, which no case can expect.

No revision is pinned here. #82 reviews the dataset independently and records
its pin.

### Standalone counterparts

The subjects are the 62 accepted sequences of the strict encoding cases 500 to
561, in the same order. Each case names in `related` the encode case with the
same configuration, sequence, and octets, and the same subject in the other
direction. For 54 subjects it also names the edition 1 decode case with the
same octets. The other 8 subjects, 584, 616 to 620, 625, and 626 and their
opposite directions, have no such decode case.

A failed round trip can therefore be compared with the standalone checks of
the same data. The counterparts are separate cases with separate results.
[Neither replaces the other](../fixed/round-trip.md#relation-to-standalone-checks).

## Targets

A configuration is written as tag / length, where B is big-endian, L is
little-endian, and `1` is a one-octet field. *w* is the width of a field in
octets.

| Target | Conditions, met in both directions | Decode→encode | Encode→decode |
| --- | --- | --- | --- |
| T1 Empty sequence | 1 / 1 and 8B / 8B | 582, 583 | 644, 645 |
| T2 Field pairs | For each of the 15 [representative pairs](fixed-coverage-targets.md#selection-rules), in the order of that table: the same tag twice in a row and once more after another tag, each time with a different value; a tag lower than the one before it; and an empty value before the last element | 584–598 | 646–660 |
| T3 Opposite byte orders | 2B / 2L and 2L / 2B | 599, 600 | 661, 662 |
| T4 Boundary tags | For each of the 15 tag interpretations: the tags 0, 2^(8*w* − 1) − 1, 2^(8*w* − 1), and 2^(8*w*) − 1 | 601–615 | 663–677 |
| T5 Order and occurrences | See [order and occurrences](#order-and-occurrences) | 616–623 | 678–685 |
| T6 Opaque values | A value with every octet, a value that resembles an element, and values with leading and trailing zero octets | 624–626 | 686–688 |
| T7 Lengths | 127, 128, and 255 at width 1; 258 for each of the 14 multi-octet length interpretations | 627–629, 630–643 | 689–691, 692–705 |

The greatest tag of each width and the length 255 at width 1 are the greatest
values that these fields can hold. Lengths of 0 to 3 at width 1 occur in T2,
T5, and T6.

### Order and occurrences

These cases use 1 / 1, except 623 and 685, which use 2B / 1:

| Decode→encode | Encode→decode | Sequence |
| --- | --- | --- |
| 616 | 678 | A repeated tag with different values, separated by another tag |
| 617 | 679 | Two equal elements in a row, then the same tag with an empty value |
| 618 | 680 | Two equal elements, separated by another tag |
| 619 | 681 | Three distinct tags in descending order |
| 620 | 682 | Three zero tags with empty values |
| 621 | 683 | Empty values in the first and last element |
| 622 | 684 | A zero tag with an empty value between other elements |
| 623 | 685 | 257 elements |

## Exclusions

| Not covered | Reason |
| --- | --- |
| Truncated octets, and tags or lengths that do not fit | They are outside the [input domains](../fixed/round-trip.md#input-domains). The cases of editions 1 and 3 test their rejection |
| All 225 interpretations, or every behavior in each configuration | The fields are independent. T2 uses every tag and every length interpretation once, with all four byte-order pairs among the multi-octet fields |
| Both spellings of a one-octet field | They describe the same field. The edition 1 cases compare them |
| Lengths above 258, including the greatest length at width 2 or more | At width 2 it is 65535 octets, far beyond the 1,024-octet limit of the [selection rules](fixed-coverage-targets.md#selection-rules), and would often test implementation limits. The higher octets of a wide length field are always zero in these cases |
| Sequences longer than 257 elements | The format has no element limit, so any larger size is arbitrary |
| Every combination of targets in one sequence | The number of combinations is unbounded |
| Different configurations for the steps, normalized equality, changed elements, and guaranteed valid input | [Edition 4 does not define them](../fixed/round-trip.md#not-part-of-the-round-trip-edition) |

## What the cases cannot show

- **Errors that cancel out.** If both steps share an error, a round trip can
  pass. Two steps that both exchange the tag byte order, or both reverse the
  sequence, pass all 124 checks. Two steps that both exchange the length byte
  order pass all 62 encode→decode checks and fail 31 decode→encode checks.
  Only the standalone checks show the first two errors.
- **The faulty step.** A wrong result does not say which step caused it.
- **Use of the intermediate result.** An adapter that returns its input
  passes every check. [Review of the adapter](../fixed/round-trip.md#the-intermediate-result)
  has to exclude this.
- **Fixed layouts.** An implementation that supports only one configuration
  gets few checks, or none if no case uses it.
- **Other operations.** A pass is no evidence of a correct decode, lookup, or
  encode, or of the other direction.

## Review

No library output was used to write or check an expectation.

| Area | Result |
| --- | --- |
| Expectations | Each sequence was written from the targets, and its octets follow from the format rules. The expected result is the input, as `decode-encode.result` and `encode-decode.result` require |
| Input domain | A separately written strict decoder accepts all 62 wire inputs, and a separately written strict encoder accepts all 62 sequences |
| Recalculation | The two together, the second on the actual result of the first, derived the expected result of all 124 checks from the case files |
| Counterparts | Every input equals the octets or the sequence of its encode case, and of its decode case where one exists, under the same configuration |
| Rationales | Each rationale names exactly the clauses that the case cites |
| Fault detection | 86 controls with one deliberate error in one step, described below, each fail at least one check in both directions |
| Identities | Serials 1 to 705 are contiguous and equal the registry high-water mark. All definition digests are distinct |
| History | The 581 earlier cases, the schemas, and the Fixed contracts are unchanged. The lifecycle log has no events: a new case is active without one. In the registry, only the high-water mark changed |
| Inputs | All inputs are synthetic and were written for the Corpus. None comes from a finding about an implementation |

Of the 86 controls, 42 errors were put once in the decode step and once in the
encode step, and two only in the encode step:

- **Loss.** Dropping the first or last element or empty values; keeping only
  the first or last occurrence of a tag; overwriting one occurrence with
  another, or giving all of them the first or last value; merging equal tags
  or equal elements; joining the values of adjacent equal tags; stopping at a
  zero element; and keeping at most 256 elements.
- **Reordering.** Grouping equal tags, exchanging the occurrences of a tag,
  sorting by tag or by tag and value, reversing the sequence, and exchanging
  the first two elements.
- **Changed tags and values.** Keeping the low 16 or 32 bits of a tag, or
  handling it as a binary64 number; removing leading or trailing zero octets;
  ending a value at a zero octet; keeping 7 bits of each octet; and cutting
  values at 127, 255, or 256 octets.
- **Refusal.** Rejecting repeated tags, descending tags, empty values, or the
  empty sequence.
- **Field layout.** Exchanging or fixing the byte order of either field, using
  the tag byte order for the length, and exchanging the fields.
- **Encoder only.** Counting the header or one more octet in the length.

These controls are not an oracle and are not part of the repository.

The oracle records are `self-reviewed`, because their only reviewer is the
author of the cases. The review checked the definitions. It is not execution
evidence.
