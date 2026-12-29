<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Universal test case contract

This document defines the data contract of every OpenTLV Corpus test case:
the members of a case document and their canonical representation, case
and check identity, the definition digest, the lifecycle of a case, the
revision and versioning rules, the shared registry, and how a consumer
treats what it does not know. It details the frame that the
[Corpus architecture](architecture.md) sets. Where the two differ, the
architecture is authoritative for boundaries and responsibilities, and this
contract for member names, value formats, and rules.

A domain contract, such as the
[Fixed TLV normative contract](../fixed/README.md), defines the meaning of
the domain-specific members: the format configuration, the input, the
permitted requests, and the logical result. This contract defines
everything else and is the same for every domain.

The rules use "must" and "never" for requirements. Producers are the
contributors and reviewers who add or change Corpus data; consumers are the
tools that read it, as defined in the architecture. Everything in this
document is normative except the [examples](#examples) and the parts marked
informative.

This contract describes the snapshot that contains it. A
[Corpus release](#versioning) is the only unit of compatibility: schemas and
formats have no numbers of their own. The JSON
Schemas in `schemas/` encode the contract, as
described in [what the schemas check](#what-the-schemas-check), and the
[integrity checks](integrity.md) enforce the rules that a schema cannot
express. The [release-scoped contract](release-scoped-contract.md) (#121) gives
the reasons for this model, examples for each request, and the
[transition](release-scoped-contract.md#transition) from the numbered layout.

## Case document

A case is one JSON document in its own file. Its top-level object has
exactly these four members, in this order:

| Member | Content |
| --- | --- |
| `schema` | The case schema identity, `urn:opentlv:corpus:schema:case` |
| `id` | The case ID, as defined in [identity](#identity) |
| `normative` | The subject of the case and the assertions about it |
| `informative` | Title, description, tags, related cases, oracle evidence, and provenance |

`schema`, `id`, and `normative` define the case and are covered by the
[definition digest](#definition-digest). `informative` documents the case and
never changes what it means. No other member is permitted at any level:
every object in a case is closed, and a member that this contract or the
domain contract does not define makes the document invalid.

### Normative subject

`normative` has exactly these members, in this order:

| Member | Content |
| --- | --- |
| `standard.ref` | The registered format, for example `urn:opentlv:corpus:standard:fixed` |
| `standard.rules` | A rule set that the format registers, for example `flat` |
| `configuration` | The format configuration, with the members the domain contract defines |
| `input` | The input, with the members the domain contract defines |
| `assertions` | One or more assertions about this subject |

A case has exactly one subject: one standard reference, one configuration,
and one input. A different configuration or input is a different case.

`standard.ref` has the form `urn:opentlv:corpus:standard:<format>`, where
`<format>` is the format name, a lowercase word that is also the name of its
domain directory. It never has a number. A rule set name, such as `flat`, has
the grammar of the `rules` part of a case ID.

### Assertions

Each element of `normative.assertions` is an object with these members, in
this order:

| Member | Required | Content |
| --- | --- | --- |
| `key` | Yes | The assertion key, unique within the case |
| `request` | Yes | `operation`, `strictness`, and `view`: what the implementation is asked to do |
| `clauses` | Yes | The clause IDs, registered for the request, that the assertion exercises |
| `requires` | No | The registered capabilities the implementation must declare for the assertion to apply |
| `expect` | Yes | The expected result, as defined in [expectations](#expectations) |

- **Key.** A key is 1 to 32 characters of lowercase letters, digits, and
  single hyphens between them, starting with a letter. It matches
  `^[a-z][a-z0-9]*(-[a-z0-9]+)*$`, for example `decode`.
- **Check identity.** The check ID of an assertion is
  `<case-id>/<assertion-key>`, for example `fixed.flat.000001/decode`.
  Because case IDs are globally unique and keys are unique within a case,
  check IDs are globally unique.
- **Request.** Each of `operation`, `strictness`, and `view` is a string
  with the grammar of an assertion key. The combination must be one that the
  format registers for the rule set. See [operations](#operations).
- **One operation.** All assertions of a case have the same `operation`,
  because it decides the form of the input. They can differ in `strictness` and
  `view`. If one request guarantees a property of the input, the input has it,
  whatever the other requests permit.
- **Clauses.** `clauses` is a nonempty array of distinct clause IDs that the
  format registers for the request, such as `element.tag`. They name the rules
  that justify the expectation. Their order carries no meaning. A clause ID
  has the grammar of a [reason ID](#registry).
- **Requires.** `requires` is a nonempty array of distinct capability IDs
  that the format registers for the request. When the assertion needs no capability, the
  member is omitted; an empty array is not permitted. Its order carries no
  meaning. Fixed registers no capabilities, so Fixed assertions omit it.
- **No redundant assertions.** No two assertions of a case have the same
  `request` and the same set of `requires`. Such assertions would be the
  same check twice. A Fixed case therefore has at most one assertion for each
  registered request of its operation.
- **Stable keys.** Once a case is merged, each of its keys names the same
  assertion for as long as the case exists. Changing or removing an
  assertion is a normative change, governed by the
  [revision rules](#revision-and-phases). The `revise` event of a revision
  that removes assertions lists their keys in `removed_keys`, and a key
  listed there is never used again in that case. The lifecycle log
  therefore holds every removed key, and a check needs no Git history to
  find reuse.

The order of the assertions carries no meaning, but it is part of the
digest. A revision that adds an assertion appends it, and existing
assertions are never reordered.

### Operations

The meaning of a check is identified by its descriptor: the format, the rule
set, and the `operation`, `strictness`, and `view` of its request. A format
registers each permitted request, and defines the members of `input` and of the
accepted result that go with it:

| Fixed request | Input | Accepted result |
| --- | --- | --- |
| `decode`, `strict`, `sequence` | `octets` | `elements`: every element in input order |
| `decode`, `valid-input`, `sequence` | `octets`, guaranteed to be a complete sequence | `elements`, as for `strict` |
| `lookup`, `strict`, and `first`, `last`, or `any` | `octets` and the queried `tag` | `selected`: the selected value, or nothing when the tag is absent |
| `lookup`, `strict`, `all` | `octets` and the queried `tag` | `selected`: the value of every occurrence in wire order, or nothing when the tag is absent |
| `lookup`, `valid-input`, and `first`, `last`, `any`, or `all` | `octets`, guaranteed to be a complete sequence, and the queried `tag` | `selected`, as for `strict` |
| `encode`, `strict`, `sequence` | `elements`: the whole sequence in order | `octets`: the whole encoded sequence |
| `encode`, `valid-input`, `sequence` | `elements`, in which every tag and value length is guaranteed to fit its field | `octets`, as for `strict` |
| `decode-encode`, `strict`, `sequence` | `octets` | `octets`: what the encode step produced from the decoded sequence |
| `encode-decode`, `strict`, `sequence` | `elements`: the whole sequence in order | `elements`: what the decode step produced from the encoded octets |

- **One permanent meaning.** The input, guarantee, result, and outcome of a
  registered descriptor never change, and its clause and reason IDs keep their
  meaning. No release gives a descriptor another meaning. New semantics need a
  new operation, strictness, view, rule set, or format, and the old descriptor
  stays registered.
- **No substitution.** A lookup is never a decode with a filter, and a result
  for one request is never a result for another. The payload schema ties each
  request to the form of its input and result, so a decode result is invalid as
  a lookup or encode expectation. The `strict` and the `valid-input` request of
  an operation have the same form of result, but are different requests, and
  neither replaces the other. The same holds for the view `all` and the views
  that select one occurrence, and for the two round-trip directions.
- **Operands.** An argument of an operation that is part of its subject, such
  as the queried tag, is a member of `input`, which the domain defines.
  `request` has the same three members for every domain.
- **Declared support.** A descriptor is also the unit of support. An adapter
  declares each request that it supports, together with the configurations that
  it supports for exactly this request, so a reader can support more widths than
  a writer. Nothing is inferred from another request; see
  [independent support](release-scoped-contract.md#independent-support). A check
  whose request or configuration is not declared is unsupported. It is neither
  failed nor omitted.
- **Capabilities.** A format registers a capability for a request only for a
  property that the request does not state. `requires` then makes a check not
  applicable when the capability is missing. The lookup views need none,
  because the request names them.

### Expectations

`expect` has exactly one of two forms:

| Form | Members | Meaning |
| --- | --- | --- |
| Single result | `result` | The implementation must produce this result |
| Alternatives | `one_of`, `basis` | The implementation must produce one of these results |

A result is an object whose `outcome` is `accept` or `reject`:

- **Accept.** An accepted result has `outcome` and the members of the
  logical result that the domain contract defines, and no `reason`. For a
  Fixed decode, it is `{"outcome": "accept", "elements": [...]}`, for a
  Fixed lookup `{"outcome": "accept", "selected": [...]}`, and for a Fixed
  encode `{"outcome": "accept", "octets": "..."}`. A Fixed round trip has the
  form of its second step.
- **Reject.** A rejected result has exactly `outcome` and `reason`. The
  reason is a leaf reason of its request: it is in the `reasons` that the
  registry lists for the request, and no other reason in that list has it as its
  parent. A reason registered for another request never changes whether it is a
  leaf for this one. A rejection carries no partial result.

`one_of` is an array of at least two pairwise distinct results. It is
permitted only when the domain contract states that more than one result is
correct for the request, and `basis` names how the contract states it:

| `basis` | Meaning |
| --- | --- |
| `permitted-alternatives` | The cited clauses permit each listed result for this subject |
| `implementation-defined` | The cited clauses leave the choice among the listed results to the implementation |

The cited `clauses` must contain the clauses that permit the alternatives,
and `informative.oracle.rationale` must explain them. In Fixed, only a lookup
with the view `any` uses `one_of`, with `permitted-alternatives`, when the
occurrences of the queried tag have different values. Every other Fixed request
has exactly one result for each input, so its assertions use `result`.

The verdict depends on the outcome; the
[consumer contract](architecture.md#consumer-contract) defines the steps
that lead to it:

- An observed acceptance matches when the expected result, or one of the
  alternatives, is an acceptance whose logical result is structurally equal
  to the observed one.
- An observed rejection matches when the expected result, or one of the
  alternatives, is a rejection, whatever the reasons.
- The reason match of an observed rejection is reported separately from
  the verdict. Compared with the reasons of the expected rejections, it is
  `exact` when it equals one of them, `ancestor` when it is a registered
  ancestor of one of them, `mismatch` for any other reason, including an
  unregistered one, and `unavailable` when the implementation reports no
  reason.

### Informative metadata

`informative` has these members, in this order:

| Member | Required | Content |
| --- | --- | --- |
| `title` | Yes | One line of 1 to 120 characters that names what the case tests |
| `description` | No | Plain text that explains the case further. Omitted rather than empty |
| `tags` | Yes | Distinct tags for selection, in ascending order. Possibly empty |
| `related` | No | Distinct IDs of related cases in the same collection, in ascending order. Omitted rather than empty |
| `oracle` | Yes | The independent evidence for every expectation of the case |
| `provenance` | Yes | Where the case comes from and under which license |

A tag has the same grammar as an assertion key. A case never lists itself
in `related`. Consumers may use the title, description, and tags for
selection and display. Nothing in `informative` affects applicability,
execution, or the verdict, and none of it is passed to the adapter.

#### Oracle

`oracle` records why the expectations are correct, independently of any
implementation:

| Member | Required | Content |
| --- | --- | --- |
| `kind` | Yes | `specification`, `published-vector`, or `operation-contract` |
| `rationale` | Yes | Nonempty text that derives each expectation from the evidence |
| `vector` | For `published-vector` only | `url`, `revision`, `license`, and optionally `item` |
| `review` | Yes | How the expectations were reviewed |

| `kind` | The expectation follows from |
| --- | --- |
| `specification` | The format rules of the referenced normative contract, such as the wire format and its representation |
| `published-vector` | A test vector that a third party published, identified by `vector` |
| `operation-contract` | The definition of the requested operation in the referenced normative contract, such as its strictness, view, or rejection reasons, rather than the format rules alone |

A case with several assertions names the kind that applies to most of its
expectations and explains the others in `rationale`.

`vector` identifies the published item: `url` is the HTTPS URL of the
publication, `revision` is the exact version, release, or commit it was
taken from, `license` is the SPDX identifier under which it is
redistributed, and `item` is the vector's own identifier in that
publication, when it has one. The license must be one that the registry
lists as eligible.

`review` has these members:

| Member | Content |
| --- | --- |
| `status` | `self-reviewed` when every reviewer is an author of the case, or `peer-reviewed` when at least one reviewer is not |
| `reviewers` | Distinct contributor identities of the people who checked the expectations against the evidence |
| `date` | The calendar date the review was completed, as `YYYY-MM-DD` |

A contributor identity is a GitHub account login, such as
`example-author`, compared case-insensitively. It matches
`^[A-Za-z0-9](-?[A-Za-z0-9])*$` and has at most 39 characters.

Agreement between implementations, including OpenTLV Core, is never an
oracle kind. It can be mentioned in `rationale` as corroboration only. An
expectation is never changed to match observed behavior, as described in
[oracle independence](architecture.md#oracle-independence-and-provenance).

#### Provenance

| Member | Required | Content |
| --- | --- | --- |
| `origin` | Yes | `authored`, `imported`, or `migrated` |
| `authors` | Yes | Distinct contributor identities of the authors of the case |
| `license` | Yes | The SPDX identifier of the case's license. It must be eligible in the registry |
| `source` | For `imported` and `migrated` only | `identity`, `revision`, `path`, and optionally `original_id` |

| `origin` | Meaning |
| --- | --- |
| `authored` | Written for the Corpus by its authors |
| `imported` | Converted from third-party material, such as a published vector set |
| `migrated` | Converted from another data set of the same authors, licensed for the Corpus by them |

`source` identifies the original: `identity` is the HTTPS URL of the source
repository or data set, `revision` the exact revision it was taken from,
`path` the location of the item in that revision, and `original_id` the
item's identifier there, when it has one. Imported material must also meet
the rules for [third-party material](licensing.md#third-party-material).
The license recorded here must agree with the file's REUSE metadata.

## Representation

Every case uses a lossless JSON representation, so that any conforming JSON
parser in any language reads the same values:

- **Text.** A document is UTF-8 without a byte order mark. Strings contain
  only Unicode scalar values and are never normalized: two strings are equal
  only when their code points are equal.
- **Members.** Object member names are unique within their object. Optional
  members are omitted when they have no value; no member is `null`.
- **Numbers.** A JSON number is used only for a small integer that a
  contract defines as a number, such as a field width. It is written without
  a fraction, an exponent, or a minus sign on zero, and lies within
  -(2^53 - 1) through 2^53 - 1. Every value that can exceed that range,
  such as a tag, a length, or a 64-bit quantity, is a string.
- **Octets.** An octet string is lowercase hexadecimal with two digits per
  octet, in wire order. The empty string is zero octets.
- **Order.** Arrays keep their order. Where a domain result is a sequence,
  such as the Fixed elements, the order is significant and repeated values
  are kept as separate entries.
- **No derived values.** A document never states a value that another
  member determines, such as the decoded length of a value whose octets it
  already lists.
- **Layout.** Case files use the repository's
  [JSON format](development.md#json-format) and the member order of this
  contract. Layout and member order never change the meaning or the digest.

A domain contract can add representation rules for its own members, but not
weaken these.

### Fixed TLV members

The Fixed TLV contract (#5) selects the member names and representations of
its domain-specific members. This contract adopts them unchanged:

| Member | Representation |
| --- | --- |
| `normative.configuration` | `tag` and `length`, each with `width` (integer 1 through 8) and `byte_order` (`big-endian` or `little-endian`) |
| `octets` | The whole input, or the whole encoded sequence, as an octet string |
| `elements` | The whole sequence in order: an array of `{"tag": ..., "value": ...}` without lengths |
| `tag` | Lowercase hexadecimal, most significant octet first, two digits per octet of the configured width, independent of the tag byte order |
| `value` | An octet string. No decoded length is stated |
| `selected` | An array of the selected values as octet strings, or an empty array when the queried tag is absent. Only the view `all` can select more than one value: every occurrence in wire order, with repeated and empty values |

The operation decides which of them a case has:

| Operation | `normative.input` | Accepted result, beside `outcome` `accept` | Expected rejection |
| --- | --- | --- | --- |
| `decode` | `octets` | `elements` | `strict` only: `truncated.header.tag`, `truncated.header.length`, or `truncated.value` |
| `lookup` | `octets`, and `tag`: the queried tag | `selected` | As for `decode` |
| `encode` | `elements` | `octets` | `strict` only: `unrepresentable.tag` or `unrepresentable.length` |
| `decode-encode` | `octets` | `octets` | Never. An observed rejection has the reason `round-trip.first-step` or `round-trip.second-step` |
| `encode-decode` | `elements` | `elements` | The same |

- **Guaranteed input.** A `valid-input` decode or lookup has a complete sequence
  as its `octets`. In a `valid-input` encode, every tag and value length fits its
  field. A rejection is never expected, and the registry lists no reasons for
  these requests.
- **Tags that do not fit.** Only the input of a `strict` encode can have a tag
  that the configured field cannot hold. It is written in the fewest whole octets
  that hold it, which are more than the tag width.

The [Fixed TLV contracts](../fixed/README.md#identity-and-requests) define the
meaning of each request.

### BER-TLV members

The [BER-TLV contract](../ber/README.md#representation) defines the request `decode`, `strict`,
`sequence`, and the [structural decode](../ber/structural-decode.md#representation) the request
`decode`, `strict`, `tree`. The [encoding](../ber/encoding.md#requests) and the
[round trips](../ber/round-trip.md#requests) define six more requests, and the
[lookup](../ber/lookup.md#requests) two. They select these members:

| Member | Representation |
| --- | --- |
| `normative.configuration` | The empty object, because BER framing has no parameters |
| `octets` | The whole input of a decode, lookup, or decode→encode, or the accepted result of an encode or decode→encode, as an octet string |
| `elements` | The accepted result of a decode or encode→decode, or the whole input of an encode or encode→decode. The outermost elements in order: an array of `{"identifier": ..., "length_form": ..., "contents": ...}`. With the view `tree`, a constructed element has its own `elements`, its children, instead of `contents` |
| `selected` | The accepted result of a lookup: the selected outermost elements in wire order, in the form of `elements` with the view `tree`. Empty if the identifier is absent, and at most one element with the view `first` |
| `identifier` | All identifier octets as an octet string in wire order. In `normative.input`, the queried identifier of a lookup |
| `length_form` | `definite` or `indefinite`. A string, so the indefinite form never equals a length |
| `contents` | The contents as an octet string, without the element's own end-of-contents octets |

`normative.input` has exactly one of `octets` and `elements`, and for a lookup also `identifier`. An expected rejection of a decode or lookup has a leaf of `truncated` or `malformed`, as the
[reasons](../ber/README.md#rejection-reasons) define, or, only for a lookup and a decode with the view `tree`,
[`nesting`](../ber/structural-decode.md#rejection-reasons). That of a flat encode has
[`invalid-contents`](../ber/encoding.md#rejection-reasons). No other BER request expects a rejection.

## Consumer behavior

A consumer follows the [consumer contract](architecture.md#consumer-contract)
of the architecture. It decides the following situations without any
domain-specific logic, and none of them yields a pass:

| Situation | Consumer result |
| --- | --- |
| The snapshot has numbered identities, other schema files than this contract defines, or a schema or document with another identity | The whole snapshot is rejected before a case is selected, as in [old and mixed snapshots](release-scoped-contract.md#old-and-mixed-snapshots). No case is executed or converted |
| The document is invalid against its schema, the registry, or the collection rules | Every check of the case is unsupported and reported as a Corpus defect; the case is not executed |
| `standard.ref` or `standard.rules` is not registered, or the adapter does not support it | Unsupported |
| The adapter does not support the configuration or the request | Unsupported |
| The adapter does not declare a capability that the assertion `requires` | Not applicable |
| The adapter reports that the input exceeds an implementation limit, or that it cannot perform the request | Unsupported |
| The implementation crashes, times out, or returns a malformed response | Error |

- **Strict reading.** A consumer validates each document only with the schemas
  of the same snapshot: a case against the case schema and the payload schema
  that the registry records for its format, and against the registry, before it
  uses any member. It never guesses the meaning of an unknown identity,
  member, or value, and it never executes a case it cannot fully validate.
- **Informative content.** A consumer may display `informative` content or
  use its tags for selection, but never for applicability, execution, or
  the verdict.
- **Lifecycle.** The consumer projects each case's state from the lifecycle
  log, as defined in [projection](#projection-and-historical-results).
  Selecting `active` cases only is the recommended default. A deprecated
  case is still correct and may be selected. An invalid case is known to be
  wrong: a consumer may execute it for diagnosis, but its results are never
  conformance evidence.
- **Reports.** Each result names its check ID and the case's definition
  digest, so that it stays attributable after a revision.

## Identity

A case ID has the form `family.rules.serial`:

- **`family` and `rules`.** Each is 1 to 16 lowercase letters and digits,
  starting with a letter. Together they form the namespace, such as
  `fixed.flat`.
- **`serial`.** Exactly six decimal digits, from `000001` through `999999`.
  `000000` is reserved and never allocated.

The whole ID matches `^[a-z][a-z0-9]{0,15}\.[a-z][a-z0-9]{0,15}\.[0-9]{6}$`
and does not end in `000000`. It is also the case's file name, without the
`.json` extension.

The parts of an ID allocate it; they do not classify the case. Consumers
select cases by their normative content and informative tags, never by the
namespace or serial.

### Namespaces and allocation

The registry lists every namespace. A namespace has a purpose, a
collection, the standards its cases may reference, a highest allocated
serial, and a status:

| Namespace | Collection | Purpose |
| --- | --- | --- |
| `fixed.flat` | `conformance` | Fixed TLV cases with the `flat` rule set |
| `ber.framing` | `conformance` | BER-TLV cases with the `framing` rule set |
| `example.case` | `example` | Examples and fixtures. Reserved: never conformance data |

- **Allocation.** A change that adds cases to a namespace allocates the
  next serials in that change. If the namespace's highest allocated serial
  is *h* and the change adds *k* cases, their serials are *h* + 1 through
  *h* + *k*, and the change sets the highest allocated serial to *h* + *k*.
  When two pull requests allocate the same serials, the one that merges
  later renumbers its cases before it merges.
- **Permanence.** An ID is permanently allocated when its case is merged to
  the default branch. It is never reused for another subject, and its
  serial is never allocated again.
- **Monotonic.** The highest allocated serial of a namespace never
  decreases.
- **Closing.** A namespace whose status is `closed` never allocates another
  serial and is never reopened. Its existing cases are unaffected.
- **No repurposing.** A namespace is never removed, and its ID, purpose, and
  collection never change. The standards it permits can only be extended.

### No deletion and no reuse

A conformance case that has reached the default branch never disappears, and
its ID never names a different subject. Its file is never removed, and its
definition changes only through a recorded [revision](#revision-and-phases).
A case that should no longer be used is deprecated or invalidated through
the [lifecycle](#lifecycle). Moving a case file is not deletion when its ID
and definition are preserved. A conformance case stays in its collection.

This contract provides no removal path. If the Corpus were ever legally
required to remove a case, that would need a separate, explicitly approved
decision, and the ID would still never be reused.

## Collections and schema resolution

A collection is a set of case files with their own lifecycle log. The files
are the collection; no wrapper, index, or manifest lists them.

| Collection | Case files | Namespaces | Lifecycle log |
| --- | --- | --- | --- |
| Conformance | `<domain>/cases/<case-id>.json` | Registered `conformance` namespaces | `lifecycle.json` |
| Example | `examples/cases/<case-id>.json`, as described in the [example collection](../examples/README.md) | `example.case` | `examples/lifecycle.json` |

The [schema tests](../tests/README.md) keep their inputs outside both
collections. These inputs consume no serials and have no lifecycle log.

A case's domain directory is the directory of the normative contract that
the registry records for its `standard.ref`. A case in one collection never
refers to a case in another, through `related` or a lifecycle replacement.

Every schema has an identity of the form `urn:opentlv:corpus:schema:<name>`,
where `<name>` is a lowercase word. The schema is the file
`schemas/<name>.schema.json`, and its `$id` is the identity. Neither has a
number. `schemas/` contains exactly these files:

| Identity | File | Validates |
| --- | --- | --- |
| `urn:opentlv:corpus:schema:case` | `schemas/case.schema.json` | The common envelope and members of every case, with no reference to any format |
| `urn:opentlv:corpus:schema:registry` | `schemas/registry.schema.json` | `registry.json` |
| `urn:opentlv:corpus:schema:lifecycle` | `schemas/lifecycle.schema.json` | `lifecycle.json` and `examples/lifecycle.json` |
| `urn:opentlv:corpus:schema:<format>`, one for each registered format | `schemas/<format>.schema.json`, such as `schemas/fixed.schema.json` and `schemas/ber.schema.json` | The members of a case that the format defines: configuration, input, requests, and results |

A case is validated against two schemas:

- **Case schema.** It validates the envelope
  and the common members. It requires `configuration` and `input` to be
  objects and an accepted result to have `outcome`, and leaves their
  format-specific members to the payload schema. It names no format.
- **Payload schema.** The schema that the registry records as the
  `payload_schema` of the case's `standard.ref` validates `configuration`,
  `input`, each `request`, and each expected result, and closes them: it
  permits no member that the domain contract does not define.

A case is valid only if it is valid against both. A new format adds a payload
schema and a registry entry. A new operation of a format extends its contract,
its payload schema, and its registry entry, and adds no file. Neither changes
the case schema. The names `case`, `registry`, and `lifecycle` are never format
names.

The same identity in two snapshots does not mean that both have the same layout.
Consumers resolve schema identities to the files of the same snapshot and never
fetch a schema over the network. The URNs are names, not locations.

### What the schemas check

The schemas use JSON Schema Draft 2020-12. Each one is self-contained: it
refers only to its own definitions, never to another schema, so any
validator can apply it offline without resolving identities. Each object is
closed (`additionalProperties` is false), except the members that the case
schema leaves to the payload schema. A string with an anchored pattern also
never contains an LF, because some validators let `$` match before a final
LF. An HTTPS URL must have a DNS host name and may have a port; the rest of
the URL is not validated.

| Schema | Checks |
| --- | --- |
| Case | The four top-level members, the normative subject, and `informative`; the grammars of IDs, keys, clause, reason, and capability IDs, tags, contributor identities, dates, HTTPS URLs, SPDX identifiers, and titles; that `expect` has either `result`, or `one_of` with at least two distinct results and `basis`; that a rejected result has exactly `outcome` and a `reason`, and an accepted result no `reason`; that `vector` is present exactly for `published-vector`, and `source` exactly for `imported` and `migrated` |
| Fixed payload | `standard` of Fixed with the rule set `flat`; the closed configuration with widths 1 through 8 and both byte orders; canonical lowercase octet strings; only the 14 registered requests, one operation for all assertions, each request at most once, and no `requires`; the closed input of the operation; the closed accepted result of each request, with at most one selected value except for the view `all`; a rejected result with a leaf reason, only for a `strict` decode, lookup, or encode; `one_of` only for the view `any`, with the basis `permitted-alternatives` and only results that select a value; each tag exactly two digits per octet of the configured tag width, or, in the input of a `strict` encode, longer without a leading `00` octet; and, for a `valid-input` encode and an `encode-decode`, each value short enough for a length field of one or two octets. It cannot decide whether `octets` are a complete sequence, or whether a value fits a wider length field. The [integrity check](integrity.md#collection-rules) decides both for the `valid-input` requests |
| BER payload | `standard` of BER with the rule set `framing`; the empty configuration; canonical lowercase octet strings; only the ten registered requests of one operation, each at most once, and no `requires` or `one_of`; the closed input and the accepted result of each request; each identifier in its only valid form and never the reserved tag; `indefinite` only with a constructed identifier; with the view `tree`, `elements` exactly in a constructed and `contents` exactly in a primitive element, at every depth, also for the selected elements of a lookup, of which the view `first` has at most one; a rejected result with a leaf reason of the request. It cannot decide whether an expected result is correct for the input, whether a selected element has the queried identifier, or whether the contents of a flat constructed element are a valid structure |
| Registry | Every member and entry of the [registry](#registry); payload schema identities, which never use the names `case`, `registry`, or `lifecycle`; contract paths of the form `<format>/README.md`; the rule sets of each format, and the clauses, reasons, and capabilities of each request; namespace IDs; highest serials from 0 through 999999 |
| Lifecycle | The members of the log and of each event; the reasons that each event permits, and when a `replacement` is required or not permitted; `revised_digest` exactly for `revise`; `removed_keys` only for a `correction`; `stable` only in the conformance log, with a release of 1.0.0 or higher without a pre-release |

The payload schema applies to the whole case document, so that it can relate
the configuration to the expected results, and leaves every member that the
case schema defines to it. It checks the standard itself, so it never accepts a
case of another format.

A schema cannot express a rule that compares documents, revisions, or
array elements, or that depends on the lexical form of the JSON text. Those
rules are [integrity rules](#integrity-rules), which the
[integrity checks](integrity.md) enforce. In
particular, no schema checks member order, ascending order, the uniqueness
of assertion keys or registry IDs, case-insensitive identity comparison,
duplicate member names, or numbers such as `2.0`, which a schema accepts as
the integer 2.

## Definition digest

The definition digest identifies the exact definition of a case. It is
`sha256:` followed by the 64 lowercase hexadecimal digits of the SHA-256 hash
of the octets defined below:

1. Parse the case file as JSON. Reject the document if it has duplicate
   member names in any object, a number that is not finite, a number with a
   fraction or an exponent, an integer outside -(2^53 - 1) through
   2^53 - 1, or a string that is not a sequence of Unicode scalar values.
2. Form the object with exactly the members `schema`, `id`, and `normative`
   of the parsed document, with their values unchanged.
3. Serialize that object with the JSON Canonicalization Scheme of
   [RFC 8785]: members sorted by name, no insignificant whitespace, and the
   canonical string and number forms. Arrays keep their order, and strings
   are not normalized.
4. Encode the result as UTF-8, without a byte order mark or a trailing
   newline, and hash those octets.

Consequences:

- Any change to `informative`, to the layout of the file, or to the order of
  object members leaves the digest unchanged.
- Any change to `schema`, `id`, or a value or array order inside `normative`
  changes the digest, including a change that does not alter the meaning.
- A changed digest does not by itself require a new ID. The
  [revision rules](#revision-and-phases) decide that.

The digest is not stored in the case file. The lifecycle log records the
digests that its events are bound to, and consumers recompute digests to
verify them. The [digest vectors](#digest-vectors) show these rules on an
example.

## Lifecycle

Every case has one lifecycle state:

| State | Meaning |
| --- | --- |
| `active` | The case is correct and current. Every case is active when it is merged |
| `deprecated` | The case is still correct, but should no longer be selected by default, for example because another case supersedes it |
| `invalid` | The case is wrong, for example because its expectation contradicts its normative contract. Terminal |

The state changes only through events appended to the collection's
lifecycle log. The case file itself never records a state.

| Event | From | To | Effect |
| --- | --- | --- | --- |
| `deprecate` | `active` | `deprecated` | Sets the replacement when the reason requires one |
| `invalidate` | `active` or `deprecated` | `invalid` | Sets the replacement to the one given, or clears it |
| `reinstate` | `deprecated` | `active` | Clears the replacement |
| `revise` | `active` or `deprecated`; with the reason `migration` also `invalid` | Unchanged | Records a new definition digest |

An invalid case is never reinstated or corrected. Its correction is a new
case. Only a [migration](#migrations) can change its representation.

### Lifecycle log

A lifecycle log is a JSON document with these members:

| Member | Content |
| --- | --- |
| `schema` | `urn:opentlv:corpus:schema:lifecycle` |
| `collection` | `conformance` in `lifecycle.json`, or `example` in `examples/lifecycle.json` |
| `stable` | Only in the conformance log, and only from the [phase boundary](#phase-boundary) on |
| `events` | The events, in order. Possibly empty |

Each event has these members, in this order:

| Member | Required | Content |
| --- | --- | --- |
| `seq` | Yes | The event's position: 1 for the first event of the log, and one more than the previous event for each next one |
| `event` | Yes | `deprecate`, `invalidate`, `reinstate`, or `revise` |
| `case` | Yes | The case ID |
| `digest` | Yes | The case's definition digest before the event |
| `revised_digest` | For `revise` only | The case's definition digest after the revision |
| `removed_keys` | For a `revise` that removes assertions only | The distinct keys of the removed assertions, in ascending order |
| `replacement` | See the reasons below | The ID of the case that replaces this one |
| `reason` | Yes | The reason code, from the table below |
| `detail` | Yes | Nonempty text that explains the event |
| `actor` | Yes | The contributor identity of the person who proposed the event |
| `review` | Yes | The review of the event, with the same members as an oracle review. `peer-reviewed` means that a reviewer other than the actor reviewed it |
| `reference` | No | The HTTPS URL of the issue or pull request that justifies the event |

| Event | Reason | Replacement |
| --- | --- | --- |
| `deprecate` | `superseded`: another case covers the same purpose better | Required |
| `deprecate` | `duplicate`: another case has the same purpose | Required |
| `deprecate` | `retired`: the case is correct but no longer useful | Not permitted |
| `invalidate` | `incorrect`: the subject, a clause, or an expectation is wrong | Optional |
| `invalidate` | `superseded`: a new case corrects this one | Required |
| `invalidate` | `unjustified`: the evidence does not establish an expectation | Not permitted |
| `reinstate` | `reconsidered`: the deprecation no longer applies | Not permitted |
| `revise` | `correction`: a reviewed correction of the same subject, only before the phase boundary | Not permitted |
| `revise` | `migration`: a representation-only change, in any phase | Not permitted |

Event rules:

- **Append-only.** Events are never changed, removed, or reordered. A
  mistaken event is followed by a corrective event, such as `reinstate`.
- **Digest-bound.** `digest` equals the case's current digest at that point
  of the log. The `revised_digest` of a `revise` event equals the digest of
  the case file in the same change, and the case file and the event are
  changed together.
- **Replacements.** A replacement is a different case of the same
  collection that is `active` at that point of the log. Following
  replacements from any case never leads back to it.
- **Same collection.** An event names only cases of its own collection. The
  example log never names a conformance case.

### Projection and historical results

The current state of each case is projected from its collection's log,
deterministically:

1. Start every case as `active`, with no replacement. Its first digest is
   the `digest` of its first event, or the digest of its case file if it
   has no events.
2. Apply the events in `seq` order. Each event must be permitted from the
   current state and bound to the current digest.
3. The result is the case's state, current digest, replacement, and the
   ordered list of its earlier digests with the reason of each revision.
   The current digest must equal the digest of the case file.

A report names a check ID and a definition digest. Its result is annotated
from the projection, never rewritten:

| The reported digest is | Annotation |
| --- | --- |
| The current digest | The case's current state applies |
| An earlier digest, revised by a chain of `migration` revisions only to the current digest | Equivalent to the current definition; the current state applies |
| An earlier digest, revised by a `correction` on the way to the current digest | Superseded by a correction; the result does not describe the current definition |
| Not in the case's history | Unknown definition; the result cannot be attributed to this collection |

An invalidation applies to the current digest and to every earlier digest
that migrations alone link to it.

## Revision and phases

Released Corpus snapshots are permanent: a [release](#releases) tag is
never moved, deleted, or rewritten, and a revision changes only later
releases. A historical result can always be reproduced with the release it
was produced from.

### Before the phase boundary (0.x)

While the Corpus is in its 0.x phase, a reviewed in-place correction of a
conformance case is permitted when all of the following hold:

- The case keeps its subject and purpose: the correction fixes an error in
  its configuration, input, clauses, or expectations, or adds or removes an
  assertion about the same subject. It never turns the case into a test of
  something else.
- The case is not invalid.
- The change appends a `revise` event with the reason `correction`, the old
  and new digests, the keys of any removed assertions in `removed_keys`,
  and its review.
- The pull request justifies the correction, and the changelog entry lists
  every changed case ID.

Even in 0.x, a case is never deleted, its ID is never reused, and a
namespace or registry entry is never repurposed.

### Phase boundary

The stable phase begins with the first release whose version is 1.0.0 or
higher. The change that prepares that release adds `stable` to the
conformance lifecycle log:

```json
{
  "stable": { "release": "1.0.0", "after_seq": 42 }
}
```

`release` is that release's version, 1.0.0 or higher, and `after_seq` is
the `seq` of the last event before the boundary, or 0 if there is none. The
change that adds `stable` appends no events, so `after_seq` equals the last
`seq` of the log at that point, and every later event, including any
`correction`, falls after the boundary. Events up to
`after_seq` belong to the 0.x phase and remain valid; later events belong to
the stable phase. Once added, `stable` never changes and is never removed.

### Stable phase

After the phase boundary:

- **No semantic change in place.** A change to the meaning of a case, such
  as its subject, clauses, or expectations, needs a new case with a new ID.
  The old case is deprecated with `superseded`, if it is still correct, or
  invalidated with `superseded` or `incorrect`, if it is not, naming the new
  case as its replacement.
- **No corrections.** A `revise` event with the reason `correction` is not
  permitted.

### Migrations

A migration changes only the representation of a case and never its meaning. It
is permitted in every phase and for every state, and meets all of these
conditions:

1. The change modifies `schemas/case.schema.json` or the payload schema of the
   format, and the old representation is no longer valid.
2. One documented transformation produces every new definition from the old one.
3. The case keeps its ID, its standard, and the meaning of its configuration and
   input. Its assertions keep their keys, order, requests, clauses, capabilities,
   and the meaning of the expected results.
4. Each case has its own `revise` event with the reason `migration`, the digests
   before and after, and its review.
5. The release that contains it is a [breaking release](#releases).

An invalid case stays invalid, and only its representation changes. The history
check verifies what it can compare: the modified schema, the IDs, keys, order,
requests, clauses, and capabilities, and the digests of the events. Review
decides whether the meaning stayed the same.

The [transition](release-scoped-contract.md#transition) from the numbered layout
is a migration of every case. It was made from one parent commit, and its events
are the mapping from the old to the new digests.

## Versioning

A Corpus release is the only unit of compatibility:

| Identity or version | Identifies | Compatibility |
| --- | --- | --- |
| Signed release tag `v<version>` | An immutable snapshot of the whole repository: schema files, cases, registry, lifecycle logs, and documentation | The version states it, as defined in [releases](#releases) |
| Full commit SHA | The exact content of a development snapshot | None. Another commit can differ in any way |
| Schema identity and format reference | A kind of document or a format within one snapshot | None |
| Descriptor of a check | What is asked, as defined in [operations](#operations) | Its meaning is permanent |
| Case and check identity, definition digest | One subject and its assertions, and its exact definition | As [identity](#identity), the [digest](#definition-digest), and the [revision rules](#revision-and-phases) define |
| Consumer and protocol versions | Probe, its adapter protocol, and other consumers | Defined by those projects, not by the Corpus |

No Corpus document contains the version or commit of its snapshot. The consumer
gets the pin from its user, records it in its reports, and states which releases
or commits it supports. It never derives support from an identity or from a
successful validation.

### Releases

A Corpus release is the signed Git release tag of a commit on `main`. The
tag covers everything in that commit, and it is never moved, deleted, or
rewritten. Semantic Versioning applies to the whole release:

| Change | 0.x | From 1.0.0 |
| --- | --- | --- |
| Breaking | Minor, with a **Breaking Changes** section in `CHANGELOG.md` | Major, with a **Breaking Changes** section |
| Compatible addition | Minor | Minor |
| Compatible fix | Patch | Patch |

A release takes the highest level of its changes. The release process, its tag
enforcement, its publication, and the [offline archive](releasing.md#release-assets)
of the tagged files are [defined separately](releasing.md). The archive is a copy
and has no compatibility of its own.

### Compatibility of a change

| Change | Level |
| --- | --- |
| Another layout, a renamed or removed member, or a new required member | Breaking |
| A new optional member of a closed object, which a strict consumer rejects | Breaking |
| A [migration](#migrations) of cases | Breaking |
| A new format, rule set, request, reason, capability, or license in the registry | Addition |
| New cases, or a deprecation | Addition |
| A `correction` of a case in 0.x | Fix |
| An invalidation, with or without a replacement case | Fix |
| A schema that now rejects what the contract already forbids, or accepts what it already permits | Fix |
| Clarified documentation, titles, or descriptions | Fix |
| Another meaning of a descriptor, clause, or reason | Never permitted |
| A deleted case, a reused ID, or a changed event | Never permitted |

- **Review.** No check decides the level. The pull request states and justifies
  it. The schema hooks and the collection rules validate every document against
  the changed files, and the history rules protect cases, the registry, and the
  logs.
- **Digests.** The definition digest covers neither the schema files nor the
  release. If only the release changes, every case keeps its digest.
- **No old schemas.** `schemas/` holds only the current files. Earlier ones stay
  available at their tags and commits.
- **Changed results.** A fix can change the results of an implementation, so the
  changelog lists the ID of every corrected or invalidated case.

## Registry

`registry.json` is the single shared registry. It records the identities
that cases refer to and their meanings, and nothing executable: no suites,
campaigns, runner settings, or adapter configuration.

| Member | Entries |
| --- | --- |
| `schema` | `urn:opentlv:corpus:schema:registry` |
| `standards` | Each format: `ref`, `title`, `contract` (the repository path of its normative contract), `payload_schema` (the identity of its payload schema), and `rules`. Each entry of `rules` is a rule set with its `id` and its `requests`. Each request has `operation`, `strictness`, `view`, and its own `clauses`, `reasons`, and `capabilities` |
| `namespaces` | Each namespace: `id`, `collection`, `purpose`, `standards` (the permitted `ref` and `rules` pairs), `highest_serial`, and `status` (`open` or `closed`) |
| `reasons` | Each rejection reason: `id`, `parent` (omitted for a root), and `description` |
| `capabilities` | Each capability: `id` and `description` |
| `licenses` | Each SPDX license identifier eligible for redistribution in the Corpus: `id` |

- **Reasons.** A reason ID is one or more dot-separated segments with the
  grammar of an assertion key. A reason with a parent has the parent's ID
  followed by one more segment, and the parent is registered. The `reasons` of a
  request include every ancestor of the reasons it lists.
- **Capabilities.** A capability ID has the grammar of an assertion key.
  A request lists the capabilities its assertions may require.
- **Licenses.** A license is eligible only if it permits redistribution and
  is compatible with the repository license, as described in
  [licensing metadata](licensing.md#third-party-material).
- **Lists of a request.** An assertion cites only clauses, expects only leaf
  reasons, and requires only capabilities of its own request, so that all of them
  can be validated without reading the contract text. The lists of a registered
  request never change. Another request can register a child of an existing
  reason, for example `truncated.value.payload`, and the leaves of this request
  stay leaves.
- **Permanence.** No entry is ever removed. An entry's identity and meaning
  never change: its ID, `parent`, `contract`, `payload_schema`, the lists of a
  request, a namespace's `collection` and `purpose`, and the meaning of a
  reason or capability. Titles and descriptions may be clarified without
  changing the meaning. Formats, rule sets, requests, and a namespace's
  `standards` can be added and are never removed.

## Integrity rules

The JSON Schemas validate single documents, as described in
[what the schemas check](#what-the-schemas-check). The following rules need
the whole collection, a comparison with the previous revision, or more than
a schema can express. The contributor [integrity checks](integrity.md)
enforce them; they never become runtime or runner code.

Collection rules, for each snapshot:

- The snapshot has only the identities and schema files of this contract. A
  numbered identity, a missing or additional schema file, or a wrong `$id`
  rejects the whole snapshot.
- Every case validates against the case schema and the payload schema that the
  registry records for its `standard.ref`. The registry and each lifecycle log
  validate against their schemas.
- Each case file meets step 1 of the [definition digest](#definition-digest).
  Its members follow the order of this contract, and its `tags` and
  `related` are in ascending order, as are the `removed_keys` of each event.
- Contributor identities are distinct within `authors` and within
  `reviewers` when compared case-insensitively.
- Each case file's path matches its collection, domain, and ID.
- Case IDs are unique; each case's namespace is registered for its
  collection and permits its `standard`; its serial is at most the
  namespace's highest allocated serial.
- The format, rule set, and requests are registered; clauses and capabilities
  are registered for the request that names them; expected reasons are leaves
  among the `reasons` of that request.
- The input has every property that a request of the case guarantees.
- Assertion keys are unique within each case, and no two assertions have the
  same request and `requires`.
- No case has an assertion key that a `revise` event of that case lists in
  `removed_keys`.
- `related` IDs exist in the same collection and are not the case itself.
- Review independence holds. A `peer-reviewed` oracle has a reviewer who
  is not an author of the case, and a `peer-reviewed` event a reviewer who
  is not its actor. A `self-reviewed` oracle or event has no such
  reviewer.
- Every license in a case is eligible, and the case's license agrees with
  its REUSE metadata.
- The registry's reasons form a hierarchy as defined above. Standard refs,
  namespace IDs, reason IDs, capability IDs, and licenses are each unique
  in the registry, as are the rule sets of a format and the requests of a rule
  set. The `payload_schema` of a format has its name, and its `contract` is in
  the directory of that name.
- Each lifecycle log has contiguous `seq` values from 1, permitted
  transitions, bound digests, valid replacements, and a projection whose
  current digests equal the case files' digests.
- In the conformance log, `stable.after_seq` is at most the last `seq`, and
  no `correction` event has a greater `seq`.

History rules, comparing a proposed revision of the conformance collection
with its trusted base, such as the pull request base:

- No case file is removed, and no ID changes its subject.
- Every changed digest has a `revise` event appended in the same change,
  bound to the old and new digests. `correction` is permitted only before
  the phase boundary; `migration` needs a changed schema and meets the
  [conditions](#migrations) that can be compared.
- The `removed_keys` of each new `revise` event are exactly the keys of the
  base definition that the proposed definition no longer has.
- Existing events are unchanged, new events follow the last `seq`, and
  `stable` never changes once present.
- The change that adds `stable` appends no events, its `after_seq` equals
  the last `seq` of the base log (0 if the base log is empty), its
  `release` is 1.0.0 or higher, and no release tag of 1.0.0 or higher
  precedes it.
- New case IDs use exactly the next serials, and each namespace's
  `highest_serial` grows by the number of new cases. A closed namespace
  never changes.
- No registry entry is removed or repurposed. This includes every rule set and
  request of a format, and the lists of a request.
- Invalid cases do not change, except by a migration.

Example cases can be removed or rewritten. Their lifecycle log must still
satisfy the collection rules against the files in `examples/cases/`.

## Examples

These examples are informative. They use the reserved example namespace,
so they are never conformance cases. The first three cases, each with complete
`informative` metadata, and the lifecycle log are in the example collection
in [`examples/`](../examples/README.md), together with
`example.case.000004`, a [keyed lookup](../fixed/keyed-lookup.md#examples),
`example.case.000005` and `example.case.000006`, two
[strict encodings](../fixed/strict-encoding.md#examples),
`example.case.000007` and `example.case.000008`, a
[round trip](../fixed/round-trip.md#examples) in each direction,
`example.case.000009`, a
[valid-input lookup](../fixed/valid-input-lookup.md#examples),
`example.case.000010`, an
[all-occurrences lookup](../fixed/all-occurrences-lookup.md#examples) with both
requests, and `example.case.000011` and `example.case.000012`, a
[valid-input decode and encode](../fixed/valid-input-sequence.md#examples).

### Complete case

This case shows zero, empty, and repeated tags with independent tag and
length byte orders. The tag field is two octets in little-endian order, and
the length field two octets in big-endian order.

```json
{
  "schema": "urn:opentlv:corpus:schema:case",
  "id": "example.case.000001",
  "normative": {
    "standard": { "ref": "urn:opentlv:corpus:standard:fixed", "rules": "flat" },
    "configuration": {
      "tag": { "width": 2, "byte_order": "little-endian" },
      "length": { "width": 2, "byte_order": "big-endian" }
    },
    "input": { "octets": "0000000034120001aa34120002bbcc" },
    "assertions": [
      {
        "key": "decode",
        "request": { "operation": "decode", "strictness": "strict", "view": "sequence" },
        "clauses": ["sequence.layout", "element.tag", "element.length", "element.value", "representation.tag"],
        "expect": {
          "result": {
            "outcome": "accept",
            "elements": [
              { "tag": "0000", "value": "" },
              { "tag": "1234", "value": "aa" },
              { "tag": "1234", "value": "bbcc" }
            ]
          }
        }
      }
    ]
  },
  "informative": {
    "title": "Zero, empty, and repeated tags with independent byte orders",
    "description": "Three elements with a little-endian tag field and a big-endian length field. The first element has tag zero and an empty value; the next two repeat the same tag.",
    "tags": ["byte-order", "empty-value", "repeated-tag", "zero-tag"],
    "related": ["example.case.000002"],
    "oracle": {
      "kind": "specification",
      "rationale": "The input is exactly three complete elements under the configuration (sequence.layout). The tag fields 00 00 and 34 12 hold 0 and 0x1234 in little-endian order (element.tag), and the length fields 00 00, 00 01, and 00 02 hold 0, 1, and 2 in big-endian order (element.length, element.value). Tags are written most significant octet first at their full width (representation.tag).",
      "review": { "status": "peer-reviewed", "reviewers": ["example-reviewer"], "date": "2026-12-12" }
    },
    "provenance": { "origin": "authored", "authors": ["example-author"], "license": "MIT" }
  }
}
```

### Lossless 64-bit values

These cases show the definitions only, without `informative`. The first has
an eight-octet little-endian tag; the expected tag is a string, most
significant octet first. The second declares a length of 2^64 - 1 in an
eight-octet field, which exceeds the remaining input; no JSON number holds
it.

```json
{
  "schema": "urn:opentlv:corpus:schema:case",
  "id": "example.case.000002",
  "normative": {
    "standard": { "ref": "urn:opentlv:corpus:standard:fixed", "rules": "flat" },
    "configuration": {
      "tag": { "width": 8, "byte_order": "little-endian" },
      "length": { "width": 1, "byte_order": "big-endian" }
    },
    "input": { "octets": "080706050403020101ff" },
    "assertions": [
      {
        "key": "decode",
        "request": { "operation": "decode", "strictness": "strict", "view": "sequence" },
        "clauses": ["element.tag", "representation.tag"],
        "expect": {
          "result": { "outcome": "accept", "elements": [{ "tag": "0102030405060708", "value": "ff" }] }
        }
      }
    ]
  }
}
```

```json
{
  "schema": "urn:opentlv:corpus:schema:case",
  "id": "example.case.000003",
  "normative": {
    "standard": { "ref": "urn:opentlv:corpus:standard:fixed", "rules": "flat" },
    "configuration": {
      "tag": { "width": 1, "byte_order": "big-endian" },
      "length": { "width": 8, "byte_order": "big-endian" }
    },
    "input": { "octets": "10ffffffffffffffff00" },
    "assertions": [
      {
        "key": "decode",
        "request": { "operation": "decode", "strictness": "strict", "view": "sequence" },
        "clauses": ["element.length", "decode.reject"],
        "expect": { "result": { "outcome": "reject", "reason": "truncated.value" } }
      }
    ]
  }
}
```

### Several assertions and alternatives

A Fixed decode permits no alternatives and only the view `sequence`, so this
fragment is hypothetical: it is not valid against any registered format. It shows
only how the common members combine when a format defines a second view,
`first`, a capability, `view-first`, and an implementation-defined choice
between two results.

```json
{
  "assertions": [
    {
      "key": "decode",
      "request": { "operation": "decode", "strictness": "strict", "view": "sequence" },
      "clauses": ["decode.accept"],
      "expect": {
        "result": {
          "outcome": "accept",
          "elements": [{ "tag": "10", "value": "ab" }, { "tag": "10", "value": "cd" }]
        }
      }
    },
    {
      "key": "decode-first",
      "request": { "operation": "decode", "strictness": "strict", "view": "first" },
      "clauses": ["decode.first", "decode.first.trailing"],
      "requires": ["view-first"],
      "expect": {
        "one_of": [
          { "outcome": "accept", "elements": [{ "tag": "10", "value": "ab" }] },
          { "outcome": "reject", "reason": "trailing" }
        ],
        "basis": "implementation-defined"
      }
    }
  ]
}
```

The check IDs would be `<case-id>/decode` and `<case-id>/decode-first`. An
adapter that does not declare `view-first` gets a pass or fail for the first
check and not applicable for the second.

### Digest vectors

The canonical form of the [complete case](#complete-case) under step 3 of
the [digest](#definition-digest) is this single line:

```text
{"id":"example.case.000001","normative":{"assertions":[{"clauses":["sequence.layout","element.tag","element.length","element.value","representation.tag"],"expect":{"result":{"elements":[{"tag":"0000","value":""},{"tag":"1234","value":"aa"},{"tag":"1234","value":"bbcc"}],"outcome":"accept"}},"key":"decode","request":{"operation":"decode","strictness":"strict","view":"sequence"}}],"configuration":{"length":{"byte_order":"big-endian","width":2},"tag":{"byte_order":"little-endian","width":2}},"input":{"octets":"0000000034120001aa34120002bbcc"},"standard":{"ref":"urn:opentlv:corpus:standard:fixed","rules":"flat"}},"schema":"urn:opentlv:corpus:schema:case"}
```

| Document | Change from the complete case | Definition digest |
| --- | --- | --- |
| Complete case | None | `sha256:b409eb4522ccd9bf53000b27fbec8bac1802c963555dba9f3a3b7ca830be0163` |
| Informative edit | Another title and an added tag | `sha256:b409eb4522ccd9bf53000b27fbec8bac1802c963555dba9f3a3b7ca830be0163` |
| Reformatted | Top-level members in reverse order, no whitespace | `sha256:b409eb4522ccd9bf53000b27fbec8bac1802c963555dba9f3a3b7ca830be0163` |
| Clause removed | `representation.tag` removed from `clauses` | `sha256:608d7806040c07a4a9a94a3f1b9670b3fc49514e36f3e87e3212c75edb18bc45` |
| Subject changed | The last input octet and the last expected value octet changed from `cc` to `cd` | `sha256:e0536763368586c89e4a0a245b0f5e9d949607ab3ddfb3f80e1da33471d23aee` |
| `example.case.000002` | Not applicable | `sha256:a91ec2827b83c82722269503debb5dbe3afe7e9d10e69cb9682a8da15ea6a6b5` |
| `example.case.000003` | Not applicable | `sha256:38156e78f38fbfdc541acca650ca680ad3e242878f2de1977cccce5e9c5921d1` |
| `example.case.000004` | Not applicable | `sha256:981cfad253ae3ebdcdc6ea769820c537f5cd86109ba6bb2f11512bb5931a0c9d` |
| `example.case.000005` | Not applicable | `sha256:2de756dc9bff02dd4b7dbe75730ba6bed576350e640a8614f3e3c91953c71958` |
| `example.case.000006` | Not applicable | `sha256:e4a8e858094a70cba697afb3cdfd18042b06bef3e7a19ec805d2c061e0bd8028` |
| `example.case.000007` | Not applicable | `sha256:df6da49e838608f4e9c47785d587422e6c707d5e1fbf668b56180b96f2c37f22` |
| `example.case.000008` | Not applicable | `sha256:233946d202d56ae973a81bc7b07eca0100a63def69463e427a05e0125cc95928` |
| `example.case.000009` | Not applicable | `sha256:ffd61546125be694ef902d9517afec9dbe43d704aac09311c70ff25600f723e9` |
| `example.case.000010` | Not applicable | `sha256:4d1d250e340a697b6298b4e25c9cdb8c837173fd1c151ddb1e09ede531e47958` |
| `example.case.000011` | Not applicable | `sha256:e76ab3755db52a4266edcbb2060c1e239d278117939756e0d23f28df7c282d65` |
| `example.case.000012` | Not applicable | `sha256:e53b2d7a5610d67914d63fb7fcaed37660a4e4e75ceea976783f18d9a6905486` |

A document with a duplicate member name, a number such as `1.0`, `NaN`, or
9007199254740992 (2^53) has no digest: step 1 rejects it.

### Registry

This excerpt of `registry.json` shows one of the 14 registered requests of Fixed.
The omitted requests, reasons, and serials, and the entries of BER, have the same form.

```json
{
  "schema": "urn:opentlv:corpus:schema:registry",
  "standards": [
    {
      "ref": "urn:opentlv:corpus:standard:fixed",
      "title": "Fixed TLV",
      "contract": "fixed/README.md",
      "payload_schema": "urn:opentlv:corpus:schema:fixed",
      "rules": [
        {
          "id": "flat",
          "requests": [
            {
              "operation": "decode",
              "strictness": "strict",
              "view": "sequence",
              "clauses": [
                "configuration.tag", "configuration.length",
                "element.layout", "element.tag", "element.length", "element.value",
                "sequence.layout", "sequence.empty",
                "decode.subject", "decode.accept", "decode.reject",
                "representation.octets", "representation.tag", "representation.result"
              ],
              "reasons": ["truncated", "truncated.header", "truncated.header.tag", "truncated.header.length", "truncated.value"],
              "capabilities": []
            }
          ]
        }
      ]
    }
  ],
  "namespaces": [
    {
      "id": "fixed.flat",
      "collection": "conformance",
      "purpose": "Fixed TLV cases with the flat rule set",
      "standards": [{ "ref": "urn:opentlv:corpus:standard:fixed", "rules": "flat" }],
      "highest_serial": 1173,
      "status": "open"
    },
    {
      "id": "example.case",
      "collection": "example",
      "purpose": "Examples and fixtures. Never conformance data",
      "standards": [{ "ref": "urn:opentlv:corpus:standard:fixed", "rules": "flat" }],
      "highest_serial": 12,
      "status": "open"
    }
  ],
  "reasons": [
    { "id": "truncated", "description": "The input ends inside an element" },
    { "id": "truncated.header", "parent": "truncated", "description": "The input ends inside the tag or length field" },
    { "id": "truncated.header.tag", "parent": "truncated.header", "description": "The input ends inside the tag field" },
    { "id": "truncated.header.length", "parent": "truncated.header", "description": "The input ends inside the length field" },
    { "id": "truncated.value", "parent": "truncated", "description": "The input ends inside the value" }
  ],
  "capabilities": [],
  "licenses": [{ "id": "MIT" }]
}
```

### Lifecycle log

This example log records a correction of the complete case, from an earlier
definition without `representation.tag` in its clauses, the retirement of
`example.case.000003`, and the [migration](#migrations) of the complete case. The
log in `examples/lifecycle.json` has such a migration for each of the 12 example
cases.

```json
{
  "schema": "urn:opentlv:corpus:schema:lifecycle",
  "collection": "example",
  "events": [
    {
      "seq": 1,
      "event": "revise",
      "case": "example.case.000001",
      "digest": "sha256:3709db8a51e8ef7ebcc3a14be0bfb4845fe77ce71efcfb54b3dd63c2ed177f2d",
      "revised_digest": "sha256:d9b1d4f77ae609c1ceea8e298c9ebc2818bb70b788bd15b83cfb82269d33febe",
      "reason": "correction",
      "detail": "Cite representation.tag, which justifies the full-width form of the expected tags.",
      "actor": "example-author",
      "review": { "status": "peer-reviewed", "reviewers": ["example-reviewer"], "date": "2026-12-12" },
      "reference": "https://github.com/OpenTLV/opentlv-corpus/issues/6"
    },
    {
      "seq": 2,
      "event": "deprecate",
      "case": "example.case.000003",
      "digest": "sha256:18cb32c903251a2020432e4adecd12b8d856b8f7502fe78514b1ec678ef906fe",
      "reason": "retired",
      "detail": "Kept only to show a deprecated case.",
      "actor": "example-author",
      "review": { "status": "self-reviewed", "reviewers": ["example-author"], "date": "2026-12-12" }
    },
    {
      "seq": 3,
      "event": "revise",
      "case": "example.case.000001",
      "digest": "sha256:d9b1d4f77ae609c1ceea8e298c9ebc2818bb70b788bd15b83cfb82269d33febe",
      "revised_digest": "sha256:b409eb4522ccd9bf53000b27fbec8bac1802c963555dba9f3a3b7ca830be0163",
      "reason": "migration",
      "detail": "Representation-only transition to the release-scoped contract from parent cdae3e72d27352200f5e15d0036792328e6eb1a9.",
      "actor": "example-author",
      "review": { "status": "self-reviewed", "reviewers": ["example-author"], "date": "2026-12-29" },
      "reference": "https://github.com/OpenTLV/opentlv-corpus/issues/123"
    }
  ]
}
```

The projection of `examples/lifecycle.json`:

| Case | State | Current digest | Earlier digests |
| --- | --- | --- | --- |
| `example.case.000001` | `active` | `sha256:b409eb45...` | `sha256:d9b1d4f7...`, equivalent; `sha256:3709db8a...`, superseded by a correction |
| `example.case.000002` | `active` | `sha256:a91ec282...` | `sha256:0ee7d06e...`, equivalent |
| `example.case.000003` | `deprecated` | `sha256:38156e78...` | `sha256:18cb32c9...`, equivalent |
| `example.case.000004` | `active` | `sha256:981cfad2...` | `sha256:87d0a548...`, equivalent |
| `example.case.000005` | `active` | `sha256:2de756dc...` | `sha256:69e30dc7...`, equivalent |
| `example.case.000006` | `active` | `sha256:e4a8e858...` | `sha256:e8f1ffaf...`, equivalent |
| `example.case.000007` | `active` | `sha256:df6da49e...` | `sha256:3cdd22d3...`, equivalent |
| `example.case.000008` | `active` | `sha256:233946d2...` | `sha256:606a0547...`, equivalent |
| `example.case.000009` | `active` | `sha256:ffd61546...` | `sha256:44ac2e84...`, equivalent |
| `example.case.000010` | `active` | `sha256:4d1d250e...` | `sha256:8b124c0e...`, equivalent |
| `example.case.000011` | `active` | `sha256:e76ab375...` | `sha256:bf8e6f92...`, equivalent |
| `example.case.000012` | `active` | `sha256:e53b2d7a...` | `sha256:0bdff73a...`, equivalent |

A report of `example.case.000001/decode` at `sha256:3709db8a...` is
annotated as superseded by a correction. A report at `sha256:d9b1d4f7...` is
equivalent to the current definition, and one at `sha256:b409eb45...` is current.

## Decisions

These decisions were open in #6 and are selected by this contract:

| Decision | Selected | Not selected, and why |
| --- | --- | --- |
| Redundant assertions | No two assertions with the same request and `requires`; at most one assertion for each request of a Fixed case | Repeated identical checks, which would count the same behavior twice |
| Contributor identity | GitHub account logins | Names or email addresses, which cannot be compared reliably for review independence and expose personal data |
| Unit of compatibility | The Corpus release, with Semantic Versioning (#121) | Numbers for each schema and format, which made consumers track several versions and needed a new schema file for each operation |
| Schema files | One current file for each kind of document and format, `schemas/<name>.schema.json`, with the identity as `$id` (#121) | Old schemas kept beside the current ones; network-resolvable URLs, which would make consumers depend on a host |
| Compatibility of a change | Reviewed for each change against the contract, earlier documents, and consumer behavior | An automated check, which cannot judge meaning |
| Registered values | Validated against the registry, not enumerated in the case schema | Enumerations in the case schema, which would need a change for every new reason, capability, or request |
| Lists for each request | The registry lists the clauses, reasons, and capabilities of each request, and they never change (#121) | One list for each format, which would accept a decode that expects `unrepresentable.tag`; a global leaf test, which a new child reason would break for earlier cases |
| Payload schema selection | Through the registry's `payload_schema`; the case schema names no format | A case schema that references each format |
| Removed assertion keys | Listed in `removed_keys` of the `revise` event | Git history alone, which a comparison with the pull request base cannot see |
| Invalid documents | Unsupported and reported as a Corpus defect | Error, which the architecture reserves for failed execution |
| `revise` reasons | `correction` (0.x only) and `migration` (change of representation only) | One `revise` reason, which could not tell an equivalent definition from a corrected one in historical results |
| Phase boundary | `stable` in the conformance log, with the release and the last 0.x `seq`, added in a change without events | A date or a tag alone, which do not say which events precede the boundary |
| Namespaces | `fixed.flat` for Fixed conformance cases and `example.case` for examples | A namespace for each request, which would put taxonomy into IDs |
| Examples and history | The example log satisfies the collection rules only | History rules for examples, which the architecture allows to be rewritten |

## Limitations

- Review records are declared by contributors. The checks can verify that
  they are consistent, such as that a peer reviewer is not an author, but
  not that a review took place; pull request review on GitHub is the
  evidence.
- The integrity checks verify what the data records, not whether a
  correction keeps the subject and purpose of its case or whether the
  evidence establishes an expectation. Review decides both; see the
  [limitations of the checks](integrity.md#limitations).
- Only the 14 requests of the [Fixed TLV contracts](../fixed/README.md) and the ten requests
  of the [BER-TLV contract](../ber/README.md#identity-and-requests) exist.
  Typed values and lenient operations are not
  defined, and no case can request them.
- One migration event for each case makes the conformance log large. It is about
  0.8 MB, and the repository limits a file to 1 MiB, so another migration of all
  cases needs a decision about the log first.
- No schema or check compares the expectations of one case with each other or
  with its input, for example that every lookup view rejects an incomplete
  input, that an encode expects a rejection exactly when a field cannot
  hold its integer, or that a round trip expects its input. Review of the
  oracle decides that. For the `valid-input` requests, a check verifies that the
  input is complete, or that every tag and length fits, but not that the selected
  values, the elements, or the octets are correct.

[RFC 8785]: https://www.rfc-editor.org/rfc/rfc8785
