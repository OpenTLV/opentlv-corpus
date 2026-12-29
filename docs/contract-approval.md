<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Contract approval

This record describes the review that approved the initial Corpus data
contract (#9). The approved contract is the implementation baseline for
Probe and TestLab. It is not a byte-for-byte freeze of the schema files:
they change under compatibility rules.
The review covered the results of #4 through #8 together, on `main` at
`5b90b4821ecb656b72eab3cd38056c81b7ddd0b6`, whose `quality` run passed on
2026-12-13. It found no approval blocker.

**Status.** This is a historical record. The
[release-scoped contract](release-scoped-contract.md) (#121) replaced the numbered
identities, the editions, and the compatibility rules below, and the
[versioning rules](test-case-contract.md#versioning) of the universal contract apply
now. The identities and files below exist at the reviewed commit and in the releases
up to `v0.2.0`.

## Approved baseline

| Identity | Defined by | Changes |
| --- | --- | --- |
| `urn:opentlv:corpus:schema:case:1` | `schemas/case-1.schema.json` and the [universal test case contract](test-case-contract.md) | Compatible changes keep the identity; others need a new one |
| `urn:opentlv:corpus:schema:fixed:1` | `schemas/fixed-1.schema.json` | Compatible corrections keep the identity; others need a new edition |
| `urn:opentlv:corpus:schema:registry:1` | `schemas/registry-1.schema.json` | Compatible changes keep the identity; others need a new one |
| `urn:opentlv:corpus:schema:lifecycle:1` | `schemas/lifecycle-1.schema.json` | Compatible changes keep the identity; others need a new one |
| `urn:opentlv:corpus:standard:fixed:1` | The [Fixed TLV contract](../fixed/README.md) and its `registry.json` entry | The registry entry never changes; changed semantics need a new edition |

## Compatibility decision

The approved contract kept these apart:

- **Releases.** A Corpus release is a signed Git release tag that covers
  the schema files, cases, registry, lifecycle logs, and documentation of
  its commit. Release versions follow Semantic Versioning with the 0.x
  policy, and tags are never moved or rewritten.
- **Schema identities.** An identity names a format and its meaning, not a
  file revision. Formatting, descriptions, and compatible validation fixes
  keep it, and keep every digest and case ID. Incompatible changes need a
  new identity, and changed domain semantics a new edition.
- **Cases.** Case IDs, check IDs, and definition digests follow the
  identity and revision rules, independently of schema files and releases.
  The phase boundary is independent of schema versions.

The decision replaces the byte-for-byte schema freeze that #6 through #8
anticipated. No mechanism compares schema file bytes. Every other
registry, case, digest, and lifecycle check is unchanged.

These decisions need review, because no check can make them:

- Whether a schema file change is compatible, with the justification that
  its pull request states. This includes whether every existing consumer
  still accepts what the changed file accepts. A new member, even an
  optional one, normally fails this test, because objects are closed.
- Whether a change to a domain contract is a clarification or needs a new
  edition.
- Whether a `correction` keeps the subject and purpose of its case, and a
  `migration` its meaning.
- Whether the evidence establishes an expectation, and whether a recorded
  review took place.

## What stays possible

- **Compatible schema changes.** Formatting, descriptions, and compatible
  validation fixes, without a new identity, digest, or case ID.
- **Informative changes.** `informative` and the file layout can change in
  every phase for active and deprecated cases, because they are outside the
  definition digest.
- **Registry additions.** New editions, namespaces, reasons, capabilities,
  and licenses, and clarified titles and descriptions.
- **New versions and domains.** A new schema identity, or a new domain or
  edition with its own payload schema.
- **Revisions.** Reviewed `correction` revisions until the phase boundary,
  and `migration` revisions in every phase.
- **Refinement before release.** Integration evidence from Probe and
  TestLab can refine the baseline until the first release, under the same
  rules and without automatic version increments.

Invalid cases are the exception: they never change, including
`informative`. The review kept this rule because the state is terminal,
the lifecycle event's `detail` explains the invalidation, and an unchanged
file keeps every historical report of the case reproducible.

## Review

| Area | Result | Evidence |
| --- | --- | --- |
| Common envelope and member names | Four top-level members; closed objects; the case schema names no domain | Case schema; `tests/valid/case-1/other-domain.json` |
| One case per file | The path follows the domain and ID; no manifest | `case.path`, `case.duplicate-id` |
| Request and expectation | Generic `request`, `result`, or `one_of` with `basis`; the verdict depends on the outcome, and the reason match is separate | [Expectations](test-case-contract.md#expectations) |
| Oracle and provenance | Three oracle kinds; implementation agreement only corroborates; review independence; licenses agree with REUSE | `case.review`, `case.license`, `case.reuse`; invalid fixtures such as `oracle-implementation-agreement.json` |
| Registry | Edition entries never change; no entry is removed or repurposed | `history.registry-*`; the registry example in the contract equals `registry.json` |
| Fixed normative rules | The clause IDs of the contract, the registry, and the payload schema agree, and so do the leaf reasons | A review script, which is not part of the repository, compared them; it decoded the 11 contract examples and the 3 example cases with the informative procedure and matched every expected result |
| Definition digest | RFC 8785 over `schema`, `id`, and `normative`, hashed with SHA-256 | The contract's digest vectors; the RFC 8785 cross-check of #8 |
| Identity and namespaces | Grammar, next-serial allocation, no deletion, no reuse, closed namespaces | `history.allocation`, `history.deleted`, `history.namespace-closed` |
| Lifecycle | Four events with their transitions, reasons, and replacements; digest-bound events; deterministic projection | `lifecycle.*`; the tests of every transition |
| Phase boundary | Events up to `after_seq`, including corrections, stay valid; no correction after it | `history.stable`, `lifecycle.stable`; `test_phase_boundary_keeps_earlier_corrections` |
| Stable phase | Case definitions change only by migration; informative changes stay possible | `test_correction_after_the_phase_boundary`, `test_informative_edits_after_the_phase_boundary`, `test_migration` |
| Consumer boundary | Oracle-blind execution; unknown or invalid data is unsupported and never passes | [Consumer contract](architecture.md#consumer-contract), [consumer behavior](test-case-contract.md#consumer-behavior) |
| Compatibility | Compatible schema edits pass and change no digest; with a schema edit, subject changes, deletion, registry repurposing, and log tampering still fail, and a missing schema that a document uses fails | `test_compatible_schema_changes`, `test_schema_changes_keep_the_data_guarantees` |
| Validation fixtures | 9 positive and 174 negative schema fixtures, and 3 example cases | Schema hooks; [schema tests](../tests/README.md) |

## Fixed TLV variations

The Fixed edition uses the common envelope without changes. Its payload
schema narrows the common model as follows:

| Variation | Justification |
| --- | --- |
| Exactly one assertion per case | Edition 1 registers one request and no capabilities, and the common contract forbids redundant assertions |
| No `one_of` | Each input has exactly one result (`decode.reject`), so no alternatives exist |
| No `requires` | Edition 1 registers no capabilities. Unsupported configurations and implementation limits are unsupported, not not applicable |
| `standard` fixed to edition 1 and `flat` | The payload schema never accepts a case of another edition |
| Tag form tied to the configured tag width | `representation.tag` relates the configuration to the result, so the payload schema applies to the whole document |
| Leaf reasons listed in the payload schema | Edition 1 fixes its reasons; they equal the registry's leaves |
| Widths as JSON integers | The representation rules permit small integers; tags, lengths, and octets are strings |

Edition 1 supports tag and length widths of 1 through 8 octets with
independent big-endian or little-endian byte orders, accepts a complete
sequence of zero or more elements, and rejects every other input with
`truncated.header.tag`, `truncated.header.length`, or `truncated.value`.
No other domain, operation, strictness, or view exists, and no runner,
adapter, external dataset, or release was added.

## Limitations

- No check decides whether a schema change is compatible; review does.
- The schemas were validated only with `check-jsonschema`. Their patterns
  are ECMA-262 compatible, but no other validator was run. A validator that
  treats `format` as an annotation accepts impossible review dates such as
  `2026-02-30`, which still match the date pattern.
- The domain names `docs`, `examples`, `schemas`, `scripts`, and `tests` are
  reserved by no rule. A domain with such a name would mix its cases with
  other repository content, and no check rejects it explicitly.
- The limitations of the [contract](test-case-contract.md#limitations) and
  of the [integrity checks](integrity.md#limitations) apply.

## Follow-up scope

- **Production dataset.** The first `fixed.flat` cases need no change to the
  common contract. Each needs an exact REUSE annotation, an independent
  oracle, and the next serials.
- **Future operations.** Encode, round trip, other views, or lenient decoding
  need a new Fixed edition with its own payload schema and registry entry,
  not a new case schema identity.
- **Release readiness.** Issues #14 through #17 cover release publication
  and tag enforcement.
- **Hardening.** Reserving the non-domain directory names, and validating
  the fixtures with a second JSON Schema implementation.
