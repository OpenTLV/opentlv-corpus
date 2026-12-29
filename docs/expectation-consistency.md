<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Expectation consistency

Several requests of a format describe the same data from different sides. A decode
lists the elements of some octets, a lookup selects from the same elements, and
an encode produces the same octets. Their expected results are written
separately, so two of them can contradict each other.

This document defines when two expectations are compared, what is compared, and
how the outcome is reported. It specifies a contributor check of this
repository. It is not part of the
[Fixed TLV](../fixed/README.md) or [BER-TLV contract](../ber/README.md), changes no
expected result, and requires nothing of consumers, Probe, or adapters.

The relations are defined here (#113), and `scripts/consistency.py` implements all
of them (#114, #115). The relation of the two BER-TLV decodes was added in #130, and
those of the BER-TLV encodes and round trips in #131, and those of the BER-TLV lookups in #139. A
pre-commit hook and CI run it (#116), as
[described below](#hook-and-ci).

## Command

Run the check from the repository root with the contributor environment active:

```sh
python scripts/consistency.py
```

It reads the working tree: tracked files and untracked files that Git does not
ignore. It prints the numbers of cases and checks, each relation with its
[counts](#counts) and [status](#status), the subjects of each request, the
unclassified checks, the [contradictions](#contradictions), and a summary. With
`--unmatched`, it also lists the check IDs of every unmatched subject.

The exit status is 0 without contradictions, 1 with contradictions, and 2 if the
check cannot run. The [collection rules](integrity.md#collection-rules) run
first. If one fails, its findings are printed, nothing is compared, and the exit
status is 2. The schema hooks do not run, so run them as well.

A contradiction is one line. Each check ID is followed by what the check states:

```text
decode-lookup.strict.last: consistency.value at selected[0]: test.flat.000001/decode has "ab" (derived), test.flat.000002/lookup-last has "cd"
```

### Hook and CI

| Where | What runs | Output |
| --- | --- | --- |
| Local | The `consistency` hook, on every commit after `pre-commit install`, and in `pre-commit run --all-files` | Only if it fails |
| CI | The same hook, in the required [`quality` job](ci.md#quality) | Only if it fails |
| CI | The [consistency counts](ci.md#consistency-counts) step of the same job | Always |

The hook always reads the whole collection, not only the changed files, because
the counterpart of a changed case can be in any other file. The check needs only
Python and Git. It runs no TLV implementation, adapter, or Probe, and makes no
network requests.

### Tests

`tests/test_consistency.py` tests the check with synthetic cases, whose expected
results were written by hand. The `integrity-tests` hook runs them. They never read
the conformance cases, so they also cover relations that have few pairs or none in
the [baseline](#baseline):

- **Positive control.** A collection of 39 cases has a pair in every relation,
  including `repeated-subject`, and no contradiction.
- **One altered expectation at a time.** 49 variants of this collection each change
  the expected result of one case. For each variant, the test states every
  contradiction with its relation, both checks, code, and location, and the command
  has to fail. Together, the variants alter every request, and cover every
  relation and every code.
- **Negative controls.** Other titles, tags, and related cases
  change nothing. Another spelling of the configuration gives fewer pairs and no
  contradiction.
- **Order.** The report stays the same if the cases are read in another order.

## What a comparison shows

- **A contradiction is a defect.** The contracts permit no two expectations that
  break a relation, so at least one of the two is wrong. The comparison does not
  show which one.
- **Agreement is not proof.** Two matching expectations can both be wrong, for
  example because they were derived with the same mistake. Agreement is never
  cited as an oracle, never replaces a review, and never counts as coverage of a
  clause.
- **No counterpart is a gap.** An expectation that nothing is compared with is
  neither confirmed nor doubted. It is counted and never fails the check.
- **Nothing is rewritten.** The check reads the collection and never changes a
  file or proposes an expected result. A contradiction is resolved by deriving
  both results again from the contract. The wrong one is corrected or withdrawn
  under the [lifecycle rules](test-case-contract.md#lifecycle). An expectation is
  never changed only to match its counterpart.

## Compared checks

The check compares expectations of the active cases of the conformance
collection. Each assertion is one check, with the
[check ID](test-case-contract.md#assertions) `<case-id>/<assertion-key>`.

- **Active only.** The status is that of the
  [lifecycle projection](test-case-contract.md#projection-and-historical-results).
  Deprecated and invalid cases are not compared, and their number is reported.
- **No examples.** The cases in `examples/` illustrate the format. They are never
  a counterpart.
- **Valid documents only.** The schema hooks and the
  [collection rules](integrity.md#collection-rules) pass first. If a case cannot
  be read, the run ends with an error and reports no counts, because counts of a
  part of the collection would be misleading.

### Request descriptors

A check is classified by its *request descriptor* alone:

| Part | Source | Example |
| --- | --- | --- |
| Format | The format that `normative.standard` names: `fixed` or `ber` | `fixed` |
| Rule set | `normative.standard.rules`: `flat` or `framing` | `flat` |
| Operation, strictness, view | `request` of the assertion | `lookup`, `strict`, `any` |

The digest of a case and the identity of its schema are not part of the descriptor.
The [transition](release-scoped-contract.md#transition) to one current schema for each
format therefore changed no descriptor, relation, or identifier. It kept every case
and expected result, so all counts of the [baseline](#baseline) stay the same.

In the script, one statement of `read_checks` reads the format from
`normative.standard`.

A descriptor has one meaning. A request with another meaning needs another
descriptor before its expectations can be compared.

### Subjects

A check has one *subject*, which consists of these members of its case:

| Operation | Subject |
| --- | --- |
| `decode`, `decode-encode` | Configuration, `input.octets` |
| `lookup` | Configuration, `input.octets`, and `input.tag` or, for BER-TLV, `input.identifier` |
| `encode`, `encode-decode` | Configuration, `input.elements` |

- **Exact configuration.** The tag width, tag byte order, length width, and
  length byte order are compared as written. At a width of 1 octet, both byte
  orders describe the same field, but the two spellings are different subjects.
- **Exact input.** Octets and tags are compared as strings, and elements as an
  ordered list of tags and values. Every value has one representation, so nothing
  is normalized. The order of the members in a JSON object has no meaning.
- **Nothing else identifies a subject.** Serial numbers, their distance,
  assertion keys, titles, `tags`, `related`, and digests are never used, neither
  to find a pair nor to exclude one.

## Relations

A *relation* names two requests, the key that links their checks, and the
compared fields. Every pair of checks with the same key is compared. A relation
changes either the operation, the strictness, or, for some of BER-TLV, the view, and
never the format. `round-trip.ber.decode-encode.decode.sequence` changes the operation and the view, as
[explained below](#ber-tlv-encodes-and-round-trips). A report names the format of a request only for BER-TLV.

The order of the two sides is fixed, and a report always names the first side
first. It does not mean that the first side is right.

| Relation | First side | Second side |
| --- | --- | --- |
| `decode-lookup.<strictness>.<view>` | `decode`, `<strictness>`, `sequence` | `lookup`, `<strictness>`, `<view>` |
| `strictness.<operation>.<view>` | `<operation>`, `strict`, `<view>` | `<operation>`, `valid-input`, `<view>` |
| `inverse.<strictness>` | `decode`, `<strictness>`, `sequence` | `encode`, `<strictness>`, `sequence` |
| `round-trip.decode-encode.decode` | `decode`, `strict`, `sequence` | `decode-encode`, `strict`, `sequence` |
| `round-trip.decode-encode.encode` | `encode`, `strict`, `sequence` | `decode-encode`, `strict`, `sequence` |
| `round-trip.encode-decode.encode` | `encode`, `strict`, `sequence` | `encode-decode`, `strict`, `sequence` |
| `round-trip.encode-decode.decode` | `decode`, `strict`, `sequence` | `encode-decode`, `strict`, `sequence` |
| `view.decode.strict` | BER-TLV `decode`, `strict`, `sequence` | BER-TLV `decode`, `strict`, `tree` |
| `inverse.ber.<view>` | BER-TLV `decode`, `strict`, `<view>` | BER-TLV `encode`, `strict`, `<view>` |
| `round-trip.ber.decode-encode.decode.<view>` | BER-TLV `decode`, `strict`, `tree` | BER-TLV `decode-encode`, `strict`, `<view>` |
| `round-trip.ber.decode-encode.encode.<view>` | BER-TLV `encode`, `strict`, `<view>` | BER-TLV `decode-encode`, `strict`, `<view>` |
| `round-trip.ber.encode-decode.encode.<view>` | BER-TLV `encode`, `strict`, `<view>` | BER-TLV `encode-decode`, `strict`, `<view>` |
| `round-trip.ber.encode-decode.decode.<view>` | BER-TLV `decode`, `strict`, `<view>` | BER-TLV `encode-decode`, `strict`, `<view>` |
| `view.decode-encode.strict` | BER-TLV `decode-encode`, `strict`, `sequence` | BER-TLV `decode-encode`, `strict`, `tree` |
| `decode-lookup.ber.<view>` | BER-TLV `decode`, `strict`, `tree` | BER-TLV `lookup`, `strict`, `<view>` |
| `repeated-subject` | Any request | The same request |

The first seven rows are relations of Fixed TLV. The placeholders give 34 relations between different requests:

| Relation | Values | Number |
| --- | --- | ---: |
| `decode-lookup` | `strict` and `valid-input`, each with `first`, `last`, `any`, and `all` | 8 |
| `strictness` | `decode.sequence`, `encode.sequence`, and `lookup` with `first`, `last`, `any`, and `all` | 6 |
| `inverse` | `strict` and `valid-input` | 2 |
| `round-trip` | The four rows of Fixed TLV above | 4 |
| `view` | `decode.strict` and `decode-encode.strict` of BER-TLV | 2 |
| `inverse.ber` | `sequence` and `tree` | 2 |
| `round-trip.ber` | The four rows above, each with `sequence` and `tree` | 8 |
| `decode-lookup.ber` | `first` and `all` | 2 |

The names are stable. A relation keeps its name and meaning, and a name is never
used for another relation.

### Keys and fields

The configuration is part of every key. *Expected* means the member of the
accepted expected result. *Input* means the member of `input`.

| Relation | Key, besides the configuration | Compared fields |
| --- | --- | --- |
| `decode-lookup` | Input `octets` of both | The outcome, the reason, and the [projection](#projection-of-a-decode) of the expected `elements` with the expected `selected` |
| `strictness` | The whole input: `octets`, `octets` and `tag`, or `elements` | The outcome, and the expected `elements`, `octets`, or `selected` |
| `inverse` | Decode input `octets` = encode expected `octets`, or decode expected `elements` = encode input `elements` | The outcome, and the other of the two equalities |
| `round-trip.decode-encode.decode` | Input `octets` of both | The outcome, and the decode input `octets` with the round-trip expected `octets` |
| `round-trip.decode-encode.encode` | Encode expected `octets` = round-trip input `octets` | The expected `octets` of both |
| `round-trip.encode-decode.encode` | Input `elements` of both | The outcome, and the encode input `elements` with the round-trip expected `elements` |
| `round-trip.encode-decode.decode` | Decode expected `elements` = round-trip input `elements` | The expected `elements` of both |
| `view.decode.strict` | Input `octets` of both | [Below](#flat-and-structural-decodes) |
| `inverse.ber`, `round-trip.ber`, `view.decode-encode.strict` | [Below](#ber-tlv-encodes-and-round-trips) | [Below](#ber-tlv-encodes-and-round-trips) |
| `decode-lookup.ber` | Input `octets` of both | [Below](#ber-tlv-lookups) |
| `repeated-subject` | The whole input | The outcome, the reason, and the whole accepted result |

The rows without a comparison of the outcome need no such comparison: their key
uses an accepted result, and a round trip never expects a rejection.

These parts of an assertion are never compared: `key`, `clauses`,
`basis`, whether `expect` uses `result` or `one_of`, and everything in
`informative`.

### Projection of a decode

For an accepted decode, *V* is the list of the values of all elements with the
queried tag, in sequence order. Equal and empty values stay in the list. Tags are
compared in the form of `representation.tag`, which does not depend on the byte
order. A lookup with the same key has to expect:

| View | *V* is empty | *V* is not empty |
| --- | --- | --- |
| `first` | `[]` | An array with the first value of *V* |
| `last` | `[]` | An array with the last value of *V* |
| `any` | The single result `[]` | One result for each distinct value of *V*, in order of first occurrence |
| `all` | `[]` | *V* |

- **Absence is not an empty value.** `[]` states that the tag does not occur.
  `[""]` states that the selected occurrence has an empty value. They are never
  equal.
- **The complete set for `any`.** The expected alternatives are exactly the
  distinct values of *V*. A missing one would fail a correct implementation, and
  an extra one would pass a wrong one. A single result counts as a set of one.
- **The order of alternatives is separate.** It has no influence on a verdict,
  but [the contract](../fixed/keyed-lookup.md#occurrence-selection) defines it.
  A wrong order is a contradiction with its own code, reported only if the sets
  are equal.
- **Order and multiplicity for `all`.** Repeated values are repeated in the
  result, in sequence order.

### Rejections

`decode-lookup.strict` also compares rejections. For the same configuration and
octets, a strict decode and a strict lookup of every tag and view have to agree:

- **Same outcome.** If one rejects, so does the other. This includes input with
  an incomplete element after one or more complete occurrences of the queried
  tag. A lookup that expects such an occurrence contradicts a decode that rejects
  the input.
- **Same reason.** Both state the same leaf reason. An ancestor or another leaf
  is a contradiction, although it would not change the verdict of a consumer.

Only `decode-lookup.ber`, with the same rules, `view.decode.strict`, with
[its own rules](#flat-and-structural-decodes), and `repeated-subject` can also have a rejection on both sides. `inverse.ber.sequence` can have one on
[one side](#ber-tlv-encodes-and-round-trips) without a contradiction.

### Strict and valid-input

The two strictness values share the inputs that are complete, or that the
configured fields can hold. For these, the contracts define the same result, so
the whole expectations have to agree.

- **The valid-input check marks the shared domain.** Its case guarantees that the
  input is valid. If the `strict` check with the same input expects a rejection,
  the two contradict each other.
- **Alternatives are compared as sets.** For `any`, both sides have to permit the
  same values, in the same order. This compares two expectations. It never
  requires that two executions make the same choice.

### Decode and encode

Under one configuration, every valid octet string has exactly one sequence, and
every representable sequence exactly one encoding. An accepted decode and an
accepted encode both state such a pair of octets and elements. If one half of the
pairs is equal, the other half has to be equal too.

- **Two ways to match.** A wrong expected result breaks one of the two
  equalities. The other one still links the two checks, so the contradiction is
  found. If both hold, the checks agree. They are one pair, not two.
- **Contradicting outcomes.** A decode that rejects the octets that an encode
  expects contradicts it. So does an encode that rejects the elements that a
  decode expects.

### Round trips

A round trip starts and ends with the same data. Its steps are the `strict`
operations, so its endpoints are compared with these only:

- **Same start, same end.** The key is the start of the round trip: its input.
  The standalone check states the same octets or elements. The expected end has
  to be equal to them.
- **The start has to be valid.** A standalone check that rejects the input of a
  round trip contradicts it.
- **No intermediate result.** A round-trip case does not state one, so none is
  compared. The relation `inverse.strict` compares the two standalone operations
  that define it.
- **A wrong standalone result is found elsewhere.** A changed octet string that an
  encode expects, or a changed sequence that a decode expects, no longer has the
  key of the round trip, or is not a compared field. The round-trip relations then
  report a gap or an agreement. `inverse.strict` finds the contradiction if both
  standalone checks exist.
- **Directions are separate.** The two directions share no key, so they are never
  compared with each other. Agreement for one is not reported for the other.

### Flat and structural decodes

A BER-TLV decode with the view `sequence` does not examine the contents of definite elements,
and one with the view `tree` does. Their expectations can therefore differ without a
contradiction. The relation compares only what
[both contracts determine](../ber/structural-decode.md#relation-to-the-sequence-view):

| Flat | Structural | Comparison |
| --- | --- | --- |
| Accept | Accept | The number of outermost elements, and for each one the `identifier`, the `length_form`, and, for a primitive element, the `contents`. A constructed element has empty `contents` exactly if it has no children |
| Accept, only primitive elements | Reject | Contradiction in the outcome |
| Accept, with a constructed element | Reject | The reason is not a leaf of `truncated`, because the input is complete for the flat view |
| Reject | Accept | Contradiction in the outcome |
| Reject | Reject | The reasons can differ. A structural reason below `truncated` has to be the flat reason, because any earlier defect is inside a definite element |

- **The children are not checked.** Comparing them with the flat `contents` would need a
  decoder, which this check never is. A wrong child, or a wrong reason `nesting` or
  `malformed`, is not found here.
- **An agreeing pair can have two outcomes.** A flat acceptance with a structural rejection is
  not counted under the agreeing rejections.

### BER-TLV encodes and round trips

A BER-TLV decode accepts longer lengths than the [encode](../ber/encoding.md#output-policies) writes. Equal octets
therefore have equal elements, but equal elements can have different octets. The relations of Fixed TLV do not hold,
and these compare only what follows from the contracts:

| Relation | Key | Compared |
| --- | --- | --- |
| `inverse.ber.<view>` | Decode input `octets` = encode expected `octets`, or decode expected `elements` = encode input `elements` | The outcome, the `elements`, and the [size rule](#size-rule) from the decode input to the encode result |
| `round-trip.ber.decode-encode.decode.<view>` | Input `octets` of both | The outcome, and the size rule from the input to the result |
| `round-trip.ber.decode-encode.encode.<view>` | Encode expected `octets` = round-trip input `octets` | The expected `octets` of both. The octets of an encode already have the lengths that the same encode writes, so they do not change |
| `round-trip.ber.encode-decode.encode.<view>` | Input `elements` of both | The outcome, and the encode input `elements` with the round-trip expected `elements` |
| `round-trip.ber.encode-decode.decode.<view>` | Decode expected `elements` = round-trip input `elements` | The expected `elements` of both |
| `view.decode-encode.strict` | Input `octets` of both | The size rule from the flat result to the nested one, which has all its lengths written again |

- **The structural decode is used for both views.** The start of each decode→encode round trip has to be a
  [valid structure](../ber/round-trip.md#requests), which only the view `tree` examines.
- **A flat encode can reject what a flat decode accepts.** The decode does not examine the contents of a definite
  constructed element. If the decoded elements have a constructed one with contents, a rejecting encode is no
  contradiction.

#### Size rule

Two octet strings have the same elements, and no length of the second one is longer than in the first. The second string
is then shorter, or both are equal. A longer second string, or another one of the same size, is a contradiction with the
code `consistency.octets`.

- **A shorter string is not examined.** The check does not calculate the expected octets, because that would need a decoder
  and an encoder. Lost octets are found only through another relation.
- **A missing change is not found.** If a round trip expects its input `04 81 01 aa` again, the sizes are equal, and nothing
  is reported. The [review](ber-writing-coverage.md#review) of the cases covers this.

### BER-TLV lookups

A [BER-TLV lookup](../ber/lookup.md) accepts exactly the input that the structural decode accepts. For the same octets,
the decode therefore determines the expectation of every lookup, whatever the query:

- **Rejections.** The outcome and the reason have to be the same.
- **Projection.** The outermost elements of the accepted decode whose `identifier` equals the queried one are the
  expected `selected`: all of them in wire order for `all`, and only the first one for `first`. Descendants are never
  part of the projection.
- **Whole elements.** The identifiers, the forms of the length, the contents, and all descendants are compared.
- **Only the structural decode.** A flat decode does not state the children, and can accept an input that a lookup
  rejects. It is never a counterpart.

The projection only selects from the reviewed elements of a decode case. The check reads no octets, and never writes an
expected result.

### Repeated subjects

Two active checks can have the same request and the same subject. This is
permitted, but it makes the counterpart of another check ambiguous:

- **All are compared.** Each of them is compared with every counterpart. None is
  preferred, for example because of a lower serial.
- **They are compared with each other.** `repeated-subject` does this for every
  request, also if there is no other counterpart. Different expectations are a
  contradiction. Equal ones are only counted.

### Not compared

| Combination | Why |
| --- | --- |
| Another operation and another strictness, such as a `strict` decode with a `valid-input` lookup | Both differences would have to be judged at once. The `strictness` relation of either operation connects them if its counterpart exists |
| Two views of a lookup, such as `all` and `first` | The initial scope compares lookups with a decode. If a lookup subject has no decode, a contradiction between its views is not found |
| A round trip with a `valid-input` operation | Its steps are the `strict` operations |
| Subjects that differ in the spelling of the configuration | They are different subjects, as [above](#subjects) |
| A prefix, a suffix, or a part of an input | A subject is always the whole input |

A new relation needs a new name and an entry in this document.

## Counts

For each relation, the check reports these numbers, including zeros:

| Count | Meaning |
| --- | --- |
| Pairs | Compared pairs of checks. A pair is counted once |
| Agreeing, contradicting | Pairs without and with a difference. Their sum is the number of pairs |
| Agreeing rejections | The agreeing pairs in which both sides reject |
| Subjects, for each side | Distinct subjects of the checks with that request |
| Matched, for each side | Subjects with at least one pair |
| Outside, for each side | Subjects without a pair that cannot have a counterpart |
| Unmatched, for each side | All other subjects: the coverage gaps |

For each side, the matched, outside, and unmatched subjects add up to all
subjects. One decode can be compared with lookups of several tags, so the number
of pairs can be higher than the number of matched subjects.

- **Outside is not a gap.** A subject is outside if all its checks reject and the
  relation needs an accepted result. This applies to the first side of
  `strictness` and `round-trip`, and to both sides of `inverse`. It is decided
  only after no pair was found, so it never hides a contradiction.
- **For `repeated-subject`,** only the pairs, the agreeing and contradicting
  pairs, and the number of subjects with more than one check are reported.
- **By operation.** For each request, the check also reports its subjects and how
  many of them no relation between different requests matches. This includes
  subjects that are outside.
- **Other formats.** The number of checks of other formats is reported. They are
  not compared and not unclassified.
- **Which subjects.** On request, the check lists the check IDs of the unmatched
  subjects.

### Status

| Status | Condition |
| --- | --- |
| `contradiction` | At least one pair contradicts |
| `agreement` | At least one pair, and none contradicts |
| `not-compared` | No pairs |

- **Zero is visible.** A relation without pairs is always listed as
  `not-compared`. It is never omitted, and never counted or worded as an
  agreement.
- **Unknown requests are visible.** An active check of Fixed or BER-TLV whose request is in no
  relation, or that has `requires`, is counted as unclassified. A capability can
  change what a check means, and no relation defines this.
- **The wording is limited.** A summary names the numbers of pairs,
  contradictions, and relations without pairs. It never states that the
  collection is correct, verified, or fully consistent.

As for the [integrity check](integrity.md#commands), the exit status is 1 with
contradictions, and 2 if the check cannot run. It is 0 otherwise, also with
unmatched subjects, unclassified checks, or relations without pairs.

## Contradictions

Each contradiction is reported with these members, which together identify it:

| Member | Content |
| --- | --- |
| Relation | The name of the relation |
| First check, second check | The two check IDs |
| Code | What differs |
| Location | Where it differs: a field, or one occurrence, element, or octet |

The report also shows the two differing values as text. A projected value is
marked as derived, because the decode case does not contain it in that form.

### Codes and locations

Indexes start at 0. The outcome is compared first. The results are compared only
if both sides accept, and the reasons only if both reject. The one exception is
`view.decode.strict`, which can also report a wrong reason beside a flat acceptance:

| Code | Condition | Location |
| --- | --- | --- |
| `consistency.outcome` | One side accepts, and the other rejects | `outcome` |
| `consistency.reason` | Both reject, with different reasons | `reason` |
| `consistency.presence` | One side states that the tag or identifier is absent, and the other selects an occurrence | `selected` |
| `consistency.count` | The lists have different lengths, and `consistency.presence` does not apply | `selected[i]` or `elements[i]` |
| `consistency.tag` | The lists have equal lengths, and the tags at the first difference differ | `elements[i].tag` |
| `consistency.value` | The lists have equal lengths, and only the values at the first difference differ | `selected[i]` or `elements[i].value` |
| `consistency.identifier` | BER-TLV: the lists have equal lengths, and the identifiers of an element differ | `elements[i].identifier` or `selected[i].identifier` |
| `consistency.length-form` | BER-TLV: the identifiers are equal, and the forms of the length differ | `elements[i].length_form` or `selected[i].length_form` |
| `consistency.contents` | BER-TLV: identifier and form are equal, and the contents differ, or only one side states that they are empty | `elements[i].contents` or `selected[i].contents` |
| `consistency.octets` | The octet strings differ | `octets[i]` |
| `consistency.alternative-missing` | Only the first side has this alternative of `any` | `alternatives[i]` of the first side |
| `consistency.alternative-extra` | Only the second side has this alternative of `any` | `alternatives[i]` of the second side |
| `consistency.alternative-order` | The sets of alternatives are equal, and their orders differ | `alternatives[i]` |

- **The first difference.** For lists and octets, *i* is the first position at
  which the two sides differ. If one side ends there, *i* is its length. Later
  positions are not reported, because one dropped element moves all that follow.
  For `consistency.count` and `consistency.octets`, the report shows both lengths.
- **One code for each pair.** The exceptions are missing and extra alternatives:
  each of them is reported, and a pair can have both.
- **Elements with the same index.** The fields are compared in wire order, so a
  different tag is reported before a different value.
- **Nested elements.** Where nested elements are compared, the location has the whole path, such as
  `elements[0].elements[1].identifier` or `selected[0].elements[1].identifier`.

The codes are stable: a code keeps its meaning and is never used for another
difference. The wording of a message can change.

### Order of the output

The output depends only on the content of the collection, never on the order in
which files are read, the platform, or the order of the assertions in a case:

1. Relations are listed in the order of the [table](#relations), with `strict`
   before `valid-input`, the operations in the order `decode`, `encode`, `lookup`,
   and the views in the order `first`, `last`, `any`, `all`. The relations of BER-TLV follow
   those of Fixed TLV, with `sequence` before `tree`, and `decode-lookup.ber` last.
2. Contradictions are sorted by relation, first check ID, second check ID, code in
   the order of the table above, and index as a number.
3. Check IDs are sorted by their octets in ASCII. For `repeated-subject`, the
   first check is the one that sorts first.

## Examples

This section is informative. The results were derived from the contracts. All
fields have one octet, unless the row states others.

### Contradictions

The altered side is marked with an asterisk. The other side is correct:

| Relation | Subject | First side | Second side | Finding |
| --- | --- | --- | --- | --- |
| `decode-lookup.strict.all` | `1001ab1001cd1001ab`, tag `10` | `ab`, `cd`, `ab` | `["ab","cd"]`* | `consistency.count` at `selected[2]` |
| `decode-lookup.strict.all` | `1001ab1001cd1001ab`, tag `10` | `ab`, `cd`, `ab` | `["ab","ab"]`* | `consistency.count` at `selected[1]` |
| `decode-lookup.strict.last` | `1001ab1001cd`, tag `10` | `cd` | `["ab"]`* | `consistency.value` at `selected[0]` |
| `decode-lookup.strict.any` | `1001ab1001cd1001ab`, tag `10` | `ab` or `cd` | `["ab"]`* | `consistency.alternative-missing` at `alternatives[1]` |
| `decode-lookup.strict.any` | `1001ab1001cd1001ab`, tag `10` | `ab` or `cd` | `["ab"]`, `["cd"]`, or `["ee"]`* | `consistency.alternative-extra` at `alternatives[2]` |
| `decode-lookup.strict.any` | `1001ab1001cd1001ab`, tag `10` | `ab` or `cd` | `["cd"]` or `["ab"]`* | `consistency.alternative-order` at `alternatives[0]` |
| `decode-lookup.strict.first` | `10002001ab`, tag `10` | An empty value | `[]`* | `consistency.presence` at `selected` |
| `decode-lookup.strict.first` | `10002001ab`, tag `30` | Absent | `[""]`* | `consistency.presence` at `selected` |
| `decode-lookup.strict.first` | `1001ab2002cd`, tag `10` | `truncated.value` | `["ab"]`* | `consistency.outcome` at `outcome` |
| `decode-lookup.strict.first` | `1001ab2002cd`, tag `10` | `truncated.value` | `truncated.header.length`* | `consistency.reason` at `reason` |
| `decode-lookup.strict.first` | `341201ab`, tag `1234`, with a two-octet little-endian tag | `3412`/`ab`*, so absent | `["ab"]` | `consistency.presence` at `selected` |
| `strictness.lookup.any` | `1001ab1001cd`, tag `10` | `["ab"]` or `["cd"]` | `["ab"]`* | `consistency.alternative-missing` at `alternatives[1]` |
| `inverse.strict` | `341201ab`, with a two-octet little-endian tag | `3412`/`ab`* | `1234`/`ab` gives `341201ab` | `consistency.tag` at `elements[0].tag` |
| `inverse.strict` | `341201ab`, with a two-octet little-endian tag | `1234`/`ab` | `1234`/`ab` gives `123401ab`* | `consistency.octets` at `octets[0]` |
| `round-trip.decode-encode.decode` | `1001ab1001cd` | `1001ab1001cd` | `1001ab`* | `consistency.octets` at `octets[3]` |
| `round-trip.encode-decode.encode` | `10`/`ab`, `10`/`cd` | `10`/`ab`, `10`/`cd` | `10`/`cd`* | `consistency.count` at `elements[0]` |

- **Byte orders.** The two rows with the little-endian tag show a result that was
  derived with the wrong byte order. The configurations are equal, so the checks
  are still matched. If the configuration itself is stated wrongly in one case,
  the subjects differ, and nothing is compared.
- **Which side is wrong.** The asterisk is known only because the example says so.
  The finding is the same if the other side is wrong.

### No contradiction

| Checks | Outcome |
| --- | --- |
| A strict decode of `1001ab`, and a strict lookup in `1001ab` with the length byte order written as `little-endian` instead of `big-endian` | Different subjects; both unmatched |
| A strict decode that rejects `1001`, and no lookup in `1001` | Unmatched in `decode-lookup.strict` |
| The same decode, and no encode | Outside in `inverse.strict`: no encode can produce these octets |
| A strict `any` lookup, for which one implementation returns `ab`, and a valid-input one, for which it returns `cd` | Not a subject of this check, which reads no execution results |

## Baseline

This section is informative. It records the result for the 1173 cases at commit
`0b2e3b52ab770c81babcd000133346f328a9f6da`, all of them active, with 1596 checks.
None is unclassified. The commit has no BER-TLV case and precedes the relations of BER-TLV, whose first
counts are in [structural decode coverage](ber-structural-coverage.md#consistency-with-the-sequence-decode)
[encoding and round-trip coverage](ber-writing-coverage.md#consistency), and
[lookup coverage](ber-lookup-coverage.md#consistency-with-the-structural-decode).
To reproduce the baseline, check out this commit and run the
[command](#command). The numbers describe this snapshot only. No check compares
them with the current collection, whose counts are in the CI log. A pull request
that adds or changes many cases should record them again, with the new commit.

The 776 pairs have no contradiction:

| Relation | Pairs | Agreeing rejections | First side: matched, outside, unmatched | Second side: matched, outside, unmatched |
| --- | ---: | ---: | --- | --- |
| `decode-lookup.strict.first` | 6 | 4 | 4, 0, 406 | 6, 0, 90 |
| `decode-lookup.strict.last` | 6 | 4 | 4, 0, 406 | 6, 0, 90 |
| `decode-lookup.strict.any` | 6 | 4 | 4, 0, 406 | 6, 0, 90 |
| `decode-lookup.strict.all` | 5 | 3 | 4, 0, 406 | 5, 0, 139 |
| `decode-lookup.valid-input.first` | 7 | 0 | 7, 0, 115 | 7, 0, 61 |
| `decode-lookup.valid-input.last` | 7 | 0 | 7, 0, 115 | 7, 0, 61 |
| `decode-lookup.valid-input.any` | 7 | 0 | 7, 0, 115 | 7, 0, 61 |
| `decode-lookup.valid-input.all` | 19 | 0 | 19, 0, 103 | 19, 0, 76 |
| `strictness.decode.sequence` | 3 | 0 | 3, 93, 314 | 3, 0, 119 |
| `strictness.encode.sequence` | 3 | 0 | 3, 20, 59 | 3, 0, 124 |
| `strictness.lookup.first` | 68 | 0 | 68, 28, 0 | 68, 0, 0 |
| `strictness.lookup.last` | 68 | 0 | 68, 28, 0 | 68, 0, 0 |
| `strictness.lookup.any` | 68 | 0 | 68, 28, 0 | 68, 0, 0 |
| `strictness.lookup.all` | 95 | 0 | 95, 49, 0 | 95, 0, 0 |
| `inverse.strict` | 54 | 0 | 54, 93, 263 | 54, 20, 8 |
| `inverse.valid-input` | 122 | 0 | 122, 0, 0 | 122, 0, 5 |
| `round-trip.decode-encode.decode` | 54 | 0 | 54, 93, 263 | 54, 0, 8 |
| `round-trip.decode-encode.encode` | 62 | 0 | 62, 20, 0 | 62, 0, 0 |
| `round-trip.encode-decode.encode` | 62 | 0 | 62, 20, 0 | 62, 0, 0 |
| `round-trip.encode-decode.decode` | 54 | 0 | 54, 93, 263 | 54, 0, 8 |

`repeated-subject` is `not-compared`: it has zero pairs, because no subject has more
than one check. It is the only relation without pairs.

For each request, these subjects have no pair in any relation between different
requests:

| Request | Subjects | Without a pair | Of these, rejecting |
| --- | ---: | ---: | ---: |
| `decode`, `strict`, `sequence` | 410 | 353 | 91 |
| `decode`, `valid-input`, `sequence` | 122 | 0 | 0 |
| `encode`, `strict`, `sequence` | 82 | 20 | 20 |
| `encode`, `valid-input`, `sequence` | 127 | 5 | 0 |
| `lookup`, `strict`, `first` | 96 | 24 | 24 |
| `lookup`, `strict`, `last` | 96 | 24 | 24 |
| `lookup`, `strict`, `any` | 96 | 24 | 24 |
| `lookup`, `strict`, `all` | 144 | 46 | 46 |
| `lookup`, `valid-input`, `first` | 68 | 0 | 0 |
| `lookup`, `valid-input`, `last` | 68 | 0 | 0 |
| `lookup`, `valid-input`, `any` | 68 | 0 | 0 |
| `lookup`, `valid-input`, `all` | 95 | 0 | 0 |
| `decode-encode`, `strict`, `sequence` | 62 | 0 | 0 |
| `encode-decode`, `strict`, `sequence` | 62 | 0 | 0 |

The unmatched subjects show what these numbers do not cover:

- **Strict decodes are mostly unmatched.** 353 of the 410 subjects have no pair in
  any relation, so nothing in the collection could contradict them.
- **Strict lookups that select a value have no strict decode.** The pairs of
  `decode-lookup.strict` use four decodes: two of empty input and two that reject,
  with `truncated.header.tag` and `truncated.header.length`. Such lookups are
  compared only with their `valid-input` counterparts. Only the synthetic tests
  show that a wrong value or `truncated.value` is found in this relation.
- **Few `valid-input` decodes meet a lookup.** A value is selected in 4 of the 7
  pairs of `first`, `last`, and `any` each, and in 14 of the 19 pairs of `all`.
- **Few strict and `valid-input` sequences share an input.** Three pairs exist for
  each operation, and two of them are the empty input or sequence.
- **Seven strict encodes meet only round trips.** These are `fixed.flat.000502`,
  `fixed.flat.000534` to `fixed.flat.000536`, `fixed.flat.000538`,
  `fixed.flat.000543`, and `fixed.flat.000544`. No decode has their octets, so a
  wrong expected octet string would be a gap and not a contradiction, as
  [described above](#round-trips).

A case with the missing input would close such a gap. The numbers are no measure
of correctness, and agreement counts as no evidence for either side.

## Limitations

- **Common mistakes stay hidden.** If one wrong derivation was used for both
  sides, they agree. The oracle rationale and its review remain the evidence for
  each expectation.
- **Only shared subjects are compared.** The check depends on cases that use the
  same input. It does not derive results for other subjects and never decodes or
  encodes octets itself.
- **A projection shows one tag.** An error in a decode that does not change the
  values of the queried tag, such as a missing element with another tag, does not
  contradict the lookup.
- **A round trip without a counterpart is not checked.** This includes an expected
  end that differs from the input of the same case.
- **Two decodes are not compared with each other** unless they have the same
  octets. Two different octet strings with the same expected elements under one
  configuration are found only if an encode of these elements exists.
- **A lost pair does not fail.** If a changed input or configuration removes a
  counterpart, the check still passes with fewer pairs. Only the counts show it.
- **Agreement is not a conformance result.** It says nothing about an
  implementation, and never counts as evidence for another request.

## Decisions

This section is informative.

| Decision | Selected | Not selected, and why |
| --- | --- | --- |
| How checks are classified | Format, rule set, operation, strictness, and view | The schema identity or an edition number, which do not say what a check asks |
| How counterparts are found | The exact configuration and input | `related` links, serials, or digests, which are optional, depend on allocation, or also cover other content |
| Configuration spelling at the width 1 | Different subjects | Treating both byte orders as equal, which would hide that a spelling has no counterpart |
| Number of differences in a relation | The operation or the strictness | Every combination, which would add 8 `decode-lookup` relations and report one wrong expectation several more times |
| Key of `inverse` | Either half of the pair | Only the octets or only the elements, which would turn a wrong expected value of one side into a coverage gap |
| Key of a round trip | Its input | Its expected result as well, which would link a wrong result to the checks of an unrelated subject |
| Repeated subjects | Compare all, and with each other | Selecting one, which would make the result depend on the order; an error, although a repeated subject is not wrong |
| Subjects without a counterpart | Counted, never a failure | A failure, which would force cases to be added only to satisfy the check |
| Rejected subjects without a counterpart | A separate count where none can exist | Counting them as unmatched, which would show gaps that no case can close |
| Counts in CI | A step that always prints them | A minimum number of pairs, which would have to change with the cases and says nothing about correctness; the hook alone, whose output is hidden if it passes |
| List differences | The first one, with both lengths | Every position, which would report one dropped element many times |
