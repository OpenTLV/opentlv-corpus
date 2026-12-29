<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# BER lookup and valid-input assessment

This document decides which BER-TLV `lookup` and `valid-input` requests belong to the
conformance scope of #40 (#132). It describes the meaning of each candidate, the
implementations that could be observed, and what a deferred request needs first.

It is a decision record and not a contract. It registers nothing: only a request that
`registry.json` lists exists, and the [BER-TLV contract](../ber/README.md) stays the normative
one. Fixed TLV has eight lookups and two other `valid-input` requests. None of them is a reason
to add the same request here.

The two supported lookups were registered in #139. Their [contract](../ber/lookup.md) replaces the description
below, and [lookup coverage](ber-lookup-coverage.md) records their cases.

## Decision

A candidate is supported only if all of these are true:

1. **Defined.** Its result follows from the BER contracts and stated definitions.
2. **New evidence.** It shows something that no registered request shows.
3. **Observable.** At least one implementation specifies the operation, and an adapter can observe
   it without a search, a selection, or a validation of its own.

*Supported* means that the request is part of the scope and is planned for registration. *Deferred*
means that a condition is not met yet and can be met later. *Excluded* means that the request would add
nothing, or contradicts the contract.

### Lookup requests

| Candidate | Decision | Rationale |
| --- | --- | --- |
| `lookup`, `strict`, `first` | **Supported** | Meets all conditions, as [defined below](#supported-lookups) |
| `lookup`, `strict`, `all` | **Supported** | The same. It also shows the number and order of the occurrences |
| `lookup`, `strict`, `last` | Deferred | Defined, but no assessed implementation specifies it. The last entry of `all` is no observation of `last` |
| `lookup`, `strict`, `any` | Deferred | Defined, but no assessed implementation leaves the selection open. One that specifies `first` does not declare `any` |
| `lookup`, `valid-input`, `first`, `last`, `any`, or `all` | Deferred, all four | No assessed implementation relies on a guarantee and also handles every valid input. See [valid input](#valid-input) |

These variants are no views of the requests above. Each one would need its own view name:

| Variant | Decision | Rationale |
| --- | --- | --- |
| Lookup among the children of a chosen element | Deferred | Needs an input member that names the parent. The Library can search there, but a path has no representation yet |
| Lookup at every depth | Deferred | Not one operation: implementations can visit elements in different orders, and can search inside a match or not. Needs a definition of both, and a result that states the position |
| Lookup after a flat decode, which does not examine definite contents | Deferred | Another input domain than the supported lookups. No assessed implementation specifies it for all of BER |
| Lookup by class and tag number, for both values of bit 6 | Deferred | Another identity than the identifier octets. No assessed implementation offers it |
| Lookup that stops at a match and does not examine the rest | Excluded | Lenient. `strict` covers the whole input |
| Lookup by several identifiers, a part of an identifier, a position, or a value | Excluded | A query language and not framing |

### Other valid-input requests

| Candidate | Decision | Rationale |
| --- | --- | --- |
| `decode`, `valid-input`, `sequence` | Deferred | No assessed implementation needs it |
| `decode`, `valid-input`, `tree` | Deferred | The same. Its guarantee is [stronger](#validity-depends-on-the-operation) than that of `sequence` |
| `encode`, `valid-input`, `sequence` | Deferred | Would suit an encoder that copies contents without a check. No assessed implementation is one |
| `encode`, `valid-input`, `tree` | Excluded | The strict request accepts every input, so there is nothing to guarantee. Inputs and results would be identical |
| `decode-encode` and `encode-decode`, `valid-input`, `sequence` or `tree` | Excluded, all four | The strict round trips already have only inputs that both steps accept. Inputs and results would be identical |

### Effect on the scope

Two requests are added to the plan of #40, with the [coverage below](#required-coverage): at least 59
cases with 118 checks. The Corpus has 731 BER cases, so the total stays below the lower end of the
800 to 1,200 cases that #40 estimates. The deferred requests have no planned cases and are not part of
the scope that #133 audits. Bringing one back needs its own issue.

This assessment adds no request, schema, or case. One further child issue of #40 adds the contract, the
registration, and the cases of both supported lookups together.

## Supported lookups

This section states what the contract of the two requests has to define. The wording and the clause IDs
are decided with the registration.

| Member | Value |
| --- | --- |
| `standard`, `configuration` | BER-TLV with the rule set `framing`, and the empty configuration |
| `input.octets` | The whole input, as an octet string. Nothing about it is guaranteed |
| `input.identifier` | The queried identifier |
| `request` | `lookup`, `strict`, and `first` or `all` |
| Accepted result | `{"outcome": "accept", "selected": [<element>, ...]}` |
| Rejected result | `{"outcome": "reject", "reason": <reason>}` |

### Identity of a tag

The query is the complete identifier octets, in the form of
[`representation.identifier`](../ber/README.md#representation). An element matches if its identifier
octets are equal.

- **One form for each identifier.** BER permits only one encoding of a class, a bit 6, and a tag number,
  so equal octets mean equal values of all three. No number has to be converted, also above 2^64 − 1.
- **Bit 6 counts.** `04` and `24` have the same class and number, but are different identifiers. X.690
  treats bit 6 as a property of the encoding and not of the tag. A search for the tag in both forms is
  therefore a meaningful, but different, operation. The member is named `identifier` and not `tag` for
  this reason.
- **Length and position do not count.** The form of the length and the number of length octets never
  affect a match.
- **Only valid identifiers.** A query that is not a valid identifier, or has the reserved tag, makes the
  case an invalid document. It is never an absent element or a rejection.

### Constructed boundaries

Only the outermost elements are searched:

- A descendant never matches, in a parent of either form. If the identifier occurs only in
  descendants, it is absent.
- Octets in the contents of a primitive element never match, and end-of-contents octets are no element.
- A selected constructed element is returned with all its children.

The scope is part of the meaning of the requests. An implementation that searches descendants as well
performs another operation and does not declare them.

### Input domain and rejection

The input is accepted exactly if the [structural decode](../ber/structural-decode.md#decode) accepts it,
and rejected with the reason of that decode otherwise. This applies to every query, whether the element
occurs or not and where the defect is:

- A defect after a match, or inside another element, rejects the input. `05 00` `30 03 04 02 aa` is
  rejected with `nesting` for the query `05`, although the flat decode accepts it.
- There is no partial result.

The structural domain is chosen because the result contains the children of a selected element. With the
flat domain, a selected element could have contents that have no children to return.

### Selection and duplicates

| Outermost occurrences | `first` | `all` |
| --- | --- | --- |
| None | `[]` | `[]` |
| One | That element | That element |
| Several | The first one in wire order | Each one exactly once, in wire order |

- **Repeated identifiers are valid.** They are never merged, replaced, or a reason to reject.
- **Whole elements.** An entry of `selected` has the form of an element of
  [`representation.tree`](../ber/structural-decode.md#representation), with `identifier`, `length_form`,
  and `contents` or `elements`. An entry with empty `contents` is present, and an absent element is `[]`.
- **One correct result.** No assertion uses `one_of`.
- **Not observed.** The result does not state offsets, original length octets, or other elements. `first`
  does not show that there are more occurrences.

### Examples

`*` marks the indefinite form, `[ ]` holds children, and `/` is followed by contents.

| Input | Query | `first` | `all` |
| --- | --- | --- | --- |
| (empty) | `04` | Absent | Absent |
| `04 01 aa` `05 00` `04 01 bb` | `04` | `04`/`aa` | `04`/`aa`, `04`/`bb` |
| `04 00` `04 81 00` | `04` | `04`/(empty) | `04`/(empty), `04`/(empty) |
| `24 03 04 01 aa` | `04` | Absent | Absent |
| `24 03 04 01 aa` | `24` | `24`[`04`/`aa`] | `24`[`04`/`aa`] |
| `30 80 05 00 00 00` `05 00` | `05` | `05`/(empty) | `05`/(empty) |
| `30 80 05 00 00 00` `30 00` | `30` | `30`\*[`05`/(empty)] | `30`\*[`05`/(empty)], `30`[] |
| `04 02 05 00` | `05` | Absent | Absent |
| `05 00` `30 03 04 02 aa` | `05` | Reject, `nesting` | Reject, `nesting` |
| `05 00` `04 02 aa` | `05` | Reject, `truncated.value` | Reject, `truncated.value` |
| `05 00` `00 00` | `30` | Reject, `malformed.tag.reserved` | Reject, `malformed.tag.reserved` |

### Applicability

An adapter declares each request separately, and only for a lookup that the implementation specifies for
the outermost elements in wire order. It can combine native calls, such as a parse, a search, and a
continuation after the previous match. It never filters a decoded sequence, takes the first entry of
`all` as `first`, or checks the input itself. An implementation without the indefinite form does not
support the requests. Stated limits are unsupported, as for
[every BER request](../ber/README.md#format-rules-and-implementation-limits).

## Valid input

A `valid-input` request guarantees that its input is in the domain of the operation. The implementation can
rely on this and does not have to be able to report a defect. The results are those of the strict request.

### Validity depends on the operation

There is no single property "valid BER input" that all requests could share. The guarantee is a precondition
of an operation and a view:

| Operation and view | Guaranteed domain | `30 03 04 02 aa` |
| --- | --- | --- |
| `decode`, `sequence` | Input that the strict flat decode accepts: complete outermost elements | Inside |
| `decode`, `tree` | Input that the strict structural decode accepts: a valid structure at every depth | Outside |
| `lookup` with the scope above | The same as for `decode`, `tree` | Outside |
| `encode`, `sequence` | Elements whose constructed contents are a valid structure | Outside, as the contents `04 02 aa` of `30` |
| `encode`, `tree` | Every input that the payload schema accepts | Not expressible |

The structural domain is a proper subset of the flat one. A guarantee for the flat view therefore says
nothing about descendants, and a case with both views needs the stronger one. Fixed TLV has only one domain
for its octets, because its values are never examined.

### Guarantees and exclusions

A later contract has to keep these rules:

- **Whole input.** The guarantee covers all octets, for every query, and not only those up to a match.
- **Excluded before an adapter is called.** An input outside the domain is an invalid document and a defect
  of the Corpus. It is never an expected rejection. For the structural domain, this excludes every input
  with one of the ten leaf reasons of the structural decode: the four of `truncated`, the five of
  `malformed`, and `nesting`. For the flat domain it excludes the first nine, where the flat decode finds
  them.
- **Valid and never excluded.** The empty input, repeated identifiers, longer lengths than necessary, the
  indefinite form, any tag number, any depth, and opaque primitive contents. An implementation that cannot
  process them has a limit or fails. The guarantee does not narrow BER to what an implementation supports.
- **No validation by the adapter or consumer.** They rely on the guarantee. An unexpected rejection fails.

### How a guarantee could be verified

The [integrity check](integrity.md#maintaining-the-check) needs a function that decides the property for each
registered `valid-input` request. Two points are open for BER:

- The check selects this function by operation and strictness. BER also needs the view, because the domains
  differ.
- A function that decides the domain from the octets has to read BER at every depth, which comes close to
  the reference decoder that the Corpus must not contain. The preferred alternative is data: a `valid-input`
  assertion is permitted only if a reviewed strict decode with the matching view accepts the same octets in
  the collection. The check then compares octets and outcomes, and parses nothing.

### Condition for a deferred request

A deferred `valid-input` request can be proposed again when an implementation is found that

1. specifies the operation for input that the caller has validated, or cannot report a defect,
2. handles the definite and the indefinite form, and
3. can be observed without decoding, selection, or validation by the adapter.

The proposal then also has to settle the verification above.

## Capabilities of implementations

Implementations decide only the third condition. They never define a result.

| Implementation | Native operation | Consequence |
| --- | --- | --- |
| OpenTLV Library, Document, `20f31dfd1cecaed0cd4ee9d1be7b320eadf13a14` | The import validates the whole structure. `opentlv_document_find_child` without a parent finds the first root with equal identifier octets, and the next one after a given match | `strict` `first` and `all` can be observed. The element and its children come from the native navigation |
| The same, with a parent | Finds direct children of a given element | The deferred lookup among children. The adapter would need a path |
| OpenTLV Library, Reader and Tree Reader, same commit | Iteration, no keyed lookup | No lookup. A comparison of tags in the adapter is not permitted |
| OpenTLV Library, every decode and encode, same commit | Checks its input | Strict requests. Nothing needs `valid-input` |
| [ber-tlv][ber-tlv] (Java), `88af4bf32b2275c5ab4d07c85087a466cef30c8a` | `find` searches every depth. `findAll` does too, but not inside a match. Reads the length octet `80` as length 0 and rejects more than 3 count octets | No supported request. Shows that a lookup at every depth has more than one meaning |
| [jPOS][jpos] `TLVList` (Java), `37940d32f21fcb6db9abd324f5577c6343177a4e` | `find` and `findNextTLV` on a flat list. Skips `00` and `ff` before an identifier, and reads the length octet `80` as length 0 | No supported request: the padding octets are no BER, and the indefinite form is missing |
| Adapters of TestLab, `c1da7b13c94c08f590ef7da1a408e6557461e594` | Fixed TLV only | No BER request is declared today. The pinned Library `v0.2.0` has no BER format |

- **Library.** The Document lookup was called directly, without Probe, for all 226 cases of the structural
  decode, with every identifier that occurs in an accepted input and identifiers that do not: 701 lookups, of
  which 254 are in rejected inputs. In 143 of the others, the identifier occurs only in descendants. All
  outcomes and selected elements agree with those that follow from the reviewed decode results. Only one of
  these lookups selects several elements, so the existing inputs are not sufficient cases for a lookup. This
  is an observation and not a pinned conformance run.
- **External implementations.** Their source was read at the named commits, and they were not run. The list
  is not a survey, so "no assessed implementation" does not mean that none exists.

A TestLab adapter for BER lookup needs a Library version with the BER format and its own declaration.
Support for a decode, for a Fixed TLV lookup, or for one of the two views is no reason to declare it.

## No inferred support

| From | Never follows |
| --- | --- |
| A strict request | The `valid-input` request, although every valid input has the same result |
| A decode | A lookup, also if the adapter could filter the result |
| `all` | `first`, or the reverse |
| A lookup or decode | An encode or a round trip |
| A Fixed TLV request | The BER request with the same name |

Expectations can still be compared. For the same octets, a structural decode determines the result of both
lookups, so the registration adds this relation to the
[consistency check](expectation-consistency.md). The check compares reviewed results and never writes one.

## Required coverage

Each case has one input and one query, and a check for each of the two requests. The numbers are the least
ones. Merging the pull request of this assessment approves the targets.

| Target | Accepted inputs | Cases |
| --- | --- | ---: |
| L1 | Empty input | 1 |
| L2 | Identifier that does not occur, with one and with several elements | 2 |
| L3 | One occurrence as the first, a middle, and the last element | 3 |
| L4 | Identifier that occurs only in descendants: in a definite and an indefinite parent, and at depth 3 | 3 |
| L5 | Outermost occurrence before and after a descendant with the same identifier | 2 |
| L6 | Several occurrences: adjacent, separated, three with a different middle one, equal ones, empty ones, and 100 | 6 |
| L7 | Identity: same number with the other bit 6, in another class, with a common first octet, with a common prefix of digits, and 2^64 | 5 |
| L8 | Selected constructed elements: empty and with children in both forms, and mixed nesting | 5 |
| L9 | Octets equal to the query in primitive contents, in a length, and next to end-of-contents octets | 3 |
| L10 | Occurrences that differ only in the form or the number of octets of their length | 2 |
| | **Accepted** | **32** |
| M1 | Each of the ten leaf reasons after a complete occurrence | 10 |
| M2 | Each of the ten leaf reasons with an identifier that does not occur | 10 |
| M3 | Defect inside a definite element that the flat decode accepts: before and after an occurrence, `nesting` and `malformed` | 4 |
| M4 | Defect in the only element with the queried identifier: in its length, its contents, and a child | 3 |
| | **Rejected** | **27** |

The issue that adds the requests delivers:

- a contract in `ber/` with the clauses, reasons, and applicability of both requests,
- the extension of `schemas/ber.schema.json` and the registry, with valid and invalid fixtures, including
  invalid and reserved queries, a flat selected element, and more than one element for `first`,
- the 59 or more cases, with expectations written from the contract and recalculated by separately written
  code that is not part of the repository,
- the comparison with the structural decode in the consistency check, with tests, and
- a coverage record with the targets, limits, and review.

The Corpus stays data and validation: none of these parts selects an element of a BER input to produce an
expected result.

[ber-tlv]: https://github.com/evsinev/ber-tlv/tree/88af4bf32b2275c5ab4d07c85087a466cef30c8a
[jpos]: https://github.com/jpos/jPOS/blob/37940d32f21fcb6db9abd324f5577c6343177a4e/jpos/src/main/java/org/jpos/tlv/TLVList.java
