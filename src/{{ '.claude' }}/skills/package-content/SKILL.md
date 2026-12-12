---
name: package-content
description: Add, remove or fix the content a Corporate Memory package ships - graphs, project exports, images - and keep cpa-manifest.json in step with it. Use when a file is added to or removed from the package directory, when a build fails on the manifest, when a graph should register as a vocabulary, or when the package licence has to be declared.
---

# The manifest is the contract

Everything this package ships is declared in `cpa-manifest.json`, and `cmemc`
enforces the match in **both** directions:

- a file in the package directory that the manifest does not list fails the
  build with `PackageContentError: Some paths are not described in the manifests
  file_spec list`
- an entry that names a file which is not there fails with `Some file_spec paths
  are not present in the package`

There are no ignored extras. A `.DS_Store`, a leftover export sidecar or a
dangling symlink each fail the build, and the second message is what a broken
symlink looks like.

So adding content is always two edits: the file, and its `files[]` entry.

## Where the field reference lives

Do not learn the manifest format from this file - it does not repeat it, on
purpose, so there is nothing here to drift out of date.

When the `cmem-marketplace` MCP server is connected, it is authoritative:

- `manifest_schema` - the full schema
- `manifest_check` - validates a manifest; note it reads the manifest only and
  cannot see the directory, so it never catches an undeclared file
- `manifest_example` - a worked example
- `package_build_guide` - the build process end to end

Otherwise read the *Package Manifest* section of the template's README:
<https://github.com/eccenca/cmem-package-template>.

## Rules the build enforces on paths

- at most **one** directory level below the package directory
- lowercase path segments of 2-30 characters

Which extensions a path may carry is the schema's business and it grows - a
fifth file kind arrived with application views. Read `manifest_schema` rather
than a list here; the one in this skill had already drifted once.

## Where a file goes

A project package keeps its graphs in `graphs/`, its project exports in
`projects/` and its images in `images/` - the layout the marketplace's
`package_build_guide` describes, so an author, a reviewer or an agent who knows
the marketplace finds a file where it expects it. A vocabulary package, one
graph and an icon, may stay flat. Nothing enforces the folders: a package laid
out otherwise still builds, and moves when its maintainer chooses (`git mv`,
then the `file_path` of each entry, then every script and task that names the
old path - `task check:offline` and `task build` before and after).

## What each kind of entry is for

The fields belong to `manifest_schema`. What that cannot tell you is which kind
a file wants and what the repository has to do about it:

- **graph** - a `.ttl`. `import_into` names the graphs that import *this* one,
  which is the opposite direction from the one people expect.
- **project** - a DataIntegration export. The repository keeps it unzipped so
  it is diffable; the manifest names the `.zip` and the build re-zips on the
  fly. See the `build-projects` skill if this package has one.
- **view** - an Explore application view, as the JSON `cmemc admin view export`
  writes: an array holding **exactly one** configuration whose `id` equals the
  manifest's `view_id`, so a package cannot advertise one view and install
  another. Install creates it after the graphs and the projects and an
  uninstall removes it before them, and `install --merge` refuses views
  outright - update such a package with `--replace`.
- **image** - an icon or the marketplace picture.
- **text** - the entry `README.md`, `CHANGELOG.md` and `LICENSE` need. Easy to
  miss, because they arrive as symlinks the template already declared. If you
  remove and later restore a `LICENSE` - see the licence matrix below - this is
  the shape to restore it with, not a `file_role: license` invented at the top
  level.

A package that still ships its view the old way - a graph holding a
`c:WorkspaceConfiguration` with `c:json.config`, listed with
`import_into: ["https://ns.eccenca.com/data/config/"]` - migrates by putting
the content of `c:json.config` into `views/<view-id>.json` wrapped in a
one-element array, then dropping the graph file and its manifest entry for a
view entry. Needs Corporate Memory 26.2 or later on the installing instance.

`register_as_vocabulary` is decided by content, not preference. It requires the
graph to declare an `owl:Ontology` **at the graph IRI**, carrying
`vann:preferredNamespacePrefix` and `vann:preferredNamespaceUri`. Registering a
shape catalog or a plain dataset silently registers no prefix.

## Listing a graph is what makes the package own it

Ownership is what makes uninstall clean. A graph that only a workflow creates
appears in no manifest, so uninstalling the package leaves it behind as an
orphan that nothing will ever remove. And `cmemc package install --replace` -
which is what an update runs - writes **every** graph of the manifest again.
So what a graph holds decides whether it ships:

- **The package's own content** - the vocabulary, the shape catalog, the
  queries, the views, reference lists, the findings its checks use - ships
  filled. Every update replaces it with the newest version, which is what it
  is for.
- **Data the package can rebuild** - what its workflows write from their
  sources - ships holding nothing but the graph's own description. The graph
  is created at install time and removed on uninstall; installing creates it
  **empty**, and re-installing with `--replace` empties it again, so the
  populating workflow has to run after both. Say so in `DOCUMENTATION.md`.
- **Data only its users can produce** - a library someone catalogued, the
  receipts of a household book, the categorisation users curate in a form even
  where the package seeds its first version - is **not shipped**. In the
  manifest it would be emptied by every update. A workflow creates such a
  graph instead, and uninstalling leaves it behind on purpose;
  `DOCUMENTATION.md` says how to remove it.

**Ship every graph the package owns**, even one with no content of its own - a
file holding nothing but the graph's own description is enough.

`install --replace` uninstalls the installed version first, and that deletes
every graph its manifest listed. So a graph you **stop** shipping is deleted
one last time by the update that removes it from the manifest; a migration in
the new version runs too late. Tell users in `CHANGELOG.md` to export it before
that update and import it again afterwards. *The test: an
update that replaces the graph must lose nothing anyone but the package
wrote.*

For the graph layout a package shipping instance data wants, and what the
pipeline then has to assert for itself, see
`references/graph-architecture.md`.

## Dependencies have to cover every namespace the graphs use

This section is about project packages. A vocabulary package may depend on
other vocabulary packages only - one that imports and extends another, say.
`cmemc` rejects a vocabulary manifest with a `python-package` dependency
(`Vocabulary Packages do not allow python-package dependencies.`), and a
marketplace refuses one whose dependency is not a vocabulary package when the
version is published. The template asks a vocabulary package no dependency
question, so such an entry is added to `dependencies` by hand.

In a project package a `dependency_type: marketplace-package` entry is needed
for **every** namespace the shipped graphs mention - `w3c-rdf-vocab`, `w3c-rdfs-vocab`,
`w3c-owl-vocab`, `w3c-xsd-vocab`, `w3c-sh-vocab`, `w3c-skos-vocab`,
`foaf-vocab` and so on. Without them the terms do not resolve on a bare
instance, which is the deployment this package will eventually meet.

## Bundling an ontology or giving it a package of its own

Whether the ontology ships inside the package that uses it or as a vocabulary
package of its own is the author's choice. What each way does:

- **Bundled**, the package installs on its own, and the ontology changes in the
  same commit as the forms, queries and data that use it.
- **A vocabulary package of its own** can be installed without any of them, so
  another package can build on the ontology without inheriting its forms or
  data. A vocabulary package holds exactly one graph and declares no dependency;
  the shape catalog, queries and everything else that works with the ontology
  then live in project packages that depend on it.
- **A dependency binds both ways**: a package cannot be installed without the
  packages it depends on, and a package cannot be uninstalled while another
  still depends on it.

## Naming a package

A `package_id` is two to five lowercase segments (the template's validator)
and unique on the marketplace; the template derives it from the repository's
name, `<package_id>-package`. Everything else is the author's: the id follows
how the model is split into packages and how the publishing organisation names
its products, and a first segment naming the publisher keeps it from colliding
with another publisher's. *A partner's modelling method and a customer's
repository conventions stay theirs.*

## An install replaces a graph under the same IRI

`cmemc package install --replace` writes every graph of the manifest, whatever
the instance already holds under that IRI, and an uninstall deletes those
graphs again. So a package replaces a graph somebody else made when its graph
IRI is already in use on the instance - an ontology or shape catalog first made
by hand there, a package built from an instance's own graphs, a graph under one
of Corporate Memory's own IRIs. Shipping the system query catalog
`https://ns.eccenca.com/data/queries/` replaces the instance's whole catalog.

- **Mint every graph IRI in the package's own namespace** - for the content the
  package authors.
- **A package that mirrors an outside source ships it at the source's own
  namespace IRI**, not one of the package's: `http://qudt.org/schema/qudt/`,
  `http://xmlns.com/foaf/0.1/`, `http://www.w3.org/2004/02/skos/core#`. That
  IRI is what vocabulary registration, an `owl:imports` from a depending
  package and every `rdfs:isDefinedBy` of the source's terms already name, so a
  second IRI of the package's own would register the ontology twice and leave
  every dependant importing a graph nobody else knows. Where the source
  publishes versioned IRIs beside an unversioned one, ship the unversioned one.
  This is the same exception the licence rule makes for redistributed content,
  and it is where the comparison below matters most: an instance may already
  hold the source, loaded by hand.
- **Before the first install on an instance**, list its graphs
  (`cmemc graph list`) and compare them with the manifest's `graph_iri`s. A
  match this package did not install is somebody else's graph: take it over
  only on purpose, after an export of it. Nothing checks this for you: an
  install writes every graph of the manifest whatever the instance holds under
  that IRI, and the uninstall that follows deletes it. Making `cmemc package
  install` refuse such a graph, with an explicit option to take it over, is
  CMEM-8552.

## Exporting from an instance leaves files you must not ship

`cmemc graph export` writes sidecars next to each `.ttl`:

| Sidecar | Holds | Goes into | Written |
| --- | --- | --- | --- |
| `<name>.ttl.graph` | the graph IRI | `graph_iri` | always |
| `<name>.ttl.imports` | the graphs that import this one | `import_into` | only with `--include-import-statements` |

Neither extension is legal in a manifest, so **transcribe them into the entry
and then delete them**. Skipping that step is the single most common way a build
fails after an export.

Export with `--include-import-statements`, or no `.imports` file appears at all
and the absence looks exactly like "this graph has no importers". Getting that
wrong costs nothing at build time and everything at install time: the graph
ships without being wired into the graph that imports it, and nothing complains.

Read the direction of `.imports` carefully: a file listing
`https://example.org/integration/` means the integration graph imports *this*
graph, not the other way round.

## Declaring the licence

`metadata.license` accepts open source and open data identifiers plus the
`LicenseRef-scancode-unknown` sentinel. **None of them means proprietary.** The
marketplace additionally rejects a package that ships a `LICENSE` file while the
identifier is unspecified:

| `metadata.license` | `LICENSE` file shipped | Result |
| --- | --- | --- |
| a real SPDX identifier | yes | valid - and declares the content open |
| `LicenseRef-scancode-unknown`, or omitted | yes | **invalid** - `License file found but no license specified.` |
| `LicenseRef-scancode-unknown` | no | valid |

An internal package therefore declares `LicenseRef-scancode-unknown` and ships
**no** `LICENSE` file in the package directory - the notice stays at the
repository root. The `README.md` and `CHANGELOG.md` symlinks are unaffected.

**A package that redistributes outside content declares that content's
licence** - a published ontology, a unit catalogue, a code list - whenever the
identifier is in the list, and always for share-alike content (CC BY-SA, ODbL,
CDLA-Sharing), whose derivatives must carry it. A user reads
`metadata.license` as the licence of what they install. Answer the template's
`license` question with it, so the manifest and every later `copier update`
follow it. The template carries the text of `Apache-2.0` and `CC-BY-4.0`
only; for any other answer `LICENSE` starts as a placeholder, `task build`
refuses to run until the source's own text replaces it, and an update never
writes over that text again. Content without an open licence is not copied
into a package at all - link it instead.

Nothing technical stops an internal package from being published. Whether the
pipeline has a publish job at all depends on how `marketplace` was answered when
this package was generated; where it exists, publication happens on
`main`/`master`, so staying on `develop` is the control.

## An interrupted install leaves a lock behind

Once it has happened, every later install fails with "Another process locked
the package project", and nothing about the message suggests that the cause is
a previous run rather than the package.

The pinned cmemc release carries `--ignore-lock` on both `package install` and
`package uninstall` for exactly this. The manual equivalent is deleting
`mp-lock.json` from the `marketplace-packages` project over the workspace files
API.

## The version is never written by hand

`package_version` in the manifest stays `0.0.0`. The real version comes from
`git describe --tags --always --dirty`: a `vX.Y.Z` tag passes through, anything
else becomes `v0.0.0-<describe>`. **Releasing is tagging.** `task build` has a
precondition on `git describe`, so the repository needs at least one commit.

**Commit before `task build`.** A dirty working tree makes `git describe` append
`-dirty`, so the archive is named for a state that lives on no commit and can
never be rebuilt from the repository. Nothing else stops this.

## Two READMEs, and why

`DOCUMENTATION.md` at the repository root is what the marketplace frontend
renders; the package directory's `README.md` is a symlink to it, because the
marketplace expects that exact name inside the package. The repository's own
`README.md` faces whoever maintains this repository and is **not** shipped.
Prose written for users of the package belongs in `DOCUMENTATION.md`.

**Do not open `DOCUMENTATION.md` with the package name or a restatement of its
description.** The frontend already prints `package_name` and
`package_description` directly above it, so an opening line that repeats either
costs the reader the first thing they look at. Open with what the package
actually gives them.

`CHANGELOG.md` and, where present, `LICENSE` are symlinked the same way. Edit
the originals at the root, never the links.

## Checking without a Corporate Memory instance

`task check` needs a live deployment: it installs and uninstalls the package.
Two things run offline and catch most of what it would.

`task check:offline` runs the checks in `bin/` over the package directory -
dangling references, query placeholders, every `shacl:path` against the
vocabulary, and the shipped queries. It needs no instance and no credentials,
and `task check` and `task import` both run it first. Two of the mistakes it
catches are invisible until after an install, and one of them then reports
success.

A build into a temporary directory catches every manifest and content problem:

```bash
task cmemc -- package build <package_dir> --output-dir /tmp/pkg-check --version v0.0.0-test --replace
```

`task cmemc` runs the cmemc release the package's tasks are pinned to, so the
check builds with the same cmemc a release would; an installed cmemc may be a
different version, and a development build of it has written manifests an
older Corporate Memory cannot install.

**A clean build is not a validation pass.** `package build` checks the manifest
against the directory and ignores RDF syntax errors entirely - a `.ttl` that no
parser accepts builds happily and fails at install. `task check:offline` parses
every graph, so running it covers that gap too.
