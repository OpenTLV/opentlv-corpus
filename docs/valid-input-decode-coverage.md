<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Valid-input decode coverage

This document describes the conformance cases for
[Fixed TLV edition 7](../fixed/valid-input-sequence.md#decode), decoding of a
complete sequence on guaranteed valid input (#106, #108): what they cover, what
they leave out and why, and how they were reviewed. The
[strict decode cases](fixed-coverage.md) of edition 1 are counted separately,
even where the subjects are the same.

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
| Normative edition | `urn:opentlv:corpus:standard:fixed:7`, rule set `flat` |
| Contract | [`fixed/valid-input-sequence.md`][pinned contract] |
| Payload schema | `urn:opentlv:corpus:schema:fixed:7` |
| Valid-input decode cases | 122 active cases with 122 checks, `fixed.flat.000925` to `fixed.flat.001046` |
| All conformance cases | 1173 active cases with 1596 checks: 410 strict and 122 valid-input decode, 82 strict and 127 valid-input encode, 288 strict and 204 valid-input lookup of one occurrence, 239 all-occurrences lookup, and 124 round-trip |
| Digest of the reviewed definitions | `sha256:0819195ae8a7ebeb650de094c1e94ec14e58817252bc11ac67a7185570ede284` |

[Quality] and [Workflow analyzers] passed on GitHub at this revision. A
statement about results names this edition, the request, and the Corpus revision
that was run.
[Valid-input sequence compatibility](valid-input-sequence-compatibility.md)
describes how consumers run the cases and report the results.

All serials below belong to `fixed.flat`. Each case has one configuration, one
input, and one check, `decode`, that expects an acceptance. No case expects a
rejection.

The last digest is that of the output of this command, which lists the
[definition digest](test-case-contract.md#definition-digest) and the path of
each case in ascending order, one per line with a final LF:

```sh
python scripts/integrity.py digest $(seq -f 'fixed/cases/fixed.flat.%06g.json' 925 1046) | tr -d '\r' | sha256sum
```

It identifies the reviewed cases in any revision that contains them.

| Property | Cases |
| --- | ---: |
| The empty sequence | 5 |
| One element | 8 |
| Several elements | 109 |
| A tag occurs more than once | 73 |
| The tags are not in ascending order | 63 |
| At least one empty value | 64 |
| The last element has an empty value | 32 |
| At least two elements are equal in tag and value | 44 |

The cases use 56 of the 225 pairs of a tag and a length interpretation, with all
15 interpretations of each field. When both fields have several octets, each of
the four pairs of byte orders occurs in nine layouts. The largest input has 772
octets. All 14 clauses of the edition are cited.

Three subjects also occur in edition 1. Cases 925, 926, and 927 name their strict
counterparts 1, 283, and 2 in `informative.related`. They are separate checks
with separate results.

## Targets

A configuration is written as tag / length, where B is big-endian, L is
little-endian, and `1` is a one-octet field. *w* is the width of a field in
octets. Unless stated otherwise, both fields have one octet.

| Target | Conditions | Case serials |
| --- | --- | --- |
| D1 Size and empty values | The empty sequence for 1 / 1 and 8B / 8B; one element, with a value and with an empty one; two elements; an empty value first, in the middle, last, and in all of three elements | 925–933 |
| D2 Order and multiplicity | See [below](#order-and-multiplicity) | 934–951 |
| D3 Opaque values and zero tags | A value that resembles an element, an incomplete element, or a zero element; the tag zero with an empty value alone, first, in the middle, last, and twice in a row; values that differ only in leading or trailing zero octets; a value with every octet | 952–960 |
| D4 Long sequences | 257 elements with different tags, for 2B / 1, and 257 equal elements | 961, 962 |
| D5 Field layouts | See [below](#field-layouts) | 963–988 |
| D6 Boundary tags | The tags 0, 2^(8*w* − 1) − 1, 2^(8*w* − 1), and 2^(8*w*) − 1 in one unsorted sequence, with the smallest and the greatest repeated, for each tag interpretation | 989–1003 |
| D7 Accepted lengths | See [below](#accepted-lengths) | 1004–1025 |
| D8 Fixed layouts | For 4L / 4L, 1 / 4B, and 4B / 4B: the empty sequence, one element with an empty value, three equal elements, zero tags with empty values, and the boundary tags; for the first and the last also a length of 258 | 1026–1042 |
| D9 Similar tags | A tag between two occurrences of another with the same low 16 bits for 4B / 1, or the same low 32 bits for 8B / 1 and 8L / 1; the tag 2^53 between two occurrences of 2^53 + 1 | 1043–1046 |

### Order and multiplicity

An element is written as tag/value.

| Case serials | Condition | Sequence |
| --- | --- | --- |
| 934 | Descending tags | `30`/`aa`, `20`/`bb`, `10`/`cc` |
| 935 | Unsorted tags and values | `20`/`cc`, `30`/`aa`, `10`/`bb` |
| 936 | Unsorted and repeated tags with an empty value | `02`/`bb`, `01`/`aa`, `02`/(empty), `01`/`aa` |
| 937, 938 | A repeated tag with descending values, adjacent and separated | `10`/`cd`, `10`/`ab`, and with `20`/`ee` between them |
| 939, 940 | Two equal elements, adjacent and separated | `10`/`ab` twice, and with `20`/`ee` between them |
| 941 | Three equal elements | `10`/`ab` three times |
| 942 | A distinct middle value | `10`/`ab`, `10`/`cd`, `10`/`ab` |
| 943 | One tag with three unsorted values | `10`/`bb`, `10`/`cc`, `10`/`aa` |
| 944, 945 | A repeated tag with empty values, adjacent and separated | `10`/(empty) twice, and with `20`/(empty) between them |
| 946, 947 | An empty value between two others, and the opposite | `10`/`ab`, `10`/(empty), `10`/`cd`, and `10`/(empty), `10`/`ab`, `10`/(empty) |
| 948 | Two pairs of adjacent equal elements | `10`/`cd` twice, `20`/`ab` twice |
| 949 | Different tags with equal values | `20`/`ab`, `10`/`ab`, `30`/`ab` |
| 950 | Three evenly interleaved tags | Nine elements with nine different values |
| 951 | Values of different lengths | `10`/`cc0102`, `20`/`ee`, `10`/`bb01`, `10`/`aa` |

### Field layouts

Cases 963 to 977 use the 15
[representative pairs](fixed-coverage-targets.md#selection-rules). Cases 978 to
988 add 2B / 2B, 2L / 2B, 2L / 2L, 4B / 4B, 4B / 4L, 4L / 4B, 4L / 4L, 8B / 8B,
8B / 8L, 8L / 8L, and 1 / 4B, so the widths 2, 4, and 8 have every pair of byte
orders with equal widths.

Each case has one sequence of eight elements, or seven for a one-octet tag. It
has a tag twice in a row and again later, tags with the octets reversed, the
highest bit changed, and the lowest bit changed, two empty values, and two equal
elements that are not adjacent. A one-octet tag has no reversed form. A single
case therefore detects sorted, merged, or dropped elements and a wrong byte order
of either field in that layout.

The boundary tags of D6 use each tag interpretation with another length
interpretation than its representative pair.

### Accepted lengths

| Case serials | Length field | Lengths |
| --- | --- | --- |
| 1004–1006 | 1 | 127, 128, and 255, before another element |
| 1007 | 1 | 255, at the end of the input |
| 1008–1011 | 2B, 2L | 255 and 256 |
| 1012–1025 | Each multi-octet interpretation | 258, which is `0102` in the two low octets |

Except in case 1007, another element follows, so a wrong length also changes
that element. The octets of the long value count up from `01`.

## Exclusions

| Not covered | Reason |
| --- | --- |
| Incomplete input | It is outside the [guarantee](../fixed/valid-input-sequence.md#decode-guarantee), and such a case is invalid. The [strict decode cases](fixed-coverage.md#rejected-input-extension) test it |
| All 225 pairs of a tag and a length interpretation | The fields are independent. The edition 1 cases have every pair, but give no evidence for this request |
| Both spellings of a one-octet field | They describe the same field. The edition 1 cases compare them |
| Every order and multiplicity condition in every layout | They do not depend on how the fields are read. D5 combines the main ones in each of 26 layouts |
| Values above 258 octets, such as the greatest length of a two-octet field, and more than 257 elements | An input has [at most 1,024 octets](fixed-coverage-targets.md#selection-rules). Larger ones would mostly test implementation limits |
| Encoding on guaranteed valid input | It is another request with [its own cases](valid-input-encode-coverage.md) |

## What the cases cannot show

- **Malformed input.** No check shows whether the implementation rejects an
  incomplete input or handles it safely. A pass is never evidence for the
  `strict` decode.
- **High octets of a wide length.** They are zero in every input. A decoder that
  reads only the low 16 or 32 bits of a longer length field passes all 122
  checks. Among the edition 1 cases, only the strict rejections detect it.
- **Larger inputs.** A decoder that returns at most 257 elements, cuts values after
  258 octets, or reads at most 772 octets of input passes.
- **Order of equal elements.** Exchanging them gives the same result. In 11 of
  the 109 cases with several elements, the reversed sequence is the same.
- **Long sequences in other layouts.** Only 950, 961, and 962, with the layouts
  1 / 1 and 2B / 1, have more than eight elements.
- **Adjacent equal elements in other layouts.** Only 1 / 1 and the three layouts
  of D8 have them.
- **The empty sequence alone.** A decoder that always reports no elements passes
  5 checks, and an adapter can pass them
  [without a call that reads an element](../fixed/valid-input-sequence.md#evidence-and-reporting).
  They count as evidence only beside the others.

Passing all checks establishes conformance with these checks only. It never
establishes the strict decode, the encode, a lookup, a round trip, or full Fixed
TLV conformance.

## Review

No library output was used to write or check an expectation.

| Area | Result |
| --- | --- |
| Expectations | Each sequence was written as a list of tags and values from the contract, and its octets were formed from the field rules. A separately written decoder, which read only the case files, derived the same elements for all 122 checks |
| Guarantee | The integrity check and the second decoder both read all 122 inputs to their end and found each one complete |
| Incomplete inputs | The inputs have 11,671 proper prefixes. Both agree on which 10,661 are incomplete: 1,497 end inside a tag, 2,363 inside a length, and 6,801 inside a value. In 3,820 of them, at least one complete element comes first |
| Requests | Every case has the single request of the edition and no `requires` or `one_of`. All 122 subjects are distinct |
| Clauses | Each rationale names exactly the clauses that the check of its case cites. The offsets that it states agree with the second decoder |
| Strict counterparts | The three cases that share a subject with edition 1 have equal expected results, and `informative.related` names exactly these |
| Fault detection | See [below](#deliberate-faults) |
| Identities | Serials 1 to 1046 are contiguous and equal the registry high-water mark. All 1046 definition digests are distinct, and a separate implementation of the digest agrees with `scripts/integrity.py` |
| History | The 924 earlier cases and their schemas are unchanged, and the lifecycle log has no events. In the registry, only edition 7, its permissions, and the high-water marks were added or changed |
| Inputs | All inputs are synthetic and were written for the Corpus. None comes from a finding about an implementation |

The oracle records are `self-reviewed`, because their only reviewer is the
author of the cases. The second derivation is a separate calculation, not an
approval by another person. The review checked the definitions. It is not
execution evidence.

The [integrity tests](integrity.md#tests) show that a case of this edition with
an incomplete input is reported as `case.incomplete-input`. They cover an input
that ends inside the tag, the length, or the value after complete elements, and
do so whether the case expects the complete elements, no elements, or a
rejection. The same input stays valid in a strict decode case.

### Deliberate faults

Each decoder below has one deliberate error. The numbers are the checks that it
fails, of 122:

| Error | Checks |
| --- | ---: |
| Sorts the elements by tag | 63 |
| Returns the elements in reverse | 98 |
| Exchanges the last two elements | 97 |
| Groups the elements with equal tags | 58 |
| Keeps only the first or only the last element of each tag | 73 |
| Merges adjacent elements with equal tags | 46 |
| Drops repeated equal elements | 44 |
| Drops only adjacent equal elements | 13 |
| Skips empty values | 64 |
| Drops an empty last element | 32 |
| Takes a zero element as the end | 25 |
| Drops the last element | 117 |
| Reads tags always as big-endian, or always as little-endian | 25, 28 |
| Reads lengths always as big-endian, or always as little-endian | 32, 37 |
| Uses the byte order of the length for the tag, or the opposite | 20, 28 |
| Reports the tag in wire order | 25 |
| Keeps only the low 8, 16, or 32 bits of the tag | 53, 45, 22 |
| Keeps only the low 8 bits of the length | 19 |
| Keeps only the low 16 or 32 bits of the length | 0 |
| Cuts values after 255 or 256 octets | 19, 16 |
| Returns at most 8 or at most 256 elements | 3, 2 |
| Refuses repeated tags, unsorted tags, or empty values | 73, 63, 64 |
| Refuses the empty input | 5 |

In total, 69 such decoders were run, and 67 fail at least one check. The
other two are the length errors in
[what the cases cannot show](#what-the-cases-cannot-show). The errors that the
table does not list change the order, the number, or the values of the elements,
the interpretation of tags and lengths, or refuse other valid inputs. These
decoders are not an oracle and are not part of the repository.

### Second review

The pinned dataset was reviewed again in #108. The scripts were written anew
from the contract, without the code of the first review, and are not part of
the repository.

| Area | Result |
| --- | --- |
| Expectations | The results of all 122 checks were derived again and are equal. Encoding them gives the input octets |
| Guarantee | A new decoder read all 122 inputs to their end and found each one complete |
| Incomplete inputs | The counts of 11,671 prefixes, 10,661 incomplete ones by the place where they end, and 3,820 after a complete element were confirmed. In a copy of the pin, the last octet of all 117 inputs that are not empty was removed, and the integrity check reported each one |
| Case form | Every case has the one input member, the one request, and no `requires` or `one_of`. All 122 subjects are distinct, and `informative.related` names exactly the three strict counterparts |
| Coverage | The [property counts](#dataset), the 56 layouts, all 15 tag and 15 length interpretations, and the nine layouts for each pair of byte orders were computed again |
| Clauses | The cases cite all 14 clauses, and each rationale names exactly the cited ones |
| Fault detection | 81 of 84 newly written decoders with one deliberate error fail at least two checks. Two of the other three accept incomplete input, which this request never contains. The third reads only the low 24 bits of the length, a known limit |
| Identities and digests | The 1173 serials are contiguous and equal the registry high-water mark. The 1173 definition digests, computed separately, are distinct, and the digest of the reviewed definitions was confirmed |
| History | From the pin of the [all-occurrences lookup cases](all-occurrences-lookup-coverage.md#dataset) to this pin, the history check has no findings. The 924 earlier cases and their schemas are unchanged, and the lifecycle log has no events |

The new errors include returning one value for every occurrence of a tag,
stopping at an empty value or a smaller tag, dropping zero tags, cutting values
at a zero octet, reading values as text or as nested elements, treating lengths
from 128 as signed or as a longer form, rounding large tags, and using a wrong
byte order at single widths only.

The review found no wrong expectation and no missing target. It added one limit,
larger inputs, to [what the cases cannot show](#what-the-cases-cannot-show).

The oracle records keep the status `self-reviewed`. The second review
recalculated the expectations, but it is not an approval by another person.
Both reviews checked the definitions. They are not execution evidence.

[pinned corpus revision]: https://github.com/OpenTLV/opentlv-corpus/tree/6dccbb95709867b7ebf05c74eca0a69431eb11f1
[pinned contract]: https://github.com/OpenTLV/opentlv-corpus/blob/6dccbb95709867b7ebf05c74eca0a69431eb11f1/fixed/valid-input-sequence.md
[Quality]: https://github.com/OpenTLV/opentlv-corpus/actions/runs/52491524299
[Workflow analyzers]: https://github.com/OpenTLV/opentlv-corpus/actions/runs/52491524293
