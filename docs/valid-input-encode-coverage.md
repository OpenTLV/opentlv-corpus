<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Valid-input encode coverage

This document describes the conformance cases for
[Fixed TLV edition 8](../fixed/valid-input-sequence.md#encode), encoding of a
complete sequence on guaranteed valid input (#107, #108): what they cover, what
they leave out and why, and how they were reviewed. The
[strict encoding cases](strict-encoding-coverage.md) of edition 3 and the
[valid-input decode cases](valid-input-decode-coverage.md) of edition 7 are
counted separately, even where the subjects are the same.

**Status.** This record describes its pinned revision, which has the numbered layout.
Edition numbers, numbered identities, and definition digests below are those of the
pin. The [table of requests](../fixed/README.md#identity-and-requests) shows what each
edition is called now, and the [migration guide](migration-0.3.0.md) how to find the
current digests. The cases, their IDs, and their expected results did not change.

## Dataset

The [pinned corpus revision] is `6dccbb95709867b7ebf05c74eca0a69431eb11f1`,
the merge of #111. It fixes the cases of both editions and the contract that they
test:

| Member | Value at the pin |
| --- | --- |
| Normative edition | `urn:opentlv:corpus:standard:fixed:8`, rule set `flat` |
| Contract | [`fixed/valid-input-sequence.md`][pinned contract] |
| Payload schema | `urn:opentlv:corpus:schema:fixed:8` |
| Valid-input encode cases | 127 active cases with 127 checks, `fixed.flat.001047` to `fixed.flat.001173` |
| All conformance cases | 1173 active cases with 1596 checks: 410 strict and 122 valid-input decode, 82 strict and 127 valid-input encode, 288 strict and 204 valid-input lookup of one occurrence, 239 all-occurrences lookup, and 124 round-trip |
| Digest of the reviewed definitions | `sha256:149278180fcb802eb94c1027f393fad4a5d506727420f326b838ec9c257dd482` |

[Quality] and [Workflow analyzers] passed on GitHub at this revision. A
statement about results names this edition, the request, and the Corpus revision
that was run.
[Valid-input sequence compatibility](valid-input-sequence-compatibility.md)
describes how consumers run the cases and report the results.

All serials below belong to `fixed.flat`. Each case has one configuration, one
sequence, and one check, `encode`, that expects an acceptance with the exact
octets. No case expects a rejection.

The last digest is that of the output of this command, which lists the
[definition digest](test-case-contract.md#definition-digest) and the path of
each case in ascending order, one per line with a final LF:

```sh
python scripts/integrity.py digest $(seq -f 'fixed/cases/fixed.flat.%06g.json' 1047 1173) | tr -d '\r' | sha256sum
```

It identifies the reviewed cases in any revision that contains them.

| Property | Cases |
| --- | ---: |
| The empty sequence | 5 |
| One element | 8 |
| Several elements | 114 |
| A tag occurs more than once | 73 |
| The tags are not in ascending order | 68 |
| At least one empty value | 66 |
| The last element has an empty value | 34 |
| At least two elements are equal in tag and value | 44 |
| The greatest tag of the field | 21 |
| The greatest length of the field, always 255 at the width 1 | 4 |

The cases use 57 of the 225 pairs of a tag and a length interpretation, with all
15 interpretations of each field. When both fields have several octets, each of
the four pairs of byte orders occurs in nine layouts. The longest expected
encoding has 772 octets. All 18 clauses of the edition are cited.

`informative.related` names every case that has the same subject in another
request: the strict encodes 500, 501, and 537 for cases 1047, 1048, and 1056,
and the opposite decode of edition 7 for 122 cases. They are separate checks
with separate results.

## Targets

A configuration is written as tag / length, where B is big-endian, L is
little-endian, and `1` is a one-octet field. *w* is the width of a field in
octets. Unless stated otherwise, both fields have one octet.

| Target | Conditions | Case serials |
| --- | --- | --- |
| E1 Size and empty values | The empty sequence for 1 / 1 and 8B / 8B; one element, with a value and with an empty one; two elements; an empty value first, in the middle, last, and in all of three elements | 1047–1055 |
| E2 Order and multiplicity | See [below](#order-and-multiplicity) | 1056–1073 |
| E3 Opaque values and zero tags | A value that resembles an element, an incomplete element, or a zero element; the tag zero with an empty value alone, first, in the middle, last, and twice in a row; values that differ only in leading or trailing zero octets; a value with every octet | 1074–1082 |
| E4 Long sequences | 257 elements with different tags, for 2B / 1, and 257 equal elements | 1083, 1084 |
| E5 Field layouts | See [below](#field-layouts) | 1085–1110 |
| E6 Boundary tags | The tags 0, 2^(8*w* − 1) − 1, 2^(8*w* − 1), and 2^(8*w*) − 1 in one unsorted sequence, with the smallest and the greatest repeated, for each tag interpretation | 1111–1125 |
| E7 Accepted lengths | See [below](#accepted-lengths) | 1126–1149 |
| E8 Fixed layouts | For 4L / 4L, 1 / 4B, and 4B / 4B: the empty sequence, one element with an empty value, three equal elements, zero tags with empty values, and the boundary tags; for the first and the last also a length of 258 | 1150–1166 |
| E9 Similar tags | A tag between two occurrences of another with the same low 16 bits for 4B / 1, or the same low 32 bits for 8B / 1 and 8L / 1; the tag 2^53 between two occurrences of 2^53 + 1 | 1167–1170 |
| E10 Sign bit of a narrower type | The tags 2^16 − 1 and 2^15 for 4L / 1, and 2^32 − 1 and 2^31 for 8B / 1 and 8L / 1 | 1171–1173 |

### Order and multiplicity

An element is written as tag/value.

| Case serials | Condition | Sequence |
| --- | --- | --- |
| 1056 | Descending tags | `30`/`aa`, `20`/`bb`, `10`/`cc` |
| 1057 | Unsorted tags and values | `20`/`cc`, `30`/`aa`, `10`/`bb` |
| 1058 | Unsorted and repeated tags with an empty value | `02`/`bb`, `01`/`aa`, `02`/(empty), `01`/`aa` |
| 1059, 1060 | A repeated tag with descending values, adjacent and separated | `10`/`cd`, `10`/`ab`, and with `20`/`ee` between them |
| 1061, 1062 | Two equal elements, adjacent and separated | `10`/`ab` twice, and with `20`/`ee` between them |
| 1063 | Three equal elements | `10`/`ab` three times |
| 1064 | A distinct middle value | `10`/`ab`, `10`/`cd`, `10`/`ab` |
| 1065 | One tag with three unsorted values | `10`/`bb`, `10`/`cc`, `10`/`aa` |
| 1066, 1067 | A repeated tag with empty values, adjacent and separated | `10`/(empty) twice, and with `20`/(empty) between them |
| 1068, 1069 | An empty value between two others, and the opposite | `10`/`ab`, `10`/(empty), `10`/`cd`, and `10`/(empty), `10`/`ab`, `10`/(empty) |
| 1070 | Two pairs of adjacent equal elements | `10`/`cd` twice, `20`/`ab` twice |
| 1071 | Different tags with equal values | `20`/`ab`, `10`/`ab`, `30`/`ab` |
| 1072 | Three evenly interleaved tags | Nine elements with nine different values |
| 1073 | Values of different lengths | `10`/`cc0102`, `20`/`ee`, `10`/`bb01`, `10`/`aa` |

### Field layouts

Cases 1085 to 1099 use the 15
[representative pairs](fixed-coverage-targets.md#selection-rules). Cases 1100 to
1110 add 2B / 2B, 2L / 2B, 2L / 2L, 4B / 4B, 4B / 4L, 4L / 4B, 4L / 4L, 8B / 8B,
8B / 8L, 8L / 8L, and 1 / 4B, so the widths 2, 4, and 8 have every pair of byte
orders with equal widths.

Each case has one sequence of eight elements, or seven for a one-octet tag. It
has a tag twice in a row and again later, tags with the octets reversed, the
highest bit changed, and the lowest bit changed, two empty values, and two equal
elements that are not adjacent. A one-octet tag has no reversed form. A single
case therefore detects sorted, merged, or dropped elements and a wrong byte order
of either field in that layout.

The boundary tags of E6 use each tag interpretation with another length
interpretation than its representative pair.

### Accepted lengths

| Case serials | Length field | Lengths |
| --- | --- | --- |
| 1126–1128 | 1 | 127, 128, and 255, before another element |
| 1129 | 1 | 255, in the last element |
| 1130–1133 | 2B, 2L | 255 and 256 |
| 1134–1147 | Each multi-octet interpretation | 258, which is `0102` in the two low octets |
| 1148, 1149 | 1 | 255 together with the greatest tag, for 1 / 1 and 8L / 1, before the tag zero with an empty value |

Except in case 1129, a shorter value follows, so an octet left over from the
longer length also changes the result. The octets of the long value count up
from `01`.

### Representability boundaries

| Field | Greatest that is eligible | Smallest that is excluded |
| --- | --- | --- |
| Tag, each width | 2^(8*w*) − 1, in 1111–1125 | 2^(8*w*) |
| Length, width 1 | 255 octets, in 1128, 1129, 1148, and 1149 | 256 octets |
| Length, wider | Not covered; the greatest length used is 258 | Not covered by a case |

The payload schema rejects an excluded tag at every width, and an excluded
length at the widths 1 and 2. The integrity check rejects both at every width as
`case.unrepresentable-input`. The [schema fixtures](../tests/README.md#schema-fixtures)
and the [integrity tests](integrity.md#tests) use the tag `0100` and a value of
256 octets for one-octet fields, in the first element and after elements that
fit, and accept the counterparts `ff` and 255 octets. The integrity tests also have the tag 2^64
and lengths of 65535 and 65536 octets.

## Exclusions

| Not covered | Reason |
| --- | --- |
| A tag or length that does not fit | It is outside the [guarantee](../fixed/valid-input-sequence.md#encode-guarantee), and such a case is invalid. The [strict encoding cases](strict-encoding-coverage.md#representability-boundaries) test it |
| All 225 pairs of a tag and a length interpretation | The fields are independent |
| Both spellings of a one-octet field | They describe the same field. The edition 1 cases compare them |
| Every order and multiplicity condition in every layout | They do not depend on how the fields are written. E5 combines the main ones in each of 26 layouts |
| Values above 258 octets, such as the greatest length of a two-octet field, and more than 257 elements | An encoding has [at most 1,024 octets](fixed-coverage-targets.md#selection-rules). Larger ones would mostly test implementation limits |
| Decoding on guaranteed valid input | It is another request with [its own cases](valid-input-decode-coverage.md) |

## What the cases cannot show

- **Input that does not fit.** No check shows whether the implementation rejects,
  truncates, or wraps a tag or length that does not fit. A pass is never evidence
  for the `strict` encode.
- **High octets of a wide length.** They are zero in every expected encoding. An
  encoder that keeps only the low 16 or 32 bits of a longer length passes all 127
  checks. No strict encode case detects it either.
- **Larger sequences.** An encoder that writes at most 257 elements, cuts values
  after 258 octets, or writes at most 772 octets in total passes.
- **Order of equal elements.** Exchanging them gives the same octets. In 11 of
  the 114 cases with several elements, the reversed sequence is the same.
- **Long sequences in other layouts.** Only 1072, 1083, and 1084, with the
  layouts 1 / 1 and 2B / 1, have more than eight elements.
- **Adjacent equal elements in other layouts.** Only 1 / 1 and the three layouts
  of E8 have them.
- **Tag byte order of some interfaces.** If an interface takes the tag as octets
  in wire order, the adapter arranges them. A pass then shows that the encoder
  kept them, not that it applied the configured order.
- **The empty sequence alone.** An encoder that never writes anything passes 5
  checks, and an adapter can pass them
  [without a call that writes an element](../fixed/valid-input-sequence.md#evidence-and-reporting).
  They count as evidence only beside the others.

Passing all checks establishes conformance with these checks only. It never
establishes the strict encode, the decode, a lookup, a round trip, or full Fixed
TLV conformance.

## Review

No library output was used to write or check an expectation.

| Area | Result |
| --- | --- |
| Expectations | Each sequence was written as a list of tags and values from the contract, and its octets were formed from the field rules. A separately written encoder, which read only the case files and forms each field digit by digit, derived the same octets for all 127 checks. A strict decode of the expected octets gave the original sequences |
| Guarantee | The integrity check and the second encoder both found that every tag and length fits |
| Excluded inputs | In every case, each element in turn was given the tag 2^(8*w*), 1,020 changes in total, and with a one-octet length field a value of 256 octets, 653 changes. The integrity check reported each one with its element and field. It accepted a value of 255 octets in the same 653 places |
| Requests | Every case has the single request of the edition and no `requires` or `one_of`. All 127 subjects are distinct |
| Clauses | Each rationale names exactly the clauses that the check of its case cites. The tags, lengths, field octets, and sizes that it states agree with the second encoder |
| Counterparts | The three strict encodes with the same subject expect the same octets. The 122 decodes of edition 7 with the same configuration and octets expect the same elements. `informative.related` names exactly these cases. The decodes have the same author, so this is a consistency check and not an independent source |
| Fault detection | See [below](#deliberate-faults) |
| Identities | Serials 1 to 1173 are contiguous and equal the registry high-water mark. All 1173 definition digests are distinct, and a separate implementation of the digest agrees with `scripts/integrity.py` |
| History | The 1046 earlier cases and their schemas are unchanged, and the lifecycle log has no events. In the registry, only edition 8, its permissions, and the high-water marks were added or changed |
| Inputs | All inputs are synthetic and were written for the Corpus. None comes from a finding about an implementation |

The oracle records are `self-reviewed`, because their only reviewer is the
author of the cases. The second derivation is a separate calculation, not an
approval by another person. The review checked the definitions. It is not
execution evidence.

### Deliberate faults

Each encoder below has one deliberate error. The numbers are the checks that it
fails, of 127:

| Error | Checks |
| --- | ---: |
| Sorts the elements by tag | 68 |
| Writes the elements in reverse | 103 |
| Exchanges the last two elements | 102 |
| Groups the elements with equal tags | 58 |
| Keeps only the first or only the last element of each tag | 73 |
| Merges adjacent elements with equal tags | 46 |
| Drops repeated equal elements | 44 |
| Drops only adjacent equal elements | 13 |
| Skips empty values | 66 |
| Drops an empty last element | 34 |
| Takes a zero element as the end | 27 |
| Drops the last element | 122 |
| Writes tags always as big-endian, or always as little-endian | 27, 29 |
| Writes lengths always as big-endian, or always as little-endian | 32, 37 |
| Uses the byte order of the length for the tag, or the opposite, when both fields have several octets | 18, 18 |
| Writes the length before the tag | 119 |
| Exchanges the widths of the fields | 56 |
| Writes every tag, or every length, in one octet | 57, 72 |
| Keeps only the low 8, 16, or 32 bits of the tag | 57, 48, 23 |
| Extends the sign of an 8-bit, 16-bit, or 32-bit tag | 1, 1, 2 |
| Keeps only the low 8 bits of the length | 19 |
| Keeps only the low 16 or 32 bits of the length | 0 |
| Keeps the high octets of the previous length | 19 |
| Counts the header, or one more octet, in the length | 122, 122 |
| Pads each element to an even number of octets | 105 |
| Cuts values after 255 or 256 octets | 19, 16 |
| Writes at most 8 or at most 256 elements | 3, 2 |
| Refuses repeated tags, unsorted tags, or empty values | 73, 68, 66 |
| Refuses the empty sequence | 5 |
| Refuses the greatest tag, or a length of 255 in one octet | 21, 4 |

In total, 89 such encoders were run, and 87 fail at least one check. The
other two are the length errors in
[what the cases cannot show](#what-the-cases-cannot-show). The cases of E10 were
added because the first run did not detect the extended sign of a 32-bit tag. The
errors that the table does not list change the order, the number, or the values
of the elements, the fields, or the size of the output, or refuse other valid
inputs. These encoders are not an oracle and are not part of the repository.

### Second review

The pinned dataset was reviewed again in #108. The scripts were written anew
from the contract, without the code of the first review, and are not part of
the repository.

| Area | Result |
| --- | --- |
| Expectations | The octets of all 127 checks were derived again and are equal. Decoding them gives the input sequences |
| Guarantee | Every tag and length was compared with the greatest value of its field again, and all fit |
| Excluded inputs | The 1,020 tags and 653 values that do not fit, and the 653 counterparts of 255 octets that do, were confirmed. In copies of the pin, the last element of every sequence that is not empty got a tag that does not fit, in 122 cases, or a value of 256 octets for a one-octet length, in 50 cases. The integrity check reported each one |
| Case form | Every case has the one input member, the one request, and no `requires` or `one_of`. All 127 subjects are distinct, and `informative.related` names exactly the three strict encodes and 122 decodes with the same subject |
| Coverage | The [property counts](#dataset), the 57 layouts, all 15 tag and 15 length interpretations, and the nine layouts for each pair of byte orders were computed again |
| Clauses | The cases cite all 18 clauses, and each rationale names exactly the cited ones |
| Fault detection | 88 of 91 newly written encoders with one deliberate error fail at least two checks. One of the other three truncates a tag or length that does not fit, which this request never contains. The others keep only the low 24 bits of the length, a known limit, or cut the output after 1,024 octets |
| Identities and digests | The 1173 serials are contiguous and equal the registry high-water mark. The 1173 definition digests, computed separately, are distinct, and the digest of the reviewed definitions was confirmed |
| History | From the pin of the [all-occurrences lookup cases](all-occurrences-lookup-coverage.md#dataset) to this pin, the history check has no findings. The 924 earlier cases and their schemas are unchanged, and the lifecycle log has no events |

The new errors include writing one value for every occurrence of a tag, leaving
out the length of an empty value or the leading zero octets of a field, adding a
terminator, a total size, or a zero octet after each value, using a longer form
for lengths from 128, writing all headers before the values, exchanging the
halves of a field, and using a wrong byte order at single widths only.

The review found no wrong expectation and no missing target. It added one limit,
larger sequences, to [what the cases cannot show](#what-the-cases-cannot-show).

The oracle records keep the status `self-reviewed`. The second review
recalculated the expectations, but it is not an approval by another person.
Both reviews checked the definitions. They are not execution evidence.

[pinned corpus revision]: https://github.com/OpenTLV/opentlv-corpus/tree/6dccbb95709867b7ebf05c74eca0a69431eb11f1
[pinned contract]: https://github.com/OpenTLV/opentlv-corpus/blob/6dccbb95709867b7ebf05c74eca0a69431eb11f1/fixed/valid-input-sequence.md
[Quality]: https://github.com/OpenTLV/opentlv-corpus/actions/runs/52491524299
[Workflow analyzers]: https://github.com/OpenTLV/opentlv-corpus/actions/runs/52491524293
