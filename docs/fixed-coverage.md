<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Fixed TLV coverage

This document records which rules of the
[Fixed TLV contract](../fixed/README.md), edition 1, the conformance cases in
`fixed/cases/` exercise, and which cases form the initial snapshot for the
first test execution. It is informative. The contract defines the rules, and
each case states its own expectation and evidence; this document changes
neither and selects nothing for a consumer.

The first 18 cases form the initial execution snapshot. Cases 19 through
274 exercise the configuration matrix, and cases 275 through 282 exercise
tag boundaries and malformed input. All serials below belong to `fixed.flat`.

## Initial cases

A configuration is written as tag width and byte order, then length width
and byte order, with BE for big-endian and LE for little-endian, as in the
[contract examples](../fixed/README.md#examples). Input octets are spaced by
field for reading. Every case has one assertion, `decode`, with the request
`decode`, `strict`, `sequence`.

| Case | Configuration | Input | Expected result |
| --- | --- | --- | --- |
| `fixed.flat.000001` | 1 BE, 1 BE | (empty) | Accept, no elements |
| `fixed.flat.000002` | 1 BE, 1 BE | `2a 03 a1b2c3` | Accept: `2a`/`a1b2c3` |
| `fixed.flat.000003` | 2 BE, 2 BE | `0102 0002 aabb` `0304 0001 cc` `0506 0003 ddeeff` | Accept: `0102`/`aabb`, `0304`/`cc`, `0506`/`ddeeff` |
| `fixed.flat.000004` | 1 BE, 1 BE | `10 01 aa` `10 01 bb` `20 01 cc` `10 01 dd` | Accept: `10`/`aa`, `10`/`bb`, `20`/`cc`, `10`/`dd` |
| `fixed.flat.000005` | 2 BE, 2 BE | `abcd 0000` | Accept: `abcd`/(empty) |
| `fixed.flat.000006` | 1 BE, 1 BE | `01 00` `02 02 eeff` `03 00` | Accept: `01`/(empty), `02`/`eeff`, `03`/(empty) |
| `fixed.flat.000007` | 1 BE, 1 BE | `10 01 aa` `00 00` `20 01 bb` | Accept: `10`/`aa`, `00`/(empty), `20`/`bb` |
| `fixed.flat.000008` | 2 LE, 2 BE | `3412 0003 aabbcc` | Accept: `1234`/`aabbcc` |
| `fixed.flat.000009` | 2 BE, 2 LE | `1234 0300 aabbcc` | Accept: `1234`/`aabbcc` |
| `fixed.flat.000010` | 4 LE, 8 LE | `78563412 0200000000000000 beef` | Accept: `12345678`/`beef` |
| `fixed.flat.000011` | 8 LE, 2 BE | `efcdab8967452301 0001 5a` | Accept: `0123456789abcdef`/`5a` |
| `fixed.flat.000012` | 4 BE, 1 BE | `123456` | Reject, `truncated.header.tag` |
| `fixed.flat.000013` | 2 BE, 1 BE | `1234 01 ab` `56` | Reject, `truncated.header.tag` |
| `fixed.flat.000014` | 1 BE, 1 BE | `10 01 ab` `20` | Reject, `truncated.header.length` |
| `fixed.flat.000015` | 2 BE, 4 BE | `1234 0000` | Reject, `truncated.header.length` |
| `fixed.flat.000016` | 1 BE, 1 BE | `10 01 ab` `30 02 cd` | Reject, `truncated.value` |
| `fixed.flat.000017` | 2 BE, 2 BE | `1234 0003` | Reject, `truncated.value` |
| `fixed.flat.000018` | 1 BE, 2 LE | `10 0001 aa` | Reject, `truncated.value` |

Eleven cases expect an acceptance and seven a rejection. Every expected
rejection names a leaf reason, and both kinds of header truncation and the
value truncation are each reached at the first element and after a complete
element.

## Scenarios

| Scenario | Cases |
| --- | --- |
| Empty input | `fixed.flat.000001` |
| A single element | `fixed.flat.000002`, `fixed.flat.000005`, `fixed.flat.000008` to `fixed.flat.000011` |
| Multiple elements | `fixed.flat.000003`, `fixed.flat.000004`, `fixed.flat.000006`, `fixed.flat.000007` |
| Repeated tags, consecutive and separated | `fixed.flat.000004` |
| A zero-length value, alone, first, in the middle, and last | `fixed.flat.000005`, `fixed.flat.000006`, `fixed.flat.000007` |
| A zero tag with an empty value, which is not a terminator | `fixed.flat.000007` |
| Independent tag and length byte orders | `fixed.flat.000003`, `fixed.flat.000008` to `fixed.flat.000011`, `fixed.flat.000018` |
| Truncation in the tag field | `fixed.flat.000012`, `fixed.flat.000013` |
| Truncation in the length field | `fixed.flat.000014`, `fixed.flat.000015` |
| Truncation in the value | `fixed.flat.000016`, `fixed.flat.000017`, `fixed.flat.000018` |

The byte-order cases use multi-octet fields whose octets differ, so reading
any of their multi-octet fields in the other byte order gives a different
result: another tag, or a length that exceeds the remaining input. In
`fixed.flat.000018`, the other byte order would accept the input. The cases
cover all four pairs of tag and length byte orders:

| Tag, length | Cases |
| --- | --- |
| BE, BE | `fixed.flat.000003` |
| LE, BE | `fixed.flat.000008`, `fixed.flat.000011` |
| BE, LE | `fixed.flat.000009`, `fixed.flat.000018` |
| LE, LE | `fixed.flat.000010` |

## Clause matrix

Each clause of edition 1 is cited by at least one case, in the `clauses` of
its assertion:

| Clause | Cases |
| --- | --- |
| `configuration.tag` | `fixed.flat.000008` to `fixed.flat.000011` |
| `configuration.length` | `fixed.flat.000008` to `fixed.flat.000011`, `fixed.flat.000018` |
| `element.layout` | `fixed.flat.000002`, `fixed.flat.000012` to `fixed.flat.000015` |
| `element.tag` | `fixed.flat.000002`, `fixed.flat.000003`, `fixed.flat.000007` to `fixed.flat.000011` |
| `element.length` | `fixed.flat.000002`, `fixed.flat.000003`, `fixed.flat.000005`, `fixed.flat.000008` to `fixed.flat.000011`, `fixed.flat.000017`, `fixed.flat.000018` |
| `element.value` | `fixed.flat.000002`, `fixed.flat.000005` to `fixed.flat.000007`, `fixed.flat.000016`, `fixed.flat.000017` |
| `sequence.layout` | `fixed.flat.000003`, `fixed.flat.000004`, `fixed.flat.000006`, `fixed.flat.000007`, `fixed.flat.000013`, `fixed.flat.000014`, `fixed.flat.000016` |
| `sequence.empty` | `fixed.flat.000001` |
| `decode.subject` | `fixed.flat.000003`, `fixed.flat.000013`, `fixed.flat.000016` |
| `decode.accept` | `fixed.flat.000001` to `fixed.flat.000007` |
| `decode.reject` | `fixed.flat.000012` to `fixed.flat.000018` |
| `representation.octets` | `fixed.flat.000002`, `fixed.flat.000005`, `fixed.flat.000006` |
| `representation.tag` | `fixed.flat.000008` to `fixed.flat.000011` |
| `representation.result` | `fixed.flat.000001`, `fixed.flat.000002`, `fixed.flat.000004`, `fixed.flat.000013`, `fixed.flat.000016` |

A case cites the clauses that justify its expectation, not every clause
that a decoder applies. For example, every accepted case relies on
`representation.tag`, but only the cases where the tag byte order or width
matters cite it.

## Initial snapshot

The initial snapshot for the first test execution, [Probe #16] with stub
adapters and [TestLab #21] with the native OpenTLV adapter, is:

- **Revision.** The reviewed merge commit of #35 on `main`,
  `07e8541618ca216a83d4c7d995eadf5e58291cbb`. A test execution
  configuration pins this full commit SHA, not a branch or a release tag.
  The snapshot is the content of that commit; later commits can add or
  revise cases without changing it. No Corpus release is published for
  this snapshot: the next release follows once the integrated Corpus,
  Probe, and TestLab solution is verified as a whole.
- **Selection.** Every active conformance case: `fixed.flat.000001` through
  `fixed.flat.000018`, with the 18 checks `fixed.flat.000001/decode`
  through `fixed.flat.000018/decode`. The conformance lifecycle log has no
  events, so every case is active, and the default selection of active
  cases selects all of them.
- **Definitions.** Each case is identified by its ID and its definition
  digest, which a consumer computes from the case file at the pinned
  revision as the [definition digest](test-case-contract.md#definition-digest)
  defines. With no lifecycle events, that digest is each case's current
  digest.

The [digest vectors](test-case-contract.md#digest-vectors) and the
[example collection](../examples/README.md), with its
[lifecycle log](../examples/lifecycle.json), are part of the same commit.
A consumer can test its digest computation and lifecycle projection against
them. They are never conformance data: the `example.case` namespace belongs
to the example collection, and its results are never conformance evidence.

## Configuration matrix

Cases `fixed.flat.000019` through `fixed.flat.000274` each exercise one
configuration spelling with a single complete element. For each tag width
from 1 through 8, the length width runs from 1 through 8. Each pair of
widths has four consecutive cases in BE/BE, BE/LE, LE/BE, LE/LE order
(tag first). Select the matrix by the `configuration-matrix` tag.

The expected tag retains its full width, including a leading zero in every
multi-octet tag. Reversing any multi-octet tag changes the integer.
The length is six in every case. Reversing any multi-octet length makes
it exceed the remaining six octets. The expected value is the literal
`0000ff0200ff`, including both zero and all-ones octets. Although these
bytes themselves form two elements in a one-octet tag and length format,
`element.value` requires the entire value to be returned verbatim.

The 256 spellings represent 225 wire interpretations. With multi-octet
fields on both sides, 196 spellings each have their own interpretation.
Exactly one single-octet field gives 28 pairs, and two single-octet fields
give one group of four. Each member of a pair or quartet carries the
`byte-order-spelling` tag and links to every peer in `informative.related`.
Within each group, the input, request and expected result are identical.
Each spelling has its own check ID for execution.

## Boundary and malformed inputs

| Case serial | Wire condition | Expected strict decode |
| --- | --- | --- |
| 275 | Four eight-octet little-endian tags with empty values | Accept 0, 2^63 − 1, 2^63 and 2^64 − 1 in order, each as 16 hexadecimal digits |
| 276 | Two complete elements, then one octet of a two-octet tag | Reject with `truncated.header.tag` |
| 277 | Same prefix, then a complete tag and one octet of a two-octet length | Reject with `truncated.header.length` |
| 278 | Same prefix, then a complete header declaring two octets and only one value octet | Reject with `truncated.value` |
| 279 | Eight-octet BE length of 2^32 | Reject with `truncated.value` |
| 280 | Eight-octet LE length of 2^63 | Reject with `truncated.value` |
| 281, 282 | Eight-octet length of 2^64 − 1, BE and LE respectively | Reject with `truncated.value` |

Cases 279 through 282 each contain just 11 input octets. Comparing the
declared length with the one remaining octet establishes the rejection.
The cases require no value allocation proportional to the declared length.

[Probe #16]: https://github.com/OpenTLV/opentlv-probe/issues/16
[TestLab #21]: https://github.com/OpenTLV/opentlv-testlab/issues/21
