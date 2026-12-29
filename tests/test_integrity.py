# SPDX-FileCopyrightText: 2026 Marek Cingel
# SPDX-License-Identifier: MIT

"""Test the collection, history, and digest checks of scripts/integrity.py.

Each test builds a synthetic repository snapshot in memory, or a temporary
Git repository, so no test changes the Corpus collections. Only the digest
test of the example cases and the tests of the registered requests read
Corpus data. The synthetic conformance namespace test.flat is registered only in
these snapshots.
"""

import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import unittest.mock

from scripts import integrity
from scripts.integrity import (
    CASE_SCHEMA, COMPLETE_INPUT, LIFECYCLE_SCHEMA, REGISTRY_SCHEMA, REPRESENTABLE_INPUT,
    VALIDATED_SCHEMAS, DocumentError, Snapshot, canonical, check_history, check_snapshot,
    definition_digest, parse_json,
)


ROOT = Path(__file__).resolve().parents[1]
FIXED = "urn:opentlv:corpus:standard:fixed"
FIXED_SCHEMA = "urn:opentlv:corpus:schema:fixed"
SAMPLE = "urn:opentlv:corpus:standard:sample"
SAMPLE_SCHEMA = "urn:opentlv:corpus:schema:sample"
SEQUENCE = {"operation": "decode", "strictness": "strict", "view": "sequence"}
VALID_SEQUENCE = {"operation": "decode", "strictness": "valid-input", "view": "sequence"}
FIRST = {"operation": "decode", "strictness": "strict", "view": "first"}
ENCODE = {"operation": "encode", "strictness": "strict", "view": "sequence"}
VALID_ENCODE = {"operation": "encode", "strictness": "valid-input", "view": "sequence"}
DECODE_ENCODE = {"operation": "decode-encode", "strictness": "strict", "view": "sequence"}
ENCODE_DECODE = {"operation": "encode-decode", "strictness": "strict", "view": "sequence"}
REVIEW = {"status": "peer-reviewed", "reviewers": ["example-reviewer"], "date": "2026-12-13"}
SELF_REVIEW = {"status": "self-reviewed", "reviewers": ["example-author"], "date": "2026-12-13"}


def make_case(case_id, octets="0101aa", reason=None, title="A synthetic case"):
    if reason:
        result = {"outcome": "reject", "reason": reason}
    else:
        result = {"outcome": "accept", "elements": [{"tag": "01", "value": "aa"}]}
    return {
        "schema": CASE_SCHEMA,
        "id": case_id,
        "normative": {
            "standard": {"ref": FIXED, "rules": "flat"},
            "configuration": {
                "tag": {"width": 1, "byte_order": "big-endian"},
                "length": {"width": 1, "byte_order": "big-endian"},
            },
            "input": {"octets": octets},
            "assertions": [{
                "key": "decode",
                "request": dict(SEQUENCE),
                "clauses": ["element.tag", "element.value"],
                "expect": {"result": result},
            }],
        },
        "informative": {
            "title": title,
            "tags": ["sample"],
            "oracle": {
                "kind": "specification",
                "rationale": "The expectation follows from the format rules.",
                "review": copy.deepcopy(REVIEW),
            },
            "provenance": {"origin": "authored", "authors": ["example-author"], "license": "MIT"},
        },
    }


def lookup(view, strictness="strict"):
    """A lookup request."""
    return {"operation": "lookup", "strictness": strictness, "view": view}


def first_view(assertion, key="decode-first"):
    """A copy of an assertion that requests the first view."""
    return {"key": key, "request": dict(FIRST), "clauses": list(assertion["clauses"]),
            "requires": ["view-first"], "expect": copy.deepcopy(assertion["expect"])}


def registered(request, clauses, reasons=(), capabilities=()):
    """A request with its lists, as the registry records it."""
    return {**request, "clauses": list(clauses), "reasons": list(reasons), "capabilities": list(capabilities)}


def make_registry():
    lists = (["element.tag", "element.value", "decode.reject"],
             ["truncated", "truncated.header", "truncated.value"], ["view-first"])
    return {
        "schema": REGISTRY_SCHEMA,
        "standards": [{
            "ref": FIXED,
            "title": "Fixed TLV",
            "contract": "fixed/README.md",
            "payload_schema": FIXED_SCHEMA,
            "rules": [{"id": "flat", "requests": [registered(SEQUENCE, *lists), registered(FIRST, *lists)]}],
        }],
        "namespaces": [
            {"id": "test.flat", "collection": "conformance", "purpose": "Synthetic conformance cases",
             "standards": [{"ref": FIXED, "rules": "flat"}], "highest_serial": 3, "status": "open"},
            {"id": "example.case", "collection": "example", "purpose": "Synthetic examples",
             "standards": [{"ref": FIXED, "rules": "flat"}], "highest_serial": 1, "status": "open"},
        ],
        "reasons": [
            {"id": "truncated", "description": "The input ends inside an element"},
            {"id": "truncated.header", "parent": "truncated", "description": "The input ends inside a header"},
            {"id": "truncated.value", "parent": "truncated", "description": "The input ends inside the value"},
        ],
        "capabilities": [{"id": "view-first", "description": "Decodes the first element only"}],
        "licenses": [{"id": "MIT"}, {"id": "Apache-2.0"}],
    }


def make_event(kind, case, digest, reason, actor="example-author", review=REVIEW, **members):
    event = {"seq": 0, "event": kind, "case": case, "digest": digest}
    for name in ("revised_digest", "removed_keys", "replacement"):
        if name in members:
            event[name] = members[name]
    event.update({"reason": reason, "detail": "A synthetic event.", "actor": actor,
                  "review": copy.deepcopy(review)})
    return event


def dump(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


class Tree:
    """A synthetic repository snapshot, built from Python values."""

    def __init__(self):
        self.registry = make_registry()
        self.logs = {
            "conformance": {"schema": LIFECYCLE_SCHEMA,
                            "collection": "conformance", "events": []},
            "example": {"schema": LIFECYCLE_SCHEMA,
                        "collection": "example", "events": []},
        }
        self.cases = {}
        self.raw = {}
        self.licenses = {}
        self.extra = {
            "fixed/README.md": b"# Fixed TLV\n",
            "schemas/case.schema.json": dump({"$id": CASE_SCHEMA}),
            "schemas/fixed.schema.json": dump({"$id": FIXED_SCHEMA}),
            "schemas/lifecycle.schema.json": dump({"$id": LIFECYCLE_SCHEMA}),
            "schemas/registry.schema.json": dump({"$id": REGISTRY_SCHEMA}),
        }
        self.add(make_case("test.flat.000001"))
        self.add(make_case("test.flat.000002", octets="0102aa", reason="truncated.value"))
        self.add(make_case("test.flat.000003", octets="0201bb", title="Another synthetic case"))
        self.add(make_case("example.case.000001"))

    def add(self, document, domain="fixed"):
        case_id = document["id"]
        if case_id.startswith("example."):
            path = f"examples/cases/{case_id}.json"
        else:
            path = f"{domain}/cases/{case_id}.json"
        self.cases[path] = document
        return path

    def path(self, case_id):
        return next(path for path, document in self.cases.items() if document["id"] == case_id)

    def case(self, case_id):
        return self.cases[self.path(case_id)]

    def digest(self, case_id):
        return definition_digest(self.case(case_id))

    def append(self, event, collection="conformance"):
        events = self.logs[collection]["events"]
        event["seq"] = len(events) + 1
        events.append(event)
        return event

    def namespace(self, namespace_id):
        return next(entry for entry in self.registry["namespaces"] if entry["id"] == namespace_id)

    @property
    def requests(self):
        """The registered requests of Fixed TLV with the rule set flat."""
        return self.registry["standards"][0]["rules"][0]["requests"]

    def register(self, *requests, clauses, reasons=(), serials=4):
        """Register requests with the same lists, and allocate serials for their cases."""
        self.requests.extend(registered(request, clauses, reasons) for request in requests)
        self.namespace("test.flat")["highest_serial"] = serials

    def files(self):
        files = dict(self.extra)
        files["registry.json"] = dump(self.registry)
        files["lifecycle.json"] = dump(self.logs["conformance"])
        files["examples/lifecycle.json"] = dump(self.logs["example"])
        for path, document in self.cases.items():
            files[path] = dump(document)
        reuse = ["version = 1"]
        for path in sorted(self.cases):
            license_id = self.licenses.get(path, "MIT")
            if license_id is not None:
                reuse += ["", "[[annotations]]", f"path = [{json.dumps(path)}]",
                          f"SPDX-License-Identifier = {json.dumps(license_id)}"]
        files["REUSE.toml"] = ("\n".join(reuse) + "\n").encode()
        files.update(self.raw)
        return {path: data for path, data in files.items() if data is not None}

    def snapshot(self, label="snapshot"):
        return Snapshot.from_files(self.files(), label)

    def copy(self):
        return copy.deepcopy(self)


def collection_codes(tree, validated=integrity.VALIDATED_SCHEMAS):
    report, _ = check_snapshot(tree.snapshot(), validated)
    return set(report.codes()), report


def history_codes(base, head, tags=(), validated=integrity.VALIDATED_SCHEMAS):
    collection, _ = check_snapshot(head.snapshot("head"), validated)
    history = check_history(base.snapshot("base"), head.snapshot("head"), tags)
    findings = collection.findings + history.findings
    return {finding.code for finding in findings}, "\n".join(map(str, findings))


# The complete case of the contract's digest vectors.
COMPLETE_CASE = {
    "schema": CASE_SCHEMA,
    "id": "example.case.000001",
    "normative": {
        "standard": {"ref": FIXED, "rules": "flat"},
        "configuration": {
            "tag": {"width": 2, "byte_order": "little-endian"},
            "length": {"width": 2, "byte_order": "big-endian"},
        },
        "input": {"octets": "0000000034120001aa34120002bbcc"},
        "assertions": [{
            "key": "decode",
            "request": dict(SEQUENCE),
            "clauses": ["sequence.layout", "element.tag", "element.length", "element.value",
                        "representation.tag"],
            "expect": {"result": {"outcome": "accept", "elements": [
                {"tag": "0000", "value": ""},
                {"tag": "1234", "value": "aa"},
                {"tag": "1234", "value": "bbcc"},
            ]}},
        }],
    },
    "informative": {
        "title": "Zero, empty, and repeated tags with independent byte orders",
        "tags": ["byte-order", "empty-value", "repeated-tag", "zero-tag"],
        "oracle": {"kind": "specification", "rationale": "See the contract.",
                   "review": {"status": "peer-reviewed", "reviewers": ["example-reviewer"],
                              "date": "2026-12-12"}},
        "provenance": {"origin": "authored", "authors": ["example-author"], "license": "MIT"},
    },
}
COMPLETE_DIGEST = "sha256:b409eb4522ccd9bf53000b27fbec8bac1802c963555dba9f3a3b7ca830be0163"


class DigestTests(unittest.TestCase):
    """The definition digest and its canonical JSON form."""

    def digest_of(self, document):
        return definition_digest(parse_json(dump(document)))

    def test_contract_vectors(self):
        self.assertEqual(self.digest_of(COMPLETE_CASE), COMPLETE_DIGEST)

        informative = copy.deepcopy(COMPLETE_CASE)
        informative["informative"]["title"] = "Another title"
        informative["informative"]["tags"].append("zz-added")
        self.assertEqual(self.digest_of(informative), COMPLETE_DIGEST)

        reordered = dict(reversed(list(COMPLETE_CASE.items())))
        text = json.dumps(reordered, separators=(",", ":")).encode()
        self.assertEqual(definition_digest(parse_json(text)), COMPLETE_DIGEST)

        clause_removed = copy.deepcopy(COMPLETE_CASE)
        clause_removed["normative"]["assertions"][0]["clauses"].remove("representation.tag")
        self.assertEqual(self.digest_of(clause_removed),
                         "sha256:608d7806040c07a4a9a94a3f1b9670b3fc49514e36f3e87e3212c75edb18bc45")

        subject = copy.deepcopy(COMPLETE_CASE)
        subject["normative"]["input"]["octets"] = "0000000034120001aa34120002bbcd"
        subject["normative"]["assertions"][0]["expect"]["result"]["elements"][2]["value"] = "bbcd"
        self.assertEqual(self.digest_of(subject),
                         "sha256:e0536763368586c89e4a0a245b0f5e9d949607ab3ddfb3f80e1da33471d23aee")

    def test_example_case_files_match_contract_vectors(self):
        root = Path(__file__).resolve().parents[1] / "examples" / "cases"
        expected = {
            "example.case.000001": COMPLETE_DIGEST,
            "example.case.000002": "sha256:a91ec2827b83c82722269503debb5dbe3afe7e9d10e69cb9682a8da15ea6a6b5",
            "example.case.000003": "sha256:38156e78f38fbfdc541acca650ca680ad3e242878f2de1977cccce5e9c5921d1",
            "example.case.000004": "sha256:981cfad253ae3ebdcdc6ea769820c537f5cd86109ba6bb2f11512bb5931a0c9d",
            "example.case.000005": "sha256:2de756dc9bff02dd4b7dbe75730ba6bed576350e640a8614f3e3c91953c71958",
            "example.case.000006": "sha256:e4a8e858094a70cba697afb3cdfd18042b06bef3e7a19ec805d2c061e0bd8028",
            "example.case.000007": "sha256:df6da49e838608f4e9c47785d587422e6c707d5e1fbf668b56180b96f2c37f22",
            "example.case.000008": "sha256:233946d202d56ae973a81bc7b07eca0100a63def69463e427a05e0125cc95928",
            "example.case.000009": "sha256:ffd61546125be694ef902d9517afec9dbe43d704aac09311c70ff25600f723e9",
            "example.case.000010": "sha256:4d1d250e340a697b6298b4e25c9cdb8c837173fd1c151ddb1e09ede531e47958",
            "example.case.000011": "sha256:e76ab3755db52a4266edcbb2060c1e239d278117939756e0d23f28df7c282d65",
            "example.case.000012": "sha256:e53b2d7a5610d67914d63fb7fcaed37660a4e4e75ceea976783f18d9a6905486",
        }
        for case_id, digest in expected.items():
            with self.subTest(case_id):
                path = root / f"{case_id}.json"
                self.assertEqual(definition_digest(parse_json(path.read_bytes())), digest)

    def test_canonical_form(self):
        # Original interoperability examples of the RFC 8785 rules. Each
        # expected form was also produced by an independent JCS
        # implementation; see docs/integrity.md.
        vectors = {
            # Names sort by UTF-16 code units: U+1D11E (D834 DD1E) sorts
            # before U+FF21, unlike in code point order.
            '{"\\uff21":"fullwidth A","\\ud834\\udd1e":"G clef","\\u00e9":"e acute","a":"a",'
            '"B":"B","\\n":"newline","":"empty","aa":"aa"}':
                '{"":"empty","\\n":"newline","B":"B","a":"a","aa":"aa","\u00e9":"e acute",'
                '"\U0001d11e":"G clef","\uff21":"fullwidth A"}',
            # Only ", \, and U+0000 through U+001F are escaped, with short
            # forms where JSON has them; / and U+007F and above are literal.
            '{"text":"\\u0000\\u0007\\b\\t\\n\\u000b\\f\\r\\u001f \\"\\\\\\/\\u007f\\u0080'
            '\\u2028\\u20ac\\ud83d\\ude00"}':
                '{"text":"\\u0000\\u0007\\b\\t\\n\\u000b\\f\\r\\u001f \\"\\\\/\x7f\x80'
                '\u2028\u20ac\U0001f600"}',
            '{"z":[null,true,false,0,9007199254740991,-9007199254740991],'
            '"nested":{"b":{},"a":[]}}':
                '{"nested":{"a":[],"b":{}},"z":[null,true,false,0,9007199254740991,'
                '-9007199254740991]}',
            '{\n  "name": "Ada",\n  "address": "1 Example Road",\n  "city": "Example City",\n'
            '  "zip": "00000",\n  "state": "EX"\n}\n':
                '{"address":"1 Example Road","city":"Example City","name":"Ada","state":"EX",'
                '"zip":"00000"}',
        }
        for text, expected in vectors.items():
            with self.subTest(expected):
                self.assertEqual(canonical(parse_json(text.encode("utf-8"))), expected)

    def test_minus_zero(self):
        self.assertEqual(canonical(parse_json(b"[-0]", allow_minus_zero=True)), "[0]")
        with self.assertRaises(DocumentError) as raised:
            parse_json(b"[-0]")
        self.assertEqual(raised.exception.code, "json.number")

    def test_rejected_documents(self):
        rejected = {
            b'{"a":1,"a":2}': "json.duplicate-member",
            b'{"a":{"b":1,"b":1}}': "json.duplicate-member",
            b'[1.0]': "json.number",
            b'[2.5]': "json.number",
            b'[1e2]': "json.number",
            b'[NaN]': "json.number",
            b'[Infinity]': "json.number",
            b'[-Infinity]': "json.number",
            b'[9007199254740992]': "json.number",
            b'[-9007199254740992]': "json.number",
            b'["\\ud800"]': "json.string",
            b'{"\\udc00":1}': "json.string",
            b'\xef\xbb\xbf{}': "json.encoding",
            b'["\xff"]': "json.encoding",
            b'{"a":1} x': "json.syntax",
            b'{"a":1,}': "json.syntax",
        }
        for data, code in rejected.items():
            with self.subTest(data):
                with self.assertRaises(DocumentError) as raised:
                    parse_json(data)
                self.assertEqual(raised.exception.code, code)

    def test_boundary_integers_are_accepted(self):
        self.assertEqual(parse_json(b"[9007199254740991,-9007199254740991]"),
                         [9007199254740991, -9007199254740991])


class CollectionTests(unittest.TestCase):
    """The collection rules of one snapshot."""

    def assertCodes(self, tree, *codes, validated=integrity.VALIDATED_SCHEMAS):
        found, report = collection_codes(tree, validated)
        message = "\n".join(map(str, report.findings))
        for code in codes:
            self.assertIn(code, found, message)
        if not codes:
            self.assertEqual(found, set(), message)

    def test_valid_snapshot(self):
        self.assertCodes(Tree())

    def test_lexical_rules(self):
        cases = {
            b'{"schema": "x", "schema": "y"}\n': "json.duplicate-member",
            b'{"width": 2.0}\n': "json.number",
            b'{"width": NaN}\n': "json.number",
        }
        for data, code in cases.items():
            with self.subTest(code=code, data=data):
                tree = Tree()
                tree.raw[tree.path("test.flat.000001")] = data
                self.assertCodes(tree, code)

    def test_member_order(self):
        tree = Tree()
        case = tree.case("test.flat.000001")
        informative = case.pop("informative")
        normative = case.pop("normative")
        case["informative"], case["normative"] = informative, normative
        self.assertCodes(tree, "case.member-order")

        tree = Tree()
        review = tree.case("test.flat.000001")["informative"]["oracle"]["review"]
        review["date"] = review.pop("status")  # move status after date
        review["status"] = review.pop("date")
        review["date"] = "2026-12-13"
        self.assertCodes(tree, "case.member-order")

    def test_ascending_order(self):
        tree = Tree()
        tree.case("test.flat.000001")["informative"]["tags"] = ["zero", "alpha"]
        self.assertCodes(tree, "order.ascending")
        tree = Tree()
        tree.case("test.flat.000001")["informative"]["tags"] = ["alpha", "alpha"]
        self.assertCodes(tree, "order.ascending")

    def test_duplicate_case_id(self):
        tree = Tree()
        tree.add(make_case("test.flat.000001"), domain="other")
        self.assertCodes(tree, "case.duplicate-id", "case.path")

    def test_path_must_match_id_and_domain(self):
        tree = Tree()
        path = tree.path("test.flat.000003")
        document = tree.cases.pop(path)
        tree.cases["fixed/cases/test.flat.000004.json"] = document
        tree.licenses["fixed/cases/test.flat.000004.json"] = "MIT"
        self.assertCodes(tree, "case.path")

        tree = Tree()
        document = tree.cases.pop(tree.path("test.flat.000003"))
        tree.add(document, domain="other")
        self.assertCodes(tree, "case.path")

    def test_namespace_and_allocation(self):
        tree = Tree()
        tree.add(make_case("test.flat.000004"))
        self.assertCodes(tree, "case.serial")

        tree = Tree()
        tree.add(make_case("test.other.000001"))
        self.assertCodes(tree, "case.namespace")

        tree = Tree()
        tree.add(make_case("example.case.000001"), domain="fixed")
        tree.cases["fixed/cases/example.case.000001.json"] = tree.cases.pop(
            "examples/cases/example.case.000001.json")
        self.assertCodes(tree, "case.namespace")

        tree = Tree()
        tree.namespace("test.flat")["standards"] = [{"ref": FIXED, "rules": "nested"}]
        self.assertCodes(tree, "case.namespace", "registry.namespace")

    def test_registered_references(self):
        mutations = {
            "case.standard": lambda n, a: n["standard"].update(ref=SAMPLE),
            "case.request": lambda n, a: a["request"].update(view="last"),
            "case.clause": lambda n, a: a["clauses"].append("element.unknown"),
            "case.capability": lambda n, a: a.update(requires=["view-last"]),
            "case.reason": lambda n, a: a["expect"].update(result={"outcome": "reject", "reason": "truncated"}),
        }
        for code, mutate in mutations.items():
            with self.subTest(code):
                tree = Tree()
                normative = tree.case("test.flat.000002")["normative"]
                mutate(normative, normative["assertions"][0])
                self.assertCodes(tree, code)

        tree = Tree()
        tree.case("test.flat.000002")["normative"]["standard"]["rules"] = "nested"
        self.assertCodes(tree, "case.standard", "case.namespace")

        tree = Tree()
        assertion = tree.case("test.flat.000002")["normative"]["assertions"][0]
        assertion["expect"]["result"]["reason"] = "truncated.unknown"
        self.assertCodes(tree, "case.reason")

    def test_leaf_reasons_belong_to_a_request(self):
        # A child reason that only another request lists does not change the
        # leaves of this one.
        tree = Tree()
        tree.registry["reasons"].append({"id": "truncated.value.payload", "parent": "truncated.value",
                                         "description": "The input ends inside the payload"})
        tree.register(lookup("first"), clauses=["lookup.match"], serials=3,
                      reasons=["truncated", "truncated.value", "truncated.value.payload"])
        self.assertCodes(tree)

    def test_assertion_keys_and_redundancy(self):
        tree = Tree()
        assertions = tree.case("test.flat.000001")["normative"]["assertions"]
        assertions.append(first_view(assertions[0], key="decode"))
        self.assertCodes(tree, "case.duplicate-key")

        tree = Tree()
        assertions = tree.case("test.flat.000001")["normative"]["assertions"]
        second = copy.deepcopy(assertions[0])
        second["key"] = "decode-again"
        assertions.append(second)
        self.assertCodes(tree, "case.redundant-assertion")

        tree = Tree()
        assertions = tree.case("test.flat.000001")["normative"]["assertions"]
        assertions.append(first_view(assertions[0]))
        self.assertCodes(tree)

    def test_removed_key_is_never_reused(self):
        tree = Tree()
        before = tree.digest("test.flat.000001")
        assertions = tree.case("test.flat.000001")["normative"]["assertions"]
        assertions[0]["key"] = "decode-all"
        tree.append(make_event("revise", "test.flat.000001", before, "correction",
                               revised_digest=tree.digest("test.flat.000001"),
                               removed_keys=["decode"]))
        self.assertCodes(tree)
        assertions.append(first_view(assertions[0], key="decode"))
        tree.logs["conformance"]["events"][0]["revised_digest"] = tree.digest("test.flat.000001")
        self.assertCodes(tree, "case.removed-key")

    def test_related_cases(self):
        for related, code in ((["test.flat.000001"], "case.related"),
                              (["test.flat.000009"], "case.related"),
                              (["example.case.000001"], "case.related"),
                              (["test.flat.000003", "test.flat.000002"], "order.ascending")):
            with self.subTest(related):
                tree = Tree()
                informative = tree.case("test.flat.000001")["informative"]
                informative["related"] = related
                informative["oracle"] = informative.pop("oracle")
                informative["provenance"] = informative.pop("provenance")
                self.assertCodes(tree, code)
        tree = Tree()
        informative = tree.case("test.flat.000001")["informative"]
        informative["related"] = ["test.flat.000002", "test.flat.000003"]
        informative["oracle"] = informative.pop("oracle")
        informative["provenance"] = informative.pop("provenance")
        self.assertCodes(tree)

    def test_contributor_identities_and_review_independence(self):
        tree = Tree()
        tree.case("test.flat.000001")["informative"]["provenance"]["authors"] = ["Example-Author", "example-author"]
        self.assertCodes(tree, "case.identity")

        tree = Tree()
        tree.case("test.flat.000001")["informative"]["oracle"]["review"]["reviewers"] = ["EXAMPLE-AUTHOR"]
        self.assertCodes(tree, "case.review")

        tree = Tree()
        tree.case("test.flat.000001")["informative"]["oracle"]["review"]["status"] = "self-reviewed"
        self.assertCodes(tree, "case.review")

        tree = Tree()
        tree.case("test.flat.000001")["informative"]["oracle"]["review"] = copy.deepcopy(SELF_REVIEW)
        self.assertCodes(tree)

    def test_licenses(self):
        tree = Tree()
        tree.case("test.flat.000001")["informative"]["provenance"]["license"] = "GPL-3.0-only"
        tree.licenses[tree.path("test.flat.000001")] = "GPL-3.0-only"
        self.assertCodes(tree, "case.license")

        tree = Tree()
        tree.licenses[tree.path("test.flat.000001")] = "Apache-2.0"
        self.assertCodes(tree, "case.reuse")

        tree = Tree()
        tree.licenses[tree.path("test.flat.000001")] = None
        self.assertCodes(tree, "case.reuse")

    def assertRejected(self, tree, code, path, *texts):
        """The snapshot is rejected as a whole, so no other rule reports anything."""
        found, report = collection_codes(tree)
        message = "\n".join(map(str, report.findings))
        self.assertIn(code, found, message)
        self.assertTrue(all(item.startswith("snapshot.") for item in found), message)
        matching = [item.message for item in report.findings if (item.path, item.code) == (path, code)]
        self.assertTrue(matching, message)
        for text in texts:
            self.assertTrue(any(text in item for item in matching), message)

    def test_numbered_identities_reject_the_snapshot(self):
        case, example = "fixed/cases/test.flat.000001.json", "examples/cases/example.case.000001.json"
        mutations = {
            "case schema": (case, lambda t: t.cases[case].update(schema=CASE_SCHEMA + ":1"), CASE_SCHEMA + ":1"),
            "later case schema": (case, lambda t: t.cases[case].update(schema=CASE_SCHEMA + ":2"), CASE_SCHEMA + ":2"),
            "case format": (case, lambda t: t.cases[case]["normative"]["standard"].update(ref=FIXED + ":1"), FIXED + ":1"),
            "example": (example, lambda t: t.cases[example].update(schema=CASE_SCHEMA + ":1"), CASE_SCHEMA + ":1"),
            "registry": ("registry.json", lambda t: t.registry.update(schema=REGISTRY_SCHEMA + ":1"), REGISTRY_SCHEMA + ":1"),
            "registered format": ("registry.json", lambda t: t.registry["standards"][0].update(ref=FIXED + ":1"), FIXED + ":1"),
            "payload schema": ("registry.json", lambda t: t.registry["standards"][0].update(payload_schema=FIXED_SCHEMA + ":1"), FIXED_SCHEMA + ":1"),
            "namespace": ("registry.json", lambda t: t.namespace("test.flat")["standards"][0].update(ref=FIXED + ":1"), FIXED + ":1"),
            "conformance log": ("lifecycle.json", lambda t: t.logs["conformance"].update(schema=LIFECYCLE_SCHEMA + ":1"), LIFECYCLE_SCHEMA + ":1"),
            "example log": ("examples/lifecycle.json", lambda t: t.logs["example"].update(schema=LIFECYCLE_SCHEMA + ":1"), LIFECYCLE_SCHEMA + ":1"),
            "schema file": ("schemas/case.schema.json", lambda t: t.extra.update({"schemas/case.schema.json": dump({"$id": CASE_SCHEMA + ":1"})}), CASE_SCHEMA + ":1"),
        }
        for name, (path, mutate, value) in mutations.items():
            with self.subTest(name):
                tree = Tree()
                # A defect of a case is not reported beside the layout.
                tree.case("test.flat.000003")["informative"]["tags"] = ["zero", "alpha"]
                mutate(tree)
                self.assertRejected(tree, "snapshot.numbered-identity", path, value, "Use a release-scoped snapshot")

    def test_old_snapshot_is_rejected_with_one_finding_for_each_value(self):
        _, report = collection_codes(numbered(Tree()))
        self.assertEqual({finding.code for finding in report.findings},
                         {"snapshot.numbered-identity", "snapshot.schema-files"})
        cases = [finding for finding in report.findings if finding.path.startswith("fixed/cases/")]
        self.assertEqual([finding.path for finding in cases], ["fixed/cases/test.flat.000001.json"] * 2)
        for finding in cases:
            self.assertIn("The same value is in 2 more files.", finding.message)

    def test_schema_files(self):
        for name in ("case", "registry", "lifecycle", "fixed"):
            with self.subTest(name, missing=True):
                tree = Tree()
                del tree.extra[f"schemas/{name}.schema.json"]
                self.assertRejected(tree, "snapshot.schema-files", f"schemas/{name}.schema.json", "does not exist")
            with self.subTest(name, other_identity=True):
                tree = Tree()
                tree.extra[f"schemas/{name}.schema.json"] = dump({"$id": SAMPLE_SCHEMA})
                self.assertRejected(tree, "snapshot.identity-mismatch", f"schemas/{name}.schema.json", SAMPLE_SCHEMA)
        for name, identity in (("fixed-1", FIXED_SCHEMA + ":1"), ("sample", SAMPLE_SCHEMA), ("old/case", CASE_SCHEMA)):
            with self.subTest(name):
                tree = Tree()
                tree.extra[f"schemas/{name}.schema.json"] = dump({"$id": identity})
                self.assertRejected(tree, "snapshot.schema-files", f"schemas/{name}.schema.json", "one payload schema")

        tree = Tree()
        tree.extra["schemas/fixed.schema.json"] = b"{"
        self.assertCodes(tree, "json.syntax")

    def test_documents_name_the_schema_of_their_kind(self):
        case = "fixed/cases/test.flat.000001.json"
        mutations = {
            "case": (case, lambda t: t.cases[case].update(schema=REGISTRY_SCHEMA)),
            "case without a value": (case, lambda t: t.cases[case].update(schema=None)),
            "registry": ("registry.json", lambda t: t.registry.update(schema=LIFECYCLE_SCHEMA)),
            "log": ("lifecycle.json", lambda t: t.logs["conformance"].update(schema=CASE_SCHEMA)),
            "payload schema": ("registry.json", lambda t: t.registry["standards"][0].update(payload_schema=CASE_SCHEMA)),
        }
        for name, (path, mutate) in mutations.items():
            with self.subTest(name):
                tree = Tree()
                mutate(tree)
                self.assertRejected(tree, "snapshot.identity-mismatch", path)

    def test_registry_rules(self):
        def duplicate_namespace(registry):
            registry["namespaces"].append(copy.deepcopy(registry["namespaces"][0]))

        def missing_parent(registry):
            registry["reasons"].append({"id": "short.value", "parent": "short", "description": "x"})

        def wrong_parent(registry):
            registry["reasons"][2]["parent"] = "truncated.header"

        def missing_ancestor(registry):
            registry["standards"][0]["rules"][0]["requests"][0]["reasons"].remove("truncated")

        def unregistered_reason(registry):
            registry["standards"][0]["rules"][0]["requests"][0]["reasons"].append("missing")

        def request_twice(registry):
            registry["standards"][0]["rules"][0]["requests"].append(registered(SEQUENCE, ["element.tag"]))

        def rule_set_twice(registry):
            registry["standards"][0]["rules"].append({"id": "flat", "requests": [registered(ENCODE, ["element.tag"])]})

        def clause_twice(registry):
            registry["standards"][0]["rules"][0]["requests"][1]["clauses"].append("element.tag")

        def other_rules(registry):
            registry["namespaces"][0]["standards"].append({"ref": FIXED, "rules": "nested"})

        def contract(registry):
            registry["standards"][0]["contract"] = "other/README.md"

        def capability(registry):
            registry["standards"][0]["rules"][0]["requests"][0]["capabilities"].append("view-last")

        def license_twice(registry):
            registry["licenses"].append({"id": "MIT"})

        mutations = {
            "duplicate namespace": (duplicate_namespace, "registry.duplicate"),
            "duplicate license": (license_twice, "registry.duplicate"),
            "missing parent": (missing_parent, "registry.reason-parent"),
            "wrong parent": (wrong_parent, "registry.reason-parent"),
            "missing ancestor": (missing_ancestor, "registry.reason"),
            "unregistered reason": (unregistered_reason, "registry.reason"),
            "request twice": (request_twice, "registry.duplicate"),
            "rule set twice": (rule_set_twice, "registry.duplicate"),
            "clause twice": (clause_twice, "registry.duplicate"),
            "rule set of a namespace": (other_rules, "registry.namespace"),
            "contract": (contract, "registry.contract"),
            "capability": (capability, "registry.capability"),
        }
        for name, (mutate, code) in mutations.items():
            with self.subTest(name):
                tree = Tree()
                mutate(tree.registry)
                self.assertCodes(tree, code)

    def test_new_format_needs_a_validating_hook(self):
        tree = Tree()
        entry = copy.deepcopy(tree.registry["standards"][0])
        entry.update(ref=SAMPLE, contract="sample/README.md", payload_schema=SAMPLE_SCHEMA)
        tree.registry["standards"].append(entry)
        tree.extra["sample/README.md"] = b"# Sample\n"
        tree.extra["schemas/sample.schema.json"] = dump({"$id": SAMPLE_SCHEMA})
        self.assertCodes(tree, "schema.unvalidated")
        self.assertCodes(tree, validated=VALIDATED_SCHEMAS | {SAMPLE_SCHEMA})

    def test_registry_and_payload_schema_have_the_same_requests(self):
        registry = parse_json((ROOT / "registry.json").read_bytes())
        self.assertLessEqual({entry["payload_schema"] for entry in registry["standards"]}, VALIDATED_SCHEMAS)
        for entry in registry["standards"]:
            name = entry["payload_schema"].rpartition(":")[2]
            with self.subTest(name):
                definitions = parse_json((ROOT / "schemas" / f"{name}.schema.json").read_bytes())["$defs"]
                accepted = [definitions[item["$ref"].rpartition("/")[2]]["const"]
                            for item in definitions["request"]["anyOf"]]
                listed = [{part: request[part] for part in ("operation", "strictness", "view")}
                          for rules in entry["rules"] for request in rules["requests"]]
                self.assertEqual(listed, accepted)

    def test_every_registered_valid_input_request_has_an_input_check(self):
        registry = parse_json((ROOT / "registry.json").read_bytes())
        encoded, read = set(), set()
        for entry in registry["standards"]:
            for rules in entry["rules"]:
                for request in rules["requests"]:
                    if request["strictness"] == "valid-input":
                        (encoded if request["operation"] == "encode" else read).add(
                            (entry["ref"], rules["id"], request["operation"], request["strictness"]))
        self.assertEqual(read, set(COMPLETE_INPUT))
        self.assertEqual(encoded, set(REPRESENTABLE_INPUT))

    def test_lookup_and_decode_have_their_own_lists(self):
        def lookup_tree():
            tree = Tree()
            tree.register(lookup("first"), lookup("last"), lookup("any"),
                          clauses=["lookup.match", "lookup.any"], reasons=["truncated", "truncated.value"])
            case = make_case("test.flat.000004", octets="0101aa0101bb")
            normative = case["normative"]
            normative["input"]["tag"] = "01"
            selected = [{"outcome": "accept", "selected": [value]} for value in ("aa", "bb")]
            normative["assertions"] = [
                {"key": "lookup-first", "request": lookup("first"), "clauses": ["lookup.match"],
                 "expect": {"result": selected[0]}},
                {"key": "lookup-any", "request": lookup("any"), "clauses": ["lookup.any"],
                 "expect": {"one_of": selected, "basis": "permitted-alternatives"}},
            ]
            tree.add(case)
            return tree, normative

        tree, _ = lookup_tree()
        self.assertCodes(tree)

        mutations = {
            "case.request": lambda n: n["assertions"][0].update(request=lookup("sequence")),
            "case.clause": lambda n: n["assertions"][0].update(clauses=["decode.reject"]),
            "case.capability": lambda n: n["assertions"][0].update(requires=["view-first"]),
            "case.redundant-assertion": lambda n: n["assertions"][1].update(request=lookup("first")),
        }
        for code, mutate in mutations.items():
            with self.subTest(code):
                tree, normative = lookup_tree()
                mutate(normative)
                self.assertCodes(tree, code)

        # A request brings its own clauses, also when another request of the
        # format registers the clause.
        tree, _ = lookup_tree()
        tree.case("test.flat.000001")["normative"]["assertions"][0]["request"] = lookup("first")
        self.assertCodes(tree, "case.clause")

    def test_encode_rejection_uses_the_reasons_of_its_request(self):
        def encode_tree():
            tree = Tree()
            tree.register(dict(ENCODE),
                          clauses=["encode.octets", "encode.reject"], reasons=["unrepresentable", "unrepresentable.tag"], serials=5)
            tree.registry["reasons"] += [
                {"id": "unrepresentable", "description": "The fields cannot hold the sequence"},
                {"id": "unrepresentable.tag", "parent": "unrepresentable", "description": "A tag does not fit"},
            ]
            results = {
                "test.flat.000004": ("01", "encode.octets", {"outcome": "accept", "octets": "0101aa"}),
                "test.flat.000005": ("0100", "encode.reject", {"outcome": "reject", "reason": "unrepresentable.tag"}),
            }
            for case_id, (tag, clause, result) in results.items():
                case = make_case(case_id)
                case["normative"].update(
                    input={"elements": [{"tag": tag, "value": "aa"}]},
                    assertions=[{"key": "encode", "request": dict(ENCODE), "clauses": [clause],
                                 "expect": {"result": result}}],
                )
                tree.add(case)
            return tree, case["normative"]["assertions"][0]

        tree, _ = encode_tree()
        self.assertCodes(tree)

        mutations = {
            "decode request": ("case.clause", lambda a: a.update(request=dict(SEQUENCE))),
            "decode clause": ("case.clause", lambda a: a.update(clauses=["decode.reject"])),
            "decode reason": ("case.reason", lambda a: a["expect"]["result"].update(reason="truncated.value")),
            "parent reason": ("case.reason", lambda a: a["expect"]["result"].update(reason="unrepresentable")),
        }
        for name, (code, mutate) in mutations.items():
            with self.subTest(name):
                tree, assertion = encode_tree()
                mutate(assertion)
                self.assertCodes(tree, code)

        tree, _ = encode_tree()
        decode = tree.case("test.flat.000001")["normative"]["assertions"][0]
        decode["expect"]["result"] = {"outcome": "reject", "reason": "unrepresentable.tag"}
        self.assertCodes(tree, "case.reason")

    def test_round_trip_directions_are_separate_requests(self):
        def round_trip_tree():
            tree = Tree()
            tree.register(dict(DECODE_ENCODE), dict(ENCODE_DECODE),
                          clauses=["decode-encode.result", "encode-decode.result"], reasons=["round-trip", "round-trip.first-step", "round-trip.second-step"], serials=5)
            tree.registry["reasons"] += [
                {"id": "round-trip", "description": "A step rejected its input"},
                {"id": "round-trip.first-step", "parent": "round-trip", "description": "The first step rejected"},
                {"id": "round-trip.second-step", "parent": "round-trip", "description": "The second step rejected"},
            ]
            subjects = {
                "test.flat.000004": (DECODE_ENCODE, {"octets": "0101aa"}),
                "test.flat.000005": (ENCODE_DECODE, {"elements": [{"tag": "01", "value": "aa"}]}),
            }
            for case_id, (request, subject) in subjects.items():
                operation = request["operation"]
                case = make_case(case_id)
                case["normative"].update(
                    input=subject,
                    assertions=[{"key": operation, "request": dict(request), "clauses": [f"{operation}.result"],
                                 "expect": {"result": {"outcome": "accept", **subject}}}],
                )
                tree.add(case)
            return tree, case["normative"]["assertions"][0]

        tree, _ = round_trip_tree()
        self.assertCodes(tree)

        mutations = {
            "decode request": ("case.clause", lambda a: a.update(request=dict(SEQUENCE))),
            "encode request": ("case.request", lambda a: a.update(request=dict(ENCODE))),
            "decode clause": ("case.clause", lambda a: a.update(clauses=["decode.accept"])),
        }
        for name, (code, mutate) in mutations.items():
            with self.subTest(name):
                tree, assertion = round_trip_tree()
                mutate(assertion)
                self.assertCodes(tree, code)

        for name, request in {"decode-encode": DECODE_ENCODE, "encode-decode": ENCODE_DECODE}.items():
            with self.subTest(f"{name} with the clauses of a decode"):
                tree, _ = round_trip_tree()
                tree.case("test.flat.000001")["normative"]["assertions"][0]["request"] = dict(request)
                self.assertCodes(tree, "case.clause")

    def valid_input_tree(self, octets="1001ab20001001cd", tag="10", views=("first", "last", "any"),
                         selected="ab", tag_field=(1, "big-endian"), length_field=(1, "big-endian")):
        """A tree with one valid-input lookup whose assertions name an occurrence."""
        tree = Tree()
        tree.register(*(lookup(view, "valid-input") for view in ("first", "last", "any")),
                      clauses=["valid-input.accept"])
        case = make_case("test.flat.000004")
        case["normative"].update(
            configuration={"tag": dict(zip(("width", "byte_order"), tag_field)),
                           "length": dict(zip(("width", "byte_order"), length_field))},
            input={"octets": octets, "tag": tag},
            assertions=[{"key": f"lookup-{view}", "request": lookup(view, "valid-input"),
                         "clauses": ["valid-input.accept"],
                         "expect": {"result": {"outcome": "accept", "selected": [selected]}}}
                        for view in views],
        )
        tree.add(case)
        return tree, case["normative"]

    def test_valid_input_lookup_is_a_separate_request(self):
        # A case can request any subset of the views.
        for views in (("first",), ("last",), ("any",), ("first", "any"), ("first", "last", "any")):
            with self.subTest(views):
                self.assertCodes(self.valid_input_tree(views=views)[0])

        mutations = {
            "strict request": ("case.request", lambda a: a.update(request=lookup("first"))),
            "decode request": ("case.clause", lambda a: a.update(request=dict(SEQUENCE))),
            "strict clause": ("case.clause", lambda a: a.update(clauses=["decode.reject"])),
            "reason": ("case.reason", lambda a: a["expect"].update(result={"outcome": "reject", "reason": "truncated.value"})),
        }
        for name, (code, mutate) in mutations.items():
            with self.subTest(name):
                tree, normative = self.valid_input_tree()
                mutate(normative["assertions"][0])
                self.assertCodes(tree, code)

        tree, _ = self.valid_input_tree()
        tree.case("test.flat.000001")["normative"]["assertions"][0]["request"] = lookup("first", "valid-input")
        self.assertCodes(tree, "case.clause")

    def test_valid_input_lookup_accepts_complete_inputs(self):
        big, little = "big-endian", "little-endian"
        inputs = {
            "empty input": ("", (1, big), (1, big)),
            "empty value at the end": ("1001ab2000", (1, big), (1, big)),
            "value that resembles an incomplete element": ("10022005", (1, big), (1, big)),
            "two-octet little-endian tag": ("341201ab", (2, little), (1, big)),
            "two-octet big-endian length": ("100001ab", (1, big), (2, big)),
            "four-octet little-endian length": ("1001000000ab", (1, big), (4, little)),
            "eight-octet fields": ("0000000000000010" + "0100000000000000" + "ab", (8, big), (8, little)),
            "value of 255 octets": ("10ff" + "ab" * 255, (1, big), (1, big)),
        }
        for name, (octets, tag_field, length_field) in inputs.items():
            with self.subTest(name):
                tree, _ = self.valid_input_tree(octets, tag_field=tag_field, length_field=length_field)
                self.assertCodes(tree)

    def test_valid_input_lookup_rejects_incomplete_inputs(self):
        # Most inputs hold a complete occurrence of the queried tag, which
        # every assertion selects, before the incomplete element.
        big, little = "big-endian", "little-endian"
        inputs = {
            "length missing after a match": ("1001ab20", "10", (1, big), (1, big), 3),
            "value missing after a match": ("1001ab2001", "10", (1, big), (1, big), 3),
            "value too short after a match": ("1001ab2002cd", "10", (1, big), (1, big), 3),
            "value too short without a match": ("1001ab2002cd", "30", (1, big), (1, big), 3),
            "repeated tag with an incomplete last occurrence": ("1001ab1002cd", "10", (1, big), (1, big), 3),
            "tag incomplete after a match": ("341201ab12", "1234", (2, little), (1, big), 4),
            "length incomplete after a match": ("100001ab2000", "10", (1, big), (2, big), 4),
            "big-endian length read as declared": ("100100ab", "10", (1, big), (2, big), 0),
            "largest length after a match": ("1001" + "00" * 7 + "ab" + "20" + "ff" * 8, "10", (1, big), (8, little), 10),
            "only an incomplete tag": ("10", "10", (2, big), (1, big), 0),
        }
        for name, (octets, tag, tag_field, length_field, offset) in inputs.items():
            for view in ("first", "last", "any"):
                with self.subTest(name, view=view):
                    tree, _ = self.valid_input_tree(octets, tag, (view,), tag_field=tag_field, length_field=length_field)
                    codes, report = collection_codes(tree)
                    self.assertEqual(codes, {"case.incomplete-input"}, "\n".join(map(str, report.findings)))
                    self.assertIn(f"at offset {offset}", report.findings[0].message)

    def test_incomplete_input_stays_valid_for_strict_requests(self):
        # A strict decode tests incomplete input as an expected rejection.
        tree, _ = self.valid_input_tree()
        self.assertEqual(tree.case("test.flat.000002")["normative"]["input"]["octets"], "0102aa")
        self.assertCodes(tree)

    def all_occurrences_tree(self, octets="1001ab1001cd1001ab", tag="10", requests=("strict", "valid-input"),
                             result=None, tag_width=1):
        """A tree with one lookup of all occurrences, by default with both strictnesses."""
        tree = Tree()
        tree.register(*(lookup("all", strictness) for strictness in ("strict", "valid-input")),
                      clauses=["lookup.all"], reasons=["truncated", "truncated.value"])
        case = make_case("test.flat.000004")
        case["normative"].update(
            configuration={"tag": {"width": tag_width, "byte_order": "big-endian"},
                           "length": {"width": 1, "byte_order": "big-endian"}},
            input={"octets": octets, "tag": tag},
            assertions=[{"key": f"lookup-all-{strictness}", "request": lookup("all", strictness),
                         "clauses": ["lookup.all"],
                         "expect": {"result": copy.deepcopy(result) or {"outcome": "accept", "selected": ["ab", "cd", "ab"]}}}
                        for strictness in requests],
        )
        tree.add(case)
        return tree, case["normative"]

    def test_all_occurrences_requests_are_independent(self):
        for requests in (("strict",), ("valid-input",), ("strict", "valid-input"), ("valid-input", "strict")):
            with self.subTest(requests):
                self.assertCodes(self.all_occurrences_tree(requests=requests)[0])

        mutations = {
            "single-value view": ("case.request", lambda a: a.update(request=lookup("first"))),
            "decode request": ("case.clause", lambda a: a.update(request=dict(SEQUENCE))),
            "clause of another request": ("case.clause", lambda a: a.update(clauses=["representation.selected"])),
            "reason that is not a leaf": ("case.reason", lambda a: a["expect"].update(result={"outcome": "reject", "reason": "truncated"})),
            "same request twice": ("case.redundant-assertion", lambda a: a.update(request=lookup("all", "valid-input"))),
        }
        for name, (code, mutate) in mutations.items():
            with self.subTest(name):
                tree, normative = self.all_occurrences_tree()
                mutate(normative["assertions"][0])
                self.assertCodes(tree, code)

        # Registering the single-value views does not register the view all.
        for strictness in ("strict", "valid-input"):
            with self.subTest("unregistered view", strictness=strictness):
                tree, normative = self.valid_input_tree()
                normative["assertions"][0]["request"] = lookup("all", strictness)
                self.assertCodes(tree, "case.request")

    def test_all_occurrences_guarantee_applies_to_the_valid_input_request(self):
        # Except in the last two inputs, a complete occurrence of the queried
        # tag comes before the incomplete element.
        inputs = {
            "value missing after two matches": ("1001ab1001cd2002ee", "10", 1, 6),
            "last occurrence incomplete": ("1001ab1001cd1002ab", "10", 1, 6),
            "length missing after a match": ("1001ab20", "10", 1, 3),
            "tag incomplete after two matches": ("123401cd123401ab12", "1234", 2, 8),
            "absent tag": ("1001ab2002cd", "30", 1, 3),
            "only an incomplete element": ("1001", "10", 1, 0),
        }
        rejected = {"outcome": "reject", "reason": "truncated.value"}
        accepted = {"outcome": "accept", "selected": ["ab", "cd"]}
        for name, (octets, tag, width, offset) in inputs.items():
            with self.subTest(name, requests="strict"):
                self.assertCodes(self.all_occurrences_tree(octets, tag, ("strict",), rejected, width)[0])
            # A strict assertion beside it, or any expectation, changes nothing.
            for requests in (("valid-input",), ("strict", "valid-input"), ("valid-input", "strict")):
                for result in (rejected, accepted):
                    with self.subTest(name, requests=requests, outcome=result["outcome"]):
                        tree, _ = self.all_occurrences_tree(octets, tag, requests, result, width)
                        codes, report = collection_codes(tree)
                        self.assertEqual(codes, {"case.incomplete-input"}, "\n".join(map(str, report.findings)))
                        self.assertEqual(len(report.findings), 1)
                        self.assertIn(f"at offset {offset}", report.findings[0].message)

    def valid_sequence_tree(self, octets="0201bb0101aa02000101aa", result=None,
                            tag_field=(1, "big-endian"), length_field=(1, "big-endian")):
        """A tree with one decode on guaranteed valid input."""
        tree = Tree()
        tree.register(dict(VALID_SEQUENCE), clauses=["valid-input.decode"])
        case = make_case("test.flat.000004")
        case["normative"].update(
            configuration={"tag": dict(zip(("width", "byte_order"), tag_field)),
                           "length": dict(zip(("width", "byte_order"), length_field))},
            input={"octets": octets},
            assertions=[{"key": "decode", "request": dict(VALID_SEQUENCE),
                         "clauses": ["valid-input.decode"],
                         "expect": {"result": copy.deepcopy(result) or {"outcome": "accept", "elements": [
                             {"tag": "02", "value": "bb"}, {"tag": "01", "value": "aa"},
                             {"tag": "02", "value": ""}, {"tag": "01", "value": "aa"}]}}}],
        )
        tree.add(case)
        return tree, case["normative"]

    def test_valid_input_and_strict_decode_are_separate_requests(self):
        self.assertCodes(self.valid_sequence_tree()[0])

        mutations = {
            "strict request": ("case.clause", lambda a: a.update(request=dict(SEQUENCE))),
            "encode request": ("case.request", lambda a: a.update(request=dict(ENCODE, strictness="valid-input"))),
            "lookup request": ("case.request", lambda a: a.update(request=lookup("all", "valid-input"))),
            "strict clause": ("case.clause", lambda a: a.update(clauses=["decode.accept"])),
            "reason": ("case.reason", lambda a: a["expect"].update(result={"outcome": "reject", "reason": "truncated.value"})),
        }
        for name, (code, mutate) in mutations.items():
            with self.subTest(name):
                tree, normative = self.valid_sequence_tree()
                mutate(normative["assertions"][0])
                self.assertCodes(tree, code)

        # The strict request alone does not register the valid-input one.
        tree = Tree()
        tree.case("test.flat.000001")["normative"]["assertions"][0]["request"] = dict(VALID_SEQUENCE)
        self.assertCodes(tree, "case.request")

    def test_valid_input_decode_needs_a_complete_sequence(self):
        big, little = "big-endian", "little-endian"
        complete = {
            "empty input": ("", (1, big), (1, big)),
            "zero tag with an empty value": ("0000", (1, big), (1, big)),
            "greatest one-octet length": ("10ff" + "5a" * 255, (1, big), (1, big)),
            "mixed byte orders": ("34120003aabbcc", (2, little), (2, big)),
            "opposite byte orders": ("12340300aabbcc", (2, big), (2, little)),
            "widest fields": ("ff" * 8 + "00" * 7 + "01" + "ab", (8, little), (8, big)),
        }
        for name, (octets, tag, length) in complete.items():
            with self.subTest(name):
                self.assertCodes(self.valid_sequence_tree(octets, None, tag, length)[0])

        # The offset is that of the incomplete element. Except in the inputs
        # with the offset 0, complete elements come before it.
        incomplete = {
            "tag incomplete": ("341201aa34", (2, little), (1, big), 4),
            "length missing": ("0101aa02", (1, big), (1, big), 3),
            "length incomplete": ("010001aa0200", (1, big), (2, big), 4),
            "value missing": ("0101aa0201", (1, big), (1, big), 3),
            "value short by one": ("0101aa0202bb", (1, big), (1, big), 3),
            "after repeated tags and an empty value": ("0201bb0101aa02000101", (1, big), (1, big), 8),
            "incomplete value that resembles an element": ("0101aa02040301cc", (1, big), (1, big), 3),
            "greatest one-octet length short by one": ("0101aa10ff" + "5a" * 254, (1, big), (1, big), 3),
            "complete only in the other length order": ("010000020001bb", (1, big), (2, little), 3),
            "greatest eight-octet length": ("01" + "00" * 8 + "02" + "ff" * 8 + "aa", (1, big), (8, little), 9),
            "only an incomplete element": ("01", (1, big), (1, big), 0),
        }
        # The expectation never matters: neither the elements before the
        # incomplete one nor a rejection makes such a case valid.
        results = {
            "accept": {"outcome": "accept", "elements": [{"tag": "01", "value": "aa"}]},
            "no elements": {"outcome": "accept", "elements": []},
        }
        for name, (octets, tag, length, offset) in incomplete.items():
            for expectation, result in results.items():
                with self.subTest(name, expectation=expectation):
                    codes, report = collection_codes(self.valid_sequence_tree(octets, result, tag, length)[0])
                    self.assertEqual(codes, {"case.incomplete-input"}, "\n".join(map(str, report.findings)))
                    self.assertEqual(len(report.findings), 1)
                    self.assertIn(f"at offset {offset}", report.findings[0].message)
            with self.subTest(name, expectation="reject"):
                rejected = {"outcome": "reject", "reason": "truncated.value"}
                self.assertCodes(self.valid_sequence_tree(octets, rejected, tag, length)[0], "case.incomplete-input", "case.reason")

    def test_strict_decode_still_permits_incomplete_input(self):
        tree = Tree()
        tree.add(make_case("test.flat.000003", octets="0101aa0202bb", reason="truncated.value"))
        self.assertCodes(tree)

    def valid_encode_tree(self, elements=(("02", "bb"), ("01", "aa"), ("02", ""), ("01", "aa")), result=None,
                          tag_field=(1, "big-endian"), length_field=(1, "big-endian")):
        """A tree with one encode on guaranteed valid input."""
        tree = Tree()
        tree.register(dict(VALID_ENCODE), clauses=["valid-input.encode"])
        case = make_case("test.flat.000004")
        case["normative"].update(
            configuration={"tag": dict(zip(("width", "byte_order"), tag_field)),
                           "length": dict(zip(("width", "byte_order"), length_field))},
            input={"elements": [{"tag": tag, "value": value} for tag, value in elements]},
            assertions=[{"key": "encode", "request": dict(VALID_ENCODE),
                         "clauses": ["valid-input.encode"],
                         "expect": {"result": copy.deepcopy(result) or {
                             "outcome": "accept", "octets": "0201bb0101aa02000101aa"}}}],
        )
        tree.add(case)
        return tree, case["normative"]

    def test_valid_input_encode_is_a_separate_request(self):
        self.assertCodes(self.valid_encode_tree()[0])

        mutations = {
            "strict request": ("case.request", lambda a: a.update(request=dict(ENCODE))),
            "decode request": ("case.request", lambda a: a.update(request=dict(VALID_SEQUENCE))),
            "round-trip request": ("case.request", lambda a: a.update(request=dict(ENCODE_DECODE))),
            "strict clause": ("case.clause", lambda a: a.update(clauses=["encode.accept"])),
            "reason": ("case.reason", lambda a: a["expect"].update(result={"outcome": "reject", "reason": "unrepresentable.tag"})),
        }
        for name, (code, mutate) in mutations.items():
            with self.subTest(name):
                tree, normative = self.valid_encode_tree()
                mutate(normative["assertions"][0])
                self.assertCodes(tree, code)

        # The valid-input decode does not register it.
        tree, normative = self.valid_sequence_tree()
        normative["assertions"][0]["request"] = dict(VALID_ENCODE)
        self.assertCodes(tree, "case.request")

    def test_valid_input_encode_needs_representable_elements(self):
        big, little = "big-endian", "little-endian"
        fits = ("01", "aa")
        representable = {
            "empty sequence": ((), (1, big), (1, big)),
            "zero tag with an empty value": ((("00", ""),), (1, big), (1, big)),
            "greatest one-octet tag": ((("ff", ""), fits), (1, big), (1, big)),
            "greatest one-octet length": ((("10", "5a" * 255), fits), (1, big), (1, big)),
            "both greatest": ((fits, ("ff", "5a" * 255)), (1, big), (1, big)),
            "length 256 in two octets": ((("10", "5a" * 256),), (1, big), (2, little)),
            "greatest two-octet length": ((("10", "5a" * 65535),), (1, big), (2, big)),
            "length 65536 in three octets": ((("10", "5a" * 65536),), (1, big), (3, little)),
            "mixed byte orders": ((("1234", "aabbcc"),), (2, little), (2, big)),
            "greatest eight-octet tag": ((("ff" * 8, "ab"), ("00" * 8, "")), (8, little), (8, big)),
        }
        for name, (elements, tag, length) in representable.items():
            with self.subTest(name):
                self.assertCodes(self.valid_encode_tree(elements, None, tag, length)[0])

        unrepresentable = {
            "tag 256": ((("0100", "aa"),), (1, big), (1, big), "tag", 0),
            "tag after elements that fit": ((fits, ("02", ""), ("0100", "bb")), (1, big), (1, big), "tag", 2),
            "tag before elements that fit": ((("0100", "bb"), fits), (1, big), (1, big), "tag", 0),
            "tag 2^16 in little-endian order": ((("010000", ""),), (2, little), (1, big), "tag", 0),
            "tag 2^64": ((("ff" * 8, ""), ("01" + "00" * 8, "")), (8, big), (1, big), "tag", 1),
            "length 256": ((("10", "5a" * 256),), (1, big), (1, big), "length", 0),
            "length after elements that fit": ((fits, fits, ("10", "5a" * 256)), (1, big), (1, big), "length", 2),
            "length with a wide tag": ((("00000010", "5a" * 256),), (4, little), (1, big), "length", 0),
            "length 65536": ((fits, ("10", "5a" * 65536)), (1, big), (2, little), "length", 1),
            "tag and length": ((("0100", "5a" * 256),), (1, big), (1, big), "tag", 0),
        }
        # The expectation never matters: neither octets that a truncating
        # encoder could write nor a rejection makes such a case valid.
        accepted = {"outcome": "accept", "octets": "0001aa"}
        rejected = {"outcome": "reject", "reason": "unrepresentable.tag"}
        for name, (elements, tag, length, field, index) in unrepresentable.items():
            with self.subTest(name, expectation="accept"):
                codes, report = collection_codes(self.valid_encode_tree(elements, accepted, tag, length)[0])
                self.assertEqual(codes, {"case.unrepresentable-input"}, "\n".join(map(str, report.findings)))
                self.assertEqual(len(report.findings), 1)
                self.assertIn(f"the {field} of the element at index {index} ", report.findings[0].message)
            with self.subTest(name, expectation="reject"):
                self.assertCodes(self.valid_encode_tree(elements, rejected, tag, length)[0], "case.unrepresentable-input", "case.reason")

    def test_strict_encode_still_permits_unrepresentable_input(self):
        # The same input with the strict request, which expects its rejection.
        tree, normative = self.valid_encode_tree((("01", "aa"), ("0100", "bb")))
        tree.registry["reasons"] += [
            {"id": "unrepresentable", "description": "The fields cannot hold the sequence"},
            {"id": "unrepresentable.tag", "parent": "unrepresentable", "description": "The field cannot hold a tag"},
        ]
        tree.register(ENCODE, clauses=["encode.reject"], reasons=["unrepresentable", "unrepresentable.tag"])
        normative["assertions"][0].update(request=dict(ENCODE), clauses=["encode.reject"],
                                          expect={"result": {"outcome": "reject", "reason": "unrepresentable.tag"}})
        self.assertCodes(tree)

        # A valid-input request beside it guarantees that the elements fit.
        valid = copy.deepcopy(normative["assertions"][0])
        valid.update(key="encode-valid-input", request=dict(VALID_ENCODE), clauses=["valid-input.encode"],
                     expect={"result": {"outcome": "accept", "octets": ""}})
        normative["assertions"].append(valid)
        self.assertCodes(tree, "case.unrepresentable-input")

    def test_unreadable_valid_input_is_reported(self):
        mutations = {
            "odd length": lambda n: n["input"].update(octets="1001a"),
            "no octets": lambda n: n["input"].pop("octets"),
            "width zero": lambda n: n["configuration"].update(tag={"width": 0, "byte_order": "big-endian"}),
            "byte order": lambda n: n["configuration"]["length"].update(byte_order="native"),
        }
        for name, mutate in mutations.items():
            with self.subTest(name):
                tree, normative = self.valid_input_tree()
                mutate(normative)
                self.assertCodes(tree, "structure")

        mutations = {
            "odd tag length": lambda n: n["input"]["elements"][0].update(tag="1"),
            "odd value length": lambda n: n["input"]["elements"][0].update(value="b"),
            "no elements": lambda n: n["input"].pop("elements"),
            "no value": lambda n: n["input"]["elements"][0].pop("value"),
            "width nine": lambda n: n["configuration"]["length"].update(width=9),
        }
        for name, mutate in mutations.items():
            with self.subTest(name, request="encode"):
                tree, normative = self.valid_encode_tree()
                mutate(normative)
                self.assertCodes(tree, "structure")

    def test_case_files_are_directly_in_the_cases_directory(self):
        # The schema hooks select only files directly in a cases directory,
        # so any other file there would escape schema validation.
        for path, case_id in (("fixed/cases/nested/test.flat.000004.json", "test.flat.000004"),
                              ("examples/cases/nested/example.case.000002.json", "example.case.000002"),
                              ("fixed/cases/test.flat.000004.JSON", "test.flat.000004"),
                              ("fixed/cases/test.flat.000004", "test.flat.000004")):
            with self.subTest(path):
                tree = Tree()
                tree.namespace("test.flat")["highest_serial"] = 4
                tree.namespace("example.case")["highest_serial"] = 2
                tree.raw[path] = dump(make_case(case_id))
                tree.licenses[path] = "MIT"
                tree.cases[path] = make_case(case_id)
                self.assertCodes(tree, "case.path")

    def test_fixtures_never_name_conformance_cases(self):
        tree = Tree()
        tree.extra["tests/valid/case/fixture.json"] = dump({"id": "example.case.900001"})
        self.assertCodes(tree)
        tree.extra["tests/valid/case/fixture.json"] = dump({"id": "test.flat.000001"})
        self.assertCodes(tree, "fixture.conformance-reference")

    def test_example_log_never_names_conformance_cases(self):
        tree = Tree()
        tree.append(make_event("deprecate", "test.flat.000001", tree.digest("test.flat.000001"),
                               "retired"), collection="example")
        self.assertCodes(tree, "lifecycle.case")

        tree = Tree()
        tree.append(make_event("deprecate", "example.case.000001", tree.digest("example.case.000001"),
                               "superseded", replacement="test.flat.000001"), collection="example")
        self.assertCodes(tree, "lifecycle.replacement")


class LifecycleTests(unittest.TestCase):
    """Lifecycle logs and their projection."""

    def codes(self, tree):
        found, report = collection_codes(tree)
        return found, "\n".join(map(str, report.findings))

    def test_all_transitions(self):
        tree = Tree()
        one, two, three = (tree.digest(f"test.flat.00000{n}") for n in (1, 2, 3))
        tree.append(make_event("deprecate", "test.flat.000001", one, "superseded", replacement="test.flat.000003"))
        tree.append(make_event("reinstate", "test.flat.000001", one, "reconsidered"))
        tree.append(make_event("deprecate", "test.flat.000001", one, "duplicate", replacement="test.flat.000003"))
        tree.append(make_event("invalidate", "test.flat.000001", one, "incorrect"))
        tree.append(make_event("deprecate", "test.flat.000002", two, "retired"))
        tree.append(make_event("invalidate", "test.flat.000002", two, "superseded", replacement="test.flat.000003"))
        tree.case("test.flat.000003")["normative"]["assertions"][0]["clauses"] = ["element.tag"]
        revised = tree.digest("test.flat.000003")
        tree.append(make_event("revise", "test.flat.000003", three, "correction", revised_digest=revised))
        found, message = self.codes(tree)
        self.assertEqual(found, set(), message)

        report = integrity.Report()
        corpus = integrity.Corpus(tree.snapshot(), report)
        projections = integrity.project(tree.logs["conformance"]["events"], corpus.by_id("conformance"),
                                        "lifecycle.json", report)
        self.assertEqual(projections["test.flat.000001"].state, "invalid")
        self.assertIsNone(projections["test.flat.000001"].replacement)
        self.assertEqual(projections["test.flat.000002"].replacement, "test.flat.000003")
        self.assertEqual(projections["test.flat.000003"].state, "active")
        self.assertEqual(projections["test.flat.000003"].revisions, [(three, "correction")])

    def test_forbidden_transitions(self):
        def reinstate_active(tree, d):
            tree.append(make_event("reinstate", "test.flat.000001", d, "reconsidered"))

        def deprecate_twice(tree, d):
            tree.append(make_event("deprecate", "test.flat.000001", d, "retired"))
            tree.append(make_event("deprecate", "test.flat.000001", d, "retired"))

        def reinstate_invalid(tree, d):
            tree.append(make_event("invalidate", "test.flat.000001", d, "incorrect"))
            tree.append(make_event("reinstate", "test.flat.000001", d, "reconsidered"))

        def revise_invalid(tree, d):
            tree.append(make_event("invalidate", "test.flat.000001", d, "unjustified"))
            tree.append(make_event("revise", "test.flat.000001", d, "correction", revised_digest="sha256:" + "0" * 64))

        def invalidate_invalid(tree, d):
            tree.append(make_event("invalidate", "test.flat.000001", d, "incorrect"))
            tree.append(make_event("invalidate", "test.flat.000001", d, "incorrect"))

        for mutate in (reinstate_active, deprecate_twice, reinstate_invalid, revise_invalid, invalidate_invalid):
            with self.subTest(mutate.__name__):
                tree = Tree()
                mutate(tree, tree.digest("test.flat.000001"))
                found, message = self.codes(tree)
                self.assertIn("lifecycle.transition", found, message)

    def test_digest_binding(self):
        tree = Tree()
        tree.append(make_event("deprecate", "test.flat.000001", "sha256:" + "1" * 64, "retired"))
        found, message = self.codes(tree)
        self.assertIn("lifecycle.digest", found, message)

        tree = Tree()
        digest = tree.digest("test.flat.000001")
        tree.append(make_event("deprecate", "test.flat.000001", digest, "retired"))
        tree.append(make_event("reinstate", "test.flat.000001", "sha256:" + "1" * 64, "reconsidered"))
        found, message = self.codes(tree)
        self.assertIn("lifecycle.digest", found, message)

        tree = Tree()
        tree.case("test.flat.000001")["normative"]["input"]["octets"] = "0101ab"
        tree.case("test.flat.000001")["normative"]["assertions"][0]["expect"]["result"]["elements"][0]["value"] = "ab"
        digest = definition_digest(make_case("test.flat.000001"))
        tree.append(make_event("deprecate", "test.flat.000001", digest, "retired"))
        found, message = self.codes(tree)
        self.assertIn("lifecycle.digest", found, message)

        tree = Tree()
        digest = tree.digest("test.flat.000001")
        tree.append(make_event("revise", "test.flat.000001", digest, "correction", revised_digest=digest))
        found, message = self.codes(tree)
        self.assertIn("lifecycle.digest", found, message)

    def test_sequence_and_members(self):
        tree = Tree()
        tree.append(make_event("deprecate", "test.flat.000001", tree.digest("test.flat.000001"), "retired"))
        tree.logs["conformance"]["events"][0]["seq"] = 2
        found, message = self.codes(tree)
        self.assertIn("lifecycle.seq", found, message)

        tree = Tree()
        event = tree.append(make_event("deprecate", "test.flat.000001", tree.digest("test.flat.000001"), "retired"))
        event["seq"] = event.pop("seq")
        found, message = self.codes(tree)
        self.assertIn("lifecycle.member-order", found, message)

        tree = Tree()
        tree.logs["conformance"]["collection"] = "example"
        found, message = self.codes(tree)
        self.assertIn("lifecycle.collection", found, message)

        tree = Tree()
        tree.append(make_event("deprecate", "test.flat.000009", "sha256:" + "1" * 64, "retired"))
        found, message = self.codes(tree)
        self.assertIn("lifecycle.case", found, message)

    def test_event_review_independence(self):
        tree = Tree()
        tree.append(make_event("deprecate", "test.flat.000001", tree.digest("test.flat.000001"), "retired",
                               review={"status": "peer-reviewed", "reviewers": ["Example-Author"],
                                       "date": "2026-12-13"}))
        found, message = self.codes(tree)
        self.assertIn("lifecycle.review", found, message)

        tree = Tree()
        tree.append(make_event("deprecate", "test.flat.000001", tree.digest("test.flat.000001"), "retired",
                               review={"status": "self-reviewed", "reviewers": ["example-reviewer"],
                                       "date": "2026-12-13"}))
        found, message = self.codes(tree)
        self.assertIn("lifecycle.review", found, message)

        tree = Tree()
        tree.append(make_event("deprecate", "test.flat.000001", tree.digest("test.flat.000001"), "retired",
                               review=SELF_REVIEW))
        found, message = self.codes(tree)
        self.assertEqual(found, set(), message)

    def test_replacements(self):
        tree = Tree()
        one = tree.digest("test.flat.000001")
        tree.append(make_event("deprecate", "test.flat.000001", one, "superseded", replacement="test.flat.000001"))
        found, message = self.codes(tree)
        self.assertIn("lifecycle.replacement", found, message)

        tree = Tree()
        tree.append(make_event("deprecate", "test.flat.000001", tree.digest("test.flat.000001"), "superseded",
                               replacement="test.flat.000009"))
        found, message = self.codes(tree)
        self.assertIn("lifecycle.replacement", found, message)

    def test_replacement_cycles(self):
        # A cycle needs a replacement that is not active, so the log rules
        # reject the event that would close it.
        tree = Tree()
        one, three = tree.digest("test.flat.000001"), tree.digest("test.flat.000003")
        tree.append(make_event("deprecate", "test.flat.000001", one, "superseded", replacement="test.flat.000003"))
        tree.append(make_event("deprecate", "test.flat.000003", three, "superseded", replacement="test.flat.000001"))
        found, message = self.codes(tree)
        self.assertIn("lifecycle.replacement", found, message)
        self.assertIn("lifecycle.cycle", found, message)

        projections = {
            "a": integrity.Projection(replacement="b"),
            "b": integrity.Projection(replacement="c"),
            "c": integrity.Projection(replacement="a"),
            "d": integrity.Projection(replacement="b"),
        }
        self.assertEqual(integrity.replacement_cycle(projections, "a"), ["a", "b", "c", "a"])
        self.assertIsNone(integrity.replacement_cycle(projections, "d"))

    def test_phase_boundary(self):
        tree = Tree()
        one = tree.digest("test.flat.000001")
        tree.append(make_event("deprecate", "test.flat.000001", one, "retired"))
        tree.logs["conformance"]["stable"] = {"release": "1.0.0", "after_seq": 1}
        tree.logs["conformance"]["events"] = tree.logs["conformance"].pop("events")
        found, message = self.codes(tree)
        self.assertEqual(found, set(), message)

        tree.logs["conformance"]["stable"]["after_seq"] = 2
        found, message = self.codes(tree)
        self.assertIn("lifecycle.stable", found, message)

        tree = Tree()
        tree.logs["conformance"]["stable"] = {"release": "1.0.0", "after_seq": 0}
        tree.logs["conformance"]["events"] = tree.logs["conformance"].pop("events")
        before = tree.digest("test.flat.000003")
        tree.case("test.flat.000003")["normative"]["assertions"][0]["clauses"] = ["element.tag"]
        tree.append(make_event("revise", "test.flat.000003", before, "correction",
                               revised_digest=tree.digest("test.flat.000003")))
        found, message = self.codes(tree)
        self.assertIn("lifecycle.stable", found, message)

    def test_removed_keys_order(self):
        tree = Tree()
        before = tree.digest("test.flat.000001")
        assertions = tree.case("test.flat.000001")["normative"]["assertions"]
        assertions[0]["key"] = "decode-all"
        tree.append(make_event("revise", "test.flat.000001", before, "correction",
                               revised_digest=tree.digest("test.flat.000001"),
                               removed_keys=["first", "decode"]))
        found, message = self.codes(tree)
        self.assertIn("order.ascending", found, message)


def stabilize(tree, release="1.0.0"):
    log = tree.logs["conformance"]
    events = log.pop("events")
    log["stable"] = {"release": release, "after_seq": len(events)}
    log["events"] = events


class HistoryTests(unittest.TestCase):
    """The history rules between a trusted base and a proposed revision."""

    def assertHistory(self, base, head, *codes, **options):
        found, message = history_codes(base, head, **options)
        for code in codes:
            self.assertIn(code, found, message)
        if not codes:
            self.assertEqual(found, set(), message)

    def test_unchanged(self):
        self.assertHistory(Tree(), Tree())

    def test_permitted_informative_and_layout_edits(self):
        base = Tree()
        head = base.copy()
        informative = head.case("test.flat.000001")["informative"]
        informative["title"] = "A clarified title"
        informative["description"] = "A new description."
        informative["tags"] = informative.pop("tags")
        informative["oracle"] = informative.pop("oracle")
        informative["provenance"] = informative.pop("provenance")
        path = head.path("test.flat.000002")
        head.raw[path] = json.dumps(head.case("test.flat.000002"), separators=(",", ":")).encode()
        self.assertHistory(base, head)

    def test_deletion(self):
        base = Tree()
        head = base.copy()
        del head.cases[head.path("test.flat.000002")]
        self.assertHistory(base, head, "history.deleted")

    def test_moved_case_is_not_deletion_but_must_match_its_domain(self):
        base = Tree()
        head = base.copy()
        head.add(head.cases.pop(head.path("test.flat.000002")), domain="other")
        found, message = history_codes(base, head)
        self.assertNotIn("history.deleted", found, message)
        self.assertIn("case.path", found, message)

    def test_silent_normative_edit(self):
        base = Tree()
        head = base.copy()
        head.case("test.flat.000001")["normative"]["assertions"][0]["clauses"].append("decode.reject")
        self.assertHistory(base, head, "history.unrecorded-revision")

    def test_id_reuse_for_another_subject(self):
        base = Tree()
        head = base.copy()
        path = head.path("test.flat.000001")
        head.cases[path] = make_case("test.flat.000001", octets="0300", reason="truncated.value")
        self.assertHistory(base, head, "history.unrecorded-revision")

    def test_correction_before_the_phase_boundary(self):
        base = Tree()
        head = base.copy()
        before = head.digest("test.flat.000001")
        head.case("test.flat.000001")["normative"]["assertions"][0]["clauses"] = ["element.value"]
        head.append(make_event("revise", "test.flat.000001", before, "correction",
                               revised_digest=head.digest("test.flat.000001")))
        self.assertHistory(base, head)

    def test_correction_that_removes_an_assertion(self):
        base = Tree()
        assertions = base.case("test.flat.000001")["normative"]["assertions"]
        assertions.append(first_view(assertions[0]))
        head = base.copy()
        before = head.digest("test.flat.000001")
        head.case("test.flat.000001")["normative"]["assertions"].pop()
        revised = head.digest("test.flat.000001")
        correct = head.copy()
        correct.append(make_event("revise", "test.flat.000001", before, "correction",
                                  revised_digest=revised, removed_keys=["decode-first"]))
        self.assertHistory(base, correct)
        unlisted = head.copy()
        unlisted.append(make_event("revise", "test.flat.000001", before, "correction", revised_digest=revised))
        self.assertHistory(base, unlisted, "history.removed-keys")
        wrong = head.copy()
        wrong.append(make_event("revise", "test.flat.000001", before, "correction",
                                revised_digest=revised, removed_keys=["decode"]))
        self.assertHistory(base, wrong, "history.removed-keys")

    def test_first_event_binds_to_the_base_definition(self):
        base = Tree()
        head = base.copy()
        head.case("test.flat.000001")["normative"]["assertions"][0]["clauses"] = ["element.value"]
        head.append(make_event("revise", "test.flat.000001", "sha256:" + "1" * 64, "correction",
                               revised_digest=head.digest("test.flat.000001")))
        self.assertHistory(base, head, "history.digest")

    def test_revision_without_a_definition_change(self):
        base = Tree()
        digest = base.digest("test.flat.000001")

        fabricated = base.copy()
        fabricated.append(make_event("revise", "test.flat.000001", "sha256:" + "1" * 64, "migration",
                                     revised_digest=digest))
        self.assertHistory(base, fabricated, "history.digest", "history.revision")

        round_trip = base.copy()
        round_trip.append(make_event("revise", "test.flat.000001", digest, "correction",
                                     revised_digest="sha256:" + "1" * 64))
        round_trip.append(make_event("revise", "test.flat.000001", "sha256:" + "1" * 64, "correction",
                                     revised_digest=digest))
        self.assertHistory(base, round_trip, "history.revision")

    def test_new_case_has_no_earlier_definition(self):
        base = Tree()
        head = base.copy()
        head.add(make_case("test.flat.000004"))
        head.namespace("test.flat")["highest_serial"] = 4
        digest = head.digest("test.flat.000004")

        fabricated = head.copy()
        fabricated.append(make_event("revise", "test.flat.000004", "sha256:" + "1" * 64, "correction",
                                     revised_digest=digest))
        self.assertHistory(base, fabricated, "history.digest", "history.revision")

        deprecated = head.copy()
        deprecated.append(make_event("deprecate", "test.flat.000004", digest, "retired"))
        self.assertHistory(base, deprecated)

    def test_correction_after_the_phase_boundary(self):
        base = Tree()
        stabilize(base)
        head = base.copy()
        before = head.digest("test.flat.000001")
        head.case("test.flat.000001")["normative"]["assertions"][0]["clauses"] = ["element.value"]
        head.append(make_event("revise", "test.flat.000001", before, "correction",
                               revised_digest=head.digest("test.flat.000001")))
        self.assertHistory(base, head, "lifecycle.stable")

    def migrated(self, base, case_id="test.flat.000001", schema="fixed"):
        """Another representation of the configuration of a case, recorded as a migration."""
        head = base.copy()
        before = head.digest(case_id)
        for name in ("tag", "length"):
            field = head.case(case_id)["normative"]["configuration"][name]
            field["octets"] = field.pop("width")
        if schema:
            path = f"schemas/{schema}.schema.json"
            head.extra[path] = dump({**json.loads(head.extra[path]), "title": "Another layout"})
        head.append(make_event("revise", case_id, before, "migration", revised_digest=head.digest(case_id)))
        return head

    def rebind(self, head, case_id="test.flat.000001"):
        """Bind the last event to a definition that a test changed after it."""
        head.logs["conformance"]["events"][-1]["revised_digest"] = head.digest(case_id)

    def test_migration(self):
        for schema in ("fixed", "case"):
            for stable in (False, True):
                with self.subTest(schema, stable=stable):
                    base = Tree()
                    if stable:
                        stabilize(base)
                    self.assertHistory(base, self.migrated(base, schema=schema))

    def test_migration_needs_a_changed_schema(self):
        base = Tree()
        self.assertHistory(base, self.migrated(base, schema=None), "history.migration")
        self.assertHistory(base, self.migrated(base, schema="registry"), "history.migration")

        # Another layout of the schema file is no change.
        head = self.migrated(base, schema=None)
        head.extra["schemas/fixed.schema.json"] = json.dumps({"$id": FIXED_SCHEMA}, separators=(",", ":")).encode()
        self.assertHistory(base, head, "history.migration")

    def test_migration_keeps_the_meaning_that_can_be_compared(self):
        base = Tree()
        assertions = base.case("test.flat.000001")["normative"]["assertions"]
        assertions.append(first_view(assertions[0]))

        mutations = {
            "clause": lambda a: a[0].update(clauses=["element.value"]),
            "clause order": lambda a: a[0]["clauses"].reverse(),
            "request": lambda a: a[0].update(request=dict(FIRST)),
            "capability": lambda a: a[1].pop("requires"),
            "key": lambda a: a[0].update(key="decode-all"),
            "assertion order": lambda a: a.reverse(),
            "removed assertion": lambda a: a.pop(),
        }
        for name, mutate in mutations.items():
            with self.subTest(name):
                head = self.migrated(base)
                mutate(head.case("test.flat.000001")["normative"]["assertions"])
                self.rebind(head)
                self.assertHistory(base, head, "history.migration")

    def test_log_tampering(self):
        base = Tree()
        one = base.digest("test.flat.000001")
        base.append(make_event("deprecate", "test.flat.000001", one, "retired"))
        base.append(make_event("reinstate", "test.flat.000001", one, "reconsidered"))

        edited = base.copy()
        edited.logs["conformance"]["events"][0]["detail"] = "A rewritten detail."
        self.assertHistory(base, edited, "history.log")

        removed = base.copy()
        removed.logs["conformance"]["events"] = []
        self.assertHistory(base, removed, "history.log")

        reordered = base.copy()
        events = reordered.logs["conformance"]["events"]
        events.reverse()
        for seq, event in enumerate(events, 1):
            event["seq"] = seq
        self.assertHistory(base, reordered, "history.log")

        appended = base.copy()
        appended.append(make_event("deprecate", "test.flat.000001", one, "retired"))
        self.assertHistory(base, appended)

    def test_adding_the_phase_boundary(self):
        base = Tree()
        base.append(make_event("deprecate", "test.flat.000001", base.digest("test.flat.000001"), "retired"))

        head = base.copy()
        stabilize(head)
        self.assertHistory(base, head)
        self.assertHistory(base, head, "history.stable", tags=("v1.0.0",))

        wrong = base.copy()
        stabilize(wrong)
        wrong.logs["conformance"]["stable"]["after_seq"] = 0
        self.assertHistory(base, wrong, "history.stable")

        with_event = base.copy()
        with_event.append(make_event("reinstate", "test.flat.000001", base.digest("test.flat.000001"),
                                     "reconsidered"))
        stabilize(with_event)
        with_event.logs["conformance"]["stable"]["after_seq"] = 1
        self.assertHistory(base, with_event, "history.stable")

    def test_phase_boundary_keeps_earlier_corrections(self):
        # The correction is the last 0.x event, so it is at after_seq itself.
        base = Tree()
        base.append(make_event("deprecate", "test.flat.000002", base.digest("test.flat.000002"), "retired"))
        before = base.digest("test.flat.000001")
        base.case("test.flat.000001")["normative"]["assertions"][0]["clauses"] = ["element.value"]
        base.append(make_event("revise", "test.flat.000001", before, "correction",
                               revised_digest=base.digest("test.flat.000001")))
        self.assertEqual(collection_codes(base)[0], set())

        stable = base.copy()
        stabilize(stable)
        self.assertHistory(base, stable)

        later = stable.copy()
        later.append(make_event("reinstate", "test.flat.000002", later.digest("test.flat.000002"),
                                "reconsidered"))
        later.append(make_event("invalidate", "test.flat.000003", later.digest("test.flat.000003"),
                                "superseded", replacement="test.flat.000001"))
        self.assertHistory(stable, later)

    def test_informative_edits_after_the_phase_boundary(self):
        base = Tree()
        base.append(make_event("deprecate", "test.flat.000002", base.digest("test.flat.000002"), "retired"))
        stabilize(base)
        head = base.copy()
        for case_id in ("test.flat.000001", "test.flat.000002"):
            informative = head.case(case_id)["informative"]
            informative["title"] = "A clarified title"
            informative["oracle"]["rationale"] = "A clarified rationale."
        self.assertHistory(base, head)

    def test_stable_never_changes(self):
        base = Tree()
        stabilize(base)
        changed = base.copy()
        changed.logs["conformance"]["stable"]["release"] = "2.0.0"
        self.assertHistory(base, changed, "history.stable")
        removed = base.copy()
        del removed.logs["conformance"]["stable"]
        self.assertHistory(base, removed, "history.stable")

    def test_allocation(self):
        base = Tree()
        head = base.copy()
        head.add(make_case("test.flat.000004"))
        head.add(make_case("test.flat.000005"))
        head.namespace("test.flat")["highest_serial"] = 5
        self.assertHistory(base, head)

        skipped = base.copy()
        skipped.add(make_case("test.flat.000005"))
        skipped.namespace("test.flat")["highest_serial"] = 5
        self.assertHistory(base, skipped, "history.allocation")

        not_raised = base.copy()
        not_raised.add(make_case("test.flat.000004"))
        self.assertHistory(base, not_raised, "history.allocation", "case.serial")

        # Serial 4 was allocated before, so a new case never takes it.
        gap = Tree()
        gap.namespace("test.flat")["highest_serial"] = 4
        reused = gap.copy()
        reused.add(make_case("test.flat.000004"))
        reused.namespace("test.flat")["highest_serial"] = 5
        self.assertHistory(gap, reused, "history.allocation")

        raised_without_cases = base.copy()
        raised_without_cases.namespace("test.flat")["highest_serial"] = 4
        self.assertHistory(base, raised_without_cases, "history.allocation")

        lowered = base.copy()
        lowered.namespace("test.flat")["highest_serial"] = 2
        self.assertHistory(base, lowered, "history.allocation", "case.serial")

    def test_examples_can_be_rewritten(self):
        base = Tree()
        head = base.copy()
        del head.cases[head.path("example.case.000001")]
        head.namespace("example.case")["highest_serial"] = 1
        self.assertHistory(base, head)

    def test_closed_namespace(self):
        base = Tree()
        base.namespace("test.flat")["status"] = "closed"

        reopened = base.copy()
        reopened.namespace("test.flat")["status"] = "open"
        self.assertHistory(base, reopened, "history.namespace-closed")

        allocated = base.copy()
        allocated.add(make_case("test.flat.000004"))
        allocated.namespace("test.flat")["highest_serial"] = 4
        self.assertHistory(base, allocated, "history.namespace-closed")

        closing = Tree()
        closed = closing.copy()
        closed.namespace("test.flat")["status"] = "closed"
        self.assertHistory(closing, closed)

    def test_registry_permanence(self):
        def change_clauses(registry):
            registry["standards"][0]["rules"][0]["requests"][0]["clauses"].append("element.layout")

        def change_reasons(registry):
            registry["standards"][0]["rules"][0]["requests"][1]["reasons"].pop()

        def remove_request(registry):
            registry["standards"][0]["rules"][0]["requests"].pop()

        def rename_rules(registry):
            registry["standards"][0]["rules"][0]["id"] = "nested"

        def move_contract(registry):
            registry["standards"][0]["contract"] = "fixed/OTHER.md"

        def remove_namespace(registry):
            del registry["namespaces"][1]

        def repurpose_namespace(registry):
            registry["namespaces"][0]["purpose"] = "Something else"

        def move_namespace(registry):
            registry["namespaces"][0]["collection"] = "example"

        def shrink_standards(registry):
            registry["namespaces"][0]["standards"] = []

        def remove_reason(registry):
            registry["reasons"].pop()

        def reparent_reason(registry):
            registry["reasons"][2]["parent"] = "truncated.header"

        def remove_license(registry):
            registry["licenses"].pop()

        def remove_capability(registry):
            registry["capabilities"].clear()

        mutations = {
            change_clauses: "history.registry-changed",
            change_reasons: "history.registry-changed",
            remove_request: "history.registry-removed",
            rename_rules: "history.registry-removed",
            move_contract: "history.registry-changed",
            remove_namespace: "history.registry-removed",
            repurpose_namespace: "history.registry-changed",
            move_namespace: "history.registry-changed",
            shrink_standards: "history.registry-changed",
            remove_reason: "history.registry-removed",
            reparent_reason: "history.registry-changed",
            remove_license: "history.registry-removed",
            remove_capability: "history.registry-removed",
        }
        for mutate, code in mutations.items():
            with self.subTest(mutate.__name__):
                base = Tree()
                head = base.copy()
                mutate(head.registry)
                found, message = history_codes(base, head)
                self.assertIn(code, found, message)

    def test_removed_format(self):
        base = Tree()
        head = base.copy()
        head.registry["standards"].clear()
        self.assertHistory(base, head, "snapshot.schema-files")
        del head.extra["schemas/fixed.schema.json"]
        self.assertHistory(base, head, "history.registry-removed")

    def test_registry_clarifications_and_additions(self):
        base = Tree()
        head = base.copy()
        head.registry["standards"][0]["title"] = "Fixed TLV sequences"
        head.registry["reasons"][0]["description"] = "The input ends early"
        head.registry["licenses"].append({"id": "BSD-2-Clause"})
        # A new request, also before the others, and a new rule set.
        head.requests.insert(0, registered(ENCODE, ["element.tag"]))
        head.registry["standards"][0]["rules"].append(
            {"id": "nested", "requests": [registered(SEQUENCE, ["element.tag"])]})
        head.registry["namespaces"].append({
            "id": "test.nested", "collection": "conformance", "purpose": "More synthetic cases",
            "standards": [{"ref": FIXED, "rules": "nested"}], "highest_serial": 0, "status": "open"})
        self.assertHistory(base, head)

    def test_invalid_cases_change_only_by_migration(self):
        base = Tree()
        base.append(make_event("invalidate", "test.flat.000001", base.digest("test.flat.000001"), "incorrect"))
        head = base.copy()
        head.case("test.flat.000001")["informative"]["title"] = "Renamed"
        self.assertHistory(base, head, "history.invalid-changed")

        head = self.migrated(base)
        self.assertHistory(base, head)
        corpus = integrity.Corpus(head.snapshot(), integrity.Report())
        projections = integrity.project(head.logs["conformance"]["events"], corpus.by_id("conformance"),
                                        "lifecycle.json", integrity.Report())
        self.assertEqual(projections["test.flat.000001"].state, "invalid")

        head.case("test.flat.000001")["informative"]["title"] = "Renamed"
        self.assertHistory(base, head, "history.invalid-changed")

        head = self.migrated(base, schema=None)
        self.assertHistory(base, head, "history.migration")

        head = self.migrated(base)
        head.logs["conformance"]["events"][-1]["reason"] = "correction"
        self.assertHistory(base, head, "history.invalid-changed", "lifecycle.transition")

    def test_compatible_schema_changes(self):
        # A schema file can change without a revision of any case, because no
        # definition digest depends on it.
        base = Tree()
        head = base.copy()
        head.extra["schemas/case.schema.json"] = dump(
            {"$id": CASE_SCHEMA, "description": "A clarified description."})
        head.extra["schemas/fixed.schema.json"] = json.dumps(
            {"$id": FIXED_SCHEMA}, separators=(",", ":")).encode()
        self.assertHistory(base, head)
        for case_id in ("test.flat.000001", "test.flat.000002", "test.flat.000003"):
            self.assertEqual(head.digest(case_id), base.digest(case_id))

    def test_schema_changes_keep_the_data_guarantees(self):
        base = Tree()
        base.append(make_event("deprecate", "test.flat.000003", base.digest("test.flat.000003"), "retired"))
        schema_edit = base.copy()
        schema_edit.extra["schemas/case.schema.json"] = dump({"$id": CASE_SCHEMA, "title": "Edited"})

        subject = schema_edit.copy()
        subject.case("test.flat.000001")["normative"]["input"]["octets"] = "0101ab"
        self.assertHistory(base, subject, "history.unrecorded-revision")

        deleted = schema_edit.copy()
        del deleted.cases[deleted.path("test.flat.000002")]
        self.assertHistory(base, deleted, "history.deleted")

        repurposed = schema_edit.copy()
        repurposed.namespace("test.flat")["purpose"] = "Another purpose"
        repurposed.requests[0]["reasons"].remove("truncated.header")
        self.assertHistory(base, repurposed, "history.registry-changed")

        tampered = schema_edit.copy()
        tampered.logs["conformance"]["events"][0]["detail"] = "A rewritten detail."
        self.assertHistory(base, tampered, "history.log")

        removed = schema_edit.copy()
        del removed.extra["schemas/fixed.schema.json"]
        self.assertHistory(base, removed, "snapshot.schema-files")

    def test_unreadable_base_fails_closed(self):
        base = Tree()
        base.raw["lifecycle.json"] = b"{"
        self.assertHistory(base, Tree(), "history.base")
        base = Tree()
        base.raw["registry.json"] = None
        self.assertHistory(base, Tree(), "history.base")


def numbered(tree):
    """The same collection in the numbered layout, with one edition for each list of clauses."""
    old = tree.copy()
    editions, numbers = [], {}
    for request in tree.requests:
        lists = {name: request[name] for name in ("clauses", "reasons", "capabilities")}
        edition = next((item for item in editions if all(item[name] == lists[name] for name in lists)), None)
        if edition is None:
            number = len(editions) + 1
            edition = {"ref": f"{FIXED}:{number}", "title": f"Fixed TLV, edition {number}",
                       "contract": "fixed/README.md", "payload_schema": f"{FIXED_SCHEMA}:{number}",
                       "rules": ["flat"], "requests": [], **copy.deepcopy(lists)}
            editions.append(edition)
        asked = {name: request[name] for name in ("operation", "strictness", "view")}
        edition["requests"].append(asked)
        numbers[integrity.request_key(asked)] = edition["ref"]
    old.registry.update(schema=REGISTRY_SCHEMA + ":1", standards=editions)
    for namespace in old.registry["namespaces"]:
        namespace["standards"] = [{"ref": edition["ref"], "rules": "flat"} for edition in editions]
    for log in old.logs.values():
        log["schema"] = LIFECYCLE_SCHEMA + ":1"
    for case in old.cases.values():
        case["schema"] = CASE_SCHEMA + ":1"
        request = case["normative"]["assertions"][0]["request"]
        case["normative"]["standard"]["ref"] = numbers[integrity.request_key(request)]
    for name in ("case", "registry", "lifecycle", "fixed"):
        del old.extra[f"schemas/{name}.schema.json"]
    for name in ("case", "registry", "lifecycle", *(f"fixed:{number + 1}" for number in range(len(editions)))):
        identity = f"urn:opentlv:corpus:schema:{name}" + ("" if ":" in name else ":1")
        path = "-".join(identity.split(":")[4:])
        old.extra[f"schemas/{path}.schema.json"] = dump({"$id": identity})
    return old


class TransitionTests(unittest.TestCase):
    """The single change from the numbered layout to the release-scoped contract."""

    PARENT = "0123456789abcdef0123456789abcdef01234567"

    def setUp(self):
        patcher = unittest.mock.patch.object(integrity, "TRANSITION_PARENT", self.PARENT)
        patcher.start()
        self.addCleanup(patcher.stop)

    def trees(self):
        """The parent and the transition, with two editions and earlier events in both logs."""
        head = Tree()
        head.register(lookup("first"), clauses=["lookup.first"], reasons=["truncated", "truncated.value"])
        case = make_case("test.flat.000004")
        case["normative"]["input"]["tag"] = "01"
        case["normative"]["assertions"] = [{
            "key": "lookup-first", "request": lookup("first"), "clauses": ["lookup.first"],
            "expect": {"result": {"outcome": "accept", "selected": ["aa"]}}}]
        head.add(case)
        base = numbered(head)
        base.append(make_event("deprecate", "test.flat.000002", base.digest("test.flat.000002"), "retired"))
        base.append(make_event("invalidate", "test.flat.000003", base.digest("test.flat.000003"), "incorrect"))
        base.append(make_event("deprecate", "example.case.000001", base.digest("example.case.000001"),
                               "retired"), collection="example")
        for collection in head.logs:
            head.logs[collection]["events"] = copy.deepcopy(base.logs[collection]["events"])
        for path in sorted(head.cases):
            case_id = head.cases[path]["id"]
            event = make_event("revise", case_id, base.digest(case_id), "migration",
                               revised_digest=head.digest(case_id))
            event["detail"] = ("Representation-only transition to the release-scoped contract "
                               f"from parent {self.PARENT}.")
            head.append(event, "example" if case_id.startswith("example.") else "conformance")
        return base, head

    def codes(self, base, head, label=PARENT):
        collection, _ = check_snapshot(head.snapshot("head"))
        history = check_history(base.snapshot(label), head.snapshot("head"))
        findings = collection.findings + history.findings
        return {finding.code for finding in findings}, "\n".join(map(str, findings))

    def test_transition(self):
        base, head = self.trees()
        self.assertEqual([entry["ref"] for entry in base.registry["standards"]], [FIXED + ":1", FIXED + ":2"])
        found, message = self.codes(base, head)
        self.assertEqual(found, set(), message)

        # The title and the order of the requests are not compared.
        head.registry["standards"][0]["title"] = "Another title"
        head.requests.reverse()
        found, message = self.codes(base, head)
        self.assertEqual(found, set(), message)

        corpus = integrity.Corpus(head.snapshot(), integrity.Report())
        projections = integrity.project(head.logs["conformance"]["events"], corpus.by_id("conformance"),
                                        "lifecycle.json", integrity.Report())
        self.assertEqual([projections[f"test.flat.00000{serial}"].state for serial in range(1, 5)],
                         ["active", "deprecated", "invalid", "active"])

    def test_only_the_named_parent_is_read(self):
        base, head = self.trees()
        for label in ("base", "f" * 40):
            with self.subTest(label):
                found, message = self.codes(base, head, label)
                self.assertEqual(found, {"history.base"}, message)

        # A release-scoped base is never compared as a transition.
        found, message = self.codes(head, head)
        self.assertEqual(found, set(), message)

    def test_old_or_mixed_head_is_rejected(self):
        base, head = self.trees()
        found, message = self.codes(base, base)
        self.assertEqual(found, {"snapshot.numbered-identity", "snapshot.schema-files"}, message)

        mixed = head.copy()
        path = mixed.path("test.flat.000002")
        mixed.cases[path] = copy.deepcopy(base.cases[path])
        found, message = self.codes(base, mixed)
        self.assertEqual(found, {"snapshot.numbered-identity"}, message)

    def test_unrelated_changes_fail(self):
        def case(tree, serial=1):
            return tree.case(f"test.flat.00000{serial}")

        def rebound(tree, case_id="test.flat.000001"):
            """Record the changed definition, so that only the transition rule finds the change."""
            next(event for event in tree.logs["conformance"]["events"]
                 if event["event"] == "revise" and event["case"] == case_id)["revised_digest"] = tree.digest(case_id)

        def expectation(tree):
            case(tree)["normative"]["assertions"][0]["expect"]["result"]["elements"] = []
            rebound(tree)

        def subject(tree):
            case(tree)["normative"]["input"]["octets"] = "0101bb"
            rebound(tree)

        def clauses(tree):
            case(tree)["normative"]["assertions"][0]["clauses"].pop()
            rebound(tree)

        def informative(tree):
            case(tree)["informative"]["title"] = "Another title"

        def example(tree):
            tree.case("example.case.000001")["informative"]["title"] = "Another title"

        def new_case(tree):
            tree.add(make_case("test.flat.000005"))
            tree.namespace("test.flat")["highest_serial"] = 5

        def deleted_case(tree):
            del tree.cases[tree.path("test.flat.000004")]
            tree.logs["conformance"]["events"].pop()

        def request_lists(tree):
            tree.requests[0]["clauses"].append("lookup.first")

        def new_request(tree):
            tree.requests.append(registered(ENCODE, ["element.tag"]))

        def serial(tree):
            tree.namespace("test.flat")["highest_serial"] = 9

        def purpose(tree):
            tree.namespace("example.case")["purpose"] = "Something else"

        def license_added(tree):
            tree.registry["licenses"].append({"id": "BSD-2-Clause"})

        mutations = {
            expectation: "transition.case", subject: "transition.case", clauses: "transition.case",
            informative: "transition.case", example: "transition.case", new_case: "transition.case",
            deleted_case: "transition.case", request_lists: "transition.registry",
            new_request: "transition.registry", serial: "transition.registry",
            purpose: "transition.registry", license_added: "transition.registry",
        }
        for mutate, code in mutations.items():
            with self.subTest(mutate.__name__):
                base, head = self.trees()
                mutate(head)
                found, message = self.codes(base, head)
                self.assertIn(code, found, message)

    def test_events_are_the_complete_mapping(self):
        def renumber(events):
            for seq, event in enumerate(events, 1):
                event["seq"] = seq

        def missing(events):
            events.pop()

        def reordered(events):
            events[-1], events[-2] = events[-2], events[-1]

        def correction(events):
            events[-1]["reason"] = "correction"

        def other_parent(events):
            events[-1]["detail"] = events[-1]["detail"].replace("0123", "3210")

        def old_digest(events):
            events[-1]["digest"] = "sha256:" + "1" * 64

        def rewritten(events):
            events[0]["detail"] = "A rewritten detail."

        def another_event(events):
            events.append(make_event("deprecate", "test.flat.000001", events[2]["revised_digest"], "retired"))

        for mutate in (missing, reordered, correction, other_parent, old_digest, rewritten, another_event):
            with self.subTest(mutate.__name__):
                base, head = self.trees()
                events = head.logs["conformance"]["events"]
                mutate(events)
                renumber(events)
                found, message = self.codes(base, head)
                self.assertIn("transition.log", found, message)

        with self.subTest("example log"):
            base, head = self.trees()
            head.logs["example"]["events"].pop()
            found, message = self.codes(base, head)
            self.assertIn("transition.log", found, message)

        with self.subTest("phase boundary"):
            base, head = self.trees()
            stabilize(head)
            found, message = self.codes(base, head)
            self.assertIn("transition.log", found, message)


class GitTests(unittest.TestCase):
    """The command line, reading revisions from a temporary Git repository."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        # An isolated Git configuration, independent of the contributor's.
        environment = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        environment.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                           GIT_AUTHOR_NAME="Test", GIT_AUTHOR_EMAIL="test@example.invalid",
                           GIT_COMMITTER_NAME="Test", GIT_COMMITTER_EMAIL="test@example.invalid")
        self.environment = environment
        patcher = unittest.mock.patch.dict(os.environ, environment, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.git("init", "--quiet", "--initial-branch=main")

    def git(self, *args):
        return subprocess.run(("git", *args), cwd=self.root, check=True, capture_output=True,
                              env=self.environment).stdout.decode().strip()

    def write(self, tree):
        for path, data in tree.files().items():
            target = self.root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)

    def commit(self, tree, message="Commit"):
        self.write(tree)
        self.git("add", "--all")
        self.git("commit", "--quiet", "--allow-empty", "-m", message)
        return self.git("rev-parse", "HEAD")

    def run_main(self, *args):
        with unittest.mock.patch("sys.stdout"), unittest.mock.patch("sys.stderr"):
            return integrity.main(["--root", str(self.root), *args])

    def test_check_and_history(self):
        base = Tree()
        first = self.commit(base)
        self.assertEqual(self.run_main("check"), 0)
        self.assertEqual(self.run_main("history", "--base", "HEAD"), 0)

        head = base.copy()
        head.case("test.flat.000001")["normative"]["input"]["octets"] = "0101ab"
        self.write(head)
        # Only the history check sees an edit that no event records.
        self.assertEqual(self.run_main("check"), 0)
        self.assertEqual(self.run_main("history", "--base", "HEAD"), 1)

        second = self.commit(head)
        self.assertEqual(self.run_main("history", "--base", first, "--head", second), 1)
        self.assertEqual(self.run_main("history", "--base", second, "--head", second), 0)

    def test_numbered_layout_fails_as_base_and_as_head(self):
        first = self.commit(numbered(Tree()))
        self.assertEqual(self.run_main("check"), 1)
        self.assertEqual(self.run_main("history", "--base", first), 1)

    def test_revision_snapshot_matches_worktree(self):
        tree = Tree()
        commit = self.commit(tree)
        from_git = Snapshot.from_revision(self.root, commit)
        from_worktree = Snapshot.from_worktree(self.root)
        self.assertEqual(from_git.files, from_worktree.files)
        self.assertEqual(from_git.paths, from_worktree.paths)
        self.assertEqual(from_git.label, commit)

    def test_unresolvable_base_fails(self):
        self.commit(Tree())
        for base in ("missing-branch", "0" * 40, "--all", ""):
            with self.subTest(base=base):
                self.assertEqual(self.run_main("history", f"--base={base}"), 2)

    def test_release_tags(self):
        first = self.commit(Tree())
        self.git("tag", "v0.9.0")
        self.git("tag", "v1.0.0-rc.1")
        self.assertEqual(integrity.release_tags(self.root, first), [])
        self.git("tag", "1.2.3")
        self.assertEqual(integrity.release_tags(self.root, first), ["1.2.3"])

    def test_digest_command(self):
        path = self.root / "case.json"
        path.write_bytes(dump(COMPLETE_CASE))
        with unittest.mock.patch("builtins.print") as printed:
            self.assertEqual(integrity.main(["digest", str(path)]), 0)
        self.assertIn(COMPLETE_DIGEST, printed.call_args.args[0])
        path.write_bytes(b'{"a": 1.5}')
        with unittest.mock.patch("builtins.print"):
            self.assertEqual(integrity.main(["digest", str(path)]), 1)



if __name__ == "__main__":
    unittest.main()
