<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Added the Draft 2020-12 JSON Schemas of version 1 in `schemas/`: the domain-neutral case schema, the Fixed TLV edition 1 payload schema, and the registry and lifecycle log schemas; `registry.json` and an empty conformance `lifecycle.json`; the example collection and positive and negative schema fixtures in `fixtures/`; and pre-commit checks that validate every document against its schema and show that the schema rejects each invalid fixture. (#7)
- Defined version 1 of the universal test case contract in `docs/test-case-contract.md`: the case document with its normative subject, assertions, check IDs, single and alternative expectations, oracle evidence, and provenance; the lossless JSON representation; consumer behavior for unknown and unsupported data; the `family.rules.serial` ID grammar with the `fixed.flat` and `example.case` namespaces and their allocation; the SHA-256 definition digest over RFC 8785 canonical JSON with digest vectors; the lifecycle states, events, and log; the revision rules before and after the 1.0.0 phase boundary; schema and release versioning; the registry; and the integrity rules for the checks. (#6)
- Defined edition 1 of the Fixed TLV normative contract in `fixed/README.md`: tag and length fields of 1 to 8 octets with independent byte orders, strict decode of a complete sequence with empty, zero, and repeated tags, the canonical tag, octet, and result representation, the `truncated` rejection reasons, the boundary between format rejections and implementation limits, and the registry entries. (#5)
- Documented the Corpus architecture: domain directories with one test case per file, the common test case envelope, the shared registry and lifecycle log, the responsibilities of the Corpus, Probe, and TestLab, the oracle-blind consumer contract, oracle independence and provenance, lifecycle ownership, the data-only boundary, and the kinds of data the Corpus holds. (#4)
- Completed the governance record with the verified issue forms and community policies, the GitHub Actions settings and fork approval policy, GitHub Verified status for every commit on `main`, the effective branch rules for `main`, and the decision to omit negative enforcement tests. (#13)
- Recorded the `main` ruleset, the merge history, the verified security settings, and the decision not to enable CodeQL in the governance record. (#1)
- Added pinned contributor tools and pre-commit checks for JSON syntax, duplicate keys, JSON formatting, JSON Schema meta-schema validation, YAML, Markdown, and REUSE licensing metadata, with the same checks in the `quality` and `workflow-analyzers` CI workflows. (#1)
- Documented the repository scope and layout, how to develop and contribute, the licensing metadata, and the repository governance record. (#1)

[Unreleased]: https://github.com/OpenTLV/opentlv-corpus/commits/main
