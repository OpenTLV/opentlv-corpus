<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# All-occurrences lookup coverage

This document describes the conformance cases for
[Fixed TLV edition 6](../fixed/all-occurrences-lookup.md), keyed lookup of
every occurrence of a tag (#98): what they cover, what they leave out and why,
and how they were reviewed. The edition has two independent requests, `strict`
and `valid-input`, and this document counts them separately. The
[strict](keyed-lookup-coverage.md) and
[valid-input](valid-input-lookup-coverage.md) cases that select one occurrence
belong to other editions.

## Dataset

Cases `fixed.flat.000781` to `fixed.flat.000924` are the edition 6 cases. All
serials below belong to `fixed.flat`. Each case has one configuration, input,
and queried tag. A case with a complete input has the checks
`lookup-all-strict` and `lookup-all-valid-input`. A case with an incomplete
input has only `lookup-all-strict`.

| Expected result | Cases | `strict` checks | `valid-input` checks |
| --- | ---: | ---: | ---: |
| The tag is absent, `[]` | 16 | 16 | 16 |
| The tag occurs once | 5 | 5 | 5 |
| The tag occurs several times | 74 | 74 | 74 |
| The input is rejected | 49 | 49 | None |
| Total | 144 | 144 | 95 |

| Property | Complete inputs | Incomplete inputs |
| --- | ---: | ---: |
| Case serials | 781–875 | 876–924 |
| Configurations | 24 | 26 |
| Tag interpretations, of 15 | 15 | 15 |
| Length interpretations, of 15 | 15 | 15 |
| Largest input, in octets | 773 | 49 |

All 20 clauses of the edition are cited. The `strict` checks cite the 18 that
apply to them, all but `valid-input.guarantee` and `valid-input.accept-all`.
The `valid-input` checks cite 17, all but `lookup.accept`, `lookup.reject`, and
`lookup.subject`.

The subjects of 26 cases also occur in edition 2 or 5. These cases name their
counterparts in `informative.related`, together with the edition 6 cases that
have the same configuration and octets. They are separate checks with separate
results. Case 803 has the subject of case 464: every single-value view there
accepts `ab`, and here the only correct result is `["ab","cd","ab"]`.

## Targets for both requests

A configuration is written as tag / length, where B is big-endian, L is
little-endian, and `1` is a one-octet field. *w* is the width of a field in
octets.

| Target | Conditions | Case serials |
| --- | --- | --- |
| A1 Absence, presence, and empty values | See [below](#absence-and-empty-values) | 781–796 |
| A2 Order and multiplicity | See [below](#order-and-multiplicity) | 797–815 |
| A3 Only element tags match | The queried tag occurs only as a length and value octet, or only in an element-like value; a selected value resembles an occurrence; occurrences follow a long element-like value, or zero tags with empty values | 816–821 |
| A4 Size | A selected value with every octet, and one of 258 octets that ends in a zero octet; two occurrences at the ends of 257 elements; 257 occurrences | 822–825 |
| A5 Field layouts | See [below](#field-layouts) | 826–858 |
| A6 Boundary tags | The tags 0, 2^(8*w* − 1) − 1, 2^(8*w* − 1), and 2^(8*w*) − 1, each repeated and interleaved with the others, for 1 / 1, 4B / 6L, and 8L / 8B | 859–870 |
| A7 Similar tags | An absent byte-reversed form of a repeated 2L or 2B tag; an 8B tag with the same low 32 bits between two occurrences; an absent tag of all ones; the tag 2^53 between two occurrences of 2^53 + 1 | 871–875 |

### Absence and empty values

| Case serials | Condition | `selected` |
| --- | --- | --- |
| 781, 782 | The empty input, with the narrowest and the widest fields | `[]` |
| 783, 784 | An absent tag, beside an element with an empty value, and the absent tag 0 | `[]` |
| 785, 787 | The first and the last of three elements | `["aa"]`, `["ccdd"]` |
| 786, 788 | One empty value, in a middle element, and in the only element | `[""]` |
| 789, 790 | Two empty values, adjacent and separated | `["",""]` |
| 791 | An absent tag, with the octets of case 790 | `[]` |
| 792 | Three empty values | `["","",""]` |
| 793 | An empty value between two others | `["ab","","cd"]` |
| 794, 795 | An empty value before and after a non-empty one | `["","ab"]`, `["ab",""]` |
| 796 | A non-empty value between two empty ones | `["","ab",""]` |

### Order and multiplicity

| Case serials | Condition | `selected` |
| --- | --- | --- |
| 797, 798 | Two adjacent occurrences, ascending and descending | `["ab","cd"]`, `["cd","ab"]` |
| 799 | Two separated occurrences, descending | `["cd","ab"]` |
| 800, 801 | Two equal values, adjacent and separated | `["ab","ab"]` |
| 802 | Three equal values | `["ab","ab","ab"]` |
| 803 | A distinct middle value between equal ones | `["ab","cd","ab"]` |
| 804, 805 | Three distinct, unsorted values, adjacent and separated | `["bb","cc","aa"]` |
| 806 | Descending values of different lengths | `["cc0102","bb01","aa"]` |
| 807 | Two pairs of adjacent equal values | `["cd","cd","ab","ab"]` |
| 808 | Two occurrences, neither at an end of the sequence | `["ab","cd"]` |
| 809, 810 | Two interleaved tags, each queried | `["cd","ab","cd"]`, `["ee",""]` |
| 811–813 | Three evenly interleaved tags, each queried | `["b3","b1","b2"]`, `["c1","c3","c2"]`, `["d2","d1","d3"]` |
| 814 | One occurrence between two of another tag | `["ee"]` |
| 815 | Values that differ only in leading or trailing zero octets | `["01","0100","0001","00"]` |

### Field layouts

Cases 826 to 840 use the 15
[representative pairs](fixed-coverage-targets.md#selection-rules), and 841 to
843 the pairs 4L / 4L, 1 / 4B, and 4B / 4B. In each of them, four occurrences
stand among tags with the octets reversed, the highest bit changed, and the
lowest bit changed. A one-octet tag has no reversed form. The result is always
`["cd","","ab","cd"]`, so a single case detects a dropped, deduplicated,
sorted, or reversed result and a skipped empty value in that layout.

An implementation can have fields that are fixed to one layout. Three such
layouts have further cases:

| Condition | 4L / 4L | 1 / 4B | 4B / 4B |
| --- | ---: | ---: | ---: |
| The empty input | 844 | 849 | 854 |
| Two adjacent occurrences, `["cd","ab"]` | 845 | 850 | 855 |
| A distinct middle value, `["ab","cd","ab"]` | 846 | 851 | 856 |
| Two empty values, `["",""]` | 847 | 852 | 857 |
| An absent tag, with the octets of the previous row | 848 | 853 | 858 |

## Targets for the strict request only

Every input here ends inside an element. No case has a `valid-input` check,
because such an input is outside its
[guarantee](../fixed/valid-input-lookup.md#the-guarantee).

| Position of the incomplete element | Ends in tag | Ends in length | Ends in value |
| --- | ---: | ---: | ---: |
| First element, with the queried tag or a part of it | 876 | 877 | 878 |
| After two occurrences, with another tag | 879 | 880 | 881 |
| After another tag; the queried tag does not occur | 882 | 883 | 884 |
| After two occurrences, repeating the queried tag or a part of it | 885, 892 | 886 | 887 |

| Target | Conditions | Case serials |
| --- | --- | --- |
| A8 Position | The table above, for 1 / 1, 1 / 2B, 2B / 1, 2L / 1, 4B / 1, and 8L / 8B | 876–887, 892 |
| A9 Other matches before the end | One occurrence, then a repetition without its value octet, or a missing length; an occurrence with an empty value; a distinct middle value between equal ones; an incomplete value that resembles an occurrence | 888–891, 893 |
| A10 Declared length | After two occurrences, 2^(8*w* − 1) with no octet available for 1, 2L, 4B, and 8L; 2^32 with no octet available for 8B; 2^(8*w*) − 1 with one octet available for 1, 2B, 4L, and 8B | 894–902 |
| A11 Field layouts | After two occurrences, an incomplete tag, length, or value in turn for the other 14 representative pairs | 903–916 |
| A12 Fixed layouts | After two occurrences, each possible end for 4L / 4L (917–919), 1 / 4B (920, 921), and 4B / 4B (922–924) | 917–924 |

The inputs end inside a tag in 12 cases, inside a length in 14, and inside a
value in 23. Complete occurrences come before the end in 43 cases: at least two
in 39, and one in 4.

## Exclusions

| Not covered | Reason |
| --- | --- |
| Incomplete input with `valid-input` | It is outside the guarantee, and such a case is invalid |
| All 225 pairs of a tag and a length interpretation | The fields are independent. The edition 1 cases have every pair |
| Every order and multiplicity condition in every layout | Selection does not depend on how the fields are read. A5 combines the main conditions in one input for each of 18 layouts |
| Each possible end in every layout | A11 has one for each layout. The strict decode cases have the others, and both editions reject the same octets |
| Both spellings of a one-octet field | They describe the same field. The edition 1 cases compare them |
| Boundary tags at widths 2, 3, 5, 6, and 7 | Widths 1, 4, and 8 include the limits of 32-bit and 64-bit integers. A5 tests the highest and lowest bit at every width |
| Values above 258 octets, and more than 257 elements | They would mostly test implementation limits |
| A queried tag of another width | The case document would be invalid. It is not a lookup result |

## What the cases cannot show

For both requests:

- **Order of equal values.** Exchanging them gives the same result. In 16 of
  the 74 cases with a repeated tag, the reversed result is the same, as in case
  803. The other 58 detect it.
- **Other tags.** No check shows the order among different tags, whether
  occurrences are adjacent, or complete sequence decoding.
- **Absence alone.** A lookup that always reports the tag as absent passes the
  16 checks of absent tags for each request. They count as evidence only beside
  the others.
- **Larger inputs.** A lookup that returns at most 257 occurrences, or cuts
  values after 258 octets, passes.
- **Some conditions in other layouts.** Only 1 / 1 and the three fixed layouts
  have an absent tag beside a repeated one with empty values, and only 1 / 1
  has a single empty value. An implementation with another fixed layout has at
  most a few checks, or none.

For `strict`:

- **Rejection alone.** A lookup that rejects every input passes the 49
  rejection checks. They count as evidence only beside the accepted ones.

For `valid-input`:

- **Malformed input.** No check shows whether the implementation rejects it,
  handles it safely, or examined the input after the last match.
- **High octets of a wide length.** They are zero in every complete input. A
  lookup that reads only the low 16 or 32 bits of a longer length field passes
  all 95 checks. The strict cases 896 to 898 detect the first error, and 897
  and 898 the second.

Passing all checks of one request establishes conformance with those checks
only. It never establishes the other request, a single-value view, sequence
decoding, or full Fixed TLV conformance.

## Review

No library output was used to write or check an expectation.

| Area | Result |
| --- | --- |
| Expectations | Each result was written by hand from the contract. A separately written decoder and lookup, which read only the case files, derived the same result for all 239 checks: 144 `strict` and 95 `valid-input` |
| Guarantee | The integrity check and the second decoder agree that the 95 inputs with a `valid-input` check are complete and the 49 others are not. The complete inputs have 5,347 proper prefixes, and both agree on which 4,430 are incomplete, 3,011 of them after a complete occurrence |
| Requests | Every complete input has both checks with equal results, and every incomplete one has only `strict`. No case uses `one_of` or `requires` |
| Clauses | Each rationale names exactly the clauses that the checks of its case cite. The offsets that it states agree with the second decoder |
| Fault detection | See [below](#deliberate-faults) |
| Identities | Serials 1 to 924 are contiguous and equal the registry high-water mark. The 144 subjects are distinct within the edition, and all 924 definition digests are distinct. A separate implementation of the digest agrees with `scripts/integrity.py` |
| History | The 780 earlier cases, the schemas, and the Fixed contracts are unchanged. The lifecycle log has no events. In the registry, only the high-water mark changed |
| Inputs | All inputs are synthetic and were written for the Corpus. None comes from a finding about an implementation |

The oracle records are `self-reviewed`, because their only reviewer is the
author of the cases. The second derivation is a separate calculation, not an
approval by another person. The review checked the definitions. It is not
execution evidence.

### Deliberate faults

Each lookup below has one deliberate error. The numbers are the checks that it
fails:

| Error | `strict` | `valid-input` |
| --- | ---: | ---: |
| Drops all values between the first and the last | 36 | 36 |
| Drops one middle value | 36 | 36 |
| Removes repeated values, keeping the first or the last of them | 36 | 36 |
| Removes only adjacent repeated values | 11 | 11 |
| Sorts the values in ascending order | 57 | 57 |
| Sorts the values in descending order | 39 | 39 |
| Sorts the values by length | 26 | 26 |
| Returns the values in reverse | 58 | 58 |
| Exchanges the last two values | 63 | 63 |
| Accepts an incomplete input with the complete occurrences | 49 | Not applicable |
| The same, but only after at least one occurrence | 43 | Not applicable |
| Accepts an incomplete value with the octets that are there | 23 | Not applicable |
| Reports an incomplete input as an absent tag | 49 | Not applicable |
| Reports one empty value as an absent tag | 2 | 2 |
| Reports only empty values as an absent tag | 9 | 9 |
| Reports an absent tag as an empty value | 16 | 16 |
| Skips empty values | 32 | 32 |
| Keeps only the first empty value | 8 | 8 |

In total, 65 such lookups were run. Every one fails at least one `strict`
check. For `valid-input`, 56 fail. The other nine are seven that treat only
incomplete input incorrectly, which this request never contains, and the two
length errors in [what the cases cannot show](#what-the-cases-cannot-show).

The errors that the table does not list were:

- **Number of values.** Only the first, the last, or both; at most two, three,
  255, or 256; without the first or the last; the last one twice; all joined;
  and none.
- **Selection.** Every element, only the first group of adjacent occurrences,
  and a search of the raw octets for the tag.
- **Changed values.** Leading or trailing zero octets removed, values cut after
  255 or 256 octets, and octets reversed.
- **Changed tags and lengths.** The queried tag reversed; a fixed byte order for
  either field; only the low 8, 16, or 32 bits of either; tags without their
  highest or lowest bit, or as binary64 numbers.
- **Reading and refusal.** A zero element as an end; at most 256 elements;
  stopping at an empty value; acceptance of an incomplete tag, length, or value
  only; a rotated result; and rejection of absent tags, repeated tags, empty
  values, the empty input, or every input.

These lookups are not an oracle and are not part of the repository.
