<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Corpus architecture

This document defines what the OpenTLV Corpus contains, how its data is
organized, and where its responsibilities end. It is the frame for the
normative domain contracts, the universal test case contract, the JSON
Schemas, and the integrity checks, which are specified separately. Where
this document names a member or rule that another contract defines in
detail, that contract is authoritative for the detail; this document is
authoritative for the boundaries.

The Corpus is a data repository. It holds reviewed reference data and the
contracts that give that data a meaning. It contains no runtime, runner,
transport, or adapter code, and it is useful on its own: any consumer in any
language can read and apply its cases without OpenTLV Core, Probe, or
TestLab.

## Terms

| Term | Meaning |
| --- | --- |
| Domain | A family of TLV formats with one normative contract, for example Fixed TLV. Each domain has its own directory |
| Normative contract | The implementation-neutral definition of a domain's format and operations, against which expectations are justified |
| Test case | One JSON document with one normative subject (a standard reference, a format configuration, and an input) and one or more assertions about it |
| Assertion | One request applied to the case's subject, with the normative clauses it exercises and the expected result |
| Check | One assertion as a consumer executes it, identified by `<case-id>/<assertion-key>` |
| Collection | The set of case files of one kind. The conformance collection is every case file in the domain directories; it has no wrapper document |
| Registry | The shared, non-executable record of registered identities: formats and their requests, ID namespaces and their allocation, rejection reasons, capabilities, and eligible licenses |
| Definition digest | The hash that identifies the exact definition of a case. The Corpus defines how it is computed; consumers recompute it independently to verify a case |
| Lifecycle log | The append-only record of lifecycle events, such as deprecation, invalidation, reinstatement, and revision, bound to case definition digests |
| Consumer | Any tool that selects, executes, or evaluates cases. Probe is the OpenTLV consumer; others are possible |
| Adapter | The code that drives one concrete implementation for a consumer. Adapters belong to TestLab or to the consumer's user, never to the Corpus |
| Test execution configuration | The pinned, reviewable settings of a test execution: the Corpus revision, the consumer and adapter revisions, the implementations under test, and the case selection. It is not a format configuration of a case. TestLab owns the OpenTLV configurations; the Corpus defines none |
| Test execution | One run of a consumer under a test execution configuration. It selects, executes, and evaluates checks against the implementations and produces a report. The Corpus supplies its data but neither runs nor records it |

## Repository layout

| Path | Contents | Kind |
| --- | --- | --- |
| `<domain>/README.md` | The normative contract of the domain, for example `fixed/README.md` | Normative contract |
| `<domain>/cases/<case-id>.json` | One conformance test case per file. The file name is the case ID | Conformance data |
| `schemas/` | The common case schema, one payload schema for each format, and the registry and lifecycle log schemas, each named `<name>.schema.json` | Contract |
| `registry.json` | The shared registry | Corpus metadata |
| `lifecycle.json` | The append-only lifecycle log of conformance cases | Corpus metadata |
| `examples/` | Complete illustrative cases in `cases/` and their own `lifecycle.json` | Documentation |
| `tests/` | Positive and negative schema fixtures in `valid/` and `invalid/` | Contributor tests |
| `scripts/` | The [integrity](integrity.md) and [consistency](expectation-consistency.md) checks, and the [release asset](releasing.md#release-assets) tool | Contributor tools |
| `docs/` | Contributor and maintainer documentation, including this document | Documentation |

Decisions:

- **Domains are directories.** The first domain is `fixed/`. A domain
  directory is created together with its normative contract, which can
  precede the domain's schemas and first cases. It is never created empty or
  without a contract, and its `cases/` directory appears with its first
  case. A definition is generalized for several
  domains only when a second domain needs it.
- **One case per file.** Each case file is a complete, self-describing JSON
  document. Reviews, history, and conflicts stay local to one case, and a
  consumer needs no index to read the collection. No wrapper or manifest
  file lists the cases; the files themselves are the collection.
- **Cases live under `cases/`.** The domain README stays visible next to
  a short directory listing, and case files are recognized by their path
  alone.
- **Paths follow the data.** A case file lives in the directory of the domain
  that its `normative.standard.ref` names, and its file name is its `id`. The
  checks reject a file whose path does not match its content. The path is an
  organization of the data, not part of its identity: consumers select cases
  by their normative content and informative tags, not by directory or by
  the parts of the ID.
- **One registry and one conformance lifecycle log** serve all domains, at
  the repository root. Registered identities are global, so the place that
  allocates them is shared. The lifecycle log is a separate file from the
  registry because it only grows by appended events, while the registry
  holds the current registered state.
- **Example cases** use the reserved `example.case` namespace and their own
  lifecycle log. Only the files in `examples/cases/` count toward that
  namespace's allocation. Schema fixtures exercise individual validation
  rules outside both collections.

## Test case envelope

Every case in every domain uses the same envelope. A domain
specializes only the domain-specific parts of the normative payload; it does
not get its own case format or collection envelope.

| Member | Shape defined by | Content |
| --- | --- | --- |
| `schema` | Common contract | The identity of the case schema the document conforms to |
| `id` | Common contract | The stable, global case ID, of the form `family.rules.serial` |
| `normative.standard` | Common contract (`ref`, `rules`); values come from the registry | The registered normative contract and rule set the case is judged against |
| `normative.configuration` | Domain contract | The format configuration of the subject, such as field widths and byte orders |
| `normative.input` | Domain contract | The input of the subject, such as the octets to decode |
| `normative.assertions[]` | Common contract | Assertions about the one subject, each with `key`, `request`, `clauses`, optional `requires`, and `expect` |
| `normative.assertions[].request` | Common contract (`operation`, `strictness`, `view`); permitted values per domain | What the implementation is asked to do |
| `normative.assertions[].expect` | Common contract (`result`, or `one_of` with `basis`; `outcome`, `reason`); the accepted logical result is defined by the domain contract | The expected result and its justification category |
| `informative` | Common contract | Title, description, tags, related cases, oracle evidence, and provenance |

The definition digest of a case covers `schema`, `id`, and `normative` only.
Changes to `informative` or to formatting never change the digest; any
change to `schema` or `normative` does. A changed digest does not by itself
mean a new case ID. The lifecycle rules decide whether a revised definition
keeps its ID, for example a reviewed correction of the same subject during
0.x or a representation-only migration, or whether it needs a new ID. Each
permitted revision is recorded with its old and new digests. The universal
test case contract defines the exact member names, value formats, digest
computation, revision rules, and versioning.

Adding a domain therefore means adding a normative contract, a domain payload
schema with its constraints on `configuration`, `input`, `request` values,
and the accepted result, and registry entries. It never means a new envelope.

## Component responsibilities

| Component | Owns | Does not own |
| --- | --- | --- |
| Corpus | Reviewed reference data; normative domain contracts; the common case and collection schemas; stable identity and allocation; lifecycle; the computation of the definition digest and its published vectors; provenance and oracle evidence; the vocabulary of normative outcomes (`accept`, `reject`), rejection reasons, and capabilities; contributor-only integrity checks | Execution, transport, protocols, comparison code, reports, adapters, test execution configurations, test executions, interpretation of results |
| Probe | Generic loading, selection, and applicability; independent digest verification; the adapter protocol and transport; execution; comparison of observed and expected results; evaluation and reports | Case data, expectations, or the digest computation; domain-specific logic; concrete library adapters |
| TestLab | Concrete library adapters and their dependencies; dependency pins; test execution configurations that choose which Corpus revision, cases, and implementations a test execution uses; hosted integration and its evidence; investigation of findings | Expectations; the case contract; changes to Probe's generic logic for a domain |
| OpenTLV Core and other implementations | Their own behavior | Expectations. Their behavior is evidence about the implementation, not an oracle for the format |

The Corpus defines what its data means. It does not define how Probe or
TestLab implement their parts, and it does not depend on them: a consumer
that follows the contract below can use the Corpus without either.

The Corpus owns its data and defines how the definition digest is computed.
The universal test case contract specifies the computation and publishes
digest vectors. A consumer verifies digests with its own implementation of
that computation; it never imports or runs the Corpus contributor tools.

A test execution configuration, kept outside the Corpus, decides which Corpus
revision, cases, and implementations a test execution uses. Corpus data never
names a test execution configuration or groups test executions.

## Consumer contract

In a test execution, a consumer applies the cases in five steps. Each step
names the information it uses, so that the boundary between the oracle and
the implementation under test stays explicit.

1. **Load.** Read the case files and the registry. A document with a schema
   identity, format, or request that the consumer does not know
   is not executed.
2. **Select.** Choose cases by normative content (standard, rules, request)
   and informative tags, and by lifecycle status projected from the
   lifecycle log. Which states to select is consumer policy; the lifecycle
   contract defines what each state means.
3. **Decide applicability before execution.** Compare each assertion with the
   capabilities and support that the adapter declares:
   - If the adapter lacks a capability the assertion `requires`, the check
     is not applicable.
   - If the adapter does not support the normative contract, configuration,
     operation, strictness, or view, the check is unsupported.
   - Only applicable, supported checks are executed.
4. **Execute oracle-blind.** The adapter receives only the subject and the
   request:

   | The adapter receives | The adapter never receives |
   | --- | --- |
   | The normative contract reference (`normative.standard`) | `expect` or any part of it |
   | The format configuration (`normative.configuration`) | The case ID or the assertion key |
   | The input (`normative.input`) | `clauses` |
   | The assertion `request` | `requires` |
   | | Anything in `informative` |

   The adapter reports one observation: acceptance with the logical result
   in the canonical representation of the domain, rejection with a reason
   if the implementation provides one, an unsupported request that it could
   only detect when executing, or an execution failure such as a crash, a
   timeout, or a malformed response.
5. **Evaluate.** Compare the observation with `expect`:
   - The verdict depends on the outcome. A check passes only if the
     implementation was executed and its observation matches the expected
     result, or one of the alternatives of `one_of`.
   - An expected acceptance also requires the observed logical result to
     equal the expected one. Both are in the domain's canonical
     representation, so equality is structural JSON equality and needs no
     domain knowledge.
   - For an expected rejection, the reason match is reported separately
     from the verdict: exact, ancestor (category), mismatch, or unavailable.
     The registry's dotted reason hierarchy defines the ancestors.

The consumer keeps these results distinct:

| Result | Meaning |
| --- | --- |
| Pass | Executed, and the observation matches the expectation |
| Fail | Executed, and the observation contradicts the expectation, including an unexpected rejection or acceptance |
| Not applicable | A required capability is not declared; not executed |
| Unsupported | The case schema, contract, configuration, or request is not supported; not executed, or reported unsupported by the adapter |
| Error | Execution failed, so no observation of the format behavior exists |

Only a pass is a pass. Unknown, unsupported, not applicable, and failed
execution never count as conformance, and a rejection is a format outcome,
not an unsupported request or an execution failure. Each result is reported
with its check ID and the case's definition digest, so that a report stays
attributable to the exact definition it evaluated. Probe defines the report
format.

Because selection, applicability, execution, and comparison use only common
members and canonical representations, Probe needs no branch for any domain.
A domain whose behavior cannot be judged by structural equality must express
that through its data constraints, such as a canonical form. It does not get
special logic in Probe. Custom domain policies that change how results are
judged are deferred; introducing one needs a separate approved decision.

## Oracle independence and provenance

Every expectation has independent evidence, recorded in the case's
`informative.oracle`:

- **Sources.** The evidence comes from a specification, a published vector,
  or an operation contract. It carries a rationale and a review record.
- **Implementations corroborate.** Agreement between implementations,
  including OpenTLV Core, can corroborate an expectation. It cannot establish
  one, and the absence of agreement does not refute one.
- **Discrepancies are reported, not absorbed.** When an implementation
  disagrees with a justified expectation, the disagreement is tracked as a
  separate issue. The expectation is not changed to match observed behavior.
  It changes only through the lifecycle rules, with new evidence.
- **Provenance.** `informative.provenance` records the origin, the authors,
  and the SPDX license of every case. Migrated or imported cases also
  record the source identity, revision, path, and original ID. Third-party
  material needs a license that permits redistribution, as described in
  [licensing metadata](licensing.md#third-party-material).

The universal test case contract defines the oracle and provenance members
and the review requirements.

## Identity and lifecycle ownership

- **Identity.** The Corpus allocates case IDs from registered namespaces. An
  ID is permanently allocated when its case is merged and is never reused
  for another subject. A merged conformance case never disappears. Moving a
  case between collections is not deletion when its identity and definition
  are preserved.
- **Lifecycle.** The Corpus owns the lifecycle state of its cases. The state
  is recorded only as appended events in `lifecycle.json`, never by editing
  or removing a case. Consumers derive the current state from the log and
  never change it.
- **History.** Reports refer to a case ID together with its definition
  digest. When a definition is revised or invalidated, consumers can tell
  which historical `(case ID, digest)` pairs it affects. They annotate
  earlier reports from the log instead of rewriting them.

The universal test case contract defines the ID grammar, the states and
events, the revision rules before and after the stable boundary, and the
digest.

## Data-only boundary and integrity checks

The Corpus contains data, schemas, documentation, and contributor tool
configuration. The contributor tools are pinned, run only in this repository
and its CI, and are never a dependency of a consumer.

Integrity is checked at three levels, all as contributor checks in this
repository:

| Level | Examples | Mechanism |
| --- | --- | --- |
| Document | Syntax, duplicate keys, formatting, schema validity of each case, registry, and log | Existing pinned tools: `check-json`, `pretty-format-json`, `check-jsonschema` |
| Collection | Globally unique case IDs, assertion keys unique within their case (so check IDs are globally unique), paths that match content, references to registry entries, serial allocation, digests | `scripts/integrity.py check`, run by pre-commit |
| History | No deleted or reused IDs, no silent normative rewrites, an append-only lifecycle log, no repurposed registry identities, revision rules | `scripts/integrity.py history`, which compares the proposed revision with its trusted base, such as the pull request base, in the required `quality` job |

History validation belongs in this repository's contributor checks and its
required CI. Probe and other consumers do not enforce history; they use only
published data and may verify digests with their own implementation of the
published computation. The existing pinned tools cannot
express the collection and history checks, so #8 approved the smallest
contributor-only solution: `scripts/integrity.py`, which uses only the
Python standard library and Git. It remains a contributor check and never
becomes runtime, runner, or adapter code. The
[integrity checks](integrity.md) describe it.

`scripts/consistency.py` is a second contributor check with the same limits. It
compares the expected results of different checks, as
[expectation consistency](expectation-consistency.md) defines, and never runs an
implementation. It runs as a pre-commit hook and in CI.

`scripts/release_assets.py` copies the files of a release into the
[offline archive](releasing.md#release-assets) and checks them. It interprets no
Corpus document.

A schema validates one snapshot. It cannot prove semantic correctness,
identity preservation, or continuity between revisions, so passing the
schema checks alone does not make data acceptable.

## Kinds of data

| Kind | Location | Purpose | Identity and lifecycle | Validity |
| --- | --- | --- | --- | --- |
| Conformance cases | `<domain>/cases/` | Normative assertions that consumers execute against implementations | Registered domain namespaces; the conformance lifecycle log; never deleted or reused | Must satisfy every document, collection, and history check |
| Example cases | `examples/cases/` | Illustrate the contract | Reserved example namespace and `examples/lifecycle.json` | Must satisfy document and collection rules |
| Schema fixtures | `tests/valid/` and `tests/invalid/` | Exercise acceptance and rejection by each schema | Outside case allocation and lifecycle tracking | Each fixture has a specified validation outcome |
| External or imported reference data | None yet | Third-party vectors and datasets | See below | See below |

External reference data is out of scope until a separate decision is approved.
It can enter the Corpus in two ways:

- **Imported as cases.** Each item is converted into a conformance case in
  the common envelope, with a published-vector oracle, full provenance, and a
  redistributable license. It is then a conformance case in every respect.
- **Kept in its original form.** Data that keeps its upstream format is not
  a case: it has no case ID and no lifecycle, and consumers cannot execute it
  through this contract. Its location, licensing, and use need their own
  approved decision.

## Related contracts

| Contract | Defines | Status |
| --- | --- | --- |
| [Fixed TLV normative contract](../fixed/README.md) | Fixed TLV format rules, configuration, decode semantics, logical result, and rejection reasons | Defined (#5), approved (#9) |
| [Fixed TLV keyed lookup contract](../fixed/keyed-lookup.md) | Lookup by tag: requests, result, occurrence selection, applicability, and observability | Defined (#56), registered (#57) |
| [Fixed TLV strict encoding contract](../fixed/strict-encoding.md) | Encoding of a complete sequence: request, exact octets, representation boundaries, rejection reasons, and applicability | Defined (#66), registered (#67) |
| [Fixed TLV round-trip contract](../fixed/round-trip.md) | Decode→encode and encode→decode round trips: requests, input domains, equality, the intermediate result, failures of each step, and applicability | Defined (#79), registered (#80) |
| [Fixed TLV valid-input lookup contract](../fixed/valid-input-lookup.md) | Lookup by tag on guaranteed complete input: the guarantee and its verification, requests, result, unexpected rejections, applicability, and evidence | Defined (#88), registered (#89) |
| [Fixed TLV all-occurrences lookup contract](../fixed/all-occurrences-lookup.md) | Lookup of every occurrence of a tag, strict and on guaranteed complete input: requests, result, rejection, permitted native calls, applicability, and evidence | Defined (#96), registered (#97) |
| [Fixed TLV valid-input sequence contract](../fixed/valid-input-sequence.md) | Decoding and encoding of a complete sequence on guaranteed valid input: independent requests, guarantees and their verification, results, errors, applicability, and evidence | Defined (#105); decode registered (#106), encode registered (#107) |
| [Keyed lookup compatibility](keyed-lookup-compatibility.md) | How the strict keyed lookup fits the common contract, Probe protocol 1, and its reports, how lookup and decode results are reported separately, and the follow-ups | Record (#57, #59) |
| [Strict encoding compatibility](strict-encoding-compatibility.md) | How the strict encode fits the common contract and Probe protocol 1, how encode results are reported separately, the follow-ups, and how later requests relate to it | Record (#67, #69) |
| [Strict encoding coverage](strict-encoding-coverage.md) | The strict encode cases: pinned revision, targets, exclusions, limits, and reviews | Record (#68, #69) |
| [Round-trip compatibility](round-trip-compatibility.md) | How Probe handles the round trips, what an adapter has to do, how each direction is reported separately, and the follow-ups | Record (#82) |
| [Round-trip coverage](round-trip-coverage.md) | The round-trip cases: pinned revision, targets in each direction, standalone counterparts, exclusions, limits, and reviews | Record (#81, #82) |
| [Valid-input lookup compatibility](valid-input-lookup-compatibility.md) | How Probe handles the valid-input lookup, what an adapter has to do, how valid-input and strict results are reported separately, which implementations are eligible, and the follow-ups | Record (#91) |
| [Valid-input lookup coverage](valid-input-lookup-coverage.md) | The valid-input lookup cases: pinned revision, selection of the subjects, targets, exclusions, limits, and reviews | Record (#90, #91) |
| [All-occurrences lookup compatibility](all-occurrences-lookup-compatibility.md) | How Probe handles the all-occurrences lookup, what an adapter has to do, how the results of each request are reported separately, which implementations are eligible, and the follow-ups | Record (#99) |
| [All-occurrences lookup coverage](all-occurrences-lookup-coverage.md) | The all-occurrences lookup cases: pinned revision, targets for each request, exclusions, limits, and reviews | Record (#98, #99) |
| [Valid-input sequence compatibility](valid-input-sequence-compatibility.md) | How Probe handles the valid-input decode and encode, what an adapter has to do, how the results of each request are reported separately, which implementations are eligible, and the follow-ups | Record (#108) |
| [Valid-input decode coverage](valid-input-decode-coverage.md) | The valid-input decode cases: pinned revision, targets, exclusions, limits, and reviews | Record (#106, #108) |
| [Valid-input encode coverage](valid-input-encode-coverage.md) | The valid-input encode cases: pinned revision, targets, exclusions, limits, and reviews | Record (#107, #108) |
| [BER-TLV normative contract](../ber/README.md) | BER-TLV framing rules after X.690, the strict sequence decode, its result and rejection reasons, and the difference between format rules and implementation limits | Defined and registered (#128) |
| [BER-TLV structural decode](../ber/structural-decode.md) | The strict tree decode: nested children, the end of a definite element as a boundary for its descendants, its result, and the reason `nesting` | Defined and registered (#130) |
| [BER-TLV strict encoding](../ber/encoding.md) | The strict flat and nested encodes: shortest lengths, preserved contents, the reason `invalid-contents`, and the three output policies | Defined and registered (#131) |
| [BER-TLV round trips](../ber/round-trip.md) | The round trips in both directions and views, and the octets at their end | Defined and registered (#131) |
| [BER-TLV strict lookup](../ber/lookup.md) | The strict lookups of the first and of all outermost elements with an identifier: the match, the acceptance of the structural decode, and the selected elements | Defined and registered (#139) |
| [BER-TLV request and coverage matrix](ber-coverage-matrix.md) | The registered, deferred, and excluded BER requests, the coverage targets with their X.690 clauses, exclusions, and the review of expectations | Plan (#128) |
| [BER sequence decode coverage](ber-sequence-coverage.md) | The cases of the strict BER sequence decode: targets, limits, review, and observations of implementations | Record (#129) |
| [BER structural decode coverage](ber-structural-coverage.md) | The cases of the strict BER tree decode: targets, consistency with the sequence decode, limits, review, and observations of implementations | Record (#130) |
| [BER encoding and round-trip coverage](ber-writing-coverage.md) | The cases of the BER encodes and round trips: targets, consistency, limits, review, and observations of an implementation | Record (#131) |
| [BER lookup coverage](ber-lookup-coverage.md) | The cases of the BER lookups: targets, consistency with the structural decode, limits, review, and observations of an implementation | Record (#139) |
| [BER coverage audit](ber-coverage-audit.md) | All BER requests together: cases, checks, targets, boundaries, clauses, unmatched checks, exclusions, and the missing conformance evidence | Record (#133) |
| [BER lookup and valid-input assessment](ber-lookup-valid-input-assessment.md) | Which BER lookup and `valid-input` requests are supported, deferred, or excluded, the meaning and coverage of the two supported lookups, and the capabilities of implementations | Decision (#132) |
| [Universal test case contract](test-case-contract.md) | Member names, canonical representation, identity, digest, lifecycle, registry, compatibility, and versioning | Defined (#6), approved (#9), revised (#121, #122) |
| [Release-scoped contract](release-scoped-contract.md) | The replacement of numbered schemas and editions: identities, request identity, support for each request, digests, the transition of all cases, and release compatibility | Defined (#121), in effect (#122, #123) |
| [Migrating to Corpus 0.3.0](migration-0.3.0.md) | For consumers: the last pins with the numbered layout, the first one without it, the steps between them, and the state of consumers and the release | Guide (#124) |
| JSON Schemas (`schemas/`) | The machine-readable case, domain payload, registry, and lifecycle log schemas | Defined (#7), approved (#9), one for each name (#122) |
| [Integrity checks](integrity.md) | Collection and history checks, with contributor tests under `tests/` | In effect (#8) |
| [Expectation consistency](expectation-consistency.md) | Which expected results of different checks of one format are compared, how contradictions and gaps are reported, and what agreement does not show | Defined (#113), implemented (#114, #115), and enforced by a hook and CI (#116) |
| [Contract approval](contract-approval.md) | The review that approved the initial data contract, its evidence, and the follow-up scope | Record (#9) |
