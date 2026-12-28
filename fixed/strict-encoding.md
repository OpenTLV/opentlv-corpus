<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Fixed TLV strict encoding contract

This document is the normative contract of strict sequence encoding in the
Fixed TLV domain: given an ordered sequence of tags and values, which octets
an encoder produces, and when it rejects the sequence. It defines edition 3
of the [Fixed TLV contract](README.md), which adds encoding beside the strict
decode of edition 1 and the [keyed lookup](keyed-lookup.md) of edition 2 and
changes nothing in either.

The contract is implementation-neutral. No library API or observed output
defines what an encoding is. Everything in this document is normative except
the [examples](#examples), the [decisions](#decisions), and the parts marked
informative.

## Identity and status

| Member | Value |
| --- | --- |
| `normative.standard.ref` | `urn:opentlv:corpus:standard:fixed:3` |
| `normative.standard.rules` | `flat`, with the same meaning as in edition 1 |
| Payload schema | `urn:opentlv:corpus:schema:fixed:3` |

The requests, clauses, reasons, and capabilities of a registered edition
[never change](../docs/test-case-contract.md#registry), so encoding cannot be
added to edition 1 or 2. Edition 3 defines only the encode request, and no
case of another edition moves to it.

Edition 3 is defined here (#66) and registered (#67). Its requests, clauses,
reasons, and capabilities are therefore fixed. The registry names
`fixed/README.md`, the entry point of the domain, as its contract; that
document refers to this one for edition 3.
[Strict encoding compatibility](../docs/strict-encoding-compatibility.md)
describes how consumers handle the edition.

### Rules taken from edition 1

Edition 3 uses these clauses of edition 1 with the same IDs and meaning:

- `configuration.tag` and `configuration.length`
- `element.layout`, `element.tag`, `element.length`, and `element.value`
- `sequence.layout` and `sequence.empty`
- `representation.octets` and `representation.tag`

The widths and byte orders of the tag and length fields are therefore
independent of each other. Edition 3 does not include the `decode.*` clauses,
`representation.result`, or the `truncated` reasons, which describe reading
octets.

## Request

An encode has two inputs: a format configuration and a logical sequence.

| Member | Value |
| --- | --- |
| `configuration` | As in edition 1 |
| `input.elements` | The whole logical sequence, as an array of elements |
| `request.operation` | `encode` |
| `request.strictness` | `strict` |
| `request.view` | `sequence` |

- **`encode.subject`.** The subject of an encode is the whole of
  `input.elements` under the case configuration. It holds zero, one, or many
  elements. Each element is a tag, which is a nonnegative integer, and a
  value, which is a string of zero or more opaque octets.
- **`representation.sequence`.** `input.elements` lists every element in
  sequence order as `{"tag": <tag>, "value": <octets>}`. The value has the
  form that `representation.octets` defines. A tag that the configured field
  can hold has the form that `representation.tag` defines. An element has no
  other member: it never states a length, and the input never states wire
  octets.
- **`representation.overflow`.** A tag that the configured field cannot hold
  is written as lowercase hexadecimal, most significant octet first, with the
  fewest whole octets that hold it. It always has more octets than the tag
  width, and its first octet is not `00`. For a width of 1 octet, 256 is
  `0100`.

Every tag therefore has exactly one form under a configuration, which does
not depend on the tag byte order. The form is not the wire form of the tag.

## Result

An encode has one of two results:

| Result | Representation |
| --- | --- |
| The sequence was encoded | `{"outcome": "accept", "octets": <octets>}` |
| The sequence was rejected | `{"outcome": "reject", "reason": <reason>}` |

- **`encode.length`.** The length of an element is the number of octets of
  its value. It is derived from the value alone and counts neither the tag
  nor the length field.
- **`encode.accept`.** An encode accepts the sequence if, and only if, the
  tag of every element is at most 2^(8 × tag width) − 1 and the length of
  every element is at most 2^(8 × length width) − 1. The empty sequence is
  always accepted.
- **`encode.octets`.** The octets of an accepted sequence are the elements in
  the layout of `element.layout` and `sequence.layout`. Each tag field holds
  the tag, and each length field the derived length, as an unsigned integer
  at the full configured width in the byte order of that field, padded with
  zero octets where the integer needs fewer. The value octets follow
  unchanged. Nothing else is written.
- **`encode.order`.** Every element of the sequence is encoded exactly once,
  in sequence order. Elements are never sorted, merged, replaced, or dropped,
  whether equal tags are adjacent or separated and whether their values are
  equal or not.
- **`encode.reject`.** Any other sequence is rejected as a whole. The reason
  names the first field in wire order that cannot hold its integer: elements
  are considered in sequence order, and in each element the tag before the
  length.

  | The first field that cannot hold its integer | Reason |
  | --- | --- |
  | A tag field | `unrepresentable.tag` |
  | A length field | `unrepresentable.length` |

  An integer is never truncated, wrapped, saturated, or written at another
  width to make it fit.
- **`representation.encoded`.** `octets` is always present in an acceptance
  and holds the whole encoded sequence as an octet string in wire order. The
  empty string is the encoding of the empty sequence. An acceptance has no
  other member. A rejection carries no octets, not even those of the elements
  before the rejected one.

Fixed TLV has no alternative form of a tag, a length, or a sequence, so each
subject has exactly one correct result. An encode assertion always uses
`result`, never `one_of`.

## Rejection reasons

Edition 3 defines the reasons below. They describe the logical sequence and
the configuration and assume nothing about an implementation's API. An
expected rejection always names a leaf reason.

| Reason | Parent | Meaning |
| --- | --- | --- |
| `unrepresentable` | None | The configured fields cannot hold the sequence |
| `unrepresentable.tag` | `unrepresentable` | A tag is greater than its field can hold |
| `unrepresentable.length` | `unrepresentable` | A value has more octets than its length field can state |

As in edition 1, the verdict of an expected rejection depends only on the
outcome. The reason match is reported separately, so an encoder that checks
the fields in another order still passes.

### Representation boundaries

| Field width in octets | Greatest tag or length | Smallest rejected |
| ---: | --- | --- |
| 1 | 255 | 256 |
| 2 | 65535 | 65536 |
| *w* | 2^(8*w*) − 1 | 2^(8*w*) |

The tag boundary depends only on the tag width, and the length boundary only
on the length width. No other property causes a rejection: tag zero, all
ones, empty values, repeated tags, unsorted tags, and any value content are
all representable.

This note is informative. A tag overflow can be stated at every width,
because a tag is a short string. A length overflow needs the value itself, so
it is practical only at small widths: a three-octet length field overflows at
16777216 value octets. The [file size limit](../docs/development.md#checks)
of this repository does not permit such a case.

## Invalid documents, rejections, and other results

An invalid document is a defect of the Corpus. It is never executed, and it
is not a test of rejection. A sequence that the configured fields cannot hold
is a valid input with an expected rejection:

| `input.elements` holds, with a one-octet tag field | Classification |
| --- | --- |
| Tag `ff` | Valid; representable |
| Tag `0100` | Valid; rejected with `unrepresentable.tag` |
| Tag `00ff`, `f`, `FF`, a number, or an empty string | Invalid document; not the form of any tag |
| A value with an odd number of digits, or with uppercase digits | Invalid document |
| An element without a tag or a value, or with another member, such as `length` | Invalid document |

Only a sequence that breaks `encode.accept` is a format rejection. Consumers
keep all other situations distinct from it:

| Situation | Consumer result |
| --- | --- |
| The adapter does not support edition 3, the configuration, or the request | Unsupported |
| The sequence exceeds a limit of the implementation, such as a native tag type or a maximum output size | Unsupported |
| The implementation crashes, times out, or returns a malformed response | Error |
| The implementation produces octets that differ from the expected ones in any way | Fail |
| The implementation produces octets for an unrepresentable sequence, or rejects a representable one | Fail |

- **Limits are stated, not inferred.** A limit is a property that the
  implementation specifies, by its documentation or its design, for example a
  maximum value size. It never depends on the expected result or on the
  outcome of a check. A refusal that no such limit explains is a rejection.
- **The field boundary is not a limit.** An implementation that refuses a
  value because the length field cannot state its size, or a tag because the
  tag field cannot hold it, rejects the sequence. This is not unsupported.
- **A tag outside the native type.** If the interface of the implementation
  cannot take a tag at all, for example because its tag type has as many
  octets as the field, the sequence exceeds an implementation limit. The
  adapter reports it as unsupported. It never narrows the tag to pass it, and
  it never reports a rejection that the implementation did not make.
- **Output space.** The adapter provides enough space for the output. A
  refusal because of insufficient space is never a rejection.

## Applicability

The registered request is the capability declaration for encoding. Edition 3
defines no capabilities, so its assertions omit `requires`. Support for
encoding is declared independently of decode and lookup, with its own
configurations: an implementation can support any of them without the others.

- **Complete sequences.** An implementation supports the request only if its
  interface is specified to take an ordered sequence that can repeat a tag.
  One that is specified to keep one value for each tag, or to order elements
  by tag, does not support it. One that is specified to encode every element
  in the given order, but drops or reorders one, supports the request and
  fails the check.
- **Distinguishable results.** An implementation supports the request only if
  its interface can tell an encoding, including an empty one, from a
  rejection. How it signals them does not matter. One that has a way to
  reject, but wraps or truncates instead, supports the request and fails the
  check.
- **Observe the implementation's encoder.** The octets come from the
  implementation. An adapter can combine the implementation's own calls, such
  as one append for each element to the same output. It passes each value with
  its actual size and every element in order. It does not write, join,
  reorder, or correct encoded octets itself, and it does not check the
  sequence on behalf of the implementation.
- **No partial success.** If the implementation rejects any element, the
  adapter reports a rejection, even if octets of earlier elements were
  already written. An implementation that reports success with only some of
  the elements fails the check.
- **Oracle-blind.** The adapter receives the standard, the configuration,
  `input.elements`, and the request, as the
  [consumer contract](../docs/architecture.md#consumer-contract) defines. It
  never receives the expected octets or reason, or whether the sequence is
  representable.

## Relation to other operations

| Operation | Input | Accepted result | Defined by |
| --- | --- | --- | --- |
| `decode`, `strict`, `sequence` | Wire octets | The complete sequence | [Edition 1](README.md#decode) |
| `lookup`, `strict`, and a view | Wire octets and a queried tag | At most one value | [Edition 2](keyed-lookup.md) |
| `encode`, `strict`, `sequence` | The complete sequence | Wire octets | Edition 3 |
| Round trip, in either direction | Wire octets or the complete sequence | The same as the input | The [round-trip contract](round-trip.md), not registered |

The editions share one wire format. Under one configuration, the encoding of
a representable sequence is the only input that a strict decode accepts with
exactly that sequence, and every accepted input is the encoding of the
sequence it decodes to. This follows from the contracts and is not a separate
requirement.

- **Vectors can be shared.** The input and result of a reviewed decode case
  can serve as the expected octets and the input of an encode case. It is a
  new case with its own ID, and its rationale derives the octets from the
  clauses of this edition.
- **Results are not shared.** An encode check shows only that the encoder
  produced the correct result for one sequence and configuration. It does not
  establish decode, lookup, or round-trip behavior, and checks of those
  operations do not establish encoding. Results are stated separately for
  each operation.
- **A round trip is not a substitute.** Complementary errors, such as the same
  wrong byte order in both directions, cancel out in a round trip. An encode
  check compares with independently derived octets, so it detects them. An
  adapter never decodes the output to decide the result of an encode.

## Not part of edition 3

Edition 3 defines none of the following. A case cannot request them:

- Encoding a single element as an operation of its own, or appending to
  existing octets. A sequence with one element is an ordinary subject.
- Choosing widths or byte orders from the sequence. The configuration is
  always given.
- Lenient encoding, such as truncating a value or skipping an element that
  does not fit.
- Encoding on input that is guaranteed to be representable, without a
  requirement to reject. This is a different request (#72).
- Rejecting a sequence because a tag repeats or the tags are not sorted.
- Nested elements or typed values. A value is always opaque octets.

## Examples

These examples are informative. The octets were calculated from the clauses
above, not taken from an implementation. A configuration is written as tag
width and byte order, then length width and byte order, with BE for
big-endian and LE for little-endian. An element is written as tag/value, and
octets are spaced by element.

| Configuration | Sequence | Expected result | Clauses shown |
| --- | --- | --- | --- |
| 1 BE, 1 BE | (empty) | (empty) | `sequence.empty` |
| 1 BE, 1 BE | `00`/(empty) | `0000` | `element.tag`, `encode.length` |
| 1 BE, 1 BE | `01`/`aa`, `02`/`bb`, `01`/`cc` | `0101aa` `0201bb` `0101cc` | `encode.order` |
| 1 BE, 1 BE | `01`/`aa`, `01`/`aa`, `01`/(empty) | `0101aa` `0101aa` `0100` | `encode.order` |
| 1 BE, 1 BE | `ff`/`0101aa`, `02`/`bb` | `ff030101aa` `0201bb` | `element.value`, `encode.order` |
| 2 BE, 2 LE | `1234`/`aabbcc` | `12340300aabbcc` | `encode.octets` |
| 2 LE, 2 BE | `1234`/`aabbcc` | `34120003aabbcc` | `encode.octets` |
| 3 LE, 1 BE | `0000a7`/`ff` | `a7000001ff` | `encode.octets`, `representation.tag` |
| 1 BE, 1 BE | `10`/(255 octets) | `10ff`, then the 255 octets | `encode.accept` |
| 1 BE, 1 BE | `10`/(256 octets) | Reject, `unrepresentable.length` | `encode.reject` |
| 1 BE, 2 LE | `10`/(256 octets) | `100001`, then the 256 octets | `encode.octets` |
| 1 BE, 1 BE | `0100`/`aa` | Reject, `unrepresentable.tag` | `representation.overflow` |
| 2 LE, 1 BE | `0100`/`aa` | `000101aa` | `encode.octets` |
| 8 LE, 1 BE | `010000000000000000`/(empty) | Reject, `unrepresentable.tag` | `representation.overflow` |
| 1 BE, 1 BE | `01`/`aa`, `0100`/`bb` | Reject, `unrepresentable.tag` | `representation.encoded` |
| 1 BE, 1 BE | `0100`/(256 octets) | Reject, `unrepresentable.tag` | `encode.reject` |
| 1 BE, 1 BE | `01`/(256 octets), `0100`/`aa` | Reject, `unrepresentable.length` | `encode.reject` |

These common errors give other octets than the third row expects:

| Error | Octets |
| --- | --- |
| The first occurrence of the repeated tag is dropped | `0201bb` `0101cc` |
| The last value replaces the first | `0101cc` `0201bb` |
| The elements are sorted by tag | `0101aa` `0101cc` `0201bb` |

This fragment states the normative part of a case for the third row. The
example cases `example.case.000005`, for the same row, and
`example.case.000006`, for the rejected sequence `01`/`aa`, `0100`/`bb`, in
[`examples/cases/`](../examples/README.md) are complete cases.

```json
{
  "normative": {
    "standard": { "ref": "urn:opentlv:corpus:standard:fixed:3", "rules": "flat" },
    "configuration": {
      "tag": { "width": 1, "byte_order": "big-endian" },
      "length": { "width": 1, "byte_order": "big-endian" }
    },
    "input": {
      "elements": [
        { "tag": "01", "value": "aa" },
        { "tag": "02", "value": "bb" },
        { "tag": "01", "value": "cc" }
      ]
    },
    "assertions": [
      {
        "key": "encode",
        "request": { "operation": "encode", "strictness": "strict", "view": "sequence" },
        "clauses": ["encode.length", "encode.octets", "encode.order", "representation.encoded"],
        "expect": { "result": { "outcome": "accept", "octets": "0101aa0201bb0101cc" } }
      }
    ]
  }
}
```

## Decisions

This section is informative.

| Decision | Selected | Not selected, and why |
| --- | --- | --- |
| Where encoding is defined | Edition 3, with the encode request only | An addition to edition 1 or 2, whose lists are fixed; one edition for encoding and round trips, which would make this contract wait for #52 |
| Form of the sequence | `elements`, as in an edition 1 result | A new form, which would express the same sequence in two ways |
| Stated length | None; it is derived from the value | A `length` member, which could contradict the value and would test the adapter instead of the encoder |
| Tag that does not fit | A valid input in a longer form | An invalid document, which would leave tag overflow untestable; padding to a fixed greater width, which would give one tag several forms |
| Several fields that do not fit | The reason of the first one in wire order | Any of them through `one_of`, although the reason never affects the verdict |
| Reasons | A new `unrepresentable` hierarchy | The `truncated` reasons, which describe incomplete octets |
