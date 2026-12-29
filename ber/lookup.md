<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# BER-TLV strict lookup

This document is the normative contract of the two strict lookups of BER-TLV: which outermost
elements an implementation returns for a queried identifier, when the identifier is absent, and when
the input is rejected. The format rules are those of the [BER-TLV contract](README.md#format-rules)
and of the [structural decode](structural-decode.md#structure).

Everything in this document is normative except the [examples](#examples) and the parts marked
informative.

## Requests

| Member | First occurrence | All occurrences |
| --- | --- | --- |
| `request.operation` | `lookup` | `lookup` |
| `request.strictness` | `strict` | `strict` |
| `request.view` | `first` | `all` |
| `input.octets` | The whole input | The whole input |
| `input.identifier` | The queried identifier | The queried identifier |
| Accepted result | `selected`, at most one element | `selected`, every occurrence |

The format, the rule set `framing`, and the empty configuration are those of the
[BER-TLV contract](README.md#identity-and-requests). The two requests are independent of each other,
of every decode, and of the lookups of Fixed TLV: support for one never implies support for another.
No `valid-input` lookup is registered, and a strict one does not imply it.

- **`lookup.subject`.** The subject is the whole of `input.octets`, read as one sequence, together with
  one queried identifier. Nothing about the octets is guaranteed. Another identifier is another
  subject, and therefore another case.
- **`representation.query`.** `input.identifier` is the queried identifier in the form of
  [`representation.identifier`](README.md#representation): all identifier octets, with the class,
  bit 6, and every octet of a high tag number.

A query that is not the [only form of its tag](README.md#identifier-octets), or that has the reserved
tag, makes the case an invalid document, which the payload schema rejects. It is never an absent
identifier and never a rejection.

## Search

- **`lookup.scope`.** Only the outermost elements are searched. A descendant never matches, whatever the
  form of its parent. The contents of a primitive element and end-of-contents octets are no elements
  and never match.
- **`lookup.match`.** An *occurrence* is an outermost element whose identifier octets are equal to the
  queried ones, in number and value. Nothing else about the element is compared.

Three consequences of the match:

- **Bit 6 counts.** `04` and `24` have the same class and tag number, but they are different
  identifiers.
- **No number is needed.** Every tag has one form, so equal octets mean an equal class, bit 6, and tag
  number. This also applies above 2^64 − 1.
- **The length does not count.** Elements with different forms or numbers of length octets match in
  the same way.

An implementation that also searches descendants performs another operation.

## Acceptance and rejection

- **`lookup.accept`.** The lookup accepts the input if, and only if, the structural decode accepts it, as
  [`tree.accept`](structural-decode.md#decode) defines. Whether the identifier occurs does not affect
  this.
- **`lookup.absent`.** If an accepted input has no occurrence, the identifier is absent and nothing is
  selected. This includes every lookup in the empty input, and an identifier that only descendants have.
- **`lookup.reject`.** Any other input is rejected with the reason that
  [`tree.reject`](structural-decode.md#decode) gives for it, for every query and both views.

A defect therefore rejects the input wherever it is: before or after an occurrence, inside one, or inside
another element. `05 00` `30 03 04 02 aa` is rejected with `nesting` for the query `05`, although the
[flat decode](README.md#decode) accepts it. A rejection has no partial result.

## Selection

- **`lookup.first`.** The view `first` selects the occurrence that starts first in the input. It does not
  show whether there are others.
- **`lookup.all`.** The view `all` selects every occurrence exactly once, in wire order. Occurrences are
  never merged, sorted, or dropped, also if they are equal or empty.
- **`representation.selected`.** An accepted lookup is `{"outcome": "accept", "selected": [...]}`. Each
  entry is a whole element with all its descendants, in the form of an element of
  [`representation.tree`](structural-decode.md#representation): a primitive element has `contents`, and a
  constructed one has `elements`. The array is empty exactly if the identifier is absent. An element
  without contents or children is still an entry. A rejected lookup is
  `{"outcome": "reject", "reason": <reason>}`.

A repeated identifier is valid and never a reason to reject. Each input has exactly one expected result
for each view, so an assertion never uses `one_of`. The result does not state offsets, original length
octets, other elements, or, for `first`, the number of occurrences.

```json
{
  "normative": {
    "standard": { "ref": "urn:opentlv:corpus:standard:ber", "rules": "framing" },
    "configuration": {},
    "input": { "octets": "3080050000003000", "identifier": "30" },
    "assertions": [
      {
        "key": "lookup-first",
        "request": { "operation": "lookup", "strictness": "strict", "view": "first" },
        "clauses": ["lookup.match", "lookup.first", "representation.selected"],
        "expect": {
          "result": {
            "outcome": "accept",
            "selected": [
              {
                "identifier": "30",
                "length_form": "indefinite",
                "elements": [{ "identifier": "05", "length_form": "definite", "contents": "" }]
              }
            ]
          }
        }
      }
    ]
  }
}
```

## Rejection reasons

Both requests have the 15 reasons of the [structural decode](structural-decode.md#rejection-reasons) with
the same meaning: those below `truncated` and `malformed`, and `nesting`. An expected rejection names one
of the ten leaves. There is no reason for an absent identifier, because absence is an acceptance.

## Applicability

An adapter declares each request separately, and only if the implementation specifies a lookup among the
outermost elements in wire order.

- **Native calls can be combined.** Examples are a parse, a search, and a continuation after the previous
  match.
- **The adapter never does the work itself.** It does not filter the elements of a decode, take the first
  entry of `all` as `first`, remove descendants from the matches, or check the input. Such a result is
  evidence about the adapter and not about the implementation.
- **The indefinite form is required.** An implementation without it does not support the requests.

The [format rules and implementation limits](README.md#format-rules-and-implementation-limits) apply
unchanged. An implementation that cannot process a valid input or a query because of its size is
unsupported for the check.

## Examples

These examples are informative. `[ ]` holds the children of a constructed element, `*` marks the indefinite
form, and `/` is followed by contents.

| Input | Query | `first` | `all` |
| --- | --- | --- | --- |
| (empty) | `04` | Absent | Absent |
| `04 01 aa` `05 00` `04 01 bb` | `04` | `04`/`aa` | `04`/`aa`, `04`/`bb` |
| `04 00` `04 81 00` | `04` | `04`/(empty) | `04`/(empty), `04`/(empty) |
| `24 03 04 01 aa` | `04` | Absent | Absent |
| `24 03 04 01 aa` | `24` | `24`[`04`/`aa`] | `24`[`04`/`aa`] |
| `30 80 05 00 00 00` `05 00` | `05` | `05`/(empty) | `05`/(empty) |
| `30 80 05 00 00 00` `30 00` | `30` | `30`\*[`05`/(empty)] | `30`\*[`05`/(empty)], `30`[] |
| `04 02 05 00` | `05` | Absent | Absent |
| `05 00` `30 03 04 02 aa` | `05` | Reject, `nesting` | Reject, `nesting` |
| `05 00` `04 02 aa` | `05` | Reject, `truncated.value` | Reject, `truncated.value` |
| `05 00` `00 00` | `30` | Reject, `malformed.tag.reserved` | Reject, `malformed.tag.reserved` |

X.690 defines no lookup. The clauses `lookup.*`, `representation.query`, and `representation.selected` are
defined only by this contract. The clauses of the format keep [their sources](README.md#source-clauses).
