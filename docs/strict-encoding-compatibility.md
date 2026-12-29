<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Strict encoding compatibility

This record describes how [Fixed TLV edition 3](../fixed/strict-encoding.md),
strict sequence encoding, fits the
[universal test case contract](test-case-contract.md) and the adapter protocol
of OpenTLV Probe, and how later editions relate to it (#67). It also
specifies how encode results are reported beside those of other operations,
and lists the follow-ups in Probe and TestLab (#69). It is informative. The contracts define the behavior, and
Probe owns its protocol and reports.

**Status.** This record describes consumers of the numbered layout, at the revisions
that it names. Edition numbers and the declarations of an adapter below are those of
that layout. The [table of requests](../fixed/README.md#identity-and-requests) shows
what each edition is called now. OpenTLV/opentlv-probe#83 defines the declarations for
the current layout, and the [migration guide](migration-0.3.0.md) describes the change.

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
[schema compatibility](test-case-contract.md#compatibility-of-a-change) defines:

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

Nothing in Probe has to change to execute and judge edition 3. #69 confirmed
this with the [pinned dataset](strict-encoding-coverage.md#dataset), Probe at
`f3d4ecdc41aae058be50b48cd71a68de8f264e26`, and synthetic adapters:

| Need | Probe today | Change |
| --- | --- | --- |
| Carry the request, the sequence, and the octets | Protocol 1 | None |
| Declare encoding with its own configurations | A separate element of `standards` | None |
| Match the result | Structural equality of the octets. A rejection matches by its outcome, and the reason match is separate | None |
| State a native tag type that is too narrow | A declared limit and the cause `limit` | None |
| Show the edition of each check, and counts for each edition and request | Only session totals. The edition is not a member of a check | [Probe #63], which covers any edition |
| Select only encode checks | By case ID | Optional: [Probe #53] plans selection by edition |

TestLab owns the adapters and the presentation of their results:

| Requirement | Tracked in |
| --- | --- |
| Adopt a Corpus revision that contains edition 3, such as the pin | The first of [TestLab #84], [TestLab #85], and [TestLab #92] |
| Declare edition 3 only for an interface that meets its [applicability rules](../fixed/strict-encoding.md#applicability), with the configurations that the encoder supports | [TestLab #84], [TestLab #85], [TestLab #92] |
| Report an input that exceeds a native tag type or another stated limit as unsupported with the cause `limit`. Never narrow a tag, and never report a rejection that the implementation did not make | [TestLab #84], [TestLab #85], [TestLab #92] |
| Group results by edition and request, and detect a lost check of a supported request | [TestLab #76], whose rules apply to any edition |

An adapter accepts a tag of any length in `input.elements`. A parser that
assumes the configured width would fail on the inputs that test tag overflow.

## Reporting encoding separately

The [rules for lookup and decode](keyed-lookup-compatibility.md#reporting-lookup-and-decode-separately)
apply to encoding without a change: one result for each edition and request,
unsupported operations stated, and no combined percentage. For encoding this
means:

- **Unsupported is not a failure.** An implementation without an eligible
  encoder has 82 unsupported encode checks. Its decode and lookup results do
  not change, and no known-defect declaration is needed.
- **Limits stay visible.** Checks that a stated limit makes unsupported are
  counted as unsupported, with their cause. The statement then does not claim
  that the implementation rejects tag overflow.
- **Round trips are separate.** A round trip (#52) or a decode of the output
  is not evidence for an encode check, and an encode check is not evidence
  for a round trip.

Results at the pin for synthetic adapters without errors, each of which
declares one operation. The CI result is `success` with exit code 0 in every
row:

| Adapter | Decode, 410 checks | Lookup, 267 checks | Encode, 82 checks |
| --- | --- | --- | --- |
| Encodes every configuration | Unsupported | Unsupported | 82 passed |
| Encodes every configuration with a length width of 1, 2, 4, or 8; its tag type is as wide as the field | Unsupported | Unsupported | 52 passed, 9 unsupported by the limit, 21 by the configuration |
| Decodes every configuration | 410 passed | Unsupported | Unsupported |

These runs show how the results are separated. They are not evidence for any
implementation.

## Integration candidates

This assessment applies the [applicability rules](../fixed/strict-encoding.md#applicability)
to the source code of the implementations in the [TestLab pins]. It is a
proposal: TestLab confirms the declaration, and no encoder was run for it.

| Implementation | Encoder | Applicable checks at the pin | Follow-up |
| --- | --- | --- | --- |
| OpenTLV 0.2.0 Writer, C and C++ | Appends one element for each call. It takes the tag as octets with a size, and refuses a tag of another width or a value that its length field cannot state | 82 | [TestLab #84], [TestLab #85] |
| tlv-rs 0.3.0 | Writes one element for each call. Tag widths 1 to 8, as octets; length widths 1, 2, 4, and 8 in either order | 61, of which 9 exceed the tag type | [TestLab #92] |
| tlv-codec 0.2.3 | Writes one element for each call. Tag widths 1, 2, and 4; length widths 1 to 8; big-endian | 38, of which 7 exceed the tag type | [TestLab #92] |
| go-tlv 1.1.0 | None | 0 | Not needed |
| uttlv 0.7.1 | Keeps one value for each tag, so it takes no sequence that repeats a tag | 0 | Not needed |
| Jhuster/TLV | Keeps one value for each tag, so it takes no sequence that repeats a tag | 0 | Not needed |

The OpenTLV Writer and tlv-rs take the tag as octets in wire order, so their
results [do not show](strict-encoding-coverage.md#what-the-cases-cannot-show)
that the implementation applies the tag byte order. For the Writer, a tag that
does not fit is passed with all its octets. Its refusal of the width is a
rejection by the implementation, not a limit.

Libraries that TestLab has not integrated yet are assessed in their own
issues there.

## Follow-ups

| Issue | Requirement | Depends on |
| --- | --- | --- |
| [Probe #63] | State the edition of each check, counts for each edition and request, and requests without a judged check | None |
| [TestLab #76] | Present results by edition and request, and check their coverage | None; it can use the counts of [Probe #63] later |
| [TestLab #84] | Encode adapter for the C99 Writer | [TestLab #76], [TestLab #81] |
| [TestLab #85] | Encode adapter for the C++17 Writer | [TestLab #76], [TestLab #81] |
| [TestLab #92] | Encode adapters for tlv-rs and tlv-codec | [TestLab #76] |

The adapter protocol, the verdict rules, and the exit codes of Probe need no
change. The Corpus contract and dataset of edition 3 are complete without
these follow-ups.

## Later editions

An edition number is assigned when the edition is registered, in order of
registration, and none is reserved. Edition 3 defines only its encode request,
so none of these needs to wait for another, and none can change edition 3:

| Issue | Relation to edition 3 |
| --- | --- |
| #52, round trips | Edition 4, with a request for each direction, as the [round-trip contract](../fixed/round-trip.md) defines (#79), registered (#80). It uses the existing forms for both sides: `octets` for wire octets and `elements` for a sequence, as an input or a result. A failure of the first or second step is a rejection whose reason names the step |
| #72, encoding on guaranteed valid input | Edition 8, whose request has another `strictness`, as the [valid-input sequence contract](../fixed/valid-input-sequence.md#encode) defines (#105), registered (#107). It uses the input and result forms of edition 3 without the rejections |

A new edition has its own payload schema, because each schema is
self-contained and accepts one edition. The forms are shared by definition in
the contracts, not by a reference between schemas. The shared registry already
holds the `unrepresentable` reasons, which a later edition can list.

[Probe #53]: https://github.com/OpenTLV/opentlv-probe/issues/53
[Probe #63]: https://github.com/OpenTLV/opentlv-probe/issues/63
[TestLab #76]: https://github.com/OpenTLV/opentlv-testlab/issues/76
[TestLab #81]: https://github.com/OpenTLV/opentlv-testlab/issues/81
[TestLab #84]: https://github.com/OpenTLV/opentlv-testlab/issues/84
[TestLab #85]: https://github.com/OpenTLV/opentlv-testlab/issues/85
[TestLab #92]: https://github.com/OpenTLV/opentlv-testlab/issues/92
[TestLab pins]: https://github.com/OpenTLV/opentlv-testlab/blob/4df6e1d365b73666fea8c0e2f13b3bdcfe1b3a0e/pins.json
