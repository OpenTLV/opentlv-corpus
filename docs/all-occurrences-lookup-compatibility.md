<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# All-occurrences lookup compatibility

This record describes how consumers handle
[Fixed TLV edition 6](../fixed/all-occurrences-lookup.md), keyed lookup of
every occurrence of a tag: what OpenTLV Probe supports, what a TestLab adapter
has to do, and how the results are reported beside the lookups that select one
occurrence (#99). It is informative. The contracts define the behavior, Probe
owns its protocol and reports, and TestLab owns its adapters.

**Status.** This record describes consumers of the numbered layout, at the revisions
that it names. Edition numbers and the declarations of an adapter below are those of
that layout. The [table of requests](../fixed/README.md#identity-and-requests) shows
what each edition is called now. OpenTLV/opentlv-probe#83 defines the declarations for
the current layout, and the [migration guide](migration-0.3.0.md) describes the change.

## Probe

Nothing in Probe has to change. This was checked with the
[pinned dataset](all-occurrences-lookup-coverage.md#dataset), Probe at
`35c4f544993ca5b78ebeb72ae9f811e1bbef6098`, and synthetic adapters:

| Need | Probe today | Change |
| --- | --- | --- |
| Carry the request, its input, and an array of any number of values | Protocol 1. `input` and the accepted observation belong to the edition | None |
| Compare order and multiplicity | Accepted results are compared as JSON values, so another order or number of values fails | None |
| Declare `strict`, `valid-input`, and each single-value view independently | `requests` of each edition in the handshake | None |
| Keep incomplete input away from an adapter that declares only `valid-input` | Probe sends only declared requests, and every input with a `valid-input` check is complete | None |
| Keep a failure, missing support, a stated limit, and an execution failure apart | Verdict `fail`, `unsupported` with its cause, and an execution error | None |
| Report each request separately, also without a judged check | Report version 3, with counts for each edition and request and the list `not_judged` | None; request it with `--report-version 3` |
| Select only this edition or one of its requests | By case ID. A case with a complete input has checks for both requests | Optional: [Probe #53] plans selection by metadata |

### Independent support

At the pin, 1347 checks are selected. The adapters recorded every request, and
each recorded input was then classified as complete or incomplete from its
configuration and octets alone. No request contained an expectation. Each of
these adapters gives correct results for what it declares, and Probe exits
with 0:

| Declared requests | Requests received | Of these, incomplete | `all`, `strict` | `all`, `valid-input` | Single-value views, editions 2 and 5 |
| --- | ---: | ---: | --- | --- | --- |
| `all`, `strict` | 144 | 49 | 144 passed | Unsupported | Unsupported |
| `all`, `valid-input` | 95 | 0 | Unsupported | 95 passed | Unsupported |
| `all`, both | 239 | 49 | 144 passed | 95 passed | Unsupported |
| `first`, `last`, and `any`, both editions | 492 | 84 | Unsupported | Unsupported | 288 strict and 204 valid-input passed |
| All of the above | 731 | 133 | 144 passed | 95 passed | 288 strict and 204 valid-input passed |
| `all`, both, for 4L / 4L only | 15 | 3 | 9 passed, 135 unsupported | 6 passed, 89 unsupported | Unsupported |

An undeclared request was never sent and never judged. No capability earned
credit for another: not `all` for a single-value view or the reverse, and not
`strict` for `valid-input` or the reverse.

### Failures, limits, and execution errors

These adapters declare both `all` requests:

| Synthetic adapter | `strict` | `valid-input` | Exit code |
| --- | --- | --- | ---: |
| Returns the earlier occurrences for an incomplete input | 49 failed | 95 passed | 3 |
| Returns only the first occurrence | 74 failed | 74 failed | 3 |
| Drops all values between the first and the last | 36 failed | 36 failed | 3 |
| Removes repeated values | 36 failed | 36 failed | 3 |
| Sorts the values | 57 failed | 57 failed | 3 |
| Skips empty values | 32 failed | 32 failed | 3 |
| Rejects an input that repeats the queried tag | 74 failed | 74 failed | 3 |
| States a limit of two occurrences and signals it | 108 passed, 36 unsupported | 59 passed, 36 unsupported | 0 |
| Supports only 3B / 3B, a layout that no case has | 0 judged, 144 unsupported | 0 judged, 95 unsupported | 1 |

The first row shows why the two requests are separate: the same lookup passes
every `valid-input` check and fails `strict` ones. In the last row, no check was
judged. Probe names the reason `no-judged-checks` and does not report success.

Three more adapters declare only `strict` and fail to answer the first
incomplete input that has an earlier match. One crashes, one does not answer
within the time limit, and one returns a malformed response that contains
a value. The result is the same for all three: 98 checks passed, 46
are errors, and the exit code is 1. The session ends at the error, so the 45
checks after it did not run. They are errors, neither failures nor unsupported,
and Probe took no partial result.

These runs are not evidence for any implementation.

## Adapter requirements

These requirements apply the
[contract](../fixed/all-occurrences-lookup.md#what-an-adapter-can-do) to a
TestLab adapter:

| Requirement | Rule in the contract |
| --- | --- |
| Declare `all` only if the documentation or design of the implementation specifies access to every occurrence in wire order, before any check is run | [Applicability](../fixed/all-occurrences-lookup.md#applicability) |
| Declare `strict` and `valid-input` separately, and `strict` only if the interface can report a rejection and the lookup examines the whole input | The same |
| Use a native multi-value lookup, a keyed iteration, or repeated keyed lookups whose position comes from the implementation | [What an adapter can do](../fixed/all-occurrences-lookup.md#what-an-adapter-can-do) |
| Never iterate over all elements and compare the tags in the adapter, and never search a decoded sequence | The same |
| Never sort, reverse, deduplicate, filter, or complete the values, and never build them from `first` and `last` | The same |
| Continue until the implementation reports that there is no further occurrence, also after an empty or repeated value | The same |
| Discard the collected values if any call signals a failure, and report a rejection or an execution failure | The same |
| Provide room for every input of that size. Never count the occurrences to find the size | [Consumer results](../fixed/all-occurrences-lookup.md#consumer-results) |
| Never answer `first`, `last`, or `any` from the values of `all` | [Relationship to the other lookup requests](../fixed/all-occurrences-lookup.md#relationship-to-the-other-lookup-requests) |

## Reporting

The [rules for lookup and decode](keyed-lookup-compatibility.md#reporting-lookup-and-decode-separately)
and for [valid-input lookup](valid-input-lookup-compatibility.md#reporting-valid-input-lookup-separately)
apply. For `all` this means:

- **Two results.** `strict` and `valid-input` have their own counts. They are
  never added to each other or to those of another view, although 95 subjects
  have checks for both.
- **The guarantee is named.** A statement about `valid-input` says that the
  input was guaranteed to be valid, and shows the `strict` result beside it,
  or that `strict` is unsupported or was not run.
- **Named scope.** A statement names the edition, the request, the supported
  configurations, any stated limit, and the Corpus revision.

### Requests without a judged check

A request with zero judged checks is always shown, with its number of selected
checks and the cause:

| Cause | Shown as | Never shown as |
| --- | --- | --- |
| The adapter does not declare the request, or no case has a supported configuration | Unsupported, 0 judged | Passed, or left out |
| Every applicable input exceeds a stated limit | Unsupported, with the limit | Failed |
| The session ended after the handshake and before the first answer | Error, 0 judged | Unsupported |
| The run did not select the checks | Not run | Unsupported |

Exit code 0 needs only one judged check in the whole run. It does not show that
an `all` request was judged. After an execution error, the counts of the other
checks stay visible, but the request has no complete result.

### Limits of the evidence

- A pass shows the values of one tag, their number, and their order as far as
  the values differ. It never shows the order among different tags or complete
  sequence decoding.
- `valid-input` never shows how the implementation handles malformed input.
- Only one case has more than four occurrences of the queried tag. See
  [what the cases cannot show](all-occurrences-lookup-coverage.md#what-the-cases-cannot-show)
  for this and the other limits of the dataset.

## Integration candidates

This assessment applies the
[applicability rules](../fixed/all-occurrences-lookup.md#applicability) to the
source code of the implementations in the [TestLab pins] and of the candidates
that TestLab is evaluating. It is a proposal: TestLab confirms the declaration.
No library was run for it, and it predicts no results. Checks are counted from
the configuration alone.

### Native access to every occurrence

| Implementation | Native interface | Layouts | `strict` checks | `valid-input` checks |
| --- | --- | --- | ---: | ---: |
| OpenTLV 0.2.0 Document, C and C++ | Continuation: `find_child` with the previous match as `after`, until it finds none | All | 144 | 95 |
| go-tlv 1.1.0 | Multi-value: `GetByTag` on the decoded nodes | Not assessed here | Not counted | Not counted |
| [jPOS 2.1.10][jPOS source] `TLVList` | Keyed iteration: `find`, then `findNextTLV` until it returns `null` | Big-endian, both widths up to 4 | 86 | 61 |
| [libosmogsm][libosmogsm source] | Multi-value: `tlv_parse2` stores occurrence *n* of each tag in entry *n* of an array | 1 / 1 and 1 / 2B | 63 | 47 |
| [Akagi201/tlv][Akagi201 source] | Multi-value: `GetAll` | 1 / 4B, with a signed length | 9 | 6 |

- **OpenTLV Document.** The documentation of `find_child` specifies that the
  repeated call visits every duplicate in order. The complete input is parsed
  first, and a failed parse is the rejection. The adapter sets the limits for
  nodes and size, so they have to be large enough for the input.
- **go-tlv.** `GetByTag` is a lookup of the library, so calling it after the
  library's own parse is not a scan by the adapter. TestLab decides which
  requests and layouts the adapter declares.
- **jPOS.** The list holds the queried tag and the position. Tags are `int`
  values, and `findNextTLV` refuses negative ones, so tags from 2^31 are a limit
  to state. No case of this edition queries such a tag in these layouts.
- **libosmogsm.** `tlv_parse2` is specified to drop the occurrences for which
  the array has no entry, without an error. The adapter therefore sizes the
  array from the number of input octets, with one entry for each possible
  header. `tlv_parse` keeps only the first occurrence and does not support
  `all`.
- **Akagi201/tlv.** `GetAll` fits `valid-input`. Whether the interface tells an
  incomplete input from the end of the list, which `strict` needs, is part of
  the evaluation in [TestLab #90].

### No native access

| Implementation | Reason |
| --- | --- |
| uttlv 0.7.1 and the ports of Jhuster/TLV | The container keeps one value for each tag |
| OpenTLV 0.2.0 Reader, tlv-rs 0.3.0, tlv-codec 0.2.3 | They only iterate over all elements |
| TSDuck `TLVSyntax` and `Analyzer` | The same |

For these, both `all` requests are unsupported. An adapter that collected the
matching elements itself would test the adapter. AOSP `TlvBufferUtils` is not
assessed here, because [TestLab #91] first decides whether it can be used at
all.

## Follow-ups

| Owner | Requirement | Tracked in |
| --- | --- | --- |
| Probe | None needed for edition 6 | Not needed |
| Probe | Optional selection by metadata | [Probe #53] |
| TestLab | Results grouped by edition and request, zero judged checks with their cause, and detection of a lost check | [TestLab #76] |
| TestLab | `all` through the OpenTLV Document API in C and C++, after the adapters of [TestLab #79] and [TestLab #83], and the decision on `GetByTag` of go-tlv | [TestLab #96] |
| TestLab | Evaluation of the other candidates | [TestLab #87] for jPOS, [TestLab #88] for libosmogsm, [TestLab #90] for Akagi201/tlv. An integration gets its own issue |
| Corpus | Optional: more configurations and values, such as more than four occurrences in other layouts, see [what the cases cannot show](all-occurrences-lookup-coverage.md#what-the-cases-cannot-show) | No issue yet |

The contract and dataset of edition 6 are complete without these follow-ups.

[Akagi201 source]: https://github.com/Akagi201/tlv/blob/6cd014e309c78196a1264a8253666d3359545f4c/tlv.go
[jPOS source]: https://github.com/jpos/jPOS/blob/ca9aa1bc9447434d116d788a19fc91a16d529b09/jpos/src/main/java/org/jpos/tlv/TLVList.java
[libosmogsm source]: https://github.com/osmocom/libosmocore/blob/73fed749b1e0ccb8f55226adab0f023561e51ed3/src/gsm/tlv_parser.c
[Probe #53]: https://github.com/OpenTLV/opentlv-probe/issues/53
[TestLab #76]: https://github.com/OpenTLV/opentlv-testlab/issues/76
[TestLab #79]: https://github.com/OpenTLV/opentlv-testlab/issues/79
[TestLab #83]: https://github.com/OpenTLV/opentlv-testlab/issues/83
[TestLab #87]: https://github.com/OpenTLV/opentlv-testlab/issues/87
[TestLab #88]: https://github.com/OpenTLV/opentlv-testlab/issues/88
[TestLab #90]: https://github.com/OpenTLV/opentlv-testlab/issues/90
[TestLab #91]: https://github.com/OpenTLV/opentlv-testlab/issues/91
[TestLab #96]: https://github.com/OpenTLV/opentlv-testlab/issues/96
[TestLab pins]: https://github.com/OpenTLV/opentlv-testlab/blob/4df6e1d365b73666fea8c0e2f13b3bdcfe1b3a0e/pins.json
