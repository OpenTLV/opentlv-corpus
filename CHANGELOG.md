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

- Documented the Corpus architecture: domain directories with one test case per file, the common test case envelope, the shared registry and lifecycle log, the responsibilities of the Corpus, Probe, and TestLab, the oracle-blind consumer contract, oracle independence and provenance, lifecycle ownership, the data-only boundary, and the kinds of data the Corpus holds. (#4)
- Completed the governance record with the verified issue forms and community policies, the GitHub Actions settings and fork approval policy, GitHub Verified status for every commit on `main`, the effective branch rules for `main`, and the decision to omit negative enforcement tests. (#13)
- Recorded the `main` ruleset, the merge history, the verified security settings, and the decision not to enable CodeQL in the governance record. (#1)
- Added pinned contributor tools and pre-commit checks for JSON syntax, duplicate keys, JSON formatting, JSON Schema meta-schema validation, YAML, Markdown, and REUSE licensing metadata, with the same checks in the `quality` and `workflow-analyzers` CI workflows. (#1)
- Documented the repository scope and layout, how to develop and contribute, the licensing metadata, and the repository governance record. (#1)

[Unreleased]: https://github.com/OpenTLV/opentlv-corpus/commits/main
