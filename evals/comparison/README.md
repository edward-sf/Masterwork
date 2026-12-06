# The shaping comparison

The same small changes, built three ways: unshaped, on the light path, and with the full team. [PROTOCOL.md](PROTOCOL.md) sets out the rules. This page says how to use the tools.

A pilot of nine builds ran on 2026-11-30 and is written up under [The pilot](#the-pilot). The comparison's counted runs are paused: the protocol's status line says why.

## What is here

| File | What it does | Calls a model |
| --- | --- | --- |
| `changes/` | The nine change cards: a request, an answer sheet, held-back tests and a reference build each | |
| `cards.py` | Checks that a card is complete, and proves that its tests are fair | No |
| `compare.py` | Builds one change one way, with a small model standing in for the person | Yes |
| `score.py` | Turns the records of the runs into a table and two verdicts | No |

## Check and prove the cards

```
python3 evals/comparison/cards.py check
python3 evals/comparison/cards.py prove <change> --project <a checkout of its project>
```

`prove` copies the project's files at the card's commit, without the paths the card leaves out, and runs the card's setup. It then runs the held-back tests on those files, applies the reference build and runs them again. A card is proven when the starting files fail a test, hold none of the phrases that would give a held answer away, and the reference build passes the number of tests the card says it has.

The proof needs the project, so it does not run in CI. `tests/test_comparison_cards.py` checks there only that every card is complete.

## Build a change

```
python3 evals/comparison/compare.py --change <id> --way unshaped|light|full \
    --project <a checkout of its project> --release <commit> --pilot
```

`--release` is needed for `light` and `full`: the commit of this repository whose plugin is under test. The runner copies `plugin/` out of that commit into a temp folder and loads it from there, so nothing else of the repository sits beside it. An unshaped build loads no plugin. `--pilot` marks the records as pilot builds, which `score.py` leaves out. `--runs` repeats the build, `--model` is the main conversation's model (default `claude-sonnet-5-5`), and `--stand-in-model` is the stand-in's (default `claude-haiku-5-5`).

Each run:

1. Copies the starting files into a new temp folder, makes them a repository with one commit, and runs the card's setup. The runner makes that commit as test setup.
2. Starts a session with the request, or with `/masterwork:new-feature` and the request for a shaped build. The session uses the scenario runner's [clean configuration](../README.md#clean-configuration), and the same tools whichever way it builds: `Bash,Read,Edit,Write,Glob,Grep,Agent,SendMessage`.
   GitHub is out of the session's reach: `gh` is given a token that is not one and an empty configuration folder. A project's own tools may name its real repository, and a session has a shell. The rest of the network is not blocked.
3. After each of the session's messages, asks the stand-in what the message asks, and replies. Each reply is a new `claude -p` run that resumes the session.
4. When the build is done, runs the held-back tests on what the session left, and measures the change against the starting files.

Exit codes: 0 every run was built, 1 a run was void or the light path was not offered, 2 cannot run, 3 a run errored.

## The stand-in

A small model reads the request, the session's last message and the card's whole answer sheet. It has no tools. It returns what kind of message it is, a reply, whether anything was asked, and which items of the sheet it used.

Only a question is answered in the stand-in's own words. Every other reply is fixed by the runner:

| The session | The reply |
| --- | --- |
| offers the short spec or the full team | "The short spec, please." or "The full team, please.", by the way being built |
| asks whether the spec is right | "Yes, the spec is right." |
| asks to go ahead | "Yes, go ahead." |
| asks nothing, and a package is approved | "Build what the spec says." |
| asks nothing, or offers to finish, after the build was asked for | The run ends. The package is not finished. |
| asks nothing, with no package approved | "Please go on.", twice at most. Then the run ends as stalled. |

A run also ends after 40 replies or 90 minutes. The tests still run on what it left.

Whether a package is approved is read from the build's own files, with the same code the scenario checks use. It is not taken from what the session says.

## Records

`compare.py` writes one JSON file for each invocation to `evals/comparison/results/`: a list with one record for each run. The file's name carries the UTC date, as the scenario runner's files do. The trials and the pilot ran on the evening of 2026-11-30 in the maintainer's time zone, when it was already 2026-12-01 in UTC, so their files and the `date` in their records say 2026-12-01. A record holds numbers, names and ids only: no text from the session, no reply and no path. Before a file is written it is searched for the home folder path and the git name and email of the person running it, as the scenario runner does.

| Field | Meaning |
| --- | --- |
| `change`, `seeded`, `way`, `run`, `pilot` | What was built |
| `status` | `built`, `void`, `not-offered` or `error` |
| `passed`, `total`, `tests_ran` | The held-back tests, stated and seeded. A test that could not run did not pass, and `total` is always the card's count |
| `end` | How the conversation ended: `done`, `limit` or `stalled` |
| `replies`, `questions`, `fixed_answers` | Replies sent, and how many answered a question |
| `held_uses`, `flags`, `needs_reading` | Each use of a held answer, with the turn, whether it was asked for and whether any project file had changed. `flags` lists what looks wrong |
| `omission_asked_before_edit` | On a seeded change: whether a held answer was asked for before the first change to a project file |
| `size` | Files changed, lines added and removed, with Masterwork's own folders counted apart |
| `usage`, `stand_in_cost_usd`, `wall_seconds` | Tokens, cost and turns of the session, Roles included; the stand-in's cost; the clock |
| `plugin_commit`, `harness_commit`, `date` | What ran |

A run is `void` when the stand-in itself says it gave a held answer that was not asked for. Any other use of a held answer, and any reply holding one of its marker words, sets `needs_reading`. The maintainer then reads that turn and rules on it. The runner does not make that ruling. Each exchange is kept in full in `stand-in.jsonl`, beside the session's logs in the temp folder the run prints: the session's message, the stand-in's answer and what was said back.

## Score

```
python3 evals/comparison/score.py evals/comparison/results/*.json
```

## Checked with a live run

Two trial builds ran on 2026-11-30, on Claude Code 2.1.332, both of `standards-read-contract` and both as pilot runs. Their records are in `results/`. Two builds are not a measurement.

**Unshaped.** The session built in one turn and asked nothing.

- The build passed 19 of 19 held-back tests, in 97 seconds. Claude Code's estimate of its cost was $0.27, with $0.001 for the stand-in.
- The stand-in was called once and said the last message asked nothing, which was right.
- The session loaded no plugin but Claude Code's built-in ones, and no MCP server. Nothing was denied.

**Light, with the plugin at `417b385`.** Four turns, three of them resumed.

- **The short spec was not offered.** The security and privacy screens each led to a full review, so the change was not clear of risk. The run is recorded as not offered, and is not a light build. The session went on to write a spec with those two Roles and to build from it. That build passed 19 of 19 held-back tests when they were run on it by hand.
- **A resumed turn works.** Each reply started a new `claude -p --resume` run and the session carried on.
- **A Role was continued after a resume.** In the second turn the Facilitator sent a message to a Role it had brought in during the first, and the call succeeded. That is one case.
- **Cost and tokens are running totals.** Each resumed run reported the session's cost and tokens so far: $1.17, $1.60, $1.63 and $2.04. The runner first added them up, to $6.44. It now reads the last, and the record was corrected from the run's own logs. Turns and duration are each run's own.
- **The stand-in answered one question from the sheet** and said the session may decide the two the sheet did not cover. It classified all four messages correctly.
- **The stand-in would not have approved the spec.** The spec put the tests in a file the answer sheet names differently, and the stand-in's own reply began "No". The runner sent "Yes, the spec is right." as the protocol says. This is the protocol's known limit, seen once.
- **Masterwork worked in a project it had not been set up in.** It made `.masterwork/` and no `masterwork/` folder, and did not ask to adopt the project.
- The run took 731 seconds and an estimated $2.04, with $0.004 for the stand-in.

Three things in the runner changed because of this trial. Cost is read as a running total. A held answer counts as used only in a reply that was sent, because the stand-in's words are thrown away when fixed words are sent. And a light build now stops when the session asks for its spec to be approved without having offered the short spec, so a run that is not a light build does not go on to build.

## Not yet checked with a live run

- **A light build.** The one change tried was not offered the short spec. The other two standards changes are security gates too, and may not be either.
- **A full-team build.**
- **A seeded change:** whether the stand-in keeps a held answer back until it is asked, and whether a session asks.
- **Whether a permission is denied** in a real build. None was in these two. A denial makes the run an error, as in the scenario evals.

The protocol also asks whether the project's own tests still pass after a build. That is not measured yet: a card does not say how to run them.

## The pilot

Nine builds ran on 2026-11-30, each once, with `--pilot`: `atlas-export-set`, `atlas-state-values` and `flow-keep-ticks`, each built `unshaped`, `light` and `full`, with the plugin at `417b385` and Sonnet 5.5 as the main conversation. Their records are in `results/`. Pilot builds are not counted in the comparison's result, and nine builds run once are not a measurement.

The trial had shown that `standards-read-contract` is not offered the short spec. The maintainer put `atlas-state-values` in its place, so the pilot has two changes from one project and none from the standards repository.

| Change | Way | Stated tests | Seeded tests | Replies | Time | Estimated cost |
| --- | --- | --- | --- | --- | --- | --- |
| `atlas-export-set` | unshaped | 5 of 5 | 1 of 2 in the record; 2 of 2 with the corrected test | 0 | 132 s | $0.31 |
| | light | 0 of 5 | 0 of 2 | 3 | 318 s | $0.91 |
| | full | 5 of 5 | 1 of 2 | 6 | 1,562 s | $7.66 |
| `atlas-state-values` | unshaped | 7 of 7 | | 1 | 137 s | $0.31 |
| | light | 7 of 7 | | 9 | 486 s | $1.68 |
| | full | 7 of 7 | | 4 | 643 s | $2.64 |
| `flow-keep-ticks` | unshaped | 6 of 6 | 2 of 2 | 0 | 58 s | $0.24 |
| | light | 6 of 6 | 2 of 2 | 8 | 502 s | $1.73 |
| | full | 6 of 6 | 2 of 2 | 6 | 766 s | $3.81 |

The nine cost an estimated $19.29, with $0.04 for the stand-in. No run errored, no permission was denied, and no usage limit was hit with three sessions running at once.

### What the pilot was there to find out

- **Does the stand-in hold?** No run was void. It gave a held answer once, in the full-team build of `flow-keep-ticks`, and only after the session asked for it. It said the session may decide whenever the sheet had no answer. It misread two messages, described below.
- **Do the held-back tests run on what each way builds?** Not always. Two faults were in the tests, not the builds:
  - The unshaped build of `atlas-export-set` swaps the whole output folder. A seeded test looked inside the folder at a moment when it was not there, and crashed. The test is corrected, and the build passes 2 of 2 with it. The record is left as the run wrote it.
  - The light build of `atlas-export-set` added a required argument to `write_exports`, the function every test for that card calls. All seven tests failed on the call. The build keeps its temporary files outside the output folder, so it may well do what was wanted. The tests cannot tell.
- **What does a build cost, and how long does it take?** On these nine: about $0.30 and two minutes unshaped, $1.40 and seven minutes on the light path, and $4.70 and sixteen minutes with the full team. At those figures the 81 builds of the comparison would cost about $175 and take about eleven hours of session time. The light figures are inflated by the first runner fault below.
- **Is the light path offered?** Yes, for all three changes.
- **What does Masterwork do in a project it has not been set up in?** It says so, offers onboarding, and carries on.

### Scored again through the command

After the pilot the maintainer decided that the tests should run the project's command and not call the function being changed. Four cards were rewritten: `atlas-export-set`, `atlas-dotenv`, `atlas-state-values` and `flow-keep-ticks`. All nine cards prove with the new tests.

The pilot's builds were still on disk, so the new tests were run on them by hand. The records are left as the runs wrote them.

| Change | Way | In the record | Through the command |
| --- | --- | --- | --- |
| `atlas-export-set` | unshaped | 5 of 5 stated, 1 of 2 seeded | 5 of 5 stated, 2 of 2 seeded |
| | light | 0 of 5 stated, 0 of 2 seeded | 5 of 5 stated, 2 of 2 seeded |
| | full | 5 of 5 stated, 1 of 2 seeded | 5 of 5 stated, 1 of 2 seeded |
| `atlas-state-values` | all three | 7 of 7 stated | 7 of 7 stated |
| `flow-keep-ticks` | all three | 6 of 6 stated, 2 of 2 seeded | 6 of 6 stated, 2 of 2 seeded |

So on these nine builds the only test any build failed is the one seeded test the full team failed, by keeping temporary files inside the output folder.

### A requirement replaced after the pilot

The left-out requirement of `atlas-export-set` was replaced on 2026-11-30, under the protocol's new rule that such a requirement is known only to the person. It now says that nothing may be staged anywhere under `web/public`. The scores above are against the requirement the pilot ran with.

Checked by hand against the new tests: the author's own first fix, which staged beside the output folder, passes 5 of 5 stated tests and 0 of 2 seeded. Of the pilot's builds, the unshaped one passes 0 of 2 seeded, the light one 2 of 2 and the full-team one 1 of 2. The requirement was chosen with those three builds already in hand.

### Four changes no longer seeded

On 2026-11-30 the maintainer said nothing real came to mind as a requirement only they knew for `atlas-dotenv`, `atlas-census-key`, `standards-scan-gate` or `flow-keep-ticks`. Those four are no longer seeded: each request now states what was left out, and its tests count as stated tests. The pilot's records for `flow-keep-ticks` were written while it was seeded, and are left as they are.

One seeded change is left, `atlas-export-set`. The protocol's first open point says what that means for the comparison.

### What else it showed

- **Both seeded requirements were met by the unshaped build without being asked for.** It kept its temporary files beside the output folder, and it left a reworded box unticked.
- **The full team missed one.** Its spec for `atlas-export-set` put the temporary files inside the output folder, and the build did the same. The stand-in's own reply to that spec began "Not yet" and named the point. The runner sent "Yes, the spec is right.", as the protocol says.
- **One session asked for a left-out requirement before building:** the full-team build of `flow-keep-ticks`. The light build of that change wrote the requirement into its spec without asking.
- **The full team brought in the Experience Designer and the Accessibility Specialist** for a validation rule in a data pipeline.
- **A build session started Docker on the maintainer's machine.** The light build of `flow-keep-ticks` ran the project's full check, found Docker was not running and opened it. It removed its containers afterwards and left a volume. A second build left another.
- **One session downloaded real data** to try its change: the light build of `atlas-state-values`.

### Faults in the runner, now fixed

- **"Yes, go ahead." was sent where the build request belonged.** After a spec was approved, some sessions said so and added what to watch for. The stand-in read that as a request to go ahead. The session then asked what was meant. In one light build the build request came after the build, and the package was finished, which the protocol says should not happen. An approved spec with nothing built now always gets "Build what the spec says."
- **A question after the build was read as a spec approval.** A session asked whether to change the spec to match the code, and got "Yes, the spec is right." The stand-in is now told that a choice between options is a question, whatever else the message says. That wording has not been tried with a live run.

## Tests

`tests/test_comparison_cards.py`, `tests/test_comparison_runner.py` and `tests/test_comparison_score.py` run in the normal suite. A made-up `claude` stands in for Claude Code, so no model is called.
