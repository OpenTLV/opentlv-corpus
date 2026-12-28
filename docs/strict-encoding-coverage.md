<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Strict encoding coverage

This document describes the conformance cases for
[Fixed TLV edition 3](../fixed/strict-encoding.md), strict sequence encoding
(#68): what they cover, what they leave out and why, and how they were
reviewed. [Fixed TLV coverage](fixed-coverage.md) describes the strict decode
cases of edition 1, and [keyed lookup coverage](keyed-lookup-coverage.md) the
lookup cases of edition 2. The three are counted separately.

## Dataset

Cases `fixed.flat.000500` to `fixed.flat.000581` are the edition 3 cases. All
serials below belong to `fixed.flat`. Each case has one configuration, one
sequence, and one check named `<case ID>/encode`, which requests `encode`,
`strict`, `sequence`.

| Expected result | Cases and checks |
| --- | ---: |
| Accept, with the exact octets | 62 |
| Reject, `unrepresentable.tag` | 14 |
| Reject, `unrepresentable.length` | 6 |
| Total | 82 |

With them, the collection has 581 active conformance cases with 759 checks:
410 decode checks, 267 lookup checks, and 82 encode checks. All 19 clauses of
edition 3 are cited. The longest value has 258 octets, and the longest
expected encoding has 771.

No revision is pinned here. #69 reviews the dataset independently and records
its pin.

## Targets

A configuration is written as tag / length, where B is big-endian, L is
little-endian, and `1` is a one-octet field. *w* is the width of a field in
octets.

| Target | Conditions | Case serials |
| --- | --- | --- |
| E1 Empty sequence | 1 / 1 and 8B / 8B | 500, 501 |
| E2 Field pairs | For each of the 15 [representative pairs](fixed-coverage-targets.md#selection-rules), in the order of that table: the same tag twice in a row, the same tag separated by another, a tag lower than the one before it, and an empty value before the last element | 502–516 |
| E3 Opposite byte orders | 2B / 2L and 2L / 2B | 517, 518 |
| E4 Boundary tags | For each of the 15 tag interpretations: the tags 0, 2^(8*w* − 1) − 1, 2^(8*w* − 1), and 2^(8*w*) − 1 | 519–533 |
| E5 Order and occurrences | See [order and occurrences](#order-and-occurrences) | 534–541 |
| E6 Opaque values | A value with every octet, a value that resembles an element, and values with leading and trailing zero octets | 542–544 |
| E7 Accepted lengths | 127, 128, and 255 at width 1; 258 for each of the 14 multi-octet length interpretations | 545–547, 548–561 |
| E8 Tag overflow | The tag 2^(8*w*) at each width from 1 to 8; the tag 2^32 + 1 at width 1 | 562–569, 570 |
| E9 Length overflow | 256 and 257 octets with 1 / 1; 256 octets with 4L / 1 | 571, 572, 573 |
| E10 Position and precedence | See [position and precedence](#position-and-precedence) | 574–581 |

Lengths of 0 to 3 at width 1 occur in E2, E5, and E6.

### Representability boundaries

| Field | Greatest accepted | Smallest rejected |
| --- | --- | --- |
| Tag, each width | 2^(8*w*) − 1, in 519–533 | 2^(8*w*), in 562–569 |
| Length, width 1 | 255 octets, in 547 | 256 octets, in 571 |

The value of case 571 is the value of case 547 with one more octet. Both use
the same tag and configuration, so only the length differs. Case 542 encodes
256 octets with a two-octet length field, which can state them.

### Order and occurrences

These cases use 1 / 1, except 541, which uses 2B / 1:

| Case serial | Sequence |
| --- | --- |
| 534 | A repeated tag with different values, separated by another tag |
| 535 | Two equal elements in a row, then the same tag with an empty value |
| 536 | Two equal elements, separated by another tag |
| 537 | Three distinct tags in descending order |
| 538 | Three zero tags with empty values |
| 539 | Empty values in the first and last element |
| 540 | A zero tag with an empty value between other elements |
| 541 | 257 elements |

### Position and precedence

These cases use 1 / 1:

| Case serial | Elements, in order | Expected reason |
| --- | --- | --- |
| 574 | Fits; tag overflow | `unrepresentable.tag` |
| 575 | Fits; tag overflow; fits | `unrepresentable.tag` |
| 576 | Tag overflow; fits | `unrepresentable.tag` |
| 577 | Fits; length overflow | `unrepresentable.length` |
| 578 | Length overflow; fits | `unrepresentable.length` |
| 579 | Tag and length overflow in one element | `unrepresentable.tag` |
| 580 | Length overflow; tag overflow | `unrepresentable.length` |
| 581 | Tag overflow; length overflow | `unrepresentable.tag` |

An encoder that reports the elements before the rejected one as a success
fails cases 574, 575, and 577. In cases 579 to 581, any rejection passes, and
the reason match is reported separately.

## Exclusions

| Not covered | Reason |
| --- | --- |
| All 225 interpretations, or every behavior in each configuration | The fields are independent. E2 uses every tag and every length interpretation once, with all four byte-order pairs among the multi-octet fields |
| Both spellings of a one-octet field | They describe the same field. The edition 1 cases compare them |
| Tag overflow in both byte orders of a width | The boundary depends only on the width. E8 alternates the orders |
| Length overflow at width 2 or more | At width 2 it needs a value of 65536 octets, far beyond the 1,024-octet limit of the [selection rules](fixed-coverage-targets.md#selection-rules), and would often test implementation limits. At width 3 or more it exceeds the file size limit of this repository |
| Accepted lengths above 258 | For the same reason. The higher octets of a wide length field are always zero in these cases |
| Sequences longer than 257 elements | The format has no element limit, so any larger size is arbitrary |
| Precedence, and positions of an overflow, with wider fields | The rule names elements and fields, not widths |
| Every combination of targets in one sequence | The number of combinations is unbounded |
| Invalid documents, such as a tag with a wrong number of digits | They are not executable. The [schema fixtures](../tests/README.md#schema-fixtures) test them |
| Single elements, lenient encoding, guaranteed valid input, and round trips | [Edition 3 does not define them](../fixed/strict-encoding.md#not-part-of-edition-3) |

## What the cases cannot show

- **Length overflow in wide fields.** An encoder that wraps or truncates a
  length at 65536 octets or more passes every case. An encoder whose length
  field is fixed to two or more octets gets no check of length overflow.
- **High length octets.** No case shows that an encoder writes a length above
  258 correctly.
- **Fixed layouts.** An encoder that supports only one configuration gets few
  checks, or none if no case uses it.
- **Tags outside a native type.** An adapter reports an
  [implementation limit](../fixed/strict-encoding.md#invalid-documents-rejections-and-other-results)
  as unsupported. The rejection of such a tag is then untested, neither a
  pass nor a failure.
- **Other operations.** Passing all 82 checks establishes conformance with
  these encode checks only. It says nothing about decoding, lookup, or round
  trips, and results of those operations do not count here.

## Review

No library output was used to write or check an expectation.

| Area | Result |
| --- | --- |
| Expectations | The octets of 54 accepted cases are the input of a reviewed decode case of edition 1 with the same configuration, listed in `related`. Its expected elements are the sequence to encode. The octets of the other 8, cases 502, 534 to 538, 543, and 544, were written by hand from the contract. Each rejection was assigned from `encode.reject` |
| Recalculation | A separately written encoder, which read only the case files, derived the same result for all 82 checks. A strict decode of the 62 expected encodings gave the original sequences |
| Rationales | Each rationale names exactly the clauses that the case cites |
| Fault detection | Encoders with one deliberate error each, listed below, fail at least one check |
| Identities | Serials 1 to 581 are contiguous and equal the registry high-water mark. No two cases have the same subject, and all definition digests are distinct |
| Digests | A separate implementation of the [definition digest](test-case-contract.md#definition-digest) agrees with `scripts/integrity.py` for all 581 cases |
| History | The 499 earlier cases, the schemas, and the Fixed contracts are unchanged. The lifecycle log has no events: a new case is active without one. In the registry, only the high-water mark changed |
| Inputs | All inputs are synthetic and were written for the Corpus. None comes from a finding about an implementation |

The deliberate errors were: keeping only the first or last occurrence of a
tag; merging equal elements, adjacent or not; sorting by tag; reversing the
sequence; dropping empty values or the last element; stopping at a zero
element; writing at most 256 elements; exchanging the byte orders or widths of
the fields; using one byte order for both fields; counting the header or one
more octet in the length; keeping only the low 7 or 8 bits of a length, or the
low 16 or 32 bits of a tag; handling tags as binary64 numbers; removing
trailing zero octets or ending a value at one; wrapping, saturating, or
widening a field that overflows; skipping an element that does not fit; and
partial success. These encoders are not an oracle and are not part of the
repository.

The oracle records are `self-reviewed`, because their only reviewer is the
author of the cases. The review checked the definitions. It is not execution
evidence.
