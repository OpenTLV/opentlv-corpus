# SPDX-FileCopyrightText: 2026 Marek Cingel
# SPDX-License-Identifier: MIT

"""Compare the expected results of different Corpus checks.

A strict Fixed TLV decode and a strict lookup in the same octets describe the
same elements, but their expected results are written separately. This
contributor check reports expectations that contradict each other, and
subjects without a counterpart. Agreement does not show that an expectation is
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
import json
import sys
from typing import NamedTuple

if __package__:
    from . import integrity
else:
    import integrity


# The members of the input that belong to the subject, by operation.
SUBJECT = {
    "decode": ("octets",),
    "encode": ("elements",),
    "lookup": ("octets", "tag"),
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
    "consistency.octets",
    "consistency.alternative-missing",
    "consistency.alternative-extra",
    "consistency.alternative-order",
)


class ConsistencyError(ValueError):
    """The collection cannot be compared."""


class Request(NamedTuple):
    """A request descriptor. It names no edition and no schema."""

    format: str
    rules: str
    operation: str
    strictness: str
    view: str

    def __str__(self):
        return f"{self.operation} {self.strictness} {self.view}"


@dataclass(frozen=True)
class Check:
    """One assertion of an active case."""

    id: str
    request: Request
    configuration: dict
    input: dict
    results: tuple

    @property
    def subject(self):
        members = {name: self.input[name] for name in SUBJECT[self.request.operation]}
        return integrity.canonical([self.configuration, members])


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
    """Two requests, the key that links their checks, and their comparison.

    A relation without a comparison is defined but not implemented.
    """

    name: str
    first: Request | None = None
    second: Request | None = None
    key: Callable | None = None
    compare: Callable | None = None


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

    relation: Relation
    pairs: int = 0
    rejections: int = 0
    contradicting: int = 0
    contradictions: list = field(default_factory=list)
    sides: tuple = ()

    @property
    def status(self):
        if self.relation.compare is None:
            return "not-implemented"
        if self.contradicting:
            return "contradiction"
        return "agreement" if self.pairs else "not-compared"


@dataclass
class Usage:
    """The subjects of one request over all implemented relations."""

    request: Request
    subjects: int
    # None if no implemented relation has the request.
    unmatched: int | None


@dataclass
class Comparison:
    outcomes: list
    requests: list
    unclassified: list

    @property
    def contradictions(self):
        return [item for outcome in self.outcomes for item in outcome.contradictions]


# Comparison of a decode with a lookup

def octets_key(check):
    """The configuration and the input octets, as they are written."""
    return integrity.canonical([check.configuration, check.input["octets"]])


def single(check):
    """The only expected result of a check that permits no alternatives."""
    if len(check.results) != 1:
        raise ConsistencyError(f"{check.id}: {check.request} permits no alternatives")
    return check.results[0]


def compare_lookup(decode, lookup):
    """Compare the projection of a decode with the expectation of a lookup."""
    view = lookup.request.view
    expected = single(decode)
    results = lookup.results if view == "any" else (single(lookup),)
    outcomes = {result["outcome"] for result in results}
    if len(outcomes) != 1:
        raise ConsistencyError(f"{lookup.id}: the alternatives have different outcomes")
    outcome = outcomes.pop()
    if expected["outcome"] != outcome:
        return [Difference("consistency.outcome", "outcome", 0,
                           outcome_text(expected), outcome_text(results[0]))]
    if outcome == "reject":
        reason = single(lookup)["reason"]
        if expected["reason"] != reason:
            return [Difference("consistency.reason", "reason", 0, expected["reason"], reason)]
        return []

    tag = lookup.input["tag"]
    values = [element["value"] for element in expected["elements"] if element["tag"] == tag]
    if view == "any":
        # A dictionary keeps the order of first occurrence.
        projected = [[value] for value in dict.fromkeys(values)] or [[]]
        return compare_alternatives(projected, [result["selected"] for result in results])
    projected = {"first": values[:1], "last": values[-1:], "all": values}[view]
    return compare_selected(projected, results[0]["selected"])


def outcome_text(result):
    return "reject with " + result["reason"] if result["outcome"] == "reject" else "accept"


def derived(value):
    return f"{json.dumps(value)} (derived)"


def first_difference(first, second):
    """The first position at which two different lists differ."""
    for index, (left, right) in enumerate(zip(first, second)):
        if left != right:
            return index
    return min(len(first), len(second))


def compare_selected(projected, selected):
    if projected == selected:
        return []
    if not projected or not selected:
        return [presence(projected, selected)]
    index = first_difference(projected, selected)
    location = f"selected[{index}]"
    if len(projected) != len(selected):
        return [Difference("consistency.count", location, index,
                           f"{len(projected)} values {derived(projected)}",
                           f"{len(selected)} values {json.dumps(selected)}")]
    return [Difference("consistency.value", location, index,
                       derived(projected[index]), json.dumps(selected[index]))]


def presence(projected, selected):
    return Difference("consistency.presence", "selected", 0,
                      derived(projected), json.dumps(selected))


def compare_alternatives(projected, alternatives):
    if projected == alternatives:
        return []
    if projected == [[]] and [] not in alternatives:
        return [presence([], alternatives)]
    if alternatives == [[]]:
        return [presence(projected, [])]
    differences = [
        Difference("consistency.alternative-missing", f"alternatives[{index}]", index,
                   derived(value), "no such alternative")
        for index, value in enumerate(projected) if value not in alternatives]
    differences += [
        Difference("consistency.alternative-extra", f"alternatives[{index}]", index,
                   "no such alternative (derived)", json.dumps(value))
        for index, value in enumerate(alternatives) if value not in projected]
    if not differences:
        index = first_difference(projected, alternatives)
        differences.append(Difference(
            "consistency.alternative-order", f"alternatives[{index}]", index,
            derived(projected[index]), json.dumps(alternatives[index])))
    return differences


# Relations, in the order of the report

def fixed(operation, strictness, view="sequence"):
    return Request("fixed", "flat", operation, strictness, view)


REQUESTS = (
    *(fixed("decode", strictness) for strictness in STRICTNESS),
    *(fixed("encode", strictness) for strictness in STRICTNESS),
    *(fixed("lookup", strictness, view) for strictness in STRICTNESS for view in LOOKUP_VIEWS),
    fixed("decode-encode", "strict"),
    fixed("encode-decode", "strict"),
)

RELATIONS = (
    *(Relation(f"decode-lookup.strict.{view}", fixed("decode", "strict"),
               fixed("lookup", "strict", view), octets_key, compare_lookup)
      for view in LOOKUP_VIEWS),
    *(Relation(f"decode-lookup.valid-input.{view}") for view in LOOKUP_VIEWS),
    Relation("strictness.decode.sequence"),
    Relation("strictness.encode.sequence"),
    *(Relation(f"strictness.lookup.{view}") for view in LOOKUP_VIEWS),
    *(Relation(f"inverse.{strictness}") for strictness in STRICTNESS),
    Relation("round-trip.decode-encode.decode"),
    Relation("round-trip.decode-encode.encode"),
    Relation("round-trip.encode-decode.encode"),
    Relation("round-trip.encode-decode.decode"),
    Relation("repeated-subject"),
)


# Comparison of a collection

def read_checks(documents):
    """Read the checks of active case documents.

    Returns the Fixed checks that a relation can classify, the IDs of the
    other Fixed checks, and the number of checks of other formats.
    """
    checks, unclassified, other_formats = [], [], 0
    for document in documents:
        normative = document["normative"]
        standard = normative["standard"]
        # Only this statement depends on how a case names its format.
        match = integrity.STANDARD_REF.fullmatch(standard["ref"])
        if match is None:
            raise ConsistencyError(f"{document['id']}: unknown standard {standard['ref']!r}")
        for assertion in normative["assertions"]:
            check_id = f"{document['id']}/{assertion['key']}"
            if match[1] != "fixed":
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
            checks.append(Check(check_id, request, normative["configuration"],
                                normative["input"], results))
    return checks, sorted(unclassified), other_formats


def by_subject(checks):
    subjects = {}
    for check in checks:
        subjects.setdefault(check.subject, []).append(check.id)
    return subjects


def compare_relation(relation, checks):
    """Compare every pair of a relation. The checks are sorted by ID."""
    outcome = Outcome(relation)
    if relation.compare is None:
        return outcome, {}
    sides = [[check for check in checks if check.request == request]
             for request in (relation.first, relation.second)]
    counterparts = {}
    for second in sides[1]:
        counterparts.setdefault(relation.key(second), []).append(second)
    matched = (set(), set())
    for first in sides[0]:
        for second in counterparts.get(relation.key(first), ()):
            outcome.pairs += 1
            matched[0].add(first.subject)
            matched[1].add(second.subject)
            differences = relation.compare(first, second)
            if differences:
                outcome.contradicting += 1
            elif first.results[0]["outcome"] == "reject":
                outcome.rejections += 1
            differences.sort(key=lambda item: (CODES.index(item.code), item.index))
            outcome.contradictions += [Contradiction(relation.name, first.id, second.id, item)
                                       for item in differences]
    found = {}
    for request, members, seen in zip((relation.first, relation.second), sides, matched):
        subjects = by_subject(members)
        unmatched = sorted(ids for subject, ids in subjects.items() if subject not in seen)
        outcome.sides += (Side(request, len(subjects), len(seen), 0, unmatched),)
        found[request] = seen
    return outcome, found


def compare_checks(checks, unclassified=()):
    """Compare all checks. The result does not depend on their order."""
    checks = sorted(checks, key=lambda check: check.id)
    outcomes, matched = [], {}
    for relation in RELATIONS:
        outcome, found = compare_relation(relation, checks)
        outcomes.append(outcome)
        for request, subjects in found.items():
            matched.setdefault(request, set()).update(subjects)
    requests = []
    for request in REQUESTS:
        subjects = by_subject(check for check in checks if check.request == request)
        unmatched = len(subjects) - len(matched[request]) if request in matched else None
        requests.append(Usage(request, len(subjects), unmatched))
    return Comparison(outcomes, requests, sorted(unclassified))


# Command line

def report_lines(comparison, list_unmatched=False):
    """The report of a comparison, in the documented order."""
    lines = ["relations:"]
    for outcome in comparison.outcomes:
        lines.append(f"  {outcome.relation.name}: {outcome.status}")
        if outcome.relation.compare is None:
            continue
        lines.append(f"    pairs: {outcome.pairs}, {outcome.pairs - outcome.contradicting} agreeing "
                     f"({outcome.rejections} rejections), {outcome.contradicting} contradicting")
        for side in outcome.sides:
            lines.append(f"    {side.request}: {side.subjects} subjects, {side.matched} matched, "
                         f"{side.outside} outside, {len(side.unmatched)} unmatched")
            if list_unmatched:
                lines += [f"      unmatched: {', '.join(ids)}" for ids in side.unmatched]
    lines.append("requests:")
    for usage in comparison.requests:
        compared = ("no implemented relation" if usage.unmatched is None
                    else f"{usage.unmatched} without a pair")
        lines.append(f"  {usage.request}: {usage.subjects} subjects, {compared}")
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
    statuses = [outcome.status for outcome in outcomes]
    print(f"consistency check: {sum(outcome.pairs for outcome in outcomes)} pairs, "
          f"{sum(outcome.contradicting for outcome in outcomes)} contradicting; "
          f"{statuses.count('not-compared')} relations without pairs, "
          f"{statuses.count('not-implemented')} not implemented")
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
