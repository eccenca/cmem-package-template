---
name: charts
description: Author the charts a shape catalog ships - the shui:ChartVisualization resource, its ECharts option object, the dataset query that fills it, and the widget integration that puts it on a form. Use when a chart is added or edited, when a chart renders empty or shows the same data on every resource, when choosing between a chart and a table report, or when a chart type beyond the assisted five is needed.
---

# Charts in a shape catalog

A chart is a `shui:ChartVisualization` in the shape catalog, next to the query
that fills it. It carries an [ECharts](https://echarts.apache.org/en/option.html)
option object as a JSON string, points at a `shui:SparqlQuery` for its data, and
reaches a form through a `shui:WidgetIntegration` - three resources for one
picture, and the mismatches between them are where charts break.

A chart stores no data. The query runs when the form opens, its result becomes
the chart's dataset, and the option object says which projected column feeds
which axis.

`task check:offline` reports a dangling dataset query, an option that names a
column the query does not project, the two chart properties disagreeing about
the query, a sankey query of the wrong shape and a missing mandatory property.
A chart nobody embeds and a stored preview value print as warnings.

## A chart or a table report

**Reach for a table report first.** It is the most predictable widget and it
reads exactly as its query projects (the `shapes` skill,
`references/widgets.md`). A chart earns its place where the *shape* of the
answer is the answer:

- a magnitude compared across categories, read at a glance rather than from
  numbers - a bar chart
- a value against time, where the direction matters more than any one point - a
  line chart, or `barLine` when a count and a rate share a page
- a part-whole split of one total, with few enough parts to label - a pie chart
- a flow between two sets of things - a sankey

**Four rows and a number each is a table.** A pie of four slices takes more
vertical space than the table it replaces and reads less precisely; the chart
has to show something the eye does better than the column.

## The five properties

```turtle
ex:findingsByStatusChart a shui:ChartVisualization ;
  rdfs:label "Findings by status"@en ;
  rdfs:comment "How many open findings sit in each status, for the inspection being viewed."@en ;
  shui:chartType "bar" ;
  shui:chartFormType "ASSISTED" ;
  shui:chartOptions "{\"grid\":{\"containLabel\":true},\"xAxis\":{\"type\":\"category\"},\"yAxis\":[{\"type\":\"value\",\"minInterval\":1}],\"series\":[{\"type\":\"bar\",\"encode\":{\"x\":\"status\",\"y\":\"findings\"}}],\"tooltip\":{\"trigger\":\"item\"}}" ;
  shui:chartDatasetQuery ex:findingsByStatusQuery ;
  shui:chartDatasetOptions "{\"iri\":\"https://example.org/shapes/findingsByStatusQuery\",\"index\":0,\"parameterValueMap\":{}}" .
```

All five are mandatory - the platform's own shapes put `sh:minCount 1` on each
of them - and a chart missing one does not render.

**The query a chart actually runs is the one named inside
`shui:chartDatasetOptions`, not the one `shui:chartDatasetQuery` points at.**
The backend rebuilds a chart's query references from that JSON alone and
ignores the property on read, while every reference check in this package
follows the property. The two disagreeing is therefore invisible from both
sides: the chart runs one query, the tooling validates the other. Write the
same IRI in both, and write it in full in the JSON - no prefix is expanded
there.

`index` is `0`. It numbers the datasets of a chart, and nothing in the fleet
has ever needed a second one.

**Give the chart a readable IRI in the package namespace.** A chart created in
the editor is named `…/shui/ChartVisualization/<uuid>`, which says nothing in a
diff and nothing in the catalog list. `ex:findingsByStatusChart` next to
`ex:findingsByStatusQuery` says what both are for.

**Keep the option JSON on one line.** It is a string literal, so every quote is
escaped; the editor writes it back as one line and a re-export would undo any
formatting.

## What the option object holds

It is an ECharts option with two eccenca additions, and one thing that must
*not* be there.

**No `dataset` key.** The rows arrive at runtime from the query; writing a
dataset into the options stores data in the catalog that the renderer then
replaces. No shipped chart in the fleet carries one.

**`series[].encode` names the query's projected variables**, as names rather
than indexes:

| Chart type | What `encode` takes |
|---|---|
| `bar`, `line`, `barLine` | `x` and `y` |
| `pie`, `funnel` | `itemName` and `value` |
| `heatmap` | `x`, `y` and `value` |
| `sankey` | nothing - the query projects `?source`, `?target`, `?value` |

**`groupBy` splits one column into a series each.** It is an eccenca extension,
not ECharts: the named column's distinct values each become a series, so a
query projecting location, genre and count charts one bar group per location
with one series per genre. Without it the chart draws one series per `encode`
entry.

`eccenca.height` is accepted but no shipped chart sets it; the form decides the
height.

Everything else is plain ECharts - `grid`, `legend`, `tooltip`, `axisLabel`
rotation for long category names. `"grid": {"containLabel": true}` is worth
setting whenever labels are more than a few characters, or they are cut off.

## Assisted or advanced

`shui:chartFormType` decides which editor a user gets, and it is not a label on
the JSON - it is a commitment.

**`ASSISTED` is the default. Use it whenever the chart is one of the five types
the assisted editor can build**: `bar`, `line`, `barLine`, `pie`, `sankey`.
Write options the assisted form would itself produce - series, axes, legend,
tooltip, grid, encode - so that a user who opens the chart can keep editing it
there.

**`ADVANCED` is a one-way door.** Once a chart is advanced the editor hides the
assisted tab entirely, and the switch is only offered behind a warning dialog.
Nobody gets back to the assisted form without rewriting the chart.

Go advanced deliberately, for:

- a chart type outside the five - `heatmap`, `funnel`, `scatter` and the rest
  of ECharts work, and the assisted editor simply does not know them
- option structures the assisted form cannot regenerate - `visualMap`, gradient
  `lineStyle`, `label.formatter`, a second `yAxisIndex`

**An `ASSISTED` chart carrying options the assisted form could not produce is
the worst of both**: the editor offers to rebuild it and silently drops what it
does not understand. If the options went beyond the form, say so in the
property.

## The dataset query

**The query lives in the same catalog file as the chart.** Chart, query and the
widget integration that shows them are one unit to read and one unit to move.

**Its projection is the chart's contract.** Every `encode` target is a
projected variable name, spelled exactly; a typo renders an empty chart with no
error. Project exactly the columns the chart uses, and aggregate in SPARQL -
`GROUP BY` and `COUNT` belong in the query, never in the option object.

**Parameterise the query so one chart serves every resource of a class.** A
chart on a form is drawn for the resource being viewed: `{{shuiResource}}` in
the query text is what scopes it. A query without a placeholder shows every
resource the same picture - which is right for an overview chart and a bug
everywhere else. The keys and their traps are the `catalog-queries` skill,
`references/placeholders.md`.

**A value stored in `parameterValueMap` for a system placeholder is a preview,
not a setting.** The renderer substitutes `{{shuiResource}}`, `{{shuiGraph}}`
and `{{shuiProperty}}` from the viewing context and overwrites whatever is
stored. What stays is a development instance's resource IRI, shipped in the
package, pointing at data the customer does not have. Ship
`"parameterValueMap": {}` unless a **non-system** key is stored there - those
are not overridden and are load-bearing.

**A sankey query projects `?source`, `?target` and `?value`.** The renderer
says so in an error on the form when it does not, and no `encode` fixes it.

## Putting the chart on a form

A chart reaches a form through a widget integration, never through
`shui:provideChartVisualization` - that property is deprecated and nothing in
the fleet uses it.

```turtle
ex:Inspection-NodeShape shui:WidgetIntegration_integrate ex:findingsByStatusWidget .

ex:findingsByStatusWidget a shui:WidgetIntegration ;
  rdfs:label "Findings by status"@en ;
  shacl:order 10 ;
  shui:WidgetIntegration_group ex:overviewGroup ;
  shui:WidgetIntegration_widget ex:findingsByStatusChart .
```

The integration itself - which node shape integrates it, why the group is
mandatory in practice, how the order behaves - is the `shapes` skill,
`references/widgets.md`, which owns those rules for every widget type. Only two
of them are specific to charts: a chart reports on the resource of the node
shape it is integrated into, so a chart about the page's own resource belongs
on the page's own node shape rather than on an embedded one; and the chart's
own `rdfs:label` is what the charts catalog lists it under, while the widget's
label is what the form shows.

**A chart no widget integration points at appears only in the charts catalog**,
not on any form. Two such charts exist in the fleet, both with editor UUID
IRIs: leftovers from building a chart and never placing it. If a chart is meant
to stand alone, say so in its comment.

**Charts go last on a form**, in the overview section after everything that is
edited, so they do not push editable fields below the fold (the `shapes` skill).

## What nothing checks

`check_charts.py` sees structure: columns, references, mandatory properties. It
cannot tell you that a bar chart has forty categories, that two series share a
scale that hides one of them, or that the question the chart answers is one
nobody asked. Open the form on a development instance and look at it.

## Going further

- `references/chart-types.md` - a worked chart per type: the question it
  answers, the projection its query needs, and its option object
