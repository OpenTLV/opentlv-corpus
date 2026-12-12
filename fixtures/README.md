<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Fixtures

This directory holds the examples of the
[universal test case contract](../docs/test-case-contract.md) and the
fixtures that show what each JSON Schema in `schemas/` accepts and rejects.
Nothing here is conformance data: a consumer never executes a fixture as
evidence of conformance, and no fixture refers to a conformance case.

## Layout

| Path | Contents | Schemas |
| --- | --- | --- |
| `cases/<case-id>.json` | The example collection: the cases of the contract's [examples](../docs/test-case-contract.md#examples), in the reserved `example.case` namespace | Case and Fixed edition 1 payload |
| `lifecycle.json` | The lifecycle log of the example collection | Lifecycle |
| `valid/<schema>/` | Documents that the schema `schemas/<schema>.schema.json` accepts | That schema; see below |
| `invalid/<schema>/` | Documents that the schema `schemas/<schema>.schema.json` rejects | That schema; see below |
| `invalid/<schema>.schema.json` | A schema that accepts exactly the documents that `schemas/<schema>.schema.json` rejects | Draft 2020-12 meta-schema |

`<schema>` is the file name of a schema without `.schema.json`, such as
`case-1` or `fixed-1`.

### Example collection

`cases/` and `lifecycle.json` form the example collection. Its cases are
complete, valid cases, and the registry's `example.case` namespace counts
them in its highest allocated serial. The collection rules of the contract
apply to it, and the history rules do not: examples can be rewritten or
removed.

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
| `valid/registry-1/`, `valid/lifecycle-1/` | Valid against the registry or lifecycle schema |
| `invalid/case-1/` | Invalid against the case schema |
| `invalid/fixed-1/` | Valid against the case schema and invalid against the Fixed edition 1 payload schema, so the payload schema alone rejects it |
| `invalid/registry-1/`, `invalid/lifecycle-1/` | Invalid against the registry or lifecycle schema |

Each invalid fixture is a valid document with one defect, and its file name
names the defect, for example `width-nine.json`.

## Checks

The pre-commit hooks validate every document here, together with
`registry.json`, `lifecycle.json`, and the case files in the domain
directories:

| Hook | Validates | Against |
| --- | --- | --- |
| `case-schema` | `<domain>/cases/`, `cases/`, `valid/case-1/`, `valid/fixed-1/`, `invalid/fixed-1/` | `schemas/case-1.schema.json` |
| `fixed-payload-schema` | `<domain>/cases/`, `cases/`, `valid/fixed-1/` | `schemas/fixed-1.schema.json` |
| `registry-schema` | `registry.json`, `valid/registry-1/` | `schemas/registry-1.schema.json` |
| `lifecycle-schema` | `lifecycle.json`, `fixtures/lifecycle.json`, `valid/lifecycle-1/` | `schemas/lifecycle-1.schema.json` |
| `*-invalid-fixtures` | `invalid/<schema>/` | `invalid/<schema>.schema.json` |

An `*-invalid-fixtures` hook validates each invalid fixture against a schema
of the form `{"not": {"$ref": "../../schemas/<schema>.schema.json"}}`. The
hook fails when the named schema accepts any of the fixtures. It evaluates
patterns as Python regular expressions, which accept more than the default
ECMA-262 ones; for example, `$` also matches before a final LF. A fixture
that these hooks reject is therefore rejected by both kinds of validator.

`fixed-payload-schema` selects its files by path and applies the Fixed
edition 1 payload schema to every case file in a domain directory. Fixed is
the only registered domain, so a case of any other domain or edition fails
the check. Selecting a payload schema through the registry's
`payload_schema`, as the contract requires, is a collection check (#8).

## Adding a fixture

1. Copy a valid document from `cases/` or `valid/<schema>/`, change exactly
   one thing, and name the file after that change.
2. Add its exact path to `REUSE.toml`.
3. Confirm that the schema reports the intended defect, and only that one:

   ```sh
   check-jsonschema --schemafile schemas/<schema>.schema.json fixtures/invalid/<schema>/<name>.json
   ```

4. Run the [local checks](../docs/development.md#run-the-local-checks).

## Limitations

- An invalid fixture shows that the schema rejects the document, not why.
  The review in step 3 is the evidence that the intended rule rejects it.
- A schema checks one document. The rules that need several documents, the
  member order, or the lexical form of a value are checks of #8, listed in
  [what the schemas check](../docs/test-case-contract.md#what-the-schemas-check).
