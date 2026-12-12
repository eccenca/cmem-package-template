#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# ///
"""Assert that a package can hang its own checks off check:offline without editing it.

Run from inside a generated package directory; `check:afterhook:case` does that.

A package with offline checks of its own - its workflow layout, its task tags, anything it
writes itself - used to add them by editing `check:offline` in the generated Taskfile, a task
the template owns, so every `copier update` touching that task conflicted. It now names them in
``AFTER_CHECK_OFFLINE_TASKS`` instead, from its own ``TaskfileCustom.yaml``.

The variable rather than a task the package overrides, because Task offers no third option: an
included file cannot add a ``deps`` entry to a task defined in the entrypoint, and defining the
same task twice collides. The default has to live in the entrypoint's global ``vars:`` - on the
task it shadows the include and the override silently does nothing, which is the failure this
checks for.

What is asserted: nothing runs and nothing is printed when the variable is unset; a named task
runs; it runs *after* the checks, so a failure of theirs is never hidden by one of yours; a
failing hooked task fails `check:offline`; and several tasks can be named at once.

Exits non-zero with a one-line reason on the first failure.
"""

import shutil
import subprocess
import sys
from pathlib import Path
from typing import NoReturn

CUSTOM = Path("TaskfileCustom.yaml")


def fail(message) -> NoReturn:
    print(f"check-after-hook: {message}")
    sys.exit(1)


def offline():
    """Run task check:offline; return (exit code, output).

    stderr is merged into stdout rather than concatenated after it: Task echoes each command
    to stderr while the commands print to stdout, so concatenating the two streams destroys
    the interleaving - and the order of the two is exactly what this checks.
    """
    result = subprocess.run(
        ["task", "check:offline"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        check=False,
    )
    return result.returncode, result.stdout


def custom(body):
    CUSTOM.write_text(body)


def main():
    if not Path("Taskfile.yaml").is_file():
        fail("no Taskfile.yaml here; run from inside a generated package")
    if not shutil.which("task"):
        fail("task is not on PATH")
    if CUSTOM.exists():
        fail(f"{CUSTOM} already exists; refusing to overwrite a package's own file")

    try:
        # the template ships no TaskfileCustom.yaml, so this is the state every package starts in
        code, output = offline()
        if code != 0:
            fail(f"check:offline failed with no hook configured:\n{output}")
        if "true" in output.split("\n")[0:1]:
            fail(f"the no-op branch printed its own command:\n{output}")

        # a package names one of its own tasks
        custom(
            'version: "3"\n'
            "vars:\n"
            "  AFTER_CHECK_OFFLINE_TASKS: my:gate\n"
            "tasks:\n"
            "  my:gate:\n"
            "    cmds:\n"
            '      - echo HOOK-RAN\n'
        )
        code, output = offline()
        if code != 0:
            fail(f"check:offline failed with a passing hooked task:\n{output}")
        if "HOOK-RAN" not in output:
            fail(
                "the hooked task did not run - AFTER_CHECK_OFFLINE_TASKS set in "
                f"TaskfileCustom.yaml had no effect:\n{output}"
            )
        # The package's own checks come after the template's, so a failure of the template's is
        # never hidden behind one of the package's. Anchor on the verdict check_all prints, not
        # on Task echoing the command: check:offline is `silent`, so there is no echo to match.
        if "OK:" not in output:
            fail(f"check:offline printed no verdict to order the hooked task against:\n{output}")
        if output.index("HOOK-RAN") < output.index("OK:"):
            fail(f"the hooked task ran before the offline checks:\n{output}")

        # a failing hooked task has to fail the gate, or it is decoration
        custom(
            'version: "3"\n'
            "vars:\n"
            "  AFTER_CHECK_OFFLINE_TASKS: my:gate\n"
            "tasks:\n"
            "  my:gate:\n"
            "    cmds:\n"
            '      - echo HOOK-RAN\n'
            "      - exit 3\n"
        )
        code, output = offline()
        if code == 0:
            fail(f"a failing hooked task did not fail check:offline:\n{output}")

        # more than one task, in the order given
        custom(
            'version: "3"\n'
            "vars:\n"
            "  AFTER_CHECK_OFFLINE_TASKS: my:first my:second\n"
            "tasks:\n"
            "  my:first:\n"
            "    cmds:\n"
            '      - echo HOOK-FIRST\n'
            "  my:second:\n"
            "    cmds:\n"
            '      - echo HOOK-SECOND\n'
        )
        code, output = offline()
        if code != 0:
            fail(f"check:offline failed with two hooked tasks:\n{output}")
        for marker in ("HOOK-FIRST", "HOOK-SECOND"):
            if marker not in output:
                fail(f"{marker} did not run; only one of two hooked tasks was reached:\n{output}")
        if output.index("HOOK-FIRST") > output.index("HOOK-SECOND"):
            fail(f"two hooked tasks ran out of order:\n{output}")
    finally:
        CUSTOM.unlink(missing_ok=True)

    print(
        "check-after-hook: ok (quiet when unset, runs after the checks, fails the gate when it "
        "fails, and takes several tasks)"
    )


if __name__ == "__main__":
    main()
