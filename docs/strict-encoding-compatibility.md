<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Strict encoding compatibility

This record describes how [Fixed TLV edition 3](../fixed/strict-encoding.md),
strict sequence encoding, fits the
[universal test case contract](test-case-contract.md) and the adapter protocol
of OpenTLV Probe, what consumers need to run its cases, and how later editions
relate to it (#67). It is informative. The contracts define the behavior, and
Probe owns its protocol and reports.

## Case contract

The common envelope expresses encoding without a change:

| Need | Where it is expressed |
| --- | --- |
| The operation | `request`: `encode`, `strict`, `sequence` |
| The sequence to encode | `normative.input.elements`, a domain member with the form of an edition 1 result |
| The expected wire octets | `octets`, the domain member of an accepted result |
| A tag or length that its field cannot hold | A valid input with an expected rejection and a leaf reason of the edition |
| Which implementations a check applies to | The registered request, which an adapter declares |

The changes are additions, as
[schema compatibility](test-case-contract.md#schema-compatibility) defines:

| Item | Change |
| --- | --- |
| `urn:opentlv:corpus:schema:case:1`, `registry:1`, `lifecycle:1` | None |
| `urn:opentlv:corpus:schema:fixed:1`, `fixed:2`, and the registry entries of editions 1 and 2 | None |
| Edition 1 and 2 cases, their IDs, and their definition digests | None |
| `urn:opentlv:corpus:schema:fixed:3` | New payload schema |
| `registry.json` | New entry for edition 3 and three `unrepresentable` reasons. The namespaces `fixed.flat` and `example.case` also permit the edition |

The namespace `fixed.flat` had no edition 3 case at registration. #68 added
[the first ones](strict-encoding-coverage.md). A
consumer that supports `case:1` and selects the payload schema through the
registry can load them. For an adapter that does not declare edition 3 they
are unsupported, and its other results do not change. A test execution that
expects fixed totals needs an update with its Corpus revision.

### What the payload schema decides

The payload schema rejects an invalid document, and accepts a sequence that
the format rejects. [Schema fixtures](../tests/README.md#schema-fixtures) show
both sides:

| One-octet fields | Schema | Fixture |
| --- | --- | --- |
| Tag `0100` | Valid, expected rejection | `valid/fixed-3/tag-overflow.json` |
| Tag `0001` | Invalid document | `invalid/fixed-3/tag-wider-than-width.json` |
| Value of 256 octets | Valid, expected rejection | `valid/fixed-3/length-overflow.json` |
| Value with an odd number of digits | Invalid document | `invalid/fixed-3/value-odd-length.json` |
| Stated `length`, or wire octets in `input` | Invalid document | `invalid/fixed-3/element-with-length.json`, `invalid/fixed-3/input-with-octets.json` |

The schema does not compute an encoding, so it does not compare the expected
result with the input. Review of the oracle decides that.

## Probe protocol 1

Protocol version 1 carries encoding without a change, because `input`,
`configuration`, and the accepted observation belong to the domain:

| Step | Encoding in protocol 1 |
| --- | --- |
| Handshake | A separate element of `standards` with the `ref` of edition 3, its request, and its own `configurations`. `capabilities` is empty |
| Request | `input` holds only `elements`. The expected octets and reason are never sent |
| Response | `{"outcome": "accept", "octets": "..."}`, or a rejection |
| Implementation limit | Status `unsupported` with the cause `limit`, and the limit declared in the handshake |
| Undeclared edition | Probe decides unsupported from the handshake and sends no request |
| Verdict | Structural equality with `result`. A rejection matches by its outcome, and the reason match is reported separately |

This was checked with Probe at
`d6f93d1edc0cc9e518bd5b5a34694b50a2af7068`, the example collection of this
change, and a temporary adapter that offers only encoding. The two encode
checks are `example.case.000005/encode`, a repeated tag, and
`example.case.000006/encode`, a tag that does not fit. The other five selected
checks, decode and lookup, are unsupported in every run:

| Adapter | Result |
| --- | --- |
| Encodes correctly | Both encode checks pass. Exit code 0 |
| Keeps one value for each tag | The repeated tag check fails. Exit code 3 |
| Reports the elements before a rejected one as a success | The check of the tag that does not fit fails. Exit code 3 |
| Declares a limit of 8-bit tags | The check of the tag that does not fit is unsupported, and the other passes. Exit code 0 |

These runs show that the format is compatible. They are not conformance
evidence for any implementation.

## Downstream requirements

Nothing in Probe has to change to execute and judge edition 3. No consumer
change is part of #67, and #69 confirms the follow-ups against the reviewed
dataset.

| Consumer | Requirement | Tracked in |
| --- | --- | --- |
| Probe | Keep the protocol, verdict rules, and exit codes | No change needed |
| Probe | State the edition of each check and separate counts for each edition and request, so that encoding is visible beside decode and lookup | [Probe #63], which covers any edition |
| TestLab | Adopt a Corpus revision that contains reviewed edition 3 cases | After #68 and #69 |
| TestLab | Declare edition 3 only for an interface that meets its [applicability rules](../fixed/strict-encoding.md#applicability), with the configurations that the encoder supports | [TestLab #84], [TestLab #85] |
| TestLab | Report an input that exceeds a native tag type or another stated limit as unsupported with the cause `limit`. Never narrow a tag, and never report a rejection that the implementation did not make | [TestLab #84], [TestLab #85] |
| TestLab | Present encode results separately. Unsupported encoding is neither a pass nor a failure | [TestLab #76], as for lookup |

An adapter accepts a tag of any length in `input.elements`. A parser that
assumes the configured width would fail on the inputs that test tag overflow.

## Later editions

An edition number is assigned when the edition is registered, in order of
registration, and none is reserved. Edition 3 defines only its encode request,
so none of these needs to wait for another, and none can change edition 3:

| Issue | Relation to edition 3 |
| --- | --- |
| #52, round trips | A new edition with a request for each direction. The existing forms can express both sides: `octets` for wire octets and `elements` for a sequence, as an input or a result. How a failure of the first or second step is represented is decided there |
| #72, encoding on guaranteed valid input | A new edition whose request has another `strictness`. It can use the input and result forms of edition 3 without the rejections |

A new edition has its own payload schema, because each schema is
self-contained and accepts one edition. The forms are shared by definition in
the contracts, not by a reference between schemas. The shared registry already
holds the `unrepresentable` reasons, which a later edition can list.

[Probe #63]: https://github.com/OpenTLV/opentlv-probe/issues/63
[TestLab #76]: https://github.com/OpenTLV/opentlv-testlab/issues/76
[TestLab #84]: https://github.com/OpenTLV/opentlv-testlab/issues/84
[TestLab #85]: https://github.com/OpenTLV/opentlv-testlab/issues/85
