<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Fixed TLV normative contract

This document is the normative contract of the Fixed TLV domain. It defines
the Fixed TLV wire format, its format configuration, the strict decode
operation with the sequence view, the logical result of a decode, and the
rejection reasons. Test cases in `fixed/cases/` are judged against it.

The contract is implementation-neutral. Fixed TLV has no external
specification; this contract is its normative reference. No implementation,
including OpenTLV Core, defines what the format means. An implementation's
behavior can corroborate an expectation derived from this contract, but it
cannot establish or refute one, as described in the
[Corpus architecture](../docs/architecture.md#oracle-independence-and-provenance).

Each rule has a stable clause ID, such as `element.tag`. Assertions cite
these IDs in `clauses`. Everything in this document is normative except the
[examples](#examples) and the parts marked informative.

## Identity and editions

| Member | Value | Meaning |
| --- | --- | --- |
| `normative.standard.ref` | `urn:opentlv:corpus:standard:fixed:1` | Edition 1 of the Fixed TLV contract |
| `normative.standard.rules` | `flat` | The only rule set of edition 1: a sequence of elements whose values are opaque octets |

The `ref` names the contract and its edition. An edition fixes the
configuration members, the wire rules, the permitted requests, the accepted
result, the rejection reasons, and the clause IDs. Within an edition, a
clause ID keeps its meaning and is never reused for another rule.

A change that alters the expected result of any input, the meaning of a
clause, a configuration member, the result representation, or a reason code
needs a new edition with a new `ref`. The earlier edition stays registered,
and its cases keep referring to it. A clarification that changes none of
these keeps the edition.

Edition 1 is the approved implementation baseline (#9), as the
[contract approval](../docs/contract-approval.md) records. Its registry
entry never changes. Its payload schema,
`urn:opentlv:corpus:schema:fixed:1`, can receive compatible corrections, as
[schema compatibility](../docs/test-case-contract.md#schema-compatibility)
defines; an incompatible change needs a new edition.

This document defines edition 1. The
[keyed lookup contract](keyed-lookup.md) is the normative contract of edition
2, which adds lookup by tag as a separate operation and changes nothing in
edition 1.

The [strict encoding contract](strict-encoding.md) is the normative contract
of edition 3, which adds encoding of a complete sequence as a separate
operation and changes nothing in editions 1 and 2.

The [round-trip contract](round-trip.md) is the normative contract of edition
4, which adds round trips in both directions as separate operations and
changes nothing in editions 1 to 3.

The [valid-input lookup contract](valid-input-lookup.md) is the normative
contract of edition 5, which adds lookup by tag on input that is guaranteed to
be complete as separate requests and changes nothing in editions 1 to 4.

The [all-occurrences lookup contract](all-occurrences-lookup.md) is the
normative contract of edition 6, which adds lookup of every occurrence of a tag
as separate requests and changes nothing in editions 1 to 5.

The [valid-input sequence contract](valid-input-sequence.md) is the normative
contract of editions 7 and 8. Edition 7 adds decoding of a complete sequence on
input that is guaranteed to be complete, and edition 8 adds encoding of a
sequence in which every tag and value length is guaranteed to fit its field.
They are separate requests and change nothing in editions 1 to 6.

The registry names this document as the contract of all eight editions,
because it is the entry point of the domain.

## Configuration

A format configuration selects the tag and length fields. Every element of
a sequence uses the same configuration, and the wire carries no indicator of
widths or byte orders. A case states its configuration in
`normative.configuration`.

- **`configuration.tag`.** The tag field has a width of 1 through 8 octets
  and a byte order, big-endian or little-endian.
- **`configuration.length`.** The length field has a width of 1 through 8
  octets and a byte order, big-endian or little-endian.

The tag and length widths are independent of each other, and so are their
byte orders. Every combination is a valid configuration: 64 width pairs,
each with 4 byte-order pairs. At a width of 1 octet both byte orders
describe the same field; either may be stated.

```json
{
  "configuration": {
    "tag": { "width": 2, "byte_order": "little-endian" },
    "length": { "width": 2, "byte_order": "big-endian" }
  }
}
```

| Member | Value |
| --- | --- |
| `tag.width`, `length.width` | JSON integer from 1 through 8 |
| `tag.byte_order`, `length.byte_order` | `big-endian` or `little-endian` |

All four members are required, and no other member is defined.

## Wire format

A tag or length field holds an unsigned integer in base 256, one digit per
octet. In big-endian order the first octet on the wire is the most
significant; in little-endian order it is the least significant.

### Element

- **`element.layout`.** An element is a tag field, a length field, and a
  value, in that order, with no other octets between or around them. Its
  size is the tag width plus the length width plus the value length.
- **`element.tag`.** The tag is the unsigned integer that the tag field
  holds in the tag byte order. Every value from 0 through
  2^(8 × width) − 1 is valid. No tag value is reserved or has a special
  meaning, including zero and all ones.
- **`element.length`.** The length is the unsigned integer that the length
  field holds in the length byte order. Every value from 0 through
  2^(8 × width) − 1 is valid. It counts only the value octets.
- **`element.value`.** The value is exactly *length* octets. It is opaque:
  its content never affects decoding. A length of zero gives an empty value
  that occupies no octets.

### Sequence

- **`sequence.layout`.** A sequence is zero or more elements placed
  directly one after another. There is no padding, separator, alignment,
  count, or terminator. The order of the elements is significant, and tags
  can repeat, consecutively or not.
- **`sequence.empty`.** The empty sequence has no elements and occupies zero
  octets.

Every tag and length is valid at its width, so a field never has a
non-minimal or alternative form, and no octet pattern is treated as padding
or as an end marker. For example, with one-octet fields, `00 00` is one
element with tag `00` and an empty value.

## Decode

Edition 1 defines one request. Each assertion of a Fixed case uses exactly
these values; no other request value is defined for this edition.

| Member | Value |
| --- | --- |
| `request.operation` | `decode` |
| `request.strictness` | `strict` |
| `request.view` | `sequence` |

- **`decode.subject`.** The subject of a decode is the whole input, read as
  one sequence under the case configuration. It is not a single element:
  the input can hold zero, one, or many elements.
- **`decode.accept`.** The decode accepts the input if, and only if, the
  input is exactly the concatenation of zero or more complete elements. An
  empty input is accepted as the empty sequence. The result lists every
  element in input order.
- **`decode.reject`.** Otherwise the decode rejects the input. Every
  element before the first incomplete one is complete, so the input ends
  inside that last element, and the reason is determined by where it ends:

  | The input ends | Reason |
  | --- | --- |
  | With at least one but fewer than the tag width octets left at the start of an element | `truncated.header.tag` |
  | After a complete tag, with fewer than the length width octets left | `truncated.header.length` |
  | After a complete header, with fewer value octets left than the length declares | `truncated.value` |

  The declared length is compared with the remaining octets as exact
  integers. A length that exceeds the remaining input is `truncated.value`
  even if it is too large for an implementation to represent, for example
  2^64 − 1 in an eight-octet field.

A rejection has no partial result: elements decoded before the incomplete
one are not part of it. Each input therefore has exactly one expected
result, and a Fixed decode assertion does not need `one_of` alternatives.

`strict` means that the input is judged by exactly these rules. Edition 1
defines no lenient decoding. In particular, a decode never skips octets,
never accepts an incomplete final element, and never returns the elements
before an incomplete one as its result.

The procedure below is informative. It accepts and rejects the same inputs
as the clauses above, with the same reasons. *n* is the input size, *t* the
tag width, and *l* the length width.

1. Set the offset to 0.
2. If the offset equals *n*, accept with the elements found so far.
3. If fewer than *t* octets remain, reject with `truncated.header.tag`.
4. If fewer than *t* + *l* octets remain, reject with
   `truncated.header.length`.
5. Read the length *L*. If fewer than *t* + *l* + *L* octets remain, reject
   with `truncated.value`.
6. Record the element, advance the offset by *t* + *l* + *L*, and go to
   step 2.

## Representation

The input and the logical result use lossless JSON strings for every octet
string and tag. No JSON number holds a tag, a length, or octets, so values
up to 64 bits are exact in every JSON implementation.

- **`representation.octets`.** An octet string is lowercase hexadecimal with
  two digits per octet, in wire order. The empty string is zero octets.
- **`representation.tag`.** A tag is its integer value as lowercase
  hexadecimal, most significant octet first, with exactly two digits per
  octet of the configured tag width. Leading zeros are kept, and the form
  does not depend on the tag byte order: tag 167 at a width of 2 octets is
  `00a7` in either order.
- **`representation.result`.** An accepted decode is
  `{"outcome": "accept", "elements": [...]}`, where each element is
  `{"tag": <tag>, "value": <octets>}` in input order. It carries no reason,
  and an element carries no decoded length; the value determines it. A rejected decode is
  `{"outcome": "reject", "reason": <reason>}` and carries no elements.

The input of a case is `normative.input.octets`, an octet string. An
accepted result is compared by structural JSON equality, so two results are
equal exactly when they list the same tags and values in the same order.

This example states the normative part of a case with one assertion. The
[universal test case contract](../docs/test-case-contract.md) defines the
other members of a case and the form of assertion keys.

```json
{
  "normative": {
    "standard": {
      "ref": "urn:opentlv:corpus:standard:fixed:1",
      "rules": "flat"
    },
    "configuration": {
      "tag": { "width": 2, "byte_order": "little-endian" },
      "length": { "width": 2, "byte_order": "big-endian" }
    },
    "input": { "octets": "34120003aabbcc" },
    "assertions": [
      {
        "key": "decode",
        "request": { "operation": "decode", "strictness": "strict", "view": "sequence" },
        "clauses": ["element.tag", "element.length", "representation.tag"],
        "expect": {
          "result": {
            "outcome": "accept",
            "elements": [{ "tag": "1234", "value": "aabbcc" }]
          }
        }
      }
    ]
  }
}
```

## Rejection reasons

Edition 1 registers the reasons below. They describe where the input ends
and assume nothing about an implementation's API. An expected rejection
always names a leaf reason. The ancestors exist so that an implementation
that reports less detail, for example only that the input is truncated, can
still be matched by category.

| Reason | Parent | Meaning |
| --- | --- | --- |
| `truncated` | None | The input ends inside an element |
| `truncated.header` | `truncated` | The input ends inside the tag or length field |
| `truncated.header.tag` | `truncated.header` | The input ends inside the tag field |
| `truncated.header.length` | `truncated.header` | The input ends inside the length field |
| `truncated.value` | `truncated` | The input ends inside the value |

For an expected rejection, the verdict depends only on the outcome. Whether
the observed reason is exact, an ancestor, a mismatch, or unavailable is
reported separately and never turns a pass into a failure. An expected
acceptance also requires the observed elements to equal the expected ones.

## Other results

Only an input that breaks `decode.accept` is rejected. The following are
never format rejections and never count as a pass:

| Situation | Consumer result |
| --- | --- |
| The adapter does not support edition 1, a configuration (a width or byte order), or the request | Unsupported |
| The adapter lacks a capability that the assertion `requires` | Not applicable |
| The input exceeds a limit of the implementation | Unsupported |
| The implementation crashes, times out, or returns a malformed response | Error |

The format limits are the field widths of 1 through 8 octets and the value
length that a length field can hold, 2^(8 × width) − 1. The format places no
limit on the input size, the number of elements, or the number of repeated
tags. An implementation may impose smaller limits, such as a maximum input
size, element count, or native size. Exceeding one is an implementation
limit, not a property of the input, so the adapter reports it as
unsupported, not as a rejection. A declared length larger than the remaining
input is never an implementation limit; it is `truncated.value`.

An adapter that supports only some widths or byte orders declares that
support, and assertions with other configurations are unsupported for it.

Edition 1 registers no capabilities, so Fixed decode assertions omit
`requires`. An adapter executes every assertion whose configuration and
request it supports, unless the input exceeds an implementation limit. Both
exceptions are unsupported, as described above, never not applicable.
Reporting rejection reasons is not a capability: an adapter that reports
none still executes those assertions, and its reason match is unavailable.

## Not part of edition 1

Edition 1 defines none of the following. A case cannot request them, and
an implementation's behavior for them is outside this contract.

- Operations other than decode, such as encode or round trip, and views
  other than `sequence`. The [keyed lookup contract](keyed-lookup.md) defines
  lookup by tag for edition 2, and the
  [strict encoding contract](strict-encoding.md) defines encode for edition 3.
  The [round-trip contract](round-trip.md) defines round trips for edition 4.
  The [valid-input lookup contract](valid-input-lookup.md) defines lookup on
  guaranteed valid input for edition 5.
  The [all-occurrences lookup contract](all-occurrences-lookup.md) defines
  lookup of every occurrence for edition 6.
  The [valid-input sequence contract](valid-input-sequence.md) defines decode on
  guaranteed valid input for edition 7, and encode for edition 8.
- Interpretation of values, such as nested elements, constructed tags,
  typed values, or character strings. A value that resembles an element is
  still opaque octets.
- Encoding constraints from other TLV families, such as minimal lengths,
  indefinite lengths, end-of-contents markers, or tag classes.
- Rejection of trailing data. The octets after a complete element are the
  next element, and decoding exactly one element is not a defined request.
- Lenient decoding, partial results, or recovery after an incomplete
  element.

## Examples

These examples are informative. A configuration is written as tag width and
byte order, then length width and byte order, with BE for big-endian and LE
for little-endian. Input octets are spaced by field for reading.

| Configuration | Input | Expected result | Clauses shown |
| --- | --- | --- | --- |
| 1 BE, 1 BE | (empty) | Accept, no elements | `sequence.empty` |
| 1 BE, 1 BE | `10 01 ab` `20 00` | Accept: `10`/`ab`, `20`/(empty) | `sequence.layout`, `element.value` |
| 1 BE, 1 BE | `00 00` | Accept: `00`/(empty) | `element.tag` |
| 1 BE, 1 BE | `10 01 ab` `10 01 cd` | Accept: `10`/`ab`, `10`/`cd` | `sequence.layout` |
| 2 BE, 2 LE | `12 34 03 00 aa bb cc` | Accept: `1234`/`aabbcc` | `element.length` |
| 2 LE, 2 BE | `34 12 00 03 aa bb cc` | Accept: `1234`/`aabbcc` | `element.tag`, `representation.tag` |
| 3 LE, 3 LE | `a7 00 00 01 00 00 ff` | Accept: `0000a7`/`ff` | `element.tag`, `element.length` |
| 2 BE, 1 BE | `12 34 01 ab` `56` | Reject, `truncated.header.tag` | `decode.reject` |
| 1 BE, 1 BE | `10 01 ab` `20` | Reject, `truncated.header.length` | `decode.reject` |
| 1 BE, 1 BE | `10 01 ab` `30 02 cd` | Reject, `truncated.value` | `decode.reject` |
| 1 BE, 8 BE | `10 ff ff ff ff ff ff ff ff 00` | Reject, `truncated.value` | `decode.reject` |

## Registry entries

The shared registry records these identities for edition 1, in the
[registry](../docs/test-case-contract.md#registry) format of the universal
test case contract.

| Kind | Entries |
| --- | --- |
| Normative contract edition | `urn:opentlv:corpus:standard:fixed:1` with the rule set `flat`, the request `decode`, `strict`, `sequence`, the clause IDs of this document, and the payload schema `urn:opentlv:corpus:schema:fixed:1` |
| Case ID namespace | `fixed.flat`, for conformance cases with the rule set `flat` |
| Rejection reasons | `truncated`, `truncated.header`, `truncated.header.tag`, `truncated.header.length`, `truncated.value` |
| Capabilities | None |
