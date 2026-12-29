<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# BER-TLV structural decode

This document is the normative contract of the strict decode with the view `tree`. The
decode reads every constructed element down to its primitive elements and returns the
nested structure. The format rules are those of the
[BER-TLV contract](README.md#format-rules), and this document adds the rules for the
contents of constructed elements, the operation, its result, and its rejection reasons.

Everything in this document is normative except the [procedure](#procedure), the
[examples](#examples), the [source clauses](#source-clauses), and the parts marked
informative.

## Request

| Member | Value |
| --- | --- |
| `request.operation` | `decode` |
| `request.strictness` | `strict` |
| `request.view` | `tree` |

The format, the rule set `framing`, the empty configuration, and the input `octets` are the
same as for the [decode with the view `sequence`](README.md#decode). The two requests are
independent: support for one never implies support for the other. The clauses `decode.*` and
`representation.result` belong to the view `sequence` only, and the clauses defined below to
the view `tree` only.

## Structure

An element is *open* from the end of its length octets until its own end. The *parent* of an element is
the innermost element that is open when the element starts.

- **`structure.children`.** The contents of a constructed element are zero or more complete
  elements, its children, directly one after another. This applies to both forms of the
  length and at every depth. The contents of a primitive element are opaque and have no
  children.
- **`structure.boundary`.** The children of an element with the definite form occupy exactly
  its content octets. The end of these contents is a boundary for every descendant: no
  octet of a descendant lies after it, including the end-of-contents octets of a descendant
  with the indefinite form. Octets after the boundary never complete a descendant.
- **`structure.no-end-of-contents`.** Only an element with the indefinite form has
  end-of-contents octets. Where the next element of the outermost sequence or of a parent with
  the definite form can start, an octet `00` is an identifier octet with the reserved tag. It
  ends neither the parent nor an element that contains the parent.

`structure.boundary` can end an element only after its last child is complete. An element with
the indefinite form inside a definite one therefore needs its end-of-contents octets before
the boundary.

## Decode

- **`tree.subject`.** The subject is the whole input, read as one sequence. Nothing about the
  input is guaranteed.
- **`tree.read`.** The decode reads the elements in wire order. After the length octets of a
  constructed element, it reads its children in the same way, at any depth. It does not
  examine the contents of a primitive element.
- **`tree.accept`.** The decode accepts the input if, and only if, the input is exactly the
  concatenation of zero or more complete elements, and the contents of every constructed
  element are a valid structure. The result lists every outermost element in input order,
  with its children nested in input order.
- **`tree.reject`.** Otherwise the decode rejects the input. The *limit* of an element is the
  end of the contents of the innermost open element with the definite form. If no such element
  is open, it is the end of the input. The octets are read in wire order, and the reason is that
  of the first condition below that the octets read so far establish:

  | Condition | Limit is the end of the input | Limit is the end of a definite element |
  | --- | --- | --- |
  | The limit is reached before the last identifier octet of an element that has started | `truncated.header.tag` | `nesting` |
  | The first digit of a high tag number is zero, or the whole number is at most 30 | `malformed.tag.non-minimal` | The same |
  | The identifier is `00` or `20`, except where `00` starts end-of-contents octets | `malformed.tag.reserved` | The same |
  | The limit is reached before the first length octet or before the last count octet | `truncated.header.length` | `nesting` |
  | The first length octet is `ff` | `malformed.length.reserved` | The same |
  | The first length octet is `80`, and the element is primitive | `malformed.length.indefinite-primitive` | The same |
  | The definite length is greater than the number of octets left before the limit | `truncated.value` | `nesting` |
  | The limit is reached at a child boundary of an open element with the indefinite form, or directly after an octet `00` at such a boundary | `truncated.end-of-contents` | `nesting` |
  | At a child boundary of an open element with the indefinite form, `00` is followed by another octet than `00` | `malformed.end-of-contents` | The same |

  A length is compared as an exact integer, whatever its size.

A child boundary is defined by [`end-of-contents.match`](README.md#end-of-contents-octets). In
the last two rows, the element is the innermost open one.

A rejection has no partial result, and each input has exactly one expected result, so an
assertion of this request never uses `one_of`.

Three consequences of the table:

- **The limit decides, and not the input.** `30 03 04 02 aa` and `30 03 04 02 aa bb` are both
  `nesting`. In the second input the next octet exists, but it is not part of the parent. A
  child that crosses its parent is never `truncated`, even if the input ends as well.
- **An element is checked before its children.** `30 05 1f 1e 00` is `truncated.value`: the
  length of the outer element is read before the malformed child.
- **A defect in the octets that are present comes first.** `30 02 1f 80` is
  `malformed.tag.non-minimal`, although the identifier would also cross the parent.

### Relation to the sequence view

The decode with the view `sequence` reads a part of the headers that this decode reads, in the
same order. For the same input:

| Expected with `sequence` | Expected with `tree` |
| --- | --- |
| A rejection | A rejection. The reason is the same, or `nesting` or a leaf of `malformed` for an earlier defect inside a definite element |
| An acceptance without constructed elements | An acceptance with the same elements |
| An acceptance with a constructed element | An acceptance with the same identifiers and forms of the outermost elements, or a rejection with `nesting` or a leaf of `malformed` |

These statements follow from the two contracts. They relate expectations and never support:
a pass with one view is no evidence for the other one.

### Procedure

This procedure is informative. It accepts and rejects the same inputs as the clauses above,
with the same reasons. It keeps a stack of open elements, each with the form of its length and
its limit. An empty stack has the end of the input as its limit, and an element with the
indefinite form takes over the limit below it on the stack. *Reject at the limit* means
`nesting` if an element with the definite form is on the stack, and the stated reason
otherwise.

1. While the top of the stack has the definite form and no octets are left before its limit,
   close it.
2. If no octets are left before the limit: accept if the stack is empty, and otherwise reject at
   the limit with `truncated.end-of-contents`.
3. If the top of the stack has the indefinite form and the next octet is `00`: reject at the
   limit with `truncated.end-of-contents` if it is the last octet before the limit, and reject
   with `malformed.end-of-contents` if the octet after it is not `00`. Otherwise close the
   element and go to step 1.
4. Read the identifier. Reject at the limit with `truncated.header.tag`, or reject with
   `malformed.tag.non-minimal` or `malformed.tag.reserved`.
5. Read the length. Reject at the limit with `truncated.header.length`, or reject with
   `malformed.length.reserved` or `malformed.length.indefinite-primitive`.
6. For the definite form, reject at the limit with `truncated.value` if fewer octets are left
   before the limit than the length states.
7. Put a constructed element on the stack. For the definite form, its limit is the end of its
   contents. Skip the contents of a primitive element. Go to step 1.

## Representation

The clauses `representation.octets`, `representation.identifier`, and
`representation.length-form` of the [BER-TLV contract](README.md#representation) apply, and so
does [everything that the result does not state](README.md#representation), such as the
original length octets.

- **`representation.tree`.** An accepted decode is `{"outcome": "accept", "elements": [...]}`.
  A primitive element is `{"identifier": <octets>, "length_form": "definite", "contents":
  <octets>}`. A constructed element is `{"identifier": <octets>, "length_form": <form>,
  "elements": [...]}` with its children in input order, and an empty array if it has none.
  A constructed element never has `contents`, and a primitive one never has `elements`. A
  rejected decode is `{"outcome": "reject", "reason": <reason>}`.

End-of-contents octets are not a member at any depth. They are neither an element nor part of
an element's children, but they belong to the
[extent](README.md#element) of their element. A decoder that does not consume them, or reports
them as a child, returns another result or rejects the input.

```json
{
  "normative": {
    "standard": { "ref": "urn:opentlv:corpus:standard:ber", "rules": "framing" },
    "configuration": {},
    "input": { "octets": "3080a1030401aa00000500" },
    "assertions": [
      {
        "key": "decode-tree",
        "request": { "operation": "decode", "strictness": "strict", "view": "tree" },
        "clauses": ["structure.children", "end-of-contents.match", "representation.tree"],
        "expect": {
          "result": {
            "outcome": "accept",
            "elements": [
              {
                "identifier": "30",
                "length_form": "indefinite",
                "elements": [
                  {
                    "identifier": "a1",
                    "length_form": "definite",
                    "elements": [
                      { "identifier": "04", "length_form": "definite", "contents": "aa" }
                    ]
                  }
                ]
              },
              { "identifier": "05", "length_form": "definite", "contents": "" }
            ]
          }
        }
      }
    ]
  }
}
```

### Contents and extent

For the first element of the example above:

| Part | Octets | In the result |
| --- | --- | --- |
| Contents of `30` | `a1 03 04 01 aa` | As the child `a1` |
| End-of-contents octets of `30` | `00 00` | No |
| Extent of `30` | `30 80 a1 03 04 01 aa 00 00` | No. The next element, `05`, starts directly after it |

The closing octets are excluded from the contents and included in the extent. The extent also
counts for the parent: in `30 04 a0 80 00 00`, the child `a0` has no contents and fills all four
content octets of `30`.

## Rejection reasons

The request has the 14 reasons of the [BER-TLV contract](README.md#rejection-reasons) with the
same meaning, and one more:

| Reason | Parent | Meaning |
| --- | --- | --- |
| `nesting` | None | An element does not end inside the contents of a definite element that contains it |

`nesting` is a leaf without a parent. It is not a child of `truncated`, because the input can
have all octets that the element needs, and not a child of `malformed`, because each field is
valid on its own.

## Limits

The [format rules and implementation limits](README.md#format-rules-and-implementation-limits)
apply unchanged. The number of open elements counts here for both forms of the length. An
implementation that reaches its greatest depth reports a limit, so the check is unsupported and
not failed. A length that no native integer can hold is `truncated.value` or `nesting`, because
the element does not fit at any size.

An adapter that builds the tree itself, for example by calling a flat decoder again for the
contents of each constructed element, tests its own traversal. It does not declare this
request for the implementation.

## Examples

These examples are informative. `[ ]` holds the children of a constructed element, and `*` marks
the indefinite form.

| Input | Expected result | Clauses shown |
| --- | --- | --- |
| (empty) | Accept, no elements | `sequence.empty` |
| `30 00` | Accept: `30`[] | `structure.children` |
| `30 03 0401aa` | Accept: `30`[`04`/`aa`] | `structure.children` |
| `30 04 a0800000` | Accept: `30`[`a0`*[]] | `structure.boundary` |
| `30 80 a0020500 0000` | Accept: `30`*[`a0`[`05`/(empty)]] | `end-of-contents.match` |
| `04 02 0402` | Accept: `04`/`0402` | `element.contents` |
| `30 03 0402aa` | Reject, `nesting` | `structure.boundary` |
| `30 03 0402aa` `bb` | Reject, `nesting` | `structure.boundary` |
| `30 03 a08000` `00` | Reject, `nesting` | `structure.boundary` |
| `30 02 0000` | Reject, `malformed.tag.reserved` | `structure.no-end-of-contents` |
| `30 80 30020000 0000` | Reject, `malformed.tag.reserved` | `structure.no-end-of-contents` |
| `30 05 0401aa` | Reject, `truncated.value` | `element.contents` |

## Source clauses

This mapping is informative. The clauses of the [BER-TLV contract](README.md#source-clauses) keep
their sources.

| Clause ID | X.690 (02/2021) |
| --- | --- |
| `structure.children` | 3.2, 3.10. Clause 3.2 names one or more data values, and the types from clause 8.9 on also permit zero, as in 8.10.2. How many children a type requires is not part of this contract |
| `structure.boundary` | 3.2 with 3.6, 8.1.1.1, and 8.1.3.3: the contents are complete encodings, and the length states their number of octets |
| `structure.no-end-of-contents` | 8.1.1.2, 8.1.5, with X.680, 8.4 |
| `tree.*`, `representation.tree` | None: defined by this contract |
