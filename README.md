<!-- markdownlint-disable MD012 MD013 MD024 MD033 -->
# Corporate Memory Package Template

[![workflow][build-shield-main]][github-actions]
[![workflow][build-shield-develop]][github-actions]
[![version][version-shield]][changelog]
[![copier][copier-shield]][copier]
[![eccenca Corporate Memory][cmem-shield]][cmem]

A [Copier](https://copier.readthedocs.io/) template for creating [eccenca Corporate Memory (Marketplace) packages](https://go.eccenca.com/feature/marketplace-packages).

## Package Types

`package_type` is the first question the template asks, and it is more than a
label: it decides what the generated manifest declares, which further questions
you are asked, and which authoring skills the package receives.

### Vocabulary Package (`vocabulary`)

A vocabulary package ships a single RDFS/OWL ontology: the classes, properties
and annotations of one schema. Keeping it on its own is the point of this type -
other packages can then reuse exactly the ontology they need, instead of pulling
in a bloated all-in-one project that happens to carry it as well.

Its graph entry is declared with `register_as_vocabulary: true`, so installing
the package does not only load the graph, it registers it in the vocabulary
catalog of Corporate Memory, where it becomes available to the tools that build
on it. This is also why the graph needs an `owl:Ontology` declaration carrying
VANN namespace metadata, see [Graphs](#graphs).

A marketplace vocabulary package cannot depend on Python packages, and the only
marketplace packages it may depend on are other vocabulary packages - a
vocabulary that imports and extends another one, for example. The template
therefore does not ask for `python_dependencies` or `vocab_dependencies`; add
such a dependency to the `dependencies` of `cpa-manifest.json` by hand.

### Project Package (`project`)

A project package is the generic type, and the one without limitations: it
ships everything else a Corporate Memory setup could need, and several of them
at once - DataIntegration project exports (`.zip`), data and shape graphs,
images. If a package is not exactly one ontology, it is a project package.

Its graph entries are generated with `register_as_vocabulary: false`, because
they carry data rather than schema - a package that also wants to register a
vocabulary can still set the flag on an individual file entry.

A project package may depend on Python packages (typically cmem plugins,
installed from PyPI) and on other marketplace packages. The template asks for
both and turns the answers into the `dependencies` entries of the manifest -
this is where a vocabulary package is named, rather than its ontology copied
into this one.

### What the answer changes

Everything else is the same for both types - the repository layout, the
`Taskfile.yaml`, the CI pipeline and the build, install and publish workflow:

| | vocabulary | project |
|---|---|---|
| generated graph entry | `register_as_vocabulary: true` | `register_as_vocabulary: false` |
| dependency questions | not asked (vocabulary dependencies are added by hand) | `python_dependencies`, `vocab_dependencies` |
| shipped [skills](#generated-structure) | `package-content`, `template-feedback`, `vocabulary` | the same, plus `build-projects`, `workflows`, `shapes`, `catalog-queries` and `thesauri` |

## Prerequisites

- Python 3.10+
- Copier >= 9.0.0: `pip install copier` or `uv tool install copier`
- [uv](https://docs.astral.sh/uv/), which runs the generated package's offline
  checks and its Claude Code hooks through their script headers, and the cmemc
  release its tasks are pinned to through `uvx`

## Usage

Create a new package directory from this template:

``` sh
# create a new directory with the latest release of the template
copier copy gh:eccenca/cmem-package-template your-new-vocabulary-package
```

``` sh
# create a new directory with the latest develop snapshot of the template
copier copy -r develop gh:eccenca/cmem-package-template your-new-vocabulary-package
```

## Template Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `package_type` | Type: vocabulary, project - see [Package Types](#package-types) | `vocabulary` |
| `package_id` | Package ID (lowercase, hyphens allowed) | - |
| `package_name` | Human-readable name | - |
| `package_description` | Short description | - |
| `python_dependencies` | Comma-separated Python package dependencies (project packages only) | - |
| `vocab_dependencies` | Comma-separated vocabulary/project dependencies (project packages only) | - |
| `marketplace` | Publish this package to a marketplace? The publish job and `task publish` publish to the marketplace `ECCENCA_MARKETPLACE_URL` names and refuse to run without it; a no leaves the publish job out of `.gitlab-ci.yml` | `true` |
| `github_page` | Link to GitHub page of the package | - |

## Generated Structure

```text
your-new-vocabulary-package/
├── .claude/            (agent support: rules, skills, a skill reminder and a session end check)
├── .copier-answers.env
├── .copier-answers.yml
├── .gitignore
├── .gitlab-ci.yml
├── bin/                (offline RDF checks, run by `task check:offline`)
├── CHANGELOG.md
├── CONTRIBUTING.md
├── DOCUMENTATION.md   (shipped with the package, shown in the marketplace)
├── LICENSE
├── README.md          (for the package maintainer, not shipped)
├── Taskfile.yaml
└── {package_id}/
    ├── README.md      (link to ../DOCUMENTATION.md)
    ├── LICENSE        (link to ../LICENSE)
    ├── CHANGELOG.md   (link to ../CHANGELOG.md)
    ├── example.ttl
    └── cpa-manifest.json
```

`.claude/` holds what an agent working in the generated package reads: rules
describing which files the template owns; a `settings.json` that registers a
session end check, pre-approves the tasks that touch nothing irreversible and
runs a hook reminding the agent of the skill that covers a file it edits
(`skill-map.json`, extended per project in `skill-map.custom.json`); and skills
covering package content, the vocabulary, build projects, the shape
catalog, the queries inside it, and how to report a finding back to this
template. A vocabulary package receives fewer skills than a project package,
because a build project and a shape catalog - and so the queries inside one -
are things it does not have.

`bin/` holds the offline checks, which need no Corporate Memory connection and
no credentials: dangling shape, group and query references, the query
placeholder declarations, every property shape's `shacl:path` against the
vocabulary, and the shipped queries against the documenting-a-query convention.
Two of the mistakes they catch are invisible until after an install, and one of
them then reports success - a dangling `sh:property` reference makes the SHACL
service answer HTTP 500 for every graph, and a `shacl:path` that reaches
nothing leaves every constraint on its row with nothing to check. `task check`
and `task import` both run them first. They need [uv](https://docs.astral.sh/uv/),
which resolves `rdflib` from each script's inline metadata.

The `license` question picks the package licence from the identifiers the marketplace accepts, and the `LICENSE` text and the manifest's `metadata.license` follow it. A package that redistributes outside content answers with that content's licence and supplies its text: the template carries the texts of `Apache-2.0` and `CC-BY-4.0` only, and `task build` refuses to run while `LICENSE` still holds the placeholder. A vocabulary package defaults to _Creative Commons Attribution 4.0 ([`CC-BY-4.0`](https://spdx.org/licenses/CC-BY-4.0.html))_, because an ontology is content rather than software; a project package defaults to _Apache License 2.0 ([`Apache-2.0`](https://spdx.org/licenses/Apache-2.0.html))_, because it bundles workflows and shapes with its data. The marketplace accepts exactly one identifier from a fixed list - an expression such as `Apache-2.0 AND CC-BY-4.0` is rejected by `cmemc package build` - so data bundled under another licence is declared in `DOCUMENTATION.md`, not in the manifest.

## Development Tasks

After generating the package, use [Task](https://taskfile.dev/) to run common operations:

``` bash
task              # List available tasks
task build        # Build package archive
task check        # Run test suite
task check:offline # Check shipped RDF without a Corporate Memory connection
task import       # Import package to Corporate Memory
task export       # Export package from Corporate Memory
task publish      # Publish to marketplace
```

## Package Manifest

Packages describe themselves in the `cpa-manifest.json` file.
Some metadata has been asked during the `copier` process.
Further metadata can be added to the `cpa-manifest.json` file.

This section covers the entries most packages need. The complete and current
description of the manifest - dependencies with version constraints,
application views, version revisions and the checks a marketplace makes on
publishing - is the [manifest reference][manifest-reference] of the
[package development documentation][package-docs].

### Metadata

- `comment:` A maintainer or publisher comment - not processed or shown to users. A simple string:

  ``` json
  "comment": "This is a comment left by the package maintainer.",
  ```

#### Agents

- `agents:` List of person and organizations. An array of agent objects,
  - valid values for `agent_type` are
    - `person` and
    - `organization`,
  - valid values for `agent_role` are
    - `publisher`,
    - `maintainer` or
    - `author`.

  ``` json
  "agents": [
      {
          "agent_type": "organization",
          "agent_role": "publisher",
          "agent_name": "eccenca GmbH",
          "agent_email": "info@eccenca.com",
          "agent_url": "https://eccenca.com"
      },
      {
          "agent_type": "person",
          "agent_role": "maintainer",
          "agent_name": "John Doe",
          "agent_email": "john.doe@example.com",
          "agent_url": "https://example.com"
      }
  ]
  ```

#### URLs

- `urls:` List of package URLs. An array of URL objects,
  - valid values for `url_role` are:
    - `homepage`,
    - `source`,
    - `documentation` and
    - `issues`.

  ``` json
  "urls": [
      {
          "url_ref": "https://documentation.eccenca.com",
          "url_role": "documentation"
      },
      {
          "url_ref": "https://eccenca.com",
          "url_role": "homepage"
      },
      {
          "url_ref": "https://github.com/eccenca/cmem-package-template",
          "url_role": "source"
      },
      {
          "url_ref": "https://github.com/eccenca/cmem-package-template/issues",
          "url_role": "issues"
    }
  ]
  ```

#### Tags

- `tags:` List of package tags. An array of strings:

  ``` json
  "tags": [
      "example",
      "template",
      "eccenca"
  ]
  ```

### Adding files

Add files (package contents) by copying or linking those into the package folder (or respective sub-folder) and referencing them in the files section.

A project package keeps its graphs in `graphs/`, its project exports in `projects/` and its images in `images/`, beside
the three text files - the layout the marketplace's authoring guide describes (`package_build_guide` of the marketplace
MCP server), so authors, reviewers and agents find a file where they expect it. A vocabulary package, one graph and an
icon, may stay flat. The marketplace checks every path when it builds the package: one directory level at most,
lowercase, `.ttl`, `.zip` or `.png` (plus `README.md`, `CHANGELOG.md` and `LICENSE`), 2 to 30 characters per path
segment before the extension, and every file in the package folder declared in the manifest.

#### Graphs

The following adds a graph.
`register_as_vocabulary` and `import_into` are optional instructions.
We suggest to organize graphs in a respective sub-folder (here `graphs/`), but this is up to you:

``` json
"files": [
    …
    {
        "file_type": "graph",
        "file_path": "graphs/file.ttl",
        "graph_iri": "http://www.example.org/file/",
        "register_as_vocabulary": true,
        "import_into": [
            "http://www.example.org/integration_graph/"
        ]
    },
    …
]
```

##### Note:
When using `register_as_vocabulary`, ensure that your graph contains an ontology declaration (`owl:Ontology`) and the corresponding VANN namespace metadata. In particular, the ontology resource should define both `vann:preferredNamespacePrefix` and `vann:preferredNamespaceUri`.

Example:

```turtle
@prefix owl:  <http://www.w3.org/2002/07/owl#> .
@prefix vann: <http://purl.org/vocab/vann/> .

<http://www.example.org/file/> a owl:Ontology ;
    vann:preferredNamespacePrefix "ex" ;
    vann:preferredNamespaceUri "http://www.example.org/file/" .
```

The ontology resource carries the same IRI as the `graph_iri` of the file entry above. These annotations allow the vocabulary to be registered correctly and provide consumers with the preferred namespace URI and prefix associated with the ontology.

#### Projects

The following adds a project.
We suggest to organize projects in a respective sub-folder (here `projects/`), but this is up to you:

``` json
"files": [
    …
    {
        "file_type": "project",
        "file_path": "projects/product-integration-demo.zip",
        "project_id": "product-integration-demo"
    },
    …
]
```

#### Icons and Images

The following adds an image and/or icon, here in `images/`:

``` json
"files": [
    …
    {
        "file_path": "images/periodic-table.png",
        "file_type": "image",
        "file_role": "marketplace"
    },
    {
        "file_path": "images/icon.png",
        "file_type": "image",
        "file_role": "icon"
    },
    …
]
```

#### Text files

`README.md`, `CHANGELOG.md` and `LICENSE` are declared as `text` entries with a
`file_role`. The generated package ships all three as symlinks to the files at
the repository root, already declared; this is the shape to use if one of them
has to be restored after being removed.

``` json
"files": [
    …
    {
        "file_path": "README.md",
        "file_type": "text",
        "file_role": "readme"
    },
    {
        "file_path": "CHANGELOG.md",
        "file_type": "text",
        "file_role": "changelog"
    },
    {
        "file_path": "LICENSE",
        "file_type": "text",
        "file_role": "license"
    },
    …
]
```

Note that a package declaring no license identifier, or the
`LicenseRef-scancode-unknown` sentinel, must **not** ship a `LICENSE` file at
all - the marketplace rejects that combination.

[version-shield]: https://img.shields.io/github/v/tag/eccenca/cmem-package-template?label=version&sort=semver
[changelog]: https://github.com/eccenca/cmem-package-template/blob/main/CHANGELOG.md
[github-actions]: https://github.com/eccenca/cmem-package-template/actions
[build-shield-main]: https://img.shields.io/github/actions/workflow/status/eccenca/cmem-package-template/check.yml?logo=github&branch=main&label=main
[build-shield-develop]: https://img.shields.io/github/actions/workflow/status/eccenca/cmem-package-template/check.yml?logo=github&branch=develop&label=develop
[copier]: https://copier.readthedocs.io/
[copier-shield]: https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/copier-org/copier/master/img/badge/badge-grayscale-inverted-border-purple.json
[cmem]: https://documentation.eccenca.com
[package-docs]: https://go.eccenca.com/feature/marketplace-packages
[manifest-reference]: https://documentation.eccenca.com/latest/develop/marketplace-packages/development/#manifest
[cmem-shield]: https://img.shields.io/endpoint?url=https://dev.documentation.eccenca.com/badge.json
