# SPDX-FileCopyrightText: 2026 Marek Cingel
# SPDX-License-Identifier: MIT

"""Check the Corpus collection and history integrity rules.

The JSON Schemas validate one document at a time. This contributor check
enforces the integrity rules of docs/test-case-contract.md that need the
whole collection, the lexical form of a document, or a comparison with a
trusted base revision. See docs/integrity.md.

Commands:

    python scripts/integrity.py check
    python scripts/integrity.py history --base REV [--head REV]
    python scripts/integrity.py digest FILE...

The script uses only the Python standard library and Git. It is a
contributor check: no consumer runs or depends on it.
"""

import argparse
from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tomllib


MAX_INTEGER = 2 ** 53 - 1

SCHEMA_PREFIX = "urn:opentlv:corpus:schema:"
CASE_SCHEMA = SCHEMA_PREFIX + "case"
REGISTRY_SCHEMA = SCHEMA_PREFIX + "registry"
LIFECYCLE_SCHEMA = SCHEMA_PREFIX + "lifecycle"

# Schema identities that a pre-commit hook validates cases against. The cases
# of a format whose payload schema is not listed would pass unvalidated, so its
# registry entry fails until a hook is added.
VALIDATED_SCHEMAS = frozenset({
    CASE_SCHEMA,
    SCHEMA_PREFIX + "fixed",
})

REGISTRY_PATH = "registry.json"
REUSE_PATH = "REUSE.toml"
LOGS = {"conformance": "lifecycle.json", "example": "examples/lifecycle.json"}

CASE_ID = re.compile(r"[a-z][a-z0-9]{0,15}\.[a-z][a-z0-9]{0,15}\.[0-9]{6}")
STANDARD_REF = re.compile(r"urn:opentlv:corpus:standard:([a-z]+)")
SCHEMA_FILE = re.compile(r"schemas/(.+)\.schema\.json")
NUMBERED_IDENTITY = re.compile(r"urn:opentlv:corpus:.*:[0-9]+")
CONFORMANCE_FILE = re.compile(r"(?!examples/)([a-z]+)/cases/(.+)")
EXAMPLE_FILE = re.compile(r"examples/cases/(.+)")
# The only case files that the schema hooks select: <dir>/cases/<name>.json.
CASE_FILE = re.compile(r"[a-z]+/cases/[^/]+\.json")
RELEASE_TAG = re.compile(r"v?(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")

# Member order defined by the contract, by object kind. Domain members, such
# as the Fixed configuration, have no defined order.
ORDER = {
    "case": ("schema", "id", "normative", "informative"),
    "normative": ("standard", "configuration", "input", "assertions"),
    "standard": ("ref", "rules"),
    "assertion": ("key", "request", "clauses", "requires", "expect"),
    "request": ("operation", "strictness", "view"),
    "expect": ("result", "one_of", "basis"),
    "informative": ("title", "description", "tags", "related", "oracle",
                    "provenance"),
    "oracle": ("kind", "rationale", "vector", "review"),
    "vector": ("url", "revision", "license", "item"),
    "review": ("status", "reviewers", "date"),
    "provenance": ("origin", "authors", "license", "source"),
    "source": ("identity", "revision", "path", "original_id"),
    "event": ("seq", "event", "case", "digest", "revised_digest",
              "removed_keys", "replacement", "reason", "detail", "actor",
              "review", "reference"),
    "stable": ("release", "after_seq"),
}

# Lifecycle transitions: event -> states it is permitted from.
TRANSITIONS = {
    "deprecate": {"active"},
    "invalidate": {"active", "deprecated"},
    "reinstate": {"deprecated"},
    "revise": {"active", "deprecated"},
}

# The commit that the change to the release-scoped contract was made from. It
# is the only base with numbered identities that the history check reads.
TRANSITION_PARENT = "cdae3e72d27352200f5e15d0036792328e6eb1a9"


class DocumentError(ValueError):
    """A document that cannot be read under the representation rules."""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


class GitError(RuntimeError):
    """A Git command failed, so a revision cannot be read."""


@dataclass(frozen=True, order=True)
class Finding:
    path: str
    code: str
    message: str

    def __str__(self):
        return f"{self.path}: {self.code}: {self.message}"


@dataclass
class Report:
    findings: list = field(default_factory=list)

    def error(self, path, code, message):
        self.findings.append(Finding(path, code, message))

    def codes(self):
        return sorted({finding.code for finding in self.findings})


# Representation and digest

def parse_json(data, allow_minus_zero=False):
    """Parse bytes under step 1 of the definition digest.

    Rejects a byte order mark, invalid UTF-8, duplicate member names,
    NaN and infinities, numbers with a fraction or an exponent, integers
    outside -(2^53 - 1) through 2^53 - 1, and strings that are not Unicode
    scalar values. Unless allow_minus_zero is set, it also rejects -0,
    which the representation rules forbid in Corpus documents.
    """
    if data.startswith(b"\xef\xbb\xbf"):
        raise DocumentError("json.encoding", "the document starts with a byte order mark")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise DocumentError("json.encoding", f"the document is not UTF-8: {error}") from None

    def members(pairs):
        result = {}
        for name, value in pairs:
            if name in result:
                raise DocumentError("json.duplicate-member", f"duplicate member name {name!r}")
            result[name] = value
        return result

    def constant(name):
        raise DocumentError("json.number", f"{name} is not a JSON number")

    def fraction(token):
        raise DocumentError("json.number", f"the number {token} has a fraction or an exponent")

    def integer(token):
        if token == "-0" and not allow_minus_zero:
            raise DocumentError("json.number", "zero is written with a minus sign")
        try:
            value = int(token)
        except ValueError:
            raise DocumentError("json.number", "an integer is too long") from None
        if abs(value) > MAX_INTEGER:
            raise DocumentError("json.number", f"the integer {token} is outside -(2^53 - 1) through 2^53 - 1")
        return value

    try:
        value = json.loads(text, object_pairs_hook=members, parse_constant=constant,
                           parse_float=fraction, parse_int=integer)
    except json.JSONDecodeError as error:
        raise DocumentError("json.syntax", str(error)) from None
    _check_strings(value)
    return value


def _check_strings(value):
    stack = [value]
    while stack:
        item = stack.pop()
        if isinstance(item, dict):
            strings = item.keys()
            stack.extend(item.values())
        elif isinstance(item, list):
            strings = ()
            stack.extend(item)
        elif isinstance(item, str):
            strings = (item,)
        else:
            continue
        for string in strings:
            try:
                string.encode("utf-8")
            except UnicodeEncodeError:
                raise DocumentError("json.string", "a string contains a lone surrogate") from None


def canonical(value):
    """Serialize a parsed value with the JSON Canonicalization Scheme.

    Only the values that parse_json returns are supported. Numbers are
    integers, so their canonical form is their decimal form.
    """
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, int):
        if abs(value) > MAX_INTEGER:
            raise DocumentError("json.number", f"the integer {value} has no canonical form")
        return str(value)
    if isinstance(value, str):
        # Escapes exactly ", \, and U+0000 through U+001F, using the short
        # forms \b, \t, \n, \f, \r and lowercase \u00xx otherwise.
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, list):
        return "[" + ",".join(canonical(item) for item in value) + "]"
    if isinstance(value, dict):
        names = sorted(value, key=lambda name: name.encode("utf-16-be"))
        return "{" + ",".join(canonical(name) + ":" + canonical(value[name]) for name in names) + "}"
    raise DocumentError("json.number", f"{type(value).__name__} values have no canonical form")


def definition_digest(document):
    """Return the definition digest of a parsed case document."""
    if not isinstance(document, dict) or not {"schema", "id", "normative"} <= document.keys():
        raise DocumentError("case.structure", "the case has no schema, id, or normative member")
    definition = {name: document[name] for name in ("schema", "id", "normative")}
    return "sha256:" + hashlib.sha256(canonical(definition).encode("utf-8")).hexdigest()


# Snapshots

def relevant(path):
    return (path in (REGISTRY_PATH, REUSE_PATH, *LOGS.values())
            or path.startswith(("schemas/", "examples/", "tests/"))
            or CONFORMANCE_FILE.fullmatch(path) is not None)


def git(root, *args, input_bytes=None):
    try:
        result = subprocess.run(("git", *args), cwd=root, input=input_bytes,
                                capture_output=True, check=False)
    except OSError as error:
        raise GitError(f"cannot run git: {error}") from None
    if result.returncode != 0:
        message = result.stderr.decode("utf-8", "replace").strip()
        raise GitError(f"git {' '.join(args)} failed: {message}")
    return result.stdout


@dataclass
class Snapshot:
    """The files of one revision: all paths, and the contents of the relevant ones."""

    label: str
    files: dict
    paths: frozenset

    @classmethod
    def from_files(cls, files, label="snapshot"):
        return cls(label, dict(files), frozenset(files))

    @classmethod
    def from_worktree(cls, root):
        """Tracked and untracked files that Git does not ignore."""
        listed = git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
        paths = {path for path in listed.decode("utf-8").split("\0") if path}
        paths = {path for path in paths if (Path(root) / path).is_file()}
        files = {path: (Path(root) / path).read_bytes() for path in paths if relevant(path)}
        return cls("working tree", files, frozenset(paths))

    @classmethod
    def from_revision(cls, root, revision):
        commit = resolve(root, revision)
        listing = git(root, "ls-tree", "-r", "-z", "--full-tree", commit)
        objects = {}
        paths = set()
        for entry in listing.decode("utf-8").split("\0"):
            if not entry:
                continue
            meta, path = entry.split("\t", 1)
            _, kind, oid = meta.split(" ")
            if kind != "blob":
                continue
            paths.add(path)
            if relevant(path):
                objects[path] = oid
        files = {}
        if objects:
            batch = git(root, "cat-file", "--batch",
                        input_bytes="".join(f"{oid}\n" for oid in objects.values()).encode())
            contents = {}
            offset = 0
            while offset < len(batch):
                header_end = batch.index(b"\n", offset)
                oid, kind, size = batch[offset:header_end].decode().split(" ")
                start = header_end + 1
                contents[oid] = batch[start:start + int(size)]
                offset = start + int(size) + 1
            files = {path: contents[oid] for path, oid in objects.items()}
        return cls(commit, files, frozenset(paths))


def resolve(root, revision):
    if not revision or revision.startswith("-") or set(revision) == {"0"}:
        raise GitError(f"invalid revision {revision!r}")
    return git(root, "rev-parse", "--verify", "--quiet", "--end-of-options",
               f"{revision}^{{commit}}").decode().strip()


def release_tags(root, commit):
    """Release tags of version 1.0.0 or higher that the commit contains."""
    tags = git(root, "tag", "--merged", commit).decode("utf-8").split()
    found = []
    for tag in tags:
        match = RELEASE_TAG.fullmatch(tag)
        if match and int(match[1]) >= 1:
            found.append(tag)
    return sorted(found)


# Loading

@dataclass
class Case:
    path: str
    collection: str
    document: dict
    digest: str

    @property
    def id(self):
        return self.document["id"]

    @property
    def assertions(self):
        return self.document["normative"]["assertions"]

    @property
    def keys(self):
        return [assertion["key"] for assertion in self.assertions]


@dataclass
class Projection:
    state: str = "active"
    digest: str = ""
    replacement: str | None = None
    revisions: list = field(default_factory=list)


class Corpus:
    """The parsed documents of a snapshot."""

    def __init__(self, snapshot, report):
        self.snapshot = snapshot
        self.report = report
        self.registry = self._load(REGISTRY_PATH)
        self.logs = {collection: self._load(path) for collection, path in LOGS.items()}
        self.cases = {"conformance": {}, "example": {}}
        self.case_files = []
        for path in sorted(snapshot.files):
            collection = collection_of(path)
            if collection is None:
                continue
            self.case_files.append(path)
            if not CASE_FILE.fullmatch(path):
                report.error(path, "case.path", "a cases directory holds only <case-id>.json files directly; the schema hooks do not validate this file")
                continue
            document = self._load(path)
            if document is None:
                continue
            try:
                digest = definition_digest(document)
            except DocumentError as error:
                report.error(path, error.code, str(error))
                continue
            except TypeError:
                report.error(path, "case.structure", "the definition cannot be canonicalized")
                continue
            self.cases[collection][path] = Case(path, collection, document, digest)

    def _load(self, path):
        data = self.snapshot.files.get(path)
        if data is None:
            self.report.error(path, "file.missing", "the file does not exist")
            return None
        try:
            return parse_json(data)
        except DocumentError as error:
            self.report.error(path, error.code, str(error))
            return None

    def by_id(self, collection):
        return {case.id: case for case in self.cases[collection].values()
                if isinstance(case.document.get("id"), str)}


def collection_of(path):
    if EXAMPLE_FILE.fullmatch(path):
        return "example"
    if CONFORMANCE_FILE.fullmatch(path):
        return "conformance"
    return None


def guarded(report, path, check, *args):
    """Run a check, reporting a document whose structure it cannot read."""
    try:
        check(*args)
    except (KeyError, TypeError, AttributeError, IndexError, ValueError) as error:
        report.error(path, "structure", f"the document does not have the structure its schema requires ({error!r}); run the schema hooks")


# Collection rules

class Registry:
    """Indexes of a registry document."""

    def __init__(self, document):
        self.document = document
        self.standards = {entry["ref"]: entry for entry in document["standards"]}
        # The requests of each format and rule set, by request key.
        self.requests = {
            (entry["ref"], rules["id"]): {request_key(request): request for request in rules["requests"]}
            for entry in document["standards"] for rules in entry["rules"]}
        self.namespaces = {entry["id"]: entry for entry in document["namespaces"]}
        self.reasons = {entry["id"]: entry for entry in document["reasons"]}
        self.capabilities = {entry["id"] for entry in document["capabilities"]}
        self.licenses = {entry["id"] for entry in document["licenses"]}

    def domain_directory(self, ref):
        return self.standards[ref]["contract"].split("/", 1)[0]

    def leaves(self, request):
        reasons = set(request["reasons"])
        parents = {self.reasons[reason].get("parent") for reason in reasons if reason in self.reasons}
        return reasons - parents


def check_snapshot(snapshot, validated_schemas=VALIDATED_SCHEMAS):
    """Check every collection rule of a snapshot and return the report."""
    report = Report()
    corpus = Corpus(snapshot, report)
    if check_layout(corpus, report):
        # A snapshot with another layout is rejected as a whole.
        report.findings.sort()
        return report, corpus
    registry = None
    if corpus.registry is not None:
        try:
            check_registry(corpus, report, validated_schemas)
            registry = Registry(corpus.registry)
        except (KeyError, TypeError, AttributeError, IndexError, ValueError) as error:
            report.error(REGISTRY_PATH, "structure", f"the registry does not have the structure its schema requires ({error!r}); run the schema hooks")
    reuse = reuse_licenses(snapshot, report)
    if registry is not None:
        check_cases(corpus, registry, reuse, report)
        for collection in LOGS:
            if corpus.logs[collection] is not None:
                guarded(report, LOGS[collection], check_log, corpus, registry, collection, report)
        check_fixtures(snapshot, registry, report)
    report.findings.sort()
    return report, corpus


def member(value, *names):
    """Return a nested member, or None if the document does not have it."""
    for name in names:
        value = value.get(name) if isinstance(value, dict) else None
    return value


def entries(value, name):
    """Return the objects in a list member of a document."""
    items = member(value, name)
    return [item for item in items if isinstance(item, dict)] if isinstance(items, list) else []


def check_layout(corpus, report):
    """Find the numbered identities and schema files of another layout.

    Returns whether there is a finding. A file that cannot be parsed is
    already reported and never decides the layout.
    """
    before = len(report.findings)
    # Each identity in the snapshot: its file, its value, and the identity that
    # the file must have there, or None if the registry decides that.
    found = []
    if corpus.registry is not None:
        found.append((REGISTRY_PATH, member(corpus.registry, "schema"), REGISTRY_SCHEMA))
    formats = set()
    for entry in entries(corpus.registry, "standards"):
        ref = member(entry, "ref")
        match = STANDARD_REF.fullmatch(ref) if isinstance(ref, str) else None
        payload = member(entry, "payload_schema")
        found.append((REGISTRY_PATH, ref, None))
        if match:
            formats.add(match[1])
            found.append((REGISTRY_PATH, payload, SCHEMA_PREFIX + match[1]))
        else:
            found.append((REGISTRY_PATH, payload, None))
    for entry in entries(corpus.registry, "namespaces"):
        found += [(REGISTRY_PATH, member(pair, "ref"), None) for pair in entries(entry, "standards")]
    for collection, path in LOGS.items():
        if corpus.logs[collection] is not None:
            found.append((path, member(corpus.logs[collection], "schema"), LIFECYCLE_SCHEMA))
        for case in corpus.cases[collection].values():
            found.append((case.path, member(case.document, "schema"), CASE_SCHEMA))
            found.append((case.path, member(case.document, "normative", "standard", "ref"), None))

    names = {"case", "registry", "lifecycle"} | formats
    for path in sorted(corpus.snapshot.files):
        match = SCHEMA_FILE.fullmatch(path)
        if match is None:
            continue
        if match[1] in names:
            try:
                identity = member(parse_json(corpus.snapshot.files[path]), "$id")
            except DocumentError as error:
                report.error(path, error.code, str(error))
                continue
            found.append((path, identity, SCHEMA_PREFIX + match[1]))
        elif corpus.registry is not None:
            report.error(path, "snapshot.schema-files", "schemas/ holds only case, registry, lifecycle, and one payload schema for each registered format")
    for name in sorted(names):
        path = f"schemas/{name}.schema.json"
        if path not in corpus.snapshot.files:
            report.error(path, "snapshot.schema-files", "the required schema file does not exist")

    # One finding for each wrong value of a kind of file, not one for each case.
    wrong = {}
    for path, value, expected in found:
        if isinstance(value, str) and NUMBERED_IDENTITY.fullmatch(value):
            code, text = "snapshot.numbered-identity", f"{json.dumps(value)} has a number. This snapshot has the numbered layout or mixes both. Use a release-scoped snapshot, or the older tools that were released for this one."
        elif expected is not None and value != expected:
            code, text = "snapshot.identity-mismatch", f"{json.dumps(value)} must be {json.dumps(expected)} in this file"
        else:
            continue
        paths = wrong.setdefault((code, text, path.rpartition("/")[0]), [])
        if path not in paths[-1:]:
            paths.append(path)
    for (code, text, _), paths in wrong.items():
        others = len(set(paths)) - 1
        report.error(paths[0], code, text + (f" The same value is in {others} more files." if others else ""))
    return len(report.findings) > before


def check_registry(corpus, report, validated_schemas):
    document = corpus.registry
    path = REGISTRY_PATH
    for member, name in (("standards", "ref"), ("namespaces", "id"), ("reasons", "id"),
                         ("capabilities", "id"), ("licenses", "id")):
        for duplicate in duplicates(entry[name] for entry in document[member]):
            report.error(path, "registry.duplicate", f"{member} lists {duplicate!r} more than once")
    reasons = {entry["id"]: entry for entry in document["reasons"]}
    for reason_id, entry in reasons.items():
        parent, _, _ = reason_id.rpartition(".")
        if parent:
            if entry.get("parent") != parent:
                report.error(path, "registry.reason-parent", f"reason {reason_id!r} must have the parent {parent!r}")
            elif parent not in reasons:
                report.error(path, "registry.reason-parent", f"the parent of reason {reason_id!r} is not registered")
        elif "parent" in entry:
            report.error(path, "registry.reason-parent", f"the root reason {reason_id!r} has a parent")
    capabilities = {entry["id"] for entry in document["capabilities"]}
    registered = set()
    for entry in document["standards"]:
        ref = entry["ref"]
        match = STANDARD_REF.fullmatch(ref)
        if match is None:
            report.error(path, "registry.standard", f"{ref!r} is not a standard reference")
            continue
        if entry["payload_schema"] not in validated_schemas:
            report.error(path, "schema.unvalidated", f"no pre-commit hook validates cases against {entry['payload_schema']}")
        if entry["contract"].split("/", 1)[0] != match[1]:
            report.error(path, "registry.contract", f"the contract of {ref} is not in the {match[1]}/ directory")
        elif entry["contract"] not in corpus.snapshot.paths:
            report.error(path, "registry.contract", f"the contract {entry['contract']} of {ref} does not exist")
        for duplicate in duplicates(rules["id"] for rules in entry["rules"]):
            report.error(path, "registry.duplicate", f"{ref} lists the rule set {duplicate!r} more than once")
        for rules in entry["rules"]:
            registered.add((ref, rules["id"]))
            for duplicate in duplicates(request_key(request) for request in rules["requests"]):
                report.error(path, "registry.duplicate", f"{ref} {rules['id']} lists the request {duplicate} more than once")
            for request in rules["requests"]:
                check_request(request, f"{ref} {rules['id']} {request_key(request)}", reasons, capabilities, report)
    for entry in document["namespaces"]:
        for duplicate in duplicates((pair["ref"], pair["rules"]) for pair in entry["standards"]):
            report.error(path, "registry.duplicate", f"namespace {entry['id']} permits {duplicate} more than once")
        for pair in entry["standards"]:
            if (pair["ref"], pair["rules"]) not in registered:
                report.error(path, "registry.namespace", f"namespace {entry['id']} permits the unregistered standard {pair['ref']} {pair['rules']}")


def check_request(request, name, reasons, capabilities, report):
    """Check the lists of one registered request."""
    path = REGISTRY_PATH
    for listed in ("clauses", "reasons", "capabilities"):
        for duplicate in duplicates(request[listed]):
            report.error(path, "registry.duplicate", f"{name} {listed} lists {duplicate!r} more than once")
    for reason in request["reasons"]:
        if reason not in reasons:
            report.error(path, "registry.reason", f"{name} lists the unregistered reason {reason!r}")
            continue
        parent = reasons[reason].get("parent")
        if parent is not None and parent not in request["reasons"]:
            report.error(path, "registry.reason", f"{name} lists {reason!r} without its parent {parent!r}")
    for capability in request["capabilities"]:
        if capability not in capabilities:
            report.error(path, "registry.capability", f"{name} lists the unregistered capability {capability!r}")


def reuse_licenses(snapshot, report):
    """Map each exact path in REUSE.toml to its license identifiers."""
    data = snapshot.files.get(REUSE_PATH)
    if data is None:
        return {}
    try:
        document = tomllib.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        report.error(REUSE_PATH, "reuse.syntax", f"REUSE.toml cannot be read: {error}")
        return {}
    licenses = {}
    for annotation in document.get("annotations", []):
        paths = annotation.get("path", [])
        paths = [paths] if isinstance(paths, str) else paths
        for path in paths:
            licenses.setdefault(path, set()).add(annotation.get("SPDX-License-Identifier"))
    return licenses


def check_cases(corpus, registry, reuse, report):
    seen = {}
    for collection in ("conformance", "example"):
        for case in corpus.cases[collection].values():
            case_id = case.document.get("id")
            if isinstance(case_id, str):
                seen.setdefault(case_id, []).append(case.path)
    for case_id, paths in sorted(seen.items()):
        for path in paths[1:]:
            report.error(path, "case.duplicate-id", f"the ID {case_id} is also used by {paths[0]}")
    removed = {collection: removed_keys(corpus.logs[collection]) for collection in LOGS}
    for collection in ("conformance", "example"):
        ids = corpus.by_id(collection)
        for case in corpus.cases[collection].values():
            guarded(report, case.path, check_case, case, registry, ids, removed[collection],
                    reuse, report)


def incomplete_fixed_element(normative):
    """Return the offset of the element in which a Fixed TLV input ends.

    Returns None when the input is a complete sequence. The result depends
    only on the configuration and the octets, never on the queried tag or an
    expected result, and the whole input is read.
    """
    tag, length = normative["configuration"]["tag"], normative["configuration"]["length"]
    for width in (tag["width"], length["width"]):
        if not 1 <= width <= 8:
            raise ValueError(f"the field width {width} is outside 1 through 8")
    byte_order = {"big-endian": "big", "little-endian": "little"}[length["byte_order"]]
    octets = bytes.fromhex(normative["input"]["octets"])
    offset = 0
    while offset < len(octets):
        value = offset + tag["width"] + length["width"]
        if value > len(octets):
            return offset
        declared = int.from_bytes(octets[offset + tag["width"]:value], byte_order)
        if declared > len(octets) - value:
            return offset
        offset = value + declared
    return None


# The format, rule set, operation, and strictness of the requests whose contract
# guarantees a complete input, with the function that finds an incomplete
# element. A payload schema cannot decide this. Other requests can have an
# incomplete input, but not in a case that also has a request listed here.
COMPLETE_INPUT = {
    ("urn:opentlv:corpus:standard:fixed", "flat", "decode", "valid-input"): incomplete_fixed_element,
    ("urn:opentlv:corpus:standard:fixed", "flat", "lookup", "valid-input"): incomplete_fixed_element,
}


def unrepresentable_fixed_element(normative):
    """Return the index and the field of the first element that does not fit.

    Returns None when the configured fields can hold the tag and the value
    length of every element of a Fixed TLV sequence. The result depends only on
    the configuration and the elements, never on an expected result.
    """
    greatest = {}
    for field in ("tag", "length"):
        width = normative["configuration"][field]["width"]
        if not 1 <= width <= 8:
            raise ValueError(f"the field width {width} is outside 1 through 8")
        greatest[field] = 256 ** width - 1
    for index, element in enumerate(normative["input"]["elements"]):
        if int.from_bytes(bytes.fromhex(element["tag"]), "big") > greatest["tag"]:
            return index, "tag"
        if len(bytes.fromhex(element["value"])) > greatest["length"]:
            return index, "length"
    return None


# The same for the requests whose contract guarantees that every tag and value
# length fits its field, with the function that finds an element that does not.
# The payload schema decides this only for some length widths.
REPRESENTABLE_INPUT = {
    ("urn:opentlv:corpus:standard:fixed", "flat", "encode", "valid-input"): unrepresentable_fixed_element,
}


def removed_keys(log):
    removed = {}
    if not isinstance(log, dict) or not isinstance(log.get("events"), list):
        return removed
    for event in log["events"]:
        if isinstance(event, dict) and event.get("event") == "revise":
            removed.setdefault(event.get("case"), set()).update(event.get("removed_keys", []))
    return removed


def check_case(case, registry, ids, removed, reuse, report):
    path, document = case.path, case.document
    check_order(report, path, document, "case")
    case_id = document["id"]
    name = path.rsplit("/", 1)[1]
    if name != f"{case_id}.json":
        report.error(path, "case.path", f"the file name does not match the ID {case_id}")
    namespace_id, _, serial = case_id.rpartition(".")
    normative = document["normative"]
    standard = normative["standard"]
    ref, rules = standard["ref"], standard["rules"]
    namespace = registry.namespaces.get(namespace_id)
    if namespace is None:
        report.error(path, "case.namespace", f"the namespace {namespace_id} is not registered")
    else:
        if namespace["collection"] != case.collection:
            report.error(path, "case.namespace", f"the namespace {namespace_id} belongs to the {namespace['collection']} collection, not the {case.collection} collection")
        if {"ref": ref, "rules": rules} not in namespace["standards"]:
            report.error(path, "case.namespace", f"the namespace {namespace_id} does not permit {ref} {rules}")
        if int(serial) > namespace["highest_serial"]:
            report.error(path, "case.serial", f"the serial {serial} is above the highest allocated serial {namespace['highest_serial']} of {namespace_id}")
    if ref not in registry.standards:
        report.error(path, "case.standard", f"the standard {ref} is not registered")
    else:
        if case.collection == "conformance":
            domain = CONFORMANCE_FILE.fullmatch(path)[1]
            if domain != registry.domain_directory(ref):
                report.error(path, "case.path", f"a case of {ref} belongs in {registry.domain_directory(ref)}/cases/")
        if (ref, rules) not in registry.requests:
            report.error(path, "case.standard", f"{ref} does not register the rule set {rules!r}")
        else:
            check_assertions(case, registry, f"{ref} {rules}", registry.requests[ref, rules], report)
    for duplicate in duplicates(case.keys):
        report.error(path, "case.duplicate-key", f"the assertion key {duplicate!r} is used more than once")
    for duplicate in duplicates((request_key(assertion["request"]), frozenset(assertion.get("requires", [])))
                                for assertion in case.assertions):
        report.error(path, "case.redundant-assertion", f"two assertions have the request {duplicate[0]} and the same requires")
    for key in sorted(set(case.keys) & removed.get(case_id, set())):
        report.error(path, "case.removed-key", f"the assertion key {key!r} was removed by a revision and is never used again")
    informative = document["informative"]
    check_ascending(report, path, "tags", informative["tags"])
    related = informative.get("related", [])
    check_ascending(report, path, "related", related)
    for other in related:
        if other == case_id:
            report.error(path, "case.related", "the case lists itself in related")
        elif other not in ids:
            report.error(path, "case.related", f"the related case {other} is not in the {case.collection} collection")
    provenance = informative["provenance"]
    review = informative["oracle"]["review"]
    for member, identities in (("authors", provenance["authors"]), ("reviewers", review["reviewers"])):
        for duplicate in duplicates(identity.lower() for identity in identities):
            report.error(path, "case.identity", f"{member} lists {duplicate!r} more than once, ignoring case")
    authors = {author.lower() for author in provenance["authors"]}
    independent = [reviewer for reviewer in review["reviewers"] if reviewer.lower() not in authors]
    if review["status"] == "peer-reviewed" and not independent:
        report.error(path, "case.review", "a peer-reviewed oracle needs a reviewer who is not an author")
    if review["status"] == "self-reviewed" and independent:
        report.error(path, "case.review", f"a self-reviewed oracle has a reviewer who is not an author: {', '.join(independent)}")
    licenses = [provenance["license"]]
    if "vector" in informative["oracle"]:
        licenses.append(informative["oracle"]["vector"]["license"])
    for license_id in licenses:
        if license_id not in registry.licenses:
            report.error(path, "case.license", f"the license {license_id} is not eligible in the registry")
    annotated = reuse.get(path)
    if annotated is None:
        report.error(path, "case.reuse", "REUSE.toml has no annotation for this exact path")
    elif annotated != {provenance["license"]}:
        report.error(path, "case.reuse", f"the provenance license {provenance['license']} does not match the REUSE license {', '.join(sorted(map(str, annotated)))}")
    # Last, because an unreadable input ends the checks of the case.
    guarantees = sorted({(assertion["request"]["operation"], assertion["request"]["strictness"])
                         for assertion in case.assertions})
    for operation, strictness in guarantees:
        descriptor = (ref, rules, operation, strictness)
        incomplete_element = COMPLETE_INPUT.get(descriptor)
        offset = incomplete_element(normative) if incomplete_element else None
        if offset is not None:
            report.error(path, "case.incomplete-input", f"{operation} {strictness} guarantees a complete input, but the input ends inside the element at offset {offset}")
        unrepresentable_element = REPRESENTABLE_INPUT.get(descriptor)
        unrepresentable = unrepresentable_element(normative) if unrepresentable_element else None
        if unrepresentable is not None:
            index, field = unrepresentable
            report.error(path, "case.unrepresentable-input", f"{operation} {strictness} guarantees that every tag and length fits its field, but the {field} of the element at index {index} does not")


def check_assertions(case, registry, standard, requests, report):
    """Check each assertion against the lists of its own request."""
    for assertion in case.assertions:
        key, asked = assertion["key"], request_key(assertion["request"])
        request = requests.get(asked)
        if request is None:
            report.error(case.path, "case.request", f"assertion {key}: {standard} does not register the request {asked}")
            continue
        for clause in assertion["clauses"]:
            if clause not in request["clauses"]:
                report.error(case.path, "case.clause", f"assertion {key}: {asked} does not register the clause {clause!r}")
        for capability in assertion.get("requires", []):
            if capability not in request["capabilities"]:
                report.error(case.path, "case.capability", f"assertion {key}: {asked} does not register the capability {capability!r}")
        leaves = registry.leaves(request)
        expect = assertion["expect"]
        results = [expect["result"]] if "result" in expect else expect["one_of"]
        for result in results:
            if result["outcome"] == "reject" and result["reason"] not in leaves:
                report.error(case.path, "case.reason", f"assertion {key}: {result['reason']!r} is not a leaf reason of {asked}")


def check_log(corpus, registry, collection, report):
    path = LOGS[collection]
    log = corpus.logs[collection]
    if log["collection"] != collection:
        report.error(path, "lifecycle.collection", f"the log of the {collection} collection names the {log['collection']} collection")
    if "stable" in log:
        check_order(report, path, log["stable"], "stable", "lifecycle.member-order")
    cases = corpus.by_id(collection)
    events = log["events"]
    for index, event in enumerate(events, 1):
        check_order(report, path, event, "event", "lifecycle.member-order")
        if event["seq"] != index:
            report.error(path, "lifecycle.seq", f"event {index} has seq {event['seq']}; seq values are contiguous from 1")
        if "removed_keys" in event:
            check_ascending(report, path, f"event {event['seq']} removed_keys", event["removed_keys"])
        review = event["review"]
        for duplicate in duplicates(reviewer.lower() for reviewer in review["reviewers"]):
            report.error(path, "lifecycle.identity", f"event {event['seq']} lists the reviewer {duplicate!r} more than once, ignoring case")
        independent = [r for r in review["reviewers"] if r.lower() != event["actor"].lower()]
        if review["status"] == "peer-reviewed" and not independent:
            report.error(path, "lifecycle.review", f"event {event['seq']} is peer-reviewed but has no reviewer other than its actor")
        if review["status"] == "self-reviewed" and independent:
            report.error(path, "lifecycle.review", f"event {event['seq']} is self-reviewed but has a reviewer other than its actor")
    projections = project(events, cases, path, report, log.get("stable"))
    for case_id, case in sorted(cases.items()):
        projection = projections.get(case_id)
        if projection is not None and projection.digest != case.digest:
            report.error(case.path, "lifecycle.digest", f"the case's digest {case.digest} differs from the digest {projection.digest} that the lifecycle log projects")
    if "stable" in log:
        last = events[-1]["seq"] if events else 0
        if log["stable"]["after_seq"] > last:
            report.error(path, "lifecycle.stable", f"stable.after_seq {log['stable']['after_seq']} is after the last event {last}")


def project(events, cases, path, report, stable=None):
    """Project the state of every case from a log, reporting rule violations."""
    projections = {case_id: Projection(digest=case.digest) for case_id, case in cases.items()}
    started = set()
    boundary = stable["after_seq"] if stable else None
    for event in events:
        seq, kind, case_id = event["seq"], event["event"], event["case"]
        where = f"event {seq} ({kind} {case_id})"
        if case_id not in projections:
            report.error(path, "lifecycle.case", f"{where}: the case is not in this collection")
            continue
        projection = projections[case_id]
        if case_id not in started:
            started.add(case_id)
            projection.digest = event["digest"]
        elif event["digest"] != projection.digest:
            report.error(path, "lifecycle.digest", f"{where}: digest {event['digest']} is not the case's current digest {projection.digest}")
        # An invalid case never changes, except for its representation.
        migrates = kind == "revise" and event["reason"] == "migration"
        if projection.state not in TRANSITIONS[kind] and not (migrates and projection.state == "invalid"):
            report.error(path, "lifecycle.transition", f"{where}: not permitted from the {projection.state} state")
            continue
        replacement = event.get("replacement")
        if replacement is not None:
            target = projections.get(replacement)
            if replacement == case_id:
                report.error(path, "lifecycle.replacement", f"{where}: a case cannot replace itself")
            elif target is None:
                report.error(path, "lifecycle.replacement", f"{where}: the replacement {replacement} is not in this collection")
            elif target.state != "active":
                report.error(path, "lifecycle.replacement", f"{where}: the replacement {replacement} is {target.state}, not active")
        if kind == "deprecate":
            projection.state, projection.replacement = "deprecated", replacement
        elif kind == "invalidate":
            projection.state, projection.replacement = "invalid", replacement
        elif kind == "reinstate":
            projection.state, projection.replacement = "active", None
        else:
            if event["reason"] == "correction" and boundary is not None and seq > boundary:
                report.error(path, "lifecycle.stable", f"{where}: a correction is not permitted after the phase boundary at seq {boundary}")
            if event["revised_digest"] == event["digest"]:
                report.error(path, "lifecycle.digest", f"{where}: the revised digest equals the digest")
            projection.revisions.append((projection.digest, event["reason"]))
            projection.digest = event["revised_digest"]
        cycle = replacement_cycle(projections, case_id)
        if cycle:
            report.error(path, "lifecycle.cycle", f"{where}: following replacements leads back to {case_id}: {' -> '.join(cycle)}")
    return projections


def replacement_cycle(projections, start):
    chain = [start]
    current = projections[start].replacement
    while current is not None and current in projections:
        chain.append(current)
        if current == start:
            return chain
        if chain.count(current) > 1:
            return None
        current = projections[current].replacement
    return None


def check_fixtures(snapshot, registry, report):
    """Schema fixtures never name a case of a conformance namespace."""
    conformance = {namespace_id for namespace_id, entry in registry.namespaces.items()
                   if entry["collection"] == "conformance"}
    for path in sorted(snapshot.files):
        if not (path.startswith("tests/") and path.endswith(".json")):
            continue
        try:
            document = json.loads(snapshot.files[path])
        except (ValueError, UnicodeDecodeError):
            continue  # check-json reports unreadable files.
        for string in sorted(strings(document)):
            if CASE_ID.fullmatch(string) and string.rpartition(".")[0] in conformance:
                report.error(path, "fixture.conformance-reference", f"the fixture names the conformance case ID {string}")


def strings(value):
    found = set()
    stack = [value]
    while stack:
        item = stack.pop()
        if isinstance(item, dict):
            found.update(item.keys())
            stack.extend(item.values())
        elif isinstance(item, list):
            stack.extend(item)
        elif isinstance(item, str):
            found.add(item)
    return found


def check_order(report, path, value, kind, code="case.member-order"):
    """Report members that are not in the order the contract defines."""
    if not isinstance(value, dict):
        return
    order = ORDER[kind]
    positions = [order.index(name) for name in value if name in order]
    if positions != sorted(positions):
        expected = [name for name in order if name in value]
        report.error(path, code, f"{kind} members must be in the order {', '.join(expected)}")
    children = {
        "case": (("normative", "normative"), ("informative", "informative")),
        "normative": (("standard", "standard"),),
        "informative": (("oracle", "oracle"), ("provenance", "provenance")),
        "oracle": (("vector", "vector"), ("review", "review")),
        "provenance": (("source", "source"),),
        "event": (("review", "review"),),
    }.get(kind, ())
    for name, child in children:
        check_order(report, path, value.get(name), child, code)
    if kind == "normative" and isinstance(value.get("assertions"), list):
        for assertion in value["assertions"]:
            check_order(report, path, assertion, "assertion", code)
            if isinstance(assertion, dict):
                check_order(report, path, assertion.get("request"), "request", code)
                check_order(report, path, assertion.get("expect"), "expect", code)


def check_ascending(report, path, member, values):
    for before, after in zip(values, values[1:]):
        if not before < after:
            report.error(path, "order.ascending", f"{member} must be distinct and in ascending order: {before!r} is not before {after!r}")
            return


def duplicates(values):
    seen = set()
    found = []
    for value in values:
        if value in seen and value not in found:
            found.append(value)
        seen.add(value)
    return found


def request_key(request):
    return f"{request['operation']}/{request['strictness']}/{request['view']}"


# History rules

def check_history(base, head, base_release_tags=()):
    """Compare the conformance collection of head with its trusted base."""
    report = Report()
    base_report = Report()
    old = Corpus(base, base_report)
    new = Corpus(head, Report())
    if check_layout(new, report):
        report.findings.sort()
        return report
    unreadable = [finding for finding in base_report.findings
                  if collection_of(finding.path) == "conformance"
                  or finding.path in (REGISTRY_PATH, LOGS["conformance"])]
    for finding in unreadable:
        report.error(finding.path, "history.base", f"the base revision {base.label} cannot be read: {finding.message}")
    if unreadable or new.registry is None or new.logs["conformance"] is None:
        report.findings.sort()
        return report
    layout = Report()
    if check_layout(old, layout) and base.label != TRANSITION_PARENT:
        for finding in layout.findings:
            report.error(finding.path, "history.base", f"the base revision {base.label} has another layout: {finding.message}")
        report.findings.sort()
        return report
    try:
        if layout.findings:
            compare_transition(old, new, report)
        else:
            compare(old, new, report, base_release_tags)
    except (KeyError, TypeError, AttributeError, IndexError, ValueError) as error:
        report.error("(history)", "history.structure", f"the revisions cannot be compared ({error!r}); fix the collection findings first")
    report.findings.sort()
    return report


def compare(old, new, report, base_release_tags):
    old_cases, new_cases = old.by_id("conformance"), new.by_id("conformance")
    old_log, new_log = old.logs["conformance"], new.logs["conformance"]
    log_path = LOGS["conformance"]
    old_events, new_events = old_log["events"], new_log["events"]

    # Append-only log and the phase boundary.
    if new_log["collection"] != old_log["collection"]:
        report.error(log_path, "history.log", "the collection of the log changed")
    if canonical(new_events[:len(old_events)]) != canonical(old_events):
        report.error(log_path, "history.log", "existing events were changed, removed, or reordered; events are append-only")
    appended = new_events[len(old_events):]
    if "stable" in old_log:
        if new_log.get("stable") != old_log["stable"]:
            report.error(log_path, "history.stable", "stable never changes once present")
    elif "stable" in new_log:
        last = old_events[-1]["seq"] if old_events else 0
        if appended:
            report.error(log_path, "history.stable", "the change that adds stable appends no events")
        if new_log["stable"]["after_seq"] != last:
            report.error(log_path, "history.stable", f"stable.after_seq must be the last seq of the base log, {last}")
        if base_release_tags:
            report.error(log_path, "history.stable", f"a release tag of 1.0.0 or higher precedes the phase boundary: {', '.join(base_release_tags)}")

    # The first event of a case that the base log does not name is bound to
    # the case's definition in the base, or, for a new case, in the head.
    # Only the base and the head are known definitions, so a revise event
    # needs a definition change between them.
    named = {event["case"] for event in old_events}
    first = {}
    for event in appended:
        first.setdefault(event["case"], event)
    for case_id, event in sorted(first.items()):
        if case_id in named:
            continue
        known = old_cases.get(case_id) or new_cases.get(case_id)
        if known is not None and event["digest"] != known.digest:
            origin = "base" if case_id in old_cases else "head"
            report.error(log_path, "history.digest", f"event {event['seq']} ({event['event']} {case_id}): digest {event['digest']} is not the case's {origin} definition {known.digest}")
    for case_id in sorted(set(new_cases) - set(old_cases)):
        if any(event["event"] == "revise" and event["case"] == case_id for event in appended):
            report.error(log_path, "history.revision", f"the case {case_id} is new in this change, so it has no earlier definition to revise")

    # Cases: no deletion, recorded revisions, invalid cases unchanged.
    old_states = project(old_events, old_cases, log_path, Report(), old_log.get("stable"))
    for case_id, case in sorted(old_cases.items()):
        current = new_cases.get(case_id)
        if current is None:
            report.error(case.path, "history.deleted", f"the conformance case {case_id} was removed; cases are never deleted")
            continue
        revisions = [event for event in appended
                     if event["event"] == "revise" and event["case"] == case_id]
        migrated = bool(revisions) and all(event["reason"] == "migration" for event in revisions)
        if old_states[case_id].state == "invalid":
            unchanged = (("informative",) if migrated else ("schema", "id", "normative", "informative"))
            if any(canonical(current.document[name]) != canonical(case.document[name]) for name in unchanged):
                report.error(current.path, "history.invalid-changed", f"the invalid case {case_id} changed; only a migration can change its representation")
                continue
        if current.digest == case.digest:
            if revisions:
                report.error(log_path, "history.revision", f"the change records a revision of {case_id}, but its definition {case.digest} is unchanged")
            continue
        if not revisions:
            report.error(current.path, "history.unrecorded-revision", f"the definition of {case_id} changed from {case.digest} to {current.digest} without a revise event")
            continue
        removed = sorted(set(case.keys) - set(current.keys))
        listed = sorted({key for event in revisions for key in event.get("removed_keys", [])})
        if listed != removed:
            report.error(log_path, "history.removed-keys", f"the revise events of {case_id} list the removed keys {listed}, but the revision removes {removed}")
        if migrated:
            check_migration(old, new, case, current, report)

    # Allocation and namespaces.
    old_registry, new_registry = Registry(old.registry), Registry(new.registry)
    added = {}
    for case_id in sorted(set(new_cases) - set(old_cases)):
        added.setdefault(case_id.rpartition(".")[0], []).append(int(case_id[-6:]))
    for namespace_id, entry in sorted(new_registry.namespaces.items()):
        before = old_registry.namespaces.get(namespace_id)
        highest = before["highest_serial"] if before else 0
        serials = added.pop(namespace_id, [])
        if entry["collection"] != "conformance":
            continue
        if before is not None and before["status"] == "closed" and serials:
            report.error(REGISTRY_PATH, "history.namespace-closed", f"the closed namespace {namespace_id} allocated serials {serials}")
            continue
        expected = list(range(highest + 1, highest + len(serials) + 1))
        if serials != expected:
            report.error(REGISTRY_PATH, "history.allocation", f"new cases of {namespace_id} must use the next serials {expected}, not {serials}")
        if entry["highest_serial"] != highest + len(serials):
            report.error(REGISTRY_PATH, "history.allocation", f"the highest serial of {namespace_id} must be {highest + len(serials)}, not {entry['highest_serial']}")
    for namespace_id, serials in sorted(added.items()):
        report.error(REGISTRY_PATH, "history.allocation", f"new cases use the unregistered namespace {namespace_id}")

    compare_registry(old_registry, new_registry, report)


def check_migration(old, new, before, after, report):
    """Check what can be compared of a change of representation only."""
    def meaning(case):
        standard = case.document["normative"]["standard"]
        return [standard["ref"], standard["rules"],
                [[item["key"], item["request"], item["clauses"], item.get("requires", [])]
                 for item in case.assertions]]

    name = STANDARD_REF.fullmatch(before.document["normative"]["standard"]["ref"])[1]
    schemas = [f"schemas/{schema}.schema.json" for schema in ("case", name)]
    if all(canonical(parse_json(old.snapshot.files[path])) == canonical(parse_json(new.snapshot.files[path]))
           for path in schemas):
        report.error(after.path, "history.migration", f"a migration of {before.id} needs a change of {' or '.join(schemas)}")
    if canonical(meaning(before)) != canonical(meaning(after)):
        report.error(after.path, "history.migration", f"a migration of {before.id} keeps the format, the rule set, and the keys, order, requests, clauses, and capabilities of its assertions")


def compare_registry(old, new, report):
    path = REGISTRY_PATH
    for ref, entry in sorted(old.standards.items()):
        current = new.standards.get(ref)
        if current is None:
            report.error(path, "history.registry-removed", f"the standard {ref} was removed")
            continue
        for name in ("contract", "payload_schema"):
            if current[name] != entry[name]:
                report.error(path, "history.registry-changed", f"{name} of {ref} changed")
    for (ref, rules), requests in sorted(old.requests.items()):
        if ref not in new.standards:
            continue
        if (ref, rules) not in new.requests:
            report.error(path, "history.registry-removed", f"the rule set {rules} of {ref} was removed")
            continue
        for key, request in sorted(requests.items()):
            current = new.requests[ref, rules].get(key)
            if current is None:
                report.error(path, "history.registry-removed", f"the request {key} of {ref} {rules} was removed")
            elif canonical(current) != canonical(request):
                report.error(path, "history.registry-changed", f"the request {key} of {ref} {rules} changed; the lists of a registered request never change")
    for namespace_id, entry in sorted(old.namespaces.items()):
        current = new.namespaces.get(namespace_id)
        if current is None:
            report.error(path, "history.registry-removed", f"the namespace {namespace_id} was removed")
            continue
        if entry["status"] == "closed" and canonical(current) != canonical(entry):
            report.error(path, "history.namespace-closed", f"the closed namespace {namespace_id} changed")
            continue
        for member in ("collection", "purpose"):
            if current[member] != entry[member]:
                report.error(path, "history.registry-changed", f"{member} of the namespace {namespace_id} changed")
        if any(pair not in current["standards"] for pair in entry["standards"]):
            report.error(path, "history.registry-changed", f"the standards of the namespace {namespace_id} only grow")
        if current["highest_serial"] < entry["highest_serial"]:
            report.error(path, "history.allocation", f"the highest serial of {namespace_id} decreased from {entry['highest_serial']} to {current['highest_serial']}")
    for reason_id, entry in sorted(old.reasons.items()):
        current = new.reasons.get(reason_id)
        if current is None:
            report.error(path, "history.registry-removed", f"the reason {reason_id} was removed")
        elif current.get("parent") != entry.get("parent"):
            report.error(path, "history.registry-changed", f"the parent of the reason {reason_id} changed")
    for member, old_ids, new_ids in (("capability", old.capabilities, new.capabilities),
                                     ("license", old.licenses, new.licenses)):
        for identity in sorted(old_ids - new_ids):
            report.error(path, "history.registry-removed", f"the {member} {identity} was removed")


# Transition to the release-scoped contract
#
# This section is used only for the base TRANSITION_PARENT, and nothing else
# reads the numbered layout. It can be removed after the transition is on main.
# See docs/release-scoped-contract.md#transition.

def unnumbered(identity):
    return identity.rpartition(":")[0]


def transform_case(document):
    """Return a case of the parent with identities without numbers."""
    normative = document["normative"]
    standard = {**normative["standard"], "ref": unnumbered(normative["standard"]["ref"])}
    return {**document, "schema": unnumbered(document["schema"]),
            "normative": {**normative, "standard": standard}}


def transform_registry(document):
    """Return the registry of the parent with one entry for each format.

    Each request receives the lists of the edition that registered it.
    """
    formats = {}
    for edition in document["standards"]:
        ref = unnumbered(edition["ref"])
        entry = formats.setdefault(ref, {
            "ref": ref, "contract": edition["contract"],
            "payload_schema": unnumbered(edition["payload_schema"]), "rules": {}})
        lists = {name: edition[name] for name in ("clauses", "reasons", "capabilities")}
        for rules in edition["rules"]:
            entry["rules"].setdefault(rules, []).extend({**request, **lists} for request in edition["requests"])
    namespaces = []
    for entry in document["namespaces"]:
        pairs = {(unnumbered(pair["ref"]), pair["rules"]): None for pair in entry["standards"]}
        namespaces.append({**entry, "standards": [{"ref": ref, "rules": rules} for ref, rules in pairs]})
    return {**document, "schema": unnumbered(document["schema"]), "namespaces": namespaces,
            "standards": [{**entry, "rules": [{"id": rules, "requests": requests}
                                              for rules, requests in entry["rules"].items()]}
                          for entry in formats.values()]}


def without_order(registry):
    """Return a registry without titles, and with requests in a fixed order."""
    standards = [{**{name: value for name, value in entry.items() if name != "title"},
                  "rules": [{**rules, "requests": sorted(rules["requests"], key=request_key)}
                            for rules in entry["rules"]]}
                 for entry in registry["standards"]]
    return {**registry, "standards": standards}


def compare_transition(old, new, report):
    """Permit only the defined change of representation from the parent."""
    if canonical(without_order(new.registry)) != canonical(without_order(transform_registry(old.registry))):
        report.error(REGISTRY_PATH, "transition.registry", "the registry is not the registry of the parent with one entry for each format; no other entry changes")
    detail = f"Representation-only transition to the release-scoped contract from parent {old.snapshot.label}."
    for collection, log_path in LOGS.items():
        old_cases, new_cases = old.cases[collection], new.cases[collection]
        for path in sorted(set(old_cases) ^ set(new_cases)):
            report.error(path, "transition.case", "the transition adds, removes, and moves no case")
        expected = []
        for path in sorted(set(old_cases) & set(new_cases), key=lambda path: old_cases[path].id):
            before, after = old_cases[path], new_cases[path]
            if canonical(after.document) != canonical(transform_case(before.document)):
                report.error(path, "transition.case", "the case differs from the case of the parent in more than its numbered identities")
            expected.append(("revise", before.id, before.digest, after.digest, "migration", detail))
        old_log, new_log = old.logs[collection], new.logs[collection]
        count = len(old_log["events"])
        kept = {**new_log, "schema": old_log["schema"], "events": new_log["events"][:count]}
        if canonical(kept) != canonical(old_log):
            report.error(log_path, "transition.log", "the events of the parent, or another member of the log, changed")
        members = ("event", "case", "digest", "revised_digest", "reason", "detail")
        appended = [tuple(event.get(name) for name in members) for event in new_log["events"][count:]]
        if appended != expected:
            index = next((index for index, pair in enumerate(zip(appended, expected)) if pair[0] != pair[1]),
                         min(len(appended), len(expected)))
            report.error(log_path, "transition.log", f"the log must gain exactly one migration event for each case, in ascending order of the IDs, with the old and new digests and the detail {detail!r}; there are {len(appended)} new events for {len(expected)} cases, and the first difference is at seq {count + index + 1}")


# Command line

def print_report(report):
    for finding in report.findings:
        print(finding)


def command_check(args):
    snapshot = Snapshot.from_worktree(args.root)
    report, corpus = check_snapshot(snapshot)
    print_report(report)
    counts = {collection: len(cases) for collection, cases in corpus.cases.items()}
    print(f"integrity check: {counts['conformance']} conformance and {counts['example']} example cases, "
          f"{len(report.findings)} findings")
    return 1 if report.findings else 0


def command_history(args):
    base = Snapshot.from_revision(args.root, args.base)
    head = (Snapshot.from_revision(args.root, args.head) if args.head
            else Snapshot.from_worktree(args.root))
    print(f"history check: base {base.label}, head {head.label}")
    tags = release_tags(args.root, base.label)
    collection, _ = check_snapshot(head)
    history = check_history(base, head, tags)
    # Both checks report the findings of another layout.
    findings = sorted({*collection.findings, *history.findings})
    print_report(Report(findings))
    print(f"history check: {len(findings)} findings")
    return 1 if findings else 0


def command_digest(args):
    status = 0
    for name in args.files:
        try:
            print(f"{definition_digest(parse_json(Path(name).read_bytes()))}  {name}")
        except (OSError, DocumentError) as error:
            print(f"{name}: {getattr(error, 'code', 'file.unreadable')}: {error}", file=sys.stderr)
            status = 1
    return status


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--root", default=".", help="the repository root (default: the current directory)")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="check the collection rules of the working tree")
    history = commands.add_parser("history", help="compare the conformance collection with a trusted base revision")
    history.add_argument("--base", required=True, help="the trusted base revision")
    history.add_argument("--head", help="the proposed revision (default: the working tree)")
    digest = commands.add_parser("digest", help="print the definition digest of case files")
    digest.add_argument("files", nargs="+")
    args = parser.parse_args(argv)
    try:
        return {"check": command_check, "history": command_history, "digest": command_digest}[args.command](args)
    except GitError as error:
        print(f"integrity: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
