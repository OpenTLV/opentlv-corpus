<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Release-scoped contract

This document defines how the Corpus stops numbering its schemas and formats. A
Corpus release becomes the only unit of compatibility, each kind of document and
each format has one current schema, and a check is identified by what it asks.

**Status.** Defined (#121) and in effect (#122, #123). One change moved the schemas,
the tools, and all data together. That change is called the *transition* below. The
[universal test case contract](test-case-contract.md) contains the resulting rules.
This document keeps the reasons, the examples, and the definition of the transition.
The [migration guide](migration-0.3.0.md) describes the steps for consumers.

The model has no aliases, no second loader, and no other version counter. A
snapshot has either the old layout or the new one.

## What changes

| Topic | Until the transition | After it |
| --- | --- | --- |
| Unit of compatibility | Each schema identity and each edition | The [release](#releases-and-compatibility) |
| Schema files | `schemas/<name>-<version>.schema.json`, kept as long as they are used | `schemas/<name>.schema.json`, one current file for each name |
| Fixed payload schemas | Eight, one for each edition | One, `schemas/fixed.schema.json` |
| Format reference | `urn:opentlv:corpus:standard:fixed:<edition>` | `urn:opentlv:corpus:standard:fixed` |
| Meaning of a check | The edition and the request | The format, the rule set, and the request |
| Permitted clauses and reasons | Listed for each edition | Listed for each request |
| Definition digests | Cover the numbered identities | Computed in the same way, over identities without numbers |

These stay the same: case IDs, assertion keys, check IDs, configurations, inputs,
requests, clauses, expected results, informative metadata, lifecycle states, and
every published tag.

## Identities

| Identity | File | Validates |
| --- | --- | --- |
| `urn:opentlv:corpus:schema:case` | `schemas/case.schema.json` | The common members of every case |
| `urn:opentlv:corpus:schema:registry` | `schemas/registry.schema.json` | `registry.json` |
| `urn:opentlv:corpus:schema:lifecycle` | `schemas/lifecycle.schema.json` | Both lifecycle logs |
| `urn:opentlv:corpus:schema:<format>` | `schemas/<format>.schema.json` | The members of a case that the format defines |

- **No numbers.** An identity names a kind of document or a format. It never
  contains a version, and neither does a file name.
- **One file each.** `schemas/` contains exactly the first three files and one file
  for each registered format. The `$id` of a schema is its identity. Definitions
  that several requests share are written once within the file.
- **Offline.** A schema still refers only to itself, and consumers never fetch one.
- **Not a compatibility promise.** The same identity in two snapshots does not mean
  that both have the same layout. A consumer validates a document only with the
  schemas of the same snapshot, and decides
  [by the release](#releases-and-compatibility) whether it supports that snapshot.

`normative.standard` keeps its two members:

| Member | Content |
| --- | --- |
| `ref` | The format, `urn:opentlv:corpus:standard:<format>` |
| `rules` | A rule set that the format registers, such as `flat` |

## Request identity

The meaning of a check is identified by five values:

| Part | Source | Example |
| --- | --- | --- |
| Format | `normative.standard.ref` | `fixed` |
| Rule set | `normative.standard.rules` | `flat` |
| Operation, strictness, and view | `request` of the assertion | `lookup`, `strict`, `any` |

This is the [request descriptor](expectation-consistency.md#request-descriptors)
that the consistency check already uses. A descriptor belongs to a request, not to
a case, so the checks of one case can have different descriptors.

- **A descriptor has one meaning, permanently.** Its input, guarantee, result, and
  the outcome for every input never change once it is registered. Clause and reason
  IDs also keep their meaning.
- **New semantics need a new descriptor.** A changed rule gets a new operation,
  strictness, view, or rule set. The old descriptor stays registered, and its cases
  keep it. No release, not even a major one, gives a descriptor another meaning.
- **No substitution.** A result for one descriptor is never a result for another.

The second rule replaces the edition number. Without it, a definition could change
its meaning while its digest stays the same.

### Fixed requests

The format `fixed` with the rule set `flat` registers 14 requests. The
[Fixed TLV contracts](../fixed/README.md) define them, and their semantics do not
change. The last column names the edition that registers each request until the
transition.

| Request | Input | Accepted result | Expected rejection | Guarantee | Edition |
| --- | --- | --- | --- | --- | ---: |
| `decode`, `strict`, `sequence` | `octets` | `elements` | `truncated.*` | None | 1 |
| `decode`, `valid-input`, `sequence` | `octets` | `elements` | Never | Complete sequence | 7 |
| `lookup`, `strict`, `first` | `octets`, `tag` | `selected`, at most one value | `truncated.*` | None | 2 |
| `lookup`, `strict`, `last` | `octets`, `tag` | `selected`, at most one value | `truncated.*` | None | 2 |
| `lookup`, `strict`, `any` | `octets`, `tag` | `selected`, at most one value, or `one_of` | `truncated.*` | None | 2 |
| `lookup`, `strict`, `all` | `octets`, `tag` | `selected`, every value | `truncated.*` | None | 6 |
| `lookup`, `valid-input`, `first` | `octets`, `tag` | `selected`, at most one value | Never | Complete sequence | 5 |
| `lookup`, `valid-input`, `last` | `octets`, `tag` | `selected`, at most one value | Never | Complete sequence | 5 |
| `lookup`, `valid-input`, `any` | `octets`, `tag` | `selected`, at most one value, or `one_of` | Never | Complete sequence | 5 |
| `lookup`, `valid-input`, `all` | `octets`, `tag` | `selected`, every value | Never | Complete sequence | 6 |
| `encode`, `strict`, `sequence` | `elements` | `octets` | `unrepresentable.*` | None | 3 |
| `encode`, `valid-input`, `sequence` | `elements` | `octets` | Never | Every tag and length fits its field | 8 |
| `decode-encode`, `strict`, `sequence` | `octets` | `octets` | Never | None; the case has to have a [valid input](../fixed/round-trip.md#input-domains) | 4 |
| `encode-decode`, `strict`, `sequence` | `elements` | `elements` | Never | None; the case has to have a [valid input](../fixed/round-trip.md#input-domains) | 4 |

The five operations, two strictness values, and five views have 50 combinations.
The other 36 are not registered, and the payload schema rejects them.

### Requests in one case

A case has one subject, so its assertions must agree on the form of the input:

- **One operation.** All assertions of a case have the same `operation`. They can
  differ in `strictness` and `view`.
- **Each request once.** No two assertions have the same request and the same
  `requires`, as before. The Fixed payload schema checks this, because Fixed
  registers no capabilities.
- **Every guarantee holds.** If one request of a case guarantees a property of the
  input, the input has it. A case with a `strict` and a `valid-input` lookup
  therefore never has an incomplete input.

Editions also separated requests of the same operation. For example, no case could
contain both the `strict` and the `valid-input` decode. This limit ends with the
editions. The transition does not use the new freedom: it adds, merges, and splits
no case.

## Registry

`registry.json` keeps its members. An entry of `standards` describes one format,
and the lists that belonged to an edition move to each request:

```json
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
          "operation": "encode",
          "strictness": "strict",
          "view": "sequence",
          "clauses": [
            "configuration.tag", "configuration.length",
            "element.layout", "element.tag", "element.length", "element.value",
            "sequence.layout", "sequence.empty",
            "encode.subject", "encode.length", "encode.accept", "encode.octets", "encode.order", "encode.reject",
            "representation.octets", "representation.tag", "representation.sequence",
            "representation.overflow", "representation.encoded"
          ],
          "reasons": ["unrepresentable", "unrepresentable.tag", "unrepresentable.length"],
          "capabilities": []
        }
      ]
    }
  ]
}
```

The example shows one of the 14 requests.

- **Lists for each request.** An assertion cites only clauses, expects only leaf
  reasons, and requires only capabilities of its own request. One list for the
  whole format would accept a decode that expects `unrepresentable.tag`.
- **Leaf reasons.** A reason is a leaf if no other reason in the list of the same
  request has it as its parent.
- **Fixed lists.** The lists of a registered request never change. Requests, rule
  sets, and formats can be added and are never removed.
- **Namespaces.** `standards` of a namespace lists pairs of `ref` and `rules`
  without numbers. `fixed.flat` and `example.case` each permit the one pair
  `urn:opentlv:corpus:standard:fixed` and `flat`.

A new operation of a format therefore extends its contract, its payload schema, and
its registry entry. It adds no file to `schemas/`.

### Adding a format

A new format, such as the bounded BER profile of #40, gets the same parts as Fixed,
also without a number:

| Part | For a format named `ber` |
| --- | --- |
| Contract | `ber/README.md` |
| Payload schema | `schemas/ber.schema.json` with the identity `urn:opentlv:corpus:schema:ber` |
| Registry | One entry of `standards` with the `ref` `urn:opentlv:corpus:standard:ber`, its rule sets, and the lists of each request; the namespaces of its cases; new reasons |
| Cases | `ber/cases/<case-id>.json` |
| Checks | The steps for [a new format](integrity.md#maintaining-the-check) |

A first request, such as `decode`, `strict`, `sequence`, is enough. Later requests, such
as a structural traversal, are added to the same files. This is a compatible addition:
no existing case, digest, or schema of another format changes.

## Independent support

Support is declared for each descriptor, together with the configurations that the
implementation supports for exactly this request. Nothing is inferred:

- not `encode` from `decode`, or the reverse,
- not `strict` from `valid-input`, or the reverse,
- not one view from another,
- not a round trip from its two single operations,
- not a configuration of one request from another request.

The consumer owns the format of the declaration. OpenTLV/opentlv-probe#83 defines it
for Probe, whose current handshake has one set of configurations for all requests of
an edition. The Corpus only requires that a declaration can express the following.

### Reader and writer with different widths

An implementation reads tags of 1 or 2 octets but writes only tags of 1 octet. Its
length field always has 1 octet:

| Declared request | Tag widths | Length widths |
| --- | --- | --- |
| `decode`, `strict`, `sequence` | 1, 2 | 1 |
| `encode`, `valid-input`, `sequence` | 1 | 1 |

| Check | Tag width | Result |
| --- | ---: | --- |
| `decode`, `strict`, `sequence` | 2 | Executed |
| `decode`, `valid-input`, `sequence` | 2 | Unsupported: the request is not declared |
| `encode`, `valid-input`, `sequence` | 1 | Executed |
| `encode`, `valid-input`, `sequence` | 2 | Unsupported: the width is declared only for reading |
| `encode`, `strict`, `sequence` | 1 | Unsupported: the request is not declared |
| `decode-encode`, `strict`, `sequence` | 1 | Unsupported: the request is not declared |

An unsupported check is reported and never sent to the adapter.

### Invalid declarations

| Declaration | Why it is invalid |
| --- | --- |
| `lookup`, `strict`, `sequence` | The request is not registered |
| `urn:opentlv:corpus:standard:fixed:1` | A format has no number |
| The same descriptor twice, with different widths | It is unclear which set applies |
| `decode` and `encode` with one shared set of widths, although they differ | It claims support that does not exist |

A consumer can detect the first three before it runs a check. The last one is a wrong
statement of the adapter. It appears as an unsupported request, an execution error,
or a failure.

## Definition digest

The [computation](test-case-contract.md#definition-digest) does not change: SHA-256
over the canonical JSON of `schema`, `id`, and `normative`.

| Covered | Not covered |
| --- | --- |
| `schema`, now always `urn:opentlv:corpus:schema:case` | The release version, tag, and commit |
| `id` | The content of the schema files |
| `normative`: format, rule set, configuration, input, and assertions | The registry and the text of the contracts |
| | `informative`, layout, and member order |

- **A release changes no digest.** If only the release changes, the case file is the
  same, and so is its digest.
- **Equal digests mean equal definitions.** The text of a definition names its
  descriptors, clauses, and reasons, and each of them has
  [one permanent meaning](#request-identity). A change of meaning therefore always
  changes the text and the digest.
- **Different digests need an explanation.** The lifecycle log contains a `revise`
  event for each change. Its reason tells whether the meaning stayed the same.

## Lifecycle and history

States, events, the append-only log, ID allocation, and the
[phase boundary](test-case-contract.md#phase-boundary) stay as they are. `stable`
still marks the first release of 1.0.0 or higher. Two rules referred to numbered
schemas and change:

| Rule | Until the transition | After it |
| --- | --- | --- |
| When a `migration` is permitted | The case changes its `schema` | The change also modifies `schemas/case.schema.json` or the payload schema of the format, and the old representation is no longer valid |
| Invalid cases | Never migrated, because their old schema is kept | A `migration` is permitted, because no old schema is kept. The state stays `invalid`, and every other change is still rejected |

After the transition, a `migration` has to meet all of these conditions:

1. One documented transformation produces every new definition from the old one.
2. The case keeps its ID and descriptors, and its assertions keep their keys, order,
   clauses, capabilities, and the meaning of the expected results.
3. The case keeps the meaning of its configuration and input.
4. Each case has its own event with the old and the new digest.
5. The release that contains it is a [breaking release](#versions).

The history check verifies the parts that it can compare: the modified schema, the
IDs, keys, order, requests, clauses, and the digests of the events. Review decides
whether the meaning stayed the same.

These protections apply without change: no case is deleted, no ID or removed key is
used again, a changed definition without an event fails, and existing events never
change. After the transition, no registered format, rule set, or request is removed
or changed.

## Transition

The transition is a single, defined change of representation. It is not a general way
to read the old layout.

### Transformation

For a case with the schema `urn:opentlv:corpus:schema:case:1` and a reference
`urn:opentlv:corpus:standard:fixed:<n>`, where `<n>` is 1 to 8:

1. Replace `schema` with `urn:opentlv:corpus:schema:case`.
2. Replace `normative.standard.ref` with `urn:opentlv:corpus:standard:fixed`.
3. Change nothing else, including `informative`.

No information is lost. Each request was registered by exactly one edition, and every
case uses requests of one edition only. The old definition, and with it the old
digest, can therefore be rebuilt from the new one and the
[table of requests](#fixed-requests).

| File | Permitted change |
| --- | --- |
| Case files, conformance and examples | Only the transformation |
| `registry.json` | The new `schema`; the eight edition entries become one format entry; each request receives the lists of its edition unchanged; the namespaces permit the one pair without a number |
| `lifecycle.json`, `examples/lifecycle.json` | The new `schema` and the appended events |
| `schemas/` | The numbered files are replaced by the files under [identities](#identities) |

Highest serials, namespace purposes and states, reasons, capabilities, and licenses
stay the same.

### Recorded events

The conformance log gets one event for each case, in ascending order of the case IDs.
The example log gets the same for the example cases, after its existing events. The
events are the mapping from old to new digests:

```json
{
  "seq": 1,
  "event": "revise",
  "case": "fixed.flat.000001",
  "digest": "sha256:<old digest>",
  "revised_digest": "sha256:<new digest>",
  "reason": "migration",
  "detail": "Representation-only transition to the release-scoped contract from parent <full commit SHA>.",
  "actor": "<contributor>",
  "review": { "status": "<status>", "reviewers": ["<reviewer>"], "date": "<date>" },
  "reference": "https://github.com/OpenTLV/opentlv-corpus/issues/123"
}
```

The [projection](test-case-contract.md#projection-and-historical-results) needs no new
rule. A report with an old digest is annotated as equivalent to the current definition.

### Boundary

- **One parent.** The change names the full SHA of its parent on `main`. The history
  check reads the numbered layout only at this commit, and applies the rules above
  instead of the normal ones. For any other base with numbered identities, it fails.
- **Current counts.** The numbers of cases, checks, and compared pairs are measured at
  this parent. If `main` moves first, the parent, the counts, and the events are
  created again.
- **Nothing else in the change.** A case that is added, removed, moved, corrected,
  deprecated, or invalidated fails. So does an event that is not one of the
  migrations.
- **Afterwards.** The code that read the old layout was only used for this comparison,
  and #124 removed it. The transition can still be verified
  [from its commit](integrity.md#verify-the-transition).
- **Tags.** Published tags keep the old layout and are never changed.
  `v0.2.0` is the last release before this definition.

### Example digests

The transformation gives these digests for the example cases. A consumer can use them to
test its own digest computation.

| Case | Old digest | New digest |
| --- | --- | --- |
| `example.case.000001` | `sha256:d9b1d4f77ae609c1ceea8e298c9ebc2818bb70b788bd15b83cfb82269d33febe` | `sha256:b409eb4522ccd9bf53000b27fbec8bac1802c963555dba9f3a3b7ca830be0163` |
| `example.case.000002` | `sha256:0ee7d06e6e6200492a9756e47f6d579c07c595036a3d5eb3f55a48f68960138b` | `sha256:a91ec2827b83c82722269503debb5dbe3afe7e9d10e69cb9682a8da15ea6a6b5` |
| `example.case.000003` | `sha256:18cb32c903251a2020432e4adecd12b8d856b8f7502fe78514b1ec678ef906fe` | `sha256:38156e78f38fbfdc541acca650ca680ad3e242878f2de1977cccce5e9c5921d1` |
| `example.case.000004` | `sha256:87d0a5486a777ee3f23b5f30af57fdbd5416be3e84bf8190fc433ec380d62b67` | `sha256:981cfad253ae3ebdcdc6ea769820c537f5cd86109ba6bb2f11512bb5931a0c9d` |
| `example.case.000005` | `sha256:69e30dc7905ec1d006ecc158106c521e376feca7e440a3ce19bdd2190c5efbe6` | `sha256:2de756dc9bff02dd4b7dbe75730ba6bed576350e640a8614f3e3c91953c71958` |
| `example.case.000006` | `sha256:e8f1ffaf1323fff5638ee3fc9bd863ad2e4c21743dabcf9f2f26ba8749f9f565` | `sha256:e4a8e858094a70cba697afb3cdfd18042b06bef3e7a19ec805d2c061e0bd8028` |
| `example.case.000007` | `sha256:3cdd22d3415856194fd376e4225109458cb11f6eb98c8adcf5a5b05ebc10e683` | `sha256:df6da49e838608f4e9c47785d587422e6c707d5e1fbf668b56180b96f2c37f22` |
| `example.case.000008` | `sha256:606a0547c4cb0d2b213a748a77fa9d09c95e31f697364e3923899a7654a53ee7` | `sha256:233946d202d56ae973a81bc7b07eca0100a63def69463e427a05e0125cc95928` |
| `example.case.000009` | `sha256:44ac2e84ff7690cb9e4aac75b6b11bb4967593a19c6789803b592f4862f4598f` | `sha256:ffd61546125be694ef902d9517afec9dbe43d704aac09311c70ff25600f723e9` |
| `example.case.000010` | `sha256:8b124c0e0a23cbe8667b5d9cc73d1515221728c1aeff4fab4cb82d3f0177690f` | `sha256:4d1d250e340a697b6298b4e25c9cdb8c837173fd1c151ddb1e09ede531e47958` |
| `example.case.000011` | `sha256:bf8e6f9259fe68a14ce940c7a391e01271a57e10a07cc7d1fddb66169325e755` | `sha256:e76ab3755db52a4266edcbb2060c1e239d278117939756e0d23f28df7c282d65` |
| `example.case.000012` | `sha256:0bdff73a3b232748c31b4ab53aade7a219ea71a7e6bf1a91939b6d33306b27e6` | `sha256:e53b2d7a5610d67914d63fb7fcaed37660a4e4e75ceea976783f18d9a6905486` |

## Old and mixed snapshots

A consumer and the integrity check inspect the whole snapshot before they select a
case or start an adapter. If one of these findings exists, the snapshot is rejected as
a whole. There are no partial results, and no file is skipped or converted.

| Code | Finding |
| --- | --- |
| `snapshot.numbered-identity` | A `schema`, `$id`, `payload_schema`, or `ref` ends in a number |
| `snapshot.schema-files` | `schemas/` lacks a required file or has another schema file, for example `fixed-1.schema.json` |
| `snapshot.identity-mismatch` | The `$id` of a schema does not match its file name, or a document names the schema of another kind |

The message names the file and the value, and what to do:

```text
snapshot.numbered-identity: registry.json: "urn:opentlv:corpus:schema:registry:1" has a number. This snapshot has the numbered layout or mixes both. Use a release-scoped snapshot, or the older tools that were released for this one.
```

The codes are those of the integrity check. A consumer can use other names, but has to
distinguish a rejected snapshot from an unsupported check. In the other direction, an
older consumer does not know `urn:opentlv:corpus:schema:case` and executes no case.

Findings within one document, such as an unregistered request, stay findings of that
case, as [consumer behavior](test-case-contract.md#consumer-behavior) defines.

## Releases and compatibility

| Pin | Identifies | Compatibility |
| --- | --- | --- |
| Signed tag `v<version>` | A published release | The version states it, as below |
| Full commit SHA | The exact content of a development snapshot | None. Another commit can differ in any way |

- **A snapshot does not state its version.** No Corpus document contains the version or
  commit of its snapshot, because a commit between two releases has no version. The
  consumer gets the pin from its user and records it in its reports. The tree object ID
  of the commit identifies the same content without the history.
- **The consumer states what it supports.** It names the releases or commits it was
  tested with. It never derives support from an identity or from a successful
  validation.
- **Moving is a decision.** A consumer keeps its pin until it changes it. It reads the
  **Breaking Changes** in `CHANGELOG.md` and follows the migration guide.

### Versions

Semantic Versioning applies to the whole release:

| Change | 0.x | From 1.0.0 |
| --- | --- | --- |
| Breaking | Minor, with a **Breaking Changes** section | Major, with a **Breaking Changes** section |
| Compatible addition | Minor | Minor |
| Compatible fix | Patch | Patch |

A release takes the highest level of its changes. A prerelease, such as `0.3.0-rc.1`,
makes no promise to the next prerelease.

| Change in the Corpus | Level |
| --- | --- |
| Another layout, a renamed or removed member, or a new required member | Breaking |
| A new optional member of a closed object | Breaking, because a strict consumer rejects it |
| A `migration` of cases | Breaking |
| A new format, rule set, request, reason, capability, or license in the registry | Addition |
| New cases, or a deprecation | Addition |
| A `correction` of a case in 0.x | Fix |
| An invalidation, with or without a replacement case | Fix |
| A schema that now rejects what the contract already forbids | Fix |
| Clarified documentation, titles, or descriptions | Fix |
| Another meaning of a descriptor, clause, or reason | Never permitted |
| A deleted case, a reused ID, or a changed event | Never permitted |

A fix can change the results of an implementation. The changelog therefore lists the ID
of every corrected or invalidated case. Review decides the level, and the pull request
states it. The level depends on the change, not on the number of consumers it affects.

The transition is a breaking change and belongs to a minor release of 0.x, planned as
`0.3.0`.

## Examples

These examples use the reserved example cases after the
[transformation](#transformation). They are informative.

### Complete definition

`example.case.000004` contains three of the 14 requests:

```json
{
  "schema": "urn:opentlv:corpus:schema:case",
  "id": "example.case.000004",
  "normative": {
    "standard": { "ref": "urn:opentlv:corpus:standard:fixed", "rules": "flat" },
    "configuration": {
      "tag": { "width": 1, "byte_order": "big-endian" },
      "length": { "width": 1, "byte_order": "big-endian" }
    },
    "input": { "octets": "1001ab20001001cd", "tag": "10" },
    "assertions": [
      {
        "key": "lookup-first",
        "request": { "operation": "lookup", "strictness": "strict", "view": "first" },
        "clauses": ["lookup.match", "lookup.first", "representation.selected"],
        "expect": { "result": { "outcome": "accept", "selected": ["ab"] } }
      },
      {
        "key": "lookup-last",
        "request": { "operation": "lookup", "strictness": "strict", "view": "last" },
        "clauses": ["lookup.match", "lookup.last", "representation.selected"],
        "expect": { "result": { "outcome": "accept", "selected": ["cd"] } }
      },
      {
        "key": "lookup-any",
        "request": { "operation": "lookup", "strictness": "strict", "view": "any" },
        "clauses": ["lookup.match", "lookup.any", "representation.selected"],
        "expect": {
          "one_of": [
            { "outcome": "accept", "selected": ["ab"] },
            { "outcome": "accept", "selected": ["cd"] }
          ],
          "basis": "permitted-alternatives"
        }
      }
    ]
  }
}
```

### One valid and one invalid example for each request

The valid example is the named check. The invalid one is the same case with a single
change. Paths start at `normative`. All these cases use 1-octet tags and lengths,
except `example.case.000001`, which uses 2-octet fields.

| Request | Valid example | Change that makes it invalid | Found by | Why |
| --- | --- | --- | --- | --- |
| `decode`, `strict`, `sequence` | `example.case.000001/decode` | `assertions[0].request.view` = `"first"` | Schema | Not registered |
| `decode`, `valid-input`, `sequence` | `example.case.000011/decode` | `assertions[0].expect.result` = `{"outcome": "reject", "reason": "truncated.value"}` | Schema | A guaranteed input is never rejected |
| `lookup`, `strict`, `first` | `example.case.000004/lookup-first` | `assertions[0].expect.result.selected` = `["ab", "cd"]` | Schema | More than one value |
| `lookup`, `strict`, `last` | `example.case.000004/lookup-last` | `assertions[1].expect.result` = `{"outcome": "accept", "elements": []}` | Schema | Result of a decode |
| `lookup`, `strict`, `any` | `example.case.000004/lookup-any` | `assertions[2].expect.basis` = `"implementation-defined"` | Schema | The contract permits the alternatives, and leaves no choice to the implementation |
| `lookup`, `strict`, `all` | `example.case.000010/lookup-all-strict` | `assertions[0].expect` = `{"one_of": [{"outcome": "accept", "selected": ["ab"]}, {"outcome": "accept", "selected": ["cd"]}], "basis": "permitted-alternatives"}` | Schema | Only `any` has alternatives |
| `lookup`, `valid-input`, `first` | `example.case.000009/lookup-first` | `input.octets` = `"1001ab20"` | Integrity | Incomplete input, although the tag occurs before the end |
| `lookup`, `valid-input`, `last` | `example.case.000009/lookup-last` | `assertions[1].expect.result` = `{"outcome": "reject", "reason": "truncated.value"}` | Schema | A guaranteed input is never rejected |
| `lookup`, `valid-input`, `any` | `example.case.000009/lookup-any` | `assertions[2].expect.one_of[1].selected` = `[]` | Schema | Absence is not an alternative to a value |
| `lookup`, `valid-input`, `all` | `example.case.000010/lookup-all-valid-input` | `input.octets` = `"1001ab1001cd10"` | Integrity | Incomplete input. The `strict` check alone could have it |
| `encode`, `strict`, `sequence` | `example.case.000005/encode` | `input.elements[0].tag` = `"0001"` | Schema | A longer tag must not start with a zero octet |
| `encode`, `valid-input`, `sequence` | `example.case.000012/encode` | `input.elements[0].tag` = `"0100"` | Schema | The tag does not fit its field |
| `decode-encode`, `strict`, `sequence` | `example.case.000007/decode-encode` | `assertions[0].request.strictness` = `"valid-input"` | Schema | Not registered |
| `encode-decode`, `strict`, `sequence` | `example.case.000008/encode-decode` | `assertions[0].expect.result` = `{"outcome": "reject", "reason": "round-trip.first-step"}` | Schema | A round trip never expects a rejection |

*Schema* means the payload schema of the format. *Integrity* means the
[collection rules](integrity.md#collection-rules), for conditions that a schema cannot
express.

### Other invalid combinations

The first path is a member of the case itself. *Snapshot* means that the [whole snapshot](#old-and-mixed-snapshots) is rejected.

| Case | Change that makes it invalid | Found by | Why |
| --- | --- | --- | --- |
| `example.case.000001` | `schema` = `"urn:opentlv:corpus:schema:case:1"` | Snapshot | Numbered schema |
| `example.case.000001` | `standard.ref` = `"urn:opentlv:corpus:standard:fixed:1"` | Snapshot | Numbered format |
| `example.case.000001` | `standard.rules` = `"nested"` | Schema | The rule set is not registered |
| `example.case.000001` | `assertions[0].request.view` = `null` | Schema | A member is never `null` |
| `example.case.000001` | `input.tag` = `"1234"` | Schema | A decode has no queried tag |
| `example.case.000004` | `input` = `{"octets": "1001ab20001001cd"}` | Schema | A lookup needs a queried tag |
| `example.case.000001` | `assertions[0].expect.result` = `{"outcome": "reject", "reason": "unrepresentable.tag"}` | Schema | Reason of another request |
| `example.case.000001` | `assertions[0].clauses` = `["lookup.match"]` | Integrity | Clause of another request |
| `example.case.000004` | `assertions[1].request.view` = `"first"` | Schema | The same request twice |
| `example.case.000004` | `assertions[1].request` = `{"operation": "decode", "strictness": "strict", "view": "sequence"}` | Schema | Two operations in one case |

## Replaced rules

The transition replaces these parts of the
[universal test case contract](test-case-contract.md). Everything else in it stays.

| Section | Replaced by |
| --- | --- |
| Case document: value of `schema`, form of `standard.ref` | [Identities](#identities) |
| Assertions and operations: requests for each edition | [Request identity](#request-identity) |
| Collections and schema resolution: numbered identities and files | [Identities](#identities) |
| Consumer behavior: unknown schema identity | [Old and mixed snapshots](#old-and-mixed-snapshots) |
| Lifecycle and migrations: invalid cases, condition for a `migration` | [Lifecycle and history](#lifecycle-and-history) |
| Versioning and schema compatibility, including the retention of schemas | [Releases and compatibility](#releases-and-compatibility) |
| Registry: edition entries | [Registry](#registry) |

[Identity and requests](../fixed/README.md#identity-and-requests) replaced the part about
editions in the Fixed TLV contract. Its rules and clauses stayed.

## Limits

- No check can decide whether a text change alters the meaning of a descriptor, clause,
  or reason, or whether a change is breaking. Review decides both.
- One event for each case makes the conformance log large: about 0.8 MB for
  1,173 cases. The repository limits a file to 1 MiB, so a second migration of all cases
  needs another decision about the log first.
