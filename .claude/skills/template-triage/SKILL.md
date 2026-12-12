---
name: template-triage
description: Triage template-feedback issues reported from generated packages - decide each one against the deliberate decisions, implement the accepted ones in src/ with changelog entries on a feature branch, route the ones that belong to cmemc or the marketplace into a Jira ticket, and draft the decline text for the rest. Use when asked to triage, review or work through the template-feedback issues.
---

# Triaging template feedback

Packages generated from this template report findings back as issues labelled
`template-feedback`, filed through
`.github/ISSUE_TEMPLATE/template-feedback.yml`. The reporting side is the
`template-feedback` skill shipped in `src/{{ '.claude' }}/skills/`.

**This skill belongs to this repository, not to generated packages.** Unlike
`release`, it has no twin under `src/` - triage edits `src/`, which would be
nonsense inside a generated package. See the root / `src/` split in `CLAUDE.md`.

A finding arrives from a package you cannot see, filtered through an agent that
could not name it. Treat the report as a claim to verify, not as a fact.

## What triage is for

Every accepted finding changes `src/`, and everything in `src/` reaches every
downstream package on its next `copier update`. Every declined finding has to
end up somewhere the *next* package's agent will look, or the same report
arrives again from the next repository, and the one after that. Both halves
matter; the decline half is the one that gets skipped.

## Preconditions

1. The working tree is clean and you are on `develop`.
2. Create a feature branch - never work on `develop` directly:

   ```bash
   git switch -c feature/template-feedback-triage
   ```

3. List what is waiting - excluding what a previous sweep already settled:

   ```bash
   gh issue list --repo eccenca/cmem-package-template --state open \
       --label template-feedback \
       --search "-label:awaiting-release -label:cmemc -label:marketplace \
                 -label:build -label:explore"
   ```

   Drop the `--search` to see those too. An issue carrying `awaiting-release`
   is fixed on `develop` and only waiting for a tag; one carrying `cmemc`,
   `marketplace`, `build` or `explore` is waiting on another team. Neither
   needs triaging again, and re-reading them is how a sweep wastes its time.

## Decide each issue

Read the issue in full, then check it in this order and stop at the first hit:

1. **Already decided.** Compare against *Deliberate decisions - please do not
   re-raise these* in `CLAUDE.md`. If it is there, **decline it and do not
   implement it**, however well the issue argues its case. Re-opening a settled
   decision from a triage sweep is exactly how that section stops being worth
   reading. Changing one of those decisions is a human call, made deliberately,
   not a side effect of working through a list.
2. **Already fixed.** Check `## [Unreleased]` in `CHANGELOG.md` and the current
   state of `src/`. If it is fixed and waiting for a release, say so and close
   the issue pointing at the entry.
3. **Not template material.** The finding only holds for the package it came
   from, or it asks for something a package should put in `TaskfileCustom.yaml`
   or its own `CLAUDE.md`. Decline.
4. **Wrong side of the split.** The finding is about this repository's own CI,
   its own `Taskfile.yaml` or its own `.claude/` - not about `src/`. That is a
   real report, but it is not a change to what users receive. Handle it as
   ordinary work and drop the `template-feedback` framing.
5. **Wrong product.** The template generates packages; it does not build,
   install, validate, host or run them. Ask this of every finding whose fix
   would wrap, guard or second-guess another product's behaviour, of anything
   that would parse another product's output to reconstruct what it already
   knows, and of anything about what a manifest may declare, what a published
   package looks like, or how Corporate Memory itself behaves. A template-side
   fix reaches only packages that use the template's tasks, which is a fraction
   of how packages are built, installed and used. See *When a finding belongs
   to another product* below.
6. Otherwise, **accept**.

Weigh an accepted finding against both `package_type`s and against `marketplace`
and `github_page` being answered either way. A change that only makes sense for
project packages belongs behind a `package_type != 'vocabulary'` condition, not
in the shared path - vocabulary packages cannot depend on Python packages and
may depend on other vocabulary packages only, which is why the dependency
questions are already conditional.

## When a finding belongs to another product

The template generates package repositories. It does not build, install,
validate, host or run the packages: **cmemc** builds and installs, the
**marketplace** validates and hosts, and **Corporate Memory** itself runs what
a package ships. A finding about what any of them *does* is usually theirs
wearing template clothes, and implementing it here produces a weaker fix.

Four questions decide it - any two pointing the same way is enough:

- **Whose operation is at fault?** If the damage or the gap is in what
  `cmemc <command>` does, what the marketplace accepts, or what it shows, the
  fix belongs beside that. A template guard only ever covers the template's own
  tasks.
- **Does the template-side fix leave the same hole by another path?** A guard
  in `task import` does nothing for a bare `cmemc package install`, a pipeline
  calling cmemc directly, or an install from the marketplace UI. If the issue's
  own *Not in scope* section already concedes this, that is the answer.
- **Would the template have to reconstruct what the other product already
  has?** Shelling out and parsing `--raw` output to rebuild state cmemc holds
  in memory, or restating a schema the marketplace publishes, is the signal. It
  also couples the template to things it does not control.
- **Does it become dead weight?** Anything shipped here reaches every package
  on its next `copier update`, and has to be removed from every package once
  the owning product does it properly - a `copier update` conflict per package,
  for a workaround that was always second best.

### Which product

- **cmemc** - what a command does: building an archive, installing and
  uninstalling, exporting, publishing, the guards and output around those.
  Sources: the `cmemc` checkout, with `cmem-client` as a submodule.
  *Worked example:* #43, an install overwriting a graph the package does not
  own, became CMEM-8552.
- **the marketplace** - what a package may declare and what becomes of it once
  published: the manifest schema and its validation, the path rules, the
  licence identifier list, the authoring guide the skills defer to
  (`package_build_guide`), and what the frontend renders from
  `DOCUMENTATION.md`. Sources: the `eccenca-marketplace` checkout, a FastAPI
  registry serving a React frontend, also with `cmem-client` as a submodule.
- **cmem-client** - the manifest model both of them embed (`ValidManifest`, the
  `*FileSpec` classes and their validation). A change here surfaces in cmemc
  *and* the marketplace, so say so in the ticket rather than naming one of
  them; a reader who only patches cmemc will leave the registry disagreeing
  with it. Label such a finding `cmemc` **and** `marketplace`.
- **Corporate Memory Build** (`build`) - what a package's build projects do
  once imported: projects, workflows, transformations, linking tasks, the
  operators inside them. The `build-projects` and `workflows` skills describe
  this side, so a finding that one of them documents behaviour that is wrong,
  rather than documents it badly, belongs here.
- **Corporate Memory Explore** (`explore`) - what a package's graphs and
  catalogs do once installed: graphs and their imports, application views,
  the forms a shape catalog drives, the query placeholders Explore substitutes.
  The `shapes`, `catalog-queries`, `thesauri` and `vocabulary` skills describe
  this side. A deprecated placeholder, a form that renders the wrong column, a
  validation the platform does differently - all Explore, none of them the
  template's to change.

For the last two the template has no sibling checkout to read, so a ticket can
only describe the behaviour and how it was observed. Say so plainly in it, and
keep the observation reproducible: a version, a request, what was expected and
what happened. That is weaker grounding than a cmemc or marketplace ticket
gets, and the ticket should not pretend otherwise.

A manifest finding is the one that most often looks like a template bug,
because the skills describe the manifest. Separate the two: if the skill
*restates* something the schema owns and has drifted from it, that is the
template's to fix, by removing the restatement - see the rule in `CLAUDE.md`
that the skills never restate the manifest field reference, and #62, where the
cure was deleting a list of allowed extensions rather than updating it. If the
schema itself is missing something, that is the marketplace's.

Read the other product's sources before deciding, rather than assuming. Both
are sibling checkouts, and the questions above are answerable from them:
whether a guard of this shape already exists, what it is called, and what state
is already loaded where the fix would go.

**Routing it is not declining it.** Write no *Deliberate decisions* entry: the
decision is about *where* the fix lives, not that the finding is wrong, and an
entry there would stop a future sweep reconsidering something that is merely
waiting on another team. Instead:

1. Draft the ticket with the `jira-ticket` skill, grounded in that product's
   sources, and give it to the user to file - this repository has no Jira
   access. All three live in the same Jira project (`CMEM-`). Name the template
   issue in it, so the two can be found from each other.
2. **Keep the template issue open** as the tracker, label it with the owning
   product - `cmemc`, `marketplace`, `build` or `explore`, and both of the
   first two for a `cmem-client` finding - and comment on it with the ticket
   key once the user reports it, saying why it moved and what the template
   still does.
3. **Check what the template half is.** These findings usually split: the
   mechanism goes to the other product, the guidance stays. If a skill already
   tells authors to do the thing by hand, that half may be shipped already -
   say so rather than leaving the issue reading as untouched.
4. **Correct any payload text that promised the template would do it.** A skill
   saying "a guard in the template's install task is issue #NN" becomes wrong
   the moment the guard moves, and that sentence ships to every package - where
   a bare `#NN` reads as that package's own issue anyway.

## The labels an outcome leaves behind

Every triage outcome has to be visible from `gh issue list`, or the next sweep
re-reads an issue to learn what the last one already decided. Four labels carry
that, and applying them is part of the outcome rather than tidying afterwards:

| Outcome | Label | Issue state |
|---|---|---|
| Accepted and implemented | `awaiting-release` | open until a tag reaches `main` |
| Routed to cmemc | `cmemc` | open, as the tracker |
| Routed to the marketplace | `marketplace` | open, as the tracker |
| Routed to Corporate Memory Build | `build` | open, as the tracker |
| Routed to Corporate Memory Explore | `explore` | open, as the tracker |
| Declined | `wontfix` | closed, with the *Deliberate decisions* entry |

A `cmem-client` finding takes **both** `cmemc` and `marketplace`: it surfaces
in both, and a reader filtering for one of them needs to see it.

`awaiting-release` is the one that is easy to skip and the one that misleads
most. A commit's `fixes #NN` fires only when it reaches `main`, which is at
release time, so an implemented finding stays open for days or weeks and is
indistinguishable from one nobody has looked at - the open count reads as a
backlog that is larger than it is. Apply it when the fix merges into
`develop`. It needs no removal: the issue closes by itself at the tag, and the
label stays as a record of why it was open.

## Implement an accepted finding

One issue, one commit. A sweep that lands several findings in a single diff
cannot be reviewed finding by finding, and a bad one cannot be dropped without
unpicking the good ones.

For each accepted issue:

1. Make the change in `src/`. Remember that filenames there are Jinja, that
   `.gitlab-ci.yml.jinja` and `cpa-manifest.json.jinja` are rendered and need
   literal `{{` and `{%` escaped, and that `_preserve_symlinks` keeps the links
   inside the package directory pointing at the top level originals.
2. Add a `CHANGELOG.md` entry under `## [Unreleased]`, following the
   conventions in `CLAUDE.md`. Say what a template user notices and leave why
   the old code was wrong to the commit message, and extend an existing entry
   rather than adding a parallel one when two findings land in the same file.
3. Commit both together, closing the issue from the subject:

   ```bash
   git commit -S -m "<what changed>, fixes #<issue>"
   ```

   The closing keyword has to be in the commit subject. A `Fixes #…` line in a
   pull request body does nothing here, because the pull request targets
   `develop` and GitHub only creates closing references against the default
   branch.

4. Label the issue `awaiting-release` once the fix is on `develop`, so the open
   list does not read it as untouched:

   ```bash
   gh issue edit <issue> --add-label awaiting-release
   ```

Do not tag and do not release. Releasing is `/release`, and it is a separate,
deliberate step.

Note when the issue actually closes: the keyword fires when the commit reaches
`main`, which happens at release time, not when the pull request is merged into
`develop`. Say so when reporting, so nobody reads the delay as broken
automation. Anything that needs closing sooner has to be closed by hand.

## Decline an issue

Declining is not just closing. Add the reasoning to the *Deliberate decisions -
please do not re-raise these* section of `CLAUDE.md`, in the same voice as the
entries already there: what it looks like, why it is not that, and what was
weighed. That section is what the reporting skill tells generated packages to
read before filing, so an entry there is what stops the finding coming back.

Then close the issue with a comment that says the same thing in short and links
to the section, and label it `wontfix` - so a closed issue says which of the
two closed states it is in, declined or fixed.

Skip the `CLAUDE.md` entry only for a finding nobody could reasonably repeat -
a one-off mistake in the report itself, not a judgement call about the
template.

## Finish

```bash
task check
```

This renders every test case, smoke tests the shipped hook and runs each
generated package's own checks against a live Corporate Memory deployment, so
it needs `CMEM_BASE_URI` and `OAUTH_CLIENT_SECRET`. It is **not** serialised
against CI: `concurrency: testing_environment` only orders GitHub Actions runs
against each other, so a local run collides with the nightly 3am one, and both
install and uninstall the same package ids on the same deployment. Either run it
well away from 03:00 or accept that a red result may be the collision rather
than a regression. It must be green before you report done. Note what it does *not*
cover: it never runs a generated package's GitLab pipeline, and the two agent
file checks it does run are narrow. `check:hook:case` asserts the Stop hook
speaks on a template owned edit and stays quiet otherwise; `check:skills:case`
asserts the right skills ship with parseable frontmatter. Neither reads what a
skill or a rules file actually says, so a finding about their content needs a
hand run in a rendered case.

Before summarising, read `## [Unreleased]` as a whole. Repetition is invisible
while writing one entry at a time and obvious once the section is read end to
end. Condense it in its own commit.

Then summarise: what was accepted and implemented, what was declined and where
the reasoning now lives, what was routed to another product and under which ticket, and
what still needs a human decision.
