#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# ///
"""Assert the version a generated package derives from git describe is valid SemVer.

Run from inside a generated package directory; `check:version:case` does that.

A package without a `v…` tag takes its version from the bare short hash `git describe --always`
prints. SemVer 2.0 §9 allows a numeric pre-release identifier only without a leading zero, so a
hash of seven decimal digits starting with `0` - about one commit in 270 - made
`v0.0.0-0721894`, which `cmemc package build` refuses. The fallback therefore carries the same
`g` prefix git describe itself uses after a tag.

A test case cannot choose its own commit hash, so the failure does not reproduce on demand.
Instead the version is derived through the package's own Taskfile with `GIT_DESCRIBE` fed the
hashes that matter, read back from `task build --dry`, and checked against the SemVer regular
expression; the formerly fatal hash is then built for real, because the regex is this script's
opinion while cmemc is the one that decides.

Exits non-zero with a one-line reason on the first failure.
"""

import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import NoReturn

# SemVer 2.0.0, from semver.org. The leading `v` the template adds is stripped before matching,
# as cmemc does.
SEMVER = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-((?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*)"
    r"(?:\.(?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*))*))?"
    r"(?:\+([0-9a-zA-Z-]+(?:\.[0-9a-zA-Z-]+)*))?$"
)

# What `git describe --tags --always --dirty` can print, and what each has to become.
CASES = (
    ("0721894", "all seven digits with a leading zero - the fault this guards"),
    ("0879665", "the hash that turned the template's own develop red"),
    ("7210894", "all digits, no leading zero"),
    ("a6b3eba", "the ordinary alphanumeric hash"),
    ("0721894-dirty", "a dirty working tree on such a hash"),
    ("v1.2.3", "a tagged release passes through untouched"),
    ("v1.2.3-5-g0721894", "commits after a tag pass through untouched"),
)


def fail(message) -> NoReturn:
    print(f"check-version: {message}")
    sys.exit(1)


def version_for(describe):
    """The version the package's own Taskfile derives, without running cmemc."""
    result = subprocess.run(
        ["task", "build", "--dry", f"GIT_DESCRIBE={describe}"],
        capture_output=True,
        text=True,
        check=False,
    )
    found = re.search(r"--version (\S+)", result.stdout + result.stderr)
    if not found:
        fail(f"no --version in `task build --dry` for GIT_DESCRIBE={describe}")
    return found.group(1)


def main():
    if not Path("Taskfile.yaml").is_file():
        fail("no Taskfile.yaml here; run from inside a generated package")
    if not shutil.which("task"):
        fail("task is not on PATH")

    for describe, why in CASES:
        version = version_for(describe)
        if not SEMVER.match(version.removeprefix("v")):
            fail(f"GIT_DESCRIBE={describe} ({why}) gives {version}, which is not valid SemVer")
        if describe.startswith("v") and version != describe:
            fail(f"a describe already carrying a tag was rewritten: {describe} -> {version}")

    # cmemc is the one that decides, so build the formerly fatal case for real.
    fatal = "0721894"
    version = version_for(fatal)
    result = subprocess.run(
        ["task", "build", f"GIT_DESCRIBE={fatal}"], capture_output=True, text=True, check=False
    )
    output = result.stdout + result.stderr
    if result.returncode != 0 or "not valid SemVer" in output:
        fail(f"cmemc refused {version}, built from GIT_DESCRIBE={fatal}:\n{output}")

    print(f"check-version: ok ({len(CASES)} describes derive valid SemVer, and cmemc builds {version})")


if __name__ == "__main__":
    main()
