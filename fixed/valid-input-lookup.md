<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Fixed TLV valid-input lookup contract

This document is the normative contract of keyed lookup on guaranteed valid
input in the Fixed TLV domain: which value a lookup returns, or that the tag is
absent, when the Corpus guarantees that the input is a complete sequence. It
defines a new edition of the [Fixed TLV contract](README.md) for
implementations whose lookup relies on such a guarantee, for example because
they cannot report malformed input. It selects occurrences exactly as the
[keyed lookup](keyed-lookup.md) of edition 2 does, and changes nothing in
editions 1 to 4.

The contract is implementation-neutral. No library API or observed behavior
defines what a lookup means. Everything in this document is normative except
the [examples](#examples), the [decisions](#decisions), and the parts marked
informative.

## Identity and status

| Member | Value |
| --- | --- |
| `normative.standard.ref` | `urn:opentlv:corpus:standard:fixed:<edition>`, with the number assigned at registration |
| `normative.standard.rules` | `flat`, with the same meaning as in edition 1 |
| Payload schema | `urn:opentlv:corpus:schema:fixed:<edition>`, with the same number |

This document calls it the valid-input lookup edition. It is defined here (#88)
but not registered. Its payload schema and registry entry follow in #89. Until
then, no case can request a lookup on valid input, and this contract can still
change.

An edition number is
[assigned in order of registration](../docs/strict-encoding-compatibility.md#later-editions),
and none is reserved. The next free number is 5. Nothing else in this contract
depends on the number.

### Rules taken from other editions

The valid-input lookup edition uses these clauses with the same IDs and
meaning:

| Edition | Clauses |
| --- | --- |
| 1 | `configuration.tag`, `configuration.length`, `element.layout`, `element.tag`, `element.length`, `element.value`, `sequence.layout`, `sequence.empty`, `representation.octets`, `representation.tag` |
| 2 | `lookup.subject`, `lookup.match`, `lookup.absent`, `lookup.first`, `lookup.last`, `lookup.any`, `representation.query`, `representation.selected` |

It does not include `lookup.accept` and `lookup.reject` of edition 2, which
decide between a complete and an incomplete input. The clauses
`valid-input.guarantee` and `valid-input.accept` below take their place.

## Request

| Member | Value |
| --- | --- |
| `configuration` | As in edition 1 |
| `input.octets` | The whole input, a complete sequence, as an octet string |
| `input.tag` | The queried tag, as in edition 2 |
| `request.operation` | `lookup` |
| `request.strictness` | `valid-input` |
| `request.view` | `first`, `last`, or `any` |

`valid-input` states who is responsible for the input. In a `strict` lookup,
the implementation decides whether the input is complete. In a `valid-input`
lookup, the Corpus has decided it before execution, and the implementation can
rely on it. The value does not permit any other result for a complete input: a
`valid-input` lookup is not a lenient one.

## The guarantee

- **`valid-input.guarantee`.** `input.octets` is exactly the concatenation of
  zero or more complete elements under the case configuration. The guarantee
  covers the whole input, for every queried tag and every view. It does not
  depend on whether or where the tag occurs.

The domain therefore includes the empty input, empty values, every tag that the
configured width can hold, repeated tags, tags in any order, and any value
content. It is the set of inputs that `decode.accept` of edition 1 and
`lookup.accept` of edition 2 accept.

An input that ends inside an element is outside the domain, even if a complete
occurrence of the queried tag comes before the incomplete element. A case with
such an input is an invalid document and a defect of the Corpus. It is never an
expected rejection, and it is not made valid by an expectation that names the
earlier occurrence. Incomplete inputs are tested only by the strict requests of
editions 1 and 2.

### Verifying the guarantee

The guarantee is verified before a case is merged, and without the
implementation under test:

1. **Start at offset 0** of `input.octets`, with the widths and byte orders of
   the case configuration.
2. **At the end of the input, stop.** The input is valid, and the elements found
   so far are the whole sequence.
3. **Otherwise read one element.** The remaining octets must hold a complete tag
   and length field, and then as many value octets as the length declares. The
   length is compared as an exact integer. If anything is missing, the input is
   invalid.
4. **Continue after the value** with step 2. Never stop because the queried tag
   was found.

These rules apply to the verification:

- **Independent.** It follows from the element rules of edition 1. The result
  of an implementation under test, or agreement between implementations, never
  establishes that an input is valid.
- **Recorded.** `informative.oracle.rationale` states the elements of the
  input, or their boundaries, up to the end of the input. The expected results
  follow from the same list of elements. A reviewed case of edition 1 or 2 that
  accepts the same octets under the same configuration can support the
  verification.
- **Checked for every case.** The payload schema cannot decide whether octets
  end inside an element. A contributor check decides it from the configuration
  and the octets alone, and reports an incomplete input as an invalid case. It
  is part of the registration (#89).
- **Not repeated at execution.** Consumers and adapters rely on the guarantee.
  Neither has to verify it, and an adapter never does.

If an input is found to be incomplete after all, the case is corrected or
withdrawn under the [lifecycle rules](../docs/test-case-contract.md). No result
for it, including a pass, is evidence.

## Result

| Result | Representation |
| --- | --- |
| An occurrence was selected | `{"outcome": "accept", "selected": [<value>]}` |
| The tag is absent | `{"outcome": "accept", "selected": []}` |

- **`valid-input.accept`.** A valid-input lookup accepts every input. It selects
  one occurrence if the queried tag occurs, and none if it does not. No
  assertion expects a rejection.

The selection, the canonical result, and its comparison are those of edition 2:

| Occurrences of the queried tag | `first` | `last` | `any` |
| --- | --- | --- | --- |
| None | Absent | Absent | Absent |
| One | Its value | Its value | Its value |
| Several | The value of the first | The value of the last | The value of any one of them |

- **One correct result.** Each `first` and `last` assertion uses `result`. An
  `any` assertion does so too, unless the occurrences have at least two distinct
  values. It then uses `one_of`, with one result per distinct value in order of
  first occurrence, and the basis `permitted-alternatives`.
- **Absent is not empty.** `selected: []` means that the tag does not occur.
  `selected: [""]` means that the selected occurrence has an empty value. They
  are never equal, and one is never reported for the other.
- **Same expectation as edition 2.** For the same configuration, octets, queried
  tag, and view, the expected result is the one that edition 2 defines. They
  are still two checks of two requests.

## Unexpected rejections and other results

Every input is valid, so a rejection never matches the expectation. The edition
registers no rejection reasons. If the implementation rejects an input, the
adapter reports `{"outcome": "reject"}` without a reason. An error code of the
implementation is a diagnostic.

| Situation | Consumer result |
| --- | --- |
| The implementation reports a present tag as absent, an absent tag as present, or another value than the selected one | Fail |
| The implementation reports an empty value as absent, or an absent tag as an empty value | Fail |
| The implementation rejects the input or the query, and no stated limit explains it | Fail |
| The adapter does not support the edition, the configuration, or the view | Unsupported |
| The input or the queried tag exceeds a stated limit of the implementation | Unsupported |
| The implementation crashes, times out, or returns a malformed response | Error |

- **Limits are stated, not inferred.** A limit is a property that the
  implementation specifies, by its documentation or its design, such as a
  maximum input size. It never depends on the expected result or on the outcome
  of a check.
- **The domain is not a limit.** Refusing an input because it is empty, has an
  empty value, or repeats a tag is a rejection of valid input.
- **A failure is not an absence.** If any call of the implementation signals a
  failure, the adapter reports it as a rejection or as an execution failure. It
  never reports that the tag is absent.

## Applicability

The registered requests are the capability declaration. The edition defines no
capabilities, so its assertions omit `requires`. Support is declared for each
view and independently of every other request, including the `strict` lookup
with the same view.

- **Declare the specified behavior.** As in
  [edition 2](keyed-lookup.md#applicability), `first` or `last` is declared when
  the implementation specifies that selection, by its documentation or its
  design, and `any` when it returns one occurrence without specifying which. The
  declaration never depends on the results of individual checks.
- **Distinguishable results.** The interface must be able to tell a selected
  value, including an empty one, from absence, and must give the exact octets of
  the value. It can do so with separate calls. An interface that is specified to
  give the same answer for an empty value and an absent tag does not support the
  request, not even for inputs without empty values. One that is specified to
  tell them apart, but does not, supports the request and fails the check.
- **No rejection needed.** The interface does not have to be able to report a
  rejection. If it can, the adapter has to observe it.
- **Reading to the end is not needed.** An implementation that is specified to
  stop at a match supports the request, although it does not support `strict`.

| The implementation can tell apart | `lookup`, `strict` | `lookup`, `valid-input` |
| --- | --- | --- |
| A value, absence, and a rejection, and it examines the whole input | Supported | Supported |
| A value, absence, and a rejection, but it stops at a match | Unsupported | Supported |
| A value and absence only | Unsupported | Supported |
| Not an empty value from absence | Unsupported | Unsupported |

An implementation that supports both requests can declare both. One that
supports only `valid-input` never declares `strict`, and its strict checks are
unsupported.

### What an adapter can do

An adapter can combine the implementation's own calls, such as a parse, a
presence test, and a read of the value. It then reports what they returned:

- **No validation.** It does not check the input on behalf of the
  implementation, and does not turn a wrong result into a rejection or an
  error because the result looks wrong.
- **No reconstruction.** It does not take a value, a length, or the presence of
  a tag from `input.octets`, and does not replace a missing answer with a
  default. If the calls do not yield a result, for example because a presence
  test reports the tag and the read fails, it does not invent one.
- **No selection.** It does not choose among several occurrences, search a
  decoded sequence, or repeat a lookup to reach another occurrence. An interface
  that offers only the whole sequence, or an iteration over it, has no lookup.
- **Oracle-blind.** It receives the standard, the configuration, the input, and
  the request, as the
  [consumer contract](../docs/architecture.md#consumer-contract) defines. It
  never receives the expected result or its alternatives. That the input is
  complete follows from the request, not from the expectation.

A consumer selects cases by edition, request, and declared support. It never
inspects `expect` to find inputs that an adapter can handle. In particular, the
accepted cases of a `strict` request are not a substitute for this edition: an
adapter that cannot reject never receives a `strict` request.

## Evidence and reporting

What a passing check shows about the selected occurrence is defined by the
[observability rules](keyed-lookup.md#observability) of edition 2. They apply
unchanged. In particular, equal values hide which occurrence was selected, and
no lookup shows the number of occurrences or whether the others were retained.

A `valid-input` result shows less than a `strict` one:

| Claim | Can a pass support it? |
| --- | --- |
| The lookup returned the correct result for this configuration, input, tag, and view | Yes |
| The implementation tells an empty value from an absent tag | Only if checks of both kinds pass |
| `first` or `last` selects the first or last occurrence | Only if a check passes in which their values differ |
| The implementation rejects malformed input, or handles it safely | No |
| The implementation examined the input after the match | No |
| The implementation conforms to the `strict` lookup of edition 2 | No |
| Every occurrence was retained, or the wire order was preserved | No |
| The implementation decodes sequences, or conforms to Fixed TLV as a whole | No |

- **An absence is weak evidence alone.** An implementation that failed to read
  the input, and has no way to say so, can also report the tag as absent. Checks
  of present tags show whether it reads such inputs.
- **Separate results.** Results are stated for each edition, request, and view.
  A `valid-input` result is never added to a `strict` one, and neither replaces
  the other, even for the same octets and the same tag.
- **Named guarantee.** A published statement says that the input was guaranteed
  to be valid. It shows strict lookup and strict sequence decoding beside it,
  as unsupported if the adapter does not declare them. They are not passed,
  failed, or omitted.
- **Strict checks stay in use.** An implementation that supports the `strict`
  lookup is still tested with edition 2. This edition is not an easier
  alternative to it.

## Not part of this edition

The valid-input lookup edition defines none of the following. A case cannot
request them:

- Any expected rejection, and any input that is not a complete sequence.
- A weaker guarantee, such as an input that is complete only up to the match.
- Returning all occurrences (#71), counting them, or selecting one by position.
- Decoding or encoding on guaranteed valid input (#72).
- Lookup by several tags, by part of a tag, or inside a value.

## Examples

These examples are informative. The results were derived from the clauses
above, not taken from an implementation. A configuration is written as tag
width and byte order, then length width and byte order, with BE for big-endian
and LE for little-endian. Input octets are spaced by element.

### Valid inputs

| Configuration | Input | Tag | `first` | `last` | `any` |
| --- | --- | --- | --- | --- | --- |
| 1 BE, 1 BE | (empty) | `10` | `[]` | `[]` | `[]` |
| 1 BE, 1 BE | `1001ab` `2000` `1001cd` | `10` | `["ab"]` | `["cd"]` | `["ab"]` or `["cd"]` |
| 1 BE, 1 BE | `1001ab` `2000` `1001cd` | `20` | `[""]` | `[""]` | `[""]` |
| 1 BE, 1 BE | `1001ab` `2000` `1001cd` | `30` | `[]` | `[]` | `[]` |
| 1 BE, 1 BE | `1000` `1001ab` | `10` | `[""]` | `["ab"]` | `[""]` or `["ab"]` |
| 1 BE, 1 BE | `1001ab` `1001cd` `1001ab` | `10` | `["ab"]` | `["ab"]` | `["ab"]` or `["cd"]` |
| 1 BE, 1 BE | `10032001ab` | `20` | `[]` | `[]` | `[]` |
| 1 BE, 1 BE | `1001ab` `2002cdef` | `10` | `["ab"]` | `["ab"]` | `["ab"]` |
| 2 LE, 1 BE | `341201ab` | `1234` | `["ab"]` | `["ab"]` | `["ab"]` |

In the sixth row, `first` and `last` pass with equal values, so they do not
show which occurrence was selected. In the seventh, the value resembles an
element with the tag `20`, but no element has that tag.

### Excluded inputs

None of these inputs can be used in a case of this edition, for any view. The
last column is the result of the `strict` lookup of edition 2, which tests them:

| Configuration | Input | Tag | Complete occurrence before the end | `strict` result |
| --- | --- | --- | --- | --- |
| 1 BE, 1 BE | `1001ab` `20` | `10` | Yes | `truncated.header.length` |
| 1 BE, 1 BE | `1001ab` `2002cd` | `10` | Yes | `truncated.value` |
| 1 BE, 1 BE | `1001ab` `2002cd` | `30` | No | `truncated.value` |
| 1 BE, 1 BE | `1001ab` `1002cd` | `10` | Yes | `truncated.value` |
| 2 LE, 1 BE | `341201ab` `12` | `1234` | Yes | `truncated.header.tag` |

The second row differs from the eighth valid input only in the last octet, `ef`.
A lookup that stops at the match returns `["ab"]` for both, but only the
complete input is in the domain.

### Observations

All rows use the input `1001ab` `2000` `1001cd` with one-octet fields:

| Tag and view | Behavior of the implementation | Observation | Result |
| --- | --- | --- | --- |
| `10`, `first` | Stops at the first match | `["ab"]` | Pass |
| `10`, `first` | Keeps the last value of a repeated tag | `["cd"]` | Fail |
| `10`, `any` | Keeps the last value of a repeated tag | `["cd"]` | Pass |
| `20`, `first` | Reports an empty value as absent | `[]` | Fail |
| `30`, `first` | Reports an absent tag as an empty value | `[""]` | Fail |
| `10`, `first` | Refuses repeated tags | Reject | Fail |
| `10`, `first` | Crashes | None | Error |
| `10`, `first` | Is specified to give the same answer for an empty value and an absent tag | Not executed | Unsupported |

### Case fragment

This fragment states the normative part of a case for the second valid input.
`<edition>` stands for the number that the registration assigns.

```json
{
  "normative": {
    "standard": { "ref": "urn:opentlv:corpus:standard:fixed:<edition>", "rules": "flat" },
    "configuration": {
      "tag": { "width": 1, "byte_order": "big-endian" },
      "length": { "width": 1, "byte_order": "big-endian" }
    },
    "input": { "octets": "1001ab20001001cd", "tag": "10" },
    "assertions": [
      {
        "key": "lookup-first",
        "request": { "operation": "lookup", "strictness": "valid-input", "view": "first" },
        "clauses": ["valid-input.accept", "lookup.match", "lookup.first", "representation.selected"],
        "expect": { "result": { "outcome": "accept", "selected": ["ab"] } }
      },
      {
        "key": "lookup-last",
        "request": { "operation": "lookup", "strictness": "valid-input", "view": "last" },
        "clauses": ["valid-input.accept", "lookup.match", "lookup.last", "representation.selected"],
        "expect": { "result": { "outcome": "accept", "selected": ["cd"] } }
      },
      {
        "key": "lookup-any",
        "request": { "operation": "lookup", "strictness": "valid-input", "view": "any" },
        "clauses": ["valid-input.accept", "lookup.match", "lookup.any", "representation.selected"],
        "expect": {
          "one_of": [
            { "outcome": "accept", "selected": ["ab"] },
            { "outcome": "accept", "selected": ["cd"] }
          ],
          "basis": "permitted-alternatives"
        }
      }
    ]
  }
}
```

## Decisions

This section is informative.

| Decision | Selected | Not selected, and why |
| --- | --- | --- |
| Where it is defined | A new edition with the three requests | New requests in edition 2, whose lists never change |
| How the guarantee is stated | In `request.strictness` | A capability, which would let an adapter without rejections declare `strict` and be excused from some of its checks; a new view, which would mix the guarantee with the selection |
| Incomplete input after a match | An invalid document | A valid case that expects the match, which would make validity depend on the queried tag and on how far an implementation reads |
| Unexpected rejection | A failed check without a registered reason | The `truncated` reasons, which are never true for a valid input; unsupported, which would hide a wrong rejection |
| Reuse of the accepted edition 2 cases | New cases with their own IDs, which can use the same inputs | Selecting them by their expectation, which would leak the oracle into the selection and count a partial run as strict lookup |
| Edition number | Assigned at registration | A reserved number, which would make editions wait for each other |
