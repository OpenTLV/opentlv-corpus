# SPDX-FileCopyrightText: 2026 Marek Cingel
# SPDX-License-Identifier: MIT

"""Compare the expected results of different Corpus checks.

Several requests of a format describe the same data from different sides, such
as a decode and an encode of the same elements, but their expected results are
written separately. This contributor check reports expectations that contradict
each other, and subjects without a counterpart. Agreement does not show that an expectation is
correct. docs/expectation-consistency.md defines the relations, the counts,
and the codes.

Command:

    python scripts/consistency.py [--unmatched]

The script reads only the Corpus documents, never decodes or encodes octets,
and never changes a file. It uses only the Python standard library, Git, and
scripts/integrity.py. It is a contributor check: no consumer runs or depends
on it.
"""

import argparse
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import cached_property
from itertools import combinations
import json
import sys
from typing import NamedTuple

if __package__:
    from . import integrity
else:
    import integrity


# The members of the input that belong to the subject, by operation. A lookup
# names its query tag in Fixed TLV and identifier in BER-TLV.
SUBJECT = {
    "decode": ("octets",),
    "encode": ("elements",),
    "lookup": ("octets", "tag", "identifier"),
    "decode-encode": ("octets",),
    "encode-decode": ("elements",),
}
STRICTNESS = ("strict", "valid-input")
LOOKUP_VIEWS = ("first", "last", "any", "all")

# The codes in the order in which the contradictions of a pair are reported.
CODES = (
    "consistency.outcome",
    "consistency.reason",
    "consistency.presence",
    "consistency.count",
    "consistency.tag",
    "consistency.value",
    "consistency.identifier",
    "consistency.length-form",
    "consistency.contents",
    "consistency.octets",
    "consistency.alternative-missing",
    "consistency.alternative-extra",
    "consistency.alternative-order",
)


class ConsistencyError(ValueError):
    """The collection cannot be compared."""


class Request(NamedTuple):
    """A request descriptor. It identifies the meaning of a check."""

    format: str
    rules: str
    operation: str
    strictness: str
    view: str

    def __str__(self):
        # Without a format, the request is one of Fixed TLV.
        prefix = "" if self.format == "fixed" else f"{self.format} "
        return f"{prefix}{self.operation} {self.strictness} {self.view}"


@dataclass(frozen=True)
class Check:
    """One assertion of an active case."""

    id: str
    request: Request
    configuration: dict
    input: dict
    results: tuple

    @cached_property
    def subject(self):
        members = {name: self.input[name] for name in SUBJECT[self.request.operation]
                   if name in self.input}
        return integrity.canonical([self.configuration, members])

    @property
    def result(self):
        """The expected result, or the first alternative of `any`."""
        return self.results[0]

    @property
    def rejects(self):
        return self.result["outcome"] == "reject"

    @property
    def octets(self):
        """The octets that the check states for its elements, or None.

        For a round trip, these are the octets that it starts with.
        """
        if "octets" in SUBJECT[self.request.operation]:
            return self.input["octets"]
        if self.request.operation == "encode" and not self.rejects:
            return self.result["octets"]
        return None

    @property
    def elements(self):
        """The elements that the check states for its octets, or None.

        For a round trip, these are the elements that it starts with.
        """
        if "elements" in SUBJECT[self.request.operation]:
            return self.input["elements"]
        if self.request.operation == "decode" and not self.rejects:
            return self.result["elements"]
        return None


class Difference(NamedTuple):
    """A difference between two expectations, with both sides as text."""

    code: str
    location: str
    index: int
    first: str
    second: str


class Contradiction(NamedTuple):
    relation: str
    first: str
    second: str
    difference: Difference

    def __str__(self):
        code, location, _, first, second = self.difference
        return (f"{self.relation}: {code} at {location}: "
                f"{self.first} has {first}, {self.second} has {second}")


@dataclass(frozen=True)
class Relation:
    """Two requests, the keys that link their checks, and their comparison.

    Two checks are a pair if they have a key in common. The judge compares the
    outcomes and reasons, and calls the comparison only if both checks accept.
    """

    name: str
    first: Request
    second: Request
    keys: Callable
    compare: Callable
    # Whether a check that rejects cannot have a counterpart, for each side.
    needs_accepted: tuple = (False, False)
    # None stands for compare_expectations.
    judge: Callable | None = None


@dataclass
class Side:
    """The subjects of one side of a relation."""

    request: Request
    subjects: int = 0
    matched: int = 0
    outside: int = 0
    # The check IDs of each unmatched subject.
    unmatched: list = field(default_factory=list)


@dataclass
class Outcome:
    """The result of one relation."""

    name: str
    pairs: int = 0
    rejections: int = 0
    contradicting: int = 0
    contradictions: list = field(default_factory=list)
    sides: list = field(default_factory=list)
    # The number of subjects with more than one check, only for repeated-subject.
    repeated: int | None = None

    @property
    def status(self):
        if self.contradicting:
            return "contradiction"
        return "agreement" if self.pairs else "not-compared"


@dataclass
class Usage:
    """The subjects of one request over all relations between different requests."""

    request: Request
    subjects: int
    unmatched: int


@dataclass
class Comparison:
    outcomes: list
    requests: list
    unclassified: list

    @property
    def contradictions(self):
        return [item for outcome in self.outcomes for item in outcome.contradictions]


# Keys

def octets_keys(check):
    """The configuration and the stated octets, as they are written."""
    if check.octets is None:
        return ()
    return (integrity.canonical([check.configuration, {"octets": check.octets}]),)


def elements_keys(check):
    """The configuration and the stated elements, as they are written."""
    if check.elements is None:
        return ()
    return (integrity.canonical([check.configuration, {"elements": check.elements}]),)


def inverse_keys(check):
    return octets_keys(check) + elements_keys(check)


def subject_keys(check):
    return (check.subject,)


# Comparison of two expectations

def compare_expectations(compare, first, second):
    """Compare the outcomes, then the reasons or, with compare, the results.

    Used where both checks have to accept or reject, with the same reason.
    """
    if first.rejects != second.rejects:
        return [Difference("consistency.outcome", "outcome", 0,
                           outcome_text(first.result), outcome_text(second.result))]
    if first.rejects:
        reasons = first.result["reason"], second.result["reason"]
        if reasons[0] != reasons[1]:
            return [Difference("consistency.reason", "reason", 0, *reasons)]
        return []
    return compare(first, second)


def compare_lookup(decode, lookup):
    """Compare the projection of a decode with the expectation of a lookup."""
    tag, view = lookup.input["tag"], lookup.request.view
    values = [element["value"] for element in decode.elements if element["tag"] == tag]
    if view == "any":
        # A dictionary keeps the order of first occurrence.
        projected = [[value] for value in dict.fromkeys(values)] or [[]]
        return compare_alternatives(projected, selections(lookup), " (derived)")
    projected = {"first": values[:1], "last": values[-1:], "all": values}[view]
    return compare_selected(projected, lookup.result["selected"], " (derived)")


def compare_ber_lookup(decode, lookup):
    """Compare the outermost elements of a structural decode with a lookup."""
    projected = [element for element in decode.elements
                 if element["identifier"] == lookup.input["identifier"]]
    if lookup.request.view == "first":
        projected = projected[:1]
    return compare_ber_selected(projected, lookup.result["selected"], " (derived)")


def compare_results(first, second):
    """Compare the expectations of the same operation and view."""
    if first.request.view == "any":
        return compare_alternatives(selections(first), selections(second))
    selected, elements = ((compare_ber_selected, compare_ber_elements)
                          if first.request.format == "ber"
                          else (compare_selected, compare_elements))
    for member, compare in (("selected", selected), ("elements", elements),
                            ("octets", compare_octets)):
        if member in first.result:
            return compare(first.result[member], second.result[member])
    raise ConsistencyError(f"{first.id}: unknown result")


def compare_views(compare, flat, tree):
    """Compare a flat decode with a structural decode of the same octets.

    The structural decode reads everything that the flat one reads, and also the
    contents of definite constructed elements. It can therefore reject an input
    that the flat one accepts, or find an earlier defect. That defect is inside
    a definite element, so its reason is never a truncated input.
    """
    if not tree.rejects:
        return (compare(flat, tree) if not flat.rejects
                else compare_expectations(compare, flat, tree))
    if not flat.rejects and not any(constructed(element) for element in flat.elements):
        return compare_expectations(compare, flat, tree)
    reason = tree.result["reason"]
    if (reason.split(".")[0] == "truncated"
            and (not flat.rejects or flat.result["reason"] != reason)):
        return [Difference("consistency.reason", "reason", 0,
                           outcome_text(flat.result), outcome_text(tree.result))]
    return []


def compare_flat_with_tree(flat, tree):
    """Compare the outermost elements. The contents of a constructed one are not decoded."""
    def compare_contents(first, second):
        if "contents" in second:
            return first["contents"] == second["contents"]
        return bool(first["contents"]) == bool(second["elements"])

    return compare_ber_elements(flat.elements, tree.elements, compare_contents)


def compare_inverse(decode, encode):
    """One half of the two pairs is equal, so at most one comparison differs."""
    return (compare_elements(decode.elements, encode.elements)
            or compare_octets(decode.octets, encode.octets))


def compare_ber_inverse(decode, encode):
    """Compare a decode with an encode of the same view.

    The pair has equal octets or equal elements. Equal octets have equal elements.
    Equal elements can have different octets, because a decode accepts longer
    lengths than the encode writes.
    """
    return (compare_ber_elements(decode.elements, encode.elements)
            or compare_shortened(decode.octets, encode.octets))


def judge_ber_inverse(compare, decode, encode):
    """A flat encode can reject the contents of an element that a flat decode accepts."""
    if (encode.rejects and not decode.rejects
            and any(constructed(element) and element["contents"] for element in decode.elements)):
        return []
    return compare_expectations(compare, decode, encode)


def compare_shortened_end(single, round_trip):
    """Compare the start of a BER round trip with its end."""
    return compare_shortened(single.octets, round_trip.result["octets"])


def compare_shortened_views(flat, tree):
    """Compare the ends of two BER round trips. The tree view shortens more lengths."""
    return compare_shortened(flat.result["octets"], tree.result["octets"])


def compare_shortened(longer, shorter):
    """Compare octets with the same elements written with lengths that are not longer.

    If no length became shorter, both have the same size and are equal.
    Otherwise nothing is compared, because that would need a decoder.
    """
    return compare_octets(longer, shorter) if len(shorter) >= len(longer) else []


def compare_ber_elements_end(single, round_trip):
    """Compare the elements of a single operation with the end of a round trip."""
    return compare_ber_elements(single.elements, round_trip.result["elements"])


def compare_octets_end(single, round_trip):
    """Compare the octets of a single operation with the end of a round trip."""
    return compare_octets(single.octets, round_trip.result["octets"])


def compare_elements_end(single, round_trip):
    """Compare the elements of a single operation with the end of a round trip."""
    return compare_elements(single.elements, round_trip.result["elements"])


def selections(lookup):
    return [result["selected"] for result in lookup.results]


def outcome_text(result):
    return "reject with " + result["reason"] if result["outcome"] == "reject" else "accept"


def first_difference(first, second):
    """The first position at which two different lists differ."""
    for index, (left, right) in enumerate(zip(first, second)):
        if left != right:
            return index
    return min(len(first), len(second))


# The mark follows each value of the first side. It shows that the value is
# derived from the expectation and not a part of it.

def compare_selected(first, second, mark=""):
    if first == second:
        return []
    if not first or not second:
        return [presence(first, second, mark)]
    index = first_difference(first, second)
    location = f"selected[{index}]"
    if len(first) != len(second):
        return [Difference("consistency.count", location, index,
                           f"{len(first)} values {json.dumps(first)}{mark}",
                           f"{len(second)} values {json.dumps(second)}")]
    return [Difference("consistency.value", location, index,
                       json.dumps(first[index]) + mark, json.dumps(second[index]))]


def presence(first, second, mark):
    return Difference("consistency.presence", "selected", 0,
                      json.dumps(first) + mark, json.dumps(second))


def compare_alternatives(first, second, mark=""):
    if first == second:
        return []
    if first == [[]] and [] not in second:
        return [presence([], second, mark)]
    if second == [[]] and [] not in first:
        return [presence(first, [], mark)]
    differences = [
        Difference("consistency.alternative-missing", f"alternatives[{index}]", index,
                   json.dumps(value) + mark, "no such alternative")
        for index, value in enumerate(first) if value not in second]
    differences += [
        Difference("consistency.alternative-extra", f"alternatives[{index}]", index,
                   "no such alternative" + mark, json.dumps(value))
        for index, value in enumerate(second) if value not in first]
    if not differences:
        index = first_difference(first, second)
        differences.append(Difference(
            "consistency.alternative-order", f"alternatives[{index}]", index,
            json.dumps(first[index]) + mark, json.dumps(second[index])))
    return differences


def compare_elements(first, second):
    first, second = ([(element["tag"], element["value"]) for element in side]
                     for side in (first, second))
    if first == second:
        return []
    index = first_difference(first, second)
    location = f"elements[{index}]"
    if len(first) != len(second):
        texts = (position_text(["/".join(element) for element in side], index, "elements")
                 for side in (first, second))
        return [Difference("consistency.count", location, index, *texts)]
    member = 0 if first[index][0] != second[index][0] else 1
    name = ("tag", "value")[member]
    return [Difference(f"consistency.{name}", f"{location}.{name}", index,
                       *(json.dumps(side[index][member]) for side in (first, second)))]


def constructed(element):
    """Bit 6 of the first identifier octet."""
    return bool(int(element["identifier"][:2], 16) & 0x20)


def compare_ber_selected(first, second, mark=""):
    """Compare whole elements, with all their descendants."""
    if bool(first) != bool(second):
        texts = (f"{len(side)} elements" if side else "no element" for side in (first, second))
        differences = [Difference("consistency.presence", "selected", 0, *texts)]
    else:
        differences = compare_ber_elements(first, second, member="selected")
    return [item._replace(first=item.first + mark) for item in differences]


def compare_ber_elements(first, second, compare_contents=None, path="", member="elements"):
    """The first difference in wire order, also between nested elements.

    With compare_contents, the function decides whether the contents of two
    elements agree, and nested elements are not compared. The member is the
    name of the outermost list.
    """
    headers = [[(element["identifier"], element["length_form"]) for element in side]
               for side in (first, second)]
    index = first_difference(*headers)
    if len(first) != len(second):
        texts = (position_text([" ".join(header) for header in side], index, "elements")
                 for side in headers)
        return [Difference("consistency.count", f"{path}{member}[{index}]", index, *texts)]
    for index, (left, right) in enumerate(zip(first, second)):
        location = f"{path}{member}[{index}]"
        for name in ("identifier", "length_form"):
            if left[name] != right[name]:
                return [Difference(f"consistency.{name.replace('_', '-')}", f"{location}.{name}",
                                   index, json.dumps(left[name]), json.dumps(right[name]))]
        if compare_contents is None and "elements" in left and "elements" in right:
            nested = compare_ber_elements(left["elements"], right["elements"], None,
                                          f"{location}.")
            if nested:
                return nested
        elif not (left == right if compare_contents is None else compare_contents(left, right)):
            return [Difference("consistency.contents", f"{location}.contents", index,
                               contents_text(left), contents_text(right))]
    return []


def contents_text(element):
    if "contents" in element:
        return json.dumps(element["contents"])
    return f"{len(element['elements'])} nested elements"


def compare_octets(first, second):
    first, second = ([side[start:start + 2] for start in range(0, len(side), 2)]
                     for side in (first, second))
    if first == second:
        return []
    index = first_difference(first, second)
    return [Difference("consistency.octets", f"octets[{index}]", index,
                       *(position_text(side, index, "octets") for side in (first, second)))]


def position_text(items, index, unit):
    """The item at a position, and the length of its list."""
    return f"{items[index] if index < len(items) else 'nothing'} ({len(items)} {unit})"


# Relations, in the order of the report

def fixed(operation, strictness, view="sequence"):
    return Request("fixed", "flat", operation, strictness, view)


def ber(operation, strictness, view):
    return Request("ber", "framing", operation, strictness, view)


FLAT_DECODE = ber("decode", "strict", "sequence")
TREE_DECODE = ber("decode", "strict", "tree")
BER_VIEWS = ("sequence", "tree")
BER_LOOKUP_VIEWS = ("first", "all")

REQUESTS = (
    *(fixed("decode", strictness) for strictness in STRICTNESS),
    *(fixed("encode", strictness) for strictness in STRICTNESS),
    *(fixed("lookup", strictness, view) for strictness in STRICTNESS for view in LOOKUP_VIEWS),
    fixed("decode-encode", "strict"),
    fixed("encode-decode", "strict"),
    *(ber(operation, "strict", view)
      for operation in ("decode", "encode", "decode-encode", "encode-decode")
      for view in BER_VIEWS),
    *(ber("lookup", "strict", view) for view in BER_LOOKUP_VIEWS),
)
# The formats of these requests. Checks of other formats are only counted.
FORMATS = {request.format for request in REQUESTS}

STRICT_DECODE, VALID_DECODE = (fixed("decode", strictness) for strictness in STRICTNESS)
STRICT_ENCODE, VALID_ENCODE = (fixed("encode", strictness) for strictness in STRICTNESS)
DECODE_ENCODE = fixed("decode-encode", "strict")
ENCODE_DECODE = fixed("encode-decode", "strict")

RELATIONS = (
    *(Relation(f"decode-lookup.{strictness}.{view}", fixed("decode", strictness),
               fixed("lookup", strictness, view), octets_keys, compare_lookup)
      for strictness in STRICTNESS for view in LOOKUP_VIEWS),
    Relation("strictness.decode.sequence", STRICT_DECODE, VALID_DECODE,
             subject_keys, compare_results, (True, False)),
    Relation("strictness.encode.sequence", STRICT_ENCODE, VALID_ENCODE,
             subject_keys, compare_results, (True, False)),
    *(Relation(f"strictness.lookup.{view}", fixed("lookup", "strict", view),
               fixed("lookup", "valid-input", view), subject_keys, compare_results, (True, False))
      for view in LOOKUP_VIEWS),
    Relation("inverse.strict", STRICT_DECODE, STRICT_ENCODE,
             inverse_keys, compare_inverse, (True, True)),
    Relation("inverse.valid-input", VALID_DECODE, VALID_ENCODE,
             inverse_keys, compare_inverse, (True, True)),
    Relation("round-trip.decode-encode.decode", STRICT_DECODE, DECODE_ENCODE,
             octets_keys, compare_octets_end, (True, False)),
    Relation("round-trip.decode-encode.encode", STRICT_ENCODE, DECODE_ENCODE,
             octets_keys, compare_octets_end, (True, False)),
    Relation("round-trip.encode-decode.encode", STRICT_ENCODE, ENCODE_DECODE,
             elements_keys, compare_elements_end, (True, False)),
    Relation("round-trip.encode-decode.decode", STRICT_DECODE, ENCODE_DECODE,
             elements_keys, compare_elements_end, (True, False)),
    Relation("view.decode.strict", FLAT_DECODE, TREE_DECODE,
             octets_keys, compare_flat_with_tree, judge=compare_views),
    *(Relation(f"inverse.ber.{view}", ber("decode", "strict", view), ber("encode", "strict", view),
               inverse_keys, compare_ber_inverse, (True, True),
               judge_ber_inverse if view == "sequence" else None)
      for view in BER_VIEWS),
    # The start of a round trip has to be a valid structure in both views.
    *(Relation(f"round-trip.ber.decode-encode.decode.{view}", TREE_DECODE,
               ber("decode-encode", "strict", view), octets_keys, compare_shortened_end,
               (True, False))
      for view in BER_VIEWS),
    # The octets of an encode have the shortest lengths, so its round trip changes nothing.
    *(Relation(f"round-trip.ber.decode-encode.encode.{view}", ber("encode", "strict", view),
               ber("decode-encode", "strict", view), octets_keys, compare_octets_end, (True, False))
      for view in BER_VIEWS),
    *(Relation(f"round-trip.ber.encode-decode.encode.{view}", ber("encode", "strict", view),
               ber("encode-decode", "strict", view), elements_keys, compare_ber_elements_end,
               (True, False))
      for view in BER_VIEWS),
    *(Relation(f"round-trip.ber.encode-decode.decode.{view}", ber("decode", "strict", view),
               ber("encode-decode", "strict", view), elements_keys, compare_ber_elements_end,
               (True, False))
      for view in BER_VIEWS),
    Relation("view.decode-encode.strict", ber("decode-encode", "strict", "sequence"),
             ber("decode-encode", "strict", "tree"), octets_keys, compare_shortened_views),
    # A lookup accepts and rejects the same octets as the structural decode.
    *(Relation(f"decode-lookup.ber.{view}", TREE_DECODE, ber("lookup", "strict", view),
               octets_keys, compare_ber_lookup)
      for view in BER_LOOKUP_VIEWS),
)
# This relation compares the checks of each request with each other.
REPEATED_SUBJECT = "repeated-subject"


# Comparison of a collection

def read_checks(documents):
    """Read the checks of active case documents.

    Returns the checks that a relation can classify, the IDs of the other
    checks of the same formats, and the number of checks of other formats.
    """
    checks, unclassified, other_formats = [], [], 0
    for document in documents:
        normative = document["normative"]
        standard = normative["standard"]
        match = integrity.STANDARD_REF.fullmatch(standard["ref"])
        if match is None:
            raise ConsistencyError(f"{document['id']}: unknown standard {standard['ref']!r}")
        for assertion in normative["assertions"]:
            check_id = f"{document['id']}/{assertion['key']}"
            if match[1] not in FORMATS:
                other_formats += 1
                continue
            asked = assertion["request"]
            request = Request(match[1], standard["rules"], asked["operation"],
                              asked["strictness"], asked["view"])
            if request not in REQUESTS or "requires" in assertion:
                unclassified.append(check_id)
                continue
            expect = assertion["expect"]
            results = tuple(expect["one_of"]) if "one_of" in expect else (expect["result"],)
            if any(result in results[:index] for index, result in enumerate(results)):
                raise ConsistencyError(f"{check_id}: the alternatives are not distinct")
            if len(results) > 1 and request.view != "any":
                raise ConsistencyError(f"{check_id}: {request} permits no alternatives")
            if len({result["outcome"] for result in results}) > 1:
                raise ConsistencyError(f"{check_id}: the alternatives have different outcomes")
            checks.append(Check(check_id, request, normative["configuration"],
                                normative["input"], results))
    return checks, sorted(unclassified), other_formats


def by_subject(checks):
    subjects = {}
    for check in checks:
        subjects.setdefault(check.subject, []).append(check)
    return subjects


def compare_pair(outcome, compare, first, second, judge=compare_expectations):
    """Compare a pair, and count it in the outcome."""
    differences = judge(compare, first, second)
    outcome.pairs += 1
    if differences:
        outcome.contradicting += 1
    elif first.rejects and second.rejects:
        outcome.rejections += 1
    differences.sort(key=lambda item: (CODES.index(item.code), item.index))
    outcome.contradictions += [Contradiction(outcome.name, first.id, second.id, item)
                               for item in differences]


def compare_relation(relation, checks):
    """Compare every pair of a relation. The checks are sorted by ID.

    Returns the outcome, and the matched subjects of each request.
    """
    outcome = Outcome(relation.name)
    requests = (relation.first, relation.second)
    sides = [[check for check in checks if check.request == request] for request in requests]
    counterparts = {}
    for second in sides[1]:
        for key in relation.keys(second):
            counterparts.setdefault(key, []).append(second)
    matched = (set(), set())
    for first in sides[0]:
        # Two checks with several common keys are one pair.
        found = {second.id: second for key in relation.keys(first)
                 for second in counterparts.get(key, ())}
        for _, second in sorted(found.items()):
            compare_pair(outcome, relation.compare, first, second,
                         relation.judge or compare_expectations)
            matched[0].add(first.subject)
            matched[1].add(second.subject)
    for request, members, seen, needs_accepted in zip(requests, sides, matched,
                                                      relation.needs_accepted):
        side = Side(request, matched=len(seen))
        for subject, repeated in by_subject(members).items():
            side.subjects += 1
            if subject in seen:
                continue
            if needs_accepted and all(check.rejects for check in repeated):
                side.outside += 1
            else:
                side.unmatched.append([check.id for check in repeated])
        side.unmatched.sort()
        outcome.sides.append(side)
    return outcome, dict(zip(requests, matched))


def compare_repeated(checks):
    """Compare the checks of each request that have the same subject."""
    outcome = Outcome(REPEATED_SUBJECT, repeated=0)
    for request in REQUESTS:
        for repeated in by_subject(check for check in checks if check.request == request).values():
            outcome.repeated += len(repeated) > 1
            for first, second in combinations(repeated, 2):
                compare_pair(outcome, compare_results, first, second)
    # The sort is stable, so the differences of a pair keep their order.
    outcome.contradictions.sort(key=lambda item: (item.first, item.second))
    return outcome


def compare_checks(checks, unclassified=()):
    """Compare all checks. The result does not depend on their order."""
    checks = sorted(checks, key=lambda check: check.id)
    outcomes, matched = [], {request: set() for request in REQUESTS}
    for relation in RELATIONS:
        outcome, found = compare_relation(relation, checks)
        outcomes.append(outcome)
        for request, subjects in found.items():
            matched[request] |= subjects
    outcomes.append(compare_repeated(checks))
    requests = []
    for request in REQUESTS:
        subjects = {check.subject for check in checks if check.request == request}
        requests.append(Usage(request, len(subjects), len(subjects - matched[request])))
    return Comparison(outcomes, requests, sorted(unclassified))


# Command line

def report_lines(comparison, list_unmatched=False):
    """The report of a comparison, in the documented order."""
    lines = ["relations:"]
    for outcome in comparison.outcomes:
        lines.append(f"  {outcome.name}: {outcome.status}")
        agreeing = f"{outcome.pairs - outcome.contradicting} agreeing"
        if outcome.repeated is None:
            agreeing += f" ({outcome.rejections} rejections)"
        lines.append(f"    pairs: {outcome.pairs}, {agreeing}, "
                     f"{outcome.contradicting} contradicting")
        if outcome.repeated is not None:
            lines.append(f"    subjects with several checks: {outcome.repeated}")
        for side in outcome.sides:
            lines.append(f"    {side.request}: {side.subjects} subjects, {side.matched} matched, "
                         f"{side.outside} outside, {len(side.unmatched)} unmatched")
            if list_unmatched:
                lines += [f"      unmatched: {', '.join(ids)}" for ids in side.unmatched]
    lines.append("requests:")
    for usage in comparison.requests:
        lines.append(f"  {usage.request}: {usage.subjects} subjects, "
                     f"{usage.unmatched} without a pair")
    if comparison.unclassified:
        lines.append("unclassified checks:")
        lines += [f"  {check_id}" for check_id in comparison.unclassified]
    if comparison.contradictions:
        lines.append("contradictions:")
        lines += [f"  {contradiction}" for contradiction in comparison.contradictions]
    return lines


def command(args):
    snapshot = integrity.Snapshot.from_worktree(args.root)
    report, corpus = integrity.check_snapshot(snapshot)
    if report.findings:
        for finding in report.findings:
            print(finding, file=sys.stderr)
        raise ConsistencyError("the collection rules fail, so nothing was compared")
    cases = corpus.by_id("conformance")
    log = corpus.logs["conformance"]
    projections = integrity.project(log["events"], cases, integrity.LOGS["conformance"],
                                    integrity.Report(), log.get("stable"))
    states = [projection.state for projection in projections.values()]
    try:
        checks, unclassified, other_formats = read_checks(
            case.document for case_id, case in cases.items()
            if projections[case_id].state == "active")
        comparison = compare_checks(checks, unclassified)
    except (KeyError, TypeError, AttributeError, IndexError) as error:
        raise ConsistencyError(f"a case does not have the structure its schema requires "
                               f"({error!r}); run the schema hooks") from None

    print(f"cases: {states.count('active')} active, {states.count('deprecated')} deprecated, "
          f"{states.count('invalid')} invalid")
    print(f"checks: {len(checks)} classified, {len(unclassified)} unclassified, "
          f"{other_formats} of other formats")
    for line in report_lines(comparison, args.unmatched):
        print(line)
    outcomes = comparison.outcomes
    print(f"consistency check: {sum(outcome.pairs for outcome in outcomes)} pairs, "
          f"{sum(outcome.contradicting for outcome in outcomes)} contradicting; "
          f"{sum(not outcome.pairs for outcome in outcomes)} relations without pairs")
    return 1 if comparison.contradictions else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--root", default=".", help="the repository root (default: the current directory)")
    parser.add_argument("--unmatched", action="store_true",
                        help="list the check IDs of the subjects without a counterpart")
    args = parser.parse_args(argv)
    try:
        return command(args)
    except (ConsistencyError, integrity.GitError, OSError) as error:
        print(f"consistency: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
