<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# BER-TLV request and coverage matrix

This document plans the BER-TLV domain (#40). It lists the requests and what each of them
needs, the boundaries and malformed inputs that cases have to cover, the exclusions, and
how expectations are reviewed.

The [BER-TLV contract](../ber/README.md) is normative, and this plan is not. Only a request
that `registry.json` lists exists. A planned request has no effect on cases, consumers, or
adapters until its issue registers it, and that issue can change the plan.

**Status.** Defined in #128. Two requests are registered:

- the sequence decode (#128), whose cases were added in #129 and are recorded in
  [sequence decode coverage](ber-sequence-coverage.md),
- the structural decode with its cases (#130), recorded in
  [structural decode coverage](ber-structural-coverage.md).

Merging the pull request that registers a request approves its targets. A later change to them
needs its own reviewed pull request that states the reason.

## Request matrix

All requests use the format `ber` with the rule set `framing` and the empty configuration.

| Request | State | Input | Guarantee | Accepted result | Expected rejection |
| --- | --- | --- | --- | --- | --- |
| `decode`, `strict`, `sequence` | Registered (#128), cases in #129 | `octets` | None | `elements`, flat | 9 leaves of `truncated` and `malformed` |
| `decode`, `strict`, `tree` | Registered with its cases (#130) | `octets` | None | `elements`, nested | The same leaves, and `nesting` |
| `encode`, `strict`, `sequence` | Planned (#131) | `elements`, flat | None | `octets` | `invalid-contents` |
| `encode`, `strict`, `tree` | Planned (#131) | `elements`, nested | None | `octets` | Never: every such input can be encoded |
| `decode-encode`, `strict`, `sequence` and `tree` | Planned (#131) | `octets` | None; the case has to have an input that both steps accept | `octets` | Never |
| `encode-decode`, `strict`, `sequence` and `tree` | Planned (#131) | `elements`, flat or nested | None; the case has to have an input that both steps accept | `elements` | Never |
| `lookup` with any strictness and view | Undecided (#132) | Not defined | Not defined | Not defined | Not defined |
| Any operation with `valid-input` | Undecided (#132) | Not defined | Not defined | Not defined | Not defined |

An adapter declares each request separately. A declared `sequence` decode never implies the
`tree` decode, an encode, or a round trip. A check whose request is not declared is
unsupported.

### Forms of the planned requests

- **Nested elements.** They have the form of the
  [structural decode](../ber/structural-decode.md#representation): a primitive element
  keeps the form of the flat result, and a constructed one has `elements`, the list of its
  children, instead of `contents`:

  ```json
  {
    "identifier": "30",
    "length_form": "indefinite",
    "elements": [{ "identifier": "04", "length_form": "definite", "contents": "aa" }]
  }
  ```

- **Encode.** An identifier is written as given. The definite form uses the shortest length.
  The indefinite form writes `80` and appends the end-of-contents octets. With the view
  `sequence`, the contents of a constructed element are copied without a change. They must
  be a valid structure, and are rejected with the new reason `invalid-contents` otherwise.
  With the view `tree`, the lengths of all descendants are written again.
- **Round trips.** A round trip has the form of its second step. An observed rejection has
  the reason `round-trip.first-step` or `round-trip.second-step`, as for Fixed TLV.

### Relations between the requests

| Input | `sequence` decode | `tree` decode |
| --- | --- | --- |
| `30 03 04 02 aa` | Accept: the outer element is complete | Reject, `nesting`: the child exceeds its parent |
| `30 80 04 01 aa 00 00` | Accept | Accept |
| `30 80 04 01 aa` | Reject, `truncated.end-of-contents` | The same |

An input that the `sequence` decode rejects is also rejected by the `tree` decode. The
reasons can differ, because the `tree` decode can find an earlier defect. The reverse does
not hold. The [consistency check](expectation-consistency.md#flat-and-structural-decodes)
compares the expectations of both for equal inputs.

Three outputs have to stay distinct in #131:

| Input | `decode-encode`, `sequence` | `decode-encode`, `tree` | Exact copy |
| --- | --- | --- | --- |
| `04 81 01 aa` | `04 01 aa` | `04 01 aa` | `04 81 01 aa` |
| `30 04 04 81 01 aa` | `30 04 04 81 01 aa` | `30 03 04 01 aa` | `30 04 04 81 01 aa` |

An exact copy is not a planned request. No decode result contains the original length
octets, so no combination of the requests above promises it. #131 decides whether it needs
its own request.

## Coverage targets of the sequence decode

The columns name the source in X.690 (02/2021), the clauses of the
[contract](../ber/README.md#format-rules), and the least number of cases. Each target applies
to `decode`, `strict`, `sequence`. #129 adds the cases.

### Accepted inputs

| Target | Boundaries | X.690 | Clauses | Cases |
| --- | --- | --- | --- | ---: |
| A1 | Empty input | None | `sequence.empty` | 1 |
| A2 | 2, 3, and 100 adjacent elements, with repeated and unsorted identifiers | 8.1.1.1 | `sequence.layout`, `element.extent` | 3 |
| A3 | Each of the 4 classes, primitive and constructed, with a number from 1 through 29 | 8.1.2.2, 8.1.2.5 | `identifier.class`, `identifier.form`, `identifier.low` | 8 |
| A4 | Number 0 in the 3 other classes, primitive and constructed | 8.1.2.2 | `identifier.low`, `identifier.reserved` | 6 |
| A5 | Numbers 30, 31, 127, 128, 16383, and 16384, primitive and constructed | 8.1.2.2, 8.1.2.4 | `identifier.low`, `identifier.high`, `representation.identifier` | 12 |
| A6 | Numbers 2^32 − 1, 2^32, 2^64 − 1, and 2^64 | 8.1.2.4.2 | `identifier.high`, `representation.identifier` | 4 |
| A7 | Short lengths 0, 1, and 127 | 8.1.3.4 | `length.short` | 3 |
| A8 | Shortest long lengths 128, 255, 256, 65535, and 65536 | 8.1.3.5 | `length.long` | 5 |
| A9 | Longer lengths than necessary: 0 and 127 in one count octet, 128 in two, 1 in nine, and 1 in 126 | 8.1.3.5, note 2 | `length.long`, `representation.length-form` | 5 |
| A10 | Opaque definite contents: zero octets and element-like octets in a primitive element; an incomplete child, an indefinite child, and a reserved tag in a constructed one | 8.1.3.3, 8.1.4 | `element.contents` | 5 |
| A11 | Indefinite form with 0, 1, and 3 children | 8.1.3.6, 8.1.5 | `length.indefinite`, `end-of-contents.octets` | 3 |
| A12 | Zero octets that end nothing: in the contents, the tag number, and the count octets of a child | 8.1.5 | `end-of-contents.match` | 3 |
| A13 | Nested indefinite elements at depths 2, 3, and 32, and two nested siblings | 8.1.5 | `end-of-contents.match`, `decode.scan` | 4 |
| A14 | Definite constructed child of an indefinite element, with contents `00 00` and with an incomplete child | 8.1.3.3 | `decode.scan` | 2 |
| A15 | Adjacent outermost elements of both forms: indefinite first, second, and both | 8.1.1.1, 8.1.5 | `element.extent` | 3 |
| | | | **Accepted** | **67** |

### Rejected inputs

*Three positions* are the first outermost element, an outermost element after a complete
one, and a child of an indefinite element.

| Target | Malformed or incomplete input | Reason | X.690 | Cases |
| --- | --- | --- | --- | ---: |
| B1 | Identifier ends after the leading octet, after 1 digit, and after 10 digits; three positions | `truncated.header.tag` | 8.1.2.4.2 a) | 9 |
| B2 | High form `1f 00`, `1f 1e`, `9f 1c`, and `1f 80 1f`; three positions. `1f 80` at the end of the input | `malformed.tag.non-minimal` | 8.1.2.2, 8.1.2.4.2 c) | 13 |
| B3 | `00 00`, `00 01`, and `20 00` in the two outermost positions, `20 00` as a child, and end-of-contents octets directly after a closed element | `malformed.tag.reserved` | 8.1.5; X.680, 8.4 | 8 |
| B4 | Length is missing, or ends after `81`, after 1 of 2, and after 125 of 126 count octets; three positions | `truncated.header.length` | 8.1.3.5 | 12 |
| B5 | First length octet `ff`; three positions | `malformed.length.reserved` | 8.1.3.5 c) | 3 |
| B6 | `80` after a primitive low and high identifier; three positions | `malformed.length.indefinite-primitive` | 8.1.3.2 a) | 6 |
| B7 | Contents one octet short for the lengths 1, 127, 128, and 256; three positions | `truncated.value` | 8.1.3.3 | 12 |
| B8 | Lengths 2^32, 2^63, 2^64 − 1, 2^64, and 2^1008 − 1. For 2^32 and 2^64, no octet follows, so a decoder that drops the high octets reads 0 and accepts | `truncated.value` | 8.1.3.5 | 5 |
| B9 | No end-of-contents octets after empty contents and after a child, only the first octet, and one pair too few at depths 2 and 3 | `truncated.end-of-contents` | 8.1.3.6.2, 8.1.5 | 5 |
| B10 | `00 01`, `00 80`, and `00 ff` as first child, `00 01` after a child, and `00 01` in a nested element | `malformed.end-of-contents` | 8.1.5 | 5 |
| B11 | Several defects, of which the first in wire order decides the reason | The first one | None | 4 |
| | | | **Rejected** | **82** |

Every target of this section cites `decode.reject`, and the clause of the field it breaks.
The 149 cases are the least number. One input can meet several targets, but each target has
its own cases, so that a failure points to one rule.

## Coverage targets of the structural decode

Each target applies to `decode`, `strict`, `tree`, and cites the clauses of the
[structural decode](../ber/structural-decode.md). #130 adds the cases. Merging its pull request
approves these targets.

### Accepted structures

| Target | Boundaries | X.690 | Clauses | Cases |
| --- | --- | --- | --- | ---: |
| C1 | Empty input | None | `sequence.empty` | 1 |
| C2 | Adjacent outermost elements: primitive, definite, and indefinite, in several orders | 8.1.1.1 | `sequence.layout`, `element.extent` | 5 |
| C3 | Definite element with 0, 1, 3, and 100 children, with repeated and unsorted identifiers | 3.2, 8.1.3.3 | `structure.children`, `representation.tree` | 5 |
| C4 | Indefinite element with 0, 1, and 3 children | 8.1.3.6, 8.1.5 | `structure.children`, `end-of-contents.match` | 3 |
| C5 | Every combination of the two forms at depths 2 and 3; depth 32 definite, indefinite, and alternating | 3.2, 8.1.3 | `structure.children`, `structure.boundary`, `end-of-contents.match` | 15 |
| C6 | Siblings after an indefinite element, in parents of both forms | 8.1.5 | `end-of-contents.match` | 5 |
| C7 | Several elements that end at the same octet, also with end-of-contents octets as the last contents of a definite parent | 8.1.1.1 | `structure.boundary`, `element.extent` | 4 |
| C8 | Octets that are no structure: contents of a primitive element, and zero octets in contents, identifiers, and lengths | 8.1.4, 8.1.5 | `element.contents`, `tree.read` | 9 |
| C9 | A3 to A6 for a child of a definite element | 8.1.2 | `identifier.*` | 30 |
| C10 | Child of a definite element with the lengths 0, 1, 127, 128, 255, 256, 65535, and 65536, and the longer lengths of A9 | 8.1.3.4, 8.1.3.5 | `length.short`, `length.long` | 13 |
| C11 | Constructed element with 127, 128, 255, and 256 content octets, and with longer lengths than necessary | 8.1.3.4, 8.1.3.5 | `length.*`, `structure.boundary` | 9 |
| | | | **Accepted** | **99** |

### Rejected structures

| Target | Malformed or incomplete input | Reason | X.690 | Cases |
| --- | --- | --- | --- | ---: |
| D1 | Incomplete input where no definite element is open: one variant of B1, B4, and B7 in three positions, large lengths, incomplete constructed elements, and all of B9 | The four leaves of `truncated` | 8.1.2 to 8.1.5 | 19 |
| D2 | Malformed octets where no definite element is open: B2, B5, and B6 in three positions, and all of B3 and B10. Includes extraneous end-of-contents octets | The five leaves of `malformed` | 8.1.2 to 8.1.5 | 23 |
| D3 | Malformed octets inside a definite element, also after a child and at depths 2 and 3. Includes `00 00` that would end a definite parent or, from inside it, an indefinite ancestor | The five leaves of `malformed` | 8.1.1.2, 8.1.2 to 8.1.5 | 23 |
| D4 | Identifier that crosses the end of a definite parent after the leading octet, 1 digit, and 10 digits | `nesting` | 3.2, 8.1.2.4, 8.1.3.3 | 8 |
| D5 | Length octets that cross it: missing, 0 of 1, 1 of 2, and 125 of 126 count octets | `nesting` | 3.2, 8.1.3.3 | 9 |
| D6 | Contents that cross it: one octet short for the lengths 1, 2, 127, 128, and 256; lengths from 2^31 to 2^1008 − 1; `30 03 04 02 aa` | `nesting` | 3.2, 8.1.3.3 | 19 |
| D7 | End-of-contents octets that are missing in it, after it, or divided by its end | `nesting` | 8.1.3.6.2, 8.1.5 | 11 |
| D8 | Descendant that crosses one of several ancestors, but fits into an outer one | `nesting` | 3.2, 8.1.3.3 | 6 |
| D9 | Several defects, of which the first in wire order decides the reason | The first one | None | 9 |
| | | | **Rejected** | **127** |

D4 to D6 have inputs that end with the parent, and inputs in which the next octets would complete
the child. Only the second kind shows that a decoder uses the end of the parent and not the end of
the input.

## Coverage areas of the planned requests

The issue that registers a request sets the exact targets and numbers.

| Request | Areas | X.690 |
| --- | --- | --- |
| `encode`, `strict`, `sequence` | Shortest lengths at 127, 128, 255, 256, 65535, and 65536; both forms; unchanged child octets with longer lengths; each kind of invalid contents | 8.1.3.2 to 8.1.5 |
| `encode`, `strict`, `tree` | The same lengths; a child whose length changes the length field of its ancestors; mixed forms | 8.1.3.2 to 8.1.5 |
| Round trips | Inputs with shortest and longer lengths in both views; both forms; order, repeated identifiers, and empty contents | 8.1.2 to 8.1.5 |

## Format rules and limits

A target never tests a limit of an implementation. The
[contract](../ber/README.md#format-rules-and-implementation-limits) defines the difference:

| Constraint | Kind | Expected result |
| --- | --- | --- |
| Shortest form of a tag number, reserved tag, reserved `ff`, constructed only for `80`, `00 00` | Format rule | Rejection with the reason of the table above |
| At most 126 count octets | Format rule | No input can state more, because `ff` is reserved |
| Shortest length | Not a rule of BER | Longer lengths are accepted (A9) |
| Greatest tag number, identifier size, nesting depth, content size, input size | Implementation limit | Acceptance. An implementation that cannot process the input is unsupported for the check |
| Definite length greater than the remaining input, at any size | Format rule | `truncated.value` (B7, B8, D1) |
| Descendant that crosses the end of a definite element | Format rule | `nesting` (D4 to D8) |

Some accepted inputs exceed the default limits of common implementations: A6 has a tag number
of 65 bits, A8 has contents of 65,536 octets, A9 has 126 count octets, and A13 has a depth
of 32. C5, C9, and C10 have the same sizes for the structural decode. A report lists them as unsupported, and not as passed.

## Exclusions

| Excluded | Reason |
| --- | --- |
| Types and values, including whether a universal tag is primitive or constructed | X.690 defines them from clause 8.2 on. The contents are opaque |
| DER, CER, EMV, and protocol rules | Other formats with their own rules |
| Observation of the original length octets | No request asks for them |
| Inputs with contents of more than 65,536 octets | Case files are limited to 1 MiB, and no further length boundary fits |
| Nesting deeper than 32 | The format has no limit, so every depth would be arbitrary |
| Every combination of a tag boundary with a length boundary | The fields are independent. Each boundary is tested alone |
| Every combination of the two forms deeper than 3 | The rules for an element depend only on its own form and the innermost definite ancestor. C5 has every combination at depths 2 and 3 |
| Trailing data and lenient decoding | Not defined by the contract |

## Reference review

Each expectation is derived from the contract and X.690, never from an implementation:

1. **Derive.** The author writes the input and the expected result into the case, and explains
   in `rationale` how the cited clauses lead to the result. The `kind` is `specification` for
   a rule of X.690, and `operation-contract` for a definition of this contract, such as the
   flat view or a reason.
2. **Recalculate.** The reviewer decodes the input again with the
   [clauses](../ber/README.md#decode), by hand or with separately written code. That code is
   not part of the repository. It never writes an expected result, and it is not a reference.
3. **Compare with the source.** The reviewer reads the cited X.690 clause for each new
   boundary. X.690 is not copied into the Corpus.
4. **Observe.** Implementations, such as OpenSSL and OpenTLV Core, can be run on
   representative inputs. The record names their versions. Agreement only corroborates.
5. **Resolve.** A difference starts a new review of steps 1 to 3. The expectation changes only
   if the contract or X.690 shows that it is wrong. Otherwise the difference is recorded as an
   observation about the implementation.

`review` states who did steps 2 and 3. A review by the author alone is `self-reviewed`.

## Limitations

- The targets count cases. They do not show that every defect of a decoder is found.
- The results of an adapter that derives `length_form` or `identifier` itself from the input
  are evidence about the adapter and not only about the implementation.
- The [consistency check](expectation-consistency.md) compares BER expectations only for equal
  inputs with both views. All other BER expectations have no counterpart.
