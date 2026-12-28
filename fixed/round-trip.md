<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Fixed TLV round-trip contract

This document is the normative contract of round trips in the Fixed TLV
domain: what an implementation returns when its strict decode and its strict
encode run one after the other, the second on the actual result of the first. It
defines a new edition of the [Fixed TLV contract](README.md) with one request
for each direction. It changes nothing in the strict decode of edition 1, the
[keyed lookup](keyed-lookup.md) of edition 2, or the
[strict encoding](strict-encoding.md) of edition 3.

The contract is implementation-neutral. No library API or observed output
defines what a round trip is. Everything in this document is normative except
the [examples](#examples), the [decisions](#decisions), and the parts marked
informative.

## Identity and status

| Member | Value |
| --- | --- |
| `normative.standard.ref` | `urn:opentlv:corpus:standard:fixed:<edition>`, with the number assigned at registration |
| `normative.standard.rules` | `flat`, with the same meaning as in edition 1 |
| Payload schema | `urn:opentlv:corpus:schema:fixed:<edition>`, with the same number |

This document calls it the round-trip edition. It is defined here (#79) but
not registered. Its payload schema and registry entry follow in #80. Until
then, no case can request a round trip, and this contract can still change.

An edition number is
[assigned in order of registration](../docs/strict-encoding-compatibility.md#later-editions),
and none is reserved. The next free number is 4. If another Fixed edition,
such as one for #70, #71, or #72, is registered first, the round-trip edition
takes the number after it. Nothing else in this contract depends on the
number.

### Rules taken from other editions

The round-trip edition uses these clauses with the same IDs and meaning:

| Edition | Clauses |
| --- | --- |
| 1 | `configuration.tag`, `configuration.length`, `element.layout`, `element.tag`, `element.length`, `element.value`, `sequence.layout`, `sequence.empty`, `representation.octets`, `representation.tag` |
| 3 | `representation.sequence` |

The two operations that a round trip combines keep their definitions:

- **`round-trip.steps`.** A round trip has two steps under the one case
  configuration. The decode step is the `decode`, `strict`, `sequence`
  operation of [edition 1](README.md#decode). The encode step is the `encode`,
  `strict`, `sequence` operation of [edition 3](strict-encoding.md#request).
  The request gives their order.

## Requests

Each direction is a request of its own, with its own input and result:

| | Decode→encode | Encode→decode |
| --- | --- | --- |
| `request.operation` | `decode-encode` | `encode-decode` |
| `request.strictness` | `strict` | `strict` |
| `request.view` | `sequence` | `sequence` |
| Input | `input.octets`: wire octets | `input.elements`: the whole logical sequence |
| First step | Decode the input | Encode the input |
| Intermediate result | A logical sequence | Wire octets |
| Second step | Encode the intermediate result | Decode the intermediate result |
| Accepted result | `octets`: the octets that the second step produced | `elements`: the sequence that the second step produced |
| Expected result | The input octets | The input sequence |

The input has exactly the one member of its direction. A case has one input,
so it has exactly one assertion. The two directions of the same data are two
cases.

### Input domains

- **`decode-encode.subject`.** The subject of a decode→encode round trip is
  the whole of `input.octets` under the case configuration. It is an input
  that `decode.accept` of edition 1 accepts: the concatenation of zero or more
  complete elements.
- **`encode-decode.subject`.** The subject of an encode→decode round trip is
  the whole of `input.elements` under the case configuration. It is a sequence
  that `encode.accept` of edition 3 accepts: every tag and every value length
  fits its field. Every tag therefore has the form of `representation.tag`.

Both domains include the empty input, empty values, repeated tags, tags in any
order, and any value content. An input outside its domain is a defect of the
Corpus, not a test of rejection:

| Input, with one-octet fields | Direction | Classification |
| --- | --- | --- |
| `0101aa0201bb0101cc` | Decode→encode | Valid |
| `0102aa`, which ends inside a value | Decode→encode | Invalid document |
| `01`/`aa`, `02`/`bb`, `01`/`cc` | Encode→decode | Valid |
| Tag `0100`, or a value of 256 octets | Encode→decode | Invalid document |

Rejection of such inputs is tested by the decode cases of edition 1 and the
encode cases of edition 3. A payload schema cannot decide all of this, for
example whether octets end inside a value. The review of the case, or a
contributor check, decides the rest before the case is merged. An adapter
never checks the domain.

## Result

- **`decode-encode.result`.** The result of a decode→encode round trip is
  `{"outcome": "accept", "octets": <octets>}`, where `octets` is everything
  that the encode step produced. It is correct if, and only if, it equals
  `input.octets` octet for octet.
- **`encode-decode.result`.** The result of an encode→decode round trip is
  `{"outcome": "accept", "elements": [...]}`, where `elements` is everything
  that the decode step produced, in the form of `representation.sequence`. It
  is correct if, and only if, it has the same number of elements as
  `input.elements`, and each element has the same tag, as an integer, and the
  same value octets as the input element at the same position.
- **`round-trip.order`.** Every element survives exactly once and in its
  position, whether equal tags are adjacent or separated and whether their
  values are equal or not. An empty value stays an element with an empty value.
  Two results that differ only in the order of their elements are not equal.

The representations are canonical, so both equalities are structural JSON
equality with the expected result. An accepted result has no other member. In
particular, it does not hold the intermediate result.

Exact equality is possible because Fixed TLV has no alternative forms. Under
one configuration, each valid input has exactly one logical sequence, and that
sequence has exactly one encoding. Each subject therefore has exactly one
correct result, which is always an acceptance. A round-trip assertion always
uses `result`, never `one_of`, and never expects a rejection.

## The intermediate result

- **`round-trip.intermediate`.** The input of the second step is the actual
  and complete result of the first step, and nothing else. This also holds
  when that result is wrong.

For an adapter this means:

- **Pass everything on.** It passes every element, or every octet, that the
  first step returned, in the order in which it was returned.
- **Add nothing.** It never replays the original input, restores a missing
  element, tag, value, or position from it, or fills a gap with a default. It
  does not use a function of the implementation that returns the original
  octets instead of encoding the decoded elements.
- **Correct nothing.** It does not sort, merge, deduplicate, or validate the
  intermediate result, or compare it with the input. It does not stop because
  the result looks wrong.
- **Convert without loss.** If the decoder and the encoder of the
  implementation use different types, the adapter converts each tag and value
  as it is, for example an integer to a string. It derives nothing from the
  input in doing so. If a type cannot hold what the first step returned, the
  adapter never narrows it.
- **Keep the steps apart.** The second step uses the same configuration and no
  state of the first step other than its result. Values that refer to the
  memory of the original input are part of the result, and passing them on is
  permitted.

The adapter is oracle-blind, as the
[consumer contract](../docs/architecture.md#consumer-contract) defines. In a
round trip, however, the correct result equals the input, which the adapter
does receive. An adapter that echoes its input would pass every check, and no
comparison can detect it. The rules above are therefore confirmed by a review
of the adapter. A control with a deliberately lossy decoder or encoder, whose
loss has to appear in the result, supports that review.

## Failures

- **`round-trip.failure`.** A round trip succeeds only if both steps accept.
  If a step rejects its input, the result is
  `{"outcome": "reject", "reason": <reason>}`, where the reason names the step.
  It carries no intermediate or partial result. If the first step rejects, the
  second step does not run.

| Reason | Parent | Meaning |
| --- | --- | --- |
| `round-trip` | None | A step of the round trip rejected its input |
| `round-trip.first-step` | `round-trip` | The first step rejected the original input |
| `round-trip.second-step` | `round-trip` | The second step rejected the result of the first step |

The adapter knows which step it called, so it always reports one of the two
leaf reasons. The request gives the direction, so the reason also tells
whether the decode or the encode step rejected. A reason or error code of the
implementation itself is a diagnostic. The `truncated` and `unrepresentable`
reasons are not reasons of this edition.

Every subject is valid, so a rejection by either step never matches the
expectation:

| Situation | Consumer result | What is reported |
| --- | --- | --- |
| Both steps accept, and the result equals the input | Pass | The result |
| Both steps accept, and the result differs, for example because an element was lost or moved | Fail | The result, as observed |
| The first step rejects the input | Fail | `round-trip.first-step` |
| The first step accepts, and the second step rejects the intermediate result | Fail | `round-trip.second-step` |
| The adapter does not support the edition, the configuration, or the direction | Unsupported | Nothing is executed |
| The input of either step exceeds a stated limit of the implementation | Unsupported | The limit and, as a diagnostic, the step |
| Either step crashes, times out, or returns a malformed result | Error | The failed execution and, as a diagnostic, the step |

- **The step that rejects is not always at fault.** If an encoder writes a
  wrong length, the decoder can be right to reject the octets. The reason says
  where the round trip stopped. Standalone checks show which operation is
  wrong.
- **Loss is a failure, not missing support.** An implementation that runs both
  steps and loses or reorders an element fails. It is never reported as
  unsupported because of the observed loss.
- **Limits are stated, not inferred.** The
  [rules of edition 3](strict-encoding.md#invalid-documents-rejections-and-other-results)
  for limits, native tag types, and output space apply to both steps. A
  refusal that no stated limit explains is a rejection.

## Applicability

The registered requests are the capability declaration. The round-trip edition
defines no capabilities, so its assertions omit `requires`.

- **Both operations.** An implementation supports a direction under a
  configuration only if it supports, under that configuration, the strict
  sequence decode of edition 1 and the strict encode of edition 3, including
  the [applicability rules](strict-encoding.md#applicability) of the latter. An
  implementation with only one of the operations, or with different
  configurations for each, supports round trips only where both exist.
- **Complete sequences.** A decoder that is specified to keep one value for
  each tag does not return the sequence, so round trips are unsupported, even
  for inputs in which no tag repeats. One that is specified to return every
  element, but drops one, supports the request and fails the check.
- **Separate directions.** Support for each direction is declared separately,
  and each has its own result. Neither direction is evidence for the other.
- **One implementation.** Both steps use the implementation under test. An
  adapter never replaces a missing step with its own code or with another
  library.

## Relation to standalone checks

| Operation | Input | Accepted result | Defined by |
| --- | --- | --- | --- |
| `decode`, `strict`, `sequence` | Wire octets | The complete sequence | [Edition 1](README.md#decode) |
| `lookup`, `strict`, and a view | Wire octets and a queried tag | At most one value | [Edition 2](keyed-lookup.md) |
| `encode`, `strict`, `sequence` | The complete sequence | Wire octets | [Edition 3](strict-encoding.md) |
| `decode-encode`, `strict`, `sequence` | Valid wire octets | The same wire octets | The round-trip edition |
| `encode-decode`, `strict`, `sequence` | A representable sequence | The same sequence | The round-trip edition |

A round trip compares the output of the implementation with its input. It
shows that the two operations are consistent for one subject, not that either
of them is correct. Errors that complement each other cancel out. A standalone
check compares one operation with an independently derived result, so it
detects them.

- **Standalone checks stay necessary.** A pass in one or both directions is
  not evidence of a correct decode or encode, and it never replaces a decode
  check of edition 1 or an encode check of edition 3. A published round-trip
  result states the results of both standalone operations for the same
  implementation beside it, or states that they were not run.
- **Passing standalone checks is not a round trip.** They cover their own
  subjects, and they do not show that the implementation can pass the result
  of one operation to the other.
- **Rejection is not covered.** Every subject is valid, so a round trip never
  shows that an implementation rejects truncated octets or a tag or length
  that does not fit.
- **Lookup is separate.** A successful lookup is no evidence that the whole
  sequence survives.
- **Vectors can be shared.** The input of a round-trip case can be that of a
  reviewed decode or encode case. It is a new case with its own ID, and its
  rationale shows that the input is in the domain.

These examples of errors are informative. The implementation has the error in
both operations unless the row names one. Each row was calculated from the
contracts of the operations. "Detected" means that the check fails:

| Error | Configuration and sequence | Decode→encode | Encode→decode | Standalone decode | Standalone encode |
| --- | --- | --- | --- | --- | --- |
| Wrong tag byte order | 2 LE, 1 BE; `1234`/`aa` | Not detected | Not detected | Detected | Detected |
| Elements in reverse order | 1 BE, 1 BE; `01`/`aa`, `02`/`bb` | Not detected | Not detected | Detected | Detected |
| Wrong length byte order | 1 BE, 2 BE; `01`/`aa` | Detected | Not detected | Detected | Detected |
| Only the decoder drops repeated tags | 1 BE, 1 BE; `01`/`aa`, `02`/`bb`, `01`/`cc` | Detected | Detected | Detected | Not detected |

In the third row, the two operations agree on wrong octets, so encode→decode
passes. Decode→encode starts with correct octets: the decoder reads the length
1 as 256 and rejects them in the first step.

## Not part of the round-trip edition

The round-trip edition defines none of the following. A case cannot request
them:

- Inputs that the first step has to reject, and any expected rejection.
- Round trips on input that is guaranteed to be valid with operations that
  cannot reject. This would be a different request, as for the standalone
  operations in #72.
- Different configurations for the two steps, such as converting between byte
  orders.
- More than two steps.
- Equality after normalization, such as ignoring the order of elements or
  merging repeated tags.
- Changing elements between the steps.
- Nested elements or typed values. A value is always opaque octets.

## Examples

These examples are informative. The results were derived from the clauses
above, not taken from an implementation. A configuration is written as tag
width and byte order, then length width and byte order, with BE for big-endian
and LE for little-endian. An element is written as tag/value, and octets are
spaced by element. The intermediate result is shown for a correct
implementation. It is not part of a case.

### Correct round trips

In each row, decode→encode starts and ends with the octets, and has the
sequence as its intermediate result. Encode→decode starts and ends with the
sequence, and has the octets as its intermediate result.

| Configuration | Octets | Sequence | Shows |
| --- | --- | --- | --- |
| 1 BE, 1 BE | (empty) | (empty) | The empty sequence |
| 1 BE, 1 BE | `0000` | `00`/(empty) | Tag zero and an empty value |
| 1 BE, 1 BE | `0101aa` `0201bb` `0101cc` | `01`/`aa`, `02`/`bb`, `01`/`cc` | A separated repeated tag |
| 1 BE, 1 BE | `0101aa` `0101aa` `0100` | `01`/`aa`, `01`/`aa`, `01`/(empty) | Adjacent repeated tags, equal values |
| 1 BE, 1 BE | `ff030101aa` `0201bb` | `ff`/`0101aa`, `02`/`bb` | Unsorted tags and an opaque value |
| 2 LE, 2 BE | `34120003aabbcc` | `1234`/`aabbcc` | Mixed byte orders |

### Failed round trips

All rows use one-octet fields and the subject of the third row above. The
intermediate result is the one that the faulty implementation produces:

| Direction | Error | Intermediate result | Observation |
| --- | --- | --- | --- |
| Decode→encode | The decoder keeps only the first occurrence of a tag | `01`/`aa`, `02`/`bb` | Accept, `0101aa` `0201bb` |
| Decode→encode | The decoder replaces the first value with the last | `01`/`cc`, `02`/`bb` | Accept, `0101cc` `0201bb` |
| Decode→encode | The encoder sorts by tag | `01`/`aa`, `02`/`bb`, `01`/`cc` | Accept, `0101aa` `0101cc` `0201bb` |
| Decode→encode | The decoder refuses repeated tags | None | Reject, `round-trip.first-step` |
| Decode→encode | The encoder refuses repeated tags | `01`/`aa`, `02`/`bb`, `01`/`cc` | Reject, `round-trip.second-step` |
| Encode→decode | The encoder drops the last element | `0101aa` `0201bb` | Accept, `01`/`aa`, `02`/`bb` |
| Encode→decode | The encoder refuses repeated tags | None | Reject, `round-trip.first-step` |
| Encode→decode | The encoder counts the header in the length | `0103aa` `0203bb` `0103cc` | Reject, `round-trip.second-step` |

Every row is a fail. In the last row, the decoder is correct: the first element
takes the value `aa0203`, the next has the tag `bb` and the length 1, and the
third, with the tag `cc`, ends before its length.

### Case fragments

These fragments state the normative part of a case for the third correct round
trip in each direction. The edition number 4 is provisional until
registration. Decode→encode:

```json
{
  "normative": {
    "standard": { "ref": "urn:opentlv:corpus:standard:fixed:4", "rules": "flat" },
    "configuration": {
      "tag": { "width": 1, "byte_order": "big-endian" },
      "length": { "width": 1, "byte_order": "big-endian" }
    },
    "input": { "octets": "0101aa0201bb0101cc" },
    "assertions": [
      {
        "key": "decode-encode",
        "request": { "operation": "decode-encode", "strictness": "strict", "view": "sequence" },
        "clauses": ["decode-encode.result", "round-trip.intermediate", "round-trip.order"],
        "expect": { "result": { "outcome": "accept", "octets": "0101aa0201bb0101cc" } }
      }
    ]
  }
}
```

Encode→decode:

```json
{
  "normative": {
    "standard": { "ref": "urn:opentlv:corpus:standard:fixed:4", "rules": "flat" },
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
        "key": "encode-decode",
        "request": { "operation": "encode-decode", "strictness": "strict", "view": "sequence" },
        "clauses": ["encode-decode.result", "round-trip.intermediate", "round-trip.order"],
        "expect": {
          "result": {
            "outcome": "accept",
            "elements": [
              { "tag": "01", "value": "aa" },
              { "tag": "02", "value": "bb" },
              { "tag": "01", "value": "cc" }
            ]
          }
        }
      }
    ]
  }
}
```

## Decisions

This section is informative.

| Decision | Selected | Not selected, and why |
| --- | --- | --- |
| Editions | One edition with a request for each direction | One edition for each direction. Both need the same two operations and configurations, so nothing is gained; the requests already separate support and results |
| Name of a direction | Two operations, `decode-encode` and `encode-decode` | One operation `round-trip` with two views. The directions have different inputs and results, which a view does not change in any other edition |
| Input domain | Only inputs that a correct first step accepts | Inputs with an expected rejection, which would repeat the standalone checks and count a failed first step as a passed round trip |
| Failed step | A rejection whose reason names the step | A new outcome or member, which would change the common contract and the adapter protocol; the `truncated` and `unrepresentable` reasons, which do not name the step when an implementation refuses for another cause |
| Intermediate result | Not part of the observation | A member of the result. The check would then also judge the first step, and mix standalone and round-trip evidence |
| Edition number | Assigned at registration | A reserved number, which would make editions wait for each other |
