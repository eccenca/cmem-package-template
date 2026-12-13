# A chart per type

One worked chart per type: the question it answers, the projection its query
needs, and the option object that reads it. The option objects are printed
formatted here; in the catalog each ships as one escaped line in
`shui:chartOptions`, and the chart's `shui:chartDatasetOptions` repeats the
query IRI in full (`SKILL.md`, The five properties).

The domains are invented. Copy the structure, not the column names.

## bar - a magnitude per category

`ASSISTED`. The everyday chart: one row per category, one number each.

```sparql
# Open findings per status for the inspection being viewed.
#
# ?status: the status label, one per bar
# ?findings: how many open findings carry it
SELECT ?status (COUNT(?finding) AS ?findings) WHERE {
  <{{shuiResource}}> ex:hasFinding ?finding .
  ?finding ex:status/skos:prefLabel ?status .
} GROUP BY ?status ORDER BY DESC(?findings)
```

```json
{
  "grid": { "containLabel": true },
  "xAxis": { "type": "category", "axisLabel": { "interval": 0, "rotate": 30 } },
  "yAxis": [{ "type": "value", "minInterval": 1 }],
  "series": [{ "type": "bar", "encode": { "x": "status", "y": "findings" } }],
  "tooltip": { "trigger": "item" }
}
```

`"minInterval": 1` keeps a count axis off half-units. `"interval": 0` on the
axis label prints every category rather than every other one, which is what
makes a chart look like it lost rows.

### bar with groupBy - a second dimension

Project the grouping column as well and name it in `groupBy`; each of its
distinct values becomes a series, stacked or clustered by the series options.

```sparql
# Copies per location, split by genre.
#
# ?location: the shelf location, one bar group each
# ?genre: the genre, one series each
# ?copies: how many copies
SELECT ?location ?genre (COUNT(?copy) AS ?copies) WHERE { … }
GROUP BY ?location ?genre
```

```json
{
  "groupBy": "genre",
  "xAxis": { "type": "category" },
  "yAxis": [{ "type": "value", "minInterval": 1 }],
  "series": [{ "type": "bar", "stack": "copies", "emphasis": { "focus": "series" } }],
  "legend": { "show": true, "type": "scroll", "top": 0 },
  "grid": { "containLabel": true, "top": 40 },
  "tooltip": { "trigger": "item" }
}
```

The series carries no `encode` here: `groupBy` builds one series per distinct
value and feeds them itself. A scrolling legend is worth setting whenever the
number of groups is not fixed by the data model.

## line - a value over time

`ASSISTED`. Same contract as `bar`, read as a direction rather than a
comparison. Project a sortable time column and order by it; the chart draws the
rows in the order the query returns them.

```sparql
# Documents published per month.
#
# ?month: YYYY-MM, one point each
# ?documents: how many documents were published in it
SELECT ?month (COUNT(?document) AS ?documents) WHERE { … }
GROUP BY ?month ORDER BY ?month
```

```json
{
  "xAxis": { "type": "category", "name": "month" },
  "yAxis": [{ "type": "value" }],
  "series": [{ "type": "line", "encode": { "x": "month", "y": "documents" } }],
  "tooltip": { "trigger": "axis" }
}
```

`"trigger": "axis"` shows every series at the hovered point, which is what a
time axis wants; `"item"` shows only the point under the cursor.

## barLine - a count and a rate together

`ASSISTED`. Two series over one category axis, each on its own value axis.
`shui:chartType` is `"barLine"` and the series are one `bar` and one `line`.

```sparql
# Deliveries and on-time share per month.
#
# ?month: YYYY-MM, one point each
# ?deliveries: how many deliveries
# ?onTime: the share that arrived on time, 0..1
SELECT ?month (COUNT(?delivery) AS ?deliveries) (AVG(?punctual) AS ?onTime) WHERE { … }
GROUP BY ?month ORDER BY ?month
```

```json
{
  "xAxis": { "type": "category", "name": "month" },
  "yAxis": [
    { "type": "value", "position": "left" },
    { "type": "value", "position": "right" }
  ],
  "series": [
    { "type": "bar", "name": "deliveries", "datasetIndex": 0, "encode": { "x": "month", "y": "deliveries" } },
    { "type": "line", "name": "onTime", "datasetIndex": 0, "yAxisIndex": 1, "encode": { "x": "month", "y": "onTime" } }
  ],
  "tooltip": { "trigger": "axis" }
}
```

`yAxisIndex` on the second series is what puts the rate on the right axis;
without it a share between 0 and 1 is drawn flat against a count.

## pie - a part-whole split

`ASSISTED`. `encode` takes `itemName` and `value`, not `x` and `y`.

```sparql
# Share of export value per commodity for the country being viewed.
#
# ?commodity: the commodity label, one slice each
# ?exportValue: its export value
SELECT ?commodity (SUM(?value) AS ?exportValue) WHERE {
  <{{shuiResource}}> ex:exports ?export .
  ?export ex:commodity/skos:prefLabel ?commodity ; ex:value ?value .
} GROUP BY ?commodity ORDER BY DESC(?exportValue)
```

```json
{
  "grid": { "containLabel": true },
  "legend": { "show": true },
  "tooltip": { "trigger": "item" },
  "series": [{ "type": "pie", "radius": "50%", "encode": { "itemName": "commodity", "value": "exportValue" } }]
}
```

Keep the slices few. A query that can return thirty commodities wants a
`LIMIT` and an "other" row, or a bar chart.

## sankey - a flow between two sets

`ADVANCED` in practice, because the useful options are styling ones. The query
contract is positional and strict: **`?source`, `?target`, `?value`**, in that
order, and the series carries no `encode`. A query of another shape produces an
error on the form rather than a chart.

```sparql
# Which component families feed which assemblies, as wide as the number of parts.
#
# ?source: the component family
# ?target: the assembly it is built into
# ?value: how many parts connect them
SELECT ?source ?target (COUNT(DISTINCT ?part) AS ?value) WHERE { … }
GROUP BY ?source ?target
```

```json
{
  "series": [{
    "type": "sankey",
    "emphasis": { "focus": "adjacency" },
    "nodeGap": 8,
    "label": { "fontSize": 11 },
    "lineStyle": { "color": "gradient", "curveness": 0.5 }
  }],
  "tooltip": { "trigger": "item" }
}
```

A sankey wants a few dozen links at most. Aggregate one level up in the query
rather than drawing every individual part.

## heatmap - a matrix of one measure

`ADVANCED` - the assisted editor does not know the type, and `visualMap` is the
part that makes it readable.

```sparql
# How often each pair of requirement and component appears together.
#
# ?requirement: the requirement, one column each
# ?component: the component, one row each
# ?links: how many links connect them
SELECT ?requirement ?component (COUNT(?link) AS ?links) WHERE { … }
GROUP BY ?requirement ?component
```

```json
{
  "xAxis": { "type": "category", "axisLabel": { "rotate": 40, "interval": 0 } },
  "yAxis": { "type": "category", "axisLabel": { "interval": 0 } },
  "visualMap": { "min": 0, "max": 16, "calculable": true, "orient": "horizontal", "left": "center", "bottom": 0, "dimension": 2 },
  "grid": { "containLabel": true, "bottom": 70, "top": 30 },
  "tooltip": { "trigger": "item" },
  "series": [{ "type": "heatmap", "encode": { "x": "requirement", "y": "component", "value": "links" }, "label": { "show": true } }]
}
```

`visualMap.dimension` is the **column index** of the measure, counted from the
projection - the third projected variable is `2`. Its `max` is a fixed number:
pick one the data will not outgrow, or the colour scale stops discriminating.

## funnel - stages of one process

`ADVANCED`. `encode` takes `itemName` and `value` like a pie; `"sort": "none"`
keeps the stages in the order the query returns them, which is the whole point
of a funnel.

```sparql
# How many items reach each stage of the review process.
#
# ?stage: the stage label, ordered by ?position
# ?items: how many items reached it
SELECT ?stage (COUNT(?item) AS ?items) WHERE { … }
GROUP BY ?stage ?position ORDER BY ?position
```

```json
{
  "tooltip": { "trigger": "item" },
  "series": [{
    "type": "funnel",
    "sort": "none",
    "gap": 2,
    "encode": { "itemName": "stage", "value": "items" },
    "label": { "show": true, "position": "inside", "formatter": "{@stage}: {@items}" }
  }]
}
```

`{@column}` in a formatter reads a projected column by name - the same names
`encode` uses.

## Anything else ECharts offers

A type outside this list is `ADVANCED` and otherwise no different: the dataset
is the query's result, `encode` maps projected columns onto whatever that type
reads, and the
[ECharts option reference](https://echarts.apache.org/en/option.html) says what
each one takes. Check the result on a form before shipping it - nothing in the
package validates an option beyond the column names.
