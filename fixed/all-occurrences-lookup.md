<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Fixed TLV all-occurrences lookup contract

This document is the normative contract of the keyed lookup that returns every
occurrence of a tag in the Fixed TLV domain. It defines two independent requests
of the [Fixed TLV contract](README.md): one in which the implementation decides
whether the input is complete, and one in which the Corpus guarantees it. Both
match tags exactly as the [keyed lookup](keyed-lookup.md) and the
[valid-input lookup](valid-input-lookup.md) do, and change nothing in any other
request.

The contract is implementation-neutral. No library API or observed behavior
defines what a lookup means. Everything in this document is normative except
the [examples](#examples), the [decisions](#decisions), and the parts marked
informative.

## Identity and status

| Member | Value |
| --- | --- |
| `normative.standard.ref` | `urn:opentlv:corpus:standard:fixed` |
| `normative.standard.rules` | `flat`, as the [Fixed TLV contract](README.md#identity-and-requests) defines it |
| Payload schema | `urn:opentlv:corpus:schema:fixed` |

Both requests are defined here (#96) and registered (#97). Their meaning,
clauses, reasons, and capabilities therefore
[never change](../docs/test-case-contract.md#registry). The registry names
`fixed/README.md`, the entry point of the domain, as the contract of the format;
that document refers to this one for these requests.

### Rules taken from other contracts

The all-occurrences lookup uses these clauses with the same IDs and meaning:

| Defined in | Clauses |
| --- | --- |
| [Fixed TLV contract](README.md) | `configuration.tag`, `configuration.length`, `element.layout`, `element.tag`, `element.length`, `element.value`, `sequence.layout`, `sequence.empty`, `representation.octets`, `representation.tag` |
| [Keyed lookup](keyed-lookup.md) | `lookup.subject`, `lookup.match`, `lookup.accept`, `lookup.reject`, `lookup.absent`, `representation.query` |
| [Valid-input lookup](valid-input-lookup.md) | `valid-input.guarantee` |

`lookup.accept` and `lookup.reject` apply to the `strict` request only, and
`valid-input.guarantee` to the `valid-input` request only. The `strict` request
also uses the five [rejection reasons](README.md#rejection-reasons) of the strict
decode unchanged.

The requests do not include `lookup.first`, `lookup.last`, and `lookup.any`,
which select one occurrence. They do not include `representation.selected` of the
keyed lookup and `valid-input.accept` of the valid-input lookup either, which
permit at most one value. The clauses `lookup.all`, `representation.selected-all`, and
`valid-input.accept-all` below take their place.

## Requests

| Member | Strict request | Valid-input request |
| --- | --- | --- |
| `configuration` | As in the [Fixed TLV contract](README.md#configuration) | The same |
| `input.octets` | The whole input, complete or not, as an octet string | The whole input, a complete sequence, as an octet string |
| `input.tag` | The queried tag, as in the [keyed lookup](keyed-lookup.md#request) | The same |
| `request.operation` | `lookup` | `lookup` |
| `request.strictness` | `strict` | `valid-input` |
| `request.view` | `all` | `all` |

These are the only requests with the view `all`. As in the
[valid-input lookup](valid-input-lookup.md#request), `strictness` states who is
responsible for the input. For a complete input, both requests have the
same expected result.

A case has at most one assertion for each request. A case with a complete input
can have both. A case with an incomplete input can have only the `strict`
assertion.

## Result

| Result | Representation | `strict` | `valid-input` |
| --- | --- | --- | --- |
| The tag occurs | `{"outcome": "accept", "selected": [<value>, ...]}` | Yes | Yes |
| The tag is absent | `{"outcome": "accept", "selected": []}` | Yes | Yes |
| The input was rejected | `{"outcome": "reject", "reason": <reason>}` | Yes | Never expected |

- **`lookup.all`.** The view `all` selects every occurrence of the queried tag,
  in the order in which the occurrences are in the input. Each occurrence is
  selected exactly once, also if its value is empty or equal to the value of
  another one.
- **`representation.selected-all`.** `selected` is always present in an
  acceptance. It is an array with one octet string for each selected occurrence,
  its value, in the order of `lookup.all`. An empty value is an empty string. An
  empty array means that the tag is absent. An acceptance has no other member.

The two clauses have these consequences:

- **The length of the array is the number of occurrences.** `[]` means none,
  `[""]` one with an empty value, and `["",""]` two with empty values. No two of
  these are equal, and none is reported for another.
- **Order and multiplicity count.** Results are compared as JSON arrays. A
  sorted, reversed, or deduplicated array is another result, unless it happens
  to be equal.
- **One correct result.** Every subject has exactly one correct result for each
  request, so each assertion uses `result`, never `one_of`.
- **Other tags are not reported.** The result does not state the position of an
  occurrence or that other elements are between two occurrences. Adjacent and
  separated occurrences with the same values have the same result.

## Strict request

`lookup.accept` and `lookup.reject` of the keyed lookup apply unchanged. The input is
accepted if, and only if, `input.octets` is exactly the concatenation of zero or
more complete elements. Any other input is rejected, for every queried tag, and
the reason depends only on where the input ends:

| The input ends | Reason |
| --- | --- |
| With at least one but fewer than the tag width octets left at the start of an element | `truncated.header.tag` |
| After a complete tag, with fewer than the length width octets left | `truncated.header.length` |
| After a complete header, with fewer value octets left than the length declares | `truncated.value` |

- **Rejection covers the whole request.** An incomplete element rejects the
  input even if one or more complete occurrences come before it, and even if the
  incomplete element has another tag.
- **No partial result.** A rejection has no `selected` member and does not state
  the occurrences before the incomplete element. Accepting the input with these
  occurrences is a wrong result. So is reporting the incomplete element as an
  occurrence, with a shortened or an empty value.
- **Absence does not hide an incomplete input.** If the queried tag is not among
  the complete elements, an incomplete input is still rejected. It is never
  accepted with `[]`.

## Valid-input request

- **`valid-input.accept-all`.** A valid-input lookup of all occurrences accepts
  every input. It selects all occurrences if the queried tag occurs, and none if
  it does not. No assertion expects a rejection.

[The guarantee](valid-input-lookup.md#the-guarantee) of the valid-input lookup
applies unchanged: `input.octets` is a complete sequence, for every queried tag. The
domain includes the empty input, empty values, and repeated tags.

- **An incomplete input is excluded.** An assertion with this request in a case
  whose input ends inside an element makes the case an invalid document and a
  defect of the Corpus. This holds no matter how many complete occurrences come
  before the incomplete element, and whether the case also has a `strict`
  assertion. It is never an expected rejection.
- **Verified independently.** The guarantee is verified before a case is merged,
  by the [steps of the valid-input lookup](valid-input-lookup.md#verifying-the-guarantee),
  without the implementation under test, and up to the end of the input. The
  oracle rationale states the elements or their boundaries. The payload schema
  cannot decide whether the octets are complete. For each case with this
  request, the [integrity check](../docs/integrity.md#collection-rules) decides
  it from the configuration and the octets alone, and reports an incomplete
  input as `case.incomplete-input`.
- **Not verified at execution.** Consumers and adapters rely on the guarantee.
  An adapter never checks the input.
- **An unexpected rejection fails.** The rejection reasons in this contract belong
  to the `strict` request. If the implementation rejects a valid input, the
  adapter reports `{"outcome": "reject"}` without a reason, and the check fails.

## Applicability

The registered requests are the capability declaration. They have no
capabilities, so their assertions omit `requires`. The two requests are declared
independently of each other and of every other request of the format.

- **Declare the specified behavior.** `all` is declared when the implementation
  specifies, by its documentation or its design, that it gives access to every
  occurrence of a tag in wire order. An implementation that is specified to
  return distinct values only, to sort them, or to return them without a defined
  order does not support the request. One that is specified to return every
  occurrence in wire order, but does not, supports the request and fails the
  check. The declaration never depends on the results of individual checks.
- **Distinguishable results.** The interface must give the exact octets of each
  value and the boundaries between values. It must be able to tell absence, one
  empty value, and several empty values apart. An interface that joins the
  values does not support the request.
- **Strict needs a rejection and the whole input.** For `strict`, the interface
  must also be able to tell a rejection from absence and from the end of the
  occurrences. The lookup must be specified to examine the whole input. If it
  consists of several calls, this is decided for all of them together. Each call
  can stop at a match if the last one, which finds no further match, examines
  the rest.
- **Valid-input does not.** For `valid-input`, the interface does not have to be
  able to report a rejection. If it can, the adapter has to observe it.

| The implementation gives every occurrence in wire order, and | `strict` | `valid-input` |
| --- | --- | --- |
| Tells an incomplete input from absence and from the end of the occurrences, after examining the whole input | Supported | Supported |
| Gives the same answer for an incomplete rest and for no further match | Unsupported | Supported |
| Does not examine the input after the last match | Unsupported | Supported |
| Cannot tell an empty value from absence | Unsupported | Unsupported |

### Relationship to the other lookup requests

| Request | Defined by | Tests | Relation to `all` |
| --- | --- | --- | --- |
| `lookup`, `strict`, `first`, `last`, or `any` | [Keyed lookup](keyed-lookup.md) (#48) | One selected occurrence, and the rejection of incomplete input | Independent |
| `lookup`, `valid-input`, `first`, `last`, or `any` | [Valid-input lookup](valid-input-lookup.md) (#70) | One selected occurrence on guaranteed input | Independent |
| `lookup`, `strict`, `all` | This one | Every occurrence, and the rejection of incomplete input | Declared separately |
| `lookup`, `valid-input`, `all` | This one | Every occurrence on guaranteed input | Declared separately |

- **No derived support.** An implementation that offers only a single-value
  lookup does not support `all`. An implementation that offers only `all` does
  not support `first`, `last`, or `any`, although its result contains their
  values. An adapter never takes the first or last entry of an `all` result to
  answer them.
- **No derived result.** A result for one request is never reported or counted
  for another, even for the same octets and tag. That includes `strict` and
  `valid-input` with the view `all`.
- **A single occurrence is no exception.** If the tag occurs once or not at all,
  the expected `selected` is the same for every view. The checks are still
  different ones.

### What an adapter can do

An adapter observes the lookup that the implementation offers. It can use one of
these native interfaces, and can combine it with the implementation's own calls,
such as a parse:

| Native interface | The adapter |
| --- | --- |
| A multi-value lookup that returns every occurrence of a tag | Reports the values in the order returned |
| A keyed iteration: an iterator, cursor, or callback that the implementation restricts to the queried tag | Collects the values in the order produced |
| Repeated keyed lookups with a continuation position, such as "next occurrence after this one" or "occurrence number n" | Repeats the call until the implementation reports that there is no further occurrence, and collects the values in the order returned |

For a series of calls:

- **The implementation finds each occurrence.** Every call passes the queried
  tag, and the implementation compares the tags. The adapter only collects what
  the calls return.
- **The position comes from the implementation.** It is a value that the
  previous call returned, state that the implementation holds, or a value that
  the implementation specifies for the next call in terms of the previous
  result, such as the end of the returned value or the next index. The adapter
  never determines a position by reading `input.octets`.
- **The implementation ends the series.** The adapter does not stop early
  because a value is repeated or empty, or because the result looks complete. If
  the series does not end, the check is an error. A partial array is never
  reported.
- **A rejection discards the values.** If any call signals a failure, including
  after earlier matches, the adapter reports a rejection or an execution
  failure. It never reports the values collected so far, absence, or the end of
  the occurrences instead.

An adapter never does any of the following:

- **Scan.** It does not search a separately decoded sequence, or iterate over
  all elements and compare the tags itself. An implementation that offers only
  the whole sequence, or an iteration over it, has no lookup.
- **Change the result.** It does not sort, reverse, deduplicate, filter, or
  complete the values.
- **Manufacture a result.** It does not take a value, a count, or the presence
  of a tag from `input.octets`, and does not replace a missing answer with an
  empty value or with absence. It does not combine `first` and `last` lookups
  into an `all` result.
- **Validate.** It does not check the input on behalf of the implementation, for
  either request.
- **Use the oracle.** It receives the standard, the configuration, the input,
  and the request, as the
  [consumer contract](../docs/architecture.md#consumer-contract) defines. It
  never receives the expected result or the expected number of values.

### Consumer results

| Situation | Consumer result |
| --- | --- |
| The implementation drops, adds, repeats, merges, or reorders values, and the array differs from the expected one | Fail |
| The implementation reports a present tag as absent, or an absent tag as an empty value | Fail |
| `strict`: the implementation accepts an incomplete input, with or without the earlier occurrences | Fail |
| The implementation rejects a complete input, and no stated limit explains it | Fail |
| The implementation silently returns only a part of the occurrences | Fail |
| The adapter does not support the format, the configuration, or the request | Unsupported |
| The input or the queried tag exceeds a stated limit, or the implementation signals that the number of occurrences does | Unsupported |
| The implementation crashes, times out, or returns a malformed response, also after it returned some values | Error |

- **Limits are stated, not inferred.** The rule of the
  [valid-input lookup](valid-input-lookup.md#unexpected-rejections-and-other-results)
  applies to both requests. A maximum number of returned occurrences is a limit
  only if the implementation states it and signals that it was exceeded. The
  adapter does not count the occurrences in the input to find out.
- **Room for the result.** If the caller provides the space for the values, the
  adapter provides enough for every input of that size. Too little space is a
  defect of the adapter, not a limit of the implementation.
- **Repeated tags are not a limit.** Refusing an input because it repeats a tag
  is a rejection of valid input.
- **Reasons.** For an expected rejection, the reason match is reported
  separately from the verdict, as in the strict decode.

## Evidence and reporting

A passing check supports a claim only about what its result shows. *Distinct*
means that the occurrences of the queried tag have pairwise different values:

| Property | `lookup` `all` | `decode` `sequence`, `strict` |
| --- | --- | --- |
| Number of occurrences of the queried tag | Observed | Observed, for every tag |
| Values of all occurrences of the queried tag | Observed | Observed, for every tag |
| Order among occurrences of the queried tag | Observed, except between equal values | Observed, except between equal values |
| Whether other tags occur, and how often | Not observable | Observed |
| Order among elements with different tags | Not observable | Observed |
| Whether occurrences are adjacent or separated | Not observable | Observed |

- **Equal values hide their order.** Exchanging two occurrences with equal
  values gives the same result. Their number is still observed.
- **Not every input detects every error.** A check detects a changed order only
  if the change gives another array. For `["ab","cd","ab"]`, a lookup that
  returns the occurrences in reverse passes. An input with distinct values that
  are not sorted, such as `["cd","ab"]`, detects both reversing and sorting.
- **Combining lookups does not give a sequence.** Even correct `all` results for
  every tag never show the order among different tags.

| Claim | `strict` pass | `valid-input` pass |
| --- | --- | --- |
| The lookup returned every occurrence of this tag, in relative wire order, for this configuration and input | Yes | Yes |
| The implementation rejects an incomplete input after a match | Only a check with such an input | No |
| The implementation rejects malformed input, or handles it safely | Only for the checked inputs | No |
| The implementation examined the input after the last match | Only a check that expects a rejection there | No |
| The `first`, `last`, or `any` lookup of the implementation is correct | No | No |
| The other request of this contract is supported or correct | No | No |
| The implementation decodes complete sequences, preserves the order among different tags, or conforms to Fixed TLV as a whole | No | No |

- **Separate results.** Results are stated for each request, with its strictness
  and view. The counts of the two requests are never added to each other or to
  those of another request.
- **Named guarantee.** A published statement about the `valid-input` request
  says that the input was guaranteed to be valid. It shows the `strict` request
  beside it, as unsupported if the adapter does not declare it.
- **Strict checks stay in use.** An implementation that supports the `strict`
  request is tested with it. The `valid-input` request is not an easier
  alternative.

## Not part of these requests

The two requests define none of the following:

- Selecting one occurrence. The [keyed lookup](keyed-lookup.md) and the
  [valid-input lookup](valid-input-lookup.md) define the single-value views.
- Returning only a count, a position, or one occurrence by its number.
- A set or an unordered collection of values.
- Partial results for an incomplete input, and every other lenient lookup.
- Lookup by several tags, by part of a tag, or inside a value.
- Enumerating the tags, and any operation that changes the input.

## Examples

These examples are informative. The results were derived from the clauses
above, not taken from an implementation. A configuration is written as tag
width and byte order, then length width and byte order, with BE for big-endian
and LE for little-endian. Input octets are spaced by element.

### Complete inputs

Both requests have the result in the last column:

| Configuration | Input | Tag | `selected` |
| --- | --- | --- | --- |
| 1 BE, 1 BE | (empty) | `10` | `[]` |
| 1 BE, 1 BE | `1001ab` `2000` | `30` | `[]` |
| 1 BE, 1 BE | `1000` | `10` | `[""]` |
| 1 BE, 1 BE | `1000` `1000` | `10` | `["",""]` |
| 1 BE, 1 BE | `1001ab` `1000` `1001cd` | `10` | `["ab","","cd"]` |
| 1 BE, 1 BE | `1001ab` `1001ab` | `10` | `["ab","ab"]` |
| 1 BE, 1 BE | `1001ab` `1001cd` `1001ab` | `10` | `["ab","cd","ab"]` |
| 1 BE, 1 BE | `1001cd` `2001ee` `1001ab` `2000` `1001cd` | `10` | `["cd","ab","cd"]` |
| 1 BE, 1 BE | `1001cd` `2001ee` `1001ab` `2000` `1001cd` | `20` | `["ee",""]` |
| 1 BE, 1 BE | `10031001ab` `1001cd` | `10` | `["1001ab","cd"]` |
| 2 LE, 1 BE | `341201cd` `123401ee` `341201ab` | `1234` | `["cd","ab"]` |

- **Case 464.** The seventh row has the configuration, the input, and the tag of
  the keyed lookup case `fixed.flat.000464`. There, a lookup that returns only `ab`
  is correct for `first`, `last`, and `any`. Here, the only correct result has
  all three values. The case itself does not change. The `all` requests have
  their own case with another ID (#98).
- **Interleaved tags.** The eighth and ninth rows query the two tags of one
  input. The two results do not show how the tags were interleaved. The input
  `1001cd` `1001ab` `1001cd` `2001ee` `2000` has the same two results.
- **Opaque values.** In the tenth row, the first value resembles an element with
  the queried tag, but is not an occurrence.

### Incomplete inputs

The `strict` request rejects these inputs. None of them can be used with the
`valid-input` request:

| Configuration | Input | Tag | Complete occurrences | `strict` result |
| --- | --- | --- | --- | --- |
| 1 BE, 1 BE | `1001ab` `20` | `10` | 1 | `truncated.header.length` |
| 1 BE, 1 BE | `1001ab` `1001cd` `2002ee` | `10` | 2 | `truncated.value` |
| 1 BE, 1 BE | `1001ab` `1001cd` `1002ab` | `10` | 2 | `truncated.value` |
| 1 BE, 1 BE | `1001ab` `1001` | `10` | 1 | `truncated.value` |
| 1 BE, 1 BE | `1001ab` `2002cd` | `30` | 0 | `truncated.value` |
| 2 LE, 1 BE | `341201cd` `341201ab` `34` | `1234` | 2 | `truncated.header.tag` |

For the second row, `["ab","cd"]` is a wrong result, although both occurrences
are complete.

### Observations

The last column applies to an implementation that supports the request:

| Input | Tag | Request | Behavior | Observation | Result |
| --- | --- | --- | --- | --- | --- |
| `1001ab` `1001cd` `1001ab` | `10` | Either | Returns every occurrence in wire order | `["ab","cd","ab"]` | Pass |
| `1001ab` `1001cd` `1001ab` | `10` | Either | Drops the occurrences between the first and the last | `["ab","ab"]` | Fail |
| `1001ab` `1001cd` `1001ab` | `10` | Either | Deduplicates the values | `["ab","cd"]` | Fail |
| `1001ab` `1001cd` `1001ab` | `10` | Either | Sorts the values | `["ab","ab","cd"]` | Fail |
| `1001ab` `1001cd` `1001ab` | `10` | Either | Returns the occurrences in reverse | `["ab","cd","ab"]` | Pass |
| `1001cd` `2000` `1001ab` | `10` | Either | Returns the occurrences in reverse | `["ab","cd"]` | Fail |
| `1000` `1000` | `10` | Either | Skips empty values | `[]` | Fail |
| `1001ab` `2000` | `30` | Either | Reports an absent tag as an empty value | `[""]` | Fail |
| `1001ab` `1001cd` `2002ee` | `10` | `strict` | Returns the matches, then takes the incomplete rest for the end | `["ab","cd"]` | Fail |
| `1001ab` `1001cd` `2002ee` | `10` | `strict` | Returns the matches, then signals an error | Reject | Pass |
| `1001ab` `1001ab` | `10` | `valid-input` | Refuses repeated tags | Reject | Fail |

### Case fragment

This fragment states the normative part of a case for the seventh complete
input, with both requests. The example case `example.case.000010` in
[`examples/cases/`](../examples/README.md) is the complete case.

```json
{
  "normative": {
    "standard": { "ref": "urn:opentlv:corpus:standard:fixed", "rules": "flat" },
    "configuration": {
      "tag": { "width": 1, "byte_order": "big-endian" },
      "length": { "width": 1, "byte_order": "big-endian" }
    },
    "input": { "octets": "1001ab1001cd1001ab", "tag": "10" },
    "assertions": [
      {
        "key": "lookup-all-strict",
        "request": { "operation": "lookup", "strictness": "strict", "view": "all" },
        "clauses": ["lookup.match", "lookup.accept", "lookup.all", "representation.selected-all"],
        "expect": { "result": { "outcome": "accept", "selected": ["ab", "cd", "ab"] } }
      },
      {
        "key": "lookup-all-valid-input",
        "request": { "operation": "lookup", "strictness": "valid-input", "view": "all" },
        "clauses": ["lookup.match", "valid-input.accept-all", "lookup.all", "representation.selected-all"],
        "expect": { "result": { "outcome": "accept", "selected": ["ab", "cd", "ab"] } }
      }
    ]
  }
}
```

## Decisions

This section is informative.

| Decision | Selected | Not selected, and why |
| --- | --- | --- |
| Where it is defined | One contract with both requests | One contract for each request, which would define the same selection and result twice |
| How the two requests differ | In `request.strictness`, as in the lookups of one occurrence | A capability, which would let an adapter without rejections declare `strict` and be excused from some of its checks |
| Form of the result | `selected` with every value | A new member name, although the member has the same purpose; a separate count, which the length of the array already states |
| Clauses for the result | New IDs | `representation.selected` and `valid-input.accept`, whose meaning is limited to one value |
| Incomplete input after matches | Rejection without values | A rejection that lists the earlier values, which would make the result depend on how far an implementation reads and would hide a partial success |
| Order | Wire order is required | An unordered view, which would need another comparison than structural equality and would hide reordering |
| Repeated native calls | Permitted if the implementation finds each occurrence and provides the position | Only a single call that returns all values, which would exclude interfaces with a native "find next"; filtering an iteration over all elements, which would test the adapter |
