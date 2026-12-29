<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Round-trip compatibility

This record describes how consumers handle
[Fixed TLV edition 4](../fixed/round-trip.md), round trips in both directions:
what OpenTLV Probe supports, what a TestLab adapter has to do, and how
round-trip results are reported beside those of the standalone operations
(#82). It is informative. The contracts define the behavior, Probe owns its
protocol and reports, and TestLab owns its adapters.

**Status.** This record describes consumers of the numbered layout, at the revisions
that it names. Edition numbers and the declarations of an adapter below are those of
that layout. The [table of requests](../fixed/README.md#identity-and-requests) shows
what each edition is called now. OpenTLV/opentlv-probe#83 defines the declarations for
the current layout, and the [migration guide](migration-0.3.0.md) describes the change.

## Probe

Nothing in Probe has to change. This was checked with the
[pinned dataset](round-trip-coverage.md#dataset), Probe at
`1e847ebec29abcf80a926431fbf84817d3361486`, and synthetic adapters:

| Need | Probe today | Change |
| --- | --- | --- |
| Carry both requests, their inputs, and their results | Protocol 1. `input` and the accepted observation belong to the edition | None |
| Declare each direction | A separate element of `requests` under edition 4 | None |
| Declare the configurations | One `configurations` for the edition. Both directions need the same two operations under the same configuration, so they never differ | None |
| Match the result | Structural equality of the octets or the elements | None |
| Name the step that rejected | The `reason` of the observation. The check fails whatever the reason is, and the report keeps it in the response | None |
| State an implementation limit in either step | Status `unsupported` with the cause `limit`. The step goes into `detail` | None |
| Keep loss, missing support, and crashes apart | Verdict `fail`, `unsupported`, and an execution error | None |
| Report each direction separately | [Report version 3][Probe #63], with counts for each edition and request and a list of requests without a judged check | None; request it with `--report-version 3` |
| Select only round trips | By case ID | Optional: [Probe #53] plans selection by edition |

Probe cannot see the intermediate result, and does not need to. The edition
[leaves it out of the observation](../fixed/round-trip.md#decisions), so that a
check judges the round trip only. An adapter can describe it in `detail`,
which never affects a verdict.

### Observed results

Checks passed at the pin. Every adapter except the second and third declares
decode, encode, and both round trips for every configuration. None declares
lookup, so its 267 checks are unsupported in every run:

| Synthetic adapter | Decode, 410 | Encode, 82 | Decode→encode, 62 | Encode→decode, 62 | Exit code |
| --- | --- | --- | --- | --- | ---: |
| No error | 410 | 82 | 62 | 62 | 0 |
| Declares decode and encode only | 410 | 82 | Unsupported | Unsupported | 0 |
| Declares encode→decode only | Unsupported | Unsupported | Unsupported | 62 | 0 |
| The decoder keeps the first occurrence of each tag | 395, 15 failed | 82 | 43, 19 failed | 43, 19 failed | 3 |
| The decoder sorts by tag | 394, 16 failed | 82 | 42, 20 failed | 42, 20 failed | 3 |
| The decoder refuses repeated tags | 395, 15 failed | 82 | 43, 19 failed with `round-trip.first-step` | 43, 19 failed with `round-trip.second-step` | 3 |
| Both operations exchange the tag byte order | 151, 259 failed | 51, 31 failed | 62 | 62 | 3 |
| Returns the input of a round trip | 410 | 82 | 62 | 62 | 0 |
| States a limit of 255 octets for a value | 395, 15 unsupported | 60, 22 unsupported | 47, 15 unsupported | 47, 15 unsupported | 0 |

The shared tag byte order error passes every round trip and fails only
standalone checks. Returning the input passes everything. A round-trip result
therefore needs the standalone results and a review of the adapter beside it.
The runs are not evidence for any implementation.

## Adapter requirements

These requirements apply the [contract](../fixed/round-trip.md) to a TestLab
adapter:

| Requirement | Rule in the contract |
| --- | --- |
| Call the public decoder and encoder of the implementation, one after the other. Never replace a step with adapter code or another library | [Applicability](../fixed/round-trip.md#applicability) |
| Build the input of the second step only from what the first step returned, with every element, in the returned order. Never read the request input again, and never sort, merge, complete, or validate | [The intermediate result](../fixed/round-trip.md#the-intermediate-result) |
| Never use a function that returns the original octets in place of encoding | The same |
| Show in the adapter review that the second step cannot reach the request input. Add a control with a lossy or reordering step, whose error has to appear in the observation | The same |
| Return loss or reordering as observed, as an acceptance. The check then fails | [Failures](../fixed/round-trip.md#failures) |
| Report a rejection as `round-trip.first-step` or `round-trip.second-step`, and the native error as a diagnostic | The same |
| Report an input beyond a stated limit as `unsupported` with the cause `limit`. Never declare a limit or withdraw a request because a check failed | The same |
| Treat too little output space as an adapter defect, never as a rejection | [Edition 3](../fixed/strict-encoding.md#invalid-documents-rejections-and-other-results) |
| Declare a direction only if both operations are supported as complete strict sequences under the declared configurations | [Applicability](../fixed/round-trip.md#applicability) |

## Reporting round trips separately

The [rules for lookup and decode](keyed-lookup-compatibility.md#reporting-lookup-and-decode-separately)
apply without a change: one result for each edition and request, unsupported
requests stated, and no combined percentage. For round trips this means:

- **Two results.** Decode→encode and encode→decode have their own counts.
  They are not added up, and neither is evidence for the other.
- **Standalone results beside them.** A published round-trip result shows the
  decode result of edition 1 and the encode result of edition 3 for the same
  implementation revision, configurations, and Corpus revision, or states that
  they were not run. If the two standalone operations run through other
  adapters, the report names them.
- **No substitution.** A passed round trip never fills in for a failed,
  unsupported, or missing standalone check, and two passed standalone checks
  never count as a round trip.
- **Unsupported or lost.** An implementation without both operations has 62
  unsupported checks in each direction. One that runs both and loses an
  element has failed checks. Known-defect declarations keep them failed.
- **Statements.** "Preserves the input" is a statement about the checked
  subjects of one direction. "Decodes correctly" or "encodes correctly" is not
  a statement about round trips.

## Integration candidates

This assessment applies the [applicability rules](../fixed/round-trip.md#applicability)
to the source code of the implementations in the [TestLab pins]. It is a
proposal: TestLab confirms the declaration, and no library was run for it.

| Implementation | Decoder and encoder | Applicable checks in each direction |
| --- | --- | ---: |
| OpenTLV 0.2.0, C and C++ | Reader and Writer. Both use the same element type, so an element can be passed on as it is | 62 |
| tlv-rs 0.3.0 | `RawTLV`, read and written one element at a time. Length widths 1, 2, 4, and 8 | 46 |
| tlv-codec 0.2.3 | `TlvIter` and `Encoder`. Tag widths 1, 2, and 4; big-endian | 26 |
| go-tlv 1.1.0 | No encoder | 0 |
| uttlv 0.7.1 and Jhuster/TLV | Keep one value for each tag, so neither operation handles the complete sequence | 0 |

- **OpenTLV and tlv-rs.** Both take and return the tag as octets in wire
  order. A round trip through them passes these octets on, so it does not show
  the [tag byte order](round-trip-coverage.md#what-the-cases-cannot-show).
- **OpenTLV Document.** It can parse and encode a flat sequence as well, on a
  path of its own. TestLab decides whether to add it. It would be a separate
  result.
- **tlv-codec.** Its decoder returns an error for an empty value, and its
  encoder writes one. Of its 26 applicable checks in each direction, 6 have an
  empty value. From the source, they are expected to fail with
  `round-trip.first-step` for decode→encode and `round-trip.second-step` for
  encode→decode. This is a failure, not a limit or missing support, and
  matches the [mismatch that TestLab recorded][TestLab tlv-codec] for decoding.

Libraries that TestLab has not integrated yet are assessed in their own issues
there.

## Follow-ups

| Owner | Requirement | Tracked in |
| --- | --- | --- |
| Probe | None needed for edition 4. Counts for each edition and request exist | [Probe #63], closed |
| Probe | Optional selection by edition | [Probe #53] |
| TestLab | Results grouped by edition and request, and detection of a lost check | [TestLab #76], whose rules apply to any edition |
| TestLab | Standalone encode results for the candidates | [TestLab #84], [TestLab #85], [TestLab #92] |
| TestLab | Round-trip adapters for OpenTLV, tlv-rs, and tlv-codec, a Corpus revision with edition 4, and the [adapter](#adapter-requirements) and [reporting](#reporting-round-trips-separately) requirements of this record | No issue yet. [TestLab #80] and [TestLab #92] leave round trips out of their scope |
| Corpus | None | Not needed |

The contract and dataset of edition 4 are complete without these follow-ups.

[Probe #53]: https://github.com/OpenTLV/opentlv-probe/issues/53
[Probe #63]: https://github.com/OpenTLV/opentlv-probe/issues/63
[TestLab #76]: https://github.com/OpenTLV/opentlv-testlab/issues/76
[TestLab #80]: https://github.com/OpenTLV/opentlv-testlab/issues/80
[TestLab #84]: https://github.com/OpenTLV/opentlv-testlab/issues/84
[TestLab #85]: https://github.com/OpenTLV/opentlv-testlab/issues/85
[TestLab #92]: https://github.com/OpenTLV/opentlv-testlab/issues/92
[TestLab pins]: https://github.com/OpenTLV/opentlv-testlab/blob/4df6e1d365b73666fea8c0e2f13b3bdcfe1b3a0e/pins.json
[TestLab tlv-codec]: https://github.com/OpenTLV/opentlv-testlab/blob/4df6e1d365b73666fea8c0e2f13b3bdcfe1b3a0e/docs/tlv-codec.md#compatibility-mismatch
