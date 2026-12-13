<!-- markdownlint-disable MD012 MD013 MD024 MD033 -->
# Change Log

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](http://keepachangelog.com/) and this project adheres to [Semantic Versioning](https://semver.org/)

## [Unreleased]

TODO: add at least one Added, Changed, Deprecated, Removed, Fixed or Security section

## [1.13.0] 2026-12-13

### Added

- A `charts` skill in every project package: the `shui:ChartVisualization` resources of a shape catalog, the ECharts option object each one carries, the dataset query that fills it and the `shui:WidgetIntegration` that puts it on a form. It covers the things that are invisible in the Turtle - that the query a chart runs is the one named inside `shui:chartDatasetOptions` rather than the one `shui:chartDatasetQuery` points at, that `series[].encode` names the query's projected variables, that `ADVANCED` hides the assisted editor for good, and that a value stored for a system placeholder is a preview the renderer overwrites. `references/chart-types.md` works one chart per type, bar through funnel. Charts were previously two lines in the `shapes` skill's `widgets.md`, which now points here

- `task check:offline` checks the charts of a catalog against their dataset queries, through a new `bin/check_charts.py`. It fails a chart whose option names a column the query does not project, whose two dataset query references disagree, whose query ships no text, whose sankey query lacks `?source`, `?target` or `?value`, and one missing a mandatory property - each of them renders an empty chart with no error anywhere in the product. A chart no `shui:WidgetIntegration` points at, a stored preview value for a system placeholder, and a projection that cannot be read (`SELECT *`) are warnings

### Changed

- Generated packages run cmemc 26.3.0, up from 26.2.1. No command or option a generated task uses has changed; the release brings `package dependencies`, which prints the dependency tree of an installed package, and new `package install` options (`--skip-installed`, `--local-processing`, `--force-dependencies`) that a package can reach through `task cmemc --`


## [1.12.1] 2026-12-12

### Fixed

- `task import` and `task check` are silent again when the offline checks pass. Moving every script to `uv run --script` in 1.12.0 put two lines back into that path: Task echoing the command, and uv announcing `Installed N packages` whenever its cache is cold - a fresh clone, a CI runner, or the first run after an update. The call is now `silent` and uses `uv --quiet`, inside and out, so a passing run before an install prints nothing at all. A failing run still prints everything, a passing one with warnings still prints its one-line count, and `task check:offline` run by hand is still loud

## [1.12.0] 2026-12-12

### Added

- A package keeps local copies out of every skill reminder with a top-level `"exclude"` in its own `.claude/skill-map.custom.json`: a list of globs that takes a file out of *every* rule, the template's included. Gitignored exports and backups of a package's own graphs used to trigger a `vocabulary` or `shapes` reminder on every look, and nothing could stop it - a per-rule `exclude` works inside one rule, and the rules that matched belong to the template. `task check:offline` validates the new key

### Fixed

- A generated package's checks and hooks work on Alpine and other busybox systems. Every shipped script carries the PEP 723 shebang `#!/usr/bin/env -S uv run --script`, busybox `env` has no `-S`, and running a script by path there dies with env's usage message instead: `task check:offline` failed, and in the Claude Code hooks the trailing `|| true` turned it into silence, so the reminders went missing with nothing to show for it. The generated `Taskfile.yaml`, `Taskfile.build-projects.yaml`, `.claude/settings.json` and `bin/check_all.py` now all invoke scripts as `uv run --script <path>`, which behaves identically where `env -S` works. The shebangs and the executable bit stay, but nothing depends on them any more

- `task check:offline` validates the template's own `.claude/skill-map.json`, not just the project's `.claude/skill-map.custom.json`. A `copier update` can leave conflict markers in it, and the skill check hook then drops *every* rule the template ships, saying so only as one line of session context while the checks still passed - so a package could lose all of its reminders silently. A rule of the template's naming a skill the package does not have is still fine: that is what keeps one shared map valid for a vocabulary package

- `task check:offline` no longer fails a node shape that includes one of Corporate Memory's own property shapes. Explore's *New graph* dialog requires `<https://vocab.eccenca.com/shacl/GraphLabel>` on every shape it offers, and the catalog cannot give a system shape a `shacl:path`, so `check_paths.py` reported "no shacl:path at all" for a reference `check_dangling.py` already accepted - the two checks disagreed, and the workaround was to repeat a system triple in the package. A property shape outside the namespaces the catalog defines terms in is now counted as external and named in the summary rather than judged; a row of the package's own that really has no path still fails

## [1.11.1] 2026-12-12

### Fixed

- `task check:offline` no longer reports a SPARQL Construct whose `WHERE` clause holds no triple pattern. Such a query reads nothing - the empty group pattern matches the empty solution exactly once - so the whole-store read the check exists to catch cannot occur, and seeding constant triples this way is an ordinary build step. The advice it gave did silence it, by adding a `FROM` that scopes a query reading nothing, which is the wrong lesson and leaves a line nobody can later justify. A Construct that does read, including through a nested group, still fails when it names no graph

- `task check:offline` accepts `?_graph` as a path builder query's graph column, alongside `?graph`. Corporate Memory treats the two as the same magic variable - the Path Builder documentation names both, as it does `?_linkGraph`/`?linkGraph` - but the check matched the bare spelling only, so a catalog written with the underscore form failed on every path builder row it had, once per node shape reusing the row, each message claiming a column was missing that was in fact there. The message now names both spellings, and the `shapes` and `catalog-queries` references say the two are interchangeable

## [1.11.0] 2026-12-12

### Added

- A package can hang its own offline checks off `task check:offline` without editing it: name them in `AFTER_CHECK_OFFLINE_TASKS`, a space separated list of task names, from the package's own `TaskfileCustom.yaml`. They run after the template's checks, so a failure of those is never hidden behind one of yours, and a hooked task that fails fails the gate - and with it `task import` and `task check`. Until now the only way was to edit `check:offline` in the generated `Taskfile.yaml`, a task the template owns, so every `copier update` touching it conflicted. The `build-projects` and `workflows` guidance for `task layout:check` and `task tags:check` names the variable instead of the `check:custom` that never existed

### Changed

- `package-content` no longer promises that the template's install task will guard a graph the package did not install. That guard belongs to `cmemc`, where it covers every install rather than only the ones run through `task import`, and is tracked as CMEM-8552; the skill now says plainly that nothing checks this today and why the manual comparison before a first install matters. The old text pointed at "issue #43", which inside a generated package reads as that package's own issue 43
- `task import` and `task check` no longer begin with the full output of every offline check. They run them with `--quiet`, which is silent on success and complete on failure: a passing run prints nothing beyond a count of the warnings worth a look (`3 warnings - run task check:offline to see them`), and a failing run prints exactly what a loud run would have, so a verdict always comes with its cause. `task check:offline` itself stays loud - it is the task you run to read the checks - and the exit code is unchanged throughout

### Fixed

- `task build` no longer fails at random in a package with no `v...` tag yet. The version came from the bare short hash `git describe` prints, and SemVer allows a numeric pre-release identifier only without a leading zero - so a hash of seven decimal digits starting with `0`, about one commit in 270, produced `v0.0.0-0721894`, which `cmemc package build` refuses while the next commit builds fine. The fallback now carries the `g` prefix `git describe` itself uses after a tag, giving `v0.0.0-g0721894`. The archive is named accordingly, `<package-id>-v0.0.0-g<hash>.cpa`; a package already carrying a `v...` tag is unaffected

## [1.10.0] 2026-12-11

### Added

- `task check:offline` fails on a typed literal every parser accepts and a strict store refuses, naming the file, the subject and the lexical form. Two kinds: rdflib's own `ill_typed` verdict, which nothing read, so a planted `"2026-13-45"^^xsd:date` passed; and `xsd:anyURI`, which rdflib does not validate at all, checked for characters no IRI may carry - a trailing space inside a fragment is the usual case. GraphDB stores either verbatim and Tentris rejects the whole graph, so this decided whether a package installed at all, and the store's error names a line number in a multi-megabyte body rather than a file. Every `.ttl` is checked, including the graph-description-only files the other checks skip - a change-set or versioning graph is where a saved typo lives on
- `shapes`: packages adding to the page of one class attach their rows to one node shape - with node shapes of their own each package's rows land on a form of their own, and Explore opens the first; rows on Corporate Memory's own forms - read only, one shared row per instance
- `shapes` gained `references/path-builder-queries.md`: the seven uses of a path builder query (subclass split, enriched stored relation, derived shortcut, back-link listing, read-only split, and the catalogued anti-patterns computed link and embedded widget), each with its row, query, validation treatment and `?graph` handling
  - extra columns of a path builder or navigation list query: a column that names a thing projects its IRI, so Explore shows label, icon and link in the reader's language; every listed resource stays one row (group and reduce, a count where several values matter); `shui:ComplexResourceViewerWidget` shows a row comparing candidates as a table
  - the **subclass split** in full - one property, one editable row per leaf class of its range, `shacl:class` at the range, one group per split property, a path builder query and a selectable resources query per row, no inline creation, curated links kept in a graph the build does not clear - grilled and measured on the product data demo (2026-10-07)
- `bin/check_path_builder_queries.py`, run by `check_all.py`: classifies every path builder query row into the seven uses and fails a subclass split whose rows drift from their queries - a missing query, a query not mentioning the path, the leaf as `shacl:class`, `?graph` not bound through `FROM NAMED`/`GRAPH`, rows not sharing one group of their own, or a leaf of the range without a row; warns on inline creation, on a selectable resources query that offers held values, and on the two anti-patterns
  - it fails every path builder query, of any use, that projects no `?graph` column: without it the Business Knowledge Editor's relation lookup fails with HTTP 500 for every resource on its canvas, read-only and derived rows included; `catalog-queries` makes the column a rule instead of a convention
- A `thesauri` skill for project packages: the shape of a SKOS taxonomy that resources are categorized by, who maintains it (taxonomy editor, external term library, seed), linking a standard classification without copying it, what the taxonomy editor reads and writes, icons for schemes and concepts, typing editor-made concepts on use, concept forms, where categorization links are saved, importing a term library; a concept form whose thesaurus has another master answers every `askIf…` query false
- `package-content`: what bundling an ontology and giving it a package of its own each do, that a package id is the author's to structure beyond what the platform requires, and that an install replaces a graph under the same IRI - mint graph IRIs in the package's own namespace, compare before the first install
- `workflows`: a SPARQL task runs against the dataset of a real graph, a handle only where a project has none; staging in a workflow-scoped in-memory dataset, a Knowledge Graph staging graph only for one workflow without replaceable inputs; which ways of starting a workflow overlap; workflows started from Explore run with the user's permissions. `bin/check_workflow_datasets.py`, run by `check:offline`, reports an Update emptying a graph it does not write, overlapping staging and unused datasets
- `workflows`: how the SPARQL Select, Update and Construct tasks behave on a Knowledge Graph and an in-memory dataset, measured - a Construct on a Knowledge Graph input reads the whole store unless its query names the graph, and `FROM`/`GRAPH` against an in-memory input returns nothing without an error; `bin/check_construct_graphs.py`, run by `check:offline`, reports such a Construct
- The task tag register `task-tags.json` declares its own tag axes - each with its use case, the kinds it tags, whether several values may sit on one task, and each value's use case - and may include preset files that several packages share; the template declares no axis. `bin/task_tags.py` keeps the exports in step with it and refuses a tag declared on no axis, on an axis that does not tag that kind, two tags on an axis that allows one, and a missing use case
  - the register names each project by the `project_id` the manifest gives its export, so a project id longer than a manifest path segment allows (30 characters) sits in a shorter folder and keeps its id in the register
- Project packages ship a `workflows` skill for the design of a build project's workflows, so an agent builds a workflow a person can follow and change in the workbench
  - constructs before SPARQL, the minimal input per task, linking natively, optimising a build, phases with in-memory hand-off, responsibilities between tasks and graphs, sticky notes, and the DataIntegration mechanics four packages found on the way
    - testing is recommended, not prescribed: every workflow is tested before a release and after every change, on a test instance; how far a test goes is the package's decision
    - a dataset that clears before execution clears when the run starts, before any guard: clear with the Clear dataset operator after the guard, and never back up into a clearing dataset
  - `task layout` lays out every workflow as a waterfall (`bin/layout_workflows.py`, rewriting only the positions of nodes and sticky notes) and `task layout:check` reports the ones that depart from it; neither runs in `check:offline` or `task export`, so a deliberate arrangement is never overwritten and a package adds `layout:check` to its `check:custom` when it wants the gate
    - one `task layout` satisfies `layout:check` wherever a sticky note was dropped: a note anchors to the node nearest it on the old canvas, so the layout repeats until the canvas no longer changes, and `--check` compares the notes as well as the nodes (`check:layout:case`)
  - `.claude/skill-map.json` reminds of `workflows` on workflow, custom task, transform and linking files, and still of `build-projects` too, since the same file carries a task's tags and description
- `build-projects` holds the project around the workflows: build projects by lifecycle (bootstrap, demo, operational), ids and labels, descriptions, task tags on fixed axes, namespaces as project variables, and migrations as workflows
  - a template variable imported without its `<Value>` resolves to empty in task templates: change variables through cmemc or the UI, or hand-edit an export only with both elements, and a template names only variables defined before it
  - the tags live in one register, `task-tags.json`: `task tags` writes them into the exports, `task tags:check` reports drift, both refuse a register that breaks the tag axes (`bin/task_tags.py`, which also writes a first register from the exports with `--from-exports`)
  - every build project carries the package's tag and its role (`bootstrap`, `demo` or `operational`) as project tags, so the workbench groups a package's projects and tells them apart
  - every build project carries the project tag `from-repository` and says in its description that the next `task import` replaces it, so people sharing a workspace with an agent see which projects an import overwrites
- Property icons: `task icons` (`bin/property_icons.py`) gives every attribute of the package an icon for its meaning - mapped in `icons/property-icons.json`, else the kind of its value, read from its declared range alone - and every mapped relation an icon for its kind with an arrow for its direction, coloured after the domain or range class, embedded in the vocabulary; the shared glyphs ship in `bin/glyphs/`, a package draws its own into `icons/glyphs/`, every glyph is refused unless it is drawing only, and `task check:offline` fails on a missing or stale icon; the `vocabulary` skill's depictions reference describes it, and the template's `check:icons:case` holds it on a fixture

### Changed

- `package-content` covers the manifest's application view entry (`file_type: view` with a `view_id`, the JSON `cmemc admin view export` writes, one configuration per file whose `id` is the declared `view_id`), says that `install --merge` refuses views, and tells a package shipping its view as a config graph how to migrate. The restated list of allowed extensions is gone - that is `manifest_schema`'s to say, and the copy here had drifted; editing a `views/*.json` now reminds of the skill
- `package-content` names the exception to "mint every graph IRI in the package's own namespace": a package that mirrors an outside ontology - QUDT, FOAF, SKOS - ships it at the source's own namespace IRI, because that is what vocabulary registration, an `owl:imports` from a depending package and the source's own `rdfs:isDefinedBy` already name
- The `shapes` skill says that a class the package does not own - from a vocabulary it ships unchanged or depends on, such as QUDT or FOAF - gets its icon from a `foaf:depiction` on the package's node shape, so its resources show an icon in Explore without the package changing the source's vocabulary; the `vocabulary` skill's depictions reference points there
- `shapes`' validation reference writes `shacl:` like the rest of the skill
- The `shapes` skill carries the shape-catalog rules every package needs; an organisation's house style - the `shacl:` prefix, a slug table, a section set with fixed orders, sentence case, roles in parentheses, a shape label scheme, English catalog labels - is that organisation's to keep
  - one set of sections (property groups) per package, used on every form at the same order, a status section first, the overview last, none by link direction, replacing the fixed house-style groups and the advice to give each form its own group
  - rows numbered in steps of 10, editable before read-only before computed; row names in the user's words - no internal abbreviation, an abbreviation users know a thing by stays - and plural for several values; every form text in every language of the vocabulary; a renamed row takes its slug, label and query along; embedding rows and embedded node shapes take no group
  - a computed *Type* row shows only the most specific classes
  - a package class whose instances another node shape also reaches - through `rdfs:subClassOf` or a second type - gets `shacl:order 0`, so its form opens first
  - `askIf…` queries edit and remove a resource only in the graph that holds it, with string placeholders and an empty guard because Explore also runs them without a resource; clone and create decide by graph alone, since Explore passes them no resource
  - validate through the graph that imports what the shapes need, data must satisfy the system shapes, no managed class in a shipped graph users create in, table reports set both flags and carry counts of marks
- `catalog-queries` names a query by its role and lets the slug say it; the exact suffixes are the organisation's
- `catalog-queries` and `shapes` drop `{{shuiMainResource}}`: always `{{shuiResource}}`, and a widget about the page's own resource sits on the page's own node shape
- the strip rule in `shapes/references/validation.md` keeps the subclass split and the enriched stored relation: their path is honest, and a split row's qualified value shape counts would otherwise never be checked
- `shapes/references/paths.md` names the subclass split as the intended subset, not the "they differ" fault
- `catalog-queries` names the three query roles - path builder query, selectable resources query, placeholder values query - and drops "value query", which meant two things; `check_placeholders.py` reports in the same terms
- `catalog-queries` limits "no markup datatype is honoured" to extra columns: a value column typed `sysont:Markdown` renders as markup (checked in the browser)
- `scripts/check-offline.py` matches a checker's verdict by name, not by column width (the summary pads names to the longest checker)
- `thesauri`: a scheme's icon shows the class it collects and a project carries one class glyph, drawn the package's way; the curated categorization graph is named by its role; a notation names its source by a link to the external concept where the classification publishes IRIs, inside the string where it does not - a typed notation shows a "?" badge and cannot be saved in the concept form
- `package-content` says which graphs a package ships by what they hold, since an update with `install --replace` writes every graph of the manifest again: its own content ships filled and is replaced by the newest version, data its workflows rebuild ships holding only its description, and data only its users produce - including a curated categorisation the package only seeds - is not shipped at all: a workflow creates it and uninstalling leaves it; "ship every graph the package writes to" becomes "every graph the package owns"
- `package-content` now states that the integration graph is the package's read-only root: it holds nothing but its description and imports, and neither a workflow nor a form writes into it. Intermediate integration graphs between the data and the root - a product's graph importing its components, say - may hold data of their own and stay editable
- The skills show the marketplace's package layout: a project package keeps its graphs in `graphs/`, its project exports in `projects/` and its images in `images/` (#32)
  - `build-projects` names `projects/<project-id>.zip` and exports into `projects/`; `shapes` wires the catalog as `graphs/shapes.ttl`
  - `package-content` and the README say where a file goes and that a vocabulary package may stay flat; the README states the marketplace's path rule
  - the layout is a recommendation: a package laid out otherwise still builds, and `.claude/skill-map.json` maps both `*/projects/**` and `*/build/**` to `build-projects`, so a package that has not moved keeps its reminders
- `workflows`: a workflow with a replaceable input stages in a graph per run where its queries must name graphs - the key from the input, the graph through every staging node's configuration input, dropped at the end (measured: overlapping runs see only their own); steps are ordered through the dataset a step wrote; `bin/check_workflow_datasets.py` also names a graph rebuilt and read back in such a workflow
- `build-projects` and `workflows` keep what ids, labels, descriptions, variables, migrations, working properties, notes and the layout serve, and leave their spelling to the organisation: a project id names its package and lifecycle, a hand-run workflow's description covers input, preconditions, what it does, result and what to do on failure, the demo refuses production by a variable the bootstrap sets; a graph's label carries the role word of its file
- `build-projects` reaches for constructs first: a SPARQL task only where no construct does the job, and a task generated by a script only when it is a construct whose source is a master in the repository that something else needs too; it no longer calls `sparqlCopyOperator` the workhorse
- `vocabulary` depictions name the palette as Corporate Memory's interface palette
- The `vocabulary` skill: a term's IRI and label always match; a property links to an upper ontology's property with `rdfs:seeAlso`, never `rdfs:subPropertyOf`, while a class may extend an upper ontology's class; German definitions; class colours from a fixed palette with families spaced 360°/n apart, one neutral class in black and dependents in their owner's hue
- The `vocabulary` skill orders a term's predicates as the OWL API writes them (measured with ROBOT 1.10), so a vocabulary saved in Protégé or ROBOT shows no reordering; label casing is the organisation's
- The `vocabulary` skill names every relation (object property) as a verb phrase read from its domain to its range - a verb such as `manages`, or `has` / `is … of` with the role the range plays, such as `hasProductManager` - never as a bare class or role name
- Generated packages are asked for their licence, and a vocabulary package now defaults to `CC-BY-4.0` instead of `Apache-2.0`
  - an ontology is content rather than software, and CC BY is what vocabularies are usually published under; a project package bundles workflows and shapes with its data and keeps `Apache-2.0`
  - the `LICENSE` file and `metadata.license` in `cpa-manifest.json` both follow the answer
  - **a `copier update` of an existing vocabulary package asks the new question**, and accepting the default switches its licence; answer `Apache-2.0` to keep the old one
- The `license` question offers every identifier the marketplace accepts, so a package that redistributes outside content declares that content's licence (the `package-content` skill says when)
  - `Apache-2.0` and `CC-BY-4.0` get their `LICENSE` text from the template; for any other answer `LICENSE` starts as a placeholder for the source's own text, `task build` refuses to run while it is there, and later updates never write over the text
  - **a package that already replaced `LICENSE` by hand** (a W3C or CC BY 1.0 mirror, say) answers its identifier on the next update and gets a conflict in `LICENSE` once: keep its own text
  - **a package whose `license` answer was dropped** by an update to a release without the question (seen on 1.8.0) is asked again, and the default would switch it back; answer the identifier in its manifest
  - `LicenseRef-scancode-unknown` makes an internal package: no `LICENSE`, no manifest entry for it; an update to that answer deletes the root `LICENSE` but leaves the package directory's `LICENSE` link behind - delete it
- The publish job and `task publish` refuse to run while `ECCENCA_MARKETPLACE_URL` is unset: without it `cmemc package publish` publishes to `https://eccenca.market`, so a package meant for a self-hosted marketplace went public on its first merge to main. A package published to eccenca.market sets `ECCENCA_MARKETPLACE_URL=https://eccenca.market` in its CI variables once

### Fixed

- A vocabulary package no longer receives the build-project tasks `layout`, `layout:check`, `tags` and `tags:check`, nor `bin/layout_workflows.py` and `bin/task_tags.py`. They work on `projects/` and `task-tags.json`, which a package holding one graph file and no project cannot have. `task icons` stays: a vocabulary package has attributes to draw
- `task icons` and its check read only the `.ttl` files git tracks. A local export or backup of the package's own graphs, in a git-ignored folder, was merged into the same graph, so a class could take its colour from an older copy of itself: `icons:check` passed on the maintainer's machine and failed in CI, which has no ignored files. Outside a git checkout every file is still read
- `task check:offline` now recognises a query header written below the `PREFIX` block, where Corporate Memory's export puts the prefixes and the header reads best - directly above the `SELECT` it maps. Such a header was counted as a body comment and the query reported as documenting nothing; a header above the `PREFIX` block still counts, so no query has to move. The `catalog-queries` example shows the placement
- `task check:offline` no longer fails a form row whose path is declared on a *subclass* of the node shape's target class - a manager's direct reports on an employee form. The row is filled for those instances and empty for the rest, which is how an optional row for a specialised property belongs on the general form; it is now a warning. It still fails with `shacl:minCount` above zero, which demands a value from every instance of the target, and still fails for a domain or range unrelated to it
- `task check:offline` no longer warns on a form row over a standard annotation property (`rdfs:label`, `skos:prefLabel`, `dcterms:description` and their siblings). They carry no `rdfs:domain` by design and the `shapes` skill recommends sharing exactly such rows, so the warning buried the rows that really cannot be judged - a property of the package's own, which still warns
- The skill check hook no longer reminds of the `vocabulary` skill for every graph that carries an `owl:Ontology` header: an application view graph, a settings graph and the generated `example.ttl` declare one without defining a term. `owl:Class`, `owl:ObjectProperty`, `owl:DatatypeProperty` and the `*vocab*.ttl` path still catch a real vocabulary
- `task check:offline` no longer reports a catalog that adds a row to one of Corporate Memory's own forms (`<system node shape> sh:property <row>`, the row in a system group) as dangling: only namespaces the file types a resource in count as the catalog's own, whatever prefixes the file binds

## [1.9.1] 2026-11-25

### Added

- The README of the template and the README of a generated package link to the package development documentation and to its manifest reference (dependencies with version constraints, application views, version revisions)

### Fixed

- The template no longer states that a vocabulary package cannot declare dependencies: it cannot depend on Python packages, but it may depend on other vocabulary packages. `copier.yaml`, the README, `CLAUDE.md` and the `package-content` and `template-triage` skills say so; the dependency questions stay with project packages, and a vocabulary package adds such a dependency to `cpa-manifest.json` by hand

## [1.9.0] 2026-11-23

### Added

- `task cmemc -- <args>` runs the pinned cmemc release for commands no task wraps

### Changed

- Generated packages no longer use the locally installed cmemc: every task that runs cmemc - `build`, `check`, `import`, `export`, `delete`, `publish` - runs the release pinned as `CMEMC_VERSION` in `Taskfile.yaml` (26.2.1) through `uvx`, so a package can no longer be built or published with a development version of cmemc
  - the generated GitLab pipeline no longer installs cmemc itself and uses the same pinned release, so `Taskfile.yaml` is now the only place the version is set; this repository's GitHub workflow no longer installs cmemc either
  - cmemc is no longer a prerequisite of a generated package, uv is; setting `CMEMC` in `.env` (e.g. `CMEMC=cmemc`) runs another cmemc on purpose
  - the shipped `package-content`, `build-projects`, `shapes` and `catalog-queries` skills run cmemc commands as `task cmemc -- <args>`

- The `shapes` skill says that a class the package does not own - from a vocabulary it ships unchanged or depends on, such as QUDT or FOAF - gets its icon from a `foaf:depiction` on the package's node shape, so its resources show an icon in Explore without the package changing the source's vocabulary; the `vocabulary` skill's depictions reference points there

## [1.8.0] 2026-10-18

### Added

- Generated packages now ship a skill check hook, `.claude/hooks/skill-check.py`, so that the session reads the skill covering a file at the moment it changes the file
  - an edit of a file that `.claude/skill-map.json` maps to a skill, and a shell command that names such a file, get a reminder naming the skill and its `SKILL.md`; the hook never denies anything, so no session, subagent or resumed session is locked out of its package
  - `content` patterns match RDF files only (`.ttl`, `.trig`, `.nt`, `.ttl.graph`, `.ttl.imports`), so prose, code and the skill map itself get no reminder for mentioning an RDF term
  - `.claude/skill-map.json` maps the shipped skills and belongs to the template; a project adds its own rules in `.claude/skill-map.custom.json`, which the template never writes, and switches the reminders off with an empty `.claude/no-skill-check`
  - a broken rule in `.claude/skill-map.custom.json` is dropped on its own and named in the reminder, and `task check:offline` fails on it by name (`bin/check_skill_map.py`), so a project rule never goes quiet unnoticed
  - `task check` smoke tests the hook in every test case (`check:skillhook:case`)

### Changed

- Every Python script a generated package ships - the hooks in `.claude/hooks/` and the checkers in `bin/` - is a PEP 723 script with a `uv run --script` shebang and is run by path, so [uv](https://docs.astral.sh/uv/) is now a prerequisite for working in a generated package with Claude Code - without it the hooks stay silent rather than block, so the skill reminders and the template feedback are simply missing; `task check:offline` calls `bin/check_all.py` by path, and `check_all.py` calls each checker the same way
- `task check:offline` stops with an install hint when uv is missing, and a checker that cannot be run fails with one line instead of a traceback
- `task import` runs the offline checks before it uninstalls the installed package, so a failed check leaves the instance as it was

## [1.7.0] 2026-10-06

### Added

- Generated packages now ship `bin/`, a set of offline RDF checks that need no Corporate Memory connection and no credentials, and a `task check:offline` that runs them
  - they report dangling `sh:property` / `sh:node` / `sh:group` / `sh:sparql` references, the `shui:QueryPlaceholder` declarations, every property shape's `shacl:path` against the vocabulary, the shipped queries against the documenting-a-query convention, and any graph no parser accepts
  - two of those mistakes are invisible until after an install and one of them then reports success: a dangling reference makes the SHACL service answer HTTP 500 for **every** graph on the instance, and a `shacl:path` that reaches nothing leaves `shacl:class`, `shacl:nodeKind` and every cardinality on that row with nothing to check
  - `task check` and `task import` both run the checks first - `import` because it is the task that puts a catalog on a live instance
  - the build fails only where something is actually broken: a dangling reference, a `shacl:path` that is a placeholder or not type-correct, a capitalised projection variable, a placeholder key written inside a comment, a value query carrying a parameter, an undeclared custom placeholder key, or a graph no parser accepts
  - the documentation conventions - a missing `dcterms:description`, a header that does not list the projection, an undeclared *built-in* placeholder key - print as warnings rather than failing, because a catalog can be complete and still be documented loosely, and failing on that buries the findings that do name a fault
  - **a package whose catalog has a real fault will go red on the next `copier update`.** That is the point of the checks, but it does mean a `copier update` can turn a pipeline red without anything in the package having changed
  - a file declaring `shui:SparqlQuery` counts as a catalog even with no shape beside it, so a package shipping nothing but queries is checked rather than skipped
  - they need [uv](https://docs.astral.sh/uv/), which resolves `rdflib` from each script's inline PEP 723 metadata - no install step and no Python project in the generated repository
- Two authoring skills, bringing the shipped set to six
  - `vocabulary` for every package type: predicate order, the `skos:definition` substitution principle and what belongs in `rdfs:comment` instead, label casing, head-final class names, classifying by intention, and a reference covering the `foaf:depiction` every class wants
  - `catalog-queries` for project packages: which column Corporate Memory takes as the value, why a projection variable may not be capitalised, how to document a query, and references for query placeholders and the `?graph` column
- `package-content` gained graph ownership - listing a graph is what makes uninstall clean - with a reference describing the four-graph layout a package shipping instance data wants, and the warning that a dataset writing with `clearGraphBeforeExecution` deletes the shipped graph description on every run
- `shapes` gained the conventions for cardinalities, slugs, `shacl:name` versus `rdfs:label`, and a reference on why every property shape needs a real `shacl:path`
- `package-content` also documents the lock an interrupted `package install` leaves behind, which makes every later install fail with a message that does not name the cause, and the rules note that the generated tasks pass no `-c` and so act on the default connection
- `package-content` also says to commit before `task build`, because a dirty tree names the archive for a state that lives on no commit, and scopes the namespace-dependency rule to project packages, because `cmemc` rejects a vocabulary manifest carrying any dependency

### Changed

- `bin/` is template owned, like `Taskfile.yaml`, `.gitlab-ci.yml` and `.claude/`: the session end check reports an edit there, and the shipped rules say so
- Reusing one property shape across node shapes is now scoped. It stays the right call for a domain-free annotation row such as `comment`, and is called out as wrong where the path is typed or the values come from a query, because one `shacl:path` cannot be type-correct for two target classes

## [1.6.0] 2026-09-24

### Added

- Generated packages now ship a `.claude/` directory: rules describing which files the template owns and where project specific additions go, a `template-feedback` skill that drafts an issue for the template's tracker, and a session end check that notices when a template owned file got in the way
  - the check is a blocking `Stop` hook and speaks only on evidence; a package switches it off with an empty `.claude/no-template-feedback` file
  - nothing is filed without the user seeing the exact issue text and confirming it
  - `.claude/settings.json` ships a tool permission allowlist: `task build`, `task check` and `task clean` run without a prompt, so note that a generated package's `task check` installs and uninstalls against the Corporate Memory deployment `CMEM_BASE_URI` points at. Filing an issue is deliberately not on that list
- Three authoring skills in the same directory: `package-content` (what `cpa-manifest.json` must declare, the licence rules, and how to check a package without a Corporate Memory connection), `build-projects` (DataIntegration project exports and workflow tasks) and `shapes` (the SHACL/shui shape catalog that drives the Explore UI)
  - vocabulary packages receive `package-content` only, since a build project and a shape catalog are things they do not have

### Changed

- The README now has a *Package Types* section explaining what the `package_type` answer decides - what each type ships, why a vocabulary package is asked no dependency questions, and which authoring skills a project package receives on top

### Fixed

- The header of the generated `Taskfile.yaml` now names `TaskfileCustom.yaml`, the filename it actually includes, instead of `TaskfileCustom.yml`

## [1.5.0] 2026-09-16

### Added

- A `marketplace` answer: answering no leaves the publish job out of the generated `.gitlab-ci.yml`, so internal packages no longer fail their pipeline on `main` for a missing marketplace credential

## [1.4.0] 2026-09-03

### Added

- The `github_page` answer now fills the homepage, source and issues URLs of the package manifest, which its help text promised but nothing implemented

### Changed

- `example.ttl` ships with the `owl:Ontology` declaration and vann namespace metadata that `register_as_vocabulary` requires, so the default generated package no longer contradicts the documentation
- Removed the workflow badge from the generated README, which could only ever 404 because the template ships no github workflow

### Fixed

- Derive the package version with `git describe --tags`, so that lightweight release tags are no longer silently published as `v0.0.0-<sha>`
- Set `GIT_DEPTH: 0` in the gitlab pipeline, so that `git describe` can see release tags outside the default shallow clone
- Escape package metadata in `cpa-manifest.json`, so that quotes or backslashes in the package name or description no longer produce an invalid manifest
- Quote the copier version specifier in the github workflow, which the shell parsed as a redirection instead of a version floor
- `task check` no longer rewrites the global git `init.defaultBranch` setting of the machine it runs on
- `task publish` honours `DIST_DIR` and reports a missing archive instead of failing with a bare file-not-found
- `task clean` also removes `*.cpa` archives now, as its description always claimed
- Explain the actual naming rule when a `package_id` is rejected, and derive a valid default from directory names containing underscores or capitals
- Corrected the generated structure and the Python prerequisite in the template README

## [1.3.0] 2026-09-03

### Added

- Documentation on the `owl:Ontology` declaration and the `vann:preferredNamespacePrefix` / `vann:preferredNamespaceUri` metadata needed when using `register_as_vocabulary`

### Changed

- Use cmemc 26.2.1 in gitlab and github pipelines
- Use eccenca-python v3.13.13 image in gitlab pipeline
- Bump github actions: checkout v7, setup-task v3, setup-python v7

## [1.2.2] 2026-08-26

### Fixed

- Disable the interrupt of gitlab pipelines to not have pipelines cancel and leave lock file artifacts wrongfully on the configured instance

## [1.2.1] 2026-08-25

### Fixed

- Use cmemc 26.2.0 in gitlab pipeline to ensure that dependency resolution works correctly against remote marketplace services

## [1.2.0] 2026-06-12

### Changed

- split maintainer and marketplace documentation


## [1.1.0] 2026-05-05

### Added

- build task handles language tag metadata of manifest automatically (needs cmemc 26.1.2)


## [1.0.0] 2026-04-27

### Added

- export task now extracts project archives to enable better version control (needs cmemc 26.1.1)

### Changed

- gitlab: use cmemc 26.1.1


## [0.9.7] 2026-03-16

### Fixed

- use bugfix python image


## [0.9.6] 2026-03-15

### Changed

- gitlab: publish can fail

### Fixed

- gitlab: use cmemc 26.1.0rc6


## [0.9.5] 2026-03-15

### Changed

- gitlab: use cmemc 26.1.0rc6
- publish to eccenca.market now


## [0.9.0] 2026-02-25

### Changed

- gitlab: use cmemc 26.1.0rc5
- gitlab: check for ECCENCA_MARKETPLACE_ACCOUNT and ECCENCA_MARKETPLACE_PASSWORD variables


## [0.8.0] 2026-02-11

### Changed

- gitlab: run publish only on main or master


## [0.7.0] 2026-01-30

### Changed

- rename manifest to `cpa-manifest.json`
- upgrading to cmemc RC3

### Added

- extend gitginore: .DS_Store


## [0.6.0] 2026-01-27

### Added

- documentation
  - more examples
- gitlab
  - resource group for check job


## [0.5.1] 2026-01-26

### Fixed

- gitlab build plan
- tests


## [0.5.0] 2026-01-26

### Added

- example graph
- adding more features to the manifest by default (readme, license, changelog)

### Changed

- upgrading to cmemc RC2
- preserving symlinks to re-use LICENSE, README and CHANGELOG
- improving the Taskfile with git checks
- remove Taskfile template for better maintenance
- replacing the tests

### Fixed

- tests
- unneeded workflow parts


## [0.4.0] 2026-01-20

### Changed

- reorder questions

### Added

- comment question (incl. input length validation)
- input validation for name and description

## [0.3.0] 2026-01-20

### Added

- add explicit `--vcs-ref` in example command
- add input validation to enforce non empty `package_name` and `package_description`

### Changed

- update generated structure, clarify default license


## [0.2.0] 2026-01-19

### Added

- README, CHANGELOG, CONTRIBUTING templates

### Removed

- dynamic license selection

### Changed

- Apache License 2.0 used by default


## [0.1.0] 2026-01-19

### Added

- simple package test case
- test case for a package with dependencies
- initial commit

