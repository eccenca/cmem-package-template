# Widgets

An aggregate - a count, a per-year breakdown, a line-up table - is not a
property of the resource, so it does not belong in a property shape. It belongs
in a widget.

## The chain

```text
NodeShape ──shui:WidgetIntegration_integrate──▶ shui:WidgetIntegration
                                                  (rdfs:label, rdfs:comment, shacl:order)
   ├─ shui:WidgetIntegration_group ──▶ shacl:PropertyGroup
   └─ shui:WidgetIntegration_widget ─▶ shui:TableReport
                                          (shui:TableReport_hideHeader / _hideFooter)
                                          └─ shui:TableReport_query ─▶ shui:SparqlQuery
```

```turtle
gigos:widget-visitors-per-year a shui:WidgetIntegration ;
  rdfs:label "Visitors per year"@en ;
  rdfs:comment "How many gigs this band played each year, and how many people were there."@en ;
  shacl:order 10 ;
  shui:WidgetIntegration_group gigos:group-overview ;
  shui:WidgetIntegration_widget gigos:report-visitors-per-year .
```

## Two things the schema will not tell you

**`shui:WidgetIntegration_group` is optional in the schema and mandatory in
practice.** A widget without it belongs to no group, and the UI renders it
*above* the form instead of inside it. Only ten of the sixteen widget
integrations on a stock deployment set it, so an example copied from the global
catalog is as likely to teach the bug as the fix.

**`shui:TableReport_hideHeader` hides the search box and the column titles
together.** There is no search-specific property - a table report carries only
`hideHeader`, `hideFooter` and `query` - so the two cannot be separated. A
report worth searching keeps its header and tolerates the search field; a
single-value report hides both header and footer, because there is nothing to
search and a column title would only repeat the widget's label.

**Set both flags, always.** The catalog's own validation reports a table report
that carries only one of `hideHeader` and `hideFooter`.

**Counts of marks belong in a table report, not in a badge.** A table on the
resource that aggregates them - class, finding, count - is computed live and
needs no stored property or summary. Give the class and finding cells IRIs, so
they render as links to the resources, and the count a number; a clean result
shows one row saying so rather than an empty table.

## The query

The query takes `{{shuiResource}}` and may be a plain `SELECT … GROUP BY`
returning aggregate literals - which is why a widget needs no invented property
to hang on.

**A widget reports on the resource of the node shape it sits on.** On an
embedded node shape that is the embedded resource; a widget about the page's own
resource therefore goes on the page's own node shape. `{{shuiMainResource}}` is
deprecated - don't use it (the `catalog-queries` skill, placeholders).

Other widget types exist - `shui:ChartVisualization` and `shui:WorkflowTrigger`.
A chart is the `charts` skill: its option object, the dataset query behind it
and the integration that places it on the form.
A property shape takes a resource viewer through `shui:viewResourcesWithWidget`:
`shui:ComplexResourceViewerWidget` shows a path builder query's extra columns as
a table (`path-builder-queries.md`, Extra columns). A
table report is the one to reach for first because it is the most predictable.
