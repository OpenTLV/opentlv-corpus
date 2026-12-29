# SPDX-FileCopyrightText: 2026 Marek Cingel
# SPDX-License-Identifier: MIT

"""Test the release assets of scripts/release_assets.py.

The tests build archives of a small temporary repository. A fake of the
GitHub API stands in for the network, so no test publishes anything.
"""

import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest
from unittest import mock

from scripts import release_assets


VERSION = "1.2.3-rc.1"
NAME = f"opentlv-corpus-{VERSION}.tar.gz"
ROOT = f"opentlv-corpus-{VERSION}/"
REPO = "OWNER/NAME"
TAG_OID = "a" * 40
FILES = {"b.txt": b"b\n", "a/z.json": b"{}\n", "a.txt": b"", "a/raw.bin": b"\r\n\x00\xff"}


def git(*args):
    environment = {**os.environ, "GIT_AUTHOR_DATE": "@1700000000 +0100",
                   "GIT_COMMITTER_DATE": "@1700000001 +0100"}
    return subprocess.run(("git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                           "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", *args),
                          check=True, capture_output=True, env=environment).stdout.decode().strip()


class FakeGitHub:
    """The endpoints that `publish` uses, for one Release."""

    def __init__(self, draft=True):
        self.release = {"id": 7, "tag_name": f"v{VERSION}", "name": "Title", "body": "Notes",
                        "prerelease": True, "draft": draft}
        self.tag = {"ref": f"refs/tags/v{VERSION}", "object": {"type": "tag", "sha": TAG_OID}}
        self.assets = {}
        self.writes = []
        self.corrupt = False
        self.receipt = {**self.release, "tag_oid": TAG_OID}

    def add(self, name, data):
        self.assets[name] = data

    def run(self, *args, data=None):
        if args[:2] != ("gh", "api"):
            return ORIGINAL_RUN(*args, data=data)
        endpoint = args[2]
        base = f"repos/{REPO}/releases"
        if endpoint == f"repos/{REPO}/git/ref/tags/v{VERSION}":
            result = self.tag
        elif endpoint.startswith(f"https://uploads.github.com/{base}/7/assets?name="):
            name = endpoint.partition("=")[2]
            self.writes.append(name)
            self.add(name, Path(args[args.index("--input") + 1]).read_bytes())
            result = {}
        elif endpoint == f"{base}/7/assets?per_page=100":
            result = [{"id": number, "name": name, "state": "uploaded",
                       "digest": "sha256:" + hashlib.sha256(content).hexdigest()}
                      for number, (name, content) in enumerate(self.assets.items())]
        elif endpoint.startswith(f"{base}/assets/"):
            content = list(self.assets.values())[int(endpoint.rpartition("/")[2])]
            return content + b"x" if self.corrupt else content
        elif endpoint == f"{base}/7":
            if "PATCH" in args:
                self.writes.append("publish")
                self.release["draft"] = False
            result = self.release
        else:
            raise AssertionError(f"unexpected request {args}")
        return json.dumps(result).encode()


ORIGINAL_RUN = release_assets.run


class AssetsTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        self.work = Path(temporary.name)
        repository = self.work / "repository"
        repository.mkdir()
        os.chdir(repository)
        git("init", "--quiet")
        for name, content in FILES.items():
            Path(name).parent.mkdir(exist_ok=True)
            Path(name).write_bytes(content)
        git("add", "--all")
        git("update-index", "--chmod=+x", "b.txt")
        git("commit", "--quiet", "--message", "Test")
        self.sha = git("rev-parse", "HEAD")
        self.assets = self.work / "assets"
        release_assets.build(self.assets, VERSION, self.sha)

    def replace(self, data):
        """Replace the archive and write a matching checksum."""
        (self.assets / NAME).write_bytes(data)
        (self.assets / "SHA256SUMS").write_bytes(f"{hashlib.sha256(data).hexdigest()}  {NAME}\n".encode())

    def test_archive_holds_exactly_the_files_of_the_commit(self):
        with tarfile.open(self.assets / NAME) as archive:
            members = archive.getmembers()
            contents = {member.name: archive.extractfile(member).read() for member in members}
        self.assertEqual(contents, {ROOT + name: content for name, content in FILES.items()})
        self.assertEqual([member.name for member in members],
                         [ROOT + name for name in ("a.txt", "a/raw.bin", "a/z.json", "b.txt")])
        for member in members:
            self.assertEqual((member.mode, member.mtime, member.uid, member.gid, member.uname, member.gname),
                             (0o755 if member.name.endswith("b.txt") else 0o644, 1700000001, 0, 0, "", ""))

    def test_working_tree_does_not_change_the_archive(self):
        Path("a.txt").write_bytes(b"changed")
        Path("untracked").write_bytes(b"new")
        release_assets.build(self.work / "again", VERSION, self.sha)
        for name in (NAME, "SHA256SUMS"):
            self.assertEqual((self.work / "again" / name).read_bytes(), (self.assets / name).read_bytes())

    def test_another_compression_of_the_same_tar_passes(self):
        self.replace(gzip.compress(gzip.decompress((self.assets / NAME).read_bytes()), compresslevel=1))
        release_assets.verify(self.assets, VERSION, self.sha)

    def test_changed_content_fails_with_a_matching_checksum(self):
        tar = gzip.decompress((self.assets / NAME).read_bytes())
        for changed in (tar.replace(b"{}\n", b"[]\n"), tar + b"\0"):
            self.replace(gzip.compress(changed))
            with self.assertRaisesRegex(ValueError, "is not the archive"):
                release_assets.verify(self.assets, VERSION, self.sha)

    def test_other_commit_or_version_fails(self):
        git("commit", "--quiet", "--allow-empty", "--message", "Later", "--date", "@1700000002 +0000")
        Path("b.txt").write_bytes(b"later\n")
        git("commit", "--quiet", "--all", "--message", "Changed")
        with self.assertRaisesRegex(ValueError, "is not the archive"):
            release_assets.verify(self.assets, VERSION, git("rev-parse", "HEAD"))
        with self.assertRaisesRegex(ValueError, "expected only"):
            release_assets.verify(self.assets, "1.2.3", self.sha)

    def test_wrong_checksums_fail(self):
        line = (self.assets / "SHA256SUMS").read_bytes()
        for changed in (b"", b"0" * 64 + line[64:], line + line, line[:-1]):
            (self.assets / "SHA256SUMS").write_bytes(changed)
            with self.assertRaisesRegex(ValueError, "must be one line"):
                release_assets.verify(self.assets, VERSION, self.sha)

    def test_additional_file_and_used_directory_fail(self):
        with self.assertRaisesRegex(ValueError, "must be empty"):
            release_assets.build(self.assets, VERSION, self.sha)
        (self.assets / "extra").write_bytes(b"")
        with self.assertRaisesRegex(ValueError, "expected only"):
            release_assets.verify(self.assets, VERSION, self.sha)

    def test_invalid_arguments_fail(self):
        for version in ("v1.2.3", "1.2", "1.2.3/../x", ""):
            with self.assertRaisesRegex(ValueError, "expected a version"):
                release_assets.archive_name(version)
        for sha in ("HEAD", self.sha[:12], self.sha.upper() + "0"):
            with self.assertRaisesRegex(ValueError, "full lowercase commit SHA"):
                release_assets.candidate_files(sha)

    def test_symbolic_link_is_rejected(self):
        target = subprocess.run(("git", "hash-object", "-w", "--stdin"), input=b"a.txt",
                                check=True, capture_output=True).stdout.decode().strip()
        git("update-index", "--add", "--cacheinfo", f"120000,{target},link")
        git("commit", "--quiet", "--message", "Link")
        with self.assertRaisesRegex(ValueError, "link has mode 120000"):
            release_assets.candidate_files(git("rev-parse", "HEAD"))

    def test_damaged_gzip_ends_the_command_with_an_error(self):
        data = (self.assets / NAME).read_bytes()
        for damaged in (b"not gzip", data[:-9], data[:40] + b"\xff" * 20 + data[60:]):
            self.replace(damaged)
            with self.assertRaisesRegex(SystemExit, "release_assets.py: "):
                release_assets.main(["verify", "--version", VERSION, "--sha", self.sha, "--dir", str(self.assets)])

    def publish(self, github):
        with mock.patch.object(release_assets, "run", github.run):
            return release_assets.publish(self.assets, VERSION, self.sha, REPO, github.receipt)

    def test_publish_uploads_before_the_release_is_public(self):
        github = FakeGitHub()
        self.assertEqual(self.publish(github).keys(), {NAME, "SHA256SUMS"})
        self.assertEqual(github.writes, ["SHA256SUMS", NAME, "publish"])
        self.assertFalse(github.release["draft"])
        # A second run only checks the Release.
        self.publish(github)
        self.assertEqual(len(github.writes), 3)

    def test_publish_completes_a_partial_draft(self):
        github = FakeGitHub()
        github.add(NAME, (self.assets / NAME).read_bytes())
        self.publish(github)
        self.assertEqual(github.writes, ["SHA256SUMS", "publish"])

    def test_publish_stops_on_a_conflict(self):
        def unexpected(github):
            github.add("extra.zip", b"")

        def different(github):
            github.add(NAME, b"other")

        def moved_tag(github):
            github.tag["object"]["sha"] = "b" * 40

        def lightweight_tag(github):
            github.tag["object"]["type"] = "commit"

        def changed_notes(github):
            github.release["body"] = "Other"

        def already_public(github):
            github.release["draft"] = False

        for conflict in (unexpected, different, moved_tag, lightweight_tag, changed_notes, already_public):
            with self.subTest(conflict.__name__):
                github = FakeGitHub()
                conflict(github)
                with self.assertRaises(ValueError):
                    self.publish(github)
                self.assertEqual(github.writes, [])

    def test_publish_keeps_the_draft_when_a_download_differs(self):
        github = FakeGitHub()
        github.corrupt = True
        with self.assertRaisesRegex(ValueError, "the downloaded"):
            self.publish(github)
        self.assertTrue(github.release["draft"])

    def test_publish_verifies_the_assets_first(self):
        github = FakeGitHub()
        self.replace(gzip.compress(b"other"))
        with self.assertRaisesRegex(ValueError, "is not the archive"):
            self.publish(github)
        self.assertEqual(github.writes, [])


if __name__ == "__main__":
    unittest.main()
