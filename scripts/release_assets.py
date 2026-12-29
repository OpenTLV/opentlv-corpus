# SPDX-FileCopyrightText: 2026 Marek Cingel
# SPDX-License-Identifier: MIT

"""Build, verify, and publish the release assets of the Corpus.

The assets are opentlv-corpus-<version>.tar.gz, which holds every file of the
candidate commit, and SHA256SUMS. See docs/releasing.md#release-assets.

Commands:

    python scripts/release_assets.py build --version V --sha SHA --dir DIR
    python scripts/release_assets.py verify --version V --sha SHA --dir DIR
    python scripts/release_assets.py publish --version V --sha SHA --dir DIR \\
        --repo OWNER/NAME --receipt FILE

`build` reads the files from Git, not from the working tree. `verify` builds
the uncompressed archive again and compares it with the asset. `publish`
completes the draft that the organization publisher created: it uploads the
missing assets, reads all of them back, and makes the Release public. Only
`publish` uses the network, through the GitHub CLI.

The script uses only the Python standard library and Git. It is a maintainer
tool: no consumer runs or depends on it.
"""

import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile
from urllib.parse import quote
import zlib


CHECKSUMS = "SHA256SUMS"
COMMIT = re.compile(r"[0-9a-f]{40}")
# The organization changelog CLI checks the full SemVer grammar. This one only
# keeps the version safe in a file name.
VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+(?:[-+][0-9A-Za-z.+-]+)?")
MODES = {"100644": 0o644, "100755": 0o755}


def run(*args, data=None):
    result = subprocess.run(args, input=data, capture_output=True)
    if result.returncode:
        error = result.stderr.decode(errors="replace").strip()
        raise ValueError(f"{' '.join(args[:3])} failed: {error}")
    return result.stdout


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def candidate_files(sha):
    """Return the path, mode, and content of every file of the commit, by path."""
    if not COMMIT.fullmatch(sha):
        raise ValueError(f"expected a full lowercase commit SHA, got {sha!r}")
    entries = []
    for line in run("git", "ls-tree", "-r", "-z", "--full-tree", sha).split(b"\0")[:-1]:
        meta, path = line.split(b"\t", 1)
        mode, _, oid = meta.decode("ascii").split()
        if mode not in MODES:
            raise ValueError(f"{path.decode()} has mode {mode}, expected a regular file")
        entries.append((path, MODES[mode], oid))
    entries.sort()
    output = io.BytesIO(run("git", "cat-file", "--batch",
                            data="".join(f"{oid}\n" for _, _, oid in entries).encode("ascii")))
    files = []
    for path, mode, oid in entries:
        header = output.readline().decode("ascii").split()
        if header[:2] != [oid, "blob"]:
            raise ValueError(f"unexpected Git object {header}")
        files.append((path.decode("utf-8"), mode, output.read(int(header[2]))))
        output.read(1)
    return files


def archive_name(version):
    if not VERSION.fullmatch(version):
        raise ValueError(f"expected a version such as 0.3.0 without a leading v, got {version!r}")
    return f"opentlv-corpus-{version}.tar.gz"


def make_tar(version, sha):
    """Return the uncompressed archive, which only the version and the commit determine."""
    root = archive_name(version).removesuffix(".tar.gz")
    files = candidate_files(sha)
    time = int(run("git", "show", "--no-patch", "--format=%ct", sha))
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w", format=tarfile.USTAR_FORMAT) as archive:
        for path, mode, content in files:
            member = tarfile.TarInfo(f"{root}/{path}")
            member.mode, member.mtime, member.size = mode, time, len(content)
            archive.addfile(member, io.BytesIO(content))
    return buffer.getvalue()


def build(directory, version, sha):
    name = archive_name(version)
    if directory.exists() and any(directory.iterdir()):
        raise ValueError(f"{directory} must be empty")
    data = gzip.compress(make_tar(version, sha), compresslevel=9, mtime=0)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / name).write_bytes(data)
    (directory / CHECKSUMS).write_bytes(f"{sha256(data)}  {name}\n".encode("ascii"))


def verify(directory, version, sha):
    """Check the assets against SHA256SUMS and the commit, and return their digests."""
    name = archive_name(version)
    found = sorted(path.name for path in directory.iterdir())
    if found != sorted([CHECKSUMS, name]):
        raise ValueError(f"{directory}: expected only {name} and {CHECKSUMS}, found {found}")
    data = (directory / name).read_bytes()
    checksums = (directory / CHECKSUMS).read_bytes()
    if checksums != f"{sha256(data)}  {name}\n".encode("ascii"):
        raise ValueError(f"{CHECKSUMS} must be one line with the SHA-256 {sha256(data)} of {name}")
    # The compressed bytes can depend on the zlib version, the tar does not.
    if gzip.decompress(data) != make_tar(version, sha):
        raise ValueError(f"{name} is not the archive of version {version} and commit {sha}")
    return {name: sha256(data), CHECKSUMS: sha256(checksums)}


def api(endpoint, *args):
    return json.loads(run("gh", "api", endpoint, *args))


def check_tag(repo, version, receipt):
    tag = f"v{version}"
    ref = api(f"repos/{repo}/git/ref/tags/{quote(tag, safe='')}")
    if (receipt["tag_name"] != tag or ref["ref"] != f"refs/tags/{tag}"
            or ref["object"]["type"] != "tag" or ref["object"]["sha"] != receipt["tag_oid"]):
        raise ValueError(f"the remote tag {tag} is not the verified tag object {receipt['tag_oid']}")


def is_draft(endpoint, receipt):
    """Check that the Release is the one of the receipt, and return whether it is a draft."""
    release = api(endpoint)
    for field in ("id", "tag_name", "name", "body", "prerelease"):
        if release[field] != receipt[field]:
            raise ValueError(f"Release {receipt['id']} differs in {field}")
    return release["draft"]


def uploaded(endpoint, digests):
    """Check the assets that the Release has, and return their IDs by name."""
    ids = {}
    for asset in api(f"{endpoint}/assets?per_page=100"):
        name = asset["name"]
        if name not in digests or asset["state"] != "uploaded" or asset["digest"] != f"sha256:{digests[name]}":
            raise ValueError(f"the Release asset {name} is not a verified asset")
        ids[name] = asset["id"]
    return ids


def publish(directory, version, sha, repo, receipt):
    """Upload the missing assets to the draft, read all of them back, and publish it."""
    digests = verify(directory, version, sha)
    endpoint = f"repos/{repo}/releases/{int(receipt['id'])}"
    check_tag(repo, version, receipt)
    draft = is_draft(endpoint, receipt)
    ids = uploaded(endpoint, digests)
    missing = sorted(digests.keys() - ids.keys())
    if missing and not draft:
        raise ValueError(f"the published Release lacks {', '.join(missing)}")
    for name in missing:
        api(f"https://uploads.github.com/{endpoint}/assets?name={quote(name, safe='')}",
            "--method", "POST", "--input", str(directory / name),
            "-H", "Content-Type: application/octet-stream")
    ids = uploaded(endpoint, digests)
    if ids.keys() != digests.keys():
        raise ValueError(f"the Release still lacks {', '.join(sorted(digests.keys() - ids.keys()))}")
    for name, asset in ids.items():
        data = run("gh", "api", f"repos/{repo}/releases/assets/{asset}",
                   "-H", "Accept: application/octet-stream")
        if sha256(data) != digests[name]:
            raise ValueError(f"the downloaded {name} differs from the verified asset")
    check_tag(repo, version, receipt)
    if is_draft(endpoint, receipt):
        api(endpoint, "--method", "PATCH", "-F", "draft=false")
    if is_draft(endpoint, receipt) or uploaded(endpoint, digests) != ids:
        raise ValueError("could not confirm the published Release and its assets")
    return digests


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.partition("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    for name, text in (("build", "build the assets in an empty directory and verify them"),
                       ("verify", "check the assets against SHA256SUMS and the commit"),
                       ("publish", "attach the assets to the staged draft and publish it")):
        command = commands.add_parser(name, help=text)
        command.add_argument("--version", required=True, help="release version without a leading v")
        command.add_argument("--sha", required=True, help="full commit SHA of the candidate")
        command.add_argument("--dir", required=True, type=Path, help="directory with only the assets")
        if name == "publish":
            command.add_argument("--repo", required=True, help="OWNER/NAME of the Release")
            command.add_argument("--receipt", required=True, type=Path,
                                 help="result of the organization publisher (--stage-result)")
    args = parser.parse_args(argv)
    try:
        if args.command == "build":
            build(args.dir, args.version, args.sha)
        if args.command == "publish":
            receipt = json.loads(args.receipt.read_text(encoding="utf-8"))
            digests = publish(args.dir, args.version, args.sha, args.repo, receipt)
        else:
            digests = verify(args.dir, args.version, args.sha)
    except (OSError, EOFError, KeyError, ValueError, zlib.error) as error:
        sys.exit(f"release_assets.py: {error}")
    for name, digest in sorted(digests.items()):
        print(f"{digest}  {name}")


if __name__ == "__main__":
    main()
