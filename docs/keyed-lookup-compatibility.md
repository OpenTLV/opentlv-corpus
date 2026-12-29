<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Keyed lookup compatibility

This record describes how [Fixed TLV edition 2](../fixed/keyed-lookup.md),
keyed lookup, fits the [universal test case contract](test-case-contract.md),
the adapter protocol of OpenTLV Probe, and its reports (#57). It also
specifies how lookup results are reported beside decode results, and lists
the follow-ups in Probe and TestLab (#59). It is informative. The contracts
define the behavior, and Probe owns its protocol and reports.

**Status.** This record describes consumers of the numbered layout, at the revisions
that it names. Edition numbers and the declarations of an adapter below are those of
that layout. The [table of requests](../fixed/README.md#identity-and-requests) shows
what each edition is called now. OpenTLV/opentlv-probe#83 defines the declarations for
the current layout, and the [migration guide](migration-0.3.0.md) describes the change.

## Case contract

The common envelope expresses lookup without a change:

| Need | Where it is expressed |
| --- | --- |
| The operation and the occurrence selection | `request`: `lookup`, `strict`, and `first`, `last`, or `any` |
| The queried tag | `normative.input.tag`, a domain member |
| A selected value, or absence | The domain members of an accepted result: `selected` with one value or none |
| A free choice among occurrences | `one_of` with the basis `permitted-alternatives` |
| Incomplete input | A rejection with a leaf reason of the edition |
| Which implementations a check applies to | The registered requests, which an adapter declares one by one |

The changes are additions, as
[schema compatibility](test-case-contract.md#compatibility-of-a-change) defines:

| Item | Change |
| --- | --- |
| `urn:opentlv:corpus:schema:case:1`, `registry:1`, `lifecycle:1` | None |
| `urn:opentlv:corpus:schema:fixed:1` and the registry entry of edition 1 | None |
| Edition 1 cases, their IDs, and their definition digests | None |
| `urn:opentlv:corpus:schema:fixed:2` | New payload schema |
| `registry.json` | New entry for edition 2. The namespaces `fixed.flat` and `example.case` also permit it |

A consumer that supports `case:1` and selects the payload schema through the
registry can load edition 2 cases. An adapter that declares only edition 1
gets the result unsupported for them, and its edition 1 results do not
change. The total number of selected and unsupported checks does change once
the conformance collection has edition 2 cases, so a test execution that
expects fixed totals needs an update with its Corpus revision.

## Probe protocol 1

Protocol version 1 carries lookup without a change, because `input`,
`configuration`, and the accepted observation belong to the domain:

| Step | Lookup in protocol 1 |
| --- | --- |
| Handshake | A separate element of `standards` with the `ref` of edition 2 and only the views that the implementation provides. `capabilities` is empty |
| Request | `input` holds `octets` and `tag`, and `request` names the view |
| Response | `{"outcome": "accept", "selected": [...]}`, or a rejection. Absence is an acceptance with an empty `selected` |
| Undeclared view or edition | Probe decides unsupported from the handshake and sends no request |
| Verdict | Structural equality with `result`, or with one alternative of `one_of` |

This was checked with Probe at
`d1c9d9737ab5c8524a24e2d75642cc91e96d5e6c`, the example collection of this
change, and a temporary adapter that offers only lookup:

| Adapter | Result |
| --- | --- |
| Declares all three views | The 3 lookup checks pass and the 2 selected decode checks are unsupported. Exit code 0 |
| Declares only `first` | `lookup-first` passes, and the other 4 checks are unsupported. Exit code 0 |
| Returns the last value for `first` | `lookup-first` fails with a difference at `/selected/0`, and the other lookup checks pass. Exit code 3 |

These runs show that the format is compatible. They are not conformance
evidence for any implementation.

## Gaps

Edition 2 needs no new protocol version, and Probe can execute and judge its
checks as it is. These gaps concern reporting and selection:

| Gap in Probe | Consequence | Requirement for the follow-up |
| --- | --- | --- |
| A check in report versions 1 and 2 has no member for its edition or rule set. The edition appears only in the text of some support details | A statement about lookup must name the edition, but a reader has to look it up in the Corpus or infer it from `request` | Record `normative.standard`, `ref` and `rules`, unchanged for every check. The report objects are closed, so this needs a new report version |
| `counts` and the summary cover all checks of a session together | Lookup and decode results are not separated. The consumer has to group `checks` itself | Provide the same counts for each combination of edition, rule set, and request, computed generically and without domain logic. The totals keep their meaning |
| The CI result is `success` when at least one check is judged and none fails, although all other checks are unsupported | Exit code 0 for a lookup-only adapter can be mistaken for full Fixed TLV conformance | Keep the exit code rules. Show in the summary and the report each request without a judged check, so that unsupported decoding is visible |
| `run` selects by collection, case ID, and lifecycle state only | A test execution cannot select only lookup or only decode without listing the case IDs | Optional: select by edition |

The first three rows are the scope of [Probe #63]. The last row needs no
separate change: [Probe #53] plans selection by edition, which already
separates lookup from decode. Until the reports state the edition, a consumer
can group the checks by `request`, because `lookup` and `decode` are each
registered by exactly one edition.

One limitation of protocol 1 needs no action now: the handshake declares
`configurations` for a whole edition, not for each request. An adapter whose
views support different configurations cannot state that precisely. A change
would need a new protocol version, and no known adapter needs it.

Probe owns the implementation of these requirements, and TestLab owns the
lookup adapters and the presentation of their results.

## Reporting lookup and decode separately

The [contract](../fixed/keyed-lookup.md#lookup-conformance-and-decode-conformance)
requires separate statements for the two operations. TestLab, and any other
consumer that publishes results, applies this as follows:

- **One result for each request.** State the selected, judged, passed, failed,
  unsupported, and error counts for edition 1 `decode` and for each edition 2
  view. Do not add them up to one conformance statement or percentage.
- **Unsupported is stated.** An operation or view without a judged check is
  shown as unsupported, with its number of checks. It is not omitted, and it
  is neither a pass nor a failure.
- **Success is not conformance.** The CI result `success` means that at least
  one check was judged and that no mismatch is unresolved. It does not say
  which operations were judged.
- **Named scope.** A lookup statement names the edition, the view, the
  supported configurations if they are restricted, and the Corpus revision.

### Example: a lookup-only implementation

An adapter declares only the view `last`, for every configuration, and passes
every applicable check at the [pinned dataset](keyed-lookup-coverage.md#dataset):

| Edition and request | Selected | Judged | Passed | Unsupported | Statement |
| --- | ---: | ---: | ---: | ---: | --- |
| Edition 1, `decode`, `sequence` | 410 | 0 | 0 | 410 | Strict sequence decoding is unsupported |
| Edition 2, `lookup`, `first` | 77 | 0 | 0 | 77 | Unsupported |
| Edition 2, `lookup`, `last` | 77 | 77 | 77 | 0 | Passes every check of this view |
| Edition 2, `lookup`, `any` | 77 | 0 | 0 | 77 | Unsupported |

Probe reports the CI result `success` and exit code 0, with 77 checks judged
and 564 unsupported. The counts were confirmed with a synthetic adapter and
Probe at `3679e15b174af55c85941528c6edf7535bd1cba1` (#59). They are not
evidence for any implementation.

This implementation has not shown strict sequence decoding or full Fixed TLV
conformance. An implementation that overwrites earlier occurrences and one
that keeps every element in order can both produce this result.

### Claims about repeated tags and wire order

The contract defines what a check [can show](../fixed/keyed-lookup.md#observability).
A published statement goes no further:

| Evidence | Supported statement | Unsupported statement |
| --- | --- | --- |
| `first` or `last` passes on occurrences with different values | The lookup returned the first or last occurrence | The other occurrences were kept, or were lost |
| `first` or `last` passes on equal values or a single occurrence | The lookup returned the right value | The lookup selects the first or last occurrence |
| `any` passes | The lookup returned one of the occurrences | Which occurrence the implementation prefers |
| `first` or `last` fails with the value of another occurrence | The lookup selected another occurrence | The requested occurrence was lost |
| Any lookup result | None about the number of occurrences or the order of different tags | Repeated tags or wire order are preserved |
| `decode` `sequence` passes on repeated tags | The decoder returned every occurrence in wire order for that input | The lookup of the implementation selects a certain occurrence |

A source review or a direct API experiment can show more, for example that a
parser replaces earlier values. Such a statement cites that evidence and is
not presented as a result of a check.

## Integration candidates

TestLab examined these libraries for edition 1 at the revisions in its
[pins][TestLab pins]. Each keeps one value for each tag, so strict sequence
decoding is unsupported. The assessment below applies the
[applicability rules](../fixed/keyed-lookup.md#applicability) of edition 2 to
their source code. It is a proposal: TestLab confirms the declaration, and no
library was run for it.

| | uttlv 0.7.1 (Python) | Jhuster/TLV (Java) | Jhuster/TLV (C) |
| --- | --- | --- | --- |
| Tells a value, absence, and a rejection apart | Yes: a value, a key error, and a parse exception | Yes: a value, `null`, and a parse exception | No: the parse function has no result for a rejected input |
| Repeated tag | A later value replaces an earlier one | A later value replaces an earlier one | The first value is kept |
| Views to declare | `last` | `last` | None; lookup is unsupported |
| Configurations | Widths 1 to 4 with a shared byte order | Four-octet little-endian tag and length | The native `int`, the same layout on the tested host |
| Applicable checks at the pin | 47 of 77: 30 accepted and 17 rejected inputs | 0 of 77 | 0 |
| Known limit | Tags above 65535, one of the 47 checks | None identified | Not applicable |

A Probe check and a direct API experiment answer different questions:

| | Probe check | Direct API experiment |
| --- | --- | --- |
| Input and expectation | A Corpus case, with its contract | Chosen by TestLab, without a normative expectation |
| Result | A verdict for a declared request | A recorded observation without a verdict |
| Can show | Only the lookup result | Also details without a request, such as the iteration order of keys |

A check replaces an experiment only where it observes the same behavior for
an applicable configuration. The iteration order of uttlv and of the C port,
and the first value that the C port keeps, therefore stay direct observations.
The Java observations can be replaced only with cases 488 to 499, which #63
added after the pin.

## Follow-ups

| Issue | Requirement | Depends on |
| --- | --- | --- |
| [Probe #63] | State the edition of each check, counts for each edition and request, and requests without a judged check | None |
| #63 | Lookup cases with four-octet little-endian fields. Added as [`fixed.flat.000488` to `fixed.flat.000499`](keyed-lookup-coverage.md#four-octet-little-endian-fields) | None |
| [TestLab #76] | Adopt a Corpus revision with edition 2, and present lookup and decode separately | None; it can use the counts of [Probe #63] later |
| [TestLab #77] | Lookup adapter for uttlv | [TestLab #76] |
| [TestLab #78] | Lookup adapter for Jhuster/TLV Java, and the record for the C port | [TestLab #76], #63 |

The adapter protocol, its handshake, and the exit codes of Probe need no
change. The Corpus contract and dataset of edition 2 are complete without
these follow-ups.

[Probe #53]: https://github.com/OpenTLV/opentlv-probe/issues/53
[Probe #63]: https://github.com/OpenTLV/opentlv-probe/issues/63
[TestLab #76]: https://github.com/OpenTLV/opentlv-testlab/issues/76
[TestLab #77]: https://github.com/OpenTLV/opentlv-testlab/issues/77
[TestLab #78]: https://github.com/OpenTLV/opentlv-testlab/issues/78
[TestLab pins]: https://github.com/OpenTLV/opentlv-testlab/blob/4df6e1d365b73666fea8c0e2f13b3bdcfe1b3a0e/pins.json
