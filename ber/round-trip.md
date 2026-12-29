<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# BER-TLV round trips

This document is the normative contract of the round trips of BER-TLV: what an implementation returns
when its strict decode and its strict encode run one after the other, the second one on the result of
the first. Unlike in Fixed TLV, the octets at the end can differ from those at the start, because BER has
several encodings of the same elements.

Everything in this document is normative except the [examples](#examples) and the parts marked
informative.

## Requests

There are four requests, and an adapter declares each one separately:

| | Decode→encode | Encode→decode |
| --- | --- | --- |
| `request.operation` | `decode-encode` | `encode-decode` |
| `request.strictness` | `strict` | `strict` |
| `request.view` | `sequence` or `tree` | `sequence` or `tree` |
| Input | `input.octets` | `input.elements`, flat or nested |
| Accepted result | `octets` | `elements`, flat or nested |
| Expected result | The input with the [shortest lengths](#octets-at-the-end) | The input |

- **`round-trip.steps`.** The steps are the `strict` decode and the `strict` encode with the view of the
  request. With `sequence`, these are the [flat decode](README.md#decode) and the
  [flat encode](encoding.md#view-sequence). With `tree`, they are the
  [structural decode](structural-decode.md#decode) and the [nested encode](encoding.md#view-tree). The
  operation gives their order.
- **`decode-encode.subject`.** The subject is the whole of `input.octets`. Both steps accept it. For both
  views, this means that it is accepted by the structural decode, because the flat encode rejects contents
  that are no valid structure.
- **`encode-decode.subject`.** The subject is the whole of `input.elements`, in the form of
  `representation.sequence` or `representation.nested`. Both steps accept it. With the view `sequence`,
  the contents of every constructed element are therefore a valid structure.

An input that a step has to reject is a defect of the Corpus and not a test of rejection. The payload
schema cannot find it, so the review decides it. `30 03 04 02 aa` is such an input: the flat decode accepts
it, and the flat encode rejects the contents.

## Result

- **`round-trip.intermediate`.** The input of the second step is the actual and complete result of the first
  step, and nothing else, also if that result is wrong. The adapter never restores anything from the original
  input, and it corrects nothing.
- **`round-trip.order`.** Every element stays exactly once and in its position, also if identifiers or whole
  elements are repeated, or the contents are empty.
- **`encode-decode.result`.** The result is `{"outcome": "accept", "elements": [...]}` with everything that the
  decode step returned. It is correct if, and only if, it equals `input.elements`.
- **`decode-encode.result`.** The result is `{"outcome": "accept", "octets": <octets>}` with everything that the
  encode step wrote. It is correct if, and only if, it equals the expected octets, which the case states.
  They are not always the input.

An accepted result has no other member, so it never states the intermediate result. Each input has exactly one
expected result, which is always an acceptance.

### Octets at the end

- **`decode-encode.shortest`.** The decode does not return length octets. Every length that the encode writes
  is therefore the shortest one: with the view `sequence` the lengths of the outermost definite elements, and with
  the view `tree` those of all definite elements.
- **`decode-encode.preserve`.** With the view `sequence`, the contents of every element are those of the input,
  octet for octet, including longer lengths inside them.

The indefinite form, the identifiers, and the contents of primitive elements never change. The result equals the
input exactly if every length that is written again was already the shortest one:

| Input | View `sequence` | View `tree` |
| --- | --- | --- |
| `04 01 aa` | The input | The input |
| `30 80 04 01 aa 00 00` | The input | The input |
| `04 81 01 aa` | `04 01 aa` | `04 01 aa` |
| `30 04 04 81 01 aa` | The input | `30 03 04 01 aa` |
| `30 81 04 04 81 01 aa` | `30 04 04 81 01 aa` | `30 03 04 01 aa` |

- **A changed octet string is no loss.** The input and the expected octets have the same elements. A consumer still
  compares the octets with the expected ones, and never decodes them to excuse a difference.
- **An exact copy is another policy.** An implementation that returns the source octets of a decoded element does
  not encode it. For `04 81 01 aa`, it returns the input and fails. No request
  [claims an exact copy](encoding.md#output-policies).

## Failures

- **`round-trip.failure`.** If a step rejects its input, the result is
  `{"outcome": "reject", "reason": <reason>}`, where the reason names the step. If the first step rejects, the second
  one does not run.

| Reason | Parent | Meaning |
| --- | --- | --- |
| `round-trip` | None | A step of the round trip rejected its input |
| `round-trip.first-step` | `round-trip` | The first step rejected the original input |
| `round-trip.second-step` | `round-trip` | The second step rejected the result of the first step |

The reasons are shared with Fixed TLV and keep their meaning. They are only observed and never expected, so a
rejection always fails the check. The step that rejects is not always the wrong one. A stated
[limit](encoding.md#applicability-and-limits) that either step reaches is unsupported, and a crash is an error.

## Relation to other requests

- **Both operations are needed.** An implementation supports a round trip only if it supports both steps with the
  same view. Declaring both steps does not declare the round trip.
- **Directions and views are separate.** A result for one is no evidence for another.
- **A round trip does not replace the single operations.** It shows that two operations fit together. Errors that
  complement each other cancel out, such as a wrong length that the decoder reads in the same wrong way. Only the
  `decode` and `encode` cases compare one operation with an independent result.
- **An echo.** In encode→decode, and in some decode→encode cases, the expected result equals the input. An adapter that
  returns its input would pass them. The rules for the intermediate result are therefore confirmed by a review of the
  adapter. The decode→encode cases with longer lengths also detect an echo.

## Examples

These examples are informative. The case fragment shows both views of one input:

```json
{
  "normative": {
    "standard": { "ref": "urn:opentlv:corpus:standard:ber", "rules": "framing" },
    "configuration": {},
    "input": { "octets": "3004048101aa" },
    "assertions": [
      {
        "key": "decode-encode",
        "request": { "operation": "decode-encode", "strictness": "strict", "view": "sequence" },
        "clauses": ["decode-encode.preserve", "decode-encode.result"],
        "expect": { "result": { "outcome": "accept", "octets": "3004048101aa" } }
      },
      {
        "key": "decode-encode-tree",
        "request": { "operation": "decode-encode", "strictness": "strict", "view": "tree" },
        "clauses": ["decode-encode.shortest", "decode-encode.result"],
        "expect": { "result": { "outcome": "accept", "octets": "30030401aa" } }
      }
    ]
  }
}
```

These errors in one step fail the check for the input `30 81 02 05 00`, whose expected result is `30 02 05 00`:

| Error | Observation |
| --- | --- |
| The implementation keeps the source octets of the element | Accept, `30 81 02 05 00` |
| The encoder always writes the indefinite form | Accept, `30 80 05 00 00 00` |
| The decoder rejects the length `81 02` | Reject, `round-trip.first-step` |
| The decoder drops the last content octet, and the encoder checks the contents | Reject, `round-trip.second-step` |

The clauses of this document have no source in X.690, which defines no round trip.
