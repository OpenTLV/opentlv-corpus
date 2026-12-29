<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# BER encoding and round-trip coverage

This document describes the conformance cases for the strict encodes and the round trips of BER-TLV
(#131): what they cover, what they leave out, and how they were reviewed. The
[encoding contract](../ber/encoding.md) and the [round-trip contract](../ber/round-trip.md) define the
requests, and the [coverage matrix](ber-coverage-matrix.md#coverage-targets-of-the-encodes) the targets.

## Dataset

The format is `urn:opentlv:corpus:standard:ber` with the rule set `framing`. The 355 cases,
`ber.framing.000377` to `ber.framing.000731`, have one check each:

| Request | Case serials | Accepted | Rejected | Assertion key |
| --- | --- | ---: | ---: | --- |
| `encode`, `strict`, `sequence` | 377–525 | 88 | 61 | `encode` |
| `encode`, `strict`, `tree` | 526–584 | 59 | 0 | `encode-tree` |
| `decode-encode`, `strict`, `sequence` | 585–625 | 41 | 0 | `decode-encode` |
| `decode-encode`, `strict`, `tree` | 626–666 | 41 | 0 | `decode-encode-tree` |
| `encode-decode`, `strict`, `sequence` | 667–698 | 32 | 0 | `encode-decode` |
| `encode-decode`, `strict`, `tree` | 699–731 | 33 | 0 | `encode-decode-tree` |

No two cases of a request have the same input. The longest octet string has 65,546 octets. There are no
lifecycle events. The digest of the reviewed definitions is
`sha256:278b0c170f55f6a0f0963d16d84720b2f9188303bc771a5888398345886064a7`, that of the output of this command:

```sh
python scripts/integrity.py digest $(seq -f 'ber/cases/ber.framing.%06g.json' 377 731) | tr -d '\r' | sha256sum
```

## Targets

All serials belong to `ber.framing`.

| Flat encode | Case serials | Nested encode | Case serials |
| --- | --- | --- | --- |
| E1 Empty sequence | 377 | G1 Empty sequence | 526 |
| E2 Adjacent elements | 378–382 | G2 Adjacent elements | 527, 528 |
| E3 Identifiers | 383–412 | G3 Number of children | 529–536 |
| E4 Lengths of primitive contents | 413–420 | G4 Identifiers of a child | 537–544 |
| E5 Lengths of constructed contents | 421–427 | G5 Lengths of a child | 545–551 |
| E6 Indefinite form | 428–433 | G6 Lengths of a parent | 552–557 |
| E7 Preserved longer lengths | 434–445 | G7 Lengths of several ancestors | 558–563 |
| E8 Mixed nesting in the contents | 446–456 | G8 Mixed nesting | 564–578 |
| E9 Opaque primitive contents | 457–461 | G9 Siblings | 579–581 |
| E10 Zero octets that end nothing | 462–464 | G10 Opaque primitive contents | 582–584 |
| F1 Incomplete child | 465–484 | | |
| F2 Malformed child | 485–496 | | |
| F3 End-of-contents octets | 497–510 | | |
| F4 Crossed parent in the contents | 511–520 | | |
| F5 Position of the defect | 521–525 | | |

| Decode→encode | `sequence` | `tree` | Encode→decode | `sequence` | `tree` |
| --- | --- | --- | --- | --- | --- |
| H1, I1 Shortest lengths | 585–598 | 626–639 | J1, K1 Order and empty contents | 667–670 | 699–702 |
| H2, I2 Mixed forms | 599–602 | 640–643 | J2, K2 Both forms | 671–675 | 703–707 |
| H3, I3 Longer outermost lengths | 603–614 | 644–655 | J3, K3 Mixed nesting | 676–680 | 708–712 |
| H4, I4 Longer lengths inside | 615–625 | 656–666 | J4, K4 Lengths | 681–690 | 713–722 |
| | | | J5, K5 Identifiers | 691–693 | 723–725 |
| | | | J6, K6 Opaque contents | 694, 695 | 726, 727 |
| | | | J7 Longer lengths, depth 32 | 696–698 | |
| | | | K7 Deep and wide structures | | 728–731 |

### Output policies

The [three policies](../ber/encoding.md#output-policies) are visible in these cases. H and I have the same 41
inputs in the same order:

| Input | Case | Expected octets | Shows |
| --- | --- | --- | --- |
| `04 81 01 aa` | 603, 644 | `04 01 aa` | The shortest length is written, and an exact copy fails |
| `30 04 04 81 01 aa` | 615 | The input | The flat view preserves the contents |
| `30 04 04 81 01 aa` | 656 | `30 03 04 01 aa` | The nested view writes every length again |

The result differs from the input in 15 of the flat and 23 of the nested decode→encode cases. An exact copy is
not claimed by any request, so no case expects it as a policy.

## Consistency

The [consistency check](expectation-consistency.md#ber-tlv-encodes-and-round-trips) compares these cases with each
other and with the decode cases. It finds no contradiction:

| Relation | View `sequence` | View `tree` |
| --- | ---: | ---: |
| `inverse.ber` | 27 pairs | 30 pairs |
| `round-trip.ber.decode-encode.decode` | 7 pairs | 7 pairs |
| `round-trip.ber.decode-encode.encode` | 13 pairs | 8 pairs |
| `round-trip.ber.encode-decode.encode` | 27 pairs | 19 pairs |
| `round-trip.ber.encode-decode.decode` | 15 pairs | 19 pairs |
| `view.decode-encode.strict` | 41 pairs of both views | |

The check never calculates an output. It does not find a length in an expected output that is longer than
necessary if the input of the round trip has the same length.

## What the cases cannot show

- **Kind of invalid contents.** There is one reason, so an encoder that rejects for a wrong cause passes.
- **Exact copy.** No pass is evidence for it.
- **Source of an equal result.** Where the expected result equals the input, an adapter that returns its input
  passes. Only a review of the adapter excludes this.
- **Wrong step.** A failed round trip does not show which operation is wrong.
- **Forms.** No case lets the encoder choose between the definite and the indefinite form.

The matrix lists the [exclusions](ber-coverage-matrix.md#exclusions). An implementation can reach these limits, and
is then unsupported for the check:

| Limit | Cases that can reach it |
| --- | --- |
| 32 open elements | 455, 456, 576–578, 625, 666, 698, 729, 730 |
| Tag numbers above 32 or 64 bits | 396, 397, 411, 412, 543, 544, 596, 637, 693, 725 |
| 126 count octets | 444, 611, 652 |
| Contents of 65,535 octets or more | 419, 420, 426, 427, 550, 551, 556, 557, 595, 609, 624, 636, 650, 665, 685, 686, 717, 718 |

## Review

No implementation was used to write or change an expectation.

| Area | Result |
| --- | --- |
| Expectations | The input and expected result of each case were written from the contract. A separately written reader and writer, which read only the case files, derived the same result for all 355 checks |
| Corrected before the merge | The first derivation of case 551 stated the length of the parent as 65,540 instead of 65,541 octets. The recalculation found it, and the clauses confirm the corrected value |
| Subjects of round trips | The separate reader accepts every input or its encoding in both views, so every subject is in its domain |
| Clauses | The flat encode cases cite all 33 clauses of their request, and the nested ones 24 of 27. The round trips cite the clauses that decide their result. The framing clauses behind them are tested by the single operations, and `round-trip.failure` is never expected |
| Other requests | The cases, requests, and digests of both decodes and of Fixed TLV are unchanged |
| Inputs | All inputs are synthetic and were written for the Corpus |

The oracle records are `self-reviewed`, because their only reviewer is the author. The second derivation is a separate
calculation and not an approval by another person.

### Deliberate faults

The separate writer was run with one error at a time. Each number is the count of checks with a wrong verdict, for the
flat and nested encode, decode→encode, and encode→decode:

| Error | Encode | Decode→encode | Encode→decode |
| --- | ---: | ---: | ---: |
| Returns the source octets | 0 | 38 | 0 |
| Writes every length below 256 with one count octet | 102 | 56 | 0 |
| Writes every length from 128 through 65535 with two count octets | 17 | 8 | 0 |
| Writes 127 in the long form | 7 | 3 | 0 |
| Writes 128 in the short form, as `80` | 8 | 5 | 4 |
| Keeps only the low 8 or 16 bits of a length | 28, 5 | 17, 5 | 17, 2 |
| Writes the count octets in reverse order | 11 | 9 | 6 |
| Always writes the definite or the indefinite form | 44, 84 | 17, 37 | 18, 28 |
| Writes no, half, or two pairs of end-of-contents octets | 44 each | 17 each | 18 each |
| Writes end-of-contents octets also for the definite form | 84 | 37 | 28 |
| Copies contents without a check, or examines only their first level | 61, 6 | 0 | 0 |
| Shortens the lengths in supplied contents | 12 | 11 | 2 |
| Requires a structure in primitive contents | 56 | 38 | 30 |
| Keeps only the last of equal identifiers, or merges equal neighbors | 10, 5 | 9, 2 | 7, 3 |
| Sorts or reverses the elements | 8, 10 | 3, 8 | 4, 6 |
| Writes only the first identifier octet | 19 | 4 | 6 |

An encoder that writes longer lengths passes every encode→decode check, because the decode accepts them. This is why the
encode cases are necessary. The first run did not detect merged neighbors in decode→encode, so cases 587 and 628 were
added. The faulty writers are not an oracle and are not part of the repository.

## Observations of implementations

OpenTLV Library, commit `2a95f94a9eef2cf356eec5b466bd3df9ab0d7b97`, was run locally on the reviewed definitions, without
Probe or an adapter. The flat requests used `opentlv_format_reader_next` and `opentlv_format_writer_write_form`, and the nested
ones `opentlv_format_tree_reader_next` and `opentlv_format_tree_writer_write_form`, with sizes from
`opentlv_format_measure_form`. The outcome and the octets or elements agree in all 355 cases. The run raised the
identifier limit to 1,024 octets and used 64 frames. The observation only corroborates the expectations.

OpenSSL was not run, because its public interface writes ASN.1 types and has no general encode of framed elements.

This observation is not a pinned conformance run. That run needs a merged Corpus commit and a TestLab adapter that declares
each of the six requests separately.
