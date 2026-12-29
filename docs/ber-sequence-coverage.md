<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# BER sequence decode coverage

This document describes the conformance cases for the strict decode of a flat BER-TLV
sequence (#129): what they cover, what they leave out, and how they were reviewed. The
[BER-TLV contract](../ber/README.md) defines the request, and the
[coverage matrix](ber-coverage-matrix.md#coverage-targets-of-the-sequence-decode) the
targets.

## Dataset

| Member | Value |
| --- | --- |
| Format | `urn:opentlv:corpus:standard:ber`, rule set `framing` |
| Request | `decode`, `strict`, `sequence` |
| Cases | 150 active cases with 150 checks, `ber.framing.000001` to `ber.framing.000150` |
| Expected results | 67 acceptances and 83 rejections |
| Lifecycle | No events. A new case is active without an event |
| Digest of the reviewed definitions | `sha256:398763612badc850a16f812c8c116cf52c87b1955765349b7d94755def33ba53` |

The digest is that of the output of this command, which lists the
[definition digest](test-case-contract.md#definition-digest) and the path of each case:

```sh
python scripts/integrity.py digest $(seq -f 'ber/cases/ber.framing.%06g.json' 1 150) | tr -d '\r' | sha256sum
```

It identifies the reviewed cases in any revision that contains them. Each case has one input
and one check, `<case ID>/decode`. All 150 inputs are distinct, and the longest one has
65,541 octets. The cases cite all 24 clauses of the request.

## Targets

All serials belong to `ber.framing`. Every target has at least the number of cases that the
matrix requires.

| Accepted | Case serials | Rejected | Case serials | Reason |
| --- | --- | --- | --- | --- |
| A1 Empty input | 1 | B1 Incomplete identifier | 68–76 | `truncated.header.tag` |
| A2 Adjacent elements | 2–4 | B2 Non-minimal identifier | 77–89 | `malformed.tag.non-minimal` |
| A3 Classes and forms | 5–12 | B3 Reserved tag | 90–97 | `malformed.tag.reserved` |
| A4 Tag number 0 | 13–18 | B4 Incomplete length | 98–109 | `truncated.header.length` |
| A5 Tag number transitions | 19–30 | B5 First length octet `ff` | 110–112 | `malformed.length.reserved` |
| A6 Large tag numbers | 31–34 | B6 Indefinite primitive element | 113–118 | `malformed.length.indefinite-primitive` |
| A7 Short lengths | 35–37 | B7 Contents one octet short | 119–130 | `truncated.value` |
| A8 Shortest long lengths | 38–42 | B8 Large lengths | 131–136 | `truncated.value` |
| A9 Longer lengths than necessary | 43–47 | B9 Missing end-of-contents octets | 137–141 | `truncated.end-of-contents` |
| A10 Opaque definite contents | 48–52 | B10 Malformed end-of-contents octets | 142–146 | `malformed.end-of-contents` |
| A11 Indefinite form | 53–55 | B11 Several defects | 147–150 | The first one in wire order |
| A12 Zero octets that end nothing | 56–58 | | | |
| A13 Nested indefinite elements | 59–62 | | | |
| A14 Definite constructed child | 63, 64 | | | |
| A15 Adjacent elements of both forms | 65–67 | | | |

B8 has one case more than the matrix requires: the length 2^31, which a signed 32-bit
integer cannot hold.

In B2 except case 89, in B3, B5, and B6, and in case 145 of B10, the input is complete apart
from the one defect. A decoder that ignores the defect therefore accepts the input or
continues after it. In the rejected cases for the lengths 2^31, 2^32, 2^63, and 2^64, no
octet follows the length, so a decoder that reads it as zero accepts the input.

### Flat and structural validity

Case 50 has the input `30 03 04 02 aa`. The outer element has its three content octets, so
the flat decode accepts it. Its child states two content octets, and only one is left, so the
[structural decode](../ber/structural-decode.md) rejects it, as case 332 expects (#130).
Cases 51, 52, 63, and 64 also have definite contents that the flat decode must not examine.

A pass of these cases is no evidence of structural validation. The indefinite form is read
through its children only to find the end of the element.

## Exclusions

The matrix lists the [exclusions](ber-coverage-matrix.md#exclusions) with their reasons. None
was added.

## What the cases cannot show

- **Reasons.** The verdict of a rejection depends only on the outcome. A decoder that rejects
  every defect with a wrong reason passes, and the reason match is reported separately.
- **Original length octets.** The result does not contain them.
- **Longer contents and deeper nesting.** No accepted element has more than 65,536 content
  octets, and no input more than 32 open elements.
- **Implementation or adapter.** If an adapter derives `length_form` or `identifier` from
  the input, the result is also evidence about the adapter.
- **Other requests.** A pass never establishes the structural decode, an encode, a lookup, or
  a round trip.

## Review

No implementation was used to write or change an expectation.

| Area | Result |
| --- | --- |
| Expectations | The input and result of each case were written from the contract. A separately written decoder, which read only the case files, derived the same result and reason for all 150 checks |
| Rationales | Each rationale names exactly the clauses that its check cites |
| Fault detection | See [below](#deliberate-faults) |
| Fixed TLV | Its cases, requests, and digests are unchanged |
| Inputs | All inputs are synthetic and were written for the Corpus |

The oracle records are `self-reviewed`, because their only reviewer is the author. The second
derivation is a separate calculation and not an approval by another person.

### Deliberate faults

The separate decoder was run with one error at a time. Each number is the count of checks
with a wrong verdict, of 150. A wrong reason alone is not counted.

| Error | Checks |
| --- | ---: |
| Returns only the first element, or the elements before a defect | 28, 22 |
| Keeps only the last of equal identifiers, or sorts the elements | 2, 4 |
| Returns only the first identifier octet | 14 |
| Reads at most one or two digits of a tag number | 11, 7 |
| Accepts all non-minimal identifiers, or only the high form of the number 30 | 12, 3 |
| Accepts the reserved tag in both forms, or only in constructed form | 8, 3 |
| Rejects number 0 in every class | 7 |
| Reads `ff` as 127 count octets | 3 |
| Accepts the indefinite form of a primitive element | 6 |
| Reads `80` as the length 0, or rejects the indefinite form | 18, 15 |
| Accepts incomplete count octets | 4 |
| Reads the count octets in the opposite order | 6 |
| Requires the shortest length | 6 |
| Keeps only the low 8, 16, 32, or 64 bits of a length | 7, 5, 3, 1 |
| Takes a negative 32-bit or 64-bit length as zero | 1, 1 |
| Cuts the contents at the end of the input | 15 |
| Examines the contents of definite constructed elements | 4 |
| Ends the indefinite form at the first `00 00` | 13 |
| Accepts missing end-of-contents octets | 4 |
| Takes one octet `00`, or `00` with any octet, as the end | 18, 4 |
| Adds the end-of-contents octets to the contents, or does not consume them | 15, 15 |
| Reports every length as definite | 15 |
| Rejects the empty input | 1 |

A first run showed that a decoder that takes `00` with any octet as the end failed no check.
The inputs of cases 142 to 144 and 146 were therefore shortened, so that such a decoder
accepts them. These decoders are not an oracle and are not part of the repository.

## Observations of implementations

Before the merge, two implementations were run locally on the reviewed definitions. The
observations only corroborate the expectations, and none was changed because of them.

| Implementation | Observation |
| --- | --- |
| OpenTLV Library, commit `dfba994a9a36b854ab4b285168638d75ca6c28ee`, through OpenTLV Probe, commit `45acf36b596d3ef0c4b5e8357dbc1f8d72c0750f` | A temporary adapter declared only this request. All 150 checks were judged and passed. The 1,596 Fixed TLV checks were unsupported and not credited. The adapter raised the identifier limit from 11 to 1,024 octets and kept the depth limit of 32 |
| OpenSSL 3.5.5, function `ASN1_get_object` | The function reads one header, and a separate loop found the elements. The outcome and contents agree in 121 cases and differ in 29 |

The 29 differences were reviewed again with the contract and do not change an expectation:

| Cases | OpenSSL | Contract |
| --- | --- | --- |
| 31–34 | Rejects tag numbers that its integer type cannot hold | `identifier.high` has no upper limit |
| 43 | Rejects `04 81 00` at the end of the input | `length.long` permits the length 0 in one count octet |
| 77–88 | Accepts non-minimal identifiers | `identifier.low`, `identifier.high` |
| 90–97, 145 | Accepts the number 0 of the universal class as an element. The caller has to recognize end-of-contents octets | `identifier.reserved`, `end-of-contents.match` |
| 110–112 | Reads `ff` as 127 count octets | `length.reserved` |

### Pinned run

These observations are not the first pinned conformance run. That run needs a merged Corpus
commit with these cases and a TestLab adapter that declares this request. TestLab owns the
adapter, the run, and its report, which has to name the Corpus, Probe, TestLab, and Library
commits, and to list unsupported checks separately. The
[coverage audit](ber-coverage-audit.md#pinned-run) (#133) tracks this evidence.
