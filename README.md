<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# OpenTLV Corpus

OpenTLV Corpus will provide a curated collection of TLV test vectors,
reference samples, and malformed data for testing, validation, and fuzzing,
stored as JSON data and described by JSON Schema.

The [Corpus architecture](docs/architecture.md) defines the data layout, the common
test case envelope, the responsibilities of the Corpus and its consumers, and the
oracle-blind consumer contract. The
[universal test case contract](docs/test-case-contract.md) defines the case format,
case and check identity, the definition digest, the lifecycle, revision, and
versioning rules, and the shared registry. The JSON Schemas in `schemas/` encode it,
and the [schema tests](tests/README.md) show what they accept and reject.

## Compatibility

A Corpus release is the only unit of compatibility. Schemas and formats have no
numbers. The [release-scoped contract](docs/release-scoped-contract.md) explains this
model.

Up to `v0.2.0`, schemas and formats were numbered. The change is breaking for every
consumer: follow the [migration guide](docs/migration-0.3.0.md), or keep your pins.

## BER-TLV

The [BER-TLV contract](ber/README.md) defines the framing of BER encodings after ITU-T X.690:
identifier octets, definite and indefinite lengths, and end-of-contents octets. The
reviewed cases of all ten requests are in `ber/cases/`:

| Request | Contract | Record |
| --- | --- | --- |
| Strict decode of a flat sequence | [BER-TLV](ber/README.md#decode) | [Coverage](docs/ber-sequence-coverage.md) |
| Strict decode of the nested structure | [Structural decode](ber/structural-decode.md) | [Coverage](docs/ber-structural-coverage.md) |
| Strict encode of flat and nested elements | [Encoding](ber/encoding.md) | [Coverage](docs/ber-writing-coverage.md) |
| Round trips in both directions and views | [Round trips](ber/round-trip.md) | [Coverage](docs/ber-writing-coverage.md) |
| Strict lookup of the first and of all outermost elements with an identifier | [Lookup](ber/lookup.md) | [Coverage](docs/ber-lookup-coverage.md) |

The [request and coverage matrix](docs/ber-coverage-matrix.md) lists the registered
requests and the boundaries that the cases have to cover. The
[lookup and valid-input assessment](docs/ber-lookup-valid-input-assessment.md) states which
further requests are deferred or excluded. The [coverage audit](docs/ber-coverage-audit.md) counts the cases, checks,
and exclusions of all requests, and states which conformance evidence is missing.

## Fixed TLV

The [Fixed TLV contract](fixed/README.md) defines the first format: its wire format,
its configuration, the strict decode, and the rejection reasons. Further contracts
define its other requests. The reviewed cases of all requests are in `fixed/cases/`.
The coverage and compatibility records describe the pinned revision that they name:

| Requests | Contract | Records |
| --- | --- | --- |
| Strict decode | [Fixed TLV](fixed/README.md) | [Coverage](docs/fixed-coverage.md), [coverage targets](docs/fixed-coverage-targets.md) |
| Strict lookup of one occurrence | [Keyed lookup](fixed/keyed-lookup.md) | [Coverage](docs/keyed-lookup-coverage.md), [compatibility](docs/keyed-lookup-compatibility.md) |
| Strict encode | [Strict encoding](fixed/strict-encoding.md) | [Coverage](docs/strict-encoding-coverage.md), [compatibility](docs/strict-encoding-compatibility.md) |
| Decode→encode and encode→decode | [Round trips](fixed/round-trip.md) | [Coverage](docs/round-trip-coverage.md), [compatibility](docs/round-trip-compatibility.md) |
| Lookup of one occurrence on guaranteed valid input | [Valid-input lookup](fixed/valid-input-lookup.md) | [Coverage](docs/valid-input-lookup-coverage.md), [compatibility](docs/valid-input-lookup-compatibility.md) |
| Lookup of every occurrence, strict and on guaranteed valid input | [All-occurrences lookup](fixed/all-occurrences-lookup.md) | [Coverage](docs/all-occurrences-lookup-coverage.md), [compatibility](docs/all-occurrences-lookup-compatibility.md) |
| Decode and encode on guaranteed valid input | [Valid-input sequences](fixed/valid-input-sequence.md) | [Decode coverage](docs/valid-input-decode-coverage.md), [encode coverage](docs/valid-input-encode-coverage.md), [compatibility](docs/valid-input-sequence-compatibility.md) |

## Checks

The contributor tooling checks JSON syntax and formatting, the JSON Schemas against
their meta-schemas, the registry, lifecycle logs, cases, and fixtures against the
schemas, the collection and history [integrity rules](docs/integrity.md), YAML,
Markdown, and licensing metadata, with the same checks in continuous integration.
[Expectation consistency](docs/expectation-consistency.md) defines when the expected
results of different checks are compared, and `scripts/consistency.py` checks it.

## Repository layout

| Path | Contents |
| --- | --- |
| `fixed/` | The Fixed TLV domain: its normative contract in `README.md`, and one conformance test case per file in `cases/` |
| `ber/` | The BER-TLV domain, with the same layout |
| `<domain>/` | Reserved for one directory per further TLV domain, with the same layout as `fixed/` |
| `schemas/` | The case, registry, and lifecycle JSON Schemas, and one payload schema for each format, named `<name>.schema.json`. Each one is checked against the meta-schema it declares |
| `registry.json` | The shared registry of normative formats, ID namespaces, rejection reasons, capabilities, and licenses |
| `lifecycle.json` | The append-only lifecycle log of conformance cases |
| [examples/](examples/README.md) | Complete illustrative cases in `examples/cases/` and their lifecycle log |
| [tests/](tests/README.md) | Positive and negative fixtures for validating the Corpus schemas, and the tests of the integrity and consistency checks |
| `scripts/` | The contributor checks: `integrity.py` for the [integrity rules](docs/integrity.md), and `consistency.py` for the [consistency of expected results](docs/expectation-consistency.md) |
| `docs/` | Contributor and maintainer documentation |
| `LICENSES/` | License texts referenced by the SPDX metadata |
| `.github/` | Workflows and Dependabot configuration |

The repository holds data and contributor checks only. It has no runtime
code, runner, or language-specific adapters, and the contributor tools and the
checks in `scripts/` are not runtime dependencies of any consumer. The [architecture](docs/architecture.md)
describes these boundaries.

## Development

The [development guide](docs/development.md) describes how to set up a clean
checkout, install the pinned contributor tools, run the local quality
checks, and update the tool pins. [Continuous integration](docs/ci.md)
describes the hosted checks, and [releasing](docs/releasing.md) describes
what a release contains and how it is validated, published, and verified.

## Contributing

For a bug, proposal, or maintenance task, start with the
[issue chooser](https://github.com/OpenTLV/opentlv-corpus/issues/new/choose).
Follow the shared [contribution guidelines] for branch names, commit messages,
pull requests, labels, and changelog entries. The [code of conduct] applies
to project discussions and reviews.

For usage questions, consult the [support guide].
Report a suspected vulnerability privately through the [security policy].

The [repository governance record](docs/governance.md) describes how changes
reach `main` and which GitHub settings maintainers have verified.
Notable changes are listed in the [changelog](CHANGELOG.md).

## License

OpenTLV Corpus is distributed under the [MIT License](LICENSE). Each file
carries SPDX copyright and license metadata, as described in
[licensing metadata](docs/licensing.md).

[contribution guidelines]: https://github.com/OpenTLV/.github/blob/main/CONTRIBUTING.md
[code of conduct]: https://github.com/OpenTLV/.github/blob/main/CODE_OF_CONDUCT.md
[support guide]: https://github.com/OpenTLV/.github/blob/main/SUPPORT.md
[security policy]: https://github.com/OpenTLV/opentlv-corpus/security/policy
