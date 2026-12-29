<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Fixed TLV valid-input sequence contract

This document is the normative contract of two operations on guaranteed valid
input in the Fixed TLV domain: decoding a complete sequence, and encoding one.
The Corpus guarantees that the octets to decode are complete, or that the
configured fields can hold every tag and length to encode. The contract is for
implementations that rely on such a guarantee, for example because they cannot
report malformed input. It extends the [Fixed TLV contract](README.md) and
changes nothing in editions 1 to 6.

The two operations are independent. Each has its own request, guarantee, result,
and declaration of support, and neither gives evidence for the other.

The contract is implementation-neutral. No library API or observed output
defines what a decode or an encode is. Everything in this document is normative
except the [examples](#examples), the [decisions](#decisions), and the parts
marked informative.

## Status and registration

Both requests are defined here (#105). The decode request is registered as
edition 7 of the Fixed TLV standard (#106):

| Registry entry | Value |
| --- | --- |
| `normative.standard.ref` | `urn:opentlv:corpus:standard:fixed:7` |
| `normative.standard.rules` | `flat` |
| Payload schema | `urn:opentlv:corpus:schema:fixed:7` |
| Requests | `decode`, `valid-input`, `sequence` |
| Reasons and capabilities | None |

[Valid-input decode coverage](../docs/valid-input-decode-coverage.md) describes
its cases. The encode request is not registered. Until it is, in #107, no case
can use it, and its part of this contract can still change.

The meaning of the requests does not depend on how the registry represents
them. For the encode request, that depends on which change lands first:

| The Corpus at registration | How the encode request is registered |
| --- | --- |
| Uses numbered editions | One new edition, separate from edition 7, with its own payload schema. The number is [assigned in order of registration](../docs/strict-encoding-compatibility.md#later-editions), and none is reserved |
| Has one current schema for each format (#102) | The request is added to the Fixed TLV format, beside the decode request. No edition or numbered payload schema is created for it |

- **Never one numbered edition for both.** Version 1 of the
  [Probe protocol] has one declaration of configurations for each edition. A
  shared edition could not state that an implementation reads other widths or
  byte orders than it writes.
- **Same content in both forms.** The rule set is `flat`, with the same meaning
  as in edition 1. The requests, guarantees, clauses, results, and consumer
  results below are the same.

### Clauses

Each request uses these clauses of the registered editions with the same IDs and
meaning:

| Defined in | Decode | Encode |
| --- | --- | --- |
| Edition 1, both requests | `configuration.tag`, `configuration.length`, `element.layout`, `element.tag`, `element.length`, `element.value`, `sequence.layout`, `sequence.empty`, `representation.octets`, `representation.tag` | The same |
| Edition 1, decode only | `decode.subject`, `representation.result` | None |
| Edition 3 | None | `encode.subject`, `encode.length`, `encode.octets`, `encode.order`, `representation.sequence`, `representation.encoded` |
| Edition 5 | `valid-input.guarantee` | None |
| This document | `valid-input.decode` | `valid-input.representable`, `valid-input.encode` |

The clauses that decide between acceptance and rejection do not apply:
`decode.accept` and `decode.reject` of edition 1, and `encode.accept`,
`encode.reject`, and `representation.overflow` of edition 3. The new clauses take
their place. Neither request uses a rejection reason.

## Requests

| Member | Decode | Encode |
| --- | --- | --- |
| `configuration` | As in edition 1 | As in edition 1 |
| `input` | `octets`: the whole input, a complete sequence | `elements`: the whole logical sequence, in which every tag and length fits its field |
| `request.operation` | `decode` | `encode` |
| `request.strictness` | `valid-input` | `valid-input` |
| `request.view` | `sequence` | `sequence` |

As in [edition 5](valid-input-lookup.md#request), `strictness` states who is
responsible for the input. In a `strict` request, the implementation decides
whether the input is valid. In a `valid-input` request, the Corpus has decided it
before execution. A `valid-input` request is not a lenient one: it permits no
other result for the same input.

## Decode

### Decode guarantee

`valid-input.guarantee` of edition 5 applies unchanged: `input.octets` is exactly
the concatenation of zero or more complete elements under the case
configuration. The domain is the set of inputs that `decode.accept` of edition 1
accepts. It includes the empty input, empty values, every tag that the configured
width can hold, repeated tags, tags in any order, and any value content.

An input that ends inside an element is outside the domain, no matter how many
complete elements come before it.

### Decode result

- **`valid-input.decode`.** A valid-input decode accepts every input. The result
  lists every element of the sequence exactly once, in input order, with its tag
  and its value. No assertion expects a rejection.

The result is `{"outcome": "accept", "elements": [...]}` in the form of
`representation.result`. The result of the empty input has an empty `elements`
array.

- **Order and multiplicity count.** Elements are never sorted, merged, replaced,
  or dropped, whether equal tags are adjacent or separated and whether their
  values are equal or not.
- **An empty value is an element.** An element with the length zero is listed
  with the value `""`.
- **The fields are independent.** The tag is read at the tag width and in the tag
  byte order, and the length at the length width and in the length byte order.

## Encode

### Encode guarantee

- **`valid-input.representable`.** Under the case configuration, the tag of every
  element of `input.elements` is at most 2^(8 × tag width) − 1, and the length of
  every value is at most 2^(8 × length width) − 1. The guarantee covers every
  element of the sequence.

The domain is the set of sequences that `encode.accept` of edition 3 accepts. It
includes the empty sequence, empty values, repeated tags, tags in any order, any
value content, and both greatest values: a tag of all ones, and a value of
exactly 2^(8 × length width) − 1 octets. Every tag has the form of
`representation.tag`, with two digits for each octet of the tag width.

A sequence with one tag or length that does not fit is outside the domain, no
matter where the element is.

### Encode result

- **`valid-input.encode`.** A valid-input encode accepts every input. The result
  holds exactly the octets that `encode.length`, `encode.octets`, and
  `encode.order` define for the whole sequence. No assertion expects a rejection.

The result is `{"outcome": "accept", "octets": <octets>}` in the form of
`representation.encoded`. The result of the empty sequence has the empty string.

- **The length is derived.** It is the number of value octets. The input never
  states a length or wire octets.
- **Order and multiplicity count.** Every element is written exactly once, in
  sequence order.
- **The fields are independent.** Each field is written at its full width and in
  its own byte order. Nothing else is written.

## Verifying the guarantees

A guarantee is verified before a case is merged, and without the implementation
under test:

| Request | Verification |
| --- | --- |
| Decode | The [steps of edition 5](valid-input-lookup.md#verifying-the-guarantee): read element by element from offset 0 to the end of the input |
| Encode | For each element, compare the tag with the greatest value of the tag field, and the number of value octets with the greatest value of the length field |

- **Exact integers.** A declared length, a tag, or a number of octets is compared
  as an exact integer at every width from 1 to 8.
- **Independent and recorded.** The verification follows from the format rules
  alone. The oracle rationale states the elements or their boundaries for a
  decode, and shows for an encode that every tag and length fits.
- **Checked for every case.** For a decode, the payload schema cannot decide
  whether octets end inside an element. For an encode, it can decide the tag
  widths, but not the value length for every length width. The registration of
  each request therefore extends the
  [integrity check](../docs/integrity.md#collection-rules), which decides the
  whole guarantee from the configuration and the input alone. It never reads an
  expected result, and it reports an incomplete decode input as
  `case.incomplete-input`.
- **For every case with the request.** If a case has a `valid-input` assertion,
  its input is in the domain of that request, even if the case also has a
  `strict` assertion.
- **Not repeated at execution.** Consumers and adapters rely on the guarantee.
  Neither has to verify it, and an adapter never does.

If an input is found to be outside the domain after all, the case is corrected or
withdrawn under the [lifecycle rules](../docs/test-case-contract.md). No result
for it, including a pass, is evidence.

## Errors and other results

These situations are kept apart. The first two are defects of the Corpus. The
others are results of an execution or of a selection:

| Situation | Decode example | Encode example | Handling |
| --- | --- | --- | --- |
| Malformed document: the input has no meaning in the format | Octets with an odd number of digits | A tag `F` or `00ff` at the width 1, or an element with a `length` member | Invalid document, never executed |
| Out-of-domain input: it has a meaning, but breaks the guarantee | `0102aa` with one-octet fields | The tag `0100` at the width 1 | Invalid document for this request, never executed. The `strict` request tests such an input |
| The implementation rejects a valid input, and no stated limit explains it | A decoder refuses repeated tags | An encoder refuses the empty sequence | Fail |
| The result differs from the expected one | An element is missing | The length has the wrong byte order | Fail |
| The adapter does not declare the request or the configuration | Only the encode is declared | The tag width 3 is not declared | Unsupported |
| The input exceeds a stated limit of the implementation | A maximum number of elements | A maximum value length below that of the field | Unsupported |
| The implementation crashes, times out, or returns a malformed response | A read outside the input is trapped | The process ends without a result | Error |

- **An unexpected rejection has no reason.** The adapter reports
  `{"outcome": "reject"}`. It never uses the `truncated` or `unrepresentable`
  reasons, which are not true for a valid input. An error code of the
  implementation is a diagnostic.
- **No partial success.** If the implementation signals a failure after some
  elements, the adapter reports a rejection or an execution failure. It never
  reports the elements read or the octets written so far as the result.
- **Limits are stated, not inferred.** A limit is a property that the
  implementation specifies, by its documentation or its design. It never depends
  on the expected result or on the outcome of a check. The rules of
  [edition 3](strict-encoding.md#invalid-documents-rejections-and-other-results)
  for native tag types and output space apply. In the same way, an adapter
  provides enough room for all decoded elements.
- **The domain is not a limit.** Refusing an input because it is empty, has an
  empty value, repeats a tag, or has unsorted tags is a rejection of valid input.
  So is refusing a tag or length only because it is the greatest that its field
  can hold.

## Applicability

The registered requests are the capability declaration. There are no further
capabilities, so the assertions omit `requires`.

### Independent declarations

Support is declared for each request with its own configurations. No declaration
follows from another one:

- **Decode and encode.** An implementation that only reads declares only the
  decode, and one that only writes only the encode. The other request is
  unsupported. An implementation with both can support different widths or byte
  orders for each.
- **`valid-input` and `strict`.** Support for one is no support for the other,
  although an implementation can have both.
- **Round trips.** Support for both requests of this contract is no support for a
  [round trip](round-trip.md), whose steps are the `strict` operations.

A consumer selects a check from the standard, the rule set, the configuration,
the request, and `requires` only. It never inspects `expect` or its form. In
particular, the accepted cases of a `strict` request are not a substitute for a
`valid-input` request: an adapter that declares only `valid-input` never receives
a `strict` request.

With version 1 of the Probe protocol, an adapter declares each request in the
element of `standards` for its edition, with the `configurations` of that
operation:

| Declared | Subject | Decode check | Encode check |
| --- | --- | --- | --- |
| Decode with widths 1 and 2, encode with width 1 | All fields have the width 1 | Applicable | Applicable |
| Decode with widths 1 and 2, encode with width 1 | The tag has the width 2 | Applicable | Unsupported |
| Decode only | Any that the decode declares | Applicable | Unsupported |
| Encode only | Any that the encode declares | Unsupported | Applicable |

A restriction to certain widths or byte orders is stated in the configurations.
A limit is for inputs, such as a maximum value length. Protocol 1 has one list of
limits for the whole adapter, so the ID or description of a limit names the
operation if it applies to only one.

### Decoder

- **Complete sequences.** The interface must be specified to give access to every
  element in input order, including repeated tags. One that is specified to keep
  one value for each tag, or to return elements in another order, does not support
  the request, not even for inputs in which no tag repeats. One that is specified
  to return every element, but drops or reorders one, supports the request and
  fails the check.
- **Exact elements.** The interface must give each tag and the exact octets of
  each value, and must tell an element with an empty value from no element.
- **No rejection needed.** The interface does not have to be able to report
  malformed input. If it can report a failure, the adapter has to observe it.
  A decoder that requires the caller to pass a complete sequence, or that ends
  at an incomplete element without a signal, supports the request. Whether it
  also supports the `strict` request is decided by edition 1 alone.

### Encoder

- **Complete sequences.** The interface must be specified to take an ordered
  sequence that can repeat a tag, as in
  [edition 3](strict-encoding.md#applicability).
- **Observable output.** The interface must give the exact octets and their
  number, also for an empty output.
- **No rejection needed.** The interface does not have to be able to reject a tag
  or a length that does not fit. If it can report a failure, the adapter has to
  observe it.

The `strict` column follows from the applicability rules of edition 3:

| The encoder writes every element in order, and | `strict` | `valid-input` |
| --- | --- | --- |
| Has a way to reject a tag or length that does not fit | Supported | Supported |
| Has a way to reject, but truncates or wraps instead | Supported, and fails such checks | Supported |
| Has no way to reject | Unsupported | Supported |
| Requires the caller to pass only tags and lengths that fit | Unsupported | Supported |

### What an adapter can do

An adapter can combine the implementation's own calls and reports what they
returned. A decoder that returns one element for each call, or an encoder that
appends one, can be used for the whole sequence:

- **Decoding in steps.** The implementation reads each element. The adapter
  collects the elements in the order returned. The next position comes from the
  implementation, as in
  [edition 6](all-occurrences-lookup.md#what-an-adapter-can-do), and never from
  the adapter reading `input.octets`.
- **The end of the input.** The series ends when the implementation reports the
  end. If the implementation specifies instead that the caller continues while
  octets remain, it ends when the position equals the size of the input.
- **A result outside the input.** If a returned value or position is not inside
  the input, or the position does not advance, the adapter ends with an execution
  failure. It does not read those octets, shorten the value, or report the
  elements before it.
- **Encoding in steps.** The rules of
  [edition 3](strict-encoding.md#applicability) apply: the adapter passes every
  element in order, with the actual size of its value, and does not write, join,
  reorder, or correct octets itself.

An adapter never does any of the following:

- **Validate.** It does not check whether octets are complete or a tag or length
  fits, and does not turn a wrong result into a rejection because it looks wrong.
- **Repair or reconstruct.** It does not add, remove, sort, or merge elements,
  take a value from `input.octets`, or replace a missing answer with a default.
- **Check with the other operation.** It does not encode a decoded sequence, or
  decode encoded octets, to decide or correct a result.
- **Use the oracle.** It receives the standard, the configuration, the input, and
  the request, as the
  [consumer contract](../docs/architecture.md#consumer-contract) defines. It
  never receives the expected result. That the input is valid follows from the
  request, not from the expectation.

## Relation to other operations

| Request | Defined by | For a subject in the domain of this contract | Other subjects |
| --- | --- | --- | --- |
| `decode`, `strict`, `sequence` | [Edition 1](README.md#decode) | The same expected result as the valid-input decode | Incomplete inputs, with an expected rejection |
| `encode`, `strict`, `sequence` | [Edition 3](strict-encoding.md) | The same expected result as the valid-input encode | Tags and lengths that do not fit, with an expected rejection |
| `decode-encode` and `encode-decode`, `strict`, `sequence` | [Edition 4](round-trip.md) | The input itself is the expected result | None |

- **Existing checks do not change.** The strict decode, the strict encode, and
  the round trips keep their requests, cases, expectations, and digests. No
  existing case gets one of the new assertions.
- **Vectors can be shared.** The input and result of a reviewed strict case can be
  used in a new case with its own ID. Its rationale derives the result and shows
  the guarantee.
- **A strict result is not converted.** A `strict` and a `valid-input` check of
  the same subject are two checks, even with the same expected result. Neither
  result is reported or counted for the other.
- **Two passes are not a round trip.** They do not show that the implementation
  can pass the result of one operation to the other. In turn, a round trip is no
  evidence for either request, because complementary errors cancel out.

## Evidence and reporting

| Claim | Decode pass | Encode pass |
| --- | --- | --- |
| The operation gave the correct result for this configuration and input, including order, repeated tags, and empty values that the input has | Yes | Yes |
| The implementation rejects or safely handles incomplete octets | No | No |
| The implementation rejects a tag or length that does not fit, or does not truncate it | No | No |
| The implementation conforms to the `strict` request of the same operation | No | No |
| The other operation, a lookup, or a round trip is supported or correct | No | No |
| The implementation conforms to Fixed TLV as a whole | No | No |

- **Separate results.** Results are stated for each request. The counts of the
  two requests are never added to each other, or to those of a `strict` request
  or a round trip.
- **Named guarantee.** A published statement says that the input was guaranteed
  to be valid. It shows the `strict` request of the same operation beside it, as
  unsupported if the adapter does not declare it, or as not run.
- **Strict checks stay in use.** An implementation that supports a `strict`
  request is tested with it. The `valid-input` request is not an easier
  alternative.
- **The empty sequence can be weak evidence.** If the caller decides whether
  another element follows, an empty sequence can need no call that reads or
  writes an element. Such a pass shows nothing about the implementation.

## Not part of this contract

This contract defines none of the following. A case cannot request them:

- Any expected rejection, and any input outside the domain of its request.
- A weaker guarantee, such as octets that are complete only up to some element.
- Decoding or encoding a single element as an operation of its own.
- Lenient decoding or encoding, partial results, or recovery.
- Round trips on guaranteed valid input.
- Nested elements or typed values. A value is always opaque octets.

## Examples

These examples are informative. The results were calculated from the clauses
above, not taken from an implementation. A configuration is written as tag width
and byte order, then length width and byte order, with BE for big-endian and LE
for little-endian. An element is written as tag/value, and octets are spaced by
element.

### Valid subjects

Each row gives a decode subject, with the octets as the input and the sequence as
the result, and an encode subject, with the sequence as the input and the octets
as the result. They are two cases:

| Configuration | Octets | Sequence | Shows |
| --- | --- | --- | --- |
| 1 BE, 1 BE | (empty) | (empty) | The empty sequence |
| 1 BE, 1 BE | `0000` | `00`/(empty) | Tag zero and an empty value |
| 1 BE, 1 BE | `0201bb` `0101aa` `0200` `0101aa` | `02`/`bb`, `01`/`aa`, `02`/(empty), `01`/`aa` | Unsorted and repeated tags, equal and empty values |
| 1 BE, 1 BE | `ff030101aa` | `ff`/`0101aa` | The greatest tag, and a value that resembles an element |
| 2 LE, 2 BE | `34120003aabbcc` | `1234`/`aabbcc` | Mixed byte orders |
| 2 BE, 2 LE | `12340300aabbcc` | `1234`/`aabbcc` | The opposite byte orders |
| 1 BE, 1 BE | `10ff`, then 255 octets | `10`/(255 octets) | The greatest length of the field |
| 1 BE, 2 LE | `100001`, then 256 octets | `10`/(256 octets) | The next length in a wider field |

### Excluded inputs

No case with the `valid-input` request can use these inputs. The last column is
the result of the `strict` request of the same operation, which tests them:

| Request | Configuration | Input | Why it is excluded | `strict` result |
| --- | --- | --- | --- | --- |
| Decode | 1 BE, 1 BE | `0101aa` `02` | Ends after a tag | `truncated.header.length` |
| Decode | 1 BE, 1 BE | `0101aa` `0202bb` | Ends inside a value | `truncated.value` |
| Decode | 2 LE, 1 BE | `341201aa` `34` | Ends inside a tag | `truncated.header.tag` |
| Encode | 1 BE, 1 BE | `01`/`aa`, `0100`/`bb` | The tag 256 does not fit | `unrepresentable.tag` |
| Encode | 1 BE, 1 BE | `10`/(256 octets) | The length 256 does not fit | `unrepresentable.length` |

### Observations

All rows use one-octet fields and the third valid subject. The implementation
supports the request:

| Request | Behavior | Observation | Result |
| --- | --- | --- | --- |
| Decode | Returns every element in order | `02`/`bb`, `01`/`aa`, `02`/(empty), `01`/`aa` | Pass |
| Decode | Keeps only the first occurrence of a tag | `02`/`bb`, `01`/`aa` | Fail |
| Decode | Skips empty values | `02`/`bb`, `01`/`aa`, `01`/`aa` | Fail |
| Decode | Refuses repeated tags | Reject | Fail |
| Decode | Crashes after the first element | None | Error |
| Encode | Writes every element in order | `0201bb` `0101aa` `0200` `0101aa` | Pass |
| Encode | Sorts by tag | `0101aa` `0101aa` `0201bb` `0200` | Fail |
| Encode | Counts the header in the length | `0203bb` `0103aa` `0202` `0103aa` | Fail |
| Encode | Signals an error at the empty value | Reject | Fail |

### Case fragments

These fragments state the input and the assertion of a case for the third valid
subject. The configuration has one-octet fields. Decode:

```json
{
  "input": { "octets": "0201bb0101aa02000101aa" },
  "assertions": [
    {
      "key": "decode",
      "request": { "operation": "decode", "strictness": "valid-input", "view": "sequence" },
      "clauses": ["valid-input.guarantee", "valid-input.decode", "representation.result"],
      "expect": {
        "result": {
          "outcome": "accept",
          "elements": [
            { "tag": "02", "value": "bb" },
            { "tag": "01", "value": "aa" },
            { "tag": "02", "value": "" },
            { "tag": "01", "value": "aa" }
          ]
        }
      }
    }
  ]
}
```

Encode:

```json
{
  "input": {
    "elements": [
      { "tag": "02", "value": "bb" },
      { "tag": "01", "value": "aa" },
      { "tag": "02", "value": "" },
      { "tag": "01", "value": "aa" }
    ]
  },
  "assertions": [
    {
      "key": "encode",
      "request": { "operation": "encode", "strictness": "valid-input", "view": "sequence" },
      "clauses": ["valid-input.representable", "valid-input.encode", "encode.order", "representation.encoded"],
      "expect": { "result": { "outcome": "accept", "octets": "0201bb0101aa02000101aa" } }
    }
  ]
}
```

## Decisions

This section is informative.

| Decision | Selected | Not selected, and why |
| --- | --- | --- |
| Documents | One contract with two independent requests | One contract for each request, which would repeat the rules for guarantees, errors, and evidence |
| Numbered editions | One for each request, if they are still in use at registration | One edition for both, as edition 4 has for the round trips. There, both directions need both operations. Here, a reader and a writer can have different configurations |
| Relation to #102 | The semantics do not depend on the form of registration | Waiting for the migration, which would block the review of the semantics; reserving edition numbers, which might never be needed |
| How the guarantee is stated | In `request.strictness`, as in editions 5 and 6 | A capability, which would let an adapter that cannot reject declare `strict` and be excused from some checks |
| Input that does not fit in an encode | An invalid document | A valid case that accepts any octets, or none, which would test nothing |
| Unexpected rejection | A failed check without a reason | The `truncated` and `unrepresentable` reasons, which are not true for a valid input; unsupported, which would hide a wrong rejection |
| Encoders that truncate or wrap | Eligible for `valid-input` | Excluding them, although their behavior outside the domain is what the request does not test |
| Position outside the input | An execution failure | A shortened value or a rejection, which the implementation did not return |

[Probe protocol]: https://github.com/OpenTLV/opentlv-probe/blob/main/docs/adapter-protocol.md#handshake
