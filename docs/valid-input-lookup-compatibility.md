<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Valid-input lookup compatibility

This record describes how consumers handle
[Fixed TLV edition 5](../fixed/valid-input-lookup.md), keyed lookup on
guaranteed valid input: what OpenTLV Probe supports, what a TestLab adapter
has to do, and how the results are reported beside strict lookup and sequence
decoding (#91). It is informative. The contracts define the behavior, Probe
owns its protocol and reports, and TestLab owns its adapters.

**Status.** This record describes consumers of the numbered layout, at the revisions
that it names. Edition numbers and the declarations of an adapter below are those of
that layout. The [table of requests](../fixed/README.md#identity-and-requests) shows
what each edition is called now. OpenTLV/opentlv-probe#83 defines the declarations for
the current layout, and the [migration guide](migration-0.3.0.md) describes the change.

## Probe

Nothing in Probe has to change. This was checked with the
[pinned dataset](valid-input-lookup-coverage.md#dataset), Probe at
`ff5bbc3273d132a43310d29109dd7622870accc4`, and synthetic adapters:

| Need | Probe today | Change |
| --- | --- | --- |
| Carry the request, its input, and its result | Protocol 1. `input` and the accepted observation belong to the edition | None |
| Keep malformed input away from an adapter that cannot reject it | Probe sends only declared requests, and every edition 5 input is complete | None |
| Tell the adapter that the input is guaranteed | `strictness` of the request is `valid-input` | None |
| Declare each view, and restrict the configurations | `requests` and `configurations` of the edition in the handshake | None |
| Judge an unexpected rejection | A rejection without a reason fails the check | None |
| Keep a failure, missing support, a stated limit, and a crash apart | Verdict `fail`, `unsupported` with its cause, and an execution error | None |
| Report valid-input and strict lookup separately | Report version 3, with counts for each edition and request and a list of requests without a judged check | None; request it with `--report-version 3` |
| Select only valid-input lookup | By case ID | Optional: [Probe #53] plans selection by edition |

### Observed results

At the pin, 1108 checks are selected: 410 decode, 288 strict lookup, 82
encode, 124 round-trip, and 68 for each valid-input view. The adapters recorded
every request, and each recorded input was then classified as complete or
incomplete from its configuration and octets alone. No request contained an
expectation.

| Synthetic adapter | Requests received | Of these, incomplete | Valid-input lookup | Strict lookup | Decode | Exit code |
| --- | ---: | ---: | --- | --- | --- | ---: |
| Valid-input only, all views | 204 | 0 | 204 passed | Unsupported | Unsupported | 0 |
| Valid-input only, `last` | 68 | 0 | 68 passed, 136 unsupported | Unsupported | Unsupported | 0 |
| Valid-input only, `first`, 4L / 4L only | 6 | 0 | 6 passed, 198 unsupported | Unsupported | Unsupported | 0 |
| Valid-input only, `first`, 4B / 4B only | 0 | 0 | Unsupported | Unsupported | Unsupported | 1 |
| Strict lookup only | 288 | 84 | Unsupported | 288 passed | Unsupported | 0 |
| Decode and both lookups | 902 | 177 | 204 passed | 288 passed | 410 passed | 0 |
| `first` for both, never reads past a match | 164 | 28 | 68 passed, 136 unsupported | 77 passed, 19 failed, 192 unsupported | Unsupported | 3 |

The first four rows show the purpose of the edition. An adapter that declares
only valid-input lookup never received an incomplete input, and got no result,
and therefore no credit, for strict lookup or decoding. The strict-only adapter
got no credit for edition 5 either. The last row shows why the two are
separate: the same lookup passes every valid-input check and fails strict ones.

The verdicts for errors are as the contract requires:

| Synthetic adapter, valid-input only, all views | Result of the 204 checks | Exit code |
| --- | --- | ---: |
| Returns the last occurrence for every view | 14 failed, all `first` | 3 |
| Reports an empty value as absent | 15 failed | 3 |
| Rejects sequences with repeated tags | 108 failed | 3 |
| Rejects every input | 204 failed | 3 |
| States a limit of 65535 for tags | 111 passed, 93 unsupported | 0 |
| Crashes on the empty input | 12 passed, 192 errors | 1 |

- **A crash ends the session.** Probe does not run the checks after it. They
  are errors, not failures and not unsupported.
- **An empty selection is not a success.** The 4B / 4B adapter has no
  applicable check, so Probe exits with 1.

These runs are not evidence for any implementation.

## Adapter requirements

These requirements apply the
[contract](../fixed/valid-input-lookup.md#what-an-adapter-can-do) to a TestLab
adapter:

| Requirement | Rule in the contract |
| --- | --- |
| Declare only the views that the documentation or design of the implementation specifies, before any check is run | [Applicability](../fixed/valid-input-lookup.md#applicability) |
| Declare `strict` only if the interface can also report a rejection and the implementation examines the whole input. Never add a rejection in the adapter to reach it | The same |
| Use a call that tells an empty value from absence. A call that gives one answer for "absent" and "output buffer too small" needs a buffer that is always large enough, or another call | [Distinguishable results](../fixed/valid-input-lookup.md#applicability) |
| Never check that the input is complete, and never search the input or a decoded sequence | [What an adapter can do](../fixed/valid-input-lookup.md#what-an-adapter-can-do) |
| Report every failure that the implementation signals as `reject` without a reason, and the native error as a diagnostic. Never report it as absence | [Unexpected rejections](../fixed/valid-input-lookup.md#unexpected-rejections-and-other-results) |
| Return the empty input to the implementation as it is. Refusing it is a failure, not a limit | The same |
| State limits from the documentation or design, never because a check failed | The same |

## Reporting valid-input lookup separately

The [rules for lookup and decode](keyed-lookup-compatibility.md#reporting-lookup-and-decode-separately)
apply without a change. For valid-input lookup this means:

- **Separate counts.** Each valid-input view has its own counts. They are never
  added to those of the strict view with the same name, although 68 subjects
  occur in both.
- **The strict results beside them.** A published result shows strict lookup and
  strict sequence decoding for the same implementation revision and Corpus
  revision. They are stated as unsupported if the adapter does not declare
  them, or as not run.
- **The guarantee is named.** The statement says that the input was guaranteed
  to be valid. "Rejects malformed input" and "handles malformed input safely"
  are never derived from it.
- **No replacement.** A lost or failed strict check is not made up for by a
  passed valid-input check, not even for the same octets and tag.
- **Exit code 0 is not conformance.** The first three adapters above exit with 0
  while most checks are unsupported.

## Integration candidates

This assessment applies the
[applicability rules](../fixed/valid-input-lookup.md#applicability) to the
source code of the implementations in the [TestLab pins]. It is a proposal:
TestLab confirms the declaration, and no library was run for it. Checks are
counted from the configuration alone.

### Jhuster/TLV

The four ports are separate implementations with different results. All of them
parse the input into a container with one value for each tag, and have a lookup
by tag that tells an empty value from absence:

| | C | C++ | Java | Android |
| --- | --- | --- | --- | --- |
| Lookup to observe | `tlv_box_get_bytes_ptr` | `GetBytesValuePtr` | `getBytesValue` | `getBytesValue` |
| Repeated tag | `key_list_add` refuses the later one, so the first is kept | The later one replaces the earlier | The same as C++ | The same as C++ |
| View to declare | `first` | `last` | `last` | `last` |
| Layout | The native `int` twice: 4L / 4L on a little-endian host with a four-octet `int` | 4B / 4B with a four-octet `int` | 4L / 4L | 4L / 4L |
| Reports malformed input | No: the parse function always returns a container | No: `Parse` returns false only for a null buffer or a used object | Yes, by an exception | Yes, by an exception |
| Strict lookup, edition 2 | Unsupported | Unsupported | `last` | `last` |
| Valid-input lookup, edition 5 | Eligible | Eligible, but no case has this layout | Eligible | Eligible |
| Applicable edition 5 checks | 6: 769–774 | 0 | 6: 769–774 | 6: 769–774 |

- **C.** This is the implementation that needs edition 5: strict lookup stays
  unsupported, and the six `first` checks are its only applicable ones. They
  cover a present tag, an empty value, an absent tag, the empty sequence, and
  two and three occurrences. `tlv_box_get_bytes` returns the same error for an
  absent tag and a buffer that is too small, so the pointer variant is the
  better observation. The parser reads through unaligned `int` pointers and
  does not check lengths, which the guarantee does not make safe in general.
- **C++.** An adapter has nothing to run until the Corpus has lookup cases with
  the layout 4B / 4B. In addition, `tlv_box.cpp` calls `htonll` and `ntohll`,
  which glibc does not define: GCC 15.2 on Linux refuses the unmodified file.
- **Java.** It is already a candidate for strict lookup, which shows more. The
  valid-input checks are an optional second result.
- **Android.** It uses `SparseArray` of the Android SDK and otherwise the code
  of the Java port, so it adds a build requirement and little evidence.

### Other implementations

| Implementation | View | Applicable checks | Strict lookup |
| --- | --- | ---: | --- |
| OpenTLV 0.2.0 Document, C and C++ | `first`, with `find_child` | 68 | Supported as well, and planned |
| go-tlv 1.1.0 | `first`, with `GetFirstByTag` on the decoded nodes | 50 | Eligible as well: 77 of 96 `first` checks |
| uttlv 0.7.1 | `last` | 42, of which 6 exceed its tag limit | Supported as well, and planned |
| OpenTLV 0.2.0 Reader, tlv-rs 0.3.0, tlv-codec 0.2.3 | None. They only iterate over the elements | 0 | Unsupported |

- **Strict first.** For an implementation that supports strict lookup, the
  strict checks are the primary evidence. Edition 5 is
  [not an easier alternative](../fixed/valid-input-lookup.md#evidence-and-reporting).
- **go-tlv.** From the source, 13 of the 50 checks are expected to fail with a
  rejection: the empty input (717, 718, 772), and little-endian fields shorter
  than 8 octets (722, 727, 729, 731, 740, 769 to 774), which the library pads
  at the wrong end.
- **uttlv.** From the source, 4 of the 42 checks are expected to fail: it
  refuses the empty input (717), and loses a last element with an empty value
  (719, 764, 778).

Expected failures are not limits. They stay failures, and no declaration
excludes them. Libraries that TestLab has not integrated yet are assessed in
their own issues there.

## Follow-ups

| Owner | Requirement | Tracked in |
| --- | --- | --- |
| Probe | None needed for edition 5 | Not needed |
| Probe | Optional selection by edition | [Probe #53] |
| TestLab | Results grouped by edition and request, with valid-input and strict lookup apart, and detection of a lost strict check | [TestLab #76] |
| TestLab | Strict lookup of the candidates that support it | [TestLab #77], [TestLab #78], [TestLab #79], [TestLab #83] |
| TestLab | A valid-input lookup adapter for the C port of Jhuster/TLV, the decision for its other ports, a Corpus revision with edition 5, and the [adapter](#adapter-requirements) and [reporting](#reporting-valid-input-lookup-separately) requirements of this record | [TestLab #94] |
| TestLab | Assessment of go-tlv for strict and valid-input lookup | [TestLab #94]. An integration gets its own issue |
| Corpus | Optional: lookup cases with the layout 4B / 4B, and with a selected value that ends in a zero octet or has more than 256 octets, see [what the cases cannot show](valid-input-lookup-coverage.md#what-the-cases-cannot-show) | No issue yet |

The contract and dataset of edition 5 are complete without these follow-ups.

[Probe #53]: https://github.com/OpenTLV/opentlv-probe/issues/53
[TestLab #76]: https://github.com/OpenTLV/opentlv-testlab/issues/76
[TestLab #77]: https://github.com/OpenTLV/opentlv-testlab/issues/77
[TestLab #78]: https://github.com/OpenTLV/opentlv-testlab/issues/78
[TestLab #79]: https://github.com/OpenTLV/opentlv-testlab/issues/79
[TestLab #83]: https://github.com/OpenTLV/opentlv-testlab/issues/83
[TestLab #94]: https://github.com/OpenTLV/opentlv-testlab/issues/94
[TestLab pins]: https://github.com/OpenTLV/opentlv-testlab/blob/4df6e1d365b73666fea8c0e2f13b3bdcfe1b3a0e/pins.json
