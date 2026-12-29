# SPDX-FileCopyrightText: 2026 Marek Cingel
# SPDX-License-Identifier: MIT

"""Test the comparison of expected results in scripts/consistency.py.

The octets, elements, and selected values below were written by hand from the
Fixed TLV contracts. No test computes an expected result with the script, and
none reads the conformance cases. The synthetic conformance namespace test.flat
is registered only in the temporary repositories of the command-line tests.
"""

import contextlib
import copy
import io
import json
from pathlib import Path
import random
import subprocess
import tempfile
import unittest

from scripts import consistency, integrity


ROOT = Path(__file__).resolve().parents[1]
STANDARD = "urn:opentlv:corpus:standard:fixed:{}"
VIEWS = ("first", "last", "any", "all")
# The edition that registers each request used here.
EDITIONS = {
    ("decode", "strict", "sequence"): 1,
    ("lookup", "strict", "first"): 2,
    ("lookup", "strict", "last"): 2,
    ("lookup", "strict", "any"): 2,
    ("lookup", "strict", "all"): 6,
    ("lookup", "valid-input", "all"): 6,
    ("encode", "strict", "sequence"): 3,
}

BIG = {"tag": {"width": 1, "byte_order": "big-endian"},
       "length": {"width": 1, "byte_order": "big-endian"}}
LITTLE_TAG = {"tag": {"width": 2, "byte_order": "little-endian"},
              "length": {"width": 1, "byte_order": "big-endian"}}
LITTLE_LENGTH = {"tag": {"width": 1, "byte_order": "big-endian"},
                 "length": {"width": 2, "byte_order": "little-endian"}}
# The same field as in BIG, written differently.
OTHER_SPELLING = {"tag": {"width": 1, "byte_order": "big-endian"},
                  "length": {"width": 1, "byte_order": "little-endian"}}


def accept(*elements):
    return {"outcome": "accept",
            "elements": [{"tag": tag, "value": value} for tag, value in elements]}


def selected(*values):
    return {"outcome": "accept", "selected": list(values)}


def reject(reason):
    return {"outcome": "reject", "reason": reason}


def case(serial, request, configuration, members, *results, key="check"):
    """A conformance case with one assertion."""
    expect = ({"result": results[0]} if len(results) == 1
              else {"one_of": list(results), "basis": "permitted-alternatives"})
    operation, strictness, view = request
    return {
        "schema": integrity.CASE_SCHEMA,
        "id": f"test.flat.{serial:06}",
        "normative": {
            "standard": {"ref": STANDARD.format(EDITIONS.get(request, 1)), "rules": "flat"},
            "configuration": copy.deepcopy(configuration),
            "input": dict(members),
            "assertions": [{
                "key": key,
                "request": {"operation": operation, "strictness": strictness, "view": view},
                "clauses": ["element.tag"],
                "expect": copy.deepcopy(expect),
            }],
        },
        "informative": {
            "title": "A synthetic case",
            "tags": ["sample"],
            "oracle": {"kind": "specification", "rationale": "Written for this test.",
                       "review": {"status": "self-reviewed", "reviewers": ["example-author"],
                                  "date": "2026-12-29"}},
            "provenance": {"origin": "authored", "authors": ["example-author"], "license": "MIT"},
        },
    }


def decode(serial, octets, result, configuration=BIG):
    return case(serial, ("decode", "strict", "sequence"), configuration,
                {"octets": octets}, result, key="decode")


def lookup(serial, view, octets, tag, *results, configuration=BIG, strictness="strict"):
    return case(serial, ("lookup", strictness, view), configuration,
                {"octets": octets, "tag": tag}, *results, key=f"lookup-{view}")


def compare(*documents):
    checks, unclassified, _ = consistency.read_checks(documents)
    return consistency.compare_checks(checks, unclassified)


def outcome(comparison, view):
    name = f"decode-lookup.strict.{view}"
    return next(item for item in comparison.outcomes if item.relation.name == name)


def findings(comparison):
    return [(item.difference.code.removeprefix("consistency."), item.difference.location)
            for item in comparison.contradictions]


# Octets, configuration, decoded result, queried tag, and the correct result of
# first, last, any (a tuple of alternatives), and all.
AGREEING = {
    "empty input": ("", BIG, accept(), "10",
                    selected(), selected(), (selected(),), selected()),
    "absent tag": ("10002001ab", BIG, accept(("10", ""), ("20", "ab")), "30",
                   selected(), selected(), (selected(),), selected()),
    "empty value": ("10002001ab", BIG, accept(("10", ""), ("20", "ab")), "10",
                    selected(""), selected(""), (selected(""),), selected("")),
    "one occurrence": ("10002001ab", BIG, accept(("10", ""), ("20", "ab")), "20",
                       selected("ab"), selected("ab"), (selected("ab"),), selected("ab")),
    "repeated value": (
        "1001ab1001cd1001ab", BIG, accept(("10", "ab"), ("10", "cd"), ("10", "ab")), "10",
        selected("ab"), selected("ab"), (selected("ab"), selected("cd")),
        selected("ab", "cd", "ab")),
    "equal values": ("1001ab1001ab", BIG, accept(("10", "ab"), ("10", "ab")), "10",
                     selected("ab"), selected("ab"), (selected("ab"),), selected("ab", "ab")),
    "repeated tag with an empty value": (
        "1001ab200210011000", BIG, accept(("10", "ab"), ("20", "1001"), ("10", "")), "10",
        selected("ab"), selected(""), (selected("ab"), selected("")), selected("ab", "")),
    "little-endian tag": ("341201ab123401cd", LITTLE_TAG, accept(("1234", "ab"), ("3412", "cd")),
                          "1234", selected("ab"), selected("ab"), (selected("ab"),), selected("ab")),
    "little-endian length": ("100100ab", LITTLE_LENGTH, accept(("10", "ab")), "10",
                             selected("ab"), selected("ab"), (selected("ab"),), selected("ab")),
    "truncated value after a match": (
        "1001ab2002cd", BIG, reject("truncated.value"), "10",
        reject("truncated.value"), reject("truncated.value"), (reject("truncated.value"),),
        reject("truncated.value")),
    "truncated tag after a match": (
        "341201ab34", LITTLE_TAG, reject("truncated.header.tag"), "1234",
        reject("truncated.header.tag"), reject("truncated.header.tag"),
        (reject("truncated.header.tag"),), reject("truncated.header.tag")),
    "truncated length after a match": (
        "100100ab1001", LITTLE_LENGTH, reject("truncated.header.length"), "10",
        reject("truncated.header.length"), reject("truncated.header.length"),
        (reject("truncated.header.length"),), reject("truncated.header.length")),
}

REPEATED = ("1001ab1001cd1001ab", accept(("10", "ab"), ("10", "cd"), ("10", "ab")))
EMPTY = ("10002001ab", accept(("10", ""), ("20", "ab")))
SUFFIX = ("1001ab2002cd", reject("truncated.value"))

# View, octets and decoded result, queried tag, the wrong results of the
# lookup, and the expected findings.
CONTRADICTING = {
    "dropped duplicate at the end": (
        "all", REPEATED, "10", [selected("ab", "cd")], [("count", "selected[2]")]),
    "dropped occurrence in the middle": (
        "all", REPEATED, "10", [selected("ab", "ab")], [("count", "selected[1]")]),
    "extra occurrence": (
        "all", REPEATED, "10", [selected("ab", "cd", "ab", "ab")], [("count", "selected[3]")]),
    "occurrences in another order": (
        "all", REPEATED, "10", [selected("cd", "ab", "ab")], [("value", "selected[0]")]),
    "last occurrence for all": (
        "all", REPEATED, "10", [selected("ab", "cd", "cd")], [("value", "selected[2]")]),
    "all absent": ("all", REPEATED, "10", [selected()], [("presence", "selected")]),
    "wrong first": ("first", REPEATED, "10", [selected("cd")], [("value", "selected[0]")]),
    "wrong last": ("last", REPEATED, "10", [selected("cd")], [("value", "selected[0]")]),
    "missing alternative": (
        "any", REPEATED, "10", [selected("ab")], [("alternative-missing", "alternatives[1]")]),
    "extra alternative": (
        "any", REPEATED, "10", [selected("ab"), selected("cd"), selected("ee")],
        [("alternative-extra", "alternatives[2]")]),
    "missing and extra alternatives": (
        "any", REPEATED, "10", [selected("ee"), selected("cd"), selected("ff")],
        [("alternative-missing", "alternatives[0]"), ("alternative-extra", "alternatives[0]"),
         ("alternative-extra", "alternatives[2]")]),
    "alternatives in another order": (
        "any", REPEATED, "10", [selected("cd"), selected("ab")],
        [("alternative-order", "alternatives[0]")]),
    "alternatives of an absent tag": (
        "any", REPEATED, "30", [selected("ab"), selected("cd")], [("presence", "selected")]),
    **{f"empty value as absent, {view}": (
        view, EMPTY, "10", [selected()], [("presence", "selected")]) for view in VIEWS},
    **{f"absent as empty value, {view}": (
        view, EMPTY, "30", [selected("")], [("presence", "selected")]) for view in VIEWS},
    **{f"match before a truncated suffix, {view}": (
        view, SUFFIX, "10", [selected("ab")], [("outcome", "outcome")]) for view in VIEWS},
    **{f"rejected complete input, {view}": (
        view, EMPTY, "20", [reject("truncated.value")], [("outcome", "outcome")])
       for view in VIEWS},
    **{f"another leaf reason, {view}": (
        view, SUFFIX, "10", [reject("truncated.header.length")], [("reason", "reason")])
       for view in VIEWS},
    "an ancestor of the reason": (
        "first", SUFFIX, "10", [reject("truncated")], [("reason", "reason")]),
}


class RelationTests(unittest.TestCase):
    """The comparison of one strict decode with one strict lookup."""

    def test_correct_expectations_agree(self):
        for name, (octets, configuration, decoded, tag, *results) in AGREEING.items():
            for view, expected in zip(VIEWS, results):
                with self.subTest(name, view=view):
                    alternatives = expected if view == "any" else (expected,)
                    comparison = compare(
                        decode(1, octets, decoded, configuration),
                        lookup(2, view, octets, tag, *alternatives, configuration=configuration))
                    self.assertEqual(findings(comparison), [])
                    result = outcome(comparison, view)
                    self.assertEqual((result.status, result.pairs), ("agreement", 1))
                    self.assertEqual(result.rejections, int(decoded["outcome"] == "reject"))

    def test_wrong_lookup_is_found(self):
        for name, (view, (octets, decoded), tag, wrong, expected) in CONTRADICTING.items():
            with self.subTest(name):
                comparison = compare(decode(1, octets, decoded), lookup(2, view, octets, tag, *wrong))
                self.assertEqual(findings(comparison), expected)
                for item in comparison.contradictions:
                    self.assertEqual((item.relation, item.first, item.second),
                                     (f"decode-lookup.strict.{view}", "test.flat.000001/decode",
                                      f"test.flat.000002/lookup-{view}"))
                result = outcome(comparison, view)
                self.assertEqual((result.status, result.pairs, result.contradicting),
                                 ("contradiction", 1, 1))

    def test_wrong_decode_is_found(self):
        correct = lookup(2, "all", REPEATED[0], "10", selected("ab", "cd", "ab"))
        for elements, expected in (
                ((("10", "ab"), ("10", "cd")), [("count", "selected[2]")]),
                ((("10", "ab"), ("10", "ab"), ("10", "ab")), [("value", "selected[1]")]),
                ((("01", "ab"), ("01", "cd"), ("01", "ab")), [("presence", "selected")])):
            with self.subTest(elements):
                comparison = compare(decode(1, REPEATED[0], accept(*elements)), correct)
                self.assertEqual(findings(comparison), expected)

    def test_wrong_byte_order_is_found(self):
        tag = decode(1, "341201ab", accept(("3412", "ab")), LITTLE_TAG)
        length = decode(1, "100100ab", reject("truncated.value"), LITTLE_LENGTH)
        for view in VIEWS:
            with self.subTest(view):
                self.assertEqual(
                    findings(compare(tag, lookup(2, view, "341201ab", "1234", selected("ab"),
                                                 configuration=LITTLE_TAG))),
                    [("presence", "selected")])
                self.assertEqual(
                    findings(compare(length, lookup(2, view, "100100ab", "10", selected("ab"),
                                                    configuration=LITTLE_LENGTH))),
                    [("outcome", "outcome")])

    def test_diagnostics_name_both_checks_and_values(self):
        first = decode(1, *REPEATED)
        for second, expected in (
                (lookup(2, "all", REPEATED[0], "10", selected("ab", "cd")),
                 'decode-lookup.strict.all: consistency.count at selected[2]: '
                 'test.flat.000001/decode has 3 values ["ab", "cd", "ab"] (derived), '
                 'test.flat.000002/lookup-all has 2 values ["ab", "cd"]'),
                (lookup(2, "last", REPEATED[0], "10", selected("cd")),
                 'decode-lookup.strict.last: consistency.value at selected[0]: '
                 'test.flat.000001/decode has "ab" (derived), '
                 'test.flat.000002/lookup-last has "cd"'),
                (lookup(2, "first", REPEATED[0], "10", reject("truncated.value")),
                 'decode-lookup.strict.first: consistency.outcome at outcome: '
                 'test.flat.000001/decode has accept, '
                 'test.flat.000002/lookup-first has reject with truncated.value')):
            with self.subTest(expected):
                self.assertEqual([str(item) for item in compare(first, second).contradictions],
                                 [expected])

    def test_impossible_alternatives_are_an_error(self):
        for document in (
                lookup(2, "first", REPEATED[0], "10", selected("ab"), selected("cd")),
                lookup(2, "any", REPEATED[0], "10", selected("ab"), reject("truncated.value")),
                lookup(2, "any", REPEATED[0], "10", selected("ab"), selected("ab"))):
            with self.subTest(document["normative"]["assertions"][0]["expect"]):
                with self.assertRaises(consistency.ConsistencyError):
                    compare(decode(1, *REPEATED), document)


class MatchingTests(unittest.TestCase):
    """Which checks are compared, and how the others are counted."""

    def side(self, comparison, view, index):
        side = outcome(comparison, view).sides[index]
        self.assertEqual(side.matched + side.outside + len(side.unmatched), side.subjects)
        return side.subjects, side.matched, side.unmatched

    def test_other_subjects_are_not_compared(self):
        first = decode(1, "1001ab", accept(("10", "ab")))
        # Each lookup would contradict the decode if it were compared.
        for name, second in {
                "octets": lookup(2, "first", "1001cd", "10", selected("cd")),
                "suffix": lookup(2, "first", "1001ab20", "10", reject("truncated.header.length")),
                "configuration": lookup(2, "first", "1001ab", "10", selected("cd"),
                                        configuration=OTHER_SPELLING)}.items():
            with self.subTest(name):
                second["informative"]["related"] = ["test.flat.000001"]
                comparison = compare(first, second)
                self.assertEqual(comparison.contradictions, [])
                self.assertEqual(outcome(comparison, "first").status, "not-compared")
                self.assertEqual(self.side(comparison, "first", 0),
                                 (1, 0, [["test.flat.000001/decode"]]))
                self.assertEqual(self.side(comparison, "first", 1),
                                 (1, 0, [["test.flat.000002/lookup-first"]]))

    def test_member_order_is_irrelevant(self):
        reordered = {name: dict(reversed(BIG[name].items())) for name in ("length", "tag")}
        comparison = compare(decode(1, "1001ab", accept(("10", "ab"))),
                             lookup(2, "first", "1001ab", "10", selected("ab"),
                                    configuration=reordered))
        self.assertEqual(outcome(comparison, "first").pairs, 1)

    def test_one_decode_matches_several_tags(self):
        comparison = compare(decode(1, *EMPTY),
                             lookup(2, "all", EMPTY[0], "10", selected("")),
                             lookup(3, "all", EMPTY[0], "20", selected("ab")),
                             lookup(4, "all", EMPTY[0], "30", selected()))
        self.assertEqual(outcome(comparison, "all").pairs, 3)
        self.assertEqual(self.side(comparison, "all", 0), (1, 1, []))
        self.assertEqual(self.side(comparison, "all", 1), (3, 3, []))

    def test_every_repeated_subject_is_compared(self):
        comparison = compare(decode(1, *EMPTY), decode(3, *EMPTY),
                             lookup(2, "all", EMPTY[0], "20", selected("ab")),
                             lookup(4, "all", EMPTY[0], "20", selected("cd")))
        result = outcome(comparison, "all")
        self.assertEqual((result.pairs, result.contradicting), (4, 2))
        self.assertEqual([(item.first, item.second) for item in comparison.contradictions],
                         [("test.flat.000001/decode", "test.flat.000004/lookup-all"),
                          ("test.flat.000003/decode", "test.flat.000004/lookup-all")])
        self.assertEqual(self.side(comparison, "all", 0), (1, 1, []))
        self.assertEqual(self.side(comparison, "all", 1), (1, 1, []))

    def test_unmatched_repeated_subject_is_counted_once(self):
        comparison = compare(decode(3, *EMPTY), decode(1, *EMPTY))
        self.assertEqual(self.side(comparison, "all", 0),
                         (1, 0, [["test.flat.000001/decode", "test.flat.000003/decode"]]))

    def test_requests_count_subjects_without_any_pair(self):
        comparison = compare(decode(1, *EMPTY), decode(2, *REPEATED),
                             lookup(3, "last", EMPTY[0], "10", selected("")),
                             case(4, ("encode", "strict", "sequence"), BIG,
                                  {"elements": []}, {"outcome": "accept", "octets": ""}))
        usage = {str(item.request): (item.subjects, item.unmatched) for item in comparison.requests}
        self.assertEqual(len(usage), 14)
        self.assertEqual(usage["decode strict sequence"], (2, 1))
        self.assertEqual(usage["lookup strict last"], (1, 0))
        self.assertEqual(usage["lookup strict first"], (0, 0))
        # No implemented relation has this request, so it is not a gap.
        self.assertEqual(usage["encode strict sequence"], (1, None))

    def test_valid_input_is_not_compared_with_a_strict_decode(self):
        comparison = compare(decode(1, *EMPTY), lookup(2, "all", EMPTY[0], "20", selected("cd"),
                                                       strictness="valid-input"))
        self.assertEqual(comparison.contradictions, [])
        self.assertEqual(outcome(comparison, "all").status, "not-compared")

    def test_edition_is_irrelevant(self):
        second = lookup(2, "first", EMPTY[0], "20", selected("cd"))
        second["normative"]["standard"]["ref"] = STANDARD.format(99)
        self.assertEqual(findings(compare(decode(1, *EMPTY), second)), [("value", "selected[0]")])

    def test_unclassified_checks_are_visible(self):
        required = decode(1, *EMPTY)
        required["normative"]["assertions"][0]["requires"] = ["view-first"]
        unknown = case(2, ("decode", "strict", "first"), BIG, {"octets": ""}, accept(), key="first")
        rules = decode(3, *EMPTY)
        rules["normative"]["standard"]["rules"] = "other"
        other = decode(4, *EMPTY)
        other["normative"]["standard"]["ref"] = "urn:opentlv:corpus:standard:sample:1"
        documents = [rules, unknown, required, other]
        checks, unclassified, others = consistency.read_checks(documents)
        self.assertEqual((checks, others), ([], 1))
        self.assertEqual(unclassified, ["test.flat.000001/decode", "test.flat.000002/first",
                                        "test.flat.000003/decode"])
        self.assertIn("  test.flat.000002/first",
                      consistency.report_lines(consistency.compare_checks(checks, unclassified)))


class ReportTests(unittest.TestCase):
    """The statuses, and the order of the output."""

    def test_every_relation_is_listed(self):
        lines = consistency.report_lines(compare())
        names = [line.strip() for line in lines if line.startswith("  ") and line[2] != " "][:21]
        self.assertEqual(names, [
            "decode-lookup.strict.first: not-compared",
            "decode-lookup.strict.last: not-compared",
            "decode-lookup.strict.any: not-compared",
            "decode-lookup.strict.all: not-compared",
            "decode-lookup.valid-input.first: not-implemented",
            "decode-lookup.valid-input.last: not-implemented",
            "decode-lookup.valid-input.any: not-implemented",
            "decode-lookup.valid-input.all: not-implemented",
            "strictness.decode.sequence: not-implemented",
            "strictness.encode.sequence: not-implemented",
            "strictness.lookup.first: not-implemented",
            "strictness.lookup.last: not-implemented",
            "strictness.lookup.any: not-implemented",
            "strictness.lookup.all: not-implemented",
            "inverse.strict: not-implemented",
            "inverse.valid-input: not-implemented",
            "round-trip.decode-encode.decode: not-implemented",
            "round-trip.decode-encode.encode: not-implemented",
            "round-trip.encode-decode.encode: not-implemented",
            "round-trip.encode-decode.decode: not-implemented",
            "repeated-subject: not-implemented",
        ])

    def test_order_of_documents_is_irrelevant(self):
        documents = [decode(20, *REPEATED), decode(3, *REPEATED), decode(5, *EMPTY),
                     decode(6, "ff", reject("truncated.header.length"))]
        documents += [lookup(30 + index, view, REPEATED[0], "10", *wrong)
                      for index, (view, wrong) in enumerate((
                          ("any", [selected("ee"), selected("ff")]), ("all", [selected("ab")]),
                          ("first", [selected("cd")]), ("last", [selected()])))]
        documents.append(lookup(1, "first", REPEATED[0], "10", selected("ee")))
        comparison = compare(*documents)
        expected = consistency.report_lines(comparison, list_unmatched=True)
        self.assertEqual(
            [(item.relation.rpartition(".")[2], item.first[10:16], item.second[10:16])
             for item in comparison.contradictions],
            [("first", "000003", "000001"), ("first", "000003", "000032"),
             ("first", "000020", "000001"), ("first", "000020", "000032"),
             ("last", "000003", "000033"), ("last", "000020", "000033"),
             *[("any", "000003", "000030")] * 4, *[("any", "000020", "000030")] * 4,
             ("all", "000003", "000031"), ("all", "000020", "000031")])
        generator = random.Random(114)
        for _ in range(20):
            generator.shuffle(documents)
            self.assertEqual(
                consistency.report_lines(compare(*documents), list_unmatched=True), expected)

    def test_alternatives_are_sorted_by_code_and_number(self):
        values = [f"{index:02x}" for index in range(12)]
        octets = "".join(f"1001{value}" for value in values)
        comparison = compare(decode(1, octets, accept(*(("10", value) for value in values))),
                             lookup(2, "any", octets, "10", selected("ee"), selected("ff")))
        self.assertEqual(findings(comparison),
                         [("alternative-missing", f"alternatives[{index}]") for index in range(12)]
                         + [("alternative-extra", f"alternatives[{index}]") for index in range(2)])
        self.assertEqual(outcome(comparison, "any").contradicting, 1)


class CommandTests(unittest.TestCase):
    """The command line, in a temporary Git repository."""

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        subprocess.run(("git", "init", "-q", str(self.root)), check=True, capture_output=True)
        self.registry = json.loads((ROOT / "registry.json").read_bytes())
        self.registry["namespaces"].append({
            "id": "test.flat", "collection": "conformance", "purpose": "Synthetic cases",
            "standards": [{"ref": STANDARD.format(edition), "rules": "flat"}
                          for edition in (1, 2, 6)],
            "highest_serial": 9, "status": "open"})
        for source in (*ROOT.glob("schemas/*.json"), *ROOT.glob("fixed/*.md")):
            self.write(source.relative_to(ROOT).as_posix(), source.read_bytes())
        self.write_json("registry.json", self.registry)
        self.events = {"conformance": [], "example": []}
        self.write_logs()

    def write(self, path, data):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    def write_json(self, path, value):
        self.write(path, (json.dumps(value, indent=2) + "\n").encode())

    def write_logs(self):
        for collection, path in integrity.LOGS.items():
            self.write_json(path, {"schema": integrity.LIFECYCLE_SCHEMA, "collection": collection,
                                   "events": self.events[collection]})

    def write_cases(self, *documents):
        paths = []
        for document in documents:
            clause = {"decode": "decode.accept", "lookup": "lookup.accept"}
            assertion = document["normative"]["assertions"][0]
            assertion["clauses"] = [clause[assertion["request"]["operation"]]]
            paths.append(f"fixed/cases/{document['id']}.json")
            self.write_json(paths[-1], document)
        self.write("REUSE.toml", ("version = 1\n\n[[annotations]]\npath = " + json.dumps(paths)
                                  + '\nSPDX-License-Identifier = "MIT"\n').encode())

    def run_command(self, *arguments):
        output, errors = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            status = consistency.main(["--root", str(self.root), *arguments])
        return status, output.getvalue(), errors.getvalue()

    def test_agreement_and_gaps_pass(self):
        self.write_cases(decode(1, *EMPTY), decode(2, *REPEATED),
                         lookup(3, "first", EMPTY[0], "20", selected("ab")))
        status, output, errors = self.run_command()
        self.assertEqual((status, errors), (0, ""))
        self.assertIn("cases: 3 active, 0 deprecated, 0 invalid\n", output)
        self.assertIn("  decode-lookup.strict.first: agreement\n"
                      "    pairs: 1, 1 agreeing (0 rejections), 0 contradicting\n"
                      "    decode strict sequence: 2 subjects, 1 matched, 0 outside, 1 unmatched\n"
                      "    lookup strict first: 1 subjects, 1 matched, 0 outside, 0 unmatched\n",
                      output)
        self.assertTrue(output.endswith("consistency check: 1 pairs, 0 contradicting; "
                                        "3 relations without pairs, 17 not implemented\n"), output)
        self.assertNotIn("unmatched: ", output)
        self.assertIn("      unmatched: test.flat.000002/decode\n",
                      self.run_command("--unmatched")[1])

    def test_contradiction_fails_and_changes_no_file(self):
        self.write_cases(decode(1, *EMPTY), lookup(2, "all", EMPTY[0], "10", selected()))
        before = {path: path.read_bytes() for path in self.root.rglob("*.json")}
        status, output, _ = self.run_command()
        self.assertEqual(status, 1)
        self.assertIn("decode-lookup.strict.all: consistency.presence at selected: "
                      'test.flat.000001/decode has [""] (derived), '
                      "test.flat.000002/lookup-all has []\n", output)
        self.assertEqual({path: path.read_bytes() for path in self.root.rglob("*.json")}, before)

    def test_only_active_cases_are_compared(self):
        first = decode(1, *EMPTY)
        self.write_cases(first, lookup(2, "all", EMPTY[0], "10", selected()))
        self.events["conformance"].append({
            "seq": 1, "event": "invalidate", "case": first["id"],
            "digest": integrity.definition_digest(first), "reason": "incorrect-expectation",
            "detail": "A synthetic event.", "actor": "example-author",
            "review": {"status": "self-reviewed", "reviewers": ["example-author"],
                       "date": "2026-12-29"}})
        self.write_logs()
        status, output, errors = self.run_command()
        self.assertEqual((status, errors), (0, ""))
        self.assertIn("cases: 1 active, 0 deprecated, 1 invalid\n", output)
        self.assertIn("decode-lookup.strict.all: not-compared\n", output)

    def test_unreadable_collection_reports_no_counts(self):
        self.write_cases(decode(1, *EMPTY))
        self.write("fixed/cases/test.flat.000001.json", b"{")
        status, output, errors = self.run_command()
        self.assertEqual((status, output), (2, ""))
        self.assertIn("json.syntax", errors)

    def test_unexpected_structure_reports_no_counts(self):
        wrong = decode(1, *EMPTY)
        del wrong["normative"]["assertions"][0]["expect"]["result"]["elements"]
        self.write_cases(wrong, lookup(2, "all", EMPTY[0], "10", selected("")))
        status, output, errors = self.run_command()
        self.assertEqual((status, output), (2, ""))
        self.assertIn("run the schema hooks", errors)

    def test_missing_repository_is_an_error(self):
        with tempfile.TemporaryDirectory() as directory:
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(consistency.main(["--root", str(Path(directory) / "missing")]), 2)


if __name__ == "__main__":
    unittest.main()
