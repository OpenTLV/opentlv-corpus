<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# OpenTLV Corpus

OpenTLV Corpus will provide a curated collection of TLV test vectors,
reference samples, and malformed data for testing, validation, and fuzzing,
stored as JSON data and described by JSON Schema.

This repository is being set up. The [Corpus architecture](docs/architecture.md)
defines its data layout, the common test case envelope, the responsibilities
of the Corpus and its consumers, and the oracle-blind consumer contract. The
[Fixed TLV contract](fixed/README.md) defines the first domain: its wire
format, format configuration, strict decode, logical result, and rejection
reasons. The [keyed lookup contract](fixed/keyed-lookup.md) defines lookup by
tag for Fixed TLV edition 2, and
[keyed lookup compatibility](docs/keyed-lookup-compatibility.md) records how
Probe handles it and how lookup results are reported separately from decode
results. The [strict encoding contract](fixed/strict-encoding.md) defines
encoding of a complete sequence for Fixed TLV edition 3, and
[strict encoding compatibility](docs/strict-encoding-compatibility.md) records
how consumers handle it and how encode results are reported separately. The
[round-trip contract](fixed/round-trip.md) defines decode→encode and
encode→decode round trips for Fixed TLV edition 4, and
[round-trip compatibility](docs/round-trip-compatibility.md) records how
consumers handle them and how each direction is reported separately. The
[valid-input lookup contract](fixed/valid-input-lookup.md) defines lookup by
tag on input that the Corpus guarantees to be complete, for Fixed TLV edition
5, and
[valid-input lookup compatibility](docs/valid-input-lookup-compatibility.md)
records how consumers handle it and how its results are reported separately. The
[all-occurrences lookup contract](fixed/all-occurrences-lookup.md) defines
lookup of every occurrence of a tag, for Fixed TLV edition 6, and
[all-occurrences lookup compatibility](docs/all-occurrences-lookup-compatibility.md)
records how consumers handle it and how its results are reported separately. The
[valid-input sequence contract](fixed/valid-input-sequence.md) defines decoding
and encoding of a complete sequence on input that the Corpus guarantees to be
valid, as two independent requests. Decoding is Fixed TLV edition 7, and
encoding is edition 8.
[Valid-input sequence compatibility](docs/valid-input-sequence-compatibility.md)
records how consumers handle them and how their results are reported separately. The
[universal test case contract](docs/test-case-contract.md)
defines the case format, case and check identity, the definition digest,
the lifecycle, revision, and versioning rules, and the shared registry. The
JSON Schemas in `schemas/` encode these contracts, and the
[schema tests](tests/README.md) show what they accept and reject. These
version 1 contracts and schemas are the approved implementation baseline,
as the [contract approval](docs/contract-approval.md) records. The first
reviewed Fixed TLV conformance cases are in `fixed/cases/`, and
[Fixed TLV coverage](docs/fixed-coverage.md) records the pinned dataset, its
coverage and limits, and the execution evidence, and
[Fixed TLV coverage targets](docs/fixed-coverage-targets.md) defines the
completion targets. The keyed lookup cases of edition 2 are in the same
directory, and [keyed lookup coverage](docs/keyed-lookup-coverage.md) records
their pinned revision, targets, limits, and review. The strict encoding cases
of edition 3 are there too, and
[strict encoding coverage](docs/strict-encoding-coverage.md) records their
pinned revision, targets, limits, and reviews. The round-trip cases of
edition 4 are there as well, and
[round-trip coverage](docs/round-trip-coverage.md) records their pinned
revision, targets, limits, and reviews. The valid-input lookup cases of
edition 5 are in the same place, and
[valid-input lookup coverage](docs/valid-input-lookup-coverage.md) records
their pinned revision, targets, limits, and reviews. The all-occurrences lookup
cases of edition 6 are there too, and
[all-occurrences lookup coverage](docs/all-occurrences-lookup-coverage.md)
records their pinned revision, targets, limits, and reviews. The valid-input
decode cases of edition 7 are also there, and
[valid-input decode coverage](docs/valid-input-decode-coverage.md) records their
pinned revision, targets, limits, and reviews. The valid-input encode cases of edition 8 are
there too, and
[valid-input encode coverage](docs/valid-input-encode-coverage.md) records their
pinned revision, targets, limits, and reviews.
Schemas and formats have no numbers. A Corpus release is the only unit of
compatibility, and the [release-scoped contract](docs/release-scoped-contract.md)
explains this model. The edition numbers above are
[former names](fixed/README.md#identity-and-requests) for groups of requests.
[Expectation consistency](docs/expectation-consistency.md) defines when the
expected results of different checks are compared and how contradictions and gaps
are reported, and `scripts/consistency.py` checks this for decode, lookup, encode,
and round trips. The contributor tooling checks JSON syntax and formatting, the
JSON Schemas against their meta-schemas, the registry, lifecycle logs,
cases, and fixtures against the schemas, the collection and history
[integrity rules](docs/integrity.md), the consistency of expected results, YAML,
Markdown, and licensing metadata, with the same checks in continuous integration.

## Repository layout

| Path | Contents |
| --- | --- |
| `fixed/` | The Fixed TLV domain: its normative contract in `README.md`, and one conformance test case per file in `cases/` |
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
