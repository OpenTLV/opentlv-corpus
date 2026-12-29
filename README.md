<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# OpenTLV Corpus

**Conformance cases for type-length-value (TLV) formats, as JSON files with
reviewed expected results.**

[Validation](docs/integrity.md)
· [Releases](https://github.com/OpenTLV/opentlv-corpus/releases)
· [Documentation](#documentation)

[![Quality checks on main](https://github.com/OpenTLV/opentlv-corpus/actions/workflows/quality.yml/badge.svg?branch=main)](https://github.com/OpenTLV/opentlv-corpus/actions/workflows/quality.yml?query=branch%3Amain)

Each case states an input, a request such as "decode this", and the result that a
correct implementation reports. The expected results follow from a written format
contract, not from the output of a library. You can therefore test any TLV
implementation, in any language, against the same data, and a disagreement points to
a rule that you can read.

The `main` branch has 1,173 cases for [Fixed TLV](#fixed-tlv) and 796 for
[BER-TLV](#ber-tlv). The latest release has fewer; see [coverage](#coverage).

## Read a case

[`fixed.flat.000002`](fixed/cases/fixed.flat.000002.json) asks for the elements in
these five octets:

```text
2a 03 a1 b2 c3
```

In Fixed TLV, the configuration sets the size of the tag and length fields. Here, each
is one octet:

| Octets | Field | Meaning |
| --- | --- | --- |
| `2a` | Tag | `2a` |
| `03` | Length | 3 octets of value follow |
| `a1 b2 c3` | Value | `a1b2c3` |

The input ends exactly where the value ends, so a decoder has to accept it and report
one element. The case file says the same in `normative`. This is an extract:

```json
{
  "input": {
    "octets": "2a03a1b2c3"
  },
  "assertions": [
    {
      "key": "decode",
      "request": {
        "operation": "decode",
        "strictness": "strict",
        "view": "sequence"
      },
      "expect": {
        "result": {
          "outcome": "accept",
          "elements": [
            {
              "tag": "2a",
              "value": "a1b2c3"
            }
          ]
        }
      }
    }
  ]
}
```

Where to look in the full file:

- **`normative.configuration`** has the field widths and byte orders.
- **`normative.input`** has the octets, as lowercase hexadecimal.
- **`normative.assertions`** has one entry for each check. `request` says what to do,
  `expect` is the expected result, and `clauses` names the rules of the
  [Fixed TLV contract](fixed/README.md#element) that lead to it.
- **`informative.oracle`** explains the result in words and records its review.

A check is one assertion of a case. This one has the ID `fixed.flat.000002/decode`. The
[test case contract](docs/test-case-contract.md#case-document) defines every member.

The request matters as much as the input. The BER-TLV octets `30 03 04 02 aa` hold an
element whose child is incomplete. A [flat decode](ber/cases/ber.framing.000050.json)
accepts them, because it does not look inside the element. A
[structural decode](ber/cases/ber.framing.000332.json) rejects them.

## Use the cases

### Browse

| Format | Cases | Rules |
| --- | --- | --- |
| Fixed TLV | [fixed/cases/](fixed/cases/) | [Contract](fixed/README.md) |
| BER-TLV | [ber/cases/](ber/cases/) | [Contract](ber/README.md) |

GitHub lists only the first 1,000 files of a directory. Clone the repository to see
every Fixed TLV case.

Only these two directories hold conformance cases. The files in
[examples/](examples/README.md) illustrate the case format, and those in
[tests/](tests/README.md) test the schemas. Do not use either to judge an
implementation.

### Pin a snapshot

Use a release tag or a full commit SHA, never a moving branch. A Corpus release is the
only unit of compatibility: schemas and formats have no version numbers of their own.
These snapshots were checked with the Probe version next to them:

| Corpus | Probe | Requests |
| --- | --- | --- |
| [`v0.2.0`][release], the latest release | `v0.1.0` | Strict decode of Fixed TLV |
| Commit [`14f10bf`][snapshot] | Commit [`45acf36`][probe-pin] | All requests on this page |

```sh
git clone https://github.com/OpenTLV/opentlv-corpus.git
git -C opentlv-corpus checkout --detach 14f10bf13398fb57ebf9b89c64d29a5c6ab43601
```

The two snapshots have different file layouts. The change is breaking for every
consumer: follow the [migration guide](docs/migration-0.3.0.md), or keep your pins.

### Run with Probe

[Probe](https://github.com/OpenTLV/opentlv-probe) sends the input and the request to an
adapter for your implementation, but not the expected result. It then compares the
answer and writes a report. To run the case above:

```sh
opentlv-probe run --corpus opentlv-corpus --case fixed.flat.000002 --report run.json -- path/to/adapter
```

See [Probe's usage](https://github.com/OpenTLV/opentlv-probe/blob/main/README.md#usage),
and its [adapter protocol](https://github.com/OpenTLV/opentlv-probe/blob/main/docs/adapter-protocol.md)
to write an adapter. You can also read the JSON files with your own tools, as the
[consumer contract](docs/architecture.md#consumer-contract) describes.

[TestLab](https://github.com/OpenTLV/opentlv-testlab) has adapters for concrete
libraries and the [results of its pinned runs](https://github.com/OpenTLV/opentlv-testlab/blob/main/README.md#status).

### Contribute a case

1. Propose the case in the
   [issue chooser](https://github.com/OpenTLV/opentlv-corpus/issues/new/choose), with
   the input, the request, and the rule that decides the result.
2. [Set up a checkout](docs/development.md#set-up-a-clean-checkout), and
   [allocate the next ID](docs/test-case-contract.md#namespaces-and-allocation).
3. Derive the expected result from the contract, and
   [explain it](docs/test-case-contract.md#oracle) in the case. The output of an
   implementation is not evidence.
4. [Run the local checks](docs/development.md#run-the-local-checks), and open a pull
   request.

## Coverage

A case is one input with its configuration, and it can have several checks. All cases
are self-reviewed: so far, their only reviewer is their author.

| Snapshot | Fixed TLV | BER-TLV |
| --- | --- | --- |
| [`v0.2.0`][release] | 282 cases, 282 checks, 1 request | None |
| Commit [`14f10bf`][snapshot], not released | 1,173 cases, 1,596 checks, 14 requests | 796 cases, 861 checks, 10 requests |

[`registry.json`](registry.json) lists the requests that exist. All 24 have cases.
Anything else is not covered, even if a document discusses it. The coverage and
compatibility records below name the revision that they describe.

These numbers count data. They do not show that an implementation passed. For that, see
the TestLab results.

### Fixed TLV

A flat sequence of elements with configured tag and length widths of 1 to 8 octets, in
either byte order. The [contract](fixed/README.md) defines the format, and further
contracts define the other requests:

| Requests | Records |
| --- | --- |
| [Strict decode](fixed/README.md#decode) | [Coverage](docs/fixed-coverage.md), [targets](docs/fixed-coverage-targets.md) |
| [Strict lookup of one occurrence](fixed/keyed-lookup.md) | [Coverage](docs/keyed-lookup-coverage.md), [compatibility](docs/keyed-lookup-compatibility.md) |
| [Strict encode](fixed/strict-encoding.md) | [Coverage](docs/strict-encoding-coverage.md), [compatibility](docs/strict-encoding-compatibility.md) |
| [Round trips, decode→encode and encode→decode](fixed/round-trip.md) | [Coverage](docs/round-trip-coverage.md), [compatibility](docs/round-trip-compatibility.md) |
| [Lookup of one occurrence on valid input](fixed/valid-input-lookup.md) | [Coverage](docs/valid-input-lookup-coverage.md), [compatibility](docs/valid-input-lookup-compatibility.md) |
| [Lookup of every occurrence, strict and on valid input](fixed/all-occurrences-lookup.md) | [Coverage](docs/all-occurrences-lookup-coverage.md), [compatibility](docs/all-occurrences-lookup-compatibility.md) |
| [Decode and encode on valid input](fixed/valid-input-sequence.md) | [Decode](docs/valid-input-decode-coverage.md), [encode](docs/valid-input-encode-coverage.md), [compatibility](docs/valid-input-sequence-compatibility.md) |

"On valid input" means that the case guarantees a valid input, so the implementation
does not have to detect errors.

### BER-TLV

The framing of BER encodings after ITU-T X.690: identifier octets, definite and
indefinite lengths, and end-of-contents octets. ASN.1 values are not interpreted. The
[contract](ber/README.md) defines the format:

| Requests | Records |
| --- | --- |
| [Strict decode of a flat sequence](ber/README.md#decode) | [Coverage](docs/ber-sequence-coverage.md) |
| [Strict decode of the nested structure](ber/structural-decode.md) | [Coverage](docs/ber-structural-coverage.md) |
| [Strict encode, flat and nested](ber/encoding.md) | [Coverage](docs/ber-writing-coverage.md) |
| [Round trips in both directions, flat and nested](ber/round-trip.md) | [Coverage](docs/ber-writing-coverage.md) |
| [Strict lookup of the first and of all outermost elements](ber/lookup.md) | [Coverage](docs/ber-lookup-coverage.md) |

The [coverage audit](docs/ber-coverage-audit.md) counts the cases of each request and
lists the gaps. The [coverage matrix](docs/ber-coverage-matrix.md) has the boundaries
that the cases have to cover. The
[lookup and valid-input assessment](docs/ber-lookup-valid-input-assessment.md#decision)
lists the requests that are deferred or excluded. They have no cases.

## Documentation

- **Case format:** the [test case contract](docs/test-case-contract.md) defines cases,
  identities, digests, and the lifecycle. The [schemas](schemas/) encode it, and the
  [registry](registry.json) lists formats, requests, and rejection reasons.
- **Compatibility:** the [release-scoped contract](docs/release-scoped-contract.md)
  explains the model, and the [migration guide](docs/migration-0.3.0.md) the change
  after `v0.2.0`. The [changelog](CHANGELOG.md) lists notable changes.
- **Design:** the [architecture](docs/architecture.md) defines the responsibilities of
  the Corpus and its consumers.
- **Checks:** the [integrity rules](docs/integrity.md) protect the collection and its
  history. [Expectation consistency](docs/expectation-consistency.md) compares the
  expected results of related checks. [Continuous integration](docs/ci.md) runs both.
- **Maintenance:** see the [development guide](docs/development.md),
  [releasing](docs/releasing.md), and the [governance record](docs/governance.md).

### Repository layout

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

## Contributing

For a bug, proposal, or maintenance task, start with the
[issue chooser](https://github.com/OpenTLV/opentlv-corpus/issues/new/choose).
Follow the shared [contribution guidelines] for branch names, commit messages,
pull requests, labels, and changelog entries. The [code of conduct] applies
to project discussions and reviews.

For usage questions, consult the [support guide].
Report a suspected vulnerability privately through the [security policy].

## License

OpenTLV Corpus is distributed under the [MIT License](LICENSE). Each file
carries SPDX copyright and license metadata, as described in
[licensing metadata](docs/licensing.md).

[contribution guidelines]: https://github.com/OpenTLV/.github/blob/main/CONTRIBUTING.md
[code of conduct]: https://github.com/OpenTLV/.github/blob/main/CODE_OF_CONDUCT.md
[support guide]: https://github.com/OpenTLV/.github/blob/main/SUPPORT.md
[security policy]: https://github.com/OpenTLV/opentlv-corpus/security/policy
[release]: https://github.com/OpenTLV/opentlv-corpus/tree/v0.2.0
[snapshot]: https://github.com/OpenTLV/opentlv-corpus/tree/14f10bf13398fb57ebf9b89c64d29a5c6ab43601
[probe-pin]: https://github.com/OpenTLV/opentlv-probe/tree/45acf36b596d3ef0c4b5e8357dbc1f8d72c0750f
