<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# BER-TLV normative contract

This document is the normative contract of the BER-TLV domain. It defines the
framing of BER encodings: identifier octets, length octets, contents, and
end-of-contents octets. It also defines the strict decode with the sequence view,
its logical result, and its rejection reasons. Test cases in `ber/cases/` are judged
against it.

The format rules follow [Recommendation ITU-T X.690 (02/2021)][X.690], clauses 8.1.2
to 8.1.5. The reserved tag comes from [Recommendation ITU-T X.680 (02/2021)][X.680],
clause 8.4. This contract states the rules in its own words, and the
[source clauses](#source-clauses) map each one to the Recommendation. If a format rule
here contradicts X.690, this contract is wrong. The operation, the result, and the
reasons are defined only here, because X.690 defines encodings and not decoders.

The contract is implementation-neutral. No implementation, including OpenTLV Core,
defines what the format means. An implementation's behavior can corroborate an
expectation, but it cannot establish or refute one, as described in the
[Corpus architecture](../docs/architecture.md#oracle-independence-and-provenance).

Each rule has a stable clause ID, such as `length.long`. Assertions cite these IDs in
`clauses`. Everything in this document is normative except the [examples](#examples),
the [source clauses](#source-clauses), and the parts marked informative.

## Identity and requests

| Member | Value | Meaning |
| --- | --- | --- |
| `normative.standard.ref` | `urn:opentlv:corpus:standard:ber` | The BER-TLV format |
| `normative.standard.rules` | `framing` | The only rule set: the framing of encodings, with opaque primitive contents |

The registry lists ten requests, and no case can use another one:

| Request | Result | Defined in |
| --- | --- | --- |
| `decode`, `strict`, `sequence` | The outermost elements | [Decode](#decode) |
| `decode`, `strict`, `tree` | Every element, nested | [Structural decode](structural-decode.md) |
| `encode`, `strict`, `sequence` | The octets of flat elements | [Encoding](encoding.md#view-sequence) |
| `encode`, `strict`, `tree` | The octets of nested elements | [Encoding](encoding.md#view-tree) |
| `decode-encode`, `strict`, `sequence` or `tree` | The octets after a decode and an encode | [Round trips](round-trip.md) |
| `encode-decode`, `strict`, `sequence` or `tree` | The elements after an encode and a decode | [Round trips](round-trip.md) |
| `lookup`, `strict`, `first` or `all` | The first or every outermost element with an identifier, nested | [Lookup](lookup.md) |

The [request matrix](../docs/ber-coverage-matrix.md#request-matrix) also lists the requests
that are deferred or excluded. They have no effect unless they are registered.

A registered request never changes its meaning, as the
[universal contract](../docs/test-case-contract.md#operations) defines.

## Configuration

BER framing has no parameters, so `normative.configuration` is the empty object:

```json
{ "configuration": {} }
```

Limits of an implementation, such as a greatest nesting depth, are never part of a
configuration. See [format rules and implementation limits](#format-rules-and-implementation-limits).

## Format rules

Bit 8 is the most significant bit of an octet, and bit 1 the least significant one.
Octets are written in hexadecimal. X.690 calls an element an *encoding*.

### Identifier octets

- **`identifier.class`.** Bits 8 and 7 of the first identifier octet are the class:
  `00` universal, `01` application, `10` context-specific, and `11` private.
- **`identifier.form`.** Bit 6 of the first identifier octet is 0 for a primitive
  element and 1 for a constructed one.
- **`identifier.low`.** A tag number from 0 through 30 has exactly one identifier
  octet, whose bits 5 to 1 are the number.
- **`identifier.high`.** A tag number from 31 has a leading octet, in which bits 5 to 1
  are all ones, and one or more subsequent octets. Bit 8 of each subsequent octet is 1,
  except in the last one, where it is 0. Bits 7 to 1 of the subsequent octets are the
  digits of the number in base 128, most significant first. The first digit is not
  zero. The number has no upper limit.
- **`identifier.reserved`.** The number 0 of the universal class is reserved for the
  encoding rules. No element has it, in primitive or constructed form.

Every tag number has therefore exactly one valid form for a class and a bit 6. The
form `9f 1c` is invalid, because the number 28 belongs in one octet.

### Length octets

- **`length.short`.** A first length octet from `00` through `7f` is the whole length
  field. Its value is the number of content octets, from 0 through 127.
- **`length.long`.** A first length octet from `81` through `fe` announces 1 through 126
  subsequent octets, as the value of its bits 7 to 1. These count octets are the number
  of content octets, an unsigned integer with the most significant octet first. Any
  number of leading zero octets is valid, and so is a number that would fit the short
  form or fewer octets.
- **`length.reserved`.** The first length octet `ff` is not permitted.
- **`length.indefinite`.** The first length octet `80` is the whole length field and
  states no number. End-of-contents octets end the element. Only a constructed element
  can have this form.

`length.short` and `length.long` together are the *definite* form.

### End-of-contents octets

- **`end-of-contents.octets`.** The end-of-contents octets are `00 00`. An element with
  the indefinite form has them directly after its contents, and an element with the
  definite form has none.
- **`end-of-contents.match`.** The contents of an element with the indefinite form are
  zero or more complete elements, directly one after another. A position before,
  between, or after these elements is a *child boundary*. At a child boundary, an octet
  `00` starts the end-of-contents octets of the innermost open element, and any other
  octet starts the next child. Zero octets at any other position never end an element.

### Element

- **`element.layout`.** An element is its identifier octets, its length octets, its
  contents, and, for the indefinite form only, its end-of-contents octets, in that
  order, with no other octets between them.
- **`element.contents`.** The contents of the definite form are exactly as many octets as
  the length states. They are opaque: in a primitive and in a constructed element, they
  never affect a request with the view `sequence`. The contents of the indefinite form
  are the octets between the length octet and the element's own end-of-contents octets.
  They include the end-of-contents octets of its descendants, but never its own.
- **`element.extent`.** The extent of an element is all of its octets, from the first
  identifier octet through the last content octet or, for the indefinite form, through
  its own end-of-contents octets. The next element starts directly after it.

### Sequence

- **`sequence.layout`.** A sequence is zero or more elements placed directly one after
  another. There is no padding, separator, count, or terminator. The order is
  significant, and identifiers can repeat.
- **`sequence.empty`.** The empty sequence has no elements and occupies zero octets.

X.690 defines the encoding of one value. A sequence of adjacent encodings at the
outermost level is a definition of this contract.

## Decode

| Member | Value |
| --- | --- |
| `request.operation` | `decode` |
| `request.strictness` | `strict` |
| `request.view` | `sequence` |

- **`decode.subject`.** The subject is the whole input, read as one sequence. Nothing
  about the input is guaranteed.
- **`decode.scan`.** The decode is flat: it returns the outermost elements only. After a
  definite length, it uses the number of content octets and does not examine the
  contents. To find the end of an element with the indefinite form, it reads the
  identifier and length octets of each child. It skips the contents of a definite child
  without examining them, and reads an indefinite child in the same way.
- **`decode.accept`.** The decode accepts the input if, and only if, the input is exactly
  the concatenation of zero or more complete elements under this scan. The result lists
  every outermost element in input order.
- **`decode.reject`.** Otherwise the decode rejects the input. The octets are read in wire
  order, and the reason is that of the first condition below that the octets read so far
  establish. The same conditions apply to an outermost element and to a child that the
  scan reads:

  | Condition | Reason |
  | --- | --- |
  | The input ends before the last identifier octet of an element that has started | `truncated.header.tag` |
  | The first digit of a high tag number is zero, or the whole number is at most 30 | `malformed.tag.non-minimal` |
  | The identifier is `00` or `20`, except where `00` starts end-of-contents octets | `malformed.tag.reserved` |
  | The input ends before the first length octet or before the last count octet | `truncated.header.length` |
  | The first length octet is `ff` | `malformed.length.reserved` |
  | The first length octet is `80`, and the element is primitive | `malformed.length.indefinite-primitive` |
  | The definite length is greater than the number of octets left in the input | `truncated.value` |
  | The input ends at a child boundary of an open element, or directly after an octet `00` at a child boundary | `truncated.end-of-contents` |
  | At a child boundary of an open element, `00` is followed by another octet than `00` | `malformed.end-of-contents` |

  A length is compared with the remaining octets as an exact integer, whatever its size.

A rejection has no partial result: elements before the defect are not part of it. Each
input has exactly one expected result, so a decode assertion never uses `one_of`.

Reading in wire order means that a defect in the octets that are present is reported
even if the field is also incomplete. `1f 80` is `malformed.tag.non-minimal`, and `1f 81`
is `truncated.header.tag`.

### Flat and structural validity

An accepted flat decode says nothing about the contents of a definite element.
`30 03 04 02 aa` is accepted, because the outer element has its three content octets. Its
child states two content octets, and only one is left, so it is not a valid structure. The
[structural decode](structural-decode.md) rejects it. Both verdicts are correct, because they
answer different questions.

The indefinite form differs: its end can only be found by reading the children, so a
defect in the header of such a child rejects the input also in the flat view.

### Procedure

This procedure is informative. It accepts and rejects the same inputs as the clauses
above, with the same reasons. It keeps the number of open elements with the indefinite
form, which is 0 at the start.

1. If no octets are left: accept if no element is open, and otherwise reject with
   `truncated.end-of-contents`.
2. If an element is open and the next octet is `00`: reject with
   `truncated.end-of-contents` if it is the last octet, and with
   `malformed.end-of-contents` if the octet after it is not `00`. Otherwise close the
   innermost open element and go to step 1.
3. Read the identifier. Reject it with `truncated.header.tag`,
   `malformed.tag.non-minimal`, or `malformed.tag.reserved`.
4. Read the length. Reject it with `truncated.header.length`,
   `malformed.length.reserved`, or `malformed.length.indefinite-primitive`.
5. For the indefinite form, open the element and go to step 1.
6. For the definite form, reject with `truncated.value` if fewer octets are left than the
   length states. Otherwise skip them and go to step 1.

An element that starts or ends while no other element is open is an element of the
result.

## Representation

- **`representation.octets`.** An octet string is lowercase hexadecimal with two digits
  per octet, in wire order. The empty string is zero octets.
- **`representation.identifier`.** An identifier is the octet string of all its identifier
  octets, including the class, bit 6, and every octet of a high tag number.
- **`representation.length-form`.** The form of the length is the string `definite` or
  `indefinite`. The short and the long form are both `definite`, and so is a long form
  with leading zero octets.
- **`representation.result`.** An accepted decode is
  `{"outcome": "accept", "elements": [...]}`, where each element is
  `{"identifier": <octets>, "length_form": <form>, "contents": <octets>}` in input order.
  A rejected decode is `{"outcome": "reject", "reason": <reason>}`.

The input of a case is `normative.input.octets`, an octet string. Results are compared by
structural JSON equality.

```json
{
  "normative": {
    "standard": { "ref": "urn:opentlv:corpus:standard:ber", "rules": "framing" },
    "configuration": {},
    "input": { "octets": "30800402000000000500" },
    "assertions": [
      {
        "key": "decode",
        "request": { "operation": "decode", "strictness": "strict", "view": "sequence" },
        "clauses": ["end-of-contents.match", "element.extent", "representation.result"],
        "expect": {
          "result": {
            "outcome": "accept",
            "elements": [
              { "identifier": "30", "length_form": "indefinite", "contents": "04020000" },
              { "identifier": "05", "length_form": "definite", "contents": "" }
            ]
          }
        }
      }
    ]
  }
}
```

The result states no value that other members determine:

- **Class, form, and tag number** follow from the identifier. The octets are exact for
  every tag number, also above 2^64 − 1.
- **A definite length** follows from the contents.
- **The extent** is not a member. The input is accepted only as a whole, so a wrong extent
  changes the next element, or leaves octets that are read as another element. For
  example, a decoder that does not consume the end-of-contents octets of the last element
  finds the reserved tag.
- **The length octets** are not a member, so a decoder does not have to keep them. The
  difference between `81 01` and `01` is not observable with this request.

### Numbers

No member of this request is a JSON number. These rules apply to every later request that
states a tag number or a length:

- The value is a string with the decimal digits of the integer, without a sign or leading
  zeros. It has no upper limit, so 2^53, 2^64 − 1, and 2^64 are all exact.
- The indefinite form is stated only by `length_form`. No number, empty string, or missing
  member stands for it, so it never equals a length such as 2^64 − 1.
- A request that has such a member registers its own `representation` clause for it.

## Rejection reasons

An expected rejection always names a leaf reason. The ancestors exist so that an
implementation that reports less detail can still be matched by category. For an expected
rejection, the verdict depends only on the outcome, and the reason match is
[reported separately](../docs/test-case-contract.md#expectations).

| Reason | Parent | Meaning for BER |
| --- | --- | --- |
| `truncated` | None | The input ends inside an element |
| `truncated.header` | `truncated` | The input ends inside the identifier or length octets |
| `truncated.header.tag` | `truncated.header` | The input ends inside the identifier octets |
| `truncated.header.length` | `truncated.header` | The input ends inside the length octets |
| `truncated.value` | `truncated` | The input ends inside the contents of a definite element |
| `truncated.end-of-contents` | `truncated` | The input ends where the end-of-contents octets of an open element are incomplete or missing |
| `malformed` | None | The octets of a field break a rule of the format |
| `malformed.tag` | `malformed` | The identifier octets break a rule |
| `malformed.tag.non-minimal` | `malformed.tag` | The identifier is not the shortest form of its tag number |
| `malformed.tag.reserved` | `malformed.tag` | The tag is the number 0 of the universal class |
| `malformed.length` | `malformed` | The length octets break a rule |
| `malformed.length.reserved` | `malformed.length` | The first length octet is `ff` |
| `malformed.length.indefinite-primitive` | `malformed.length` | A primitive element has the indefinite form |
| `malformed.end-of-contents` | `malformed` | The first end-of-contents octet is not followed by the second one |

The five reasons `truncated`, `truncated.header`, `truncated.header.tag`,
`truncated.header.length`, and `truncated.value` are shared with Fixed TLV and keep their
meaning. For BER, the tag field is the identifier octets, and the value is the contents.

The structural decode and the [lookups](lookup.md#rejection-reasons) have one
[more reason](structural-decode.md#rejection-reasons), `nesting`. It is never expected for the view `sequence`. The flat encode has the only reason
[`invalid-contents`](encoding.md#rejection-reasons), and a round trip only the observed reasons of
[`round-trip`](round-trip.md#failures).

## Format rules and implementation limits

An implementation that cannot process a valid input because of its size does not reject
it. The adapter reports it as unsupported:

| Situation | Consumer result |
| --- | --- |
| The adapter does not support the format or the request | Unsupported |
| A valid input exceeds a limit of the implementation: identifier octets, count octets, content octets, open elements, number of elements, or input size | Unsupported |
| The implementation rejects a valid input for another reason, for example because it requires the shortest length or does not implement the indefinite form | A rejection, which fails the check |
| The implementation crashes, times out, or returns a malformed response | Error |

These are format rules and never implementation limits:

- **Leading zero count octets are valid.** Requiring the shortest length is a rule of
  other encoding rules, such as DER.
- **A long identifier is valid.** A tag number above 2^64 − 1 is a limit only if the
  implementation cannot return the identifier octets. The request never asks for the
  number, so failing to convert it is no reason to reject the element.
- **A definite length that is greater than the remaining input is always
  `truncated.value`.** This includes lengths that no native integer can hold. An adapter
  whose implementation reports an overflow for such an input reports a rejection, because
  the element is incomplete at any size.

The format itself limits only the number of count octets, to 126, and with it the length,
to 2^1008 − 1. It does not limit identifiers, nesting, the number of elements, or the
input size.

No capability is registered, so assertions omit `requires`. An implementation without the
indefinite form does not implement this request and does not declare it.

## Not part of this contract

- **Values.** Types, character strings, and every rule of X.690 from clause 8.2 on. In
  particular, no rule links a universal tag number to the primitive or constructed form.
- **Other encoding rules and profiles.** DER, CER, EMV, and protocols that use BER.
- **Structural validity** with the view `sequence`. Only the
  [structural decode](structural-decode.md) examines the contents of a definite element.
- **Lenient decoding**, partial results, recovery, and trailing data. Octets after a
  complete element are the next element.
- **Encoding and round trips**, which have their [own](encoding.md) [documents](round-trip.md).
- **Lookup**, which has its [own document](lookup.md).
- **Other lookups and `valid-input` requests**, which are not registered. An
  [assessment](../docs/ber-lookup-valid-input-assessment.md) records why each one is deferred or excluded.

## Adding a request

A later request extends this format. It needs no other schema file and no number:

1. **Contract.** Define the input, the guarantee, the result, the reasons, and the
   applicability in a document in `ber/`, and list the request in
   [identity and requests](#identity-and-requests). New rules get new clause IDs. The
   existing clauses and the decode above keep their meaning.
2. **Payload schema.** Extend `schemas/ber.schema.json`: a constant for the request in
   `request` and `distinct_requests`, a condition for the input of a new operation, and a
   condition for the result in `assertion`. Reuse the definitions `octets`, `identifier`,
   and `length_form`. The file stays the only one of the format, and every existing case
   stays valid.
3. **Registry.** Add the request with its own clauses, reasons, and capabilities, and add
   new reasons. A new child of an existing reason does not affect this request, because the
   leaves are decided for each request.
4. **Checks.** Add fixtures, and for a `valid-input` request the check of its guarantee, as
   described in [maintaining the check](../docs/integrity.md#maintaining-the-check).

Support for one request never implies support for another. This is an
[addition](../docs/test-case-contract.md#compatibility-of-a-change), so a consumer of the
existing requests is not affected.

## Examples

These examples are informative. Input octets are spaced by field for reading. In the
results, an element is written as identifier/contents, and `*` marks the indefinite form.

| Input | Expected result | Clauses shown |
| --- | --- | --- |
| (empty) | Accept, no elements | `sequence.empty` |
| `04 01 aa` `04 00` | Accept: `04`/`aa`, `04`/(empty) | `sequence.layout`, `length.short` |
| `5f1f 00` | Accept: `5f1f`/(empty) | `identifier.high` |
| `80 00` | Accept: `80`/(empty) | `identifier.reserved`, `identifier.class` |
| `04 8101 aa` | Accept: `04`/`aa` | `length.long` |
| `30 03 0402aa` | Accept: `30`/`0402aa` | `element.contents` |
| `30 80 0000` | Accept: `30`*/(empty) | `length.indefinite` |
| `30 80 04020000 0000` `05 00` | Accept: `30`*/`04020000`, `05`/(empty) | `end-of-contents.match` |
| `30 80 a0800000 0000` | Accept: `30`*/`a0800000` | `element.contents` |
| `1f81` | Reject, `truncated.header.tag` | `decode.reject` |
| `9f1c 00` | Reject, `malformed.tag.non-minimal` | `identifier.low` |
| `00 00` | Reject, `malformed.tag.reserved` | `identifier.reserved` |
| `04 8201` | Reject, `truncated.header.length` | `length.long` |
| `04 ff` | Reject, `malformed.length.reserved` | `length.reserved` |
| `04 80 0000` | Reject, `malformed.length.indefinite-primitive` | `length.indefinite` |
| `04 02 aa` | Reject, `truncated.value` | `element.contents` |
| `30 80 0401aa` | Reject, `truncated.end-of-contents` | `end-of-contents.octets` |
| `30 80 0001` | Reject, `malformed.end-of-contents` | `end-of-contents.octets` |

## Source clauses

This mapping is informative.

| Clause ID | X.690 (02/2021) |
| --- | --- |
| `identifier.class` | 8.1.2.2 a), 8.1.2.4.1 a), Table 1 |
| `identifier.form` | 8.1.2.5 |
| `identifier.low` | 8.1.2.2 |
| `identifier.high` | 8.1.2.4 |
| `identifier.reserved` | X.680, 8.4 and Table 1; X.690, 8.1.5, note |
| `length.short` | 8.1.3.3, 8.1.3.4 |
| `length.long` | 8.1.3.3, 8.1.3.5 with note 2 |
| `length.reserved` | 8.1.3.5 c) |
| `length.indefinite` | 8.1.3.2, 8.1.3.6 |
| `end-of-contents.octets` | 8.1.1.2, 8.1.3.6.2, 8.1.5 |
| `end-of-contents.match` | 3.2, 8.1.3.6, 8.1.5. X.690 states no procedure. The rule follows because the contents of a constructed encoding are complete encodings, and none of them starts with `00` |
| `element.layout` | 8.1.1.1, 8.1.1.2 |
| `element.contents` | 8.1.3.3, 8.1.4. Not examining definite contents is a definition of this contract |
| `element.extent` | 8.1.1.1 |
| `sequence.*`, `decode.*`, `representation.*` | None: defined by this contract |

## Registry entries

| Kind | Entries |
| --- | --- |
| Format | `urn:opentlv:corpus:standard:ber` with the rule set `framing`, the requests `decode`, `strict`, `sequence`, with the 24 clause IDs of this document, and `decode`, `strict`, `tree`, with the 27 clause IDs that the [structural decode](structural-decode.md) defines or uses, the six requests of the [encoding](encoding.md) and the [round trips](round-trip.md) and the two [lookups](lookup.md), whose clause IDs `registry.json` lists, and the payload schema `urn:opentlv:corpus:schema:ber` |
| Case ID namespace | `ber.framing`, for conformance cases with the rule set `framing` |
| Rejection reasons | The 14 reasons in [rejection reasons](#rejection-reasons), of which 9 are leaves, `nesting` only for the decode with the view `tree` and the lookups, `invalid-contents` only for the flat encode, and the three reasons of `round-trip` for the round trips |
| Capabilities | None |

[X.690]: https://www.itu.int/rec/T-REC-X.690-202102-I/en
[X.680]: https://www.itu.int/rec/T-REC-X.680-202102-I/en
