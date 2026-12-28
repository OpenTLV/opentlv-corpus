<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Keyed lookup compatibility

This record describes how [Fixed TLV edition 2](../fixed/keyed-lookup.md),
keyed lookup, fits the [universal test case contract](test-case-contract.md),
the adapter protocol of OpenTLV Probe, and its reports (#57). It is
informative. The contracts define the behavior, and Probe owns its protocol
and reports.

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
[schema compatibility](test-case-contract.md#schema-compatibility) defines:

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
| `run` selects by collection, case ID, and lifecycle state only | A test execution cannot select only lookup or only decode without listing the case IDs | Optional: select by edition and request |

The first two rows are required for reports that state lookup and decode
separately without a Corpus snapshot. Until then, a consumer can group the
checks by `request`, because `lookup` and `decode` are each registered by
exactly one edition.

One limitation of protocol 1 needs no action now: the handshake declares
`configurations` for a whole edition, not for each request. An adapter whose
views support different configurations cannot state that precisely. A change
would need a new protocol version, and no known adapter needs it.

Probe owns the implementation of these requirements. TestLab owns the lookup
adapters, and its reports state the two operations separately, as the
[contract](../fixed/keyed-lookup.md#lookup-conformance-and-decode-conformance)
requires.
