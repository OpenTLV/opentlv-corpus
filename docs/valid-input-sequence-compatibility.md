<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Valid-input sequence compatibility

This record describes how consumers handle the two requests of the
[valid-input sequence contract](../fixed/valid-input-sequence.md), decoding in
Fixed TLV edition 7 and encoding in edition 8: what OpenTLV Probe supports, what
a TestLab adapter has to do, and how the results are reported (#108). It is
informative. The contracts define the behavior, Probe owns its protocol and
reports, and TestLab owns its adapters.

**Status.** This record describes consumers of the numbered layout, at the revisions
that it names. Edition numbers and the declarations of an adapter below are those of
that layout. The [table of requests](../fixed/README.md#identity-and-requests) shows
what each edition is called now. OpenTLV/opentlv-probe#83 defines the declarations for
the current layout, and the [migration guide](migration-0.3.0.md) describes the change.

## Probe

Nothing in Probe has to change. This was checked with the pinned datasets of the
[decode](valid-input-decode-coverage.md#dataset) and the
[encode](valid-input-encode-coverage.md#dataset), Probe at
`bd366f0a215a6a277d4de539ecdd99437ec40a13`, and synthetic adapters:

| Need | Probe today | Change |
| --- | --- | --- |
| Carry each request, its input, and its result | Protocol 1. `input` and the accepted observation belong to the edition | None |
| Declare reading and writing with different configurations | Each edition has its own `configurations` in the handshake | None |
| Declare `valid-input` without `strict`, or the reverse | They belong to different editions | None |
| Keep input outside the guarantee away from an adapter that declares only `valid-input` | Probe sends only declared requests, and the Corpus verifies every input of these editions before the merge, see [below](#who-verifies-the-guarantee) | None |
| Keep the expected result away from the adapter | A request has the standard, the configuration, the input, and the request only | None |
| Keep a failure, missing support, a stated limit, and an execution failure apart | Verdict `fail`, `unsupported` with its cause, and an execution error | None |
| Report each request separately, also without a judged check | Report version 3, with counts for each edition and request and the list `not_judged` | None; request it with `--report-version 3` |
| Run the rest of the checks after a crash | The session ends, see [below](#failures-limits-and-execution-errors) | Optional: [Probe #87] plans it. Until then, one run for each request |
| Select only one of the requests | By case ID | Optional: [Probe #53] plans selection by metadata |

### Independent support

At the pin, 1596 checks are selected, 122 of them for the decode and 127 for the
encode. The adapters recorded every request, and each recorded input was then
classified from its configuration and content alone: octets as complete or
incomplete, and elements as fitting or not. Each of these adapters gives correct
results for what it declares, and Probe exits with 0:

| Declared | Requests received | Of these, outside the guarantee | Valid-input decode, 122 checks | Valid-input encode, 127 checks |
| --- | ---: | ---: | --- | --- |
| Valid-input decode | 122 | 0 | 122 passed | Unsupported |
| Valid-input encode | 127 | 0 | Unsupported | 127 passed |
| Both | 249 | 0 | 122 passed | 127 passed |
| Decode for the widths 1, 2, and 4, big-endian; encode for all widths, little-endian | 133 | 0 | 62 passed, 60 unsupported | 71 passed, 56 unsupported |
| Decode for all layouts; encode only for 1 / 1 and 1 / 2B | 167 | 0 | 122 passed | 45 passed, 82 unsupported |
| Decode only for 1 / 1; encode for all layouts | 167 | 0 | 40 passed, 82 unsupported | 127 passed |
| Strict decode and strict encode | 492 | 113 | Unsupported | Unsupported |
| Both round trips | 124 | 0 | Unsupported | Unsupported |
| All six sequence requests | 865 | 113 | 122 passed | 127 passed |

A layout is written as tag / length, as in the coverage documents. A one-octet
field has no byte order, so both declarations of the fourth row include it.

The strict and round-trip requests got the same separate treatment: all 410
strict decodes, 82 strict encodes, and 62 round trips in each direction passed
where they were declared, and were unsupported everywhere else. An undeclared
request was never sent and never judged, so no pass earned credit for another
request. The 113 inputs outside the guarantee are the 93 incomplete decodes and
the 20 encodes that do not fit, and only the `strict` requests received them.

**Expectations never influence the requests.** In a copy of the pin, all 249
expected results were replaced by wrong ones. The adapter that declares both
received exactly the same records, octet for octet, and Probe reported 249
failures.

### Who verifies the guarantee

Neither Probe nor an adapter verifies the guarantee, and the contract does not
ask them to. Copies of the pin with inputs outside the guarantee show what
depends on the integrity check of the Corpus:

| Change to the copy | Integrity check | Probe |
| --- | --- | --- |
| None | 0 findings | 249 passed |
| The last octet removed from all 117 decode inputs that are not empty | 117 × `case.incomplete-input` | Not run |
| The last tag replaced by the smallest one that does not fit, in all 122 encodes that are not empty | 122 × `case.unrepresentable-input` | Not run |
| The last value replaced by 256 octets, in all 50 encodes with a one-octet length that are not empty | 50 × `case.unrepresentable-input` | Not run |
| One tag, or one value of 256 octets, that does not fit | 1 × `case.unrepresentable-input` | Excludes the case as a defect of the Corpus and exits with 1. The adapter does not receive it |
| One incomplete decode input | 1 × `case.incomplete-input` | Sends it, because the payload schema cannot recognize it |

The last row is why a consumer uses only a Corpus revision whose integrity check
passed, such as a commit of `main` with successful CI. A local or changed copy
gives no guarantee, and an adapter without bounds checks can then read outside
its input.

### Failures, limits, and execution errors

Each of these adapters has one deliberate property:

| Synthetic adapter | Valid-input decode | Valid-input encode | Other declared requests | Exit code |
| --- | --- | --- | --- | ---: |
| Returns the elements before an incomplete one | 122 passed | Not declared | Strict decode: 317 passed, 93 failed | 3 |
| Truncates a tag or length that does not fit | Not declared | 127 passed | Strict encode: 62 passed, 20 failed | 3 |
| Reads and writes every tag as big-endian | 25 failed | 27 failed | Round trips: 62 passed in each direction | 3 |
| Decoder drops empty values | 64 failed | 127 passed | None | 3 |
| Decoder keeps only the first occurrence of a tag | 73 failed | 127 passed | None | 3 |
| Decoder refuses repeated tags | 73 failed | 127 passed | None | 3 |
| Encoder drops empty values | 122 passed | 66 failed | None | 3 |
| Encoder sorts by tag | 122 passed | 68 failed | None | 3 |
| Encoder refuses the empty sequence | 122 passed | 5 failed | None | 3 |
| States limits of 8 decoded elements and 255 value octets to encode, and signals them | 119 passed, 3 unsupported | 108 passed, 19 unsupported | None | 0 |
| Declares only 3 / 3 for the decode, a layout that no case has | 0 judged, 122 unsupported | 127 passed | None | 0 |
| Declares only 3 / 3 for both | 0 judged, 122 unsupported | 0 judged, 127 unsupported | None | 1 |

- **`valid-input` hides what `strict` finds.** The first two adapters pass every
  valid-input check and fail exactly the strict checks with input outside the
  guarantee.
- **A round trip hides what the single operations find.** In the third row, the
  two errors cancel out.
- **Exit code 0 does not mean that a request was judged.** Probe reports the
  reason `no-judged-checks` only if the whole run has no judged check. In the row
  before the last, only the list `not_judged` shows that the decode has no
  evidence.

An execution error ends the session. The cases run in the order of their IDs, so
in a common run a failing decoder also takes the results of the encoder:

| Synthetic adapter, both requests | Valid-input decode | Valid-input encode | Exit code |
| --- | --- | --- | ---: |
| Crashes at the first request | 0 judged, 122 errors | 0 judged, 127 errors | 1 |
| Crashes, or returns a malformed response, at the first decode of three elements | 5 passed, 117 errors | 0 judged, 127 errors | 1 |
| Crashes, or does not answer, at the first encode of three elements | 122 passed | 5 passed, 122 errors | 1 |
| The second row with one run for each request | 5 passed, 117 errors | 127 passed | 1 and 0 |

The errors are neither failures nor unsupported, and Probe took no partial
result.

These runs are not evidence for any implementation.

## Adapter requirements

These requirements apply the
[contract](../fixed/valid-input-sequence.md#applicability) to a TestLab adapter:

| Requirement | Rule in the contract |
| --- | --- |
| Declare each request with the configurations that this operation supports, from the documentation or design of the implementation and before any check is run. Never copy the configurations of the decoder to the encoder | [Independent declarations](../fixed/valid-input-sequence.md#independent-declarations) |
| Declare `strict` as well if the implementation supports it, and never replace it by `valid-input` | [Evidence and reporting](../fixed/valid-input-sequence.md#evidence-and-reporting) |
| Never check that octets are complete or that a tag or length fits, and never repair a result | [What an adapter can do](../fixed/valid-input-sequence.md#what-an-adapter-can-do) |
| Take the position of the next element from the implementation. If a value or position is outside the input, or the position does not advance, end with an execution failure | The same |
| Never decode encoded octets, or encode decoded elements, to decide a result | The same |
| Report every failure that the implementation signals as `reject` without a reason, and never the elements or octets before it | [Errors and other results](../fixed/valid-input-sequence.md#errors-and-other-results) |
| State a limit from the documentation or design. Protocol 1 has one list for the whole adapter, so the limit names its operation | The same |
| Never state the empty sequence, an empty value, a repeated or unsorted tag, or the greatest tag or length as a limit | The same |

## Reporting

The [rules for lookup and decode](keyed-lookup-compatibility.md#reporting-lookup-and-decode-separately)
apply. For these requests this means:

- **Two results.** The decode and the encode have their own counts. They are
  never added to each other, or to those of a `strict` request or a round trip,
  although 122 subjects occur in both editions.
- **The guarantee is named.** A statement says that the input was guaranteed to
  be valid, and shows the `strict` request of the same operation beside it, as a
  result, as unsupported, or as not run. "Rejects malformed input" and "handles
  malformed input safely" are never derived from it.
- **No round trip.** Passes of both requests are not reported as a round trip.
- **Named scope.** A statement names the edition, the request, the supported
  configurations, any stated limit, and the Corpus revision. The configurations
  of the two requests can differ.

### Requests without a judged check

A request with zero judged checks is always shown, with its number of selected
checks and the cause:

| Cause | Shown as | Never shown as |
| --- | --- | --- |
| The adapter does not declare the request, or no case has a supported configuration | Unsupported, 0 judged | Passed, or left out |
| Every applicable input exceeds a stated limit | Unsupported, with the limit | Failed |
| The session ended before the first answer for this request, also because of the other operation | Error, 0 judged | Unsupported, or failed |
| The run did not select the checks | Not run | Unsupported |

If the results of both operations are needed after an execution error, each
request gets its own run. The run with the error is still reported.

### Limits of the evidence

- A pass never shows how the implementation handles incomplete octets, or a tag
  or length that does not fit.
- Five checks of each request have an empty sequence. An adapter can pass them
  without a call that reads or writes an element, so they count only beside the
  others.
- The datasets have [their own](valid-input-decode-coverage.md#what-the-cases-cannot-show)
  [limits](valid-input-encode-coverage.md#what-the-cases-cannot-show), such as
  the high octets of a wide length and larger inputs.

## Integration candidates

This assessment applies the
[applicability rules](../fixed/valid-input-sequence.md#applicability) to the
layouts in the documentation of the [TestLab adapters] and, for the encoders, in
the [strict encoding assessment](strict-encoding-compatibility.md#integration-candidates).
It is a proposal: TestLab confirms the declaration. No library was run for it.
The number of checks follows from the configuration alone:

| Implementation | Decode: valid-input | Beside it: strict | Encode: valid-input | Beside it: strict |
| --- | ---: | ---: | ---: | ---: |
| OpenTLV 0.2.0, C and C++: Reader and Document, Writer | 122 | 410 | 127 | 82 |
| tlv-rs 0.3.0 | 98 | 226 | 103 | 61 |
| tlv-codec 0.2.3 | 68 | 101 | 69 | 38 |
| go-tlv 1.1.0 | 104 | 295 | No encoder | No encoder |
| uttlv 0.7.1 and the ports of Jhuster/TLV | None | None | None | None |

- **Strict first.** Every eligible implementation also supports the `strict`
  request of the same operation, so none of them needs these editions to be
  tested. The valid-input checks are an additional, separate result.
- **Tags always fit.** Unlike the strict encode, no valid-input encode has a tag
  outside the native tag type of tlv-rs or tlv-codec, so this limit makes no
  check unsupported.
- **Known differences stay failures.** TestLab documents that
  [tlv-codec] refuses empty values, which 26 of its 68 decode checks have, and
  that [go-tlv] refuses the empty input, which 5 of its 104 checks have. Both are
  valid input, so they are not limits.
- **No complete sequences.** uttlv and Jhuster/TLV keep one value for each tag,
  so they support neither request, not even for inputs in which no tag repeats.

Libraries that TestLab is still evaluating are assessed in their own issues
there. These editions matter most for one that cannot report malformed input.

## Follow-ups

| Owner | Requirement | Tracked in |
| --- | --- | --- |
| Probe | None needed for editions 7 and 8 | Not needed |
| Probe | Optional: continue after an execution error, and selection by metadata | [Probe #87], [Probe #53] |
| TestLab | Results grouped by edition and request, zero judged checks with their cause, and detection of a lost check | [TestLab #76] |
| TestLab | Valid-input decode and encode as separate results of the eligible implementations, after their strict adapters, with the [adapter](#adapter-requirements) and [reporting](#reporting) requirements of this record | No issue yet |
| TestLab | Evaluation of other libraries, including those that cannot report malformed input | [TestLab #86] |
| Corpus | Both requests in the model without numbered editions, with separate configurations for reading and writing | #102 |

The contract and the datasets are complete without these follow-ups. No
integration of a real implementation is a condition for a Corpus release.

### Relation to the migration

With one current schema for each format (#102), both requests move into the Fixed
TLV format. The results of this record have to hold there as well:

- An adapter can declare each request with its own configurations. A single
  declaration for the format would lose the fourth to sixth row of
  [independent support](#independent-support).
- The integrity check verifies the guarantee from the request, not from an
  edition number.
- `strict` and `valid-input` stay separate requests with separate counts.

[Probe #53]: https://github.com/OpenTLV/opentlv-probe/issues/53
[Probe #87]: https://github.com/OpenTLV/opentlv-probe/issues/87
[TestLab #76]: https://github.com/OpenTLV/opentlv-testlab/issues/76
[TestLab #86]: https://github.com/OpenTLV/opentlv-testlab/issues/86
[TestLab adapters]: https://github.com/OpenTLV/opentlv-testlab/blob/4df6e1d365b73666fea8c0e2f13b3bdcfe1b3a0e/docs/external-fixed-libraries.md
[go-tlv]: https://github.com/OpenTLV/opentlv-testlab/blob/4df6e1d365b73666fea8c0e2f13b3bdcfe1b3a0e/docs/go-tlv.md#runtime-coverage
[tlv-codec]: https://github.com/OpenTLV/opentlv-testlab/blob/4df6e1d365b73666fea8c0e2f13b3bdcfe1b3a0e/docs/tlv-codec.md#compatibility-mismatch
