#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["rdflib"]
# ///
"""Assert that the offline RDF checkers a generated package ships still bite.

Run from inside a generated package directory; `check:offline:case` does that.

The package's own content cannot answer this. A freshly generated package ships
one `example.ttl` that declares no shapes and no vocabulary terms, so every
check is a no-op over it and a checker that had stopped detecting anything
would look exactly as healthy as one that works. So this drives the *rendered*
package's own `bin/` over two fixtures instead:

* `tests/fixtures/good` - a small catalog and vocabulary that satisfy every
  check, so a checker that started reporting a false positive fails here;
* `tests/fixtures/bad` - one planted fault per checker, so a checker that
  stopped detecting its fault fails here.

Both run through `bin/check_all.py` by path, exactly as `task check:offline`
does, which also exercises the `uv run --script` header, the executable bits
and the subprocess hand-off to the individual checkers. Two more cases: a
checker that cannot be run must fail with one line rather than a traceback,
and a broken `.claude/skill-map.custom.json` must fail the check by name, while
a sound one passes.

Exits non-zero with a one-line reason on the first failure.
"""

import importlib.util
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

BIN = Path("bin")

CHECKERS = (
    "audit_queries.py",
    "check_all.py",
    "check_charts.py",
    "check_dangling.py",
    "check_paths.py",
    "check_placeholders.py",
    "check_skill_map.py",
    "check_path_builder_queries.py",
    "property_icons.py",
)

CUSTOM_MAP = Path(".claude") / "skill-map.custom.json"

# tests/ lives beside scripts/ in the template repository, not in the rendered
# package, so resolve it from this file rather than from the working directory.
FIXTURES = Path(__file__).resolve().parent.parent / "tests" / "fixtures"


def fail(message):
    print(f"check-offline: {message}", file=sys.stderr)
    sys.exit(1)


def run_checks(target, bin_dir=BIN):
    """Run the package's own check_all.py over a directory by path; return (code, output)."""
    result = subprocess.run(
        [str(bin_dir / "check_all.py"), str(target)],
        capture_output=True,
        text=True,
    )
    return result.returncode, result.stdout + result.stderr


def check_unrunnable():
    """Without uv a checker fails as one line, not a traceback; without its +x bit it still runs.

    The checkers are called as `uv run --script <path>`, because the PEP 723 shebang needs
    `env -S` and busybox has none. Two consequences are worth pinning: uv is now the thing
    whose absence has to fail readably, and the executable bit no longer decides anything.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        copy = Path(tmpdir) / "bin"
        shutil.copytree(BIN, copy)
        (copy / "check_dangling.py").unlink()      # a checker uv cannot run at all
        code, output = run_checks(FIXTURES / "good", copy)
    if code == 0 or "Traceback" in output or "check_dangling.py" not in output:
        fail(f"a checker that cannot be run did not fail readably:\n{output}")

    with tempfile.TemporaryDirectory() as tmpdir:
        copy = Path(tmpdir) / "bin"
        shutil.copytree(BIN, copy)
        child = copy / "check_dangling.py"
        child.chmod(child.stat().st_mode & ~(stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH))
        code, output = run_checks(FIXTURES / "good", copy)
    if code != 0:
        fail(f"a checker without its executable bit did not run through uv:\n{output}")


def check_template_map():
    """A conflicted template skill map fails check:offline by name, and is restored after.

    A `copier update` can leave conflict markers in `.claude/skill-map.json`. The hook then
    drops every rule the template ships and says so only as one line of session context, so
    without this the checks pass while the package has lost all of its reminders.
    """
    template_map = Path(".claude") / "skill-map.json"
    if not template_map.is_file():
        fail(f"{template_map} is missing from the rendered case")
    sound = template_map.read_text()
    try:
        template_map.write_text("<<<<<<< HEAD\n" + sound)
        code, output = run_checks(Path("."))
        if code == 0 or "skill-map.json" not in output or "check_skill_map.py" not in output:
            fail(f"a conflicted {template_map} passed check:offline, or went unnamed:\n{output}")
    finally:
        template_map.write_text(sound)
    code, output = run_checks(Path("."))
    if code != 0:
        fail(f"the restored {template_map} still fails check:offline:\n{output}")


def check_custom_map():
    """A broken project skill map fails check:offline by name; a sound one passes."""
    if CUSTOM_MAP.exists():
        fail(f"{CUSTOM_MAP} already exists in the rendered case; the template must not write it")
    try:
        CUSTOM_MAP.write_text('{"rules": [{"skill": "package-content", "content": ["(unbalanced"]}]}')
        code, output = run_checks(Path("."))
        if code == 0 or "skill-map.custom.json" not in output or "check_skill_map.py" not in output:
            fail(f"a broken {CUSTOM_MAP} passed check:offline, or went unnamed:\n{output}")
        CUSTOM_MAP.write_text('{"rules": [{"skill": "package-content", "paths": ["setup/*.json"]}]}')
        code, output = run_checks(Path("."))
        if code != 0:
            fail(f"a sound {CUSTOM_MAP} failed check:offline:\n{output}")
    finally:
        CUSTOM_MAP.unlink(missing_ok=True)


def check_graph_projection():
    """A ?graph bound in the SELECT clause from a placeholder still counts as projected."""
    spec = importlib.util.spec_from_file_location("pbq", BIN / "check_path_builder_queries.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    placeholder = "SELECT ?link (<{{shuiGraph}}> AS ?graph)\nFROM NAMED <{{shuiGraph}}>\nWHERE { ?s ?p ?link }"
    if not module.projects_graph(placeholder):
        fail("check_path_builder_queries.py misses a ?graph bound from {{shuiGraph}} in the SELECT clause")
    if module.projects_graph("SELECT ?link WHERE { GRAPH ?graph { ?s ?p ?link } }"):
        fail("check_path_builder_queries.py counts a ?graph used only in the WHERE clause as projected")
    # Corporate Memory accepts the magic-variable spelling too, and insisting on the bare one
    # failed every path builder row of a catalog that had chosen it.
    if not module.projects_graph("SELECT ?link ?_graph WHERE { GRAPH ?_graph { ?s ?p ?link } }"):
        fail("check_path_builder_queries.py does not accept ?_graph as the graph column")
    if module.projects_graph("SELECT ?link ?graphism WHERE { ?s ?p ?link }"):
        fail("check_path_builder_queries.py counts a variable merely starting with graph as the column")

def check_header_placement():
    """A query header counts above the PREFIX block and directly above the SELECT alike."""
    spec = importlib.util.spec_from_file_location("aq", BIN / "audit_queries.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    header = "# Lists the gigs.\n# ?gig: the gig\n"
    prefix = "PREFIX ex: <https://example.org/v/>\n\n"
    select = "SELECT ?gig WHERE { ?gig a ex:Gig }"
    for name, text in (
        ("below the PREFIX block", prefix + header + select),
        ("above the PREFIX block", header + "\n" + prefix + select),
        ("with no PREFIX block", header + select),
    ):
        if len(module.split_header(text)[0]) != 2:
            fail(f"audit_queries.py does not see a header written {name}")
    if module.split_header(prefix + select)[0]:
        fail("audit_queries.py invents a header for a query that carries none")


def is_vocabulary_package():
    """True when this case was rendered as a vocabulary package (issue #52)."""
    answers = Path(".copier-answers.yml")
    if not answers.is_file():
        return False
    for line in answers.read_text(encoding="utf-8").splitlines():
        if line.startswith("package_type:"):
            return line.split(":", 1)[1].strip().strip("\"'") == "vocabulary"
    return False


def check_task_tags():
    """task_tags.py tags every kind of task an export holds - a dataset, a custom task and a workflow
    as one file, a transform and a linking task as a directory of their own - and --check then finds
    each one tagged."""
    if is_vocabulary_package():
        return                      # bin/task_tags.py is not rendered for one
    meta = "<MetaData><Label>{0}</Label><Tags> </Tags></MetaData>"
    with tempfile.TemporaryDirectory() as tmpdir:
        project = Path(tmpdir) / "package" / "projects" / "demo"
        files = {
            "config.xml": f"<ProjectConfig>{meta.format('demo')}</ProjectConfig>",
            "dataset/books.xml": f"<Dataset id=\"books\">{meta.format('books')}</Dataset>",
            "transform/books-to-library/rules.xml":
                f"<TransformSpec>{meta.format('books to library')}<Rule>{meta.format('')}</Rule></TransformSpec>",
            "linking/link-authors/linkSpec.xml": f"<LinkSpec>{meta.format('link authors')}</LinkSpec>",
        }
        for name, text in files.items():
            (project / name).parent.mkdir(parents=True, exist_ok=True)
            (project / name).write_text(text)
        register = Path(tmpdir) / "task-tags.json"
        register.write_text(json.dumps({
            "axes": {"role": {"use": "find what a task is for", "several": True,
                              "on": ["project", "dataset", "transform", "linking"],
                              "values": {"demo": "example data", "source": "read by a build",
                                         "generated": "written by a script, not edited in the UI"}}},
            "project-tags": {"demo": ["demo"]},
            "projects": {"demo": {"books": ["source", "demo"], "books-to-library": ["generated"],
                                  "link-authors": ["generated"]}}}))
        tool = [str(BIN / "task_tags.py")]
        write = subprocess.run(tool + ["--write", str(Path(tmpdir) / "package"), str(register)],
                               capture_output=True, text=True)
        check = subprocess.run(tool + ["--check", str(Path(tmpdir) / "package"), str(register)],
                               capture_output=True, text=True)
        if write.returncode != 0 or check.returncode != 0:
            fail(f"task_tags.py did not tag every kind of task:\n{write.stderr}{check.stderr}")
        for name in ("transform/books-to-library/rules.xml", "linking/link-authors/linkSpec.xml"):
            text = (project / name).read_text()
            if "urn:silkframework:tag:generated" not in text.split("</MetaData>")[0]:
                fail(f"task_tags.py --write left {name} untagged")


def main():
    if not BIN.is_dir():
        fail(f"{BIN} does not exist - the template did not ship the checkers")

    missing = [name for name in CHECKERS if not (BIN / name).is_file()]
    if missing:
        fail(f"missing checker(s): {', '.join(missing)}")

    for name in CHECKERS:
        first = (BIN / name).read_text().splitlines()[0]
        if "uv run --script" not in first:
            fail(f"{BIN / name} lost its uv shebang: {first!r}")
        if not os.access(BIN / name, os.X_OK):
            fail(f"{BIN / name} is not executable; check_all.py and the Taskfile run it by path")

    for kind in ("good", "bad"):
        if not (FIXTURES / kind).is_dir():
            fail(f"fixture directory {FIXTURES / kind} is missing")

    check_task_tags()

    code, output = run_checks(FIXTURES / "good")
    if code != 0:
        fail(f"the good fixture failed, which it must not:\n{output}")

    code, output = run_checks(FIXTURES / "bad")
    if code == 0:
        fail(f"the bad fixture passed, so a checker stopped detecting:\n{output}")

    # Each checker has to be the one that caught its own planted fault. A
    # single checker failing on all of them would satisfy the exit code above
    # while the others had quietly gone blind.
    for name in ("check_dangling.py", "check_placeholders.py", "check_paths.py",
                 "audit_queries.py", "check_path_builder_queries.py", "check_charts.py",
                 "typed literals"):
        # The summary pads names to the longest checker name, so match the
        # line by name and verdict rather than by column width.
        if not re.search(rf"^\s+{re.escape(name)}\s+FAIL\s*$", output, re.MULTILINE):
            fail(f"{name} did not report its planted fault in the bad fixture:\n{output}")

    # The bad fixture plants two path builder faults; the ?graph one must be named on its own, or
    # the subclass-split fault would keep the checker red while the graph rule had gone blind.
    if "projects no ?graph" not in output:
        fail(f"check_path_builder_queries.py did not report the row without a ?graph column:\n{output}")

    # The planted chart fault is an encode target the dataset query does not project. Name
    # that rule, or a chart finding of another kind would keep the checker red while the one
    # rule every hand-written chart depends on had gone blind.
    if "column(s) the query does not project" not in output:
        fail(f"check_charts.py did not report the chart encoding an unprojected column:\n{output}")

    # Both halves of the typed-literal check have to bite on their own: rdflib's own
    # ill_typed verdict, which nothing used to read, and the xsd:anyURI lexical check, which
    # rdflib cannot make because it has no converter for that datatype.
    if "not a valid date" not in output:
        fail(f"check_all.py did not report the ill-typed xsd:date literal:\n{output}")
    if "xsd:anyURI holding a character no IRI may carry" not in output:
        fail(f"check_all.py did not report the xsd:anyURI literal with a space:\n{output}")

    check_graph_projection()
    check_header_placement()

    # The package as generated has no catalog, which is a pass with a note
    # rather than a failure - otherwise every new package starts red.
    code, output = run_checks(Path("."))
    if code != 0:
        fail(f"the generated package itself failed the offline checks:\n{output}")

    check_unrunnable()
    check_template_map()
    check_custom_map()

    print("check-offline: ok (good fixture passes, every checker catches its fault, "
          "an unrunnable checker and a broken skill map fail by name)")


if __name__ == "__main__":
    main()
