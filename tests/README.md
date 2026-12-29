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
| `payload.schema.json` | A schema that applies to each case the payload schema of its edition | Draft 2020-12 meta-schema |
| `test_integrity.py` | Tests of `scripts/integrity.py`, run by the `integrity-tests` hook | None; see [tests](../docs/integrity.md#tests) |
| `test_consistency.py` | Tests of `scripts/consistency.py`, run by the same hook, with a synthetic collection in which one expected result at a time is altered | None; see [tests](../docs/expectation-consistency.md#tests) |

`<schema>` is the file name of a schema without `.schema.json`, such as
`case-1`, `fixed-1`, `fixed-2`, `fixed-3`, `fixed-4`, `fixed-5`,
`fixed-6`, `fixed-7`, or `fixed-8`.

### Schema fixtures

`valid/` and `invalid/` hold single documents that show the behavior of one
schema. They are not cases of any collection: their IDs are never
allocated, the collection rules do not apply to them, and the example
lifecycle log never names them. Fixtures that are not derived from an
example use serials from `900001`, so that they never look like allocated
examples.

| Directory | Every document is |
| --- | --- |
| `valid/case-1/` | Valid against the case schema. Its edition is hypothetical, so no payload schema accepts it: it shows that the envelope names no domain |
| `valid/fixed-1/` | Valid against the case schema and the Fixed edition 1 payload schema |
| `valid/fixed-2/` | Valid against the case schema and the Fixed edition 2 payload schema |
| `valid/fixed-3/` | Valid against the case schema and the Fixed edition 3 payload schema |
| `valid/fixed-4/` | Valid against the case schema and the Fixed edition 4 payload schema |
| `valid/fixed-5/` | Valid against the case schema and the Fixed edition 5 payload schema, with a complete input |
| `valid/fixed-6/` | Valid against the case schema and the Fixed edition 6 payload schema, with a complete input in every fixture that has a `valid-input` request |
| `valid/fixed-7/` | Valid against the case schema and the Fixed edition 7 payload schema, with a complete input |
| `valid/fixed-8/` | Valid against the case schema and the Fixed edition 8 payload schema, with tags and value lengths that fit their fields |
| `valid/registry-1/`, `valid/lifecycle-1/` | Valid against the registry or lifecycle schema |
| `invalid/case-1/` | Invalid against the case schema |
| `invalid/fixed-1/` | Valid against the case schema and invalid against the Fixed edition 1 payload schema, so the payload schema alone rejects it |
| `invalid/fixed-2/` | Valid against the case schema and invalid against the Fixed edition 2 payload schema |
| `invalid/fixed-3/` | Valid against the case schema and invalid against the Fixed edition 3 payload schema |
| `invalid/fixed-4/` | Valid against the case schema and invalid against the Fixed edition 4 payload schema |
| `invalid/fixed-5/` | Valid against the case schema and invalid against the Fixed edition 5 payload schema |
| `invalid/fixed-6/` | Valid against the case schema and invalid against the Fixed edition 6 payload schema |
| `invalid/fixed-7/` | Valid against the case schema and invalid against the Fixed edition 7 payload schema |
| `invalid/fixed-8/` | Valid against the case schema and invalid against the Fixed edition 8 payload schema |
| `invalid/registry-1/`, `invalid/lifecycle-1/` | Invalid against the registry or lifecycle schema |

Each invalid fixture is a valid document with one defect, and its file name
names the defect, for example `width-nine.json`.

An invalid document is not a rejected input. The edition 3 fixtures show the
difference for a one-octet tag field: `valid/fixed-3/tag-overflow.json` holds
the tag `0100`, which is a valid case with an expected rejection, and
`invalid/fixed-3/tag-wider-than-width.json` holds `0001`, which is not the
form of any tag, so no consumer executes it. The
[strict encoding contract](../fixed/strict-encoding.md#invalid-documents-rejections-and-other-results)
defines the boundary.

Edition 4 has no expected rejection, so `invalid/fixed-4/tag-overflow.json`
holds the same tag `0100` as an invalid document. The names that start with a
direction, such as `encode-decode-result-octets.json`, mark a member of the
other direction, or of both.

Edition 5 has no expected rejection either. Its payload schema accepts an
incomplete input, because a schema cannot decide where an element ends, so
`invalid/fixed-5/` has no such fixture. The integrity check reports it as
`case.incomplete-input`, and `test_integrity.py` tests that with incomplete
inputs in which a complete occurrence of the queried tag comes first.

Edition 6 has both kinds of request. The fixtures `valid/fixed-6/strict-*.json`
hold incomplete inputs with an expected rejection, which only the `strict`
request permits, and `invalid/fixed-6/valid-input-reject.json` expects one for
the `valid-input` request. An incomplete input with a `valid-input` request
passes the payload schema and is tested in `test_integrity.py`, as for edition
5. No fixture shows a wrong selection, such as a dropped or reordered value,
because a schema cannot decide which values are correct.

Edition 7 has the elements of edition 1 and no expected rejection.
`invalid/fixed-7/strictness-strict.json` and
`invalid/fixed-1/strictness-valid-input.json` show that neither edition accepts
the request of the other. An incomplete input passes the payload schema, as for
edition 5, and `test_integrity.py` tests it with complete elements before the
incomplete one.

Edition 8 has the input and accepted result of edition 3 and no expected
rejection. An element that does not fit is an invalid document:
`invalid/fixed-8/tag-overflow.json` holds the tag `0100`, and
`invalid/fixed-8/value-overflow.json` a value of 256 octets, both for one-octet
fields. The names that end in `last-element` have it after elements that fit.
`valid/fixed-8/length-boundary.json` is the counterpart with 255 octets, and
`valid/fixed-8/length-256-in-two-octets.json` has 256 octets with a wider length
field. The payload schema decides this for every tag width and for one or two
length octets. `test_integrity.py` tests `case.unrepresentable-input`, also with
wider fields.
`invalid/fixed-8/strictness-strict.json` and
`invalid/fixed-3/strictness-valid-input.json` show that neither edition accepts
the request of the other.

## Checks

The pre-commit hooks validate every document here, the
[example collection](../examples/README.md), the registry, the conformance
lifecycle log, and domain case files. Paths in this table start at the
repository root.

| Hook | Validates | Against |
| --- | --- | --- |
| `case-schema` | `<domain>/cases/`, `examples/cases/`, `tests/valid/case-1/`, `tests/valid/fixed-1/`, `tests/valid/fixed-2/`, `tests/valid/fixed-3/`, `tests/valid/fixed-4/`, `tests/valid/fixed-5/`, `tests/valid/fixed-6/`, `tests/valid/fixed-7/`, `tests/valid/fixed-8/`, `tests/invalid/fixed-1/`, `tests/invalid/fixed-2/`, `tests/invalid/fixed-3/`, `tests/invalid/fixed-4/`, `tests/invalid/fixed-5/`, `tests/invalid/fixed-6/`, `tests/invalid/fixed-7/`, `tests/invalid/fixed-8/` | `schemas/case-1.schema.json` |
| `fixed-payload-schema` | `<domain>/cases/`, `examples/cases/`, `tests/valid/fixed-1/`, `tests/valid/fixed-2/`, `tests/valid/fixed-3/`, `tests/valid/fixed-4/`, `tests/valid/fixed-5/`, `tests/valid/fixed-6/`, `tests/valid/fixed-7/`, `tests/valid/fixed-8/` | The payload schema of the case's edition, through `tests/payload.schema.json` |
| `registry-schema` | `registry.json`, `tests/valid/registry-1/` | `schemas/registry-1.schema.json` |
| `lifecycle-schema` | `lifecycle.json`, `examples/lifecycle.json`, `tests/valid/lifecycle-1/` | `schemas/lifecycle-1.schema.json` |
| `*-invalid-fixtures` | `tests/invalid/<schema>/` | `tests/invalid/<schema>.schema.json` |

An `*-invalid-fixtures` hook validates each invalid fixture against a schema
of the form `{"not": {"$ref": "../../schemas/<schema>.schema.json"}}`. The
hook fails when the named schema accepts any of the fixtures. It evaluates
patterns as Python regular expressions, which accept more than the default
ECMA-262 ones; for example, `$` also matches before a final LF. A fixture
that these hooks reject is therefore rejected by both kinds of validator.

`fixed-payload-schema` selects its files by path, because cases of several
editions share a directory. `tests/payload.schema.json` then applies the
payload schema of the edition that `normative.standard.ref` names, and
rejects a case of any edition that it does not list. It is a contributor
schema: consumers select the payload schema through the registry. A test
compares its editions with the registry. The `integrity` hook requires that the registry's
`payload_schema` of every edition is one that a hook validates, so a case of
a new edition fails until its payload schema has a hook; see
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
