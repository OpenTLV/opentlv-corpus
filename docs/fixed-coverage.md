<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Fixed TLV coverage

**Status.** This record describes its pinned revision, which has the numbered layout.
Edition numbers, numbered identities, and definition digests below are those of the
pin. The [table of requests](../fixed/README.md#identity-and-requests) shows what each
edition is called now, and the [migration guide](migration-0.3.0.md) how to find the
current digests. The cases, their IDs, and their expected results did not change.

## Final dataset

The [pinned corpus revision] is `7c1686b1d962d55720100dcf086814145964f875`,
the merge of #53 and the revision [reviewed](#collection-review) in #46. Its
410 active cases cover [Fixed TLV edition 1](../fixed/README.md) under the
`flat` rules. All serials below belong to `fixed.flat`. Each case has one
check named `<case ID>/decode`, requesting strict sequence decoding.

| Selection at the pin | Cases and checks | Expected accept | Expected reject |
| --- | ---: | ---: | ---: |
| [Initial cases](#initial-cases), 1–18 | 18 | 11 | 7 |
| [Configuration matrix](#configuration-matrix), 19–274 | 256 | 256 | 0 |
| [Boundary and malformed inputs](#boundary-and-malformed-inputs), 275–282 | 8 | 1 | 7 |
| [Valid-input extension](#valid-input-extension), 283–331 | 49 | 49 | 0 |
| [Rejected-input extension](#rejected-input-extension), 332–410 | 79 | 0 | 79 |
| Total | 410 | 317 | 93 |

Of the 93 rejected inputs, 14 end inside a tag, 16 inside a length and 63
inside a value. Cases 1 to 282 are the dataset of release v0.2.0 and are
unchanged. The lifecycle log has no events, so every case is active with its
definition at this pin. All cases record a self-reviewed oracle. Examples and
schema fixtures are outside this selection.

## Coverage summary

Each measure has its own denominator, and none of them implies another. The
[coverage targets](fixed-coverage-targets.md) define the measures and the
conditions of each target.

| Measure | Result at the pin |
| --- | --- |
| Clauses cited by at least one case | 14/14 |
| Configuration spellings | 256/256 |
| Distinct data interpretations | 225/225 |
| Valid-input targets | V1 2/2, V2 60/60, V3 60/60, V4 5/5, V5 1/1, V6 19/19 |
| Rejected-input targets | R1 13/13, R2 15/15, R3 6/6, R4 15/15, R5 14/14, R6 15/15, R7 15/15 |

These counts describe the case definitions. Results of running the checks are
recorded separately in [execution evidence](#execution-evidence).

Every target is met, so no gap in the targets needs a justification. The
[limits](#validation-and-limits) describe what the targets leave out.

## Initial cases

A configuration is written as tag width and byte order, then length width
and byte order, with BE for big-endian and LE for little-endian, as in the
[contract examples](../fixed/README.md#examples). Input octets are spaced by
field for reading. Every case has one assertion, `decode`, with the request
`decode`, `strict`, `sequence`.

| Case | Configuration | Input | Expected result |
| --- | --- | --- | --- |
| `fixed.flat.000001` | 1 BE, 1 BE | (empty) | Accept, no elements |
| `fixed.flat.000002` | 1 BE, 1 BE | `2a 03 a1b2c3` | Accept: `2a`/`a1b2c3` |
| `fixed.flat.000003` | 2 BE, 2 BE | `0102 0002 aabb` `0304 0001 cc` `0506 0003 ddeeff` | Accept: `0102`/`aabb`, `0304`/`cc`, `0506`/`ddeeff` |
| `fixed.flat.000004` | 1 BE, 1 BE | `10 01 aa` `10 01 bb` `20 01 cc` `10 01 dd` | Accept: `10`/`aa`, `10`/`bb`, `20`/`cc`, `10`/`dd` |
| `fixed.flat.000005` | 2 BE, 2 BE | `abcd 0000` | Accept: `abcd`/(empty) |
| `fixed.flat.000006` | 1 BE, 1 BE | `01 00` `02 02 eeff` `03 00` | Accept: `01`/(empty), `02`/`eeff`, `03`/(empty) |
| `fixed.flat.000007` | 1 BE, 1 BE | `10 01 aa` `00 00` `20 01 bb` | Accept: `10`/`aa`, `00`/(empty), `20`/`bb` |
| `fixed.flat.000008` | 2 LE, 2 BE | `3412 0003 aabbcc` | Accept: `1234`/`aabbcc` |
| `fixed.flat.000009` | 2 BE, 2 LE | `1234 0300 aabbcc` | Accept: `1234`/`aabbcc` |
| `fixed.flat.000010` | 4 LE, 8 LE | `78563412 0200000000000000 beef` | Accept: `12345678`/`beef` |
| `fixed.flat.000011` | 8 LE, 2 BE | `efcdab8967452301 0001 5a` | Accept: `0123456789abcdef`/`5a` |
| `fixed.flat.000012` | 4 BE, 1 BE | `123456` | Reject, `truncated.header.tag` |
| `fixed.flat.000013` | 2 BE, 1 BE | `1234 01 ab` `56` | Reject, `truncated.header.tag` |
| `fixed.flat.000014` | 1 BE, 1 BE | `10 01 ab` `20` | Reject, `truncated.header.length` |
| `fixed.flat.000015` | 2 BE, 4 BE | `1234 0000` | Reject, `truncated.header.length` |
| `fixed.flat.000016` | 1 BE, 1 BE | `10 01 ab` `30 02 cd` | Reject, `truncated.value` |
| `fixed.flat.000017` | 2 BE, 2 BE | `1234 0003` | Reject, `truncated.value` |
| `fixed.flat.000018` | 1 BE, 2 LE | `10 0001 aa` | Reject, `truncated.value` |

Eleven cases expect an acceptance and seven a rejection. Every expected
rejection names a leaf reason, and both kinds of header truncation and the
value truncation are each reached at the first element and after a complete
element.

## Scenarios

This table covers the initial cases. The extensions list the scenarios that
they add.

| Scenario | Cases |
| --- | --- |
| Empty input | `fixed.flat.000001` |
| A single element | `fixed.flat.000002`, `fixed.flat.000005`, `fixed.flat.000008` to `fixed.flat.000011` |
| Multiple elements | `fixed.flat.000003`, `fixed.flat.000004`, `fixed.flat.000006`, `fixed.flat.000007` |
| Repeated tags, consecutive and separated | `fixed.flat.000004` |
| A zero-length value, alone, first, in the middle, and last | `fixed.flat.000005`, `fixed.flat.000006`, `fixed.flat.000007` |
| A zero tag with an empty value, which is not a terminator | `fixed.flat.000007` |
| Independent tag and length byte orders | `fixed.flat.000003`, `fixed.flat.000008` to `fixed.flat.000011`, `fixed.flat.000018` |
| Truncation in the tag field | `fixed.flat.000012`, `fixed.flat.000013` |
| Truncation in the length field | `fixed.flat.000014`, `fixed.flat.000015` |
| Truncation in the value | `fixed.flat.000016`, `fixed.flat.000017`, `fixed.flat.000018` |

The byte-order cases use multi-octet fields whose octets differ, so reading
any of their multi-octet fields in the other byte order gives a different
result: another tag, or a length that exceeds the remaining input. In
`fixed.flat.000018`, the other byte order would accept the input. The cases
cover all four pairs of tag and length byte orders:

| Tag, length | Cases |
| --- | --- |
| BE, BE | `fixed.flat.000003` |
| LE, BE | `fixed.flat.000008`, `fixed.flat.000011` |
| BE, LE | `fixed.flat.000009`, `fixed.flat.000018` |
| LE, LE | `fixed.flat.000010` |

## Clause matrix

All 14 registered clauses of edition 1 appear in the assertions at the pin.
The table gives the serials that explicitly cite each clause.

| Clause | Cases 1–282 | Valid-input extension | Rejected-input extension |
| --- | --- | --- | --- |
| `configuration.tag` | 8–11, 19–274 | 284–311 | 332–342 |
| `configuration.length` | 8–11, 18–274, 279–282 | 284–297, 318–331 | 343–382, 384–397, 399–410 |
| `element.layout` | 2, 12–15, 276–278 | 284–297, 312 | 332–355 |
| `element.tag` | 2–3, 7–11, 19–275 | 284–311, 313 | — |
| `element.length` | 2–3, 5, 8–11, 17–282 | 284–297, 314–331 | 356–410 |
| `element.value` | 2, 5–7, 16–17, 19–274 | 284–297, 313–331 | — |
| `sequence.layout` | 3–4, 6–7, 13–14, 16, 275–278 | 284–313 | — |
| `sequence.empty` | 1 | 283 | — |
| `decode.subject` | 3, 13, 16, 276–278 | 312–313 | — |
| `decode.accept` | 1–7, 19–275 | 283–331 | — |
| `decode.reject` | 12–18, 276–282 | — | 332–410 |
| `representation.octets` | 2, 5–6 | 314 | — |
| `representation.tag` | 8–11, 19–275 | 284–311 | — |
| `representation.result` | 1–2, 4, 13, 16, 276–278 | 283 | — |

A case cites the clauses that justify its expectation, not every clause
that a decoder applies. For example, every accepted case relies on
`representation.tag`, but only the cases where the tag byte order or width
matters cite it.

## Initial snapshot

The initial snapshot for the first test execution, [Probe #16] with stub
adapters and [TestLab #21] with the native OpenTLV adapter, is:

- **Revision.** The reviewed merge commit of #35 on `main`,
  `07e8541618ca216a83d4c7d995eadf5e58291cbb`. A test execution
  configuration pins this full commit SHA, not a branch or a release tag.
  The snapshot is the content of that commit; later commits can add or
  revise cases without changing it. No Corpus release is published for
  this snapshot: the next release follows once the integrated Corpus,
  Probe, and TestLab solution is verified as a whole.
- **Selection.** Every active conformance case: `fixed.flat.000001` through
  `fixed.flat.000018`, with the 18 checks `fixed.flat.000001/decode`
  through `fixed.flat.000018/decode`. The conformance lifecycle log has no
  events, so every case is active, and the default selection of active
  cases selects all of them.
- **Definitions.** Each case is identified by its ID and its definition
  digest, which a consumer computes from the case file at the pinned
  revision as the [definition digest](test-case-contract.md#definition-digest)
  defines. With no lifecycle events, that digest is each case's current
  digest.

The [digest vectors](test-case-contract.md#digest-vectors) and the
[example collection](../examples/README.md), with its
[lifecycle log](../examples/lifecycle.json), are part of the same commit.
A consumer can test its digest computation and lifecycle projection against
them. They are never conformance data: the `example.case` namespace belongs
to the example collection, and its results are never conformance evidence.

## Configuration matrix

Cases `fixed.flat.000019` through `fixed.flat.000274` each exercise one
configuration spelling with a single complete element. For each tag width
from 1 through 8, the length width runs from 1 through 8. Each pair of
widths has four consecutive cases in BE/BE, BE/LE, LE/BE, LE/LE order
(tag first). Select the matrix by the `configuration-matrix` tag.

The expected tag retains its full width, including a leading zero in every
multi-octet tag. Reversing any multi-octet tag changes the integer.
The length is six in every case. Reversing any multi-octet length makes
it exceed the remaining six octets. The expected value is the literal
`0000ff0200ff`, including both zero and all-ones octets. Although these
bytes themselves form two elements in a one-octet tag and length format,
`element.value` requires the entire value to be returned verbatim.

Each field has 16 spellings (eight widths in two orders) and 15 data
interpretations (one single-octet interpretation and 14 multi-octet ones).
The audit enumerated the 16 × 16 spelling combinations and matched each
to exactly one matrix case using its normative configuration.

Rows below identify the tag interpretation and columns identify the length
interpretation. The number gives the width in octets. B and L mean big- and
little-endian. At width 1 the two orders share a cell. Within a cell,
serials are in tag order first, then length order, with BE before LE.
For example, cases 23 and 25 share a two-octet BE length and differ only
in the spelling of their one-octet tag.

| Tag / length | 1 | 2B | 2L | 3B | 3L | 4B | 4L | 5B | 5L | 6B | 6L | 7B | 7L | 8B | 8L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 19, 20, 21, 22 | 23, 25 | 24, 26 | 27, 29 | 28, 30 | 31, 33 | 32, 34 | 35, 37 | 36, 38 | 39, 41 | 40, 42 | 43, 45 | 44, 46 | 47, 49 | 48, 50 |
| 2B | 51, 52 | 55 | 56 | 59 | 60 | 63 | 64 | 67 | 68 | 71 | 72 | 75 | 76 | 79 | 80 |
| 2L | 53, 54 | 57 | 58 | 61 | 62 | 65 | 66 | 69 | 70 | 73 | 74 | 77 | 78 | 81 | 82 |
| 3B | 83, 84 | 87 | 88 | 91 | 92 | 95 | 96 | 99 | 100 | 103 | 104 | 107 | 108 | 111 | 112 |
| 3L | 85, 86 | 89 | 90 | 93 | 94 | 97 | 98 | 101 | 102 | 105 | 106 | 109 | 110 | 113 | 114 |
| 4B | 115, 116 | 119 | 120 | 123 | 124 | 127 | 128 | 131 | 132 | 135 | 136 | 139 | 140 | 143 | 144 |
| 4L | 117, 118 | 121 | 122 | 125 | 126 | 129 | 130 | 133 | 134 | 137 | 138 | 141 | 142 | 145 | 146 |
| 5B | 147, 148 | 151 | 152 | 155 | 156 | 159 | 160 | 163 | 164 | 167 | 168 | 171 | 172 | 175 | 176 |
| 5L | 149, 150 | 153 | 154 | 157 | 158 | 161 | 162 | 165 | 166 | 169 | 170 | 173 | 174 | 177 | 178 |
| 6B | 179, 180 | 183 | 184 | 187 | 188 | 191 | 192 | 195 | 196 | 199 | 200 | 203 | 204 | 207 | 208 |
| 6L | 181, 182 | 185 | 186 | 189 | 190 | 193 | 194 | 197 | 198 | 201 | 202 | 205 | 206 | 209 | 210 |
| 7B | 211, 212 | 215 | 216 | 219 | 220 | 223 | 224 | 227 | 228 | 231 | 232 | 235 | 236 | 239 | 240 |
| 7L | 213, 214 | 217 | 218 | 221 | 222 | 225 | 226 | 229 | 230 | 233 | 234 | 237 | 238 | 241 | 242 |
| 8B | 243, 244 | 247 | 248 | 251 | 252 | 255 | 256 | 259 | 260 | 263 | 264 | 267 | 268 | 271 | 272 |
| 8L | 245, 246 | 249 | 250 | 253 | 254 | 257 | 258 | 261 | 262 | 265 | 266 | 269 | 270 | 273 | 274 |

The 15 × 15 cells contain 196 singletons, 28 pairs and one quartet.
To check the links, the audit grouped the cases by configuration with byte
order ignored only at width 1. For each member, `informative.related`
matched the sorted list of every other ID in its cell. There are 56 directed
links in the pairs and 12 in the quartet. Exactly those 60 cases carry
`byte-order-spelling`. All members of each cell have identical input octets,
requests and expected results, including the complete four-way comparison
for cases 19–22.

## Boundary and malformed inputs

| Case serial | Wire condition | Expected strict decode |
| --- | --- | --- |
| 275 | Four eight-octet little-endian tags with empty values | Accept 0, 2^63 − 1, 2^63 and 2^64 − 1 in order, each as 16 hexadecimal digits |
| 276 | Two complete elements, then one octet of a two-octet tag | Reject with `truncated.header.tag` |
| 277 | Same prefix, then a complete tag and one octet of a two-octet length | Reject with `truncated.header.length` |
| 278 | Same prefix, then a complete header declaring two octets and only one value octet | Reject with `truncated.value` |
| 279 | Eight-octet BE length of 2^32 | Reject with `truncated.value` |
| 280 | Eight-octet LE length of 2^63 | Reject with `truncated.value` |
| 281, 282 | Eight-octet length of 2^64 − 1, BE and LE respectively | Reject with `truncated.value` |

Cases 279 through 282 each contain just 11 input octets. Comparing the
declared length with the one remaining octet establishes the rejection.
The cases require no value allocation proportional to the declared length.

## Validation and limits

The [collection review](#collection-review) records how the expectations,
identities and history were checked. The pinned revision also passed
[Quality] and [Workflow analyzers] on GitHub.

Meeting the targets does not mean that every possible input is tested:

- Behavior is tested in representative configurations, not in all 225
  interpretations. The targets give the [reason for each
  exclusion](fixed-coverage-targets.md#exclusions).
- The longest accepted value has 258 octets, the longest sequence has 257
  elements and the largest input has 771 octets. Larger declared lengths are
  tested only as rejections of short inputs.
- Implementation resource limits, encoding, round trips, keyed lookup and
  lenient decoding are outside this dataset. Keyed lookup has its own edition
  and [cases](keyed-lookup-coverage.md). Strict encoding is proposed in #51
  and round trips in #52.

## Valid-input extension

Cases `fixed.flat.000283` through `fixed.flat.000331` were added after
release v0.2.0. All 49 are accepted inputs that
meet the [valid-input targets](fixed-coverage-targets.md#valid-inputs-44).
B, L and `1` are used as in the
[configuration matrix](#configuration-matrix).

| Target | Case serial | Input |
| --- | --- | --- |
| V1 | 283 | Empty, 8B / 8B |
| V2 | 284–297 | Four elements for each [representative pair](fixed-coverage-targets.md#selection-rules) except 1 / 1, in the order of that table |
| V3 | 298–311 | Tags 0, 2^(8*w* − 1) − 1, 2^(8*w* − 1) and 2^(8*w*) − 1 for each tag interpretation except 8L, in the order 1, 2B, 2L to 7L, 8B |
| V4 | 312, 313 | 2 and 257 elements |
| V5 | 314 | A 256-octet value with every octet from `00` to `ff` |
| V6 | 315–317 | Lengths 127, 128 and 255 in a one-octet field |
| V6 | 318–331 | Length 258 for each multi-octet length interpretation, in the order 2B, 2L to 8B, 8L |

The remaining conditions of these targets are met by earlier cases:

| Target | Conditions | Earlier case serials |
| --- | --- | --- |
| V1 | Widths 1 / 1 | 1 |
| V2 | Pair 1 / 1 | 4, 6 |
| V3 | Interpretation 8L | 275 |
| V4 | 0, 1 and 3 elements | 1, 2, 3 |
| V6 | Lengths 0 and 1 at width 1 | 4, 6 |

With both groups, every valid-input condition is met. The largest input has
771 octets.

## Rejected-input extension

Cases `fixed.flat.000332` through `fixed.flat.000410` were also added after
release v0.2.0. All 79 are rejected inputs that meet
the [rejected-input targets](fixed-coverage-targets.md#rejected-inputs-45).
Each input ends inside its first element. The field that is not under test
has one octet.

| Target | Case serial | Input | Reason |
| --- | --- | --- | --- |
| R1 | 332–342 | 1 octet (L) and *w* − 1 octets (B) of the tag field, for widths 3 to 8 | `truncated.header.tag` |
| R2 | 343–355 | 0 octets (L) and *w* − 1 octets (B) of the length field, for widths 2 to 8 | `truncated.header.length` |
| R4 | 356–368 | Length 3 with 2 octets available, for 2L, then 3B, 3L to 8B, 8L | `truncated.value` |
| R5 | 369–382 | Length 2^(8(*w* − 1)) with no octet available, for 2B, 2L to 8B, 8L | `truncated.value` |
| R6 | 383–397 | Length 2^(8*w* − 1) with no octet available, for 1, then 2B, 2L to 8B, 8L | `truncated.value` |
| R7 | 398–410 | Length 2^(8*w*) − 1 with 1 octet available, for 1, then 2B, 2L to 7B, 7L | `truncated.value` |

The R1 and R2 rows leave out the conditions that earlier cases meet. In R2,
the octets present in an incomplete length field are all zero, so a decoder
that pads the field with zero reads a length of zero and accepts the input.

The remaining conditions of these targets are met by earlier cases:

| Target | Conditions | Earlier case serials |
| --- | --- | --- |
| R1 | 1 octet at width 2, 3 octets at width 4 | 13, 12 |
| R2 | 0 octets at width 1, 1 octet at width 2 | 14, 277 |
| R3 | Each leaf reason at the first element | 12, 15, 17 |
| R3 | Each leaf reason after a complete element | 13, 14, 16 |
| R4 | Interpretations 1 and 2B | 16, 278 |
| R7 | Interpretations 8B and 8L | 281, 282 |

With both groups, every rejected-input condition is met. The largest input
has 11 octets, and no case needs memory in proportion to its declared length.

## Collection review

The review of #46 covered the 410 active cases at
`7c1686b1d962d55720100dcf086814145964f875`, the merge of #53. It read the
definition, clauses and rationale of all 128 cases added after v0.2.0 and
checked the whole collection with a decoder written only from
[edition 1](../fixed/README.md). It found no discrepancies.

| Area | Result |
| --- | --- |
| Expectations | All 410 results match: 317 accepted and 93 rejected. Encoding the expected elements of each accepted case gives its input |
| Rationales | In each of the 128 new cases, the rationale refers to exactly the cited clauses, and its field values and rejection reason match the input |
| Equivalence groups | The only cases with the same interpretation and input are the 28 pairs and one quartet of the matrix. Their expected results are equal and their `related` lists are complete. No new case repeats a subject |
| Identities | Serials 1 to 410 are contiguous and equal the registry high-water mark. Case IDs and definition digests are distinct |
| Digests | A separate implementation of the [definition digest](test-case-contract.md#definition-digest) agrees with `scripts/integrity.py` for every case |
| History | The 282 cases of v0.2.0 are unchanged, and no definition changed after its case was merged. The lifecycle log has no events. In the registry, only the high-water mark changed |
| Targets | Every condition of V1 to V6 and R1 to R7 is met |

The oracle records stay `self-reviewed`, because their only reviewer is the
author of the cases. The review checked the case definitions and is not
execution evidence.

## Execution evidence

The reviewed dataset was run through Probe with the native OpenTLV adapter of
TestLab. This is evidence for one adapter and library at the revisions below,
not a property of the cases.

| Component | Revision |
| --- | --- |
| Corpus | `7c1686b1d962d55720100dcf086814145964f875`, default selection of active conformance cases |
| Probe | 0.1.0, `e216e60f4790777e44b1ae5d013dd9c90da312bf`, protocol 1, report schema 2 |
| TestLab | v0.2.0, `4df6e1d365b73666fea8c0e2f13b3bdcfe1b3a0e`, native `opentlv-adapter` |
| OpenTLV | 0.2.0, `63cde84f5b7f7f45785e29eff58e30c5bb7caf4c`, release archive |
| Environment | Local run on 2026-12-28, Linux x86-64, GCC 15.2.0, CMake 4.2.3, Python 3.14.4 |

| Selected | Judged | Passed | Failed | Unsupported | Not applicable | Errors |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 410 | 410 | 410 | 0 | 0 | 0 | 0 |

- **Observations.** All 317 accepted element sequences and all 93 rejection
  reasons equal the case definitions.
- **Discrepancies.** There were none to triage. No known-defect declaration
  was used.
- **Capabilities.** The adapter declares every configuration of the `flat`
  rules for strict sequence decoding, so no check was unsupported.
- **Method.** The run followed the [TestLab execution guide] in a clean clone.
  The adapter was built from the unchanged TestLab revision. The Corpus commit
  in `pins.json` was then changed to the pin, and no other file was changed.
  The TestLab pin check and evidence check passed.
- **Report.** The report is not published. Its SHA-256 is
  `80111388a320604ab6f698e4ad9cd2963617fcf106bf7173f98fa02932b6a5ed`.

TestLab v0.2.0 itself pins the 282 cases of Corpus v0.2.0, so its hosted runs
and retained reports do not cover cases 283 to 410. Hosted evidence for them
needs a pin update in TestLab. The external library adapters were not run on
this dataset.

[pinned corpus revision]: https://github.com/OpenTLV/opentlv-corpus/tree/7c1686b1d962d55720100dcf086814145964f875
[Quality]: https://github.com/OpenTLV/opentlv-corpus/actions/runs/52299301196
[Workflow analyzers]: https://github.com/OpenTLV/opentlv-corpus/actions/runs/52299301308
[Probe #16]: https://github.com/OpenTLV/opentlv-probe/issues/16
[TestLab execution guide]: https://github.com/OpenTLV/opentlv-testlab/blob/4df6e1d365b73666fea8c0e2f13b3bdcfe1b3a0e/docs/fixed-execution.md
[TestLab #21]: https://github.com/OpenTLV/opentlv-testlab/issues/21
