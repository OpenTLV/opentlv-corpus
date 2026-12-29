<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Integrity checks

The JSON Schemas validate one document at a time. The
[integrity rules](test-case-contract.md#integrity-rules) of the universal test
case contract also need the whole collection, the lexical form of a
document, or a comparison with a trusted base revision. The contributor
check `scripts/integrity.py` enforces them. It runs in this repository and
its CI only. No consumer runs it or depends on it, and it is not runtime,
runner, or adapter code.

## Why a script

The [architecture](architecture.md#data-only-boundary-and-integrity-checks)
asks for existing pinned tools wherever possible, and for an approved,
minimal contributor-only solution where they cannot express an essential
check. The pinned tools cover the document level:

| Need | Existing tool | Gap |
| --- | --- | --- |
| Syntax and duplicate member names | `check-json` | It accepts `NaN`, `Infinity`, numbers such as `1.0` or `1e2`, out-of-range integers, and lone surrogates |
| Layout | `pretty-format-json` | With `--no-sort-keys`, it keeps any member order, so it cannot enforce the contract's order |
| One document against one schema | `check-jsonschema` | A schema cannot compare documents, check uniqueness by key, order, or case-insensitive identity, select the payload schema through the registry, or compute a digest |
| Definition digest | None | No pinned tool implements RFC 8785 canonical JSON with SHA-256 |
| History | None | No pinned tool compares a revision with its base |

The script fills only these gaps. The decision recorded in #8 selected:

- One script that uses only the Python standard library and Git, so it
  adds no dependency. CPython 3.11, the CI version, includes `tomllib`.
- The canonical JSON form implemented in the script. The contract permits
  only integers within -(2^53 - 1) through 2^53 - 1, so the canonical number
  form is the decimal integer, and the RFC 8785 number algorithm for
  fractions is not needed.
- The history check as a step of the required `quality` job, so it is
  required without a change to the `main` ruleset.

Schema validation stays with `check-jsonschema`. The script never
re-implements a schema.

## Commands

Run the commands from the repository root with the contributor environment
active:

| Command | Checks |
| --- | --- |
| `python scripts/integrity.py check` | The collection rules of the working tree: tracked files and untracked files that Git does not ignore |
| `python scripts/integrity.py history --base <revision>` | The collection rules of the working tree, and the history rules against the base revision |
| `python scripts/integrity.py history --base <revision> --head <revision>` | The same, for a committed head revision |
| `python scripts/integrity.py digest <file>...` | Prints the definition digest of each case file, for example for a `revise` event |

Each finding is one line: the path, a stable code such as
`history.unrecorded-revision`, and a message. The exit status is 0 without
findings, 1 with findings, and 2 when a revision cannot be resolved or Git
cannot run.

The `integrity` pre-commit hook runs `check` on every commit and full run,
and `integrity-tests` runs the tests of this check and of
[expectation consistency](expectation-consistency.md). The history rules need a
base, so run them before opening a pull request:

```sh
git fetch origin
python scripts/integrity.py history --base origin/main
```

CI resolves the trusted base itself; see
[the history check](ci.md#history-check).

## Collection rules

`check` applies these rules to the conformance collection and the example
collection. Every case file, the registry, and both logs must also pass
the schema hooks.

| Rule | Codes |
| --- | --- |
| Step 1 of the definition digest: UTF-8 without a byte order mark, no duplicate member names, integers only and within range, Unicode scalar values only. `-0` is also rejected | `json.encoding`, `json.duplicate-member`, `json.number`, `json.string`, `json.syntax` |
| The member order of the case envelope, `normative`, `standard`, assertions, requests, expectations, `informative`, `oracle`, `vector`, `review`, `provenance`, `source`, events, and `stable`. Domain members, such as the Fixed configuration, have no defined order | `case.member-order`, `lifecycle.member-order` |
| `tags`, `related`, and each event's `removed_keys` are distinct and ascending | `order.ascending` |
| Authors and reviewers are distinct, ignoring case | `case.identity`, `lifecycle.identity` |
| The file path matches the collection, the domain directory of the registry contract, and the ID. A cases directory holds only `<case-id>.json` files directly, because the schema hooks select only those; a file in a subdirectory or with another name is rejected rather than ignored | `case.path` |
| Case IDs are unique across both collections | `case.duplicate-id` |
| The namespace is registered for the collection and permits the standard; the serial is at most the highest allocated serial | `case.namespace`, `case.serial` |
| The standard, rule set, requests, clauses, and capabilities are registered for the edition; expected reasons are leaves among the edition's reasons | `case.standard`, `case.request`, `case.clause`, `case.capability`, `case.reason` |
| Assertion keys are unique; no two assertions have the same request and `requires`; no key that a `revise` event removed is used again | `case.duplicate-key`, `case.redundant-assertion`, `case.removed-key` |
| The input of a case is a complete sequence when one of its requests guarantees that, as the `valid-input` requests of [Fixed editions 5 to 7](../fixed/valid-input-lookup.md#the-guarantee) do. A case with only `strict` requests can have an incomplete input. The whole input is read from the configuration and the octets alone, so complete elements before an incomplete one, an earlier occurrence of a queried tag, or an expectation that names them changes nothing | `case.incomplete-input` |
| Every tag and value length in the input of a case fits its configured field when one of its requests guarantees that, as the `valid-input` request of [Fixed edition 8](../fixed/valid-input-sequence.md#encode-guarantee) does. Every element is compared as an exact integer at every width, from the configuration and the elements alone, so the expected octets change nothing. The strict encode of edition 3 can have an element that does not fit | `case.unrepresentable-input` |
| `related` IDs are other cases of the same collection | `case.related` |
| Review independence of oracles and events | `case.review`, `lifecycle.review` |
| Case and vector licenses are eligible, and the case license equals the license of its exact path in `REUSE.toml` | `case.license`, `case.reuse` |
| The case schema and the registry's payload schema of each edition resolve to `schemas/<name>-<version>.schema.json` with that `$id`, and a pre-commit hook validates documents against them | `case.schema`, `registry.payload-schema`, `schema.identity`, `schema.unvalidated` |
| Registry IDs are unique; reasons form the hierarchy; an edition lists every ancestor of its reasons and only registered capabilities; its contract is in its domain directory | `registry.*` |
| Each log names its collection, has contiguous `seq` values from 1, permitted transitions, digests bound to the current definition, active replacements of the same collection, no replacement cycle, and a projection whose current digests equal the case files' digests | `lifecycle.*` |
| `stable.after_seq` is at most the last `seq`, and no `correction` follows it | `lifecycle.stable` |
| Schema fixtures in `tests/` never name a case ID of a conformance namespace | `fixture.conformance-reference` |

A document that is missing a required member is reported as `structure`
instead of being checked further; the schema hooks report the cause.

## History rules

`history` compares the conformance collection of the head with the base.
It always compares every conformance case, the registry, and the
conformance log, whatever files the change touches.

| Rule | Codes |
| --- | --- |
| The base revision resolves and its registry, conformance log, and conformance cases can be read | `history.base`, exit status 2 |
| No conformance case is removed. A case may move only if its path still matches its domain | `history.deleted` |
| A changed definition digest has a `revise` event appended in the same change. The projection binds it to the old and new digests | `history.unrecorded-revision` |
| The first event of a case that the base log does not name is bound to the case's definition in the base, or, for a case added in the change, in the head. Without this, the first event could claim any earlier definition | `history.digest` |
| A `revise` event needs a definition change between the base and the head: a case whose digest is unchanged, or a case added in the change, has no revision to record | `history.revision` |
| The `removed_keys` of the new `revise` events are exactly the assertion keys that the change removes | `history.removed-keys` |
| A revision recorded only as `migration` changes `schema` and removes no assertion | `history.migration` |
| Existing events are unchanged and new events are appended; the log's collection is unchanged | `history.log` |
| `stable` never changes once present. The change that adds it appends no events, its `after_seq` is the last `seq` of the base log, and no release tag of 1.0.0 or higher is reachable from the base | `history.stable` |
| New cases use exactly the next serials of their namespace, the highest serial grows by their number, and it never decreases | `history.allocation` |
| A closed namespace never changes or allocates | `history.namespace-closed` |
| No registry entry is removed; editions keep their contract, payload schema, rules, requests, clauses, reasons, and capabilities; namespaces keep their collection and purpose, and their standards only grow; reasons keep their parent | `history.registry-removed`, `history.registry-changed` |
| An invalid case does not change; layout changes are permitted | `history.invalid-changed` |

Example cases may be rewritten or removed, so the history rules do not
apply to the example collection.

## Digest verification

The tests verify the definition digest against two independent sources:

- The [digest vectors](test-case-contract.md#digest-vectors) of the
  contract, and the example case files, whose digests the example lifecycle
  log records.
- Original interoperability examples of the RFC 8785 rules that matter
  for the Corpus: names sorted by UTF-16 code units, where U+1D11E sorts
  before U+FF21; string escaping of quotation marks, backslashes, and
  U+0000 through U+001F only; literals, nested empty values, the integer
  limits, and `-0`. Before they were committed, each expected form was
  compared with the output of the independent `rfc8785` Python package,
  version 0.1.4, installed in a separate environment. That package is not a
  dependency of the repository.

The published RFC 8785 test data is not copied. Specification test vectors
are [third-party material](licensing.md#third-party-material), and their
redistribution terms were not confirmed.

## Tests

`tests/test_integrity.py` uses `unittest` from the standard library. The
command below also runs the tests of the
[expectation consistency](expectation-consistency.md#command) check. Each
test builds a synthetic snapshot in memory, with its own registry and the
synthetic conformance namespace `test.flat`, and applies one change. The
command-line tests create temporary Git repositories with an isolated Git
configuration. No test changes the Corpus collections, and only three read
Corpus data: one compares the digests of the example case files with the
contract, one compares the editions in `registry.json` with those that
`tests/payload.schema.json` and `VALIDATED_SCHEMAS` cover, and one compares
the `valid-input` requests in `registry.json` with `COMPLETE_INPUT`.

Run them alone with:

```sh
python -m unittest discover -s tests
```

## Maintaining the check

- **A new case schema, domain, or edition.** Add the pre-commit hooks that
  validate documents against the new schema, for a payload schema also its
  branch in `tests/payload.schema.json`, then add its identity to
  `VALIDATED_SCHEMAS` in the script. Until both exist, `check` reports
  `schema.unvalidated` or `case.schema`, so no case passes unvalidated.
- **A request that guarantees a property of its input.** Add a function that
  decides the property to the script. For a complete input, `COMPLETE_INPUT`
  names the edition, the strictness of the request, and the function. A test
  fails while a registered `valid-input` request has no entry.
- **A schema change.** The checks never compare schema files between
  revisions. Whether a change keeps its identity is a review decision, as
  [schema compatibility](test-case-contract.md#schema-compatibility)
  defines. The schema hooks and `check` validate every document against the
  changed file, so a change that invalidates a case, the registry, or a log
  fails, and `case.schema` and `schema.identity` fail when a schema that a
  document uses is missing.
- **A new rule.** Add it to the script with a stable code, add positive and
  negative tests, and list it in the tables above.

## Limitations

- The checks verify that review records are consistent, not that a review
  took place, and not that a correction keeps the subject and purpose of
  its case. Pull request review remains the evidence for both.
- `case.reuse` reads exact paths from `REUSE.toml`, as
  [licensing metadata](licensing.md) requires for JSON files. It does not
  evaluate glob patterns or `.license` sidecar files.
- When several new `revise` events change one case in a single change, the
  check compares only the base and head definitions, so it cannot inspect
  the intermediate definitions.
- The release tag rule reads the tags in the local repository. A local run
  without the tags, such as a shallow clone, cannot detect a release tag
  that precedes the phase boundary. CI fetches every tag.
- The checks do not compare the expected results of different cases.
  [Expectation consistency](expectation-consistency.md) defines such a
  comparison, and the `consistency` hook runs it.
- The checks cannot decide whether a schema change is compatible. Review
  of the classification that the pull request states decides it.
- A manual run of the `Quality` or `Full CI` workflow on a branch other
  than `main` compares it with its merge base with `main`, not with a pull
  request base.
