<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# BER-TLV strict encoding

This document is the normative contract of the two strict encodes of BER-TLV: which octets an
encoder writes for a flat or a nested sequence of elements, and when it rejects a flat one. The
format rules are those of the [BER-TLV contract](README.md#format-rules) and of the
[structural decode](structural-decode.md#structure). BER permits several encodings of the same
elements, so this document also defines [which one is expected](#output-policies).

Everything in this document is normative except the [examples](#examples), the
[source clauses](#source-clauses), and the parts marked informative.

## Requests

| Member | View `sequence` | View `tree` |
| --- | --- | --- |
| `request.operation` | `encode` | `encode` |
| `request.strictness` | `strict` | `strict` |
| `input.elements` | Flat: each element has `contents` | Nested: each constructed element has `elements` |
| Accepted result | `octets` | `octets` |
| Rejection | `invalid-contents` | Never |

The format, the rule set `framing`, and the empty configuration are those of the
[BER-TLV contract](README.md#identity-and-requests). The two requests are independent of each other
and of every decode: support for one never implies support for another.

- **`encode.subject`.** The subject is the whole of `input.elements`: zero or more outermost
  elements in order. Each element states its identifier, the form of its length, and its contents
  or children. It never states a length or end-of-contents octets.
- **`representation.sequence`.** For the view `sequence`, `input.elements` has the form of the
  accepted [flat decode](README.md#representation). `contents` never includes the element's own
  end-of-contents octets.
- **`representation.nested`.** For the view `tree`, `input.elements` has the form of the accepted
  [structural decode](structural-decode.md#representation).

An identifier that is not the [only form of its tag](README.md#identifier-octets), the reserved tag,
and a primitive element with the form `indefinite` are never an input. A case with one of them is an
invalid document, which the payload schema rejects, and not a test of rejection.

## Octets of an element

These clauses apply to both views:

- **`encode.identifier`.** The identifier octets are written as the input states them.
- **`encode.length`.** For the form `definite`, the length octets are the shortest ones that state
  the number of content octets: the short form for 0 through 127, and otherwise the long form with the
  fewest count octets, without a leading zero octet.
- **`encode.indefinite`.** For the form `indefinite`, the length octet is `80`, and the
  end-of-contents octets `00 00` follow the contents. The encoder never replaces one form by the other,
  also if the result would be shorter.
- **`encode.order`.** Every element is encoded exactly once and in the order of the input. Elements
  are never sorted, merged, or dropped. Nothing is written before, between, or after them.

### View `sequence`

- **`encode.contents`.** The contents of a primitive element are opaque. The contents of a constructed
  element have to be a valid structure: read alone, as a whole input, they are zero or more complete
  elements at every depth, as [`tree.accept`](structural-decode.md#decode) defines. This applies to
  both forms of the length.
- **`encode.preserve`.** The contents of every element are copied octet for octet. In particular, the
  lengths inside a constructed element keep their octets, also if they are longer than necessary.
- **`encode.accept`.** The encode accepts the sequence if, and only if, the contents of every
  constructed element are valid. The result is the concatenation of the encodings of all outermost
  elements.
- **`encode.reject`.** Otherwise the encode rejects the whole sequence with `invalid-contents`. The
  reason does not state the kind of defect or the element.

Because the contents are read alone, `00 00` in them never ends the element itself. The contents
`04 01 aa 00 00` of an element with the form `indefinite` are invalid: the encoder adds the
end-of-contents octets, and the ones in the input would be a child with the reserved tag.

### View `tree`

- **`encode-tree.contents`.** The contents of a primitive element are copied. The contents of a
  constructed element are the encodings of its children in order. Its length therefore counts all
  octets of each child, including the length octets and end-of-contents octets that are written for the
  child.
- **`encode-tree.accept`.** The encode accepts every input. Each nested input has an encoding, because
  the number of content octets has no limit that a case can reach.

## Result

- **`representation.encoded`.** An accepted encode is `{"outcome": "accept", "octets": <octets>}`,
  where `octets` is the whole encoding, and the empty string for the empty sequence. A rejected encode
  is `{"outcome": "reject", "reason": "invalid-contents"}`. It has no octets, also not those of the
  elements before the rejected one.

Each input has exactly one expected result, so an assertion never uses `one_of`.

## Output policies

An implementation can write a valid length in more than one way. This contract separates three
policies. The policy is part of the meaning of a request and never a member of the configuration:

| Policy | Applies to | Where it is expected |
| --- | --- | --- |
| Shortest definite length | Every length that the encoder writes | `encode.length`: the outermost elements with the view `sequence`, and every element with the view `tree` |
| Preserved contents | The octets of a child that the caller supplies already encoded | `encode.preserve`: the view `sequence` only |
| Exact copy | The octets of a whole source element, including its own length octets | No request |

For the source octets in the first column:

| Source | View `sequence` | View `tree` | Exact copy |
| --- | --- | --- | --- |
| `04 81 01 aa` | `04 01 aa` | `04 01 aa` | `04 81 01 aa` |
| `30 04 04 81 01 aa` | `30 04 04 81 01 aa` | `30 03 04 01 aa` | `30 04 04 81 01 aa` |
| `30 81 04 04 81 01 aa` | `30 04 04 81 01 aa` | `30 03 04 01 aa` | `30 81 04 04 81 01 aa` |

In the second row, the flat result equals the exact copy only because the outermost length is already
the shortest one.

- **Equivalent is not identical.** All encodings in a row have the same elements: a structural decode
  returns the same result for each of them. Only one of them is the expected output of a request. An
  encoder that writes a longer length writes valid BER, but not what this request asks for, and fails
  the check.
- **No request claims an exact copy.** No input or result of BER-TLV states the original length octets,
  so an encoder cannot reproduce them from elements. A request for an exact copy would have the same
  octets as input and expected result, and an adapter that returns its input would pass it without
  calling an implementation. A pass of any request is therefore no evidence for an exact copy, and an
  exact copy of `04 81 01 aa` fails the [round trip](round-trip.md). A later request can add this policy
  with an observation that an echo does not satisfy.

## Rejection reasons

| Reason | Parent | Meaning |
| --- | --- | --- |
| `invalid-contents` | None | The supplied contents of a constructed element are not zero or more complete elements |

The reason is a leaf, and only the view `sequence` has it. The reasons of the decodes are not used,
because the defect is in an argument of the encode and not in a wire input. As for every expected
rejection, the verdict depends only on the outcome.

## Applicability and limits

The [format rules and implementation limits](README.md#format-rules-and-implementation-limits) apply
with the same results:

| Situation | Consumer result |
| --- | --- |
| The adapter does not support the format, the operation, or the view | Unsupported |
| The input exceeds a stated limit of the implementation: identifier, contents, output, or open elements | Unsupported |
| The implementation writes other octets, for example a longer length or the other form | Fail |
| The implementation writes contents that are no valid structure, or rejects valid ones | Fail |
| The implementation crashes, times out, or returns a malformed response | Error |

- **Unchecked contents.** An encoder that is specified to copy the contents without a check does not
  implement the strict request, and the adapter does not declare it.
- **The adapter adds nothing.** It passes identifiers, forms, and contents as they are, and returns the
  octets that the implementation wrote. It does not check contents, calculate the expected octets, or
  tell the implementation what is expected.
- **Sizes of nested contents.** An interface can require the number of content octets before the
  children are written. The adapter gets this number from the implementation's own function for the size
  of an element. An adapter that calculates the lengths itself, or builds a nested result from flat
  encodes, tests its own code and does not declare the view `tree`.
- **Output space.** The adapter provides enough space. A refusal because of insufficient space is never a
  rejection.

## Not part of these requests

- Choosing the form of a length. The input always states it.
- Longer lengths than necessary, or a fixed number of count octets.
- Encoding contents without a check, or an input that is guaranteed to be valid.
- Building an identifier from a class and a tag number.
- Types and values, DER, and CER. The shortest length is the only rule that these requests share with DER.

## Examples

These examples are informative. A flat element is written as identifier/contents, and a nested one with
`[ ]` for its children. `*` marks the indefinite form.

| View | Input | Expected result | Clauses shown |
| --- | --- | --- | --- |
| Both | (empty) | (empty) | `sequence.empty` |
| `sequence` | `04`/`aa`, `04`/(empty) | `04 01 aa` `04 00` | `encode.order` |
| `sequence` | `04`/(128 octets) | `04 81 80`, then the 128 octets | `encode.length` |
| `sequence` | `30`\*/`04 01 aa` | `30 80` `04 01 aa` `00 00` | `encode.indefinite` |
| `sequence` | `30`/`04 81 01 aa` | `30 04` `04 81 01 aa` | `encode.preserve` |
| `sequence` | `04`/`04 02 aa` | `04 03` `04 02 aa` | `encode.contents` |
| `sequence` | `30`/`04 02 aa` | Reject, `invalid-contents` | `encode.reject` |
| `sequence` | `30`\*/`00 00` | Reject, `invalid-contents` | `encode.contents` |
| `tree` | `30`[`a0`\*[`05`/(empty)]] | `30 06` `a0 80` `05 00` `00 00` | `encode-tree.contents` |
| `tree` | `30`[`04`/(126 octets)] | `30 81 80` `04 7e`, then the 126 octets | `encode-tree.contents` |

```json
{
  "normative": {
    "standard": { "ref": "urn:opentlv:corpus:standard:ber", "rules": "framing" },
    "configuration": {},
    "input": {
      "elements": [{ "identifier": "30", "length_form": "definite", "contents": "048101aa" }]
    },
    "assertions": [
      {
        "key": "encode",
        "request": { "operation": "encode", "strictness": "strict", "view": "sequence" },
        "clauses": ["encode.length", "encode.preserve"],
        "expect": { "result": { "outcome": "accept", "octets": "3004048101aa" } }
      }
    ]
  }
}
```

## Source clauses

This mapping is informative. The clauses of the other two documents keep their sources.

| Clause ID | X.690 (02/2021) |
| --- | --- |
| `encode.length` | 8.1.3.3 to 8.1.3.5 define the forms. Note 2 of 8.1.3.5 leaves the choice to the sender, and selecting the shortest one is a definition of this contract |
| `encode.indefinite` | 8.1.3.6, 8.1.5. X.690 leaves the choice of the form to the sender (8.1.3.2), and here the input states it |
| `encode.contents`, `encode-tree.contents` | 3.2, 8.1.1.1, 8.1.4: the contents are complete encodings |
| All others | None: defined by this contract |
