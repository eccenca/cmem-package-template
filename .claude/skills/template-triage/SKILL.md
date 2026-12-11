---
name: template-triage
description: Triage template-feedback issues reported from generated packages - decide each one against the deliberate decisions, implement the accepted ones in src/ with changelog entries on a feature branch, route the ones that belong to cmemc into a Jira ticket, and draft the decline text for the rest. Use when asked to triage, review or work through the template-feedback issues.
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

3. List what is waiting:

   ```bash
   gh issue list --repo eccenca/cmem-package-template \
       --state open --label template-feedback
   ```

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
5. **Wrong product: this is a cmemc ticket.** Ask this of every finding whose
   fix would wrap, guard or second-guess a `cmemc` command, and of anything
   that would parse cmemc output to reconstruct what cmemc already knows. The
   template can only put a guard in front of its own tasks, so a template-side
   fix protects nobody who runs `cmemc` directly - and that is most ways a
   package reaches an instance. See *When a finding belongs to cmemc* below.
6. Otherwise, **accept**.

Weigh an accepted finding against both `package_type`s and against `marketplace`
and `github_page` being answered either way. A change that only makes sense for
project packages belongs behind a `package_type != 'vocabulary'` condition, not
in the shared path - vocabulary packages cannot depend on Python packages and
may depend on other vocabulary packages only, which is why the dependency
questions are already conditional.

## When a finding belongs to cmemc

The template wraps cmemc; it does not own it. A finding about what an install,
an export or a build *does* is usually a cmemc finding wearing template
clothes, and implementing it here produces a weaker fix than the one that
belongs in cmemc. Four questions decide it - any two pointing the same way is
enough:

- **Whose operation is at fault?** If the damage or the gap is in what
  `cmemc <command>` itself does, the fix belongs beside it. A template guard
  only ever covers the template's own tasks.
- **Does the template-side fix leave the same hole by another path?** A guard
  in `task import` does nothing for a bare `cmemc package install`, a pipeline
  that calls cmemc directly, or an install from the marketplace UI. If the
  issue's own *Not in scope* section already concedes this, that is the answer.
- **Would the template have to reconstruct what cmemc already has?** Shelling
  out and parsing `cmemc ... --raw` to rebuild state cmemc holds in memory is
  the signal. It also couples the template to output formats it does not
  control.
- **Does it become dead weight?** Anything shipped here reaches every package
  on its next `copier update`, and has to be removed from every package once
  cmemc does it properly - a `copier update` conflict per package, for a
  workaround that was always second best.

Read the cmemc sources before deciding, rather than assuming. They are a
sibling checkout (`cmemc`, with `cmem-client` as a submodule), and the
questions above are answerable from them: whether a guard of this shape already
exists, what it is called, and what state is already loaded where the fix would
go.

**Routing it is not declining it.** Write no *Deliberate decisions* entry: the
decision is about *where* the fix lives, not that the finding is wrong, and an
entry there would stop a future sweep reconsidering something that is merely
waiting on another team. Instead:

1. Draft the cmemc ticket with the `jira-ticket` skill, grounded in the cmemc
   sources, and give it to the user to file - this repository has no Jira
   access. Name the template issue in it, so the two can be found from each
   other.
2. **Keep the template issue open** as the tracker, and comment on it with the
   ticket key once the user reports it, saying why it moved and what the
   template still does.
3. **Check what the template half is.** These findings usually split: the
   mechanism goes to cmemc, the guidance stays. If a skill already tells
   authors to do the thing by hand, that half may be shipped already - say so
   rather than leaving the issue reading as untouched.
4. **Correct any payload text that promised the template would do it.** A skill
   saying "a guard in the template's install task is issue #NN" becomes wrong
   the moment the guard moves, and that sentence ships to every package.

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
to the section.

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
the reasoning now lives, what was routed to cmemc and under which ticket, and
what still needs a human decision.
