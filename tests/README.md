<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Schema tests

These fixtures show what each JSON Schema in `schemas/` accepts and
rejects, `test_integrity.py` tests the
[integrity checks](../docs/integrity.md), and `test_consistency.py` tests the
[consistency check](../docs/expectation-consistency.md). The tests validate Corpus
documents. Consumers execute and evaluate TLV implementations using cases in
the domain directories.

## Layout

| Path | Contents | Schemas |
| --- | --- | --- |
| `valid/<schema>/` | Documents that the schema `schemas/<schema>.schema.json` accepts | That schema; see below |
| `invalid/<schema>/` | Documents that the schema `schemas/<schema>.schema.json` rejects | That schema; see below |
| `invalid/<schema>.schema.json` | A schema that accepts exactly the documents that `schemas/<schema>.schema.json` rejects | Draft 2020-12 meta-schema |
| `test_integrity.py` | Tests of `scripts/integrity.py`, run by the `integrity-tests` hook | None; see [tests](../docs/integrity.md#tests) |
| `test_consistency.py` | Tests of `scripts/consistency.py`, run by the same hook, with a synthetic collection in which one expected result at a time is altered | None; see [tests](../docs/expectation-consistency.md#tests) |

`<schema>` is the file name of a schema without `.schema.json`: `case`, `fixed`, `ber`,
`registry`, or `lifecycle`.

### Schema fixtures

`valid/` and `invalid/` hold single documents that show the behavior of one
schema. They are not cases of any collection: their IDs are never
allocated, the collection rules do not apply to them, and the example
lifecycle log never names them. Fixtures that are not derived from an
example use serials from `900001`, so that they never look like allocated
examples.

| Directory | Every document is |
| --- | --- |
| `valid/case/` | Valid against the case schema. Its format is hypothetical, so no payload schema accepts it: it shows that the envelope names no format |
| `valid/fixed/` | Valid against the case schema and the Fixed payload schema. The input has every property that a request of the fixture guarantees |
| `valid/ber/` | Valid against the case schema and the BER payload schema |
| `valid/registry/`, `valid/lifecycle/` | Valid against the registry or lifecycle schema. The registry fixture has additions that a later release could make |
| `invalid/case/` | Invalid against the case schema |
| `invalid/fixed/` | Valid against the case schema and invalid against the Fixed payload schema, so the payload schema alone rejects it |
| `invalid/ber/` | Valid against the case schema and invalid against the BER payload schema |
| `invalid/registry/`, `invalid/lifecycle/` | Invalid against the registry or lifecycle schema |

The name of a Fixed fixture starts with the requests that it is about:

| Prefix | Requests |
| --- | --- |
| `decode-strict-`, `decode-valid-input-` | `decode` with this strictness |
| `lookup-strict-`, `lookup-valid-input-` | `lookup` with this strictness and the view `first`, `last`, or `any` |
| `lookup-all-` | `lookup` with the view `all` and one or both strictness values |
| `encode-strict-`, `encode-valid-input-` | `encode` with this strictness |
| `round-trip-` | `decode-encode` or `encode-decode` |
| `*-both-strictnesses` | Both strictness values of an operation in one case |

The name of a BER fixture starts with `decode-strict-tree-` for the view `tree`, and with
`decode-strict-` for the view `sequence`. `decode-strict-both-views.json` has both. The encodes have the prefixes `encode-strict-` and
`encode-strict-tree-`, the round trips `round-trip-<operation>-` and `round-trip-<operation>-tree-`, and the lookups `lookup-strict-` for one or both views. The rest
names the subject, or the defect of an invalid fixture. The valid fixtures cover identifiers in
the shortest, a longer, and an incomplete form, both forms of the length, the
end-of-contents octets, and each leaf reason. Those of the view `tree` cover nested elements of both forms and
elements that cross a definite parent. Those of the encodes and round trips cover both views, both forms,
longer lengths, and `invalid-contents`. Those of the lookups cover both views, an absent identifier, and
selected elements with children. Their expected results follow the
[BER-TLV contracts](../ber/README.md#identity-and-requests), but they are not conformance cases.

Each invalid fixture is a valid document with one defect, and its file name
names the defect, for example `width-nine.json`.

An invalid document is not a rejected input. For a one-octet tag field,
`valid/fixed/encode-strict-tag-overflow.json` holds the tag `0100`, which is a valid
case with an expected rejection, and
`invalid/fixed/encode-strict-tag-wider-than-width.json` holds `0001`, which is not the
form of any tag, so no consumer executes it. The
[strict encoding contract](../fixed/strict-encoding.md#invalid-documents-rejections-and-other-results)
defines the boundary.

Some differences between requests need several fixtures:

- **No expected rejection.** Only a `strict` decode, lookup, or encode can expect one.
  `invalid/fixed/round-trip-tag-overflow.json` and
  `invalid/fixed/encode-valid-input-tag-overflow.json` hold the same tag `0100` as
  invalid documents, because their requests need elements that fit.
- **Guaranteed input.** The payload schema accepts an incomplete input with a
  `valid-input` request, because a schema cannot decide where an element ends. No
  fixture has one. The integrity check reports it as `case.incomplete-input`, and
  `test_integrity.py` tests this with complete elements before the incomplete one.
  The payload schema decides whether an element fits for every tag width and for one
  or two length octets, and `test_integrity.py` tests `case.unrepresentable-input` also
  with wider fields.
- **Several requests in one case.** `valid/fixed/*-both-strictnesses.json` show that a
  case can have both strictness values. The strictest guarantee applies to the input:
  `invalid/fixed/encode-both-strictnesses-tag-overflow.json` has a tag that only the
  `strict` request permits. `invalid/fixed/mixed-operations.json` and
  `invalid/fixed/lookup-same-request-twice.json` show what a case cannot combine.
- **Numbered identities.** `schema-numbered.json`, `standard-ref-numbered.json`, and
  `payload-schema-numbered.json` show that the schemas accept no number in an
  identity. The integrity check rejects the whole snapshot.
- **BER identifiers.** An input can have an invalid identifier, but an expected element cannot.
  `valid/ber/decode-strict-tag-non-minimal-low-number.json` expects the rejection of `9f1c`.
  `invalid/ber/decode-strict-identifier-high-form-number-30.json` has the element `1f1e`, which
  no decode returns.
- **BER requests.** `invalid/ber/decode-strict-request-*.json` have requests that BER does not
  register, and so have `*-request-strictness-*.json` and `*-request-view-*.json` of the other requests.
  Some of them are registered for Fixed or are
  [undecided](../docs/ber-coverage-matrix.md#request-matrix), and neither makes them valid.
- **BER queries.** `invalid/ber/lookup-strict-identifier-*.json` have a query that is no identifier or has the
  reserved tag. It makes the document invalid and is never an absent identifier, which
  `valid/ber/lookup-strict-absent.json` shows.
- **BER contents.** The payload schema accepts a round trip whose flat contents are no valid structure, because a
  schema cannot decide this. No fixture has one. `valid/ber/encode-strict-invalid-contents.json` is a valid document
  with an expected rejection.
- **Expected values.** No fixture shows a wrong selection, such as a dropped or
  reordered value, because a schema cannot decide which values are correct.

## Checks

The pre-commit hooks validate every document here, the
[example collection](../examples/README.md), the registry, the conformance
lifecycle log, and domain case files. Paths in this table start at the
repository root.

| Hook | Validates | Against |
| --- | --- | --- |
| `case-schema` | `<domain>/cases/`, `examples/cases/`, `tests/valid/case/`, `tests/valid/fixed/`, `tests/invalid/fixed/`, `tests/valid/ber/`, `tests/invalid/ber/` | `schemas/case.schema.json` |
| `fixed-payload-schema` | `fixed/cases/`, `examples/cases/`, `tests/valid/fixed/` | `schemas/fixed.schema.json` |
| `ber-payload-schema` | `ber/cases/`, `tests/valid/ber/` | `schemas/ber.schema.json` |
| `registry-schema` | `registry.json`, `tests/valid/registry/` | `schemas/registry.schema.json` |
| `lifecycle-schema` | `lifecycle.json`, `examples/lifecycle.json`, `tests/valid/lifecycle/` | `schemas/lifecycle.schema.json` |
| `*-invalid-fixtures` | `tests/invalid/<schema>/` | `tests/invalid/<schema>.schema.json` |

An `*-invalid-fixtures` hook validates each invalid fixture against a schema
of the form `{"not": {"$ref": "../../schemas/<schema>.schema.json"}}`. The
hook fails when the named schema accepts any of the fixtures. It evaluates
patterns as Python regular expressions, which accept more than the default
ECMA-262 ones; for example, `$` also matches before a final LF. A fixture
that these hooks reject is therefore rejected by both kinds of validator.

`fixed-payload-schema` and `ber-payload-schema` select their files by path, because each format has its own
domain directory. The `integrity` hook requires that a hook validates the payload
schema of every registered format, so a case of a new format fails until its payload
schema has a hook; see
[maintaining the check](../docs/integrity.md#maintaining-the-check).

## Adding a fixture

1. Copy a valid document from `examples/cases/` or `tests/valid/<schema>/`, change exactly
   one thing, and name the file after that change.
2. Add its exact path to `REUSE.toml`.
3. Confirm that the schema reports the intended defect, and only that one:

   ```sh
   check-jsonschema --schemafile schemas/<schema>.schema.json tests/invalid/<schema>/<name>.json
   ```

4. Run the [local checks](../docs/development.md#run-the-local-checks).

## Limitations

- An invalid fixture shows that the schema rejects the document, not why.
  The review in step 3 is the evidence that the intended rule rejects it.
- A schema checks one document. The rules that need several documents, the
  member order, or the lexical form of a value are
  [integrity checks](../docs/integrity.md), tested in `test_integrity.py`
  with synthetic snapshots rather than fixture files.
