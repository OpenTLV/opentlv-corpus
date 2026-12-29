# SPDX-FileCopyrightText: 2026 Marek Cingel
# SPDX-License-Identifier: MIT

"""Test the comparison of expected results in scripts/consistency.py.

The octets, elements, and selected values below were written by hand from the
Fixed TLV and BER-TLV contracts. No test computes an expected result with the script, and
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
STANDARD = "urn:opentlv:corpus:standard:fixed"
BER = "urn:opentlv:corpus:standard:ber"
VIEWS = ("first", "last", "any", "all")
BER_LOOKUP_VIEWS = ("first", "all")

BIG = {"tag": {"width": 1, "byte_order": "big-endian"},
       "length": {"width": 1, "byte_order": "big-endian"}}
LITTLE_TAG = {"tag": {"width": 2, "byte_order": "little-endian"},
              "length": {"width": 1, "byte_order": "big-endian"}}
LITTLE_LENGTH = {"tag": {"width": 1, "byte_order": "big-endian"},
                 "length": {"width": 2, "byte_order": "little-endian"}}
# The same field as in BIG, written differently.
OTHER_SPELLING = {"tag": {"width": 1, "byte_order": "big-endian"},
                  "length": {"width": 1, "byte_order": "little-endian"}}


# The tag and the length have different byte orders.
MIXED = {"tag": {"width": 2, "byte_order": "big-endian"},
         "length": {"width": 2, "byte_order": "little-endian"}}


def sequence(*elements):
    return [{"tag": tag, "value": value} for tag, value in elements]


def accept(*elements):
    return {"outcome": "accept", "elements": sequence(*elements)}


def encoded(octets):
    return {"outcome": "accept", "octets": octets}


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
            "standard": {"ref": STANDARD, "rules": "flat"},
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


def decode(serial, octets, result, configuration=BIG, strictness="strict"):
    return case(serial, ("decode", strictness, "sequence"), configuration,
                {"octets": octets}, result, key="decode")


def encode(serial, elements, result, configuration=BIG, strictness="strict"):
    return case(serial, ("encode", strictness, "sequence"), configuration,
                {"elements": sequence(*elements)}, result, key="encode")


def decode_encode(serial, octets, end, configuration=BIG):
    return case(serial, ("decode-encode", "strict", "sequence"), configuration,
                {"octets": octets}, encoded(end), key="decode-encode")


def encode_decode(serial, elements, end, configuration=BIG):
    return case(serial, ("encode-decode", "strict", "sequence"), configuration,
                {"elements": sequence(*elements)}, accept(*end), key="encode-decode")


def lookup(serial, view, octets, tag, *results, configuration=BIG, strictness="strict"):
    return case(serial, ("lookup", strictness, view), configuration,
                {"octets": octets, "tag": tag}, *results, key=f"lookup-{view}")


def ber(serial, view, octets, result, operation="decode"):
    """A BER case whose input is octets or, for an encode or encode-decode, elements."""
    members = {"octets" if isinstance(octets, str) else "elements": copy.deepcopy(octets)}
    document = case(serial, (operation, "strict", view), {}, members, result)
    document["normative"]["standard"] = {"ref": BER, "rules": "framing"}
    return document


def ber_lookup(serial, view, octets, identifier, result):
    document = ber(serial, view, octets, result, "lookup")
    document["normative"]["input"]["identifier"] = identifier
    return document


def primitive(identifier, contents=""):
    return {"identifier": identifier, "length_form": "definite", "contents": contents}


def flat(identifier, contents, form="definite"):
    """A constructed element of a flat sequence."""
    return {"identifier": identifier, "length_form": form, "contents": contents}


def nested(identifier, *elements, form="definite"):
    """A constructed element of a tree."""
    return {"identifier": identifier, "length_form": form, "elements": list(elements)}


def accept_ber(*elements):
    return {"outcome": "accept", "elements": list(elements)}


def expecting(document, *results):
    """The same case with other expected results, and no other change."""
    altered = copy.deepcopy(document)
    altered["normative"]["assertions"][0]["expect"] = (
        {"result": results[0]} if len(results) == 1
        else {"one_of": list(results), "basis": "permitted-alternatives"})
    return altered


def renumbered(document, serial):
    return {**document, "id": f"test.flat.{serial:06}"}


def compare(*documents):
    checks, unclassified, _ = consistency.read_checks(documents)
    return consistency.compare_checks(checks, unclassified)


def relation(comparison, name):
    return next(item for item in comparison.outcomes if item.name == name)


def outcome(comparison, view):
    return relation(comparison, f"decode-lookup.strict.{view}")


def compared(comparison):
    """The number of pairs of each relation that has any."""
    return {item.name: item.pairs for item in comparison.outcomes if item.pairs}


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


# Configuration, octets, and the elements that they encode.
SEQUENCES = {
    "empty sequence": (BIG, "", ()),
    "empty value": (BIG, "10002001ab", (("10", ""), ("20", "ab"))),
    "repeated and unsorted tags": (
        BIG, "2001ab1001cd2001ab", (("20", "ab"), ("10", "cd"), ("20", "ab"))),
    "little-endian tag": (LITTLE_TAG, "341201ab", (("1234", "ab"),)),
    "little-endian length": (LITTLE_LENGTH, "100200abcd", (("10", "abcd"),)),
    "mixed byte orders": (MIXED, "12340100ab", (("1234", "ab"),)),
}
PAIR = (("10", "ab"), ("10", "cd"))
SWAPPED = (("3412", "ab"),)
CORRECT = (("1234", "ab"),)

# The relation, its two checks, and the expected findings. The first check of
# each pair is the first side. One of the two is wrong.
WRONG_SEQUENCES = {
    "strictness, dropped duplicate": (
        "strictness.decode.sequence",
        decode(1, "1001ab1001ab", accept(("10", "ab"), ("10", "ab"))),
        decode(2, "1001ab1001ab", accept(("10", "ab")), strictness="valid-input"),
        [("count", "elements[1]")]),
    "strictness, extra element": (
        "strictness.decode.sequence", decode(1, "1001ab", accept(("10", "ab"))),
        decode(2, "1001ab", accept(("10", "ab"), ("10", "")), strictness="valid-input"),
        [("count", "elements[1]")]),
    "strictness, decoded byte order": (
        "strictness.decode.sequence", decode(1, "341201ab", accept(*CORRECT), LITTLE_TAG),
        decode(2, "341201ab", accept(*SWAPPED), LITTLE_TAG, "valid-input"),
        [("tag", "elements[0].tag")]),
    "strictness, decoded value": (
        "strictness.decode.sequence", decode(1, "1001ab1001cd", accept(*PAIR)),
        decode(2, "1001ab1001cd", accept(("10", "ab"), ("10", "ce")), strictness="valid-input"),
        [("value", "elements[1].value")]),
    "strictness, no elements": (
        "strictness.decode.sequence", decode(1, "1001ab", accept()),
        decode(2, "1001ab", accept(("10", "ab")), strictness="valid-input"),
        [("count", "elements[0]")]),
    "strictness, rejected valid octets": (
        "strictness.decode.sequence", decode(1, "1001ab", reject("truncated.value")),
        decode(2, "1001ab", accept(("10", "ab")), strictness="valid-input"),
        [("outcome", "outcome")]),
    "strictness, encoded byte order": (
        "strictness.encode.sequence", encode(1, CORRECT, encoded("12340100ab"), MIXED),
        encode(2, CORRECT, encoded("12340001ab"), MIXED, "valid-input"),
        [("octets", "octets[2]")]),
    "strictness, missing octets": (
        "strictness.encode.sequence", encode(1, PAIR, encoded("1001ab1001cd")),
        encode(2, PAIR, encoded("1001ab"), strictness="valid-input"), [("octets", "octets[3]")]),
    "strictness, rejected representable elements": (
        "strictness.encode.sequence", encode(1, PAIR, reject("unrepresentable.length")),
        encode(2, PAIR, encoded("1001ab1001cd"), strictness="valid-input"),
        [("outcome", "outcome")]),
    "inverse, decoded byte order": (
        "inverse.strict", decode(1, "341201ab", accept(*SWAPPED), LITTLE_TAG),
        encode(2, CORRECT, encoded("341201ab"), LITTLE_TAG), [("tag", "elements[0].tag")]),
    "inverse, encoded byte order": (
        "inverse.strict", decode(1, "341201ab", accept(*CORRECT), LITTLE_TAG),
        encode(2, CORRECT, encoded("123401ab"), LITTLE_TAG), [("octets", "octets[0]")]),
    "inverse, decoded value": (
        "inverse.strict", decode(1, "1001ab1001cd", accept(("10", "ab"), ("10", "ab"))),
        encode(2, PAIR, encoded("1001ab1001cd")), [("value", "elements[1].value")]),
    "inverse, dropped duplicate": (
        "inverse.strict", decode(1, "1001ab1001cd", accept(("10", "ab"))),
        encode(2, PAIR, encoded("1001ab1001cd")), [("count", "elements[1]")]),
    "inverse, extra octets": (
        "inverse.strict", decode(1, "1001ab", accept(("10", "ab"))),
        encode(2, (("10", "ab"),), encoded("1001ab00")), [("octets", "octets[3]")]),
    "inverse, rejected octets of an encode": (
        "inverse.strict", decode(1, "1001ab", reject("truncated.value")),
        encode(2, (("10", "ab"),), encoded("1001ab")), [("outcome", "outcome")]),
    "inverse, rejected elements of a decode": (
        "inverse.strict", decode(1, "1001ab", accept(("10", "ab"))),
        encode(2, (("10", "ab"),), reject("unrepresentable.tag")), [("outcome", "outcome")]),
    "inverse of valid input, decoded length": (
        "inverse.valid-input",
        decode(1, "100100ab", accept(("10", "ab00")), LITTLE_LENGTH, "valid-input"),
        encode(2, (("10", "ab"),), encoded("100100ab"), LITTLE_LENGTH, "valid-input"),
        [("value", "elements[0].value")]),
    "inverse of valid input, encoded length": (
        "inverse.valid-input",
        decode(1, "100100ab", accept(("10", "ab")), LITTLE_LENGTH, "valid-input"),
        encode(2, (("10", "ab"),), encoded("100001ab"), LITTLE_LENGTH, "valid-input"),
        [("octets", "octets[1]")]),
    "decode and encode, lost element": (
        "round-trip.decode-encode.decode", decode(1, "1001ab1001cd", accept(*PAIR)),
        decode_encode(2, "1001ab1001cd", "1001ab"), [("octets", "octets[3]")]),
    "decode and encode, rejected start": (
        "round-trip.decode-encode.decode", decode(1, "1001ab", reject("truncated.value")),
        decode_encode(2, "1001ab", "1001ab"), [("outcome", "outcome")]),
    "decode and encode, byte order of the end": (
        "round-trip.decode-encode.encode", encode(1, CORRECT, encoded("341201ab"), LITTLE_TAG),
        decode_encode(2, "341201ab", "123401ab", LITTLE_TAG), [("octets", "octets[0]")]),
    "encode and decode, lost element": (
        "round-trip.encode-decode.encode", encode(1, PAIR, encoded("1001ab1001cd")),
        encode_decode(2, PAIR, (("10", "cd"),)), [("count", "elements[0]")]),
    "encode and decode, rejected start": (
        "round-trip.encode-decode.encode", encode(1, PAIR, reject("unrepresentable.tag")),
        encode_decode(2, PAIR, PAIR), [("outcome", "outcome")]),
    "encode and decode, byte order of the end": (
        "round-trip.encode-decode.decode", decode(1, "341201ab", accept(*CORRECT), LITTLE_TAG),
        encode_decode(2, CORRECT, SWAPPED, LITTLE_TAG), [("tag", "elements[0].tag")]),
}


# A collection in which every relation has a pair and all pairs agree. The
# little-endian tag 1234 occurs three times, the last time with the first
# value. The octet 34 is half of a tag.
OCTETS = "341201ab341201cd341201ab"
ELEMENTS = (("1234", "ab"), ("1234", "cd"), ("1234", "ab"))
HALF_TAG = reject("truncated.header.tag")
BOTH = (selected("ab"), selected("cd"))
SELECTIONS = {"first": (selected("ab"),), "last": (selected("ab"),), "any": BOTH,
              "all": (selected("ab", "cd", "ab"),)}
# An indefinite element with a definite child, and an empty primitive one.
BER_OCTETS = "3080a1030401aa00000500"
BER_TREE = accept_ber(nested("30", nested("a1", primitive("04", "aa")), form="indefinite"),
                      primitive("05"))
BER_FLAT = accept_ber(flat("30", "a1030401aa", "indefinite"), primitive("05"))
COLLECTION = (
    decode(1, OCTETS, accept(*ELEMENTS), LITTLE_TAG),
    decode(2, OCTETS, accept(*ELEMENTS), LITTLE_TAG, "valid-input"),
    encode(3, ELEMENTS, encoded(OCTETS), LITTLE_TAG),
    encode(4, ELEMENTS, encoded(OCTETS), LITTLE_TAG, "valid-input"),
    *(lookup(serial, view, OCTETS, "1234", *SELECTIONS[view], configuration=LITTLE_TAG)
      for serial, view in enumerate(VIEWS, 5)),
    *(lookup(serial, view, OCTETS, "1234", *SELECTIONS[view], configuration=LITTLE_TAG,
             strictness="valid-input")
      for serial, view in enumerate(VIEWS, 9)),
    decode_encode(13, OCTETS, OCTETS, LITTLE_TAG),
    encode_decode(14, ELEMENTS, ELEMENTS, LITTLE_TAG),
    decode(15, "34", HALF_TAG, LITTLE_TAG),
    decode(16, "34", HALF_TAG, LITTLE_TAG),
    *(lookup(serial, view, "34", "1234", HALF_TAG, configuration=LITTLE_TAG)
      for serial, view in enumerate(VIEWS, 17)),
    ber(21, "sequence", BER_OCTETS, BER_FLAT),
    ber(22, "tree", BER_OCTETS, BER_TREE),
    ber(23, "tree", BER_OCTETS, BER_TREE),
    # The child exceeds its definite parent, which only the tree view examines.
    ber(24, "sequence", "30030402aa", accept_ber(flat("30", "0402aa"))),
    ber(25, "tree", "30030402aa", reject("nesting")),
    ber(26, "sequence", "04", reject("truncated.header.length")),
    ber(27, "tree", "04", reject("truncated.header.length")),
    # All lengths of BER_OCTETS are the shortest ones, so every writing request returns them.
    ber(28, "sequence", BER_FLAT["elements"], encoded(BER_OCTETS), "encode"),
    ber(29, "tree", BER_TREE["elements"], encoded(BER_OCTETS), "encode"),
    ber(30, "sequence", BER_OCTETS, encoded(BER_OCTETS), "decode-encode"),
    ber(31, "tree", BER_OCTETS, encoded(BER_OCTETS), "decode-encode"),
    ber(32, "sequence", BER_FLAT["elements"], BER_FLAT, "encode-decode"),
    ber(33, "tree", BER_TREE["elements"], BER_TREE, "encode-decode"),
    *(ber_lookup(serial, view, BER_OCTETS, "30", selected(BER_TREE["elements"][0]))
      for serial, view in enumerate(BER_LOOKUP_VIEWS, 34)),
    # The identifier of a child, which is no outermost element.
    *(ber_lookup(serial, view, BER_OCTETS, "a1", selected())
      for serial, view in enumerate(BER_LOOKUP_VIEWS, 36)),
    *(ber_lookup(serial, view, "30030402aa", "05", reject("nesting"))
      for serial, view in enumerate(BER_LOOKUP_VIEWS, 38)),
)
COLLECTION_PAIRS = {
    # One accepted pair, and one with each of the two rejecting decodes.
    **{f"decode-lookup.strict.{view}": 3 for view in VIEWS},
    **{f"decode-lookup.valid-input.{view}": 1 for view in VIEWS},
    "strictness.decode.sequence": 1, "strictness.encode.sequence": 1,
    **{f"strictness.lookup.{view}": 1 for view in VIEWS},
    "inverse.strict": 1, "inverse.valid-input": 1,
    "round-trip.decode-encode.decode": 1, "round-trip.decode-encode.encode": 1,
    "round-trip.encode-decode.encode": 1, "round-trip.encode-decode.decode": 1,
    # One pair with each of the two equal trees, one rejected tree, and one rejection.
    "view.decode.strict": 4,
    # The two equal trees are the two decodes of each relation with a tree decode.
    "inverse.ber.sequence": 1, "inverse.ber.tree": 2,
    "round-trip.ber.decode-encode.decode.sequence": 2,
    "round-trip.ber.decode-encode.decode.tree": 2,
    "round-trip.ber.decode-encode.encode.sequence": 1,
    "round-trip.ber.decode-encode.encode.tree": 1,
    "round-trip.ber.encode-decode.encode.sequence": 1,
    "round-trip.ber.encode-decode.encode.tree": 1,
    "round-trip.ber.encode-decode.decode.sequence": 1,
    "round-trip.ber.encode-decode.decode.tree": 2,
    "view.decode-encode.strict": 1,
    # Two identifiers with each of the two equal trees, and one rejected tree.
    "decode-lookup.ber.first": 5, "decode-lookup.ber.all": 5,
    "repeated-subject": 2,
}

# One altered expectation of the collection: the serial of its case, the wrong
# results, and every contradiction in the order of the report. Each one names
# the relation, the serials of both checks, the code, and the location.
ALTERED = {
    "strict decode, dropped duplicate": (1, [accept(*ELEMENTS[:2])], [
        ("decode-lookup.strict.last", 1, 6, "value", "selected[0]"),
        ("decode-lookup.strict.all", 1, 8, "count", "selected[2]"),
        ("strictness.decode.sequence", 1, 2, "count", "elements[2]"),
        ("inverse.strict", 1, 3, "count", "elements[2]")]),
    "strict decode, byte order": (
        1, [accept(("3412", "ab"), ("3412", "cd"), ("3412", "ab"))], [
            ("decode-lookup.strict.first", 1, 5, "presence", "selected"),
            ("decode-lookup.strict.last", 1, 6, "presence", "selected"),
            ("decode-lookup.strict.any", 1, 7, "presence", "selected"),
            ("decode-lookup.strict.all", 1, 8, "presence", "selected"),
            ("strictness.decode.sequence", 1, 2, "tag", "elements[0].tag"),
            ("inverse.strict", 1, 3, "tag", "elements[0].tag")]),
    "strict decode, rejected valid input": (1, [reject("truncated.value")], [
        ("decode-lookup.strict.first", 1, 5, "outcome", "outcome"),
        ("decode-lookup.strict.last", 1, 6, "outcome", "outcome"),
        ("decode-lookup.strict.any", 1, 7, "outcome", "outcome"),
        ("decode-lookup.strict.all", 1, 8, "outcome", "outcome"),
        ("strictness.decode.sequence", 1, 2, "outcome", "outcome"),
        ("inverse.strict", 1, 3, "outcome", "outcome"),
        ("round-trip.decode-encode.decode", 1, 13, "outcome", "outcome")]),
    "strict decode, wrong reason": (16, [reject("truncated.header.length")], [
        ("decode-lookup.strict.first", 16, 17, "reason", "reason"),
        ("decode-lookup.strict.last", 16, 18, "reason", "reason"),
        ("decode-lookup.strict.any", 16, 19, "reason", "reason"),
        ("decode-lookup.strict.all", 16, 20, "reason", "reason"),
        ("repeated-subject", 15, 16, "reason", "reason")]),
    "valid-input decode, last value": (2, [accept(*ELEMENTS[:2], ("1234", "ee"))], [
        ("decode-lookup.valid-input.last", 2, 10, "value", "selected[0]"),
        ("decode-lookup.valid-input.any", 2, 11, "alternative-missing", "alternatives[2]"),
        ("decode-lookup.valid-input.all", 2, 12, "value", "selected[2]"),
        ("strictness.decode.sequence", 1, 2, "value", "elements[2].value"),
        ("inverse.valid-input", 2, 4, "value", "elements[2].value")]),
    "strict encode, byte order": (3, [encoded("123401ab123401cd123401ab")], [
        ("strictness.encode.sequence", 3, 4, "octets", "octets[0]"),
        ("inverse.strict", 1, 3, "octets", "octets[0]")]),
    "strict encode, rejected representable elements": (3, [reject("unrepresentable.length")], [
        ("strictness.encode.sequence", 3, 4, "outcome", "outcome"),
        ("inverse.strict", 1, 3, "outcome", "outcome"),
        ("round-trip.encode-decode.encode", 3, 14, "outcome", "outcome")]),
    "valid-input encode, lost element": (4, [encoded("341201ab341201cd")], [
        ("strictness.encode.sequence", 3, 4, "octets", "octets[8]"),
        ("inverse.valid-input", 2, 4, "octets", "octets[8]")]),
    "strict first, later occurrence": (5, [selected("cd")], [
        ("decode-lookup.strict.first", 1, 5, "value", "selected[0]"),
        ("strictness.lookup.first", 5, 9, "value", "selected[0]")]),
    "strict last, absent": (6, [selected()], [
        ("decode-lookup.strict.last", 1, 6, "presence", "selected"),
        ("strictness.lookup.last", 6, 10, "presence", "selected")]),
    "strict any, missing alternative": (7, [selected("ab")], [
        ("decode-lookup.strict.any", 1, 7, "alternative-missing", "alternatives[1]"),
        ("strictness.lookup.any", 7, 11, "alternative-extra", "alternatives[1]")]),
    "strict all, dropped occurrence": (8, [selected("ab", "ab")], [
        ("decode-lookup.strict.all", 1, 8, "count", "selected[1]"),
        ("strictness.lookup.all", 8, 12, "count", "selected[1]")]),
    "valid-input first, empty value": (9, [selected("")], [
        ("decode-lookup.valid-input.first", 2, 9, "value", "selected[0]"),
        ("strictness.lookup.first", 5, 9, "value", "selected[0]")]),
    "valid-input last, earlier occurrence": (10, [selected("cd")], [
        ("decode-lookup.valid-input.last", 2, 10, "value", "selected[0]"),
        ("strictness.lookup.last", 6, 10, "value", "selected[0]")]),
    "valid-input any, extra alternative": (11, [*BOTH, selected("ee")], [
        ("decode-lookup.valid-input.any", 2, 11, "alternative-extra", "alternatives[2]"),
        ("strictness.lookup.any", 7, 11, "alternative-extra", "alternatives[2]")]),
    "valid-input any, other order": (11, BOTH[::-1], [
        ("decode-lookup.valid-input.any", 2, 11, "alternative-order", "alternatives[0]"),
        ("strictness.lookup.any", 7, 11, "alternative-order", "alternatives[0]")]),
    "valid-input all, other order": (12, [selected("ab", "ab", "cd")], [
        ("decode-lookup.valid-input.all", 2, 12, "value", "selected[1]"),
        ("strictness.lookup.all", 8, 12, "value", "selected[1]")]),
    "decode and encode, lost element": (13, [encoded("341201ab341201cd")], [
        ("round-trip.decode-encode.decode", 1, 13, "octets", "octets[8]"),
        ("round-trip.decode-encode.encode", 3, 13, "octets", "octets[8]")]),
    "encode and decode, byte order": (
        14, [accept(("3412", "ab"), ("3412", "cd"), ("3412", "ab"))], [
            ("round-trip.encode-decode.encode", 3, 14, "tag", "elements[0].tag"),
            ("round-trip.encode-decode.decode", 1, 14, "tag", "elements[0].tag")]),
    **{f"strict {view}, accepted half of a tag": (serial, [selected()], [
        (f"decode-lookup.strict.{view}", 15, serial, "outcome", "outcome"),
        (f"decode-lookup.strict.{view}", 16, serial, "outcome", "outcome")])
       for serial, view in enumerate(VIEWS, 17)},
    "flat view, lost element": (21, [accept_ber(flat("30", "a1030401aa", "indefinite"))], [
        ("view.decode.strict", 21, 22, "count", "elements[1]"),
        ("view.decode.strict", 21, 23, "count", "elements[1]"),
        ("inverse.ber.sequence", 21, 28, "count", "elements[1]")]),
    "flat view, identifier": (
        21, [accept_ber(flat("31", "a1030401aa", "indefinite"), primitive("05"))], [
            ("view.decode.strict", 21, 22, "identifier", "elements[0].identifier"),
            ("view.decode.strict", 21, 23, "identifier", "elements[0].identifier"),
            ("inverse.ber.sequence", 21, 28, "identifier", "elements[0].identifier")]),
    "flat view, form of the length": (
        21, [accept_ber(flat("30", "a1030401aa"), primitive("05"))], [
            ("view.decode.strict", 21, 22, "length-form", "elements[0].length_form"),
            ("view.decode.strict", 21, 23, "length-form", "elements[0].length_form"),
            ("inverse.ber.sequence", 21, 28, "length-form", "elements[0].length_form")]),
    "flat view, primitive contents": (
        21, [accept_ber(flat("30", "a1030401aa", "indefinite"), primitive("05", "00"))], [
            ("view.decode.strict", 21, 22, "contents", "elements[1].contents"),
            ("view.decode.strict", 21, 23, "contents", "elements[1].contents"),
            ("inverse.ber.sequence", 21, 28, "contents", "elements[1].contents")]),
    "flat view, accepted incomplete input": (26, [accept_ber(primitive("04"))], [
        ("view.decode.strict", 26, 27, "outcome", "outcome")]),
    # The flat view does not state the children, so only the other tree shows these.
    "tree view, nested identifier": (22, [accept_ber(
        nested("30", nested("a2", primitive("04", "aa")), form="indefinite"), primitive("05"))], [
            ("inverse.ber.tree", 22, 29, "identifier", "elements[0].elements[0].identifier"),
            ("decode-lookup.ber.first", 22, 34, "identifier", "selected[0].elements[0].identifier"),
            ("decode-lookup.ber.all", 22, 35, "identifier", "selected[0].elements[0].identifier"),
            ("repeated-subject", 22, 23, "identifier", "elements[0].elements[0].identifier")]),
    "tree view, nested contents": (22, [accept_ber(
        nested("30", nested("a1", primitive("04", "ab")), form="indefinite"), primitive("05"))], [
            ("inverse.ber.tree", 22, 29, "contents",
             "elements[0].elements[0].elements[0].contents"),
            ("decode-lookup.ber.first", 22, 34, "contents",
             "selected[0].elements[0].elements[0].contents"),
            ("decode-lookup.ber.all", 22, 35, "contents",
             "selected[0].elements[0].elements[0].contents"),
            ("repeated-subject", 22, 23, "contents",
             "elements[0].elements[0].elements[0].contents")]),
    "tree view, rejected structure": (22, [reject("nesting")], [
        ("inverse.ber.tree", 22, 29, "outcome", "outcome"),
        ("round-trip.ber.decode-encode.decode.sequence", 22, 30, "outcome", "outcome"),
        ("round-trip.ber.decode-encode.decode.tree", 22, 31, "outcome", "outcome"),
        ("decode-lookup.ber.first", 22, 34, "outcome", "outcome"),
        ("decode-lookup.ber.first", 22, 36, "outcome", "outcome"),
        ("decode-lookup.ber.all", 22, 35, "outcome", "outcome"),
        ("decode-lookup.ber.all", 22, 37, "outcome", "outcome"),
        ("repeated-subject", 22, 23, "outcome", "outcome")]),
    "tree view, no children": (
        23, [accept_ber(nested("30", form="indefinite"), primitive("05"))], [
            ("view.decode.strict", 21, 23, "contents", "elements[0].contents"),
            ("inverse.ber.tree", 23, 29, "count", "elements[0].elements[0]"),
            ("decode-lookup.ber.first", 23, 34, "count", "selected[0].elements[0]"),
            ("decode-lookup.ber.all", 23, 35, "count", "selected[0].elements[0]"),
            ("repeated-subject", 22, 23, "count", "elements[0].elements[0]")]),
    "tree view, truncated input that is complete": (25, [reject("truncated.value")], [
        ("view.decode.strict", 24, 25, "reason", "reason"),
        ("decode-lookup.ber.first", 25, 38, "reason", "reason"),
        ("decode-lookup.ber.all", 25, 39, "reason", "reason")]),
    "tree view, accepted incomplete input": (27, [accept_ber(primitive("04"))], [
        ("view.decode.strict", 26, 27, "outcome", "outcome")]),
    "tree view, another truncation": (27, [reject("truncated.header.tag")], [
        ("view.decode.strict", 26, 27, "reason", "reason")]),
    "flat encode, changed contents": (28, [encoded("3080a1030401ab00000500")], [
        ("inverse.ber.sequence", 21, 28, "octets", "octets[6]")]),
    "flat encode, rejected valid contents": (28, [reject("invalid-contents")], [
        ("round-trip.ber.encode-decode.encode.sequence", 28, 32, "outcome", "outcome")]),
    "nested encode, longer length than necessary": (29, [encoded("3080a181030401aa00000500")], [
        ("inverse.ber.tree", 22, 29, "octets", "octets[3]"),
        ("inverse.ber.tree", 23, 29, "octets", "octets[3]")]),
    "flat decode and encode, lost element": (30, [encoded("3080a1030401aa0000")], [
        ("round-trip.ber.decode-encode.encode.sequence", 28, 30, "octets", "octets[9]"),
        ("view.decode-encode.strict", 30, 31, "octets", "octets[9]")]),
    "flat decode and encode, extra octet": (30, [encoded("3080a1030401aa0000050000")], [
        ("round-trip.ber.decode-encode.decode.sequence", 22, 30, "octets", "octets[11]"),
        ("round-trip.ber.decode-encode.decode.sequence", 23, 30, "octets", "octets[11]"),
        ("round-trip.ber.decode-encode.encode.sequence", 28, 30, "octets", "octets[11]")]),
    "nested decode and encode, changed contents": (31, [encoded("3080a1030401ab00000500")], [
        ("round-trip.ber.decode-encode.decode.tree", 22, 31, "octets", "octets[6]"),
        ("round-trip.ber.decode-encode.decode.tree", 23, 31, "octets", "octets[6]"),
        ("round-trip.ber.decode-encode.encode.tree", 29, 31, "octets", "octets[6]"),
        ("view.decode-encode.strict", 30, 31, "octets", "octets[6]")]),
    "flat encode and decode, form of the length": (
        32, [accept_ber(flat("30", "a1030401aa"), primitive("05"))], [
            ("round-trip.ber.encode-decode.encode.sequence", 28, 32, "length-form",
             "elements[0].length_form"),
            ("round-trip.ber.encode-decode.decode.sequence", 21, 32, "length-form",
             "elements[0].length_form")]),
    "nested encode and decode, lost element": (33, [accept_ber(BER_TREE["elements"][0])], [
        ("round-trip.ber.encode-decode.encode.tree", 29, 33, "count", "elements[1]"),
        ("round-trip.ber.encode-decode.decode.tree", 22, 33, "count", "elements[1]"),
        ("round-trip.ber.encode-decode.decode.tree", 23, 33, "count", "elements[1]")]),
    "first lookup, nested contents": (34, [selected(
        nested("30", nested("a1", primitive("04", "ab")), form="indefinite"))], [
            ("decode-lookup.ber.first", 22, 34, "contents",
             "selected[0].elements[0].elements[0].contents"),
            ("decode-lookup.ber.first", 23, 34, "contents",
             "selected[0].elements[0].elements[0].contents")]),
    "all lookup, form of the length": (35, [selected(
        nested("30", nested("a1", primitive("04", "aa"))))], [
            ("decode-lookup.ber.all", 22, 35, "length-form", "selected[0].length_form"),
            ("decode-lookup.ber.all", 23, 35, "length-form", "selected[0].length_form")]),
    "first lookup, selected descendant": (
        36, [selected(BER_TREE["elements"][0]["elements"][0])], [
            ("decode-lookup.ber.first", 22, 36, "presence", "selected"),
            ("decode-lookup.ber.first", 23, 36, "presence", "selected")]),
    "all lookup, absent identifier rejected": (37, [reject("nesting")], [
        ("decode-lookup.ber.all", 22, 37, "outcome", "outcome"),
        ("decode-lookup.ber.all", 23, 37, "outcome", "outcome")]),
    "first lookup, absent in a rejected input": (38, [selected()], [
        ("decode-lookup.ber.first", 25, 38, "outcome", "outcome")]),
    "all lookup, wrong reason": (39, [reject("truncated.value")], [
        ("decode-lookup.ber.all", 25, 39, "reason", "reason")]),
}


def altered_collection(serial, results):
    """A copy of the collection in which one case expects other results."""
    return [expecting(document, *results) if number == serial else copy.deepcopy(document)
            for number, document in enumerate(COLLECTION, 1)]


def located(comparison):
    """The contradictions in the form of ALTERED."""
    return [(item.relation, int(item.first[10:16]), int(item.second[10:16]),
             item.difference.code.removeprefix("consistency."), item.difference.location)
            for item in comparison.contradictions]


class LookupRelationTests(unittest.TestCase):
    """The comparison of one decode with one lookup."""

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

    def test_valid_input_is_compared_in_the_same_way(self):
        for name, (octets, configuration, decoded, tag, *results) in AGREEING.items():
            if decoded["outcome"] == "reject":
                continue
            for view, expected in zip(VIEWS, results):
                with self.subTest(name, view=view):
                    comparison = compare(
                        decode(1, octets, decoded, configuration, "valid-input"),
                        lookup(2, view, octets, tag, *(expected if view == "any" else (expected,)),
                               configuration=configuration, strictness="valid-input"))
                    self.assertEqual(compared(comparison), {f"decode-lookup.valid-input.{view}": 1})
                    self.assertEqual(comparison.contradictions, [])
        for name, (view, (octets, decoded), tag, wrong, expected) in CONTRADICTING.items():
            if decoded["outcome"] == "reject" or wrong[0]["outcome"] == "reject":
                continue
            with self.subTest(name):
                comparison = compare(decode(1, octets, decoded, strictness="valid-input"),
                                     lookup(2, view, octets, tag, *wrong, strictness="valid-input"))
                self.assertEqual(findings(comparison), expected)
                self.assertEqual({item.relation for item in comparison.contradictions},
                                 {f"decode-lookup.valid-input.{view}"})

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


class SequenceRelationTests(unittest.TestCase):
    """The comparisons of decodes, encodes, and round trips."""

    def test_correct_expectations_agree(self):
        for name, (configuration, octets, elements) in SEQUENCES.items():
            with self.subTest(name):
                comparison = compare(
                    decode(1, octets, accept(*elements), configuration),
                    decode(2, octets, accept(*elements), configuration, "valid-input"),
                    encode(3, elements, encoded(octets), configuration),
                    encode(4, elements, encoded(octets), configuration, "valid-input"),
                    decode_encode(5, octets, octets, configuration),
                    encode_decode(6, elements, elements, configuration))
                self.assertEqual(comparison.contradictions, [])
                # A decode and an encode have two equal keys, but are one pair.
                self.assertEqual(compared(comparison), {
                    "strictness.decode.sequence": 1, "strictness.encode.sequence": 1,
                    "inverse.strict": 1, "inverse.valid-input": 1,
                    "round-trip.decode-encode.decode": 1, "round-trip.decode-encode.encode": 1,
                    "round-trip.encode-decode.encode": 1, "round-trip.encode-decode.decode": 1})

    def test_wrong_expectation_is_found(self):
        for name, (expected_relation, first, second, expected) in WRONG_SEQUENCES.items():
            for documents in ((first, second), (second, first)):
                with self.subTest(name, first=documents[0]["id"]):
                    comparison = compare(*documents)
                    self.assertEqual(findings(comparison), expected)
                    item = comparison.contradictions[0]
                    self.assertEqual((item.relation, item.first[:16], item.second[:16]),
                                     (expected_relation, first["id"], second["id"]))
                    # No other relation compares the two checks.
                    self.assertEqual(compared(comparison), {expected_relation: 1})
                    self.assertEqual(relation(comparison, expected_relation).contradicting, 1)

    def test_every_sequence_relation_has_a_contradiction(self):
        self.assertEqual({item[0] for item in WRONG_SEQUENCES.values()},
                         {item.name for item in consistency.RELATIONS
                          if "lookup" not in item.name and item.first.format == "fixed"})

    def test_one_wrong_check_is_named_by_every_relation(self):
        comparison = compare(
            decode(1, "341201ab", accept(*CORRECT), LITTLE_TAG),
            decode(2, "341201ab", accept(*CORRECT), LITTLE_TAG, "valid-input"),
            encode(3, CORRECT, encoded("123401ab"), LITTLE_TAG),
            encode(4, CORRECT, encoded("341201ab"), LITTLE_TAG, "valid-input"),
            decode_encode(5, "341201ab", "341201ab", LITTLE_TAG),
            encode_decode(6, CORRECT, CORRECT, LITTLE_TAG))
        self.assertEqual([(item.relation, item.first, item.second)
                          for item in comparison.contradictions],
                         [("strictness.encode.sequence", "test.flat.000003/encode",
                           "test.flat.000004/encode"),
                          ("inverse.strict", "test.flat.000001/decode", "test.flat.000003/encode")])
        # The wrong octets are not the start of the round trip, so this is a gap.
        gap = relation(comparison, "round-trip.decode-encode.encode")
        self.assertEqual((gap.status, [side.unmatched for side in gap.sides]),
                         ("not-compared", [[["test.flat.000003/encode"]],
                                           [["test.flat.000005/decode-encode"]]]))

    def test_diagnostics_show_the_difference_and_the_lengths(self):
        for name, expected in {
                "strictness, dropped duplicate":
                    "strictness.decode.sequence: consistency.count at elements[1]: "
                    "test.flat.000001/decode has 10/ab (2 elements), "
                    "test.flat.000002/decode has nothing (1 elements)",
                "inverse, decoded byte order":
                    "inverse.strict: consistency.tag at elements[0].tag: "
                    'test.flat.000001/decode has "3412", test.flat.000002/encode has "1234"',
                "decode and encode, lost element":
                    "round-trip.decode-encode.decode: consistency.octets at octets[3]: "
                    "test.flat.000001/decode has 10 (6 octets), "
                    "test.flat.000002/decode-encode has nothing (3 octets)"}.items():
            with self.subTest(name):
                _, first, second, _ = WRONG_SEQUENCES[name]
                self.assertEqual([str(item) for item in compare(first, second).contradictions],
                                 [expected])


class StrictnessLookupTests(unittest.TestCase):
    """The comparison of a strict lookup with a valid-input lookup."""

    def compare(self, view, first, second):
        return compare(lookup(1, view, REPEATED[0], "10", *first),
                       lookup(2, view, REPEATED[0], "10", *second, strictness="valid-input"))

    def test_equal_expectations_agree(self):
        for view, results in {"first": [selected("ab")], "last": [selected()],
                              "any": [selected("ab"), selected("cd")],
                              "all": [selected("ab", "cd", "ab")]}.items():
            with self.subTest(view):
                comparison = self.compare(view, results, results)
                self.assertEqual(comparison.contradictions, [])
                self.assertEqual(compared(comparison), {f"strictness.lookup.{view}": 1})

    def test_different_expectations_are_found(self):
        both = [selected("ab"), selected("cd")]
        for view, first, second, expected in (
                ("first", [selected("ab")], [selected("cd")], [("value", "selected[0]")]),
                ("last", [selected("")], [selected()], [("presence", "selected")]),
                ("last", [selected()], [selected("")], [("presence", "selected")]),
                ("all", [selected("ab", "ab")], [selected("ab")], [("count", "selected[1]")]),
                ("any", both, both[:1], [("alternative-missing", "alternatives[1]")]),
                ("any", both[1:], both, [("alternative-extra", "alternatives[0]")]),
                ("any", both, both[::-1], [("alternative-order", "alternatives[0]")]),
                ("any", [selected()], both, [("presence", "selected")]),
                ("any", both, [selected()], [("presence", "selected")]),
                ("first", [reject("truncated.value")], [selected("ab")], [("outcome", "outcome")]),
                ("any", [reject("truncated.value")], both, [("outcome", "outcome")])):
            with self.subTest(view, first=first, second=second):
                comparison = self.compare(view, first, second)
                self.assertEqual(findings(comparison), expected)
                self.assertEqual({item.relation for item in comparison.contradictions},
                                 {f"strictness.lookup.{view}"})
                # Both values are stated by a case, so none is marked.
                self.assertNotIn("derived", str(comparison.contradictions[0]))


class ViewRelationTests(unittest.TestCase):
    """The comparison of a flat with a structural decode of the same octets."""

    def compare(self, octets, first, second):
        return compare(ber(1, "sequence", octets, first), ber(2, "tree", octets, second))

    def test_possible_expectations_agree(self):
        for name, octets, first, second in (
                ("empty input", "", accept_ber(), accept_ber()),
                ("primitive", "0401aa", accept_ber(primitive("04", "aa")),
                 accept_ber(primitive("04", "aa"))),
                ("no children", "3000", accept_ber(flat("30", "")), accept_ber(nested("30"))),
                ("high tag number", "3f1f020500", accept_ber(flat("3f1f", "0500")),
                 accept_ber(nested("3f1f", primitive("05")))),
                ("malformed child", "30020000", accept_ber(flat("30", "0000")),
                 reject("malformed.tag.reserved")),
                ("crossing child", "30030402aa", accept_ber(flat("30", "0402aa")),
                 reject("nesting")),
                # The structural decode finds an earlier defect.
                ("earlier crossing child", "30030402aa9f", reject("truncated.header.tag"),
                 reject("nesting")),
                ("earlier malformed child", "300200009f", reject("truncated.header.tag"),
                 reject("malformed.tag.reserved"))):
            with self.subTest(name):
                comparison = self.compare(octets, first, second)
                self.assertEqual(comparison.contradictions, [])
                self.assertEqual(compared(comparison), {"view.decode.strict": 1})
                rejections = relation(comparison, "view.decode.strict").rejections
                self.assertEqual(rejections, int(first["outcome"] == second["outcome"] == "reject"))

    def test_impossible_expectations_are_found(self):
        for name, octets, first, second, expected in (
                ("rejected primitive elements", "0401aa", accept_ber(primitive("04", "aa")),
                 reject("nesting"), ("outcome", "outcome")),
                ("rejected empty input", "", accept_ber(), reject("truncated.header.tag"),
                 ("outcome", "outcome")),
                ("accepted after a flat rejection", "3080", reject("truncated.end-of-contents"),
                 accept_ber(nested("30", form="indefinite")), ("outcome", "outcome")),
                ("truncation of a complete input", "30030402aa",
                 accept_ber(flat("30", "0402aa")), reject("truncated.value"), ("reason", "reason")),
                ("truncation after a malformed octet", "04ff",
                 reject("malformed.length.reserved"), reject("truncated.header.length"),
                 ("reason", "reason")),
                ("children of empty contents", "3000", accept_ber(flat("30", "")),
                 accept_ber(nested("30", primitive("05"))),
                 ("contents", "elements[0].contents"))):
            with self.subTest(name):
                self.assertEqual(findings(self.compare(octets, first, second)), [expected])

    def test_diagnostics_name_the_format_and_both_values(self):
        comparison = self.compare("3000", accept_ber(flat("30", "")),
                                  accept_ber(nested("30", primitive("05"))))
        self.assertEqual([str(item) for item in comparison.contradictions],
                         ["view.decode.strict: consistency.contents at elements[0].contents: "
                          'test.flat.000001/check has "", '
                          "test.flat.000002/check has 1 nested elements"])
        self.assertIn("    ber decode strict tree: 1 subjects, 1 matched, 0 outside, 0 unmatched",
                      consistency.report_lines(comparison))

    def test_formats_are_not_compared_with_each_other(self):
        # Equal octets, and results that would contradict each other.
        comparison = compare(decode(1, "0401aa", accept(("04", "01aa"))),
                             ber(2, "sequence", "0401aa", accept_ber(primitive("04", "aa"))),
                             ber(3, "tree", "0401ab", accept_ber(primitive("04", "ab"))))
        self.assertEqual(compared(comparison), {})


class BerWritingRelationTests(unittest.TestCase):
    """The comparison of BER decodes, encodes, and round trips, whose octets can differ."""

    def test_shorter_lengths_agree(self):
        child = [flat("30", "048101aa")]
        for name, documents, expected in (
                # Equal elements, with a longer length in the input of the decode.
                ("decode and encode", [
                    ber(1, "sequence", "048101aa", accept_ber(primitive("04", "aa"))),
                    ber(2, "sequence", [primitive("04", "aa")], encoded("0401aa"), "encode")],
                 {"inverse.ber.sequence": 1}),
                ("decode-encode", [
                    ber(1, "tree", "3004048101aa", accept_ber(nested("30", primitive("04", "aa")))),
                    ber(2, "sequence", "3004048101aa", encoded("3004048101aa"), "decode-encode"),
                    ber(3, "tree", "3004048101aa", encoded("30030401aa"), "decode-encode")],
                 {"round-trip.ber.decode-encode.decode.sequence": 1,
                  "round-trip.ber.decode-encode.decode.tree": 1, "view.decode-encode.strict": 1}),
                # The flat encode copies the longer length, so its octets start this round trip.
                ("preserved contents", [
                    ber(1, "sequence", child, encoded("3004048101aa"), "encode"),
                    ber(2, "sequence", "3004048101aa", encoded("3004048101aa"), "decode-encode")],
                 {"round-trip.ber.decode-encode.encode.sequence": 1}),
                # The flat decode does not examine the contents that the encode rejects.
                ("invalid contents", [
                    ber(1, "sequence", "30030402aa", accept_ber(flat("30", "0402aa"))),
                    ber(2, "sequence", [flat("30", "0402aa")], reject("invalid-contents"),
                        "encode")],
                 {"inverse.ber.sequence": 1})):
            with self.subTest(name):
                comparison = compare(*documents)
                self.assertEqual(comparison.contradictions, [])
                self.assertEqual(compared(comparison), expected)

    def test_impossible_expectations_are_found(self):
        aa = primitive("04", "aa")
        for name, documents, expected in (
                ("rejected primitive element", [
                    ber(1, "sequence", "0401aa", accept_ber(aa)),
                    ber(2, "sequence", [aa], reject("invalid-contents"), "encode")],
                 ("inverse.ber.sequence", "outcome", "outcome")),
                ("rejected empty contents", [
                    ber(1, "sequence", "3000", accept_ber(flat("30", ""))),
                    ber(2, "sequence", [flat("30", "")], reject("invalid-contents"), "encode")],
                 ("inverse.ber.sequence", "outcome", "outcome")),
                ("rejected octets of an encode", [
                    ber(1, "tree", "0401aa", reject("truncated.value")),
                    ber(2, "tree", [aa], encoded("0401aa"), "encode")],
                 ("inverse.ber.tree", "outcome", "outcome")),
                ("other elements for the same octets", [
                    ber(1, "sequence", "0401aa", accept_ber(aa)),
                    ber(2, "sequence", [primitive("05", "aa")], encoded("0401aa"), "encode")],
                 ("inverse.ber.sequence", "identifier", "elements[0].identifier")),
                ("longer output than input", [
                    ber(1, "tree", "0401aa", accept_ber(aa)),
                    ber(2, "tree", "0401aa", encoded("048101aa"), "decode-encode")],
                 ("round-trip.ber.decode-encode.decode.tree", "octets", "octets[1]")),
                ("start that is no valid structure", [
                    ber(1, "tree", "30030402aa", reject("nesting")),
                    ber(2, "sequence", "30030402aa", encoded("30030402aa"), "decode-encode")],
                 ("round-trip.ber.decode-encode.decode.sequence", "outcome", "outcome")),
                ("round trip of rejected elements", [
                    ber(1, "sequence", [flat("30", "0402aa")], reject("invalid-contents"),
                        "encode"),
                    ber(2, "sequence", [flat("30", "0402aa")], accept_ber(flat("30", "0402aa")),
                        "encode-decode")],
                 ("round-trip.ber.encode-decode.encode.sequence", "outcome", "outcome")),
                ("nested output longer than the flat one", [
                    ber(1, "sequence", "048101aa", encoded("0401aa"), "decode-encode"),
                    ber(2, "tree", "048101aa", encoded("048101aa"), "decode-encode")],
                 ("view.decode-encode.strict", "octets", "octets[1]"))):
            with self.subTest(name):
                comparison = compare(*documents)
                self.assertEqual([(item.relation, *found) for item, found in
                                  zip(comparison.contradictions, findings(comparison))], [expected])

    def test_a_kept_longer_length_is_not_found(self):
        # Equal octets are possible for the decode alone. Showing that the length 81 01 has
        # to become shorter would need a decoder.
        comparison = compare(ber(1, "tree", "048101aa", accept_ber(primitive("04", "aa"))),
                             ber(2, "tree", "048101aa", encoded("048101aa"), "decode-encode"))
        self.assertEqual(comparison.contradictions, [])

    def test_repeated_subjects_are_compared(self):
        elements = [primitive("04", "aa")]
        comparison = compare(ber(1, "tree", elements, encoded("0401aa"), "encode"),
                             ber(2, "tree", elements, encoded("048101aa"), "encode"),
                             ber(3, "tree", elements, accept_ber(*elements), "encode-decode"),
                             ber(4, "tree", elements, accept_ber(), "encode-decode"))
        self.assertEqual([(item.relation, item.difference.location)
                          for item in comparison.contradictions
                          if item.relation == "repeated-subject"],
                         [("repeated-subject", "octets[1]"), ("repeated-subject", "elements[0]")])


class BerLookupRelationTests(unittest.TestCase):
    """The comparison of a structural decode with a lookup of outermost elements."""

    OCTETS = "0401aa30030401bb048101cc"
    TREE = accept_ber(primitive("04", "aa"), nested("30", primitive("04", "bb")),
                      primitive("04", "cc"))

    def compare(self, view, identifier, result):
        return compare(ber(1, "tree", self.OCTETS, self.TREE),
                       ber_lookup(2, view, self.OCTETS, identifier, result))

    def test_correct_expectations_agree(self):
        aa, parent, cc = self.TREE["elements"]
        for identifier, first, every in (("04", [aa], [aa, cc]), ("30", [parent], [parent]),
                                         ("24", [], []), ("05", [], [])):
            for view, elements in (("first", first), ("all", every)):
                with self.subTest(identifier, view=view):
                    comparison = self.compare(view, identifier, selected(*elements))
                    self.assertEqual(comparison.contradictions, [])
                    self.assertEqual(compared(comparison), {f"decode-lookup.ber.{view}": 1})

    def test_wrong_lookup_is_found(self):
        aa, parent, cc = self.TREE["elements"]
        bb = primitive("04", "bb")
        for view, identifier, elements, expected in (
                ("first", "04", [cc], ("contents", "selected[0].contents")),
                ("first", "04", [], ("presence", "selected")),
                ("all", "04", [aa], ("count", "selected[1]")),
                ("all", "04", [aa, bb, cc], ("count", "selected[2]")),
                ("all", "04", [cc, aa], ("contents", "selected[0].contents")),
                ("all", "30", [nested("30")], ("count", "selected[0].elements[0]")),
                ("all", "24", [aa, cc], ("presence", "selected")),
                ("first", "30", [nested("31", bb)], ("identifier", "selected[0].identifier"))):
            with self.subTest(view, identifier=identifier, elements=elements):
                comparison = self.compare(view, identifier, selected(*elements))
                self.assertEqual(findings(comparison), [expected])

    def test_diagnostics_mark_the_projection(self):
        aa, _, cc = self.TREE["elements"]
        for elements, expected in (
                ([], 'consistency.presence at selected: test.flat.000001/check has 2 elements '
                     '(derived), test.flat.000002/check has no element'),
                ([aa], 'consistency.count at selected[1]: test.flat.000001/check has '
                       '04 definite (2 elements) (derived), '
                       'test.flat.000002/check has nothing (1 elements)'),
                ([aa, aa], 'consistency.contents at selected[1].contents: '
                           'test.flat.000001/check has "cc" (derived), '
                           'test.flat.000002/check has "aa"')):
            with self.subTest(expected):
                self.assertEqual([str(item) for item in
                                  self.compare("all", "04", selected(*elements)).contradictions],
                                 ["decode-lookup.ber.all: " + expected])
        self.assertEqual(cc["contents"], "cc")

    def test_the_query_is_part_of_the_subject(self):
        aa, parent, _ = self.TREE["elements"]
        comparison = compare(ber_lookup(1, "first", self.OCTETS, "04", selected(aa)),
                             ber_lookup(2, "first", self.OCTETS, "30", selected(parent)),
                             ber_lookup(3, "first", self.OCTETS, "30", selected()))
        self.assertEqual([(item.relation, item.first[:16], item.second[:16], *found)
                          for item, found in zip(comparison.contradictions, findings(comparison))],
                         [("repeated-subject", "test.flat.000002", "test.flat.000003",
                           "presence", "selected")])

    def test_a_flat_decode_is_no_counterpart(self):
        comparison = compare(
            ber(1, "sequence", "30030402aa", accept_ber(flat("30", "0402aa"))),
            ber_lookup(2, "all", "30030402aa", "30", reject("nesting")))
        self.assertEqual(compared(comparison), {})


class RepeatedSubjectTests(unittest.TestCase):
    """The comparison of the checks of one request with each other."""

    def test_different_expectations_are_found(self):
        for name, first, second, expected in (
                ("reason", decode(1, "10", reject("truncated.value")),
                 decode(2, "10", reject("truncated.header.length")), ("reason", "reason")),
                ("outcome", encode(1, PAIR, encoded("")),
                 encode(2, PAIR, reject("unrepresentable.tag")), ("outcome", "outcome")),
                ("elements", decode(1, "1001ab", accept(("10", "ab")), strictness="valid-input"),
                 decode(2, "1001ab", accept(("11", "ab")), strictness="valid-input"),
                 ("tag", "elements[0].tag")),
                ("octets", decode_encode(1, "1001ab", "1001ab"),
                 decode_encode(2, "1001ab", "1001ac"), ("octets", "octets[2]")),
                ("round trip", encode_decode(1, PAIR, PAIR), encode_decode(2, PAIR, PAIR[:1]),
                 ("count", "elements[1]")),
                ("alternatives", lookup(1, "any", "1001ab", "10", selected("ab")),
                 lookup(2, "any", "1001ab", "10", selected("ab"), selected("cd")),
                 ("alternative-extra", "alternatives[1]"))):
            with self.subTest(name):
                comparison = compare(second, first)
                self.assertEqual(findings(comparison), [expected])
                item = comparison.contradictions[0]
                self.assertEqual((item.relation, item.first[:16], item.second[:16]),
                                 ("repeated-subject", first["id"], second["id"]))

    def test_every_pair_is_compared_and_counted(self):
        right, wrong = accept(("10", "ab")), accept(("10", "cd"))
        comparison = compare(
            decode(4, "1001ab", wrong), decode(3, "1001ab", right), decode(1, "1001ab", right),
            encode(2, PAIR, encoded("1001ab1001cd")), encode(5, PAIR, encoded("1001ab1001cd")),
            # Not repeated: another strictness, input, or spelling.
            decode(6, "1001ab", right, strictness="valid-input"), decode(7, "1001cd", wrong),
            decode(8, "1001ab", wrong, OTHER_SPELLING))
        repeated = relation(comparison, "repeated-subject")
        self.assertEqual((repeated.pairs, repeated.contradicting, repeated.repeated), (4, 2, 2))
        self.assertEqual([(item.first[10:16], item.second[10:16])
                          for item in repeated.contradictions],
                         [("000001", "000004"), ("000003", "000004")])
        lines = consistency.report_lines(comparison)
        index = lines.index("  repeated-subject: contradiction")
        self.assertEqual(lines[index + 1:index + 4],
                         ["    pairs: 4, 2 agreeing, 2 contradicting",
                          "    subjects with several checks: 2", "requests:"])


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
        self.assertEqual([(item.first, item.second) for item in result.contradictions],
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
        self.assertEqual(len(usage), 24)
        self.assertEqual(usage["decode strict sequence"], (2, 1))
        self.assertEqual(usage["lookup strict last"], (1, 0))
        self.assertEqual(usage["lookup strict first"], (0, 0))
        self.assertEqual(usage["encode strict sequence"], (1, 1))

    def test_a_repeated_subject_is_no_counterpart_of_a_request(self):
        comparison = compare(decode(1, *EMPTY), decode(2, *EMPTY))
        self.assertEqual(compared(comparison), {"repeated-subject": 1})
        usage = {str(item.request): (item.subjects, item.unmatched) for item in comparison.requests}
        self.assertEqual(usage["decode strict sequence"], (1, 1))

    def test_other_combinations_are_not_compared(self):
        # Each pair would contradict if it were compared.
        for name, first, second in (
                ("strict decode, valid-input lookup", decode(1, *EMPTY),
                 lookup(2, "all", EMPTY[0], "20", selected("cd"), strictness="valid-input")),
                ("strict decode, valid-input encode", decode(1, "1001ab", accept(("10", "ab"))),
                 encode(2, (("10", "ab"),), encoded("1001ac"), strictness="valid-input")),
                ("valid-input decode, round trip",
                 decode(1, "1001ab", accept(("10", "ab")), strictness="valid-input"),
                 decode_encode(2, "1001ab", "1001ac")),
                ("valid-input encode, round trip",
                 encode(1, PAIR, encoded("1001ab1001cd"), strictness="valid-input"),
                 encode_decode(2, PAIR, PAIR[:1])),
                ("two views", lookup(1, "first", EMPTY[0], "20", selected("ab")),
                 lookup(2, "all", EMPTY[0], "20", selected("cd"))),
                ("two directions", decode_encode(1, "1001ab", "1001ab"),
                 encode_decode(2, (("10", "ab"),), ()))):
            with self.subTest(name):
                self.assertEqual(compared(compare(first, second)), {})

    def test_another_configuration_is_a_gap(self):
        # The same octets and elements, with a byte order that was changed in
        # the configuration of one case only.
        other = copy.deepcopy(MIXED)
        other["length"]["byte_order"] = "big-endian"
        octets, elements = "12340000", (("1234", ""),)
        for name, first, second in (
                ("strictness.decode.sequence", decode(1, octets, accept(*elements), MIXED),
                 decode(2, octets, accept(*elements), other, "valid-input")),
                ("strictness.encode.sequence", encode(1, elements, encoded(octets), MIXED),
                 encode(2, elements, encoded(octets), other, "valid-input")),
                ("inverse.strict", decode(1, octets, accept(*elements), MIXED),
                 encode(2, elements, encoded(octets), other)),
                ("round-trip.decode-encode.decode", decode(1, octets, accept(*elements), MIXED),
                 decode_encode(2, octets, octets, other)),
                ("round-trip.encode-decode.encode", encode(1, elements, encoded(octets), MIXED),
                 encode_decode(2, elements, elements, other))):
            with self.subTest(name):
                comparison = compare(first, second)
                self.assertEqual(compared(comparison), {})
                result = relation(comparison, name)
                self.assertEqual(result.status, "not-compared")
                self.assertEqual([len(side.unmatched) for side in result.sides], [1, 1])

    def test_rejections_that_cannot_have_a_counterpart_are_outside(self):
        comparison = compare(
            decode(1, "10", reject("truncated.header.length")),
            encode(2, (("1000", ""),), reject("unrepresentable.tag")),
            lookup(3, "first", "10", "10", reject("truncated.header.length")),
            decode(4, "1001ab", accept(("10", "ab"))))
        counts = {item.name: [(side.subjects, side.matched, side.outside, len(side.unmatched))
                              for side in item.sides] for item in comparison.outcomes}
        self.assertEqual(counts["decode-lookup.strict.first"], [(2, 1, 0, 1), (1, 1, 0, 0)])
        self.assertEqual(counts["decode-lookup.strict.last"], [(2, 0, 0, 2), (0, 0, 0, 0)])
        self.assertEqual(counts["strictness.decode.sequence"], [(2, 0, 1, 1), (0, 0, 0, 0)])
        self.assertEqual(counts["strictness.encode.sequence"], [(1, 0, 1, 0), (0, 0, 0, 0)])
        self.assertEqual(counts["strictness.lookup.first"], [(1, 0, 1, 0), (0, 0, 0, 0)])
        self.assertEqual(counts["inverse.strict"], [(2, 0, 1, 1), (1, 0, 1, 0)])
        self.assertEqual(counts["round-trip.decode-encode.decode"], [(2, 0, 1, 1), (0, 0, 0, 0)])
        self.assertEqual(counts["round-trip.encode-decode.encode"], [(1, 0, 1, 0), (0, 0, 0, 0)])

    def test_a_subject_with_an_accepting_check_is_not_outside(self):
        comparison = compare(decode(1, "1001ab", reject("truncated.value")),
                             decode(2, "1001ab", accept(("10", "ab"))))
        side = relation(comparison, "inverse.strict").sides[0]
        self.assertEqual((side.outside, side.unmatched),
                         (0, [["test.flat.000001/decode", "test.flat.000002/decode"]]))

    def test_a_contradicting_rejection_is_not_outside(self):
        comparison = compare(decode(1, "1001ab", reject("truncated.value")),
                             encode(2, (("10", "ab"),), encoded("1001ab")))
        self.assertEqual([(side.matched, side.outside)
                          for side in relation(comparison, "inverse.strict").sides],
                         [(1, 0), (1, 0)])

    def test_two_checks_can_share_either_half(self):
        # The first encode has the octets of the decode, the second its elements.
        comparison = compare(decode(1, "1001ab", accept(("10", "ab"))),
                             encode(2, (("10", "cd"),), encoded("1001ab")),
                             encode(3, (("10", "ab"),), encoded("1001ac")))
        self.assertEqual(findings(comparison),
                         [("value", "elements[0].value"), ("octets", "octets[2]")])
        self.assertEqual(compared(comparison), {"inverse.strict": 2})

    def test_numbered_format_is_not_compared(self):
        second = lookup(2, "first", EMPTY[0], "20", selected("cd"))
        second["normative"]["standard"]["ref"] = STANDARD + ":2"
        with self.assertRaisesRegex(consistency.ConsistencyError, "unknown standard"):
            compare(decode(1, *EMPTY), second)

    def test_unclassified_checks_are_visible(self):
        required = decode(1, *EMPTY)
        required["normative"]["assertions"][0]["requires"] = ["view-first"]
        unknown = case(2, ("decode", "strict", "first"), BIG, {"octets": ""}, accept(), key="first")
        rules = decode(3, *EMPTY)
        rules["normative"]["standard"]["rules"] = "other"
        other = decode(4, *EMPTY)
        other["normative"]["standard"]["ref"] = "urn:opentlv:corpus:standard:sample"
        documents = [rules, unknown, required, other]
        checks, unclassified, others = consistency.read_checks(documents)
        self.assertEqual((checks, others), ([], 1))
        self.assertEqual(unclassified, ["test.flat.000001/decode", "test.flat.000002/first",
                                        "test.flat.000003/decode"])
        self.assertIn("  test.flat.000002/first",
                      consistency.report_lines(consistency.compare_checks(checks, unclassified)))


class AlteredExpectationTests(unittest.TestCase):
    """One altered expectation at a time in a collection that agrees."""

    def test_the_unaltered_collection_agrees_in_every_relation(self):
        comparison = compare(*COLLECTION)
        self.assertEqual(comparison.contradictions, [])
        self.assertEqual({item.name: item.pairs for item in comparison.outcomes}, COLLECTION_PAIRS)
        self.assertEqual({item.status for item in comparison.outcomes}, {"agreement"})

    def test_each_altered_expectation_is_found(self):
        for name, (serial, results, expected) in ALTERED.items():
            with self.subTest(name):
                self.assertEqual(located(compare(*altered_collection(serial, results))), expected)

    def test_every_relation_request_and_code_is_altered(self):
        found = [item for _, _, expected in ALTERED.values() for item in expected]
        self.assertEqual({item[0] for item in found}, set(COLLECTION_PAIRS))
        self.assertEqual({f"consistency.{item[3]}" for item in found}, set(consistency.CODES))
        checks, _, _ = consistency.read_checks(
            COLLECTION[serial - 1] for serial, _, _ in ALTERED.values())
        self.assertEqual({check.request for check in checks}, set(consistency.REQUESTS))

    def test_other_changes_are_no_contradiction(self):
        expected = consistency.report_lines(compare(*COLLECTION))
        for index, document in enumerate(COLLECTION):
            if document["normative"]["standard"]["ref"] == BER:
                continue
            documents = copy.deepcopy(list(COLLECTION))
            informative = documents[index]["informative"]
            informative.update(title="Another title", tags=["other"], related=["test.flat.000099"])
            informative["oracle"]["rationale"] = "Another rationale."
            documents[index]["normative"]["standard"]["ref"] = STANDARD.format(99)
            with self.subTest("not compared", serial=index + 1):
                self.assertEqual(consistency.report_lines(compare(*documents)), expected)
            # Another spelling of the same length field is another subject.
            documents[index]["normative"]["configuration"]["length"]["byte_order"] = "little-endian"
            with self.subTest("configuration", serial=index + 1):
                comparison = compare(*documents)
                self.assertEqual(comparison.contradictions, [])
                self.assertLess(sum(compared(comparison).values()), sum(COLLECTION_PAIRS.values()))

    def test_order_of_documents_is_irrelevant(self):
        generator = random.Random(116)
        for name, (serial, results, _) in ALTERED.items():
            documents = altered_collection(serial, results)
            expected = consistency.report_lines(compare(*documents), list_unmatched=True)
            for _ in range(3):
                generator.shuffle(documents)
                with self.subTest(name):
                    self.assertEqual(
                        consistency.report_lines(compare(*documents), list_unmatched=True), expected)


class ReportTests(unittest.TestCase):
    """The statuses, and the order of the output."""

    def test_every_relation_is_listed(self):
        lines = consistency.report_lines(compare())
        names = [line.strip() for line in lines if line.startswith("  ") and line[2] != " "][:35]
        self.assertEqual(names, [
            "decode-lookup.strict.first: not-compared",
            "decode-lookup.strict.last: not-compared",
            "decode-lookup.strict.any: not-compared",
            "decode-lookup.strict.all: not-compared",
            "decode-lookup.valid-input.first: not-compared",
            "decode-lookup.valid-input.last: not-compared",
            "decode-lookup.valid-input.any: not-compared",
            "decode-lookup.valid-input.all: not-compared",
            "strictness.decode.sequence: not-compared",
            "strictness.encode.sequence: not-compared",
            "strictness.lookup.first: not-compared",
            "strictness.lookup.last: not-compared",
            "strictness.lookup.any: not-compared",
            "strictness.lookup.all: not-compared",
            "inverse.strict: not-compared",
            "inverse.valid-input: not-compared",
            "round-trip.decode-encode.decode: not-compared",
            "round-trip.decode-encode.encode: not-compared",
            "round-trip.encode-decode.encode: not-compared",
            "round-trip.encode-decode.decode: not-compared",
            "view.decode.strict: not-compared",
            "inverse.ber.sequence: not-compared",
            "inverse.ber.tree: not-compared",
            "round-trip.ber.decode-encode.decode.sequence: not-compared",
            "round-trip.ber.decode-encode.decode.tree: not-compared",
            "round-trip.ber.decode-encode.encode.sequence: not-compared",
            "round-trip.ber.decode-encode.encode.tree: not-compared",
            "round-trip.ber.encode-decode.encode.sequence: not-compared",
            "round-trip.ber.encode-decode.encode.tree: not-compared",
            "round-trip.ber.encode-decode.decode.sequence: not-compared",
            "round-trip.ber.encode-decode.decode.tree: not-compared",
            "view.decode-encode.strict: not-compared",
            "decode-lookup.ber.first: not-compared",
            "decode-lookup.ber.all: not-compared",
            "repeated-subject: not-compared",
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
             ("all", "000003", "000031"), ("all", "000020", "000031"),
             ("repeated-subject", "000001", "000032")])
        documents += [document for index, (_, first, second, _) in
                      enumerate(WRONG_SEQUENCES.values())
                      for document in (renumbered(first, 100 + index),
                                       renumbered(second, 200 + index))]
        comparison = compare(*documents)
        expected = consistency.report_lines(comparison, list_unmatched=True)
        names = [item.name for item in comparison.outcomes]
        order = [(names.index(item.relation), item.first, item.second)
                 for item in comparison.contradictions]
        self.assertEqual(order, sorted(order))
        self.assertGreater(len({item.relation for item in comparison.contradictions}), 10)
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
            "standards": [{"ref": STANDARD, "rules": "flat"}, {"ref": BER, "rules": "framing"}],
            "highest_serial": 39, "status": "open"})
        contracts = (ROOT / entry["contract"] for entry in self.registry["standards"])
        for source in (*ROOT.glob("schemas/*.json"), *contracts):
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
            clause = {("decode", "strict"): "decode.accept", ("lookup", "strict"): "lookup.accept",
                      ("lookup", "valid-input"): "valid-input.guarantee",
                      ("encode", "strict"): "encode.accept",
                      ("decode", "valid-input"): "valid-input.decode",
                      ("encode", "valid-input"): "valid-input.encode",
                      ("decode-encode", "strict"): "decode-encode.result",
                      ("encode-decode", "strict"): "encode-decode.result"}
            assertion = document["normative"]["assertions"][0]
            request = assertion["request"]
            domain = document["normative"]["standard"]["ref"].rpartition(":")[2]
            assertion["clauses"] = ["element.layout" if domain == "ber"
                                    else clause[request["operation"], request["strictness"]]]
            paths.append(f"{domain}/cases/{document['id']}.json")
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
                                        "34 relations without pairs\n"), output)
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

    def test_sequences_are_compared(self):
        self.write_cases(decode(1, "1001ab", accept(("10", "ab"))),
                         encode(2, (("10", "ab"),), encoded("1001ab")),
                         decode(3, "1001ab", accept(("10", "ab")), strictness="valid-input"),
                         decode_encode(4, "1001ab", "1001ac"))
        status, output, errors = self.run_command()
        self.assertEqual((status, errors), (1, ""))
        for line in ("  strictness.decode.sequence: agreement\n", "  inverse.strict: agreement\n",
                     "  round-trip.decode-encode.decode: contradiction\n",
                     "  round-trip.decode-encode.encode: contradiction\n",
                     "  round-trip.encode-decode.encode: not-compared\n",
                     "  round-trip.decode-encode.encode: consistency.octets at octets[2]: "
                     "test.flat.000002/encode has ab (3 octets), "
                     "test.flat.000004/decode-encode has ac (3 octets)\n",
                     "consistency check: 4 pairs, 2 contradicting; 31 relations without pairs\n"):
            self.assertIn(line, output)

    def test_each_altered_expectation_fails(self):
        self.write_cases(*copy.deepcopy(COLLECTION))
        status, output, errors = self.run_command()
        self.assertEqual((status, errors), (0, ""))
        self.assertTrue(output.endswith("consistency check: 59 pairs, 0 contradicting; "
                                        "0 relations without pairs\n"), output)
        for name, (serial, results, expected) in ALTERED.items():
            with self.subTest(name):
                self.write_cases(*altered_collection(serial, results))
                status, output, errors = self.run_command()
                self.assertEqual((status, errors), (1, ""))
                lines = output.partition("\ncontradictions:\n")[2].splitlines()[:-1]
                self.assertEqual([line.split(": ")[0].strip() for line in lines],
                                 [item[0] for item in expected])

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

    def test_numbered_snapshot_reports_no_counts(self):
        document = decode(1, *EMPTY)
        document["schema"] += ":1"
        self.write_cases(document, lookup(2, "all", EMPTY[0], "10", selected("")))
        status, output, errors = self.run_command()
        self.assertEqual((status, output), (2, ""))
        self.assertIn("snapshot.numbered-identity", errors)

    def test_missing_repository_is_an_error(self):
        with tempfile.TemporaryDirectory() as directory:
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(consistency.main(["--root", str(Path(directory) / "missing")]), 2)


if __name__ == "__main__":
    unittest.main()
