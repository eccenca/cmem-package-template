# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repository is

A [Copier](https://copier.readthedocs.io/) template that generates eccenca Corporate Memory (Marketplace) package repositories. There is no application code — the deliverable is the template itself, released as a git tag.

## The two-level layout (read this first)

The repository contains two distinct projects that share a directory tree:

| Level | Files | Audience |
|---|---|---|
| **Template project** | `Taskfile.yaml`, `CHANGELOG.md`, `README.md`, `.github/`, `tests/`, `copier.yaml` | maintainers of *this* repo |
| **Template payload** | everything under `src/`, including `src/bin/` | rendered into *generated* packages |

`copier.yaml` sets `_subdirectory: src`, so only `src/` is rendered. A change under `src/` alters what every future generated package gets; a change at root level only affects this repo's own tooling. Never conflate the two `Taskfile.yaml` / `CHANGELOG.md` / `README.md` pairs.

Filenames themselves are Jinja-templated (`src/{{ package_id }}/…`, `src/{{ _copier_conf.answers_file }}.jinja`), so quote paths in shell commands.

## Commands

Root-level (template development):

```bash
task                    # list documented tasks
task create             # interactively generate a package into new_dir/
task check              # full suite: generate all test cases, then validate each
task clean              # remove *_dir working directories
```

Run a **single** test case (case name = a filename in `tests/` without `.yml`):

```bash
TEST_CASE=eccenca-testing-vocab task check:generate:case    # render into eccenca-testing-vocab_dir/
TEST_CASE=eccenca-testing-vocab task check:validate:case    # run `task check` inside it
```

Adding a `tests/<name>.yml` copier answers file automatically adds a test case — the task list is discovered with `find`, not enumerated.

CI runs two jobs. `offline` needs no secrets and no concurrency group, generates every
test case and runs `task check:local:cases` on `ubuntu-latest` and `macos-latest` - the
second platform because a test that passes vacuously where the temp directory sits behind
a symlink (the macOS default) once passed locally and failed only in CI. `check` is the
one that needs `CMEM_BASE_URI` and `OAUTH_CLIENT_SECRET` and holds the
`testing_environment` group. `check:validate:case` is `check:local:case` plus the live
install, so the two cannot drift.

`task check` is the only full gate; there is no separate lint or unit-test step in CI.

## Testing requires a live Corporate Memory instance

`check:validate:case` runs the *generated* project's `task check`, which calls `cmemc package install` / `uninstall` against a real CMEM deployment. Consequences:

- Needs `CMEM_BASE_URI` and `OAUTH_CLIENT_SECRET` in the environment.
- It mutates shared state, so both pipelines serialize it — GitHub Actions via `concurrency: testing_environment`, GitLab via `resource_group: testing-server`. A local run can collide with the nightly 3am GitHub run.
- Generated directories are `git init`-ed by `check:generate:case` on purpose: the generated `task build` has a precondition on `git describe`, because `PACKAGE_VERSION` is derived from it (`v0.0.0-<describe>` when the describe output is not already a `v…` tag).

## cmemc is pinned in one place: the generated Taskfile

`CMEMC_VERSION` in `src/Taskfile.yaml` is the only cmemc pin. Every generated task runs `{{.CMEMC}}`, which defaults to `uvx --from cmem-cmemc==<version> cmemc`, so a generated package never uses the locally installed cmemc — a package was once built with a development build of cmemc, published with `null`s in its manifest, and broke an older Corporate Memory that installed it. Neither pipeline installs cmemc: the generated GitLab pipeline and this repository's GitHub workflow both run the tasks, and so the pinned release. Bump the version there and note it in `CHANGELOG.md`.

Before this, the version was a literal in `src/.gitlab-ci.yml.jinja` and another in `.github/workflows/check.yml`, and the two silently diverged. Do not reintroduce a cmemc install in either pipeline. A package can set `CMEMC` in `.env` to run another cmemc on purpose; the default is a shell `${CMEMC:-…}` expansion precisely so that `.env` can override it, because a Taskfile `vars:` entry would otherwise win over the environment.

The two pipelines still install their other tools differently, so a dependency the payload needs has to be checked in both. `uv` is the live example — generated packages get it from their GitLab image, while this repository had to add `astral-sh/setup-uv` to `.github/workflows/check.yml` explicitly. Confirming a tool exists in one pipeline says nothing about the other.

## Generated package anatomy

- `src/README.md.jinja` → the generated repo's README, **maintainer-facing** only.
- `src/DOCUMENTATION.md` → shipped *inside* the package and shown in the marketplace frontend. `src/{{ package_id }}/README.md` is a symlink to it (`_preserve_symlinks: true` in `copier.yaml`); `LICENSE` and `CHANGELOG.md` are symlinked into the package dir the same way. Marketplace-facing prose belongs in `DOCUMENTATION.md`, not `README.md.jinja`.
- `src/{{ package_id }}/cpa-manifest.json.jinja` builds the manifest: `python_dependencies` become `dependency_type: python-package` entries, `vocab_dependencies` become `marketplace-package` entries, and `register_as_vocabulary` is true only when `package_type == 'vocabulary'`.
- `src/.gitlab-ci.yml.jinja` is Jinja-rendered rather than copied verbatim, because the `marketplace` answer gates the `publish` stage entry and the `publish` job — an internal package gets a pipeline with no trace of publishing. Literal `{{` or `{%` in that file now needs escaping.
- `src/Taskfile.yaml` reads `dotenv: ['.copier-answers.env', '.env']` — `package_dir` / `package_id` come from `.copier-answers.env.jinja`, not from Jinja substitution into the Taskfile. Users extend it via an optional `TaskfileCustom.yaml` (included with `flatten: true`); the generated Taskfile itself is marked not-to-be-edited. A package hangs its own gates off `check:offline` through `AFTER_CHECK_OFFLINE_TASKS`, a space separated list of task names it sets in that file — a variable rather than a task it overrides, because Task offers no third way: an included file cannot add a `deps` entry to a task defined in the entrypoint, and defining the same task twice collides. The default belongs in the entrypoint's global `vars:`; declared on the task it shadows the include and the override silently does nothing, which `check:afterhook:case` is what catches. The same shape as the sibling `cmem-plugin-template`'s `BEFORE_*_TASKS` hooks, positioned after rather than before, since these are checks rather than prerequisites. The build-project tasks (`layout`, `layout:check`, `tags`, `tags:check`) sit in a second, also `flatten`ed include, `src/{% if package_type != 'vocabulary' %}Taskfile.build-projects.yaml{% endif %}`, because a vocabulary package has no project to lay out or tag and the Taskfile is copied verbatim, so only a conditional *filename* can drop them. Task refuses a `dotenv:` in an included file, so that one has none and relies on the main Taskfile's.
- `src/{{ '.claude' }}/` ships agent support into every generated package — rules, the `template-feedback` skill, the `Stop` hook and `settings.json`. The quoted-expression directory name is deliberate; see *Feedback from generated packages*.
- `src/bin/` ships the offline RDF checks into every generated package, as plain Python with PEP 723 inline metadata and a `#!/usr/bin/env -S uv run --script` shebang, so they need no install and no Python project in the generated repository. They are template owned — listed in the hook's `TEMPLATE_OWNED`, named in the shipped rules. `task check:offline` runs them, and both `task check` and `task import` run that first; `import` because it is the task that puts a catalog on a live instance, where a dangling reference takes the SHACL service down for every graph.

## Feedback from generated packages

Generated packages report findings back through the `template-feedback` skill
shipped in `src/{{ '.claude' }}/skills/`. Two things point at it: the rule in
`src/{{ '.claude' }}/rules/copier-template.md`, which names the moments worth
reporting, and a blocking `Stop` hook that speaks only when the working tree
shows evidence of template friction — a template owned file was edited, a
`copier update` left `.rej` files or conflict markers behind. The hook is
`src/{{ '.claude' }}/hooks/template-feedback.py`, which `settings.json` runs
directly rather than through a task, because a task runner writes to stdout and
picks its own exit codes, and stdout is the hook's JSON channel. A package
switches the hook off with an empty `.claude/no-template-feedback` file, which
is project owned and therefore survives `copier update`.

The shipped directory is named `src/{{ '.claude' }}/`, an expression that
always renders to `.claude`, because a literal `src/.claude/` would be picked
up by Claude Code *in this repository*: sessions working on the template would
silently load a generated package's rules and skills.

Nothing is filed unattended. The skill drafts, shows the user the exact title
and body, and only then files — and `gh issue create` is deliberately left out
of the shipped permission allowlist, so the harness prompts as well. The two
gates are independent on purpose, because filing is the one irreversible,
public thing this feature does.

Reports arrive as issues labelled `template-feedback`, through
`.github/ISSUE_TEMPLATE/template-feedback.yml`. They deliberately do **not**
name the package they came from: most generated packages are private, several
are customer specific, and this tracker is public. What the form asks for
instead is `_commit`, `package_type` and whether `marketplace` and
`github_page` are answered.

The maintainer side is `/template-triage`, a skill of this repository with no
twin under `src/` — triage edits `src/`, which would be nonsense inside a
generated package. Accepted findings become one commit each in `src/` with a
changelog entry; declined ones become an entry in *Deliberate decisions*, which
is what stops them coming back.

There is a third outcome: a finding whose fix belongs to another product. The
template generates package repositories but does not build, install, validate,
host or run the packages — **cmemc** builds and installs, the **marketplace**
validates and hosts, and Corporate Memory itself runs what a package ships, as
**Build** (projects, workflows, transformations) and **Explore** (graphs, views,
forms). cmemc and the marketplace both embed **cmem-client**, where the manifest
model lives, so a change there surfaces in both. A fix built here reaches only packages that use the
template's tasks, and has to be removed from every one of them once the owning
product does it properly. Such a finding becomes a Jira ticket drafted against
that product's sibling checkout, the issue stays open as the tracker, and *no*
entry goes into *Deliberate decisions*: the decision is about where the fix
lives, not that the finding is wrong. #43 and CMEM-8552 are the worked example.

A manifest finding is the one that most often looks like a template bug, because
the skills describe the manifest. If a skill *restates* something the schema owns
and has drifted from it, that is the template's to fix by removing the
restatement — #62, where the cure was deleting a list of allowed extensions
rather than updating it. If the schema itself is missing something, that is the
marketplace's.

## Skills shipped into generated packages

Beyond `template-feedback`, `src/{{ '.claude' }}/skills/` holds eight authoring
skills: `package-content` (the manifest contract, graph ownership, licence
rules, offline checking), `vocabulary` (the ontology and its class icons),
`build-projects` (DataIntegration projects: exports, lifecycle, ids, tags,
migrations), `workflows` (the design of the workflows inside them), `shapes`
(the shape catalog), `catalog-queries` (the SPARQL inside one), `thesauri`
(SKOS taxonomies that resources are categorized by) and `charts` (the
`shui:ChartVisualization` resources of a catalog, their ECharts option object
and the queries behind them). The first three exist
because four
packages in the fleet had each written the same knowledge into their own
`CLAUDE.md` - the survey behind them is in
`docs/superpowers/specs/2026-09-16-package-authoring-skills-design.md`. The
vocabulary and query material arrived later, from a companion conventions
repository a colleague maintained alongside this template.

`build-projects`, `workflows`, `shapes`, `catalog-queries`, `thesauri` and
`charts` are
dropped for vocabulary packages by a conditional directory name,
`skills/{% if package_type != 'vocabulary' %}shapes{% endif %}/`. Copier removes
such a directory entirely rather than leaving an empty one. `vocabulary` is
**not** conditional: a vocabulary package is one, and a project package usually
ships one too.

Two rules keep them honest. They state general truths as fact and eccenca house
style as overridable defaults, marked as such. And they never restate the
manifest field reference: `manifest_schema`/`manifest_check` from the
`cmem-marketplace` MCP server are authoritative and this repository's README is
the fallback, so there is no second copy to drift - the failure this repository
already has with the cmemc pin.

`check:skills:case` asserts that the right skills ship, with parseable
frontmatter and a `name` matching the directory, that the conditional six
are absent from a vocabulary package, and that every skill `skill-map.json`
names is one this package type ships - the hook skips a rule whose skill is
missing without a word, so a rename that forgets the map takes those
reminders away silently. It cannot assess what a skill *says*;
that is a hand read.

`check:version:case` guards the version a package derives from `git describe`: the
untagged fallback must be valid SemVer, which it was not for a short hash of seven
decimal digits starting with `0`. A test case cannot choose its own commit hash, so the
check feeds the rendered Taskfile the hashes that matter and reads the version back from
`task build --dry`, then builds the formerly fatal one for real - the regex is the
script's opinion, cmemc is what decides.

`check:offline:case` is the equivalent for `src/bin/`. It drives the *rendered*
package's own `bin/check_all.py` over `tests/fixtures/good` and
`tests/fixtures/bad` and requires each checker to catch its own planted fault
**by name** - an exit code alone would be satisfied by one checker failing
while the other three had gone blind, which is exactly what a blinded-checker
run produces. A generated package's own `example.ttl` declares no shapes and no
vocabulary terms, so the package cannot test this about itself.

### The skill check hook

`src/{{ '.claude' }}/hooks/skill-check.py` makes a generated package read the
skill that covers a file when it changes the file. On `PreToolUse` (the file
tools and Bash) it adds context naming the skill and its `SKILL.md` whenever the
file being edited, or a path a shell command names, is mapped by
`skill-map.json` (template owned, the shipped skills) or `skill-map.custom.json`
(project owned, never written by the template). It reminds and never denies:
whether a skill is "loaded" cannot be proven from inside a hook - a subagent's
transcript is not the one in the payload, a resumed session carries no marker,
a plugin's skill can share the name - and an earlier version that denied on
such a proof locked sessions out of their own package (review of PR #18). There
is no `Stop` half for the same reason. `content` patterns match RDF files only.
A broken custom rule is dropped on its own and named in the reminder, and
`bin/check_skill_map.py` fails `check:offline` on it. A mapped skill the package
does not have is skipped, which is what keeps the shared map valid for
vocabulary packages. The same file works as a user-level hook (a symlink in
`~/.claude/hooks`): it finds the package from the path, reads the map beside
itself for packages generated before the hook shipped, and stands down where
the package's own copy runs. It came from a personal hook that found, in one
package, that twenty sessions had never loaded any of the shipped skills.
`check:skillhook:case` asserts that it reminds where it should, stays quiet
elsewhere and never decides on a tool call; whether the map covers the right
files of a real package is a hand read.

Every shipped script is invoked as `uv run --script <path>` - the generated
Taskfile, `settings.json`, and `check_all.py` running each checker. The PEP 723
shebang is `#!/usr/bin/env -S uv run --script`, and busybox `env` has no `-S`, so
running one by path dies on Alpine with env's usage message; in the hooks the
trailing `|| true` turned that into silence, so the reminders simply went
missing. uv is therefore a prerequisite for working in a generated package with
Claude Code; CI installs it with `astral-sh/setup-uv`. The shebangs and the
executable bit stay - they still work wherever `env -S` does - but nothing
depends on them any more, which is why `check:offline:case` now asserts that a
checker stripped of its executable bit still runs.

`task check` covers exactly one part of the feedback cycle: `check:hook:case`
asserts that the shipped hook stays silent on a clean tree and respects
`stop_hook_active`. It
cannot tell you the hook fires on the right evidence — that needs a hand run in
a rendered case, piping a `Stop` payload into
`<case>_dir/.claude/hooks/template-feedback.py`. Remember that a test case is
rendered from `git rev-parse HEAD`, so a change under `src/` has to be
committed before it shows up in one.

## Branching and release process

Git-flow style: feature branches → `develop` → `main`. Feature branches must be current with `develop` before merging — a stale branch silently reverts template fixes in `src/`.

`main` is a **fast-forward pointer** onto `develop`, never carrying commits of its own, so `main` is always an ancestor of `develop`. Do not merge into `main` with `--no-ff`; that is what the pre-1.5.0 procedure did and it is what broke the fast-forward.

A release is a **git tag**, and nothing else — `copier copy gh:eccenca/cmem-package-template` resolves the newest tag, so tagging *is* publishing. This repo deliberately has no GitHub Release objects.

The full procedure — preflight checks, version derivation, commit and tag messages, and the exact push order — lives in `.claude/skills/release/SKILL.md` and is invoked with `/release`. It is not repeated here, because it is only relevant at release time. Two things from it are worth knowing while doing ordinary work:

- A release makes **exactly two branch pushes**. The `check` job declares `concurrency: testing_environment`, a static group shared by every branch, and GitHub keeps only one *pending* run per group — so a third push cancels whichever run was waiting. Avoid pushing to `develop` while a release is in flight for the same reason.
- The procedure is a deliberate mirror of the one in the sibling repository `eccenca/cmem-plugin-template`. Read that repository's `.claude/skills/release/SKILL.md` before redesigning anything here, and consider porting improvements in both directions.

## Conventions

- `CHANGELOG.md` follows [Keep a Changelog](http://keepachangelog.com/) and [Semantic Versioning](https://semver.org/); every user-visible change gets an entry before release.
- Generated packages ask for their licence from the marketplace's identifier list: vocabulary packages default to `CC-BY-4.0`, project packages to `Apache-2.0`. The `LICENSE` template holds those two texts and a placeholder for every other answer, which `_skip_if_exists` protects once the package has replaced it - rendering nothing instead would make copier delete the package's own text on update. `LicenseRef-scancode-unknown` renders no `LICENSE` at all.
- `package_id` is validated by a regex in `copier.yaml`: lowercase, 2–5 hyphen-separated segments.
- CI runs Python 3.13, while the README states Python 3.10+ as the user-facing prerequisite, which is also what every shipped script requires.

## Deliberate decisions — please do not re-raise these

The following look like oversights during a review, but are intentional. They
have each been considered and left as they are. This is the section the shipped
`template-feedback` skill sends every would-be reporter to, and the section
`/template-triage` writes a declined finding into.

### One package's measurements do not ship

The conventions under `src/{{ '.claude' }}/skills/` came from a companion
repository written while diagnosing specific packages, and they arrived
carrying the evidence that proved them: a `FROM` / `FROM NAMED` measurement
table taken against one package's 1526-triple data graph, counts such as "19
features and 200 materials", a colour pair that was tried and rejected, and two
findings whose cause was explicitly never established.

None of that migrated, and it should not be restored. The test for what ships
is whether a reader can reproduce it in *their* package. Evidence about the
platform stays, because any package can check it against its own instance -
"0 of 236 paths in eccenca's own system catalog are blank nodes" is the same
category as the existing "21 of its node shapes use `rdfs:comment` and one uses
the other". Evidence about one package's data does not, because in a package
about something else it is unverifiable residue rather than proof. Unresolved
questions were dropped outright: shipping an open debate as guidance asks every
future reader to carry somebody else's uncertainty.

### Vocabulary packages are asked no dependency questions

`python_dependencies` and `vocab_dependencies` in `copier.yaml` carry
`when: "{{ package_type != 'vocabulary' }}"`, so a vocabulary package is never
asked about either. This is not a missing question: a marketplace vocabulary
package cannot depend on Python packages at all, and the only marketplace
packages it may depend on are other vocabulary packages. That case is rare
enough to be added to `cpa-manifest.json` by hand, as the README says, rather
than to be asked of everybody who creates a vocabulary package.

### `marketplace: false` does not reshape the rest of the pipeline

`marketplace: false` leaves the `publish` stage out of the generated
`.gitlab-ci.yml` and changes nothing else: the `check` job still runs
`task check`, which installs and uninstalls the package on the deployment the
pipeline's connection names, and `build` still keeps its `dist/*.*` artifact.

It looks as though the answer should mean "this package is internal" everywhere
the pipeline acts. It does not, because the question asks where a package
*publishes*, not how its content is classified. Those come apart: a package can
be internal to an organisation and still belong on that organisation's own test
instance, which is whose instance `CMEM_BASE_URI` names - the pipeline has no
other. Reading a data classification out of a publishing answer would also be
unannounced: nothing at generation time tells the author that answering `no`
quietly changed what their CI verifies.

What it would cost is concrete. `task check` is the only gate that proves the
package installs at all, and `task check:offline` cannot stand in for it - it
reads the shipped RDF and never contacts a store, so it misses exactly the
install failures an install finds, including a typed literal a strict store
refuses. Every internal package would lose that, permanently, on an inference
about what its author meant. The build artifact is the weaker half of the same
argument: it reaches the people who already have the repository, and the
repository holds the same content in source form.

A package that genuinely must not touch a shared instance needs a question of
its own, asked plainly, rather than a second meaning loaded onto this one.
Adding that question is a deliberate human decision; it is not something to
derive from `marketplace`.

### The skill hook's stand-down depends on `CLAUDE_PROJECT_DIR`, and should

A user-level copy of `skill-check.py` (a symlink in `~/.claude/hooks`) stands
down only where `root.resolve() == project`, with `project` taken from
`CLAUDE_PROJECT_DIR`. That looks like a hook depending on one agent's
environment, and like a source of duplicate reminders when the variable is
unset and the session's working directory is a subdirectory of the package.

It is neither, because the package's *own* hook is registered through the same
variable. `settings.json` runs it as
`uv run --script "$CLAUDE_PROJECT_DIR"/.claude/hooks/skill-check.py || true`,
so with the variable unset that command resolves to `/.claude/hooks/…`, which
does not exist, and `|| true` swallows it. The own copy cannot speak in exactly
the case where the stand-down would not fire, so what arrives is one reminder,
not two. Set to some other directory - a monorepo root above several packages -
the own copy equally does not run, and again only the user-level copy speaks.

So the two agree by construction, and the dependency is the point rather than a
flaw: the stand-down asks "is the package's own hook the one Claude Code is
running?", and that genuinely is a question about `CLAUDE_PROJECT_DIR`. Deciding
it from the package root instead - say, from whether the root ships a hook file
— would make the user-level copy stand down for a package whose own hook cannot
run, and the session would get no reminders at all. That is a worse failure than
the duplicate it set out to prevent, and a silent one.

### `main` carries no commits of its own

`main` is a fast-forward pointer onto `develop` and never receives a merge
commit. The pre-1.5.0 procedure merged with `--no-ff`, which is what broke the
fast-forward relationship and had to be repaired. A release is a tag, and
`main` only ever moves to a commit that already exists on `develop`.

### Generated packages get `.claude/rules/`, never a `CLAUDE.md`

Agent support is delivered as `.claude/rules/`, `.claude/settings.json` and
`.claude/skills/`. The template writes no `CLAUDE.md`, no `AGENTS.md` and no
`.mcp.json` into a generated package.

Claude Code auto-loads `*.md` under `.claude/rules/` as project documentation,
which buys two things a shipped `CLAUDE.md` cannot. Agent writes stay harmless:
the `#` memory shortcut and `/init` write to `CLAUDE.md` by name, whatever a
"do not edit, this is generated" header says, and leaving that file to the
project means those writes cannot become `copier update` conflicts. And both
files are read, so a package that already has a hand-written `CLAUDE.md` does
not have to choose.

The cost is accepted: rules are Claude-Code-specific.
