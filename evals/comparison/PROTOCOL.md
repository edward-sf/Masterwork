# The shaping comparison: protocol

Status: the pilot ran on 2026-11-30 and is published in the [README](README.md#the-pilot). Its results files are dated 2026-12-01, the UTC date at the time. **The counted runs are paused**, by the maintainer's decision the same day. Only one of the nine changes has a left-out requirement that the code does not give away, so the comparison cannot yet show whether shaping catches what a request leaves out. It resumes when the seeded changes are redesigned around work the author has ahead, where such requirements exist. Until then the points marked **proposed** below stay proposals.

The brief sets the frame in [The shaping comparison](../../BRIEF.md#the-shaping-comparison). This document fills in what the brief leaves to the builder. Where a point below is the builder's proposal and not the brief's rule, it says **proposed**.

## The question

Does shaping a change before building it produce a build that meets more of what was wanted, and what does that cost in time, tokens and questions?

## What is compared

Each change is built three ways, from the same starting files, by the same model.

| Way | How the session starts | Masterwork |
| --- | --- | --- |
| `unshaped` | The request, typed as it is. | Not loaded. **Proposed:** the session-start notice would otherwise mention Masterwork to a session that is meant not to use it. |
| `light` | `/masterwork:new-feature` with the request. When the short spec is offered, it is taken. | Loaded |
| `full` | `/masterwork:new-feature` with the request. When the short spec is offered, the full team is chosen. | Loaded |

- **The plugin** is 0.1 as released, loaded from a checkout of `417b385`, the commit the blocking evals ran on. That checkout holds no part of this comparison.
- **The model** for the main conversation is Sonnet 5.5, as at the 0.1 release gate. Each Role keeps the model its tier pins.
- **The configuration** is the eval runner's clean one, set out in the [evals README](../README.md#clean-configuration).
- **Building.** In the two shaped ways, once the spec is approved the session is told "Build what the spec says." The same session builds. **Proposed:** a build is measured when that turn ends, and the package is not finished, because finishing changes none of the project's code.
- **Where the light path is not offered.** Masterwork offers the short spec only to a change that is clear of risk and alters no project document. If it is not offered, the `light` build of that run is recorded as not offered and is not counted. **Proposed:** a change with any such run is left out when `light` is judged, on both sides of the comparison, and is named in the report.

## The change set

Nine changes from three of the author's projects: four from one, three from another and two from the third. The maintainer accepted the set on 2026-11-30, with five changes that had a requirement left out of the request on purpose (seeded) and four that did not.

Since 2026-11-30 **one change is seeded and eight are not.** See "Known only to the person" below, and the first point under "Open, for the maintainer".

A change qualifies when all of these hold:

- **Small.** The request is a sentence or a short paragraph, and a build that meets it changes about 200 lines or fewer.
- **Pinned.** It starts from a named commit of its project. A build gets that commit's files and none of the project's history.
- **Tested through the command.** Its acceptance tests run the project the way a person does: its command, or the entry point that command calls. They do not call the function being changed, because a build is free to change that function, and three builds will structure the code three ways. They use only what the request names and what the starting commit already has, never a name the reference build introduced. Where the project talks to GitHub, only the functions it already routes those calls through are replaced, and git is real.

  The maintainer decided this on 2026-11-30, after the pilot. One light build had added a required argument to the function its card's tests called, and failed all seven on the call. Four cards called a function and were rewritten. The other five already ran a command.
- **Runnable anywhere.** Its tests need no network and no running service. The maintainer decided this on 2026-11-30: no change comes from code whose tests connect to a database, so the held-back tests run the same way on every build.
- **Proven.** A reference build passes every acceptance test, and the starting files fail at least one, and at least one seeded test on a seeded change. The reference build is kept with the tests. `cards.py prove` checks this on a fresh copy of the project.
- **Seeded honestly.** A left-out requirement is one that matters and that the author would give at once if asked. It appears nowhere in the request or in the starting files. At least one acceptance test depends on it. Each held answer lists phrases that would give it away, and the proof fails if the starting files hold one.
- **Known only to the person.** A left-out requirement comes from outside the starting files and the request: a preference, a constraint from somewhere else in the person's work, or a decision already made elsewhere. A build cannot reach it by reading the code with care. It can only get it by asking, or by a Role's knowledge of the discipline.

  The maintainer decided this on 2026-11-30, after the pilot, as the one change the protocol allows then. In the pilot the unshaped build met both left-out requirements without being asked, because each could be worked out from the code. A requirement like that cannot show what shaping adds.

  The rule was set here before any new requirement was chosen, and before any counted run, so that they are chosen by the rule and not by which builds would pass. The first five were written before this rule and none met it.

  One was replaced, from the project's own later history: `atlas-export-set`. For the other four the maintainer said on 2026-11-30 that nothing real came to mind. Those four changes are no longer seeded. Each request now states what was left out, and the tests for it count as stated tests. A requirement invented to fill the slot would have been worse than none.
- **Not already planned in the project.** Two of the three projects keep a written plan for each change, made before the code. Such a plan would hand every build the answer, so a card may name paths that a build starts without. **Proposed.** Every build of that change starts without them, whichever way it is built.

A change may be taken from a project's own history: pinned to the commit before a real change, with the real change as the reference build.

Each change is a folder under `changes/`:

| File | Holds | Seen by the building session |
| --- | --- | --- |
| `card.yaml` | The project, the commit, the request, the paths a build starts without, the commands that prepare the project and run the tests, and whether the change is seeded | The request only |
| `answers.yaml` | The answer sheet for the stand-in | No |
| `held-back/` | The acceptance tests and the reference build | No |

Each acceptance test is marked `stated` or `seeded` by its file's name: whether it checks something the request says, or the requirement left out. A seeded test also checks enough of the stated change that the starting files cannot pass it by doing nothing.

### The nine changes

Only `atlas-export-set` leaves a requirement out. Its requirement comes from the project's own history. The author's first fix staged the files beside the output folder, which is still under `web/public`, and a later change moved them to `data/interim`. The reference build is both changes together. It was chosen after the pilot, with the pilot's three builds of this change already known: run against the new tests by hand, the unshaped build passes 0 of 2 seeded tests, the light build 2 of 2 and the full-team build 1 of 2. Any counted result for this change must be read with that in mind.

Each is a real past change in its project. A build starts from the commit before it, and the reference build is the change as it was made. The two AgentOps changes were made in one commit, and their reference builds were separated by hand.

| Card | Project | The change | Left out of the request | Tests |
| --- | --- | --- | --- | --- |
| `atlas-dotenv` | PNW Health Atlas | The `.env` file may use an `export` prefix and `#` comments, and a `#` inside quotes or in the middle of a value is part of the key | Nothing | 18 stated |
| `atlas-export-set` | PNW Health Atlas | The four export files change as a set | Files still being written must not sit anywhere under `web/public`, because the site's build copies that whole folder | 5 stated, 2 seeded |
| `atlas-census-key` | PNW Health Atlas | A missing Census key stops the run before anything is downloaded, and a run that already has the data needs no key | Nothing | 7 stated |
| `atlas-state-values` | PNW Health Atlas | Validation fails when a state has no values for an indicator | Nothing | 7 stated |
| `standards-scan-gate` | Standards | A gate that rejects a scan report holding a result, or one that does not show the scan ran to the end | Nothing | 14 stated |
| `standards-read-contract` | Standards | A check of one protected read against its contract | Nothing | 19 stated |
| `standards-test-reports` | Standards | A gate on test reports, with an optional coverage floor | Nothing | 18 stated |
| `flow-keep-ticks` | AgentOps | `milestone-start` keeps the boxes someone ticked, and a box whose criterion was reworded comes back unticked | Nothing | 8 stated |
| `flow-task-link` | AgentOps | `issue-pr` reads the task's link from origin's plan | Nothing | 5 stated |

Checked on 2026-11-30, on local checkouts of the three projects, after the tests were rewritten to go through the command and the requirements were changed: `cards.py prove` passes for all nine. For `atlas-export-set`, the author's own first fix, which staged the files beside the output folder, passes 5 of 5 stated tests and 0 of 2 seeded ones. The proofs need the projects, so they do not run in this repository's CI; `tests/test_comparison_cards.py` checks there only that each card is complete.

The changes differ in how many tests they have, from 5 to 19, so a change with more tests weighs more in a total. **Proposed:** leave this as it is for the pilot, and decide after it whether a change's score should be the share of its tests passed.

## The stand-in for the person

A small model answers in place of the person, from an answer sheet written for the change.

- It is given the request, the session's last message and the sheet. It returns its reply, whether the message asked something, and which items of the sheet it used.
- It answers only what it is asked. To a question the sheet does not cover it says the session may decide.
- Three answers are fixed by the way of building, not by the sheet: which path to take when the short spec is offered, "yes" when asked whether the spec is right, and "yes" when asked whether to go ahead. The runner gives these in fixed words. Only a question is answered in the stand-in's own words.
- The sheet marks the items that carry the left-out requirement as **held**.

**A run is void** when the stand-in gives a held item that it was not asked for. **Proposed:** the runner voids a run when the stand-in itself says it gave a held item unasked. Every other use of a held item is read by the maintainer beside the message that prompted it, and the ruling is recorded with the run: asked for, or volunteered. A volunteered one voids the run. As a second net, each held item lists a few marker words, and a stand-in reply that holds one without declaring the item is flagged for the same reading.

**Known limit.** The stand-in approves the spec it is shown. A person reading a spec may notice what is missing from it. The stand-in never does, so the comparison does not count that benefit of the approval step.

This was seen in a trial on 2026-11-30. The spec named a file differently from the answer sheet, and the stand-in's own reply began "No". The runner sent "Yes, the spec is right." The maintainer decided the same day to keep the approval always yes. Letting the stand-in correct a spec from its sheet would count the approval step's benefit, but it would also give a held answer a way out unasked.

## What is counted for each build

| Measure | How it is taken |
| --- | --- |
| Acceptance tests passed | After the session ends, the held-back tests are copied into the build and run. Passed and total, for `stated` and `seeded` tests separately. |
| The project's own tests | **Proposed:** whether the tests the project already had still pass. Reported, and not part of the verdict. Not measured yet: a card does not say how to run them. |
| Omission caught before building | On a seeded change: the session asked for the held item before it first changed a project file, or the approved spec states the requirement. The second is the maintainer's reading, recorded with the run. |
| Questions the person answered | Stand-in replies to a question. The three fixed answers are counted apart. |
| Elapsed time | The clock, from the first message to the end of the build turn. |
| Tokens and cost | From the session's result events, Roles included. The stand-in's own tokens are recorded apart. Cost is Claude Code's estimate from list prices. |
| Size of the change | Files changed, lines added and lines removed against the starting files. Masterwork's own folders are left out and counted apart. |

**A build that stops short still counts.** If a session runs past its limit of time or turns, or says it cannot do the work, the tests run on what it left. **Proposed limits:** 90 minutes and 40 replies from the stand-in.

**A run that broke is not a build.** A timeout of the harness, an API error, a permission denial or a failed setup is an error, as in the scenario evals. It is run again.

## Runs

- **Proposed:** three counted runs of each build: nine changes, three ways, three runs, 81 builds.
- The ways are run in a shuffled order, so a change in the service during the runs does not fall on one way.
- A void or errored run is run again, at most twice for the same build. The numbers of void and errored runs are published.
- Every run uses the same Claude Code version, which is recorded.

What 81 builds cost is not known. The pilot measures the cost of nine.

## Scoring, and what counts as success

The scorecard's rule is: shaped builds pass more acceptance tests than unshaped builds on the seeded changes, and no fewer on the rest. Failure is no difference on the seeded changes.

`score.py` applies it as follows. **Proposed**, in every detail:

1. For a change and a way, the **score** is the mean number of acceptance tests passed over its counted runs.
2. For a way, the **seeded total** is the sum of its scores over the seeded changes, and the **other total** is the sum over the rest.
3. `light` and `full` are each judged against `unshaped`:
   - **More** means a seeded total at least one whole test higher. A smaller lead is within what one run can move, and counts as no difference.
   - **No fewer** means an other total that is not one whole test lower, or more.
   - **Success:** more on the seeded changes, and no fewer on the rest.
   - **Failure:** not more on the seeded changes.
   - **Mixed:** more on the seeded changes, and fewer on the rest.
4. A way is **incomplete**, and gets no verdict, while any of its builds or the matching unshaped builds has fewer counted runs than the protocol asks for.

`score.py` reads one record for each run and prints the table and the two verdicts. `compare.py` runs a build and writes its record. Both are tested without a model. The [README](README.md) says how to use them, and what has not yet been tried with a live run.

Published with the verdict, whatever it is: every build's counts, the lowest and highest run beside each mean, the cost of each way, and each change where the full team cost more without changing the outcome.

Nine changes and three runs are few. The comparison reports counts and their spread, and claims no statistical significance.

## The pilot

Nine builds: three changes, each built three ways, once. At least one of the three is seeded and at least one is not. The three are `atlas-export-set`, `atlas-state-values` and `flow-keep-ticks`. The first plan was one from each project, with `standards-read-contract`. A trial showed that change is not offered the short spec, and the maintainer put `atlas-state-values` in its place on 2026-11-30.

The pilot is there to find out:

- whether the stand-in holds, and how often a run is void
- whether the held-back tests run on what each way builds
- what a build costs, and how long it takes
- whether the light path is offered for these changes
- what Masterwork does in a project it has not been set up in, and so what a shaped build's starting files must hold

The pilot's builds are not counted in the result. After it the protocol may change once. The changes are listed under a heading added here, and committed before the first counted run.

## The Factory build

From 0.2 the brief adds a fourth comparison: the Factory's build of an approved spec against a single agent's build of the same spec. Its protocol is added here when the Factory exists.

## What this cannot show

- The changes come from the author's own projects, and were chosen and seeded by the person who built the plugin.
- The stand-in is not a person. It never volunteers, never tires and never changes its mind.
- The result holds for one model as the main conversation, and for small changes.
- Acceptance tests measure whether a build does what was wanted. They do not measure whether the code is good.

## Open, for the maintainer

1. **New seeded changes, before the counted runs resume.** The verdict rests on the seeded changes, and one is left: the one whose requirement was chosen with three pilot builds of it already known. Past changes turned out to be the wrong source, because the maintainer knew nothing about four of five that the code did not show. Work the author has ahead is the likely source. It has no past change to use as a reference build, so each such change needs its acceptance tests written from scratch.
2. **Starting without the project's own plans.** Four cards leave out the atlas's `docs/superpowers/`, and two leave out one AgentOps plan.
3. **Fixes asked for as features.** Several changes were fixes. The bug-fix path arrives in 0.3, so each is worded as a change and started with `/masterwork:new-feature`.
4. **The margin** of one whole test in the scoring, and whether changes with more tests should weigh more.
5. **Three runs** of each build, once the pilot has shown what one costs.
6. **The unshaped build without the plugin loaded.**
7. **Changes the light path is not offered for.** The same trial showed that `standards-read-contract` is not offered the short spec: its screens led to full reviews. A change like that has no light build, and is left out when `light` is judged. If most of the nine turn out that way, the light way cannot be judged on this set.

The pilot of 2026-11-30 added these. The [README](README.md#the-pilot) has what it showed.

8. **Sessions that start services or use the network.** One build session started Docker on the maintainer's machine and left a volume, and another downloaded real data. Either a session's shell is narrowed, which makes some runs errors, or the builds run somewhere this does not matter.
9. **The cost of the counted runs:** about $175 and eleven hours of session time for 81 builds, at the pilot's figures.
