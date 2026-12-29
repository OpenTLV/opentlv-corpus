<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Fixed TLV coverage targets

This document audits the Fixed TLV cases of release v0.2.0 against
[edition 1](../fixed/README.md) and sets the coverage targets for the cases
that follow (#42). Valid inputs are added in #44 and rejected inputs in #45.
[Fixed TLV coverage](fixed-coverage.md) describes the existing cases.

Merging the pull request for #43 approves these targets. A later change to a
target needs its own reviewed pull request that states the reason.

**Status.** This record describes its pinned revision, which has the numbered layout.
Edition numbers, numbered identities, and definition digests below are those of the
pin. The [table of requests](../fixed/README.md#identity-and-requests) shows what each
edition is called now, and the [migration guide](migration-0.3.0.md) how to find the
current digests. The cases, their IDs, and their expected results did not change.

## Summary

The audited baseline is `v0.2.0`, commit
`ec448c7021138d6cb1159bcf07990ad88a4dead6`, with 282 active cases.

- **Complete.** All 14 clauses are cited, and all 256 configuration spellings
  and 225 interpretations have a case.
- **Main gap.** No case fails a decoder that keeps only the low 8, 16, or 32
  bits of the length. Such a decoder accepts and rejects all 282 inputs as
  expected and differs only in some rejection reasons, which never change a
  verdict.
- **Other gaps.** Most sequence, tag boundary, and truncation behavior is
  tested in only a few configurations. The longest accepted value has 6
  octets, and the longest accepted sequence has 4 elements.
- **Remaining work.** Meeting every target takes at most 128 new cases: 49
  accepted and 79 rejected.

## Coverage measures

These measures are reported separately. None of them implies another.

| Measure | What is counted | Baseline |
| --- | --- | ---: |
| Clause coverage | Clauses cited by at least one case | 14/14 |
| Spelling coverage | Configurations as written, with 16 per field: 8 widths in 2 byte orders | 256/256 |
| Interpretation coverage | Configurations that read data differently, with 15 per field, because both orders are the same at width 1 | 225/225 |
| Behavioral coverage | Conditions of the [targets](#targets) met by at least one case | See each target |
| Execution evidence | Recorded outcomes for each check, adapter, and revision | Not a property of the cases; see #47 |

A case for one spelling is not execution evidence for another spelling of the
same interpretation. Citing a clause shows that a case depends on it, not that
every behavior of the clause is tested.

## Clause audit

| Clause | Tested at the baseline | Gap | Targets |
| --- | --- | --- | --- |
| `configuration.tag`, `configuration.length` | Every spelling, with one element | None | Configurations |
| `element.layout` | Every width pair, with one element | Later elements are tested in few configurations | V2 |
| `element.tag`, `representation.tag` | One tag for each interpretation, and all four boundary tags for 8 LE | Boundary tags for the other interpretations | V3 |
| `element.length` | Accepted lengths 0 to 3 and 6; declared lengths up to 2^64 − 1 | Accepted lengths above 6; the effect of each high octet and of the top bit | V6, R4 to R7 |
| `element.value`, `representation.octets` | An element-like value in every interpretation | A value with every octet, and longer values | V5, V6 |
| `sequence.layout` | Order, repeated tags, and empty values with one-octet fields | The same behavior with wider fields; longer sequences | V2, V4 |
| `sequence.empty` | One-octet fields | The widest fields | V1 |
| `decode.subject`, `decode.accept` | Sequences of 0, 1, 3, and 4 elements | Exactly two elements, and long sequences | V2, V4 |
| `decode.reject` | Each leaf reason, at the first element and after a complete one | Most widths and cut positions | R1 to R7 |
| `representation.result` | Both result forms | None | All |

## Selection rules

- **Field interpretations.** A behavior that depends on one field is tested
  with all 15 interpretations of that field. The other field can take any
  configuration, because the fields are independent and the baseline already
  has every pair of interpretations.
- **Representative pairs.** A behavior that depends on both fields, such as
  finding the next element, uses the 15 pairs below. Each tag and each length
  interpretation occurs once, and all four byte-order pairs occur among the
  multi-octet fields.
- **Widths only.** An incomplete tag or length field is never read as a
  number, so its byte order cannot affect the result. These targets count
  widths, and a case can use either order.
- **Width 1.** New cases write one-octet fields as `big-endian`. The
  baseline compares the spellings.
- **Input size.** An input has at most 1,024 octets. A large declared length
  is always rejected, so no case needs memory in proportion to it.

Representative pairs, as tag / length, where B is big-endian, L is
little-endian, and `1` is a one-octet field:

| | | | | |
| --- | --- | --- | --- | --- |
| 1 / 1 | 2B / 2L | 2L / 3L | 3B / 4L | 3L / 5L |
| 4B / 6L | 4L / 7L | 5B / 8L | 5L / 2B | 6B / 3B |
| 6L / 4B | 7B / 5B | 7L / 6B | 8B / 7B | 8L / 8B |

## Targets

A target is met when at least one active case meets each of its conditions.
One case can meet conditions of several targets. *w* is the width of the
field in octets, and *available* is the number of octets after the header.

### Configurations

These targets are already met and must stay met.

| Target | Conditions | Baseline |
| --- | --- | ---: |
| Spellings | One accepted element for each spelling | 256/256 |
| Interpretations | One accepted element for each interpretation, with a value that contains `00` and `ff` and resembles elements | 225/225 |

### Valid inputs (#44)

| Target | Conditions | Baseline | New cases |
| --- | --- | ---: | ---: |
| V1 Empty input | Widths 1 / 1 and 8 / 8 | 1/2 | 1 |
| V2 Sequence structure | For each representative pair, sequences of at least three elements that include: the same tag twice in a row, the same tag separated by another, a tag lower than the one before it, and an empty value before the last element of a sequence that also has a non-empty value | 4/60 | 14 |
| V3 Boundary tags | For each tag interpretation, the tags 0, 2^(8*w* − 1) − 1, 2^(8*w* − 1), and 2^(8*w*) − 1 | 5/60 | 14 |
| V4 Sequence size | 0, 1, 2, 3, and 257 elements | 3/5 | 2 |
| V5 Opaque value | One value that contains every octet from `00` to `ff` | 0/1 | 1 |
| V6 Accepted length | Lengths 0, 1, 127, 128, and 255 at width 1, and length 258 for each multi-octet length interpretation | 2/19 | 17 |

One case per representative pair can meet all four conditions of V2, and one
case per tag interpretation all four of V3. The size 257 exceeds an 8-bit
element counter. The length 258 is `0102` in its two low octets, so it needs
both of them and their order.

### Rejected inputs (#45)

| Target | Conditions | Baseline | New cases |
| --- | --- | ---: | ---: |
| R1 Incomplete tag | For each tag width from 2 to 8, 1 octet and *w* − 1 octets of the field present | 2/13 | 11 |
| R2 Incomplete length | For each length width, 0 octets and *w* − 1 octets of the field present | 2/15 | 13 |
| R3 Position | Each leaf reason, at the first element and after a complete one | 6/6 | 0 |
| R4 Value short by one | For each length interpretation, a length of *available* + 1 with at least one octet available | 2/15 | 13 |
| R5 Highest octet | For each multi-octet length interpretation, a length of 2^(8(*w* − 1)) with no octet available | 0/14 | 14 |
| R6 Top bit | For each length interpretation, a length of 2^(8*w* − 1) with no octet available | 0/15 | 15 |
| R7 Largest length | For each length interpretation, a length of 2^(8*w*) − 1 with fewer octets available | 2/15 | 13 |

In R1 and R2, the two cut positions are the same at some widths and count
once: at width 2 for the tag, and at width 1 for the length.

R5 and R6 need an input that ends directly after the header. A decoder that
drops the tested octet or bit then reads a length of zero and accepts the
input, so it fails the check. In the existing cases 279 and 280, one octet
follows the header. A decoder that keeps only the low 32 bits reads a length
of zero, takes that octet as an incomplete tag, and still rejects the input.
These cases stay valid and unchanged, but do not meet R5 or R6.

## Exclusions

| Not required | Reason |
| --- | --- |
| Every behavior in all 225 interpretations | The fields are independent, and the baseline has every pair. The representative pairs test each field interpretation with each behavior |
| Behavioral cases for each spelling of a one-octet field | Both spellings describe the same field, and the 60 matrix cases that differ only in spelling compare them |
| Every cut position inside a field | Every incomplete field has the same rule. The first and last positions are its boundaries |
| Accepted values longer than 258 octets | They would mostly test implementation limits, which are not format rules. R5 to R7 test the higher length octets with short inputs |
| Sequences longer than 257 elements | The format has no element limit, so any larger size is arbitrary |
| Every combination of targets in one input | The number of combinations is unbounded. R3 combines complete elements with each rejection reason |
| Other operations, views, and lenient decoding | Edition 1 does not define them. Keyed lookup is defined by [edition 2](../fixed/keyed-lookup.md) |

After completion, these gaps remain: a defect that appears only in an
untested combination of configuration and behavior, only in long values or
sequences, or only for one spelling of a one-octet field outside the matrix.

## Completion

The baseline of #42 is complete when all of these are true:

- Every condition of every target is met by an active case.
- Every new case cites its clauses, and its rationale derives the expected
  result from edition 1, never from the behavior of an implementation.
- The existing case IDs, check IDs, and definition digests are unchanged.
- The review of #46 and the collection and history checks pass.
- The final counts for each target are recorded in #47, separately from
  execution evidence.

Completion means that these targets are met. It does not mean that every
possible input is tested. The number of cases is an estimate, not a target.

## Audit method

The audit decoded all 282 inputs with an independent implementation of the
[decode rules](../fixed/README.md#decode). Every outcome, element, and reason
matched the case. It then counted the conditions of each target from the case
files.

To find gaps, the audit also ran decoders with one deliberate error each, such
as a shortened length or merged repeated tags, against the baseline. To check
the targets, it built one sample input for each new case in the estimate.
Together with the baseline, the samples meet every condition, the largest has
514 octets, and each deliberate error gives at least one wrong verdict. These
decoders are not an oracle, and neither they nor the samples are part of the
repository. The audit used no findings about real implementations.
