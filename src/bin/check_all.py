#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["rdflib"]
# ///
"""Run every offline check in this toolkit over a Corporate Memory package directory.

The checks answer questions that a SHACL validation run cannot, because the catalog has
to be installed before validation can say anything — and two of these mistakes make the
install itself useless: a dangling reference turns every graph's validation into an HTTP 500,
and a path that matches nothing turns every constraint on its row into a no-op that reports
success. Running them from the working tree catches both before an install.

    check_all.py <package-dir> [--quiet]

``--quiet`` is silent on success and complete on failure: nothing is printed for a run where
every check passes, bar one line counting the warnings a reader may want, and a run that fails
prints exactly what a loud run would have. The exit code is unchanged either way. `task import`
and `task check` use it, because the checks run there as a gate rather than as a report; `task
check:offline` stays loud, since that is the task you run to read them.

The Turtle files are classified by what they contain rather than by name, so no file naming
convention is assumed:

* a **shape catalog** declares a shacl:NodeShape or a shui:ShapeCatalog;
* a **vocabulary** declares an owl:Class or an owl:*Property.

A graph-description-only file — a data or integration graph shipped holding just its own
metadata — matches neither and is skipped. Its typed literals are still checked: every
.ttl is parsed here, and a change-set or versioning graph is exactly where a typo a user
saved once lives on.

Every check here is driven by a shape catalog, so a package holding none — a vocabulary
package, or one whose catalog is not written yet — passes with a note. This runs as a build
gate, and a package with nothing to answer for has not failed anything.

A file no parser accepts is the exception: that fails, because `cmemc package build` ignores
RDF syntax entirely and such a graph installs only as an error.

Where the project maps its properties to icons, it also checks that `property_icons.py` finds every
icon written and drawing only; that needs the vocabulary alone, so a vocabulary package is checked
too.

It also validates the project's own skill map, `.claude/skill-map.custom.json`, with
`check_skill_map.py`, and names it in the combined summary: a broken rule there takes
the skill check hook's reminders away without a word in the session.

And it runs `check_construct_graphs.py` over the exported build projects: a SPARQL Construct
reading a Knowledge Graph dataset without naming its graph copies the whole store, and the run
that does it succeeds; and `check_workflow_datasets.py`: an Update whose clearing output dataset
stands for a graph it never writes, overlapping staging, and datasets nothing uses.

Exits non-zero if any check fails.
"""

import re
import subprocess
import sys
from pathlib import Path

from rdflib import Graph, Literal
from rdflib.namespace import OWL, RDF, XSD, Namespace

SH = Namespace("http://www.w3.org/ns/shacl#")
SHUI = Namespace("https://vocab.eccenca.com/shui/")

BIN = Path(__file__).resolve().parent

# A shui:SparqlQuery counts as a shape catalog here even with no shape beside
# it. A package can ship nothing but queries, and classifying such a file as
# neither left audit_queries and check_placeholders - the two checks that are
# entirely about queries - never running over the one package built to hold
# them.
SHAPE_MARKERS = (SH.NodeShape, SH.PropertyShape, SHUI.ShapeCatalog,
                 SHUI.SparqlQuery, SHUI.SparqlOperation)
VOCAB_MARKERS = (OWL.Class, OWL.ObjectProperty, OWL.DatatypeProperty, RDF.Property)


# Characters no IRI may carry. rdflib has no value converter for xsd:anyURI, so every lexical
# form passes its own ill_typed check - and a strict store rejects the whole graph over one of
# them. A trailing space inside a fragment is the usual case: a user typo, captured in an
# exported graph where it stays forever.
NOT_IN_AN_IRI = re.compile(r'[\s<>"{}|\\^`\x00-\x20]')


def bad_literals(graph):
    """Typed literals a strict store will refuse, as "subject predicate lexical" lines.

    Two kinds. rdflib already computes `ill_typed` for the datatypes it converts, and nothing
    read it, so a planted "2026-13-45"^^xsd:date passed. And xsd:anyURI, which rdflib does not
    convert at all, gets a lexical check of its own. GraphDB stores either verbatim and
    Tentris rejects the graph, so whether the package installs depends on the deployment.
    """
    found = []
    for subject, predicate, obj in graph:
        if not isinstance(obj, Literal) or obj.datatype is None:
            continue
        if obj.ill_typed:
            reason = f"not a valid {obj.datatype.split('#')[-1]}"
        elif obj.datatype == XSD.anyURI and NOT_IN_AN_IRI.search(str(obj)):
            reason = "xsd:anyURI holding a character no IRI may carry"
        else:
            continue
        found.append(f"{subject} {predicate} \"{obj}\" - {reason}")
    return found


def classify(path):
    """("shapes" | "vocab" | "both" | None | "unparseable: …", the bad literals of the file)."""
    graph = Graph()
    try:
        graph.parse(path, format="turtle")
    except Exception as error:  # noqa: BLE001 - a broken file is a finding, not a crash
        return f"unparseable: {error}", []
    bad = bad_literals(graph)
    types = set(graph.objects(None, RDF.type))
    is_shapes = bool(types & set(SHAPE_MARKERS))
    is_vocab = bool(types & set(VOCAB_MARKERS))
    if is_shapes and is_vocab:
        return "both", bad
    if is_shapes:
        return "shapes", bad
    if is_vocab:
        return "vocab", bad
    return None, bad


def run(script, files, quiet):
    """Run one check as a subprocess; return (exit code, output)."""
    # Through `uv run --script`, not by path: the PEP 723 shebang is `#!/usr/bin/env -S ...`,
    # and busybox `env` has no `-S`, so running a checker by path fails on Alpine with env's
    # usage message instead of the check. uv resolves each checker's dependencies either way.
    command = ["uv", "run", "--quiet", "--script", str(BIN / script), *[str(f) for f in files]]
    try:
        result = subprocess.run(command, capture_output=True, text=True)
    except OSError as error:
        # a checker that lost its executable bit, or a missing uv: one FAIL line, not a traceback
        output = f"FAIL: cannot run {script} ({error})"
        if not quiet:
            print(output)
        return 126, output
    output = result.stdout + result.stderr
    if not quiet:
        print(output.rstrip())
    return result.returncode, output


# The two ways a checker here marks something it noticed but did not fail on: a WARN column in
# a table, and a `~~ ` prefix on a line of its own. Both are per item, so these count warnings
# rather than checkers.
WARNING_LINE = re.compile(r"^\s*~~ |(?<![A-Z])WARN(?![A-Z])")


def count_warnings(output):
    """How many warnings a checker's output carries."""
    return sum(1 for line in output.splitlines() if WARNING_LINE.search(line))


class Report:
    """Output buffer that lets quiet mode stay silent on success and complete on failure.

    Loud mode prints as it goes, which is what someone running the task by hand asked for.
    Quiet mode keeps everything until the verdict is known: nothing is printed for a run that
    passes, and a run that fails prints exactly what a loud run would have.
    """

    def __init__(self, quiet):
        self.quiet = quiet
        self.held = []

    def say(self, line=""):
        if self.quiet:
            self.held.append(line)
        else:
            print(line)

    def flush(self):
        for line in self.held:
            print(line)
        self.held.clear()


def check_skill_map(root, report):
    """Run check_skill_map.py over the project the package directory lies in; None outside one.

    It is not about RDF, but it belongs to the same gate: a broken project rule takes
    the skill check hook's reminders away without a word in the session. Silent on
    success, so it prints only what is wrong.
    """
    for folder in (root.resolve(), *root.resolve().parents):
        if (folder / ".copier-answers.yml").is_file():
            code, output = run("check_skill_map.py", [folder], quiet=True)
            if code != 0:
                report.say(output.rstrip())
            return "check_skill_map.py", code
    return None


def check_construct(root, report):
    """Run check_construct_graphs.py over the build projects; None when there are none.

    Not about RDF either: a Construct on a Knowledge Graph input that names no graph reads
    the whole store, and nothing fails - the foreign triples land in the package's graph.
    Silent on success, so it prints only what is wrong.
    """
    if not any((root / top).is_dir() for top in ("projects", "build")):
        return None
    code, output = run("check_construct_graphs.py", [root], quiet=True)
    if code != 0:
        report.say(output.rstrip())
    return "check_construct_graphs.py", code


def check_datasets(root, report):
    """Run check_workflow_datasets.py over the build projects; None when there are none.

    An Update emptying a clearing dataset's graph it never writes succeeds silently; the
    warnings (overlapping staging, dead datasets) are printed, and do not fail the gate.
    """
    if not any((root / top).is_dir() for top in ("projects", "build")):
        return None
    code, output = run("check_workflow_datasets.py", [root], quiet=True)
    lines = [l for l in output.splitlines() if l.startswith(("WARN", "FAIL", "  !!"))]
    if lines:
        report.say("\n".join(lines))
    return "check_workflow_datasets.py", code


def passed_early(extra, message, report, warnings=0):
    """The end of a run with no catalog checks: the other checks' verdict decides."""
    failed = [s for s, code in extra if code != 0]
    report.say()
    if failed:
        report.say(f"FAIL: {', '.join(failed)} failed ({message.lower()})")
        report.flush()
        return 1
    report.say(f"OK: {message}")
    return verdict(report, warnings)


def verdict(report, warnings):
    """Close a passing run: silent when quiet, bar one line where there is something to read."""
    if not report.quiet:
        return 0
    if warnings:
        plural = "" if warnings == 1 else "s"
        print(f"{warnings} warning{plural} - run task check:offline to see them")
    return 0


def check(directory, quiet=False):
    root = Path(directory)
    report = Report(quiet)
    extra = [c for c in (check_skill_map(root, report), check_construct(root, report),
                         check_datasets(root, report)) if c]
    turtle = sorted(p for p in root.rglob("*.ttl") if p.is_file())
    if not turtle:
        report.say(f"{root}")
        return passed_early(extra, "no .ttl file here, so there is nothing to check", report)

    shapes, vocab, skipped, unparseable = [], [], [], []
    refused = []
    report.say(f"{root}")
    for path in turtle:
        kind, bad = classify(path)
        report.say(f"  {path.relative_to(root)}: {kind or 'no shapes or vocabulary terms — skipped'}")
        if kind in ("shapes", "both"):
            shapes.append(path)
        if kind in ("vocab", "both"):
            vocab.append(path)
        if kind is None:
            skipped.append(path)
        if kind and kind.startswith("unparseable"):
            unparseable.append(path)
        for note in bad:
            refused.append((path, note))

    # A file no parser accepts is a certain install failure that `package
    # build` does not catch - it checks the manifest against the directory and
    # ignores RDF syntax entirely. Fail here, and before the no-catalog pass
    # below, so a package whose only catalog is unparseable cannot slip through
    # as "nothing to check".
    if unparseable:
        report.say()
        names = ", ".join(str(p.relative_to(root)) for p in unparseable)
        report.say(f"FAIL: {len(unparseable)} file(s) no parser accepts: {names}")
        report.flush()
        return 1

    # A typed literal every parser accepts and a strict store refuses is a certain install
    # failure on that store, and the store's own error names a line number in the body it
    # received, not a file or a subject. It joins the other checks rather than returning here,
    # so one run still reports everything it can - the file parses, so there is more to say.
    if refused:
        report.say()
        report.say(f"FAIL: {len(refused)} typed literal(s) a strict store will refuse")
        for path, note in refused:
            report.say(f"  !! {path.relative_to(root)}: {note}")
    extra.append(("typed literals", 1 if refused else 0))

    # The icon check needs only the vocabulary, so it runs for a vocabulary
    # package too, before the shape-catalog checks below.
    warnings = 0
    if vocab:
        # Property icons are opt-in: without icons/property-icons.json it passes with a note.
        code, output = run("property_icons.py", ["--check", root], quiet)
        if quiet:
            report.say(output.rstrip())
        extra.append(("property_icons.py", code))
        if code == 0:
            warnings += count_warnings(output)

    if not shapes:
        # Every other check here is driven by a shape catalog, so a package
        # without one - a plain vocabulary package, or one not yet written - has
        # nothing more to answer for. This runs as a build gate, so that is a pass.
        return passed_early(
            extra, "no shape catalog found, so there is nothing more to check", report, warnings
        )

    plan = [
        ("check_dangling.py", shapes),
        ("check_placeholders.py", shapes),
        ("check_paths.py", shapes + vocab),
        ("audit_queries.py", shapes),
        ("check_path_builder_queries.py", shapes + vocab),
        ("check_charts.py", shapes),
    ]

    results = list(extra)
    for script, files in plan:
        report.say()
        report.say("=" * 100)
        report.say(f"== {script}  {' '.join(f.name for f in files)}")
        report.say("=" * 100)
        code, output = run(script, files, quiet)
        # In quiet mode run() printed nothing, so the banner above needs its output beneath it
        # for the failure case; in loud mode run() already printed it.
        if quiet:
            report.say(output.rstrip())
        results.append((script, code))
        if code == 0:
            warnings += count_warnings(output)

    report.say()
    report.say("=" * 100)
    report.say("== combined summary")
    report.say("=" * 100)
    width = max(len(s) for s, _ in results)
    for script, code in results:
        report.say(f"  {script:{width}}  {'PASS' if code == 0 else 'FAIL'}")
    if not vocab:
        report.say("  note: no vocabulary file found, so every shacl:path was unjudgeable")
    if skipped:
        report.say(f"  note: {len(skipped)} file(s) skipped as neither shapes nor vocabulary")

    failed = [s for s, code in results if code != 0]
    report.say()
    if failed:
        report.say(f"FAIL: {len(failed)} of {len(results)} checks failed: {', '.join(failed)}")
        report.flush()
        return 1
    report.say(f"OK: all {len(results)} checks passed")
    return verdict(report, warnings)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    flags = [a for a in sys.argv[1:] if a.startswith("-")]
    if len(args) != 1:
        sys.exit(__doc__)
    if not Path(args[0]).is_dir():
        sys.exit(f"not a directory: {args[0]}")
    sys.exit(check(args[0], quiet="--quiet" in flags or "-q" in flags))
