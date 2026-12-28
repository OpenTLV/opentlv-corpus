<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Fixed TLV keyed lookup contract

This document is the normative contract of keyed lookup in the Fixed TLV
domain: given an input and a tag, which value a lookup returns, when the tag
is absent, and when the input is rejected. It defines edition 2 of the
[Fixed TLV contract](README.md), which adds lookup beside the strict sequence
decode of edition 1 and changes nothing in edition 1.

The contract is implementation-neutral. No library API or observed behavior
defines what a lookup means. Everything in this document is normative except
the [examples](#examples), the [decisions](#decisions), and the parts marked
informative.

## Identity and status

| Member | Value |
| --- | --- |
| `normative.standard.ref` | `urn:opentlv:corpus:standard:fixed:2` |
| `normative.standard.rules` | `flat`, with the same meaning as in edition 1 |
| Payload schema | `urn:opentlv:corpus:schema:fixed:2` |

The requests, clauses, and capabilities of a registered edition
[never change](../docs/test-case-contract.md#registry), so lookup cannot be
added to edition 1. Edition 2 defines only lookup requests. It does not
replace edition 1, which remains the only edition that defines `decode`, and
no edition 1 case moves to edition 2.

Edition 2 is defined here (#56) and registered (#57). Its requests, clauses,
reasons, and capabilities are therefore fixed. The registry names
`fixed/README.md`, the entry point of the domain, as its contract; that
document refers to this one for edition 2.
[Keyed lookup compatibility](../docs/keyed-lookup-compatibility.md) describes
how consumers handle the edition.

### Rules taken from edition 1

Edition 2 uses these clauses of edition 1 with the same IDs and meaning:

- `configuration.tag` and `configuration.length`
- `element.layout`, `element.tag`, `element.length`, and `element.value`
- `sequence.layout` and `sequence.empty`
- `representation.octets` and `representation.tag`

It also uses the five [rejection reasons](README.md#rejection-reasons) of
edition 1 unchanged. It does not include the `decode.*` clauses or
`representation.result`, which describe the decode operation.

## Request

A lookup has three inputs: a format configuration, the octets to search, and
the queried tag. The request states how an occurrence is selected.

| Member | Value |
| --- | --- |
| `configuration` | As in edition 1 |
| `input.octets` | The whole input, as an octet string |
| `input.tag` | The queried tag |
| `request.operation` | `lookup` |
| `request.strictness` | `strict` |
| `request.view` | `first`, `last`, or `any` |

- **`lookup.subject`.** The subject of a lookup is the whole of
  `input.octets`, read as one sequence under the case configuration, together
  with one queried tag. A different queried tag is a different subject, and
  therefore a different case.
- **`representation.query`.** `input.tag` is the queried tag in the form that
  `representation.tag` defines: its integer value, most significant octet
  first, with exactly two digits per octet of the configured tag width. It
  does not depend on the tag byte order and is not the wire form of the tag.

Every tag that the configured width can hold can be queried, including zero
and all ones. A queried tag of any other width makes the case document
invalid. It is never a lookup result.

## Result

A lookup has one of three results. The first two are acceptances:

| Result | Representation |
| --- | --- |
| An occurrence was selected | `{"outcome": "accept", "selected": [<value>]}` |
| The tag is absent | `{"outcome": "accept", "selected": []}` |
| The input was rejected | `{"outcome": "reject", "reason": <reason>}` |

- **`lookup.match`.** An occurrence is an element of the sequence whose tag
  equals the queried tag as an unsigned integer. Only elements of the
  sequence are compared: octets inside a value never match, even if they
  resemble an element.
- **`lookup.accept`.** A lookup accepts the input if, and only if,
  `input.octets` is exactly the concatenation of zero or more complete
  elements. Whether the tag occurs does not affect acceptance.
- **`lookup.absent`.** If an accepted input has no occurrence, the tag is
  absent and no value is selected. This includes every lookup in the empty
  sequence. Absence is not a rejection.
- **`lookup.reject`.** Any other input is rejected, for every queried tag and
  every view, including when a complete occurrence precedes the incomplete
  element. The reason depends only on where the input ends:

  | The input ends | Reason |
  | --- | --- |
  | With at least one but fewer than the tag width octets left at the start of an element | `truncated.header.tag` |
  | After a complete tag, with fewer than the length width octets left | `truncated.header.length` |
  | After a complete header, with fewer value octets left than the length declares | `truncated.value` |

  The declared length is compared with the remaining octets as exact
  integers, however large it is. A rejection carries no value.
- **`representation.selected`.** `selected` is always present in an
  acceptance and holds at most one octet string: the value of the selected
  occurrence. An empty array means that the tag is absent. An array with one
  empty string means that the selected occurrence has an empty value. An
  acceptance has no other member, and it never states how many occurrences
  there are or where the selected one is.

Edition 1 and edition 2 accept and reject the same octets for the same
reasons. Fixed TLV has no malformed input other than an incomplete one,
because every tag and length value is valid.

## Occurrence selection

The view states which occurrence is selected. The three views differ only
when the queried tag repeats:

- **`lookup.first`.** The view `first` selects the occurrence that comes
  first in the input.
- **`lookup.last`.** The view `last` selects the occurrence that comes last
  in the input.
- **`lookup.any`.** The view `any` selects one occurrence and permits it to
  be any of them. It is for a lookup that returns a single result and does
  not specify which occurrence that is.

| Occurrences of the queried tag | `first` | `last` | `any` |
| --- | --- | --- | --- |
| None | Absent | Absent | Absent |
| One | Its value | Its value | Its value |
| Several | The value of the first | The value of the last | The value of any one of them |

`first` and `last` have exactly one correct result for each subject, so their
assertions use `result`. An `any` assertion also uses `result`, unless the
occurrences have at least two distinct values. It then uses `one_of`, with one
result per distinct value in order of first occurrence, and the basis
`permitted-alternatives`.

The views are different requests even where their results coincide. A result
for one view is never reported as a result for another.

## Applicability

The supported requests are the capability declaration for lookup: an adapter
declares each view that its implementation provides. Edition 2 registers no
capabilities, so its assertions omit `requires`.

- **Declare the specified behavior.** `first` or `last` is declared when the
  implementation specifies that selection, by its documentation or its
  design. `any` is declared when the implementation returns one occurrence
  without specifying which. The declaration never depends on the results of
  individual checks.
- **Observe the implementation's lookup.** The observation comes from the
  lookup that the implementation offers. An adapter does not build a lookup
  from a decoded sequence, select among occurrences itself, or validate the
  input on behalf of the implementation. It can combine the implementation's
  own calls, such as a parse, a presence test, and a read.
- **Distinguishable results.** An implementation supports a request only if
  its interface can tell a selected value, including an empty one, from
  absence, and both from a rejection. How it signals them, such as with a
  null result or an exception, does not matter.
- **Strict only.** An implementation that is specified to stop at a match
  without examining the rest of the input does not support `strict`. One that
  is specified to read the whole input, but accepts an incomplete one,
  supports the request and fails the check.

| Situation | Consumer result |
| --- | --- |
| The adapter does not support edition 2, the configuration, or the requested view | Unsupported |
| The input or the queried tag exceeds a limit of the implementation | Unsupported |
| The implementation crashes, times out, or returns a malformed response | Error |
| The implementation reports a present tag as absent, an absent tag as present, or another value than the selected one | Fail |
| The implementation accepts an incomplete input, or rejects a complete one | Fail |

An absent tag is an accepted result. It is never reported as unsupported or as
an error. As in edition 1, a declared length larger than the remaining input
is `truncated.value`, never an implementation limit, and the reason match of a
rejection is reported separately from the verdict.

## Observability

A check supports a claim only about what its result shows. In this table,
*distinct* means that all occurrences of the queried tag have pairwise
different values:

| Property | `lookup` `first` or `last` | `lookup` `any` | `decode` `sequence` (edition 1) |
| --- | --- | --- | --- |
| Whether the queried tag occurs | Observed | Observed | Observed, for every tag |
| Which occurrence was selected | Observed if distinct | Observed if distinct, but every choice is correct | Not applicable; all are returned |
| Number of occurrences | Not observable | Not observable | Observed |
| Values of the other occurrences | Not observable | Not observable | Observed |
| Order among occurrences of one tag | Only that the selected one is first or last, if distinct | Not observable | Observed, except between equal values |
| Order among elements with different tags | Not observable | Not observable | Observed |

- **Equal values hide the selection.** If the first and last occurrences have
  the same value, `first` and `last` have the same result, and a pass does
  not show which occurrence was selected. A single occurrence shows nothing
  about selection either.
- **Unobserved is not lost.** A lookup that returns the first or the last
  value does not show whether the implementation retained, discarded, or
  overwrote the other occurrences. This stays unknown. It is neither a pass
  nor a failure.
- **A wrong selection is not proof of loss.** If `first` is requested and a
  later value is returned, the check fails because of the selection. The
  result does not show whether the first value was lost.
- **Combining lookups does not give a sequence.** If the values differ,
  passing both `first` and `last` on the same octets shows that both values
  are reachable. Even a lookup of every tag never shows the number of
  occurrences, any occurrence between the first and the last, or the order
  among different tags.

## Lookup conformance and decode conformance

A passing lookup check establishes that the implementation returned the
correct result for that configuration, input, tag, and view. Passing every
applicable lookup check establishes conformance with those checks only. It
never establishes strict sequence decoding or full Fixed TLV conformance,
because no lookup observes the number of elements or their order.

The reverse also holds: passing the decode checks of edition 1 does not
establish lookup behavior. Results for the two operations are therefore
stated separately, and a statement about lookup names the edition and the
view. For an implementation that offers only lookup, strict sequence decoding
is unsupported. It is not passed, failed, or omitted.

## Not part of edition 2

Edition 2 defines none of the following. A case cannot request them:

- Returning all occurrences, counting them, or selecting one by position.
- Rejecting an input because a tag repeats. Repeated tags are valid in Fixed
  TLV.
- Lookup that stops at a match without examining the rest of the input, and
  every other lenient lookup.
- Lookup by several tags, by part of a tag, or inside a value.
- Enumerating the tags, and any operation that changes the input.

## Examples

These examples are informative. All tag and length fields are one octet wide,
except in the last two rows, where the tag field has two octets in
little-endian order. Input octets are spaced by element.

| Input | Tag | `first` | `last` | `any` |
| --- | --- | --- | --- | --- |
| (empty) | `10` | `[]` | `[]` | `[]` |
| `1001ab` `2000` `1001cd` | `10` | `["ab"]` | `["cd"]` | `["ab"]` or `["cd"]` |
| `1001ab` `2000` `1001cd` | `20` | `[""]` | `[""]` | `[""]` |
| `1001ab` `2000` `1001cd` | `30` | `[]` | `[]` | `[]` |
| `1000` `1001ab` | `10` | `[""]` | `["ab"]` | `[""]` or `["ab"]` |
| `1001ab` `1001ab` | `10` | `["ab"]` | `["ab"]` | `["ab"]` |
| `10032001ab` | `20` | `[]` | `[]` | `[]` |
| `0000` | `00` | `[""]` | `[""]` | `[""]` |
| `1001ab` `20` | `10` | `truncated.header.length` | `truncated.header.length` | `truncated.header.length` |
| `1001ab` `2002cd` | `10` | `truncated.value` | `truncated.value` | `truncated.value` |
| `1001ab` `2002cd` | `30` | `truncated.value` | `truncated.value` | `truncated.value` |
| `341201ab` | `1234` | `["ab"]` | `["ab"]` | `["ab"]` |
| `341201ab` `12` | `1234` | `truncated.header.tag` | `truncated.header.tag` | `truncated.header.tag` |

This fragment states the normative part of a case for the second row. The
example case `example.case.000004` in
[`examples/cases/`](../examples/README.md) is a complete case for the same
subject with all three views.

```json
{
  "normative": {
    "standard": { "ref": "urn:opentlv:corpus:standard:fixed:2", "rules": "flat" },
    "configuration": {
      "tag": { "width": 1, "byte_order": "big-endian" },
      "length": { "width": 1, "byte_order": "big-endian" }
    },
    "input": { "octets": "1001ab20001001cd", "tag": "10" },
    "assertions": [
      {
        "key": "lookup-first",
        "request": { "operation": "lookup", "strictness": "strict", "view": "first" },
        "clauses": ["lookup.match", "lookup.first", "representation.selected"],
        "expect": { "result": { "outcome": "accept", "selected": ["ab"] } }
      },
      {
        "key": "lookup-any",
        "request": { "operation": "lookup", "strictness": "strict", "view": "any" },
        "clauses": ["lookup.match", "lookup.any", "representation.selected"],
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
| Where lookup is defined | Edition 2, with lookup requests only | An addition to edition 1, whose lists are fixed; an edition 2 that repeats `decode`, which would define the same check in two editions |
| How the selection is stated | In `request.view` | A capability alone: `requires` is never passed to the adapter, so it would not know which occurrence to request. A capability in addition would only repeat the declared request |
| Where the queried tag is stated | In `input`, whose members the domain defines | In `request`, whose members are the same for every domain and closed |
| Absent tag | An acceptance with an empty `selected` | A rejection, because the input is valid; an omitted member, which an incomplete response could produce by accident; a separate presence flag, which `selected` already determines |
| Incomplete input after a match | Rejection | Returning the match, which would make the result depend on how far an implementation reads |
| Unspecified selection | The view `any`, with every occurrence permitted | Treating it as `first` or `last`, which would turn an observed choice into an expectation |
