<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# BER lookup coverage

This document describes the conformance cases for the two strict lookups of BER-TLV (#139): what they
cover, what they leave out, and how they were reviewed. The [lookup contract](../ber/lookup.md) defines the
requests, and the [assessment](ber-lookup-valid-input-assessment.md#required-coverage) the targets, which the
[coverage matrix](ber-coverage-matrix.md#coverage-targets-of-the-lookups) summarizes.

## Dataset

| Member | Value |
| --- | --- |
| Format | `urn:opentlv:corpus:standard:ber`, rule set `framing` |
| Requests | `lookup`, `strict`, `first` and `lookup`, `strict`, `all` |
| Cases | 65 active cases with 130 checks, `ber.framing.000732` to `ber.framing.000796` |
| Checks of a case | `<case ID>/lookup-first` and `<case ID>/lookup-all` |
| Expected results | For each request: 29 selections, 9 absent identifiers, and 27 rejections |
| Lifecycle | No events. A new case is active without an event |
| Digest of the reviewed definitions | `sha256:5427a2a83aa83a7af4277c4fc5803e0b8bbaeb062f68849d238bc57f156933f3` |

The digest is that of the output of this command, which lists the
[definition digest](test-case-contract.md#definition-digest) and the path of each case:

```sh
python scripts/integrity.py digest $(seq -f 'ber/cases/ber.framing.%06g.json' 732 796) | tr -d '\r' | sha256sum
```

No two cases have the same input and query. The cases of each request cite all 31 of its clauses.

## Targets

All serials belong to `ber.framing`. The assessment asks for at least 59 cases. The six others are in L5,
L6, and L7.

| Accepted | Case serials | Rejected | Case serials |
| --- | --- | --- | --- |
| L1 Empty input | 732 | M1 Defect after a complete occurrence | 770–779 |
| L2 Identifier that does not occur | 733, 734 | M2 Defect, and the identifier does not occur | 780–789 |
| L3 First, middle, and last element | 735–737 | M3 Defect that the flat decode accepts | 790–793 |
| L4 Only in descendants | 738–740 | M4 Defect in the only element with the identifier | 794–796 |
| L5 Outermost element and descendant | 741–743 | | |
| L6 Several occurrences | 744–751 | | |
| L7 Identity of an identifier | 752–759 | | |
| L8 Selected constructed elements | 760–764 | | |
| L9 Octets that only look like the query | 765–767 | | |
| L10 Different length octets | 768, 769 | | |

M1 and M2 have one case for each of the ten leaf reasons, in the same order. The additional cases are:

| Case | Shows |
| --- | --- |
| 743 | A child with the queried identifier inside a selected element is no second occurrence |
| 749 | An empty first occurrence is not skipped |
| 750 | The children of two constructed occurrences are not merged |
| 753 | The query of a constructed element does not match the primitive one with the same number |
| 758 | The number 2^64 does not match the number 0 of the same class |
| 759 | Two identifiers of eleven octets differ only in the last one |

The two views have different expected results in the ten cases with several occurrences: 744–751, 768, and 769.

## Consistency with the structural decode

30 cases have the input of a structural decode and name it in `related`. The relations
[`decode-lookup.ber.first` and `decode-lookup.ber.all`](expectation-consistency.md#ber-tlv-lookups) compare
them:

| Relation | Pairs | Of these, rejections | Contradictions |
| --- | ---: | ---: | ---: |
| `decode-lookup.ber.first` | 30 | 18 | 0 |
| `decode-lookup.ber.all` | 30 | 18 | 0 |

The other 35 cases have no counterpart. Among them are most cases with several occurrences, so the
[review](#review) is their only confirmation.

## What the cases cannot show

- **Reasons.** The verdict of a rejection depends only on the outcome. The reason match is reported
  separately.
- **Number of occurrences for `first`.** The result does not state it.
- **Source of the selection.** An adapter that filters the elements of a decode returns the same result. Only
  a review of the adapter excludes this.
- **Other lookups.** A pass says nothing about a lookup among the children of an element, at every depth, or
  with the views `last` and `any`. The [assessment](ber-lookup-valid-input-assessment.md#decision) records why
  they are deferred.
- **Other requests.** A pass with one view never establishes the other view, a decode, or a `valid-input`
  request.

### Implementation limits

These are limits of implementations and not rules of BER. An implementation that reaches one is unsupported for
the check:

| Limit | Cases that can reach it |
| --- | --- |
| Tag numbers above 64 bits, or identifiers of eleven octets, in the input or query | 757–759 |
| 100 outermost elements | 751 |

## Review

No implementation was used to write or change an expectation.

| Area | Result |
| --- | --- |
| Expectations | The input, the query, and the results of each case were written from the contract. A separately written calculation, which read only the case files, derived the same result and reason for all 130 checks. Its reader also derived the expected result of all 226 cases of the structural decode |
| Rationales | Each rationale names exactly the clauses that its checks cite. A clause of one view is cited only by the check of that view |
| Fault detection | See [below](#deliberate-faults) |
| Other requests | The cases, requests, and digests of the other BER requests and of Fixed TLV are unchanged |
| Inputs | All inputs are synthetic and were written for the Corpus |

The oracle records are `self-reviewed`, because their only reviewer is the author. The second derivation is a
separate calculation and not an approval by another person. It is not part of the repository, which contains no
code that produces an expected lookup result.

### Deliberate faults

The separate calculation was run with one error at a time. Each number is the count of checks with a wrong verdict,
of 65 for each request. A wrong reason alone is not counted.

| Error | `first` | `all` |
| --- | ---: | ---: |
| Searches every depth, also inside a match | 5 | 7 |
| Searches every depth, but not inside a match | 5 | 6 |
| Searches descendants only inside a match | 0 | 1 |
| Searches the octets if no element matches | 6 | 6 |
| Ignores bit 6, or the class | 2, 1 | 2, 1 |
| Compares only the first 1, 2, 3, or 8 identifier octets | 3, 2, 1, 1 | 3, 2, 1, 1 |
| Compares the low 8, 32, or 64 bits of the tag number | 2, 1, 1 | 3, 2, 2 |
| Selects the last occurrence, or returns the occurrences in reverse order | 6, 6 | 10, 6 |
| Returns only one, only two, or at most 64 occurrences | 0, 0, 0 | 10, 3, 1 |
| Returns every occurrence for `first` | 10 | 0 |
| Merges equal occurrences, or only equal neighbors | 0, 0 | 4, 3 |
| Stops after the first group of adjacent occurrences, or sorts the occurrences | 0, 0 | 1, 1 |
| Skips empty occurrences | 7 | 7 |
| Matches only the definite form | 4 | 6 |
| Accepts an occurrence before a defect | 12 | 12 |
| Reports an absent identifier instead of a defect | 10 | 10 |
| Does not examine the contents of definite elements | 12 | 12 |
| Rejects if the identifier is absent | 9 | 9 |
| Returns constructed elements without children, or every length as definite | 7, 4 | 7, 6 |

An error that concerns only the second and later occurrences cannot affect `first`, so a zero is expected there. A
first run did not detect the third row or the comparison of only the first three octets. Cases 743 and 759 were therefore added.
The faulty calculations are not an oracle and are not part of the repository.

## Observations of implementations

OpenTLV Library, commit `20f31dfd1cecaed0cd4ee9d1be7b320eadf13a14`, was run locally on the reviewed definitions,
without Probe or an adapter. A Document was imported with `opentlv_document_parse_format`, and
`opentlv_document_find_child` was called without a parent, first without and then with the previous match. The outcome
and the selected elements agree in all 65 cases for both requests. The run raised the identifier limit to 1,024 octets
and the depth to 64. The observation only corroborates the expectations.

This is not a pinned conformance run. That run needs a merged Corpus commit and a TestLab adapter that declares each
of the two requests separately.
