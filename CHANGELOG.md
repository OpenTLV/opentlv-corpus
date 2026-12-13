<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed

- Approved version 1 of the universal test case contract, edition 1 of the Fixed TLV contract, and the version 1 case, Fixed payload, registry, and lifecycle schemas as the implementation baseline. The contract now separates signed Git release snapshots, Corpus SemVer, schema identities, domain editions, and case identity and digests, and lets compatible schema changes keep their identity instead of freezing schema files byte for byte. `docs/contract-approval.md` records the review, its evidence, the Fixed TLV variations of the common model, the decisions that need review, and the follow-up scope. (#9)

### Added

- Added the `Release` workflow, which validates and publishes one reviewed commit of `main`: the `candidate` job requires a dispatch on protected `main` whose `candidate-sha` is the dispatch commit and prepares the release notes with the OpenTLV/.github changelog CLI at a pinned commit, Full CI validates the same commit, the `release-gate` job fails unless both succeeded and Full CI returned that commit, and only with `publish` does the `publish` job, in the main-only `release` environment, sign the `v<version>` tag and publish the GitHub Release with the organization publisher. A release is the signed tag of the whole commit and has no assets. `docs/releasing.md` describes the release contents and candidate identity, the jobs and their failure conditions, the publisher settings, rehearsals without publishing, publication, retries, and independent verification, and the governance record lists the publisher settings, none of which is configured yet. (#16)
- Added the `Full CI` workflow, which validates one exact revision for release: a manual dispatch or a call from a workflow of this repository runs the required `quality` gate first, then `workflow-analyzers` with the online zizmor audits, and the `full-ci` job passes only when both passed, records the validated revision, repository, ref, event, and run in the run summary, and returns the candidate SHA to a calling workflow. Every job now fails when its checkout is not the commit of the run. `docs/ci.md` describes the trigger, the candidate, the evidence and the conditions under which a run qualifies a release candidate, and the `self-repository` zizmor exception that the reusable workflow calls need. (#15)
- Added `scripts/integrity.py`, a standard-library contributor check for the integrity rules that the schemas cannot express: the lexical and member order rules, unique IDs and assertion keys, registry references and leaf reasons, serial allocation, review independence, licenses and REUSE agreement, lifecycle transitions and projection, and the definition digest, verified against the contract's digest vectors. A pre-commit hook checks the collections, and the required `quality` job compares the conformance collection, registry, and log with the trusted base to reject deletion, unrecorded revisions, log tampering, lowered or skipped allocation, registry repurposing, and phase boundary violations. The checks are documented in `docs/integrity.md` and tested with synthetic snapshots in `tests/test_integrity.py`. (#8)
- Added the version 1 Draft 2020-12 schemas for cases, Fixed TLV edition 1 payloads, the registry, and lifecycle logs. The initial collection includes `registry.json` and an empty conformance `lifecycle.json`. Illustrative cases live in `examples/`, and pre-commit checks the schemas against positive and negative fixtures in `tests/`. (#7)
- Defined version 1 of the universal test case contract in `docs/test-case-contract.md`: the case document with its normative subject, assertions, check IDs, single and alternative expectations, oracle evidence, and provenance; the lossless JSON representation; consumer behavior for unknown and unsupported data; the `family.rules.serial` ID grammar with the `fixed.flat` and `example.case` namespaces and their allocation; the SHA-256 definition digest over RFC 8785 canonical JSON with digest vectors; the lifecycle states, events, and log; the revision rules before and after the 1.0.0 phase boundary; schema and release versioning; the registry; and the integrity rules for the checks. (#6)
- Defined edition 1 of the Fixed TLV normative contract in `fixed/README.md`: tag and length fields of 1 to 8 octets with independent byte orders, strict decode of a complete sequence with empty, zero, and repeated tags, the canonical tag, octet, and result representation, the `truncated` rejection reasons, the boundary between format rejections and implementation limits, and the registry entries. (#5)
- Documented the Corpus architecture: domain directories with one test case per file, the common test case envelope, the shared registry and lifecycle log, the responsibilities of the Corpus, Probe, and TestLab, the oracle-blind consumer contract, oracle independence and provenance, lifecycle ownership, the data-only boundary, and the kinds of data the Corpus holds. (#4)
- Completed the governance record with the verified issue forms and community policies, the GitHub Actions settings and fork approval policy, GitHub Verified status for every commit on `main`, the effective branch rules for `main`, and the decision to omit negative enforcement tests. (#13)
- Recorded the `main` ruleset, the merge history, the verified security settings, and the decision not to enable CodeQL in the governance record. (#1)
- Added pinned contributor tools and pre-commit checks for JSON syntax, duplicate keys, JSON formatting, JSON Schema meta-schema validation, YAML, Markdown, and REUSE licensing metadata, with the same checks in the `quality` and `workflow-analyzers` CI workflows. (#1)
- Documented the repository scope and layout, how to develop and contribute, the licensing metadata, and the repository governance record. (#1)

[Unreleased]: https://github.com/OpenTLV/opentlv-corpus/commits/main
