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

**Status.** Defined in #128. Ten requests are registered:

- the sequence decode (#128), whose cases were added in #129 and are recorded in
  [sequence decode coverage](ber-sequence-coverage.md),
- the structural decode with its cases (#130), recorded in
  [structural decode coverage](ber-structural-coverage.md),
- the two encodes and the four round trips with their cases (#131), recorded in
  [encoding and round-trip coverage](ber-writing-coverage.md),
- the two strict lookups `first` and `all` with their cases (#139), recorded in
  [lookup coverage](ber-lookup-coverage.md).

Every other lookup and every `valid-input` request is deferred or excluded (#132). The
[coverage audit](ber-coverage-audit.md) (#133) maps all targets to their cases.

Merging the pull request that registers a request approves its targets. A later change to them
needs its own reviewed pull request that states the reason.

## Request matrix

All requests use the format `ber` with the rule set `framing` and the empty configuration.

| Request | State | Input | Guarantee | Accepted result | Expected rejection |
| --- | --- | --- | --- | --- | --- |
| `decode`, `strict`, `sequence` | Registered (#128), cases in #129 | `octets` | None | `elements`, flat | 9 leaves of `truncated` and `malformed` |
| `decode`, `strict`, `tree` | Registered with its cases (#130) | `octets` | None | `elements`, nested | The same leaves, and `nesting` |
| `encode`, `strict`, `sequence` | Registered with its cases (#131) | `elements`, flat | None | `octets` | `invalid-contents` |
| `encode`, `strict`, `tree` | Registered with its cases (#131) | `elements`, nested | None | `octets` | Never: every such input can be encoded |
| `decode-encode`, `strict`, `sequence` and `tree` | Registered with its cases (#131) | `octets` | None; the case has to have an input that both steps accept | `octets` | Never |
| `encode-decode`, `strict`, `sequence` and `tree` | Registered with its cases (#131) | `elements`, flat or nested | None; the case has to have an input that both steps accept | `elements` | Never |
| `lookup`, `strict`, `first` and `all` | Registered with its cases (#139) | `octets` and the queried `identifier` | None | `selected`: outermost elements, nested | The same as for `decode`, `strict`, `tree` |
| `lookup`, `strict`, `last` and `any`; `lookup`, `valid-input` with any view | Deferred (#132) | | | | |
| `decode`, `valid-input`, `sequence` and `tree`; `encode`, `valid-input`, `sequence` | Deferred (#132) | | | | |
| `encode`, `valid-input`, `tree`; both round trips with `valid-input` | Excluded (#132) | | | | |

The [lookup and valid-input assessment](ber-lookup-valid-input-assessment.md) gives the reason for each
decision. The [lookup contract](../ber/lookup.md) defines the two registered lookups.

An adapter declares each request separately. A declared `sequence` decode never implies the
`tree` decode, an encode, or a round trip. A check whose request is not declared is
unsupported.

### Forms of the writing requests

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

- **Encode.** The [encoding contract](../ber/encoding.md) defines the octets. The definite form
  uses the shortest length. With the view `sequence`, the contents of a constructed element are
  copied without a change, and are rejected with `invalid-contents` if they are no valid structure.
  With the view `tree`, the lengths of all descendants are written again.
- **Round trips.** The [round-trip contract](../ber/round-trip.md) defines the octets at the end. An
  observed rejection has the reason `round-trip.first-step` or `round-trip.second-step`, as for
  Fixed TLV.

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

Three outputs are distinct:

| Input | `decode-encode`, `sequence` | `decode-encode`, `tree` | Exact copy |
| --- | --- | --- | --- |
| `04 81 01 aa` | `04 01 aa` | `04 01 aa` | `04 81 01 aa` |
| `30 04 04 81 01 aa` | `30 04 04 81 01 aa` | `30 03 04 01 aa` | `30 04 04 81 01 aa` |

An exact copy is a separate policy, and no request claims it. #131 decided against a request for it: no
decode result contains the original length octets, and an adapter that returns its input would pass such a
check. The [encoding contract](../ber/encoding.md#output-policies) states the three policies.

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

## Coverage targets of the encodes

Each target cites the clauses of the [encoding contract](../ber/encoding.md). #131 adds the cases. Merging
its pull request approves these targets and those of the round trips.

### Flat encode

| Target | Boundaries | X.690 | Clauses | Cases |
| --- | --- | --- | --- | ---: |
| E1 | Empty sequence | None | `sequence.empty`, `representation.encoded` | 1 |
| E2 | Adjacent elements of both forms; equal, repeated, and unsorted identifiers; 100 elements | 8.1.1.1 | `encode.order` | 5 |
| E3 | The identifiers of A3 to A6 without the 32-bit limits, primitive and constructed | 8.1.2 | `encode.identifier` | 30 |
| E4 | Primitive contents of 0, 1, 127, 128, 255, 256, 65535, and 65536 octets | 8.1.3.4, 8.1.3.5 | `encode.length` | 8 |
| E5 | Constructed contents of the same sizes except 1 | 8.1.3.4, 8.1.3.5 | `encode.length`, `encode.contents` | 7 |
| E6 | Indefinite form with 0, 1, and 3 children, and with 127, 128, and 256 content octets | 8.1.3.6, 8.1.5 | `encode.indefinite` | 6 |
| E7 | Longer lengths than necessary in the contents, up to 126 count octets, also where they move the parent to the long form | 8.1.3.5, note 2 | `encode.preserve` | 12 |
| E8 | Contents with every combination of the forms at depth 2, mixed forms at depth 3, siblings, and depth 32 | 3.2, 8.1.3 | `encode.contents`, `encode.preserve` | 11 |
| E9 | Primitive contents that are no structure | 8.1.4 | `element.contents` | 5 |
| E10 | Zero octets in the contents that end nothing | 8.1.5 | `end-of-contents.match` | 3 |
| | | | **Accepted** | **88** |
| F1 | Contents that end inside the identifier, length, or contents of a child; lengths 2^32 − 1 and 2^64; both forms of the element | 8.1.2, 8.1.3 | `encode.contents` | 20 |
| F2 | Non-minimal and reserved tags, `ff`, and an indefinite primitive child; both forms | 8.1.2, 8.1.3 | `encode.contents` | 12 |
| F3 | Extraneous, missing, divided, and malformed end-of-contents octets; both forms | 8.1.5 | `encode.contents` | 14 |
| F4 | Contents in which a descendant crosses a definite element, or ends it with `00 00`; both forms | 3.2, 8.1.3.3 | `structure.boundary`, `structure.no-end-of-contents` | 10 |
| F5 | Invalid contents in the first or last element, after valid children, and with other identifiers | 3.2 | `encode.reject` | 5 |
| | | | **Rejected** | **61** |

### Nested encode

| Target | Boundaries | X.690 | Clauses | Cases |
| --- | --- | --- | --- | ---: |
| G1 | Empty sequence | None | `sequence.empty` | 1 |
| G2 | Adjacent elements of both forms, with repeated identifiers | 8.1.1.1 | `encode.order` | 2 |
| G3 | 0, 1, 3, and 100 children in both forms | 3.2 | `encode-tree.contents` | 8 |
| G4 | Identifiers of a child at the tag number limits | 8.1.2 | `encode.identifier` | 8 |
| G5 | Child with 0, 127, 128, 255, 256, 65535, and 65536 content octets | 8.1.3.4, 8.1.3.5 | `encode.length` | 7 |
| G6 | Parent whose child has 127, 128, 255, 256, 65535, and 65536 octets in total | 8.1.3.4, 8.1.3.5 | `encode.length`, `encode-tree.contents` | 6 |
| G7 | Lengths of three ancestors that change at 127 and 128, and end-of-contents octets that a parent counts | 8.1.3, 8.1.5 | `encode-tree.contents`, `element.extent` | 6 |
| G8 | Every combination of the forms at depths 2 and 3; depth 32 definite, indefinite, and alternating | 8.1.3 | `encode.length`, `encode.indefinite` | 15 |
| G9 | Siblings after an indefinite element | 8.1.5 | `encode.indefinite` | 3 |
| G10 | Primitive contents that are no structure | 8.1.4 | `element.contents` | 3 |
| | | | **Accepted** | **59** |

## Coverage targets of the round trips

H is `decode-encode` with the view `sequence`, and I the same with `tree`. J is `encode-decode` with
`sequence`, and K with `tree`. H and I have the same inputs, with an expected result for each view.

| Target | Boundaries | Clauses | Cases |
| --- | --- | --- | ---: |
| H1, I1 | Inputs whose lengths are all the shortest ones, in both forms, with empty and repeated elements | `decode-encode.result`, `round-trip.order` | 14 + 14 |
| H2, I2 | Mixed nesting with the shortest lengths | `representation.length-form` | 4 + 4 |
| H3, I3 | Longer lengths of outermost elements at every length limit, with 9 and 126 count octets, and `04 81 01 aa` | `decode-encode.shortest` | 12 + 12 |
| H4, I4 | Longer lengths inside, also where the parent moves from 128 to 127, 256 to 255, and 65536 to 65535 content octets, and at depth 32 | `decode-encode.preserve`, `decode-encode.shortest` | 11 + 11 |
| J1, K1 | Empty sequence, order, equal elements, and empty contents | `round-trip.order` | 4 + 4 |
| J2, K2 | Both forms with and without children | `representation.length-form` | 5 + 5 |
| J3, K3 | Every combination of the forms at depth 2, and a sibling | `representation.length-form`, `end-of-contents.match` | 5 + 5 |
| J4, K4 | Lengths 127, 128, 255, 256, 65535, and 65536 of a primitive element, and the first four of a constructed one | `encode.length` | 10 + 10 |
| J5, K5 | Tag numbers 31, 128, and 2^64 | `encode.identifier` | 3 + 3 |
| J6, K6 | Opaque contents and zero octets | `element.contents`, `end-of-contents.match` | 2 + 2 |
| J7 | Longer lengths in the contents, and depth 32 | `encode.preserve` | 3 |
| K7 | Siblings at six levels, depth 32, and 100 children | `structure.children` | 4 |
| | | **Accepted** | **147** |

## Coverage targets of the lookups

Each case has a check for `lookup`, `strict`, `first` and one for `lookup`, `strict`, `all`, and cites the clauses of the
[lookup contract](../ber/lookup.md). The [assessment](ber-lookup-valid-input-assessment.md#required-coverage) (#132)
approved the targets with at least 59 cases, and #139 adds these:

| Target | Boundaries | Clauses | Cases |
| --- | --- | --- | ---: |
| L1 | Empty input | `sequence.empty`, `lookup.absent` | 1 |
| L2 | Identifier that does not occur | `lookup.absent` | 2 |
| L3 | One occurrence as the first, a middle, and the last element | `lookup.match` | 3 |
| L4 | Identifier that occurs only in descendants, up to depth 3 | `lookup.scope` | 3 |
| L5 | Outermost occurrence before, after, and around a descendant with the same identifier | `lookup.scope` | 3 |
| L6 | Several occurrences: adjacent, separated, equal, empty, constructed, and 100 | `lookup.first`, `lookup.all` | 8 |
| L7 | Identity: bit 6, class, common first octets, and tag numbers above 64 bits | `lookup.match`, `representation.query` | 8 |
| L8 | Selected constructed elements in both forms, empty, with children, and with mixed nesting | `representation.selected` | 5 |
| L9 | Octets equal to the query in contents, in a length, and next to end-of-contents octets | `lookup.scope`, `lookup.match` | 3 |
| L10 | Occurrences that differ in the form or the number of octets of their length | `representation.length-form` | 2 |
| | | **Accepted** | **38** |
| M1 | Each of the ten leaf reasons after a complete occurrence | `lookup.subject`, `lookup.reject` | 10 |
| M2 | Each of the ten leaf reasons with an identifier that does not occur | `lookup.accept`, `lookup.reject` | 10 |
| M3 | Defect that the flat decode accepts, before and after an occurrence | `structure.*`, `lookup.reject` | 4 |
| M4 | Defect in the only element with the queried identifier | `lookup.reject` | 3 |
| | | **Rejected** | **27** |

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
| Observation of the original length octets, and an exact copy of them | No request asks for them |
| Encoding with a chosen form or with longer lengths | The input states the form, and the length is always the shortest one |
| Round trips of an input that a step rejects | The single operations test the rejection |
| Inputs with contents of more than 65,536 octets | Case files are limited to 1 MiB, and no further length boundary fits |
| Nesting deeper than 32 | The format has no limit, so every depth would be arbitrary |
| Every combination of a tag boundary with a length boundary | The fields are independent. Each boundary is tested alone |
| Every combination of the two forms deeper than 3 | The rules for an element depend only on its own form and the innermost definite ancestor. C5 has every combination at depths 2 and 3 |
| Trailing data and lenient decoding | Not defined by the contract |
| Lookup and `valid-input` requests that are not registered | The [assessment](ber-lookup-valid-input-assessment.md#decision) states the reason for each one |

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
- The [consistency check](expectation-consistency.md) compares BER expectations only where
  the contracts determine the result without a decoder. The others have no counterpart.
