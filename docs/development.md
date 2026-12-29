<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Developing the corpus

This guide takes a contributor from a clean checkout to passing local
checks and a ready pull request. It applies only to OpenTLV/opentlv-corpus.
The shared [contribution guidelines] define branch names, commit messages,
pull requests, labels, and changelog entries for every OpenTLV repository.

The repository holds JSON data and JSON Schema documents, two
contributor checks, [`scripts/integrity.py`](integrity.md) and
[`scripts/consistency.py`](expectation-consistency.md#command), and the release
tool [`scripts/release_assets.py`](releasing.md#release-assets), with their tests.
Python is needed only to run the pinned contributor tools and these scripts,
which use only the Python standard library. None of them is a dependency of
the corpus or of any consumer.

## Prerequisites

- [Git](https://git-scm.com/).
- CPython 3.11, 3.12, 3.13, or 3.14 with `pip` and `venv`. CI uses
  CPython 3.11, the oldest release that every pinned tool supports.
  CPython 3.15 is not supported yet: `pyjson5` 2.0.1, a dependency of
  PyMarkdown, publishes no wheels for it, so the lock does not install.
- Network access to GitHub to clone, and to PyPI to install the pinned
  contributor tools. The checks themselves run offline.

On Windows, the `python` command can be an alias that opens the Microsoft
Store. Use the `py` launcher described in [Using Python on Windows] if
`python --version` does not print a version. On Debian and Ubuntu, install
the `python3-venv` package, or the package for the specific version, such
as `python3.11-venv`.

## Set up a clean checkout

Clone the repository and check the interpreter:

```sh
git clone https://github.com/OpenTLV/opentlv-corpus.git
cd opentlv-corpus
python --version
```

Create a virtual environment in `.venv/`, which Git ignores, and activate
it:

| Shell | Commands |
| --- | --- |
| Linux and macOS | `python -m venv .venv` then `. .venv/bin/activate` |
| Windows PowerShell | `python -m venv .venv` then `.venv\Scripts\Activate.ps1` |
| Windows Command Prompt | `python -m venv .venv` then `.venv\Scripts\activate.bat` |
| Git Bash on Windows | `python -m venv .venv` then `. .venv/Scripts/activate` |

If PowerShell refuses to run the activation script, allow local scripts for
the current session with
`Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned`. See
[about Execution Policies].

With the environment active, install the hash-locked tools, verify their
dependencies, and install the Git hook:

```sh
python -m pip install --require-hashes --only-binary=:all: -r requirements-dev.txt
python -m pip check
pre-commit install
```

The install changes nothing outside `.venv/`. `pre-commit install` adds a
hook to `.git/hooks/` that runs the checks on every commit. The hook runs
the tools from the active environment, so activate it before committing,
including from an editor.

## Run the local checks

Run every check on the whole repository:

```sh
pre-commit run --all-files
```

A clean checkout passes every check. Hooks for file types that the
repository does not contain, such as symbolic links, report
`(no files to check)`.

- pre-commit selects files that Git tracks. Stage new files with `git add`
  before a full run so that they are checked. The `reuse` check is the
  exception and also checks untracked files that Git does not ignore.
- A hook that fixes a file, such as JSON formatting or a missing final
  newline, fails the run. Review the change, stage it, and run the checks
  again.
- To run one check, pass its hook ID, for example
  `pre-commit run check-json --all-files`.

Before opening a pull request, also run `git diff --check origin/main` to
find whitespace errors that the change introduces, and check the history
rules against the current `main`:

```sh
git fetch origin
python scripts/integrity.py history --base origin/main
```

The [integrity checks](integrity.md) describe both commands and their
findings.

State the [level of the change](test-case-contract.md#compatibility-of-a-change) in the
pull request: breaking, addition, or fix. Do not add a number to a schema, a format, or
a file name. A breaking change also needs an entry under **Breaking Changes** in the
changelog and a migration guide, such as [the one for 0.3.0](migration-0.3.0.md).

The `consistency` hook compares the expected results of different cases. It
shows its output only if it fails. After adding or changing a case, run the
[command](expectation-consistency.md#command) itself to see which subjects have a
counterpart:

```sh
python scripts/consistency.py --unmatched
```

On a pull request, the
`Quality` workflow runs the same checks; see
[continuous integration](ci.md). Record the checks you ran locally and their
results in the pull request, separately from the CI results.

### Checks

| Hook | Files | Behavior on failure |
| --- | --- | --- |
| `check-added-large-files` | All | Rejects files larger than 1 MiB |
| `check-case-conflict` | All | Rejects paths that differ only in case |
| `check-merge-conflict` | Text | Rejects conflict marker lines, such as a line of seven `=` signs |
| `check-symlinks` | Symbolic links | Rejects links whose target does not exist |
| `detect-private-key` | Text | Rejects files that contain a private key |
| `fix-byte-order-marker` | Text | Removes a UTF-8 byte order mark |
| `trailing-whitespace` | Text | Removes trailing whitespace |
| `end-of-file-fixer` | Text | Ends the file with exactly one newline |
| `mixed-line-ending` | Text | Rejects files that mix line ending styles |
| `check-json` | `*.json`, `.pymarkdown` | Rejects invalid JSON and objects with duplicate keys |
| `pretty-format-json` | `*.json`, `.pymarkdown` | Rewrites the file in the [JSON format](#json-format) |
| `check-jsonschema-metaschema` | `schemas/*.schema.json`, `tests/*.schema.json`, `tests/invalid/*.schema.json` | Rejects a schema that is not valid against the meta-schema of the draft it declares in `$schema` |
| `case-schema` | Case files in `<domain>/cases/`, the example cases, and the case fixtures that must be valid against the case schema | Rejects a document that is invalid against `schemas/case.schema.json` |
| `fixed-payload-schema` | Case files in `fixed/cases/`, the example cases, and `tests/valid/fixed/` | Rejects a document that is invalid against `schemas/fixed.schema.json`. It rejects a case of any other format |
| `ber-payload-schema` | Case files in `ber/cases/`, and `tests/valid/ber/` | Rejects a document that is invalid against `schemas/ber.schema.json`. It rejects a case of any other format |
| `registry-schema` | `registry.json`, `tests/valid/registry/` | Rejects a document that is invalid against `schemas/registry.schema.json` |
| `lifecycle-schema` | `lifecycle.json`, `examples/lifecycle.json`, `tests/valid/lifecycle/` | Rejects a document that is invalid against `schemas/lifecycle.schema.json` |
| `case-schema-invalid-fixtures`, `fixed-payload-schema-invalid-fixtures`, `ber-payload-schema-invalid-fixtures`, `registry-schema-invalid-fixtures`, `lifecycle-schema-invalid-fixtures` | `tests/invalid/<schema>/` | Rejects an invalid fixture that the schema accepts, with patterns evaluated as Python regular expressions. See the [fixtures](../tests/README.md#checks) |
| `integrity` | Whole repository | Rejects a working tree that breaks a [collection rule](integrity.md#collection-rules), such as a duplicate ID, an unregistered reference, a wrong member order, or a lifecycle log whose projection does not match the case files |
| `consistency` | Whole repository | Rejects expected results of cases that [contradict each other](expectation-consistency.md#contradictions), and names both checks. An expected result without a counterpart passes. It also fails if a collection rule does |
| `integrity-tests` | Whole repository | Fails when a test in `tests/test_integrity.py`, `tests/test_consistency.py`, or `tests/test_release_assets.py` fails |
| `check-toml` | TOML | Rejects invalid TOML |
| `yamllint` | YAML | Rejects syntax errors and style warnings |
| `pymarkdown` | Markdown | Rejects Markdown style violations |
| `reuse` | Whole repository | Rejects files without copyright or license information, invalid license identifiers, and missing or unused license texts. See [licensing metadata](licensing.md) |

### JSON format

`pretty-format-json` defines the canonical layout of every JSON file:

- UTF-8 without a byte order mark, LF line endings, and a final newline.
- Two-space indentation, with each array element and object member on its
  own line.
- Object members keep their authored order; keys are not sorted.
- Non-ASCII characters are written as UTF-8, not as `\u` escapes.

The meta-schema check uses the `$schema` keyword of each schema. A schema
without it is checked against the latest draft that the pinned
`check-jsonschema` supports. The meta-schemas ship with the tool, so the
check makes no network requests. The other schema hooks validate the
registry, the lifecycle logs, the cases, and the fixtures against the
schemas in `schemas/`. Each schema refers to no other file, so these checks
also run offline. A schema checks one document; the rules it cannot express
are listed in
[what the schemas check](test-case-contract.md#what-the-schemas-check), and
the [integrity checks](integrity.md) enforce them.

### Configuration choices

- Markdown line length (`MD013`) is disabled. Changelog entries are single
  physical lines, and tables contain long links.
- Duplicate headings (`MD024`) are checked within each parent section.
  Changelog versions can use the same Keep a Changelog category headings.
- YAML files do not need a `---` document start marker, lines may have up to
  120 characters, and `on` is allowed as a mapping key for GitHub Actions
  workflows.
- REUSE is installed with its `charset-normalizer` extra. Without the
  system libmagic library, REUSE falls back to `charset-normalizer` for
  encoding detection, so the check needs no system packages on any
  platform.

## Pinned tools

`requirements-dev.in` lists the direct contributor tools with exact versions.
`requirements-dev.txt` is generated from it and pins every direct and
transitive package to an exact version with SHA-256 hashes of its released
wheels. Do not edit `requirements-dev.txt` by hand.

| Tool | Version | Checks |
| --- | --- | --- |
| [pre-commit] | 4.7.0 | Runs the hooks in `.pre-commit-config.yaml` |
| [pre-commit-hooks] | 6.0.0 | File size, path case conflicts, merge conflict markers, broken symbolic links, private keys, byte order marks, whitespace, final newlines, line endings, JSON syntax and formatting, and TOML syntax |
| [check-jsonschema] | 0.40.0 | JSON Schema documents against their meta-schemas, and the Corpus documents and fixtures against the schemas |
| [yamllint] | 1.38.0 | YAML syntax and style, configured in `.yamllint.yaml` |
| [pymarkdownlnt] | 0.9.42 | Markdown style, configured in `.pymarkdown` |
| [REUSE] | 6.3.0 | SPDX copyright and license metadata, configured in file headers and `REUSE.toml` |

The lock contains only wheels and has no platform-specific entries. It
records the hashes of every published wheel, so a platform is supported when
each locked package has a compatible wheel for it. Use a new virtual
environment when validating a pin change: pip does not remove packages that
are already installed, so they could hide a missing requirement.

## Updating the pins

The lock is generated with [uv], pinned with hashes in
`requirements-lock.txt` and generated from `requirements-lock.in`. Install
it into a separate environment that is not used for the checks:

```sh
python -m venv .cache/lock-generator
. .cache/lock-generator/bin/activate
python -m pip install --require-hashes --only-binary=:all: -r requirements-lock.txt
```

Change the exact version in `requirements-dev.in`, then regenerate the lock:

```sh
uv --no-config pip compile --universal --python-version 3.11 --generate-hashes --only-binary=:all: --upgrade-package <name> --output-file requirements-dev.txt requirements-dev.in
```

Without `--upgrade-package`, the generator keeps existing pins where
possible. Use `--upgrade` instead to refresh every transitive package. Run
the generator without package index environment overrides, so it uses the
default PyPI index. To update uv itself, change `requirements-lock.in` and
run the same command with `requirements-lock.in` and
`requirements-lock.txt`.

Before submitting an update:

1. Review the release notes of every changed package and any added
   dependency. Hashes prove that the downloaded files match the reviewed
   ones; they do not prove that a package is trustworthy.
2. Update the versions in the [pinned tools](#pinned-tools) table.
3. Install the new lock into a new virtual environment, then run
   `python -m pip check` and `pre-commit run --all-files`.
4. Regenerate the lock a second time without `--upgrade` options and
   confirm that the file does not change.

New releases of a pinned package version can add files with new hashes.
Regenerate the lock if an install reports a missing hash for a supported
platform.

## Dependabot updates

`.github/dependabot.yml` schedules Dependabot version updates for two
ecosystems:

| Ecosystem | Files | Schedule | Pull request |
| --- | --- | --- | --- |
| GitHub Actions | Action pins in `.github/workflows` | Monthly, releases at least seven days old | One `github-actions` group |
| pip | `requirements-dev.in`, `requirements-dev.txt`, `requirements-lock.in`, `requirements-lock.txt`, and `requirements-actions.txt` | Monthly, releases at least seven days old | One `python-tools` group |

Dependabot security updates are a repository setting, not part of this file.
The actionlint release in the workflow analyzers is not covered; update it
as described in [updating the analyzers](ci.md#updating-the-analyzers).
Neither is the OpenTLV/.github commit that the release workflow checks out;
update it as described in
[updating the release tools](releasing.md#update-the-release-tools).

A Dependabot pull request is a proposal. Dependabot regenerates or edits the
hash-locked files with its own tools, so its result can differ from the
output of the pinned generator. Review it like a manual update before
merging:

1. Review the release notes of every changed package and any added
   dependency.
2. If a `.txt` lock changed but its `.in` file did not, set the new exact
   version in the `.in` file.
3. Regenerate each changed lock with the pinned generator, as described in
   [updating the pins](#updating-the-pins), without `--upgrade` options. If
   the result differs from the pull request, commit the regenerated file to
   the pull request branch.
4. For `requirements-actions.txt`, confirm that the file lists exactly the
   wheel hashes of the release.
5. For an action update, verify that the release tag resolves to the pinned
   commit and update the [action pins](ci.md#action-pins) table.
6. Update the [pinned tools](#pinned-tools) table, install the new lock into
   a new virtual environment, and run `python -m pip check` and
   `pre-commit run --all-files`.

Commits pushed to a Dependabot branch must be signed, like every commit
merged to `main`. Never merge a pull request whose lock differs from the
output of the pinned generator. The `quality` job installs every lock with
`--require-hashes`, but it does not compare a lock with the generator
output.

## Make a change

1. Create a branch from the current `main` as described in the
   [contribution guidelines].
2. Follow the [editor settings](../.editorconfig). An editor with
   [EditorConfig](https://editorconfig.org/) support applies them.
3. Give each new file an SPDX header, or list it in `REUSE.toml` if it
   cannot carry one. See [licensing metadata](licensing.md).
4. Add notable changes to the `Unreleased` section of the
   [changelog](../CHANGELOG.md). Write each entry as a single line, prepend
   it to its category, and end it with the issue number, for example `(#1)`.
5. Run the [local checks](#run-the-local-checks), sign your commits, and
   open a pull request that follows the shared template. The
   [governance record](governance.md#merging-to-main) describes how changes
   reach `main`.

## Limitations

- The Python interpreter, pip, and `venv` come from the contributor's
  system and are outside the lock.
- No check compares a lock with the output of the pinned generator. The
  reviewer regenerates the lock, as described in
  [Dependabot updates](#dependabot-updates).
- A tool installed globally takes effect only if it appears before the
  virtual environment on `PATH`. Activate the environment so that the locked
  tools are used.

[contribution guidelines]: https://github.com/OpenTLV/.github/blob/main/CONTRIBUTING.md
[Using Python on Windows]: https://docs.python.org/3/using/windows.html
[about Execution Policies]: https://learn.microsoft.com/powershell/module/microsoft.powershell.core/about/about_execution_policies
[pre-commit]: https://pre-commit.com/
[pre-commit-hooks]: https://github.com/pre-commit/pre-commit-hooks
[check-jsonschema]: https://check-jsonschema.readthedocs.io/
[yamllint]: https://yamllint.readthedocs.io/
[pymarkdownlnt]: https://pymarkdown.readthedocs.io/
[REUSE]: https://reuse.software/
[uv]: https://docs.astral.sh/uv/
