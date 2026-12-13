#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["rdflib"]
# ///
"""Check the shui:ChartVisualization resources of a shape catalog against their queries.

A chart is three resources that have to agree - the chart, the query it reads and the
widget integration that places it - and every way they stop agreeing renders an empty
chart with no error anywhere. Six of those are findable offline and fail here; two are
worth saying and warn.

1. **Every mandatory property is present.** The platform's shapes put sh:minCount 1 on
   shui:chartType, shui:chartFormType, shui:chartOptions, shui:chartDatasetQuery and
   shui:chartDatasetOptions, and a chart missing one does not render. Options that are not
   valid JSON count the same way.

2. **The two places naming the dataset query agree.** The backend rebuilds a chart's query
   references from shui:chartDatasetOptions alone and ignores shui:chartDatasetQuery on
   read, while every reference check in this package follows the property. A chart whose
   two spellings differ runs one query and is validated against the other, and neither side
   can see it.

3. **The dataset query exists in this package.** The same category as a dangling shape
   reference: nothing will supply the rows.

4. **Every column an option names is one the query projects.** series[].encode targets and
   the eccenca groupBy extension name projected variables, spelled exactly. A typo draws an
   empty chart. Where the projection cannot be read - SELECT *, or a clause this cannot
   parse - the chart is named in a warning rather than failed, because the chart may well
   be correct.

5. **A sankey query projects ?source, ?target and ?value.** The renderer requires those
   three by name and no encode replaces them.

Two warnings. A chart no shui:WidgetIntegration points at appears only in the charts
catalog, which is usually a chart somebody built and never placed. And a value stored in
parameterValueMap for a system placeholder is a preview the renderer overwrites from the
viewing context, so it ships a development instance's IRI and nothing else; a value for any
other key is load-bearing and passes.

    check_charts.py shapes.ttl [more.ttl ...]

Exits non-zero on a failure.
"""

import json
import re
import sys
from pathlib import Path

from rdflib import Graph, URIRef
from rdflib.namespace import RDF, Namespace

SHUI = Namespace("https://vocab.eccenca.com/shui/")

# A brace ends the clause only outside a {{placeholder}}, as in check_path_builder_queries.py.
SELECT_CLAUSE = re.compile(r"\bSELECT\b(.*?)(?:\bWHERE\b|\bFROM\b|(?<!\{)\{(?!\{))",
                           re.IGNORECASE | re.DOTALL)
ALIAS = re.compile(r"\bAS\s+\?(\w+)", re.IGNORECASE)

MANDATORY = (
    ("shui:chartType", SHUI.chartType),
    ("shui:chartFormType", SHUI.chartFormType),
    ("shui:chartOptions", SHUI.chartOptions),
    ("shui:chartDatasetQuery", SHUI.chartDatasetQuery),
    ("shui:chartDatasetOptions", SHUI.chartDatasetOptions),
)

# Keys the renderer substitutes from the viewing context, overwriting whatever is stored.
SYSTEM_KEYS = {"{{shuiResource}}", "{{shuiMainResource}}", "{{shuiGraph}}", "{{shuiProperty}}"}

SANKEY_COLUMNS = ("source", "target", "value")


def projection(text):
    """The variable names the outer SELECT projects, or None when that cannot be read.

    Bare variables count at parenthesis depth 0 only, so the ?x of (COUNT(?x) AS ?value) is
    not a column; the alias of every AS is, wherever it sits.
    """
    body = re.sub(r"#[^\n]*", "", text)
    clause = SELECT_CLAUSE.search(body)
    if clause is None:
        return None
    inner = clause.group(1)
    if inner.strip() in ("*", "DISTINCT *", "REDUCED *"):
        return None

    names, depth, position = [], 0, 0
    while position < len(inner):
        char = inner[position]
        if char == "(":
            depth += 1
        elif char == ")":
            depth = max(0, depth - 1)
        elif char == "?" and depth == 0:
            match = re.match(r"\?(\w+)", inner[position:])
            if match:
                names.append(match.group(1))
                position += match.end() - 1
        position += 1
    names.extend(ALIAS.findall(inner))
    return set(names) or None


def option_columns(options):
    """Column names an option object refers to: every encode target, plus groupBy.

    An integer encode target is positional and names no column, so it is skipped rather
    than reported as a column the query does not project.
    """
    columns = set()
    group_by = options.get("groupBy")
    if isinstance(group_by, str):
        columns.add(group_by)
    for series in options.get("series") or []:
        if not isinstance(series, dict):
            continue
        for target in (series.get("encode") or {}).values():
            for value in (target if isinstance(target, list) else [target]):
                if isinstance(value, str):
                    columns.add(value)
    return columns


def load(paths):
    graph = Graph()
    for path in paths:
        graph.parse(path, format="turtle")
    return graph


def check(paths):  # noqa: C901 - one pass per chart, each rule named where it fails
    graph = load(paths)
    charts = sorted(graph.subjects(RDF.type, SHUI.ChartVisualization), key=str)
    embedded = {str(o) for o in graph.objects(None, SHUI.WidgetIntegration_widget)}

    if not charts:
        print("OK: no charts in this catalog")
        return 0

    failures, warnings = 0, 0
    for chart in charts:
        print(f"{chart}")

        missing = [name for name, predicate in MANDATORY if graph.value(chart, predicate) is None]
        if missing:
            failures += 1
            print(f"     !! missing {', '.join(missing)}")
            continue

        chart_type = str(graph.value(chart, SHUI.chartType))
        declared = graph.value(chart, SHUI.chartDatasetQuery)

        try:
            options = json.loads(str(graph.value(chart, SHUI.chartOptions)))
        except ValueError as error:
            failures += 1
            print(f"     !! shui:chartOptions is not valid JSON: {error}")
            continue
        try:
            dataset = json.loads(str(graph.value(chart, SHUI.chartDatasetOptions)))
        except ValueError as error:
            failures += 1
            print(f"     !! shui:chartDatasetOptions is not valid JSON: {error}")
            continue

        used = dataset.get("iri")
        if not used:
            failures += 1
            print("     !! shui:chartDatasetOptions names no query, so the chart has no dataset")
            continue
        if used != str(declared):
            failures += 1
            print("     !! the two dataset query references disagree - the chart runs the first")
            print(f"        shui:chartDatasetOptions {used}")
            print(f"        shui:chartDatasetQuery   {declared}")

        query = URIRef(used)
        text = graph.value(query, SHUI.queryText)
        if text is None:
            failures += 1
            print(f"     !! dataset query {used} ships no shui:queryText in this package")
            continue

        projected = projection(str(text))
        if projected is None:
            warnings += 1
            print("     ~~ the query's projection cannot be read (SELECT * or an unparsed "
                  "clause), so the columns stay unchecked")
        else:
            unknown = sorted(column for column in option_columns(options) if column not in projected)
            if unknown:
                failures += 1
                print(f"     !! option names column(s) the query does not project: "
                      f"{', '.join(unknown)}")
                print(f"        projected: {', '.join(sorted(projected))}")
            if chart_type == "sankey":
                absent = [column for column in SANKEY_COLUMNS if column not in projected]
                if absent:
                    failures += 1
                    print(f"     !! a sankey query projects ?source, ?target and ?value; "
                          f"missing {', '.join(absent)}")

        if str(chart) not in embedded:
            warnings += 1
            print("     ~~ no shui:WidgetIntegration points at this chart, so it shows only "
                  "in the charts catalog")

        stored = [key for key, value in (dataset.get("parameterValueMap") or {}).items()
                  if key in SYSTEM_KEYS and value]
        if stored:
            warnings += 1
            print(f"     ~~ parameterValueMap stores a preview value for {', '.join(stored)}, "
                  "which the renderer overwrites from the viewing context")

    print()
    print(f"{len(charts)} chart(s), {failures} failing, {warnings} warning(s)")
    if failures:
        print(f"FAIL: {failures} chart finding(s)")
    else:
        print("OK: charts agree with their queries")
    return 1 if failures else 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    absent = [p for p in sys.argv[1:] if not Path(p).exists()]
    if absent:
        sys.exit(f"no such file: {', '.join(absent)}")
    sys.exit(check(sys.argv[1:]))
