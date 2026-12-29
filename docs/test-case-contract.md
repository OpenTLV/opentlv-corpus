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

Version 1 of this contract, with the case schema identity
`urn:opentlv:corpus:schema:case:1`, is the approved implementation baseline
(#9), as the [contract approval](contract-approval.md) records. It changes
only under the [compatibility rules](#schema-compatibility). The JSON
Schemas in `schemas/` encode it, as
described in [what the schemas check](#what-the-schemas-check), and the
[integrity checks](integrity.md) enforce the rules that a schema cannot
express.

The [release-scoped contract](release-scoped-contract.md) (#121) defines the
model that will replace the numbered schema identities and editions. It is not in
effect yet. Until its [transition](release-scoped-contract.md#transition), this
contract applies unchanged.

## Case document

A case is one JSON document in its own file. Its top-level object has
exactly these four members, in this order:

| Member | Content |
| --- | --- |
| `schema` | The case schema identity, `urn:opentlv:corpus:schema:case:1` |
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
| `standard.ref` | The registered normative contract edition, for example `urn:opentlv:corpus:standard:fixed:1` |
| `standard.rules` | A rule set that the edition registers, for example `flat` |
| `configuration` | The format configuration, with the members the domain contract defines |
| `input` | The input, with the members the domain contract defines |
| `assertions` | One or more assertions about this subject |

A case has exactly one subject: one standard reference, one configuration,
and one input. A different configuration or input is a different case.

`standard.ref` has the form `urn:opentlv:corpus:standard:<domain>:<edition>`,
where `<domain>` is the domain name, a lowercase word, and `<edition>` a
positive integer without leading zeros. A rule set name, such as `flat`, has
the grammar of the `rules` part of a case ID.

### Assertions

Each element of `normative.assertions` is an object with these members, in
this order:

| Member | Required | Content |
| --- | --- | --- |
| `key` | Yes | The assertion key, unique within the case |
| `request` | Yes | `operation`, `strictness`, and `view`: what the implementation is asked to do |
| `clauses` | Yes | The clause IDs of the edition that the assertion exercises |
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
  edition registers. The Fixed edition 1 registers only `decode`, `strict`,
  `sequence`, edition 2 only `lookup`, `strict` with the view `first`,
  `last`, or `any`, edition 3 only `encode`, `strict`, `sequence`,
  edition 4 only `decode-encode` or `encode-decode` with `strict`,
  `sequence`, edition 5 only `lookup`, `valid-input` with the view
  `first`, `last`, or `any`, edition 6 only `lookup` with `strict` or
  `valid-input` and the view `all`, edition 7 only `decode`,
  `valid-input`, `sequence`, and edition 8 only `encode`, `valid-input`,
  `sequence`. See [operations](#operations).
- **Clauses.** `clauses` is a nonempty array of distinct clause IDs that the
  referenced edition defines, such as `element.tag`. They name the rules
  that justify the expectation. Their order carries no meaning. A clause ID
  has the grammar of a [reason ID](#registry).
- **Requires.** `requires` is a nonempty array of distinct capability IDs
  that the edition registers. When the assertion needs no capability, the
  member is omitted; an empty array is not permitted. Its order carries no
  meaning. The Fixed editions register no capabilities, so Fixed
  assertions omit it.
- **No redundant assertions.** No two assertions of a case have the same
  `request` and the same set of `requires`. Such assertions would be the
  same check twice. A case of Fixed edition 1, 3, 7, or 8 therefore has exactly one
  assertion, and an edition 2 or 5 case at most three, one for each view. A case
  of edition 4 also has exactly one, because its input belongs to one
  direction. An edition 6 case has at most two, one for each strictness.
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

The request alone says which operation a check exercises. An edition registers
each permitted combination of `operation`, `strictness`, and `view`, and
defines the members of `input` and of the accepted result that go with it:

| Edition | Request | Input | Accepted result |
| --- | --- | --- | --- |
| Fixed edition 1 | `decode`, `strict`, `sequence` | `octets` | `elements`: every element in input order |
| Fixed edition 2 | `lookup`, `strict`, and `first`, `last`, or `any` | `octets` and the queried `tag` | `selected`: the selected value, or nothing when the tag is absent |
| Fixed edition 3 | `encode`, `strict`, `sequence` | `elements`: the whole sequence in order | `octets`: the whole encoded sequence |
| Fixed edition 4 | `decode-encode`, `strict`, `sequence` | `octets` | `octets`: what the encode step produced from the decoded sequence |
| Fixed edition 4 | `encode-decode`, `strict`, `sequence` | `elements`: the whole sequence in order | `elements`: what the decode step produced from the encoded octets |
| Fixed edition 5 | `lookup`, `valid-input`, and `first`, `last`, or `any` | `octets`, guaranteed to be a complete sequence, and the queried `tag` | `selected`, as in edition 2 |
| Fixed edition 6 | `lookup`, `strict`, `all` | `octets` and the queried `tag` | `selected`: the value of every occurrence in wire order, or nothing when the tag is absent |
| Fixed edition 6 | `lookup`, `valid-input`, `all` | `octets`, guaranteed to be a complete sequence, and the queried `tag` | `selected`, as for `strict` |
| Fixed edition 7 | `decode`, `valid-input`, `sequence` | `octets`, guaranteed to be a complete sequence | `elements`, as in edition 1 |
| Fixed edition 8 | `encode`, `valid-input`, `sequence` | `elements`, in which every tag and value length is guaranteed to fit its field | `octets`, as in edition 3 |

- **No substitution.** A lookup is never a decode with a filter, and a result
  for one request is never a result for another. Decode, lookup, encode, and
  the round trips belong to different editions with different payload schemas,
  so no case can mix them, and a decode result is invalid as a lookup or
  encode expectation. The two round-trip directions share an edition, whose
  payload schema ties each request to the form of its input and result. The
  `strict` and the `valid-input` lookup have the same form of result, but are
  different requests, and neither replaces the other. The same holds for the
  `strict` and the `valid-input` request of a decode or an encode, which belong
  to different editions, and for the view `all` and the views that select one occurrence.
- **Operands.** An argument of an operation that is part of its subject, such
  as the queried tag, is a member of `input`, which the domain defines.
  `request` has the same three members for every domain.
- **Declared support.** A registered request is also the unit of support: an
  implementation supports a check only if its adapter declares the edition,
  the rule set, the request, and the configuration. An implementation that
  offers only one kind of lookup declares only that view, and the checks of
  the other views and of `decode` are unsupported. They are neither failed
  nor omitted.
- **Capabilities.** An edition registers a capability only for a property
  that the request does not state. `requires` then makes a check not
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
  reason is a leaf reason of the referenced edition: it is in the edition's
  `reasons`, and no other reason in that list has it as its parent. A
  reason registered for another edition never changes whether it is a leaf
  for this one. A rejection carries no partial result.

`one_of` is an array of at least two pairwise distinct results. It is
permitted only when the domain contract states that more than one result is
correct for the request, and `basis` names how the contract states it:

| `basis` | Meaning |
| --- | --- |
| `permitted-alternatives` | The cited clauses permit each listed result for this subject |
| `implementation-defined` | The cited clauses leave the choice among the listed results to the implementation |

The cited `clauses` must contain the clauses that permit the alternatives,
and `informative.oracle.rationale` must explain them. Fixed editions 1, 3, 4,
6, 7, and 8 define exactly one result for each input, so every Fixed decode, encode,
round-trip, or all-occurrences lookup assertion uses `result`. In editions 2 and 5, only a lookup with the view `any` uses `one_of`,
with `permitted-alternatives`, when the occurrences of the queried tag have
different values.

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

| Member | Fixed edition 1 representation |
| --- | --- |
| `normative.configuration` | `tag` and `length`, each with `width` (integer 1 through 8) and `byte_order` (`big-endian` or `little-endian`) |
| `normative.input` | `octets`: the whole input as an octet string |
| Accepted result | `outcome` `accept` and `elements`: an array of `{"tag": ..., "value": ...}` in input order |
| `tag` | Lowercase hexadecimal, most significant octet first, two digits per octet of the configured width, independent of the tag byte order |
| `value` | An octet string. No decoded length is stated |
| Rejected result | `outcome` `reject` and a registered `reason`, such as `truncated.value` |

Fixed edition 2 uses the same representation of `normative.configuration`,
octet strings, tags, and rejected results. Its
[keyed lookup contract](../fixed/keyed-lookup.md) defines these members
differently:

| Member | Fixed edition 2 representation |
| --- | --- |
| `normative.input` | `octets`, as in edition 1, and `tag`: the queried tag in the form of `tag` above |
| Accepted result | `outcome` `accept` and `selected`: an array with the selected value as an octet string, or an empty array when the queried tag is absent |

Fixed edition 3 uses the same representation of `normative.configuration` and
octet strings. Its [strict encoding contract](../fixed/strict-encoding.md)
defines these members differently:

| Member | Fixed edition 3 representation |
| --- | --- |
| `normative.input` | `elements`: the whole sequence, in the form of `elements` above, without lengths or wire octets |
| `tag` | As in edition 1 when the configured field can hold the tag; otherwise the fewest whole octets that hold it, which are more than the tag width |
| Accepted result | `outcome` `accept` and `octets`: the whole encoded sequence as an octet string |
| Rejected result | `outcome` `reject` and the reason `unrepresentable.tag` or `unrepresentable.length` |

Fixed edition 4 uses the same representation of `normative.configuration`,
octet strings, tags, and elements as edition 1. Its
[round-trip contract](../fixed/round-trip.md) defines these members for each
direction:

| Member | `decode-encode` | `encode-decode` |
| --- | --- | --- |
| `normative.input` | `octets`: the whole input as an octet string | `elements`: the whole sequence, in the form of `elements` above |
| Accepted result | `outcome` `accept` and `octets` | `outcome` `accept` and `elements` |
| Rejected result | Never expected. An observed rejection has the reason `round-trip.first-step` or `round-trip.second-step` | The same |

Fixed edition 5 uses the same representation of `normative.configuration`,
`normative.input`, and the accepted result as edition 2. Its
[valid-input lookup contract](../fixed/valid-input-lookup.md) guarantees that
`octets` is a complete sequence, so a rejection is never expected, and the
edition registers no reasons.

Fixed edition 6 uses the same representation of `normative.configuration` and
`normative.input` as edition 2. Its
[all-occurrences lookup contract](../fixed/all-occurrences-lookup.md) defines
these members differently:

| Member | `strict` | `valid-input` |
| --- | --- | --- |
| `normative.input.octets` | The whole input, complete or not | The whole input, guaranteed to be a complete sequence |
| Accepted result | `outcome` `accept` and `selected`: an array with the value of every occurrence of the queried tag, in wire order and with repeated and empty values, or an empty array when the tag is absent | The same |
| Rejected result | As in edition 1 | Never expected |

Fixed edition 7 uses the same representation of `normative.configuration`,
`normative.input`, and the accepted result as edition 1. Its
[valid-input sequence contract](../fixed/valid-input-sequence.md#decode)
guarantees that `octets` is a complete sequence, so a rejection is never
expected, and the edition registers no reasons.

Fixed edition 8 uses the same representation of `normative.configuration`,
`normative.input`, and the accepted result as edition 3. The same contract
[guarantees](../fixed/valid-input-sequence.md#encode) that every tag and value
length fits its field. Every tag therefore has two digits for each octet of the
tag width, a rejection is never expected, and the edition registers no reasons.

## Consumer behavior

A consumer follows the [consumer contract](architecture.md#consumer-contract)
of the architecture. It decides the following situations without any
domain-specific logic, and none of them yields a pass:

| Situation | Consumer result |
| --- | --- |
| The `schema` identity is not one the consumer supports | Every check of the case is unsupported; the case is not executed |
| The document is invalid against its schema, the registry, or the collection rules | Every check of the case is unsupported and reported as a Corpus defect; the case is not executed |
| `standard.ref` or `standard.rules` is not registered, or the adapter does not support it | Unsupported |
| The adapter does not support the configuration or the request | Unsupported |
| The adapter does not declare a capability that the assertion `requires` | Not applicable |
| The adapter reports that the input exceeds an implementation limit, or that it cannot perform the request | Unsupported |
| The implementation crashes, times out, or returns a malformed response | Error |

- **Strict reading.** A consumer validates each document against the case
  schema that its `schema` identity names, the payload schema that the
  registry records for its edition, and the registry before it uses any
  member. It never guesses the meaning of an unknown identity,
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

Every schema has a versioned identity of the form
`urn:opentlv:corpus:schema:<name>:<version>`, where `<name>` is a lowercase
word and `<version>` a positive integer without leading zeros. The schema is
the file `schemas/<name>-<version>.schema.json`, and its `$id` is the
identity:

| Identity | File | Validates |
| --- | --- | --- |
| `urn:opentlv:corpus:schema:case:1` | `schemas/case-1.schema.json` | The common envelope and members of every case, with no reference to any domain |
| `urn:opentlv:corpus:schema:fixed:1` | `schemas/fixed-1.schema.json` | The domain members of Fixed edition 1 cases: configuration, input, requests, and results |
| `urn:opentlv:corpus:schema:fixed:2` | `schemas/fixed-2.schema.json` | The domain members of Fixed edition 2 cases: configuration, input with the queried tag, requests, and results |
| `urn:opentlv:corpus:schema:fixed:3` | `schemas/fixed-3.schema.json` | The domain members of Fixed edition 3 cases: configuration, input sequence, request, and results |
| `urn:opentlv:corpus:schema:fixed:4` | `schemas/fixed-4.schema.json` | The domain members of Fixed edition 4 cases: configuration, and the input, request, and result of each direction |
| `urn:opentlv:corpus:schema:fixed:5` | `schemas/fixed-5.schema.json` | The domain members of Fixed edition 5 cases: configuration, input with the queried tag, requests, and results |
| `urn:opentlv:corpus:schema:fixed:6` | `schemas/fixed-6.schema.json` | The domain members of Fixed edition 6 cases: configuration, input with the queried tag, requests, and results |
| `urn:opentlv:corpus:schema:fixed:7` | `schemas/fixed-7.schema.json` | The domain members of Fixed edition 7 cases: configuration, input, request, and results |
| `urn:opentlv:corpus:schema:fixed:8` | `schemas/fixed-8.schema.json` | The domain members of Fixed edition 8 cases: configuration, input sequence, request, and results |
| `urn:opentlv:corpus:schema:registry:1` | `schemas/registry-1.schema.json` | `registry.json` |
| `urn:opentlv:corpus:schema:lifecycle:1` | `schemas/lifecycle-1.schema.json` | `lifecycle.json` and `examples/lifecycle.json` |

A case is validated against two schemas:

- **Case schema.** The schema that `schema` names validates the envelope
  and the common members. It requires `configuration` and `input` to be
  objects and an accepted result to have `outcome`, and leaves their
  domain members to the payload schema. It names no domain or edition.
- **Payload schema.** The schema that the registry records as the
  `payload_schema` of the case's `standard.ref` validates `configuration`,
  `input`, each `request`, and each expected result, and closes them: it
  permits no member that the domain contract does not define.

A case is valid only if it is valid against both. Adding a domain or an
edition therefore adds a payload schema and a registry entry. It changes
neither the case schema nor the documents it accepts, so it needs no new
case schema version. A compatible correction of a payload schema keeps its
identity. The identity carries the edition number, so an incompatible
change needs a new edition, as the domain contract defines.

A domain's payload schema has the domain's name and edition number, so
`urn:opentlv:corpus:standard:fixed:1` uses `fixed-1.schema.json`. The names
`case`, `registry`, and `lifecycle` are therefore never domain names.
Consumers resolve schema identities to these files in the same Corpus
release and never fetch a schema over the network. The URNs are names, not
locations.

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
| Fixed edition 1 payload | `standard` of Fixed edition 1 with the rule set `flat`; the closed configuration with widths 1 through 8 and both byte orders; canonical lowercase octet strings; the single request `decode`, `strict`, `sequence`; one assertion, without `requires` and without `one_of`; the closed accepted result, with each tag exactly two digits per octet of the configured tag width; and a rejected result with a leaf reason of edition 1 |
| Fixed edition 2 payload | `standard` of Fixed edition 2 with the rule set `flat`; the configuration and octet strings as in edition 1; the queried tag, exactly two digits per octet of the configured tag width; only `lookup`, `strict` with `first`, `last`, or `any`; at most three assertions, without `requires`; the closed accepted result with at most one selected value; a rejected result with a leaf reason; and `one_of` only for `any`, with the basis `permitted-alternatives` and only results that select a value |
| Fixed edition 3 payload | `standard` of Fixed edition 3 with the rule set `flat`; the configuration and octet strings as in edition 1; the closed input sequence, with each tag either exactly two digits per octet of the configured tag width, or longer without a leading `00` octet; the single request `encode`, `strict`, `sequence`; one assertion, without `requires` and without `one_of`; the closed accepted result with `octets`; and a rejected result with a leaf reason of edition 3 |
| Fixed edition 4 payload | `standard` of Fixed edition 4 with the rule set `flat`; the configuration and octet strings as in edition 1; one assertion, without `requires` and without `one_of`; the closed input with either `octets`, which permits only `decode-encode` with a result of `octets`, or `elements`, which permits only `encode-decode` with a result of `elements`; in the input and the result, each tag exactly two digits per octet of the configured tag width, and each value short enough for a length field of one or two octets; and no expected rejection |
| Fixed edition 5 payload | `standard` of Fixed edition 5 with the rule set `flat`; the configuration, octet strings, queried tag, number of assertions, accepted result, and `one_of` as in edition 2; only `lookup`, `valid-input` with `first`, `last`, or `any`; and no expected rejection. It cannot decide whether the input is a complete sequence, which the [integrity check](integrity.md#collection-rules) does |
| Fixed edition 6 payload | `standard` of Fixed edition 6 with the rule set `flat`; the configuration, octet strings, and queried tag as in edition 2; only `lookup`, `strict` or `valid-input`, `all`; at most two assertions, without `requires` and without `one_of`; the closed accepted result with any number of selected values; and a rejected result with a leaf reason, only for `strict`. It cannot decide whether the input of a `valid-input` request is a complete sequence, which the integrity check does |
| Fixed edition 7 payload | `standard` of Fixed edition 7 with the rule set `flat`; the configuration, octet strings, and elements as in edition 1; the single request `decode`, `valid-input`, `sequence`; one assertion, without `requires` and without `one_of`; the closed accepted result; and no expected rejection. It cannot decide whether the input is a complete sequence, which the integrity check does |
| Fixed edition 8 payload | `standard` of Fixed edition 8 with the rule set `flat`; the configuration and octet strings as in edition 1; the closed input sequence, with each tag exactly two digits per octet of the configured tag width, and each value short enough for a length field of one or two octets; the single request `encode`, `valid-input`, `sequence`; one assertion, without `requires` and without `one_of`; the closed accepted result with `octets`; and no expected rejection. The integrity check decides at every width whether each tag and value length fits |
| Registry | Every member and entry of the [registry](#registry); payload schema identities, which never use the names `case`, `registry`, or `lifecycle`; contract paths of the form `<domain>/README.md`; namespace IDs; highest serials from 0 through 999999 |
| Lifecycle | The members of the log and of each event; the reasons that each event permits, and when a `replacement` is required or not permitted; `revised_digest` exactly for `revise`; `removed_keys` only for a `correction`; `stable` only in the conformance log, with a release of 1.0.0 or higher without a pre-release |

The payload schema applies to the whole case document, so that it can relate
the configuration to the expected results, and leaves every member that the
case schema defines to it. Each Fixed payload schema checks the standard
itself, so it never accepts a case of another edition.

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
| `revise` | `active` or `deprecated` | Unchanged | Records a new definition digest |

An invalid case is never reinstated or revised. Its correction is a new
case.

### Lifecycle log

A lifecycle log is a JSON document with these members:

| Member | Content |
| --- | --- |
| `schema` | `urn:opentlv:corpus:schema:lifecycle:1` |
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
| `revise` | `migration`: a representation-only change to a new schema version, in any phase | Not permitted |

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

A representation-only migration moves a case to a new case schema version
without changing its meaning: the same standard, configuration, input,
requests, clauses, capabilities, and expectations, in the new
representation. It is permitted in every phase, for active and deprecated
cases, and is recorded with a `revise` event with the reason `migration`,
the digests before and after, and its review. A migration always changes
`schema`; a change that keeps `schema` is not a migration. Invalid cases are
never migrated.

## Versioning

These identities and versions are independent of each other:

| Identity or version | Identifies | Changes when |
| --- | --- | --- |
| Corpus release | An immutable snapshot of the whole repository: schema files, cases, registry, lifecycle logs, and documentation | A release is published |
| Schema identity | The format and meaning of one kind of document, such as `urn:opentlv:corpus:schema:case:1`, not a file revision | An incompatible change, as defined in [schema compatibility](#schema-compatibility) |
| Domain edition | A normative contract, such as `urn:opentlv:corpus:standard:fixed:1` | Its normative semantics change, as in [Fixed TLV editions](../fixed/README.md#identity-and-editions) |
| Case and check identity, definition digest | One subject and its assertions, and its exact definition | As [identity](#identity), the [digest](#definition-digest), and the [revision rules](#revision-and-phases) define |
| Consumer and protocol versions | Probe, its adapter protocol, and other consumers | Defined by those projects, not by the Corpus |

None of them implies another. A new schema identity or edition needs no
particular release version, a release need not change any schema, and the
[phase boundary](#phase-boundary) changes neither schemas nor editions.

### Releases

A Corpus release is the signed Git release tag of a commit on `main`. The
tag covers everything in that commit, and it is never moved, deleted, or
rewritten. Release versions follow Semantic Versioning, with the 0.x policy
that the release process defines. The release process, its tag enforcement,
and its publication are defined separately.

### Schema compatibility

A schema identity names a data format and its meaning, not the bytes of a
file. A change to a schema file keeps the identity when it is compatible,
judged against the contract, the documents that were valid before, and
consumer behavior:

- **Contract.** It changes no rule of the contract, or it makes the schema
  enforce a rule that the contract already states.
- **Earlier documents.** Every document that the contract permits and that
  the earlier file accepted is still accepted, with the same meaning. Every
  case, registry, and log in the collection stays valid.
- **Consumers.** Every existing consumer that supports the identity keeps
  working: it accepts every document that the new file accepts, and reaches
  the same applicability, execution, and verdict for every document that
  both files accept. Being optional does not make a member compatible.
  Every object is closed, so a strict consumer rejects a member it does not
  know.

Every other change to which documents are valid or what they mean needs a
new schema identity, with a new file. A change to the normative semantics of
a domain needs a new domain edition, which brings its own payload schema.

| Change | Classification | Consequence |
| --- | --- | --- |
| Formatting, or a clarified `title` or `description` of a schema | Compatible | Same identity; no digest or case ID changes |
| Rejecting documents that the contract already forbids, such as an ID that ends in an LF | Compatible, if every document in the collection stays valid | Same identity |
| Accepting documents that the contract permits but the file wrongly rejected | Compatible, if existing consumers accept them, as the contract requires | Same identity |
| A new member, even an optional `informative` one | Compatible only if every existing consumer accepts it. Strict consumers reject unknown members of closed objects, so it is normally incompatible | Normally a new schema identity |
| A new required member, a renamed member, a new value format, or a new meaning of an existing value | Incompatible | New schema identity; cases move to it by [migration](#migrations) |
| A different expected result, rule, request, or reason of a domain | Incompatible | New domain edition |
| A new edition, namespace, reason, capability, or license | No schema change | Registry addition |

- **Digests.** The definition digest covers the `schema` identity, not the
  schema file. A compatible change to a schema file therefore changes no
  digest and no case ID. A case that moves to a new schema identity gets a
  new digest, recorded as a `migration`.
- **Retention.** A schema version that a case, the registry, or a log in
  the collection uses, or that a published release uses, stays in
  `schemas/`. An identity is never reused for another format or meaning.
- **Review.** No check decides compatibility. A pull request that changes a
  schema file classifies the change and justifies the classification, and
  its changelog entry names the schema identity. The schema hooks and the
  collection rules validate every document against the changed file, and
  the history rules keep protecting cases, the registry, and the logs.
- **Baseline.** Version 1 is the approved implementation baseline for Probe
  and TestLab (#9). Until the first release, integration evidence can refine
  it in place. Each refinement is classified by these rules; no tool
  increments a version automatically.
- **Supported identities.** A consumer supports an explicit set of schema
  identities and treats every other identity as unsupported.
- **Registry additions are additive.** New editions, namespaces, reasons,
  capabilities, and licenses are validated against the registry, not
  enumerated in the case schema, so adding them needs no new case schema
  version. A new edition brings its own payload schema, selected through
  the registry.
- **New semantics are explicit.** A new kind of request, result, or member
  needs a new domain edition or a new case schema version. It never changes
  the meaning of a published definition.
- **Releases do not decide compatibility.** Whether a consumer can use a
  case depends on its schema identity and edition, not on the release
  version.

## Registry

`registry.json` is the single shared registry. It records the identities
that cases refer to and their meanings, and nothing executable: no suites,
campaigns, runner settings, or adapter configuration.

| Member | Entries |
| --- | --- |
| `schema` | `urn:opentlv:corpus:schema:registry:1` |
| `standards` | Each edition: `ref`, `title`, `contract` (the repository path of its normative contract), `payload_schema` (the identity of its payload schema), `rules`, `requests`, `clauses`, `reasons`, and `capabilities` |
| `namespaces` | Each namespace: `id`, `collection`, `purpose`, `standards` (the permitted `ref` and `rules` pairs), `highest_serial`, and `status` (`open` or `closed`) |
| `reasons` | Each rejection reason: `id`, `parent` (omitted for a root), and `description` |
| `capabilities` | Each capability: `id` and `description` |
| `licenses` | Each SPDX license identifier eligible for redistribution in the Corpus: `id` |

- **Reasons.** A reason ID is one or more dot-separated segments with the
  grammar of an assertion key. A reason with a parent has the parent's ID
  followed by one more segment, and the parent is registered. An edition's
  `reasons` include every ancestor of the reasons it lists.
- **Capabilities.** A capability ID has the grammar of an assertion key.
  An edition lists the capabilities its assertions may require.
- **Licenses.** A license is eligible only if it permits redistribution and
  is compatible with the repository license, as described in
  [licensing metadata](licensing.md#third-party-material).
- **Edition entries.** `requests` lists the permitted request combinations
  and `clauses` the clause IDs, so that both can be validated without
  reading the contract text. An edition's `payload_schema`, `rules`,
  `requests`, `clauses`, `reasons`, and `capabilities` are fixed by the
  edition and never change once it is registered. A later edition can
  register a child of an existing reason, for example
  `truncated.value.payload`, without affecting the earlier edition, whose
  leaves stay leaves. A new reason or capability for an existing edition
  needs a new edition.
- **Permanence.** No entry is ever removed. An entry's identity and meaning
  never change: its ID, `parent`, `contract`, an edition's fixed lists
  above, a namespace's `collection` and `purpose`, and the meaning of a
  reason or capability. Titles and descriptions may be clarified without
  changing the meaning. Lists that can grow, such as a namespace's
  `standards`, only grow.

## Integrity rules

The JSON Schemas validate single documents, as described in
[what the schemas check](#what-the-schemas-check). The following rules need
the whole collection, a comparison with the previous revision, or more than
a schema can express. The contributor [integrity checks](integrity.md)
enforce them; they never become runtime or runner code.

Collection rules, for each snapshot:

- Every case validates against the case schema that its `schema` identity
  names and the payload schema that the registry records for its
  `standard.ref`. The registry and each lifecycle log validate against the
  schemas their `schema` identities name.
- Each case file meets step 1 of the [definition digest](#definition-digest).
  Its members follow the order of this contract, and its `tags` and
  `related` are in ascending order, as are the `removed_keys` of each event.
- Contributor identities are distinct within `authors` and within
  `reviewers` when compared case-insensitively.
- Each case file's path matches its collection, domain, and ID.
- Case IDs are unique; each case's namespace is registered for its
  collection and permits its `standard`; its serial is at most the
  namespace's highest allocated serial.
- `standard`, requests, clauses, capabilities, and reasons are registered
  for the referenced edition; expected reasons are leaves among that
  edition's `reasons`.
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
  in the registry. An edition's `payload_schema` has the domain name and
  edition number of its `ref`, and its `contract` is in that domain's
  directory.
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
  the phase boundary; `migration` changes `schema` and removes no
  assertion.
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
- No registry entry is removed or repurposed, and no edition's
  `payload_schema`, `rules`, `requests`, `clauses`, `reasons`, or
  `capabilities` change.
- Invalid cases do not change.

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
  "schema": "urn:opentlv:corpus:schema:case:1",
  "id": "example.case.000001",
  "normative": {
    "standard": { "ref": "urn:opentlv:corpus:standard:fixed:1", "rules": "flat" },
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
  "schema": "urn:opentlv:corpus:schema:case:1",
  "id": "example.case.000002",
  "normative": {
    "standard": { "ref": "urn:opentlv:corpus:standard:fixed:1", "rules": "flat" },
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
  "schema": "urn:opentlv:corpus:schema:case:1",
  "id": "example.case.000003",
  "normative": {
    "standard": { "ref": "urn:opentlv:corpus:standard:fixed:1", "rules": "flat" },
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

Fixed edition 1 permits one request and no alternatives, so this fragment
is hypothetical: it is not valid against any registered edition. It shows
only how the common members combine when an edition defines a second view,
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
{"id":"example.case.000001","normative":{"assertions":[{"clauses":["sequence.layout","element.tag","element.length","element.value","representation.tag"],"expect":{"result":{"elements":[{"tag":"0000","value":""},{"tag":"1234","value":"aa"},{"tag":"1234","value":"bbcc"}],"outcome":"accept"}},"key":"decode","request":{"operation":"decode","strictness":"strict","view":"sequence"}}],"configuration":{"length":{"byte_order":"big-endian","width":2},"tag":{"byte_order":"little-endian","width":2}},"input":{"octets":"0000000034120001aa34120002bbcc"},"standard":{"ref":"urn:opentlv:corpus:standard:fixed:1","rules":"flat"}},"schema":"urn:opentlv:corpus:schema:case:1"}
```

| Document | Change from the complete case | Definition digest |
| --- | --- | --- |
| Complete case | None | `sha256:d9b1d4f77ae609c1ceea8e298c9ebc2818bb70b788bd15b83cfb82269d33febe` |
| Informative edit | Another title and an added tag | `sha256:d9b1d4f77ae609c1ceea8e298c9ebc2818bb70b788bd15b83cfb82269d33febe` |
| Reformatted | Top-level members in reverse order, no whitespace | `sha256:d9b1d4f77ae609c1ceea8e298c9ebc2818bb70b788bd15b83cfb82269d33febe` |
| Clause removed | `representation.tag` removed from `clauses` | `sha256:3709db8a51e8ef7ebcc3a14be0bfb4845fe77ce71efcfb54b3dd63c2ed177f2d` |
| Subject changed | The last input octet and the last expected value octet changed from `cc` to `cd` | `sha256:e2b7955c2fc270d74d2657d4541657ad37228cfb0b76532d39ad35a355d8d4e9` |
| `example.case.000002` | Not applicable | `sha256:0ee7d06e6e6200492a9756e47f6d579c07c595036a3d5eb3f55a48f68960138b` |
| `example.case.000003` | Not applicable | `sha256:18cb32c903251a2020432e4adecd12b8d856b8f7502fe78514b1ec678ef906fe` |
| `example.case.000004` | Not applicable | `sha256:87d0a5486a777ee3f23b5f30af57fdbd5416be3e84bf8190fc433ec380d62b67` |
| `example.case.000005` | Not applicable | `sha256:69e30dc7905ec1d006ecc158106c521e376feca7e440a3ce19bdd2190c5efbe6` |
| `example.case.000006` | Not applicable | `sha256:e8f1ffaf1323fff5638ee3fc9bd863ad2e4c21743dabcf9f2f26ba8749f9f565` |
| `example.case.000007` | Not applicable | `sha256:3cdd22d3415856194fd376e4225109458cb11f6eb98c8adcf5a5b05ebc10e683` |
| `example.case.000008` | Not applicable | `sha256:606a0547c4cb0d2b213a748a77fa9d09c95e31f697364e3923899a7654a53ee7` |
| `example.case.000009` | Not applicable | `sha256:44ac2e84ff7690cb9e4aac75b6b11bb4967593a19c6789803b592f4862f4598f` |
| `example.case.000010` | Not applicable | `sha256:8b124c0e0a23cbe8667b5d9cc73d1515221728c1aeff4fab4cb82d3f0177690f` |
| `example.case.000011` | Not applicable | `sha256:bf8e6f9259fe68a14ce940c7a391e01271a57e10a07cc7d1fddb66169325e755` |
| `example.case.000012` | Not applicable | `sha256:0bdff73a3b232748c31b4ab53aade7a219ea71a7e6bf1a91939b6d33306b27e6` |

A document with a duplicate member name, a number such as `1.0`, `NaN`, or
9007199254740992 (2^53) has no digest: step 1 rejects it.

### Registry

`registry.json` started with these entries. The example namespace's highest
allocated serial counts the three examples above. Later changes only added to
it: Fixed editions 2 to 8, their permissions in both namespaces, the
`unrepresentable` reasons of edition 3, the `round-trip` reasons of edition 4,
and new serials.

```json
{
  "schema": "urn:opentlv:corpus:schema:registry:1",
  "standards": [
    {
      "ref": "urn:opentlv:corpus:standard:fixed:1",
      "title": "Fixed TLV, edition 1",
      "contract": "fixed/README.md",
      "payload_schema": "urn:opentlv:corpus:schema:fixed:1",
      "rules": ["flat"],
      "requests": [{ "operation": "decode", "strictness": "strict", "view": "sequence" }],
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
  ],
  "namespaces": [
    {
      "id": "fixed.flat",
      "collection": "conformance",
      "purpose": "Fixed TLV cases with the flat rule set",
      "standards": [{ "ref": "urn:opentlv:corpus:standard:fixed:1", "rules": "flat" }],
      "highest_serial": 0,
      "status": "open"
    },
    {
      "id": "example.case",
      "collection": "example",
      "purpose": "Examples and fixtures. Never conformance data",
      "standards": [{ "ref": "urn:opentlv:corpus:standard:fixed:1", "rules": "flat" }],
      "highest_serial": 3,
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
definition without `representation.tag` in its clauses (the "clause
removed" digest above), and the retirement of `example.case.000003`.

```json
{
  "schema": "urn:opentlv:corpus:schema:lifecycle:1",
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
    }
  ]
}
```

The projection of this log:

| Case | State | Current digest | Earlier digests |
| --- | --- | --- | --- |
| `example.case.000001` | `active` | `sha256:d9b1d4f7...` | `sha256:3709db8a...`, superseded by a correction |
| `example.case.000002` | `active` | `sha256:0ee7d06e...` | None |
| `example.case.000003` | `deprecated` | `sha256:18cb32c9...` | None |
| `example.case.000004` | `active` | `sha256:87d0a548...` | None |
| `example.case.000005` | `active` | `sha256:69e30dc7...` | None |
| `example.case.000006` | `active` | `sha256:e8f1ffaf...` | None |
| `example.case.000007` | `active` | `sha256:3cdd22d3...` | None |
| `example.case.000008` | `active` | `sha256:606a0547...` | None |
| `example.case.000009` | `active` | `sha256:44ac2e84...` | None |
| `example.case.000010` | `active` | `sha256:8b124c0e...` | None |
| `example.case.000011` | `active` | `sha256:bf8e6f92...` | None |
| `example.case.000012` | `active` | `sha256:0bdff73a...` | None |

A report of `example.case.000001/decode` at `sha256:3709db8a...` is
annotated as superseded by a correction; a report at `sha256:d9b1d4f7...`
is current.

## Decisions

These decisions were open in #6 and are selected by this contract:

| Decision | Selected | Not selected, and why |
| --- | --- | --- |
| Redundant assertions | No two assertions with the same request and `requires`; one assertion per Fixed edition 1 case | Repeated identical checks, which would count the same behavior twice |
| Contributor identity | GitHub account logins | Names or email addresses, which cannot be compared reliably for review independence and expose personal data |
| Schema version form | One integer per identity; a compatible correction or extension keeps the identity, and every incompatible change gets a new one (#9) | Minor versions for additive members, which strict producers and closed objects cannot express safely |
| Schema compatibility | Reviewed for each change against the contract, earlier documents, and consumer behavior (#9) | A byte-for-byte freeze of schema files, which turns editorial and compatible validation fixes into new identities and migrations; an automated compatibility check, which cannot judge meaning |
| Registered values | Validated against the registry, not enumerated in schemas | Enumerations in schemas, which would need a new schema version for every new reason, capability, or edition |
| Edition entries | The registry lists each edition's requests and clause IDs, and an edition's lists never change | Clause IDs only in the contract text, which checks cannot read; a global leaf test, which a new child reason would break for earlier cases |
| Payload schema selection | Through the registry's `payload_schema`; the case schema names no domain | A case schema that references each domain, which would need a new case schema version for every domain or edition |
| Removed assertion keys | Listed in `removed_keys` of the `revise` event | Git history alone, which a comparison with the pull request base cannot see |
| Invalid documents | Unsupported and reported as a Corpus defect | Error, which the architecture reserves for failed execution |
| `revise` reasons | `correction` (0.x only) and `migration` (schema change only) | One `revise` reason, which could not tell an equivalent definition from a corrected one in historical results |
| Phase boundary | `stable` in the conformance log, with the release and the last 0.x `seq`, added in a change without events | A date or a tag alone, which do not say which events precede the boundary |
| Namespaces | `fixed.flat` for Fixed conformance cases and `example.case` for examples | A namespace per edition, which would put taxonomy into IDs |
| Schema files | `schemas/<name>-<version>.schema.json` with the identity as `$id` | Network-resolvable URLs, which would make consumers depend on a host |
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
- The release process defines the release version policy.
- Only the strict decode of Fixed edition 1, the strict
  [keyed lookup](../fixed/keyed-lookup.md) of Fixed edition 2, the
  [strict encoding](../fixed/strict-encoding.md) of Fixed edition 3, the
  [round trips](../fixed/round-trip.md) of Fixed edition 4, the
  [lookup on guaranteed valid input](../fixed/valid-input-lookup.md) of Fixed
  edition 5, the
  [lookup of all occurrences](../fixed/all-occurrences-lookup.md) of Fixed
  edition 6, and the
  [decode and encode on guaranteed valid input](../fixed/valid-input-sequence.md)
  of Fixed editions 7 and 8 exist. Typed values and lenient operations are not
  defined, and no case can request them.
- No schema or check compares the expectations of one case with each other or
  with its input, for example that every lookup view rejects an incomplete
  input, that an encode expects a rejection exactly when a field cannot
  hold its integer, or that a round trip expects its input. Review of the
  oracle decides that. For the `valid-input` requests of editions 5, 6, and
  7, a check verifies that the input is complete, and for edition 8 that every
  tag and length fits, but not that the selected values, the elements, or the
  octets are correct.

[RFC 8785]: https://www.rfc-editor.org/rfc/rfc8785
