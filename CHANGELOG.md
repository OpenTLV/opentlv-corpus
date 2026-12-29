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

- Added 144 all-occurrences lookup cases for Fixed TLV edition 6, `fixed.flat.000781` to `fixed.flat.000924`: 95 complete inputs, each with a `strict` and a `valid-input` check, and 49 incomplete inputs with a `strict` check only. They cover absent tags, the empty input, one and several empty values, equal and distinct repeated values, a distinct middle value, adjacent, separated and interleaved occurrences, boundary tags, every tag and length width and byte order, and rejection without a partial result after earlier matches. `docs/all-occurrences-lookup-coverage.md` records the targets, exclusions, limits and review of each request. Existing cases, contracts and schemas are unchanged. (#98)
- Registered Fixed TLV edition 6 with the independent requests `lookup`, `strict`, `all` and `lookup`, `valid-input`, `all`, and added its payload schema `urn:opentlv:corpus:schema:fixed:6`, which accepts any number of selected values and an expected rejection only for `strict`, schema fixtures, and the example case `example.case.000010`. The integrity check now decides for each request whether the input must be complete: it reports an incomplete input as `case.incomplete-input` if the case has a `valid-input` request, even beside a `strict` one, and permits it for `strict` alone. The case, registry and lifecycle schemas, editions 1 to 5 and their 780 cases are unchanged. (#97)
- Defined Fixed TLV keyed lookup of all occurrences of a tag in `fixed/all-occurrences-lookup.md`, with the independent requests `lookup`, `strict`, `all` and `lookup`, `valid-input`, `all`: every value in wire order with repeated and empty values, absence, rejection of incomplete input without a partial result, the exclusion of incomplete input from the valid-input request, permitted native multi-value and continuation calls, adapter restrictions, and what the results can show. The edition is not registered yet and gets its number at registration, and editions 1 to 5 and their cases are unchanged. (#96)
- Documented the pinned valid-input lookup dataset of Fixed TLV edition 5 and a second review that recalculated all 204 expected results and added two limits: values that end in a zero octet, and selected values above 256 octets. `docs/valid-input-lookup-compatibility.md` records that Probe needs no change and sends no incomplete input to an adapter that declares only this edition, how the results are reported beside strict lookup and sequence decoding, which ports of Jhuster/TLV and other implementations are eligible, and the follow-ups. Cases, contracts and schemas are unchanged. (#91)
- Added 68 valid-input lookup cases for Fixed TLV edition 5, `fixed.flat.000713` to `fixed.flat.000780`, each with the views `first`, `last` and `any`. They use the complete inputs of the 96 strict lookup cases, including those of #74, with newly derived results: present and absent tags, the empty sequence, empty values, opaque values, repeated tags, boundary tags, and every tag and length width and byte order. `docs/valid-input-lookup-coverage.md` records the selection, targets, exclusions, limits and review. Existing cases, contracts and schemas are unchanged. (#90)
- Registered Fixed TLV edition 5 with the lookup requests `lookup`, `valid-input`, and `first`, `last` or `any`, without rejection reasons, and added its payload schema `urn:opentlv:corpus:schema:fixed:5`, which accepts no expected rejection, schema fixtures, and the example case `example.case.000009`. The integrity check reports a case of this edition whose input is not a complete sequence as `case.incomplete-input`, even when the queried tag occurs before the incomplete element. The case, registry and lifecycle schemas, editions 1 to 4 and their 712 cases are unchanged. (#89)
- Defined Fixed TLV keyed lookup on guaranteed valid input in `fixed/valid-input-lookup.md`, with the requests `lookup`, `valid-input`, and `first`, `last` or `any`: the guarantee of a complete input and its independent verification, the exclusion of incomplete input even after a match, absence and empty values, unexpected rejections, adapter restrictions, and results reported separately from strict lookup. The edition is not registered yet and gets its number at registration, and editions 1 to 4 and their cases are unchanged. (#88)
- Added 7 keyed lookup cases for Fixed TLV edition 2 with a one-octet tag and a four-octet big-endian length, `fixed.flat.000706` to `fixed.flat.000712`, each with the views `first`, `last` and `any`: adjacent and separated repeated tags, an empty value before and after a non-empty one, an absent tag, three occurrences with equal first and last values, and an incomplete length after a match. `docs/keyed-lookup-coverage.md` records the target, the updated counts and why these checks cannot show that every occurrence was retained. Existing cases, contracts and schemas are unchanged. (#74)
- Documented the pinned round-trip dataset of Fixed TLV edition 4 and a second review that recalculated all 124 expected results, 62 in each direction. `docs/round-trip-compatibility.md` records that Probe needs no change, what a TestLab adapter has to do with the actual intermediate result, unsupported operations and observed loss, how each direction is reported beside the standalone decode and encode results, and the follow-ups. Cases, contracts and schemas are unchanged. (#82)
- Added 124 round-trip cases for Fixed TLV edition 4: 62 decode→encode cases, `fixed.flat.000582` to `fixed.flat.000643`, and the same 62 subjects as encode→decode cases, `fixed.flat.000644` to `fixed.flat.000705`. They cover the empty sequence, empty values, adjacent and separated repeated tags with different values, unsorted tags, opaque values, every tag and length width and byte order, boundary tags, and lengths up to 258. `docs/round-trip-coverage.md` records the targets, the standalone decode and encode counterparts, exclusions, limits and review. Existing cases, contracts and schemas are unchanged. (#81)
- Registered Fixed TLV edition 4 with the round-trip requests `decode-encode` and `encode-decode`, each with `strict`, `sequence`, and the `round-trip` rejection reasons, and added its payload schema `urn:opentlv:corpus:schema:fixed:4`, which ties each request to the form of its input and result, schema fixtures for both directions, and the example cases `example.case.000007` and `example.case.000008`. The case, registry and lifecycle schemas, editions 1 to 3 and their 581 cases are unchanged. (#80)
- Defined Fixed TLV round trips in `fixed/round-trip.md`, with separate requests for decode→encode and encode→decode: their valid input domains, exact equality including repeated tags and order, use of the actual intermediate result, rejection reasons that name the failed step, applicability, and why standalone decode and encode checks remain necessary. The edition is not registered yet and gets its number at registration, and editions 1 to 3 and their cases are unchanged. (#79)
- Documented the pinned strict encoding dataset of Fixed TLV edition 3 and a second review that recalculated all 82 expected results, how encode results are reported separately from decode and keyed lookup, including unsupported encoding, and which implementations in TestLab have an eligible encoder. `docs/strict-encoding-compatibility.md` links the follow-ups in Probe and TestLab. Cases, contracts and schemas are unchanged. (#69)
- Added 82 strict encoding cases for Fixed TLV edition 3, `fixed.flat.000500` to `fixed.flat.000581`: 62 accepted sequences with exact octets and 20 rejected ones, covering the empty sequence, every tag and length width and byte order, boundary tags, repeated and unsorted tags, opaque values, accepted lengths up to 258, and tags and lengths that their fields cannot hold, including a 255 and 256-octet value with a one-octet length. `docs/strict-encoding-coverage.md` records the targets, exclusions, limits and review. Existing cases, contracts and schemas are unchanged. (#68)
- Registered Fixed TLV edition 3 with the request `encode`, `strict`, `sequence` and the `unrepresentable` rejection reasons, and added its payload schema `urn:opentlv:corpus:schema:fixed:3`, schema fixtures that separate invalid documents from valid cases with an expected rejection, and the example cases `example.case.000005` and `example.case.000006`. The case, registry and lifecycle schemas, editions 1 and 2 and their 499 cases are unchanged. `docs/strict-encoding-compatibility.md` records the compatibility with Probe protocol 1, the downstream requirements and the relation to round trips. (#67)
- Defined strict sequence encoding for Fixed TLV edition 3 in `fixed/strict-encoding.md`: the ordered tag and value input, the exact octets with derived lengths, rejection of tags and lengths that their fields cannot hold, applicability, and the relation to decode, keyed lookup and round trips. Edition 3 is not registered yet, and editions 1 and 2 and their cases are unchanged. (#66)
- Added 12 keyed lookup cases for Fixed TLV edition 2 with a four-octet little-endian tag and a four-octet little-endian length, `fixed.flat.000488` to `fixed.flat.000499`, each with the views `first`, `last` and `any`: a present and an absent tag, an empty value, the empty sequence, repeated tags with different values, and input that ends in the tag, the length or the value. `docs/keyed-lookup-coverage.md` records the target and the updated counts. Existing cases and contracts are unchanged. (#63)
- Documented the pinned keyed lookup dataset, how lookup and strict sequence decode results are reported separately, including for a lookup-only implementation, and which claims about repeated tags and wire order the checks support. `docs/keyed-lookup-compatibility.md` also assesses the first integration candidates and links the follow-ups in Probe, TestLab and the Corpus. Cases, contracts and schemas are unchanged. (#59)
- Added 77 keyed lookup cases for Fixed TLV edition 2, `fixed.flat.000411` to `fixed.flat.000487`, each with the views `first`, `last` and `any`: present and absent tags, opaque values, queried tags at every width and byte order, boundary tags, repeated tags, incomplete input, and declared lengths up to 2^64 − 1. `docs/keyed-lookup-coverage.md` records their targets, exclusions, limits and review. The 410 cases of edition 1 are unchanged. (#58)
- Registered Fixed TLV edition 2 with the requests `lookup`, `strict`, and `first`, `last` or `any`, and added its payload schema `urn:opentlv:corpus:schema:fixed:2`, schema fixtures and the example case `example.case.000004`. The case, registry and lifecycle schemas, edition 1 and its 410 cases are unchanged. `docs/keyed-lookup-compatibility.md` records the compatibility with Probe protocol 1 and its reports, and the remaining reporting gaps. (#57)
- Defined keyed lookup for Fixed TLV edition 2 in `fixed/keyed-lookup.md`: the queried tag, selected value or absence, rejections, the `first`, `last` and `any` occurrence views, applicability, and what a lookup can show about repeated tags and wire order. Edition 2 is not registered yet, and edition 1 and its cases are unchanged. (#56)
- Documented the final pinned 410-case Fixed TLV dataset in `docs/fixed-coverage.md` with its counts, clause and target coverage and limits, and recorded separately that all 410 checks passed in a local Probe run with the native OpenTLV adapter. (#47)
- Recorded the review of the 410-case Fixed TLV collection in `docs/fixed-coverage.md`: expectations, equivalence groups, identities, definition digests and history were checked against edition 1 without discrepancies. (#46)
- Added 79 rejected Fixed TLV cases, `fixed.flat.000332` to `fixed.flat.000410`, that meet the rejected-input coverage targets R1 to R7: incomplete tag and length fields at every width, values one octet short, and declared lengths that test the highest octet, the top bit and the largest value of the length field. (#45)
- Added 49 accepted Fixed TLV cases, `fixed.flat.000283` to `fixed.flat.000331`, that meet the valid-input coverage targets V1 to V6: empty input with the widest fields, sequence structure and boundary tags across field interpretations, sequences of 2 and 257 elements, a value with every octet, and accepted lengths up to 258. (#44)
- Audited the Fixed TLV cases of v0.2.0 against edition 1 and defined measurable coverage targets, representative configurations and justified exclusions for new cases in `docs/fixed-coverage-targets.md`. (#43)

## [0.2.0] - 2026-12-21

### Added

- Documented the pinned 282-case Fixed TLV dataset and mapped all 256 configuration spellings to their 225 data interpretations, with case IDs, clause coverage and audit results. (#30)
- Added 256 Fixed TLV cases covering all configuration spellings and eight cases covering unsigned tag boundaries, truncation after two complete elements, and declared lengths through 2^64 − 1. (#32)
- Added the first 18 reviewed Fixed TLV conformance cases, `fixed.flat.000001` to `fixed.flat.000018`, for empty input, single and multiple elements, repeated tags, empty values, independent tag and length byte orders, and truncation in the tag, length and value. `docs/fixed-coverage.md` maps them to the contract clauses and defines the initial snapshot for the first Probe and TestLab test execution. (#31)

### Changed

- Aligned the architecture document with the approved responsibilities: it distinguishes a test execution configuration from a test execution, drops the separate campaign concept, defers custom domain policies, and states that the Corpus owns its data and the digest computation while consumers verify digests independently. The normative contracts, schemas, and case format are unchanged. (#33)

## [0.1.0] - 2026-12-13

### Changed

- Promoted `0.1.0-rc.1` to stable without changes. (#17)

## [0.1.0-rc.1] - 2026-12-13

### Changed

- Approved version 1 of the universal test case contract, edition 1 of the Fixed TLV contract, and the version 1 schemas as the implementation baseline. Compatible schema changes now keep their identity instead of freezing schema files, and `docs/contract-approval.md` records the review and its evidence. (#9)

### Added

- Published the release signing key and recorded the verified release App, `release` environment, tag rulesets and hosted release guard runs in the governance record. (#16)
- Added a release workflow that publishes a signed tag and GitHub Release for the reviewed `main` commit only after Full CI passes on exactly that commit. The release guide explains how to rehearse, publish, retry and verify a release. (#16)
- Added the `Full CI` workflow, which runs the `quality` and `workflow-analyzers` checks for one exact commit and records it as release candidate evidence. (#15)
- Added `scripts/integrity.py`, which checks the rules that the schemas cannot express, such as IDs, registry references, lifecycle events and definition digests, and rejects deleted cases, rewritten history and reused IDs against the trusted base. (#8)
- Added the version 1 JSON Schemas for cases, Fixed TLV payloads, the registry and lifecycle logs, with the initial registry, illustrative examples and positive and negative schema fixtures. (#7)
- Defined version 1 of the universal test case contract: the case format, check IDs, the definition digest, the lifecycle and revision rules, versioning and the registry. (#6)
- Defined edition 1 of the Fixed TLV contract: tag and length fields of 1 to 8 octets in either byte order, strict decoding of a complete sequence, the canonical result representation and the rejection reasons. (#5)
- Documented the Corpus architecture: the data layout, the common test case envelope, the responsibilities of the Corpus, Probe and TestLab, and the oracle-blind consumer contract. (#4)
- Completed the governance record with the verified community defaults, GitHub Actions settings and effective rules for `main`. (#13)
- Recorded the `main` ruleset, the merge history and the verified security settings in the governance record. (#1)
- Added pinned contributor tools and pre-commit checks for JSON, JSON Schema, YAML, Markdown and REUSE metadata, with the same checks in CI. (#1)
- Documented the repository scope and layout, development, licensing and governance. (#1)

[Unreleased]: https://github.com/OpenTLV/opentlv-corpus/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/OpenTLV/opentlv-corpus/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/OpenTLV/opentlv-corpus/compare/v0.1.0-rc.1...v0.1.0
[0.1.0-rc.1]: https://github.com/OpenTLV/opentlv-corpus/releases/tag/v0.1.0-rc.1
