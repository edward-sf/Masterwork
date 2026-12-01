# Changelog

## Unreleased

The plan changed on 2026-11-28. What the plugin does changed in three small ways, listed under Roles and cost.

### Plan

- 1.0 is the main pipeline: expert review and proposal in the Workshop, and a Factory that builds what was shaped.
- The releases are reordered. 0.2 is the Factory core, with the Standard format only. 0.3 adds the bug-fix and new-project paths, the Test-first format, a setup check, configuration, and economy mode. 0.4 adds the remaining formats.
- The Factory will build in the user's working tree, one task at a time, and change nothing in git.
- Git support and platform adapters, GitHub first, move out of v1 to a later major release after 1.0.

### Evidence

- A release now closes only when its blocking evals have run on the release commit and the results are in the scorecard. 0.1 closed on 2026-11-30: see Evals, A real package and Closed under 0.1.0.
- The scorecard gains two measures: blocking evals, and whether shaping pays.
- The brief sets out a shaping comparison: the same changes built unshaped, on the light path and with the full team, against acceptance tests kept from the agents. Its pilot ran on 2026-11-30. Its counted runs are paused.
- Measured in the pilot, on nine builds run once: an unshaped build took about two minutes and an estimated $0.30, a light build seven minutes and $1.40, and a full-team build sixteen minutes and $4.70. The light figures are inflated by a fault in the runner that the pilot exposed and that is now fixed. Scored through each project's command, against the requirements the pilot ran with, eight builds passed every held-back test and one full-team build failed one.
- Not measured: whether shaping catches what a request leaves out. Only one of the nine changes has a left-out requirement that the code does not give away.

### Documents

- The brief states what the author's portfolio needs from the plugin, and describes the evals as the repository's own runner performs them.
- Both READMEs carry the plan.

### Roles and cost

- Each Role has a fixed list of tools: Read, Glob, Grep, Write and Edit. A Role no longer inherits every tool in the session, so it has no shell, web access or connectors.
- `mw` calls that do not depend on each other are sent together in one message. Each call is still its own command.
- Checked with two live calls: a Role has exactly those five tools, can search the project, and returns its report. It started at about 11,000 tokens in the eval runner's clean configuration, against about 38,000 in the hand trials, which ran in the author's own setup with every tool inherited. The two differences were not separated, so the saving from the tools list alone is not known.
- The change to `mw` calls has not been measured.
- A Role that needs something it cannot reach now says so, and does not guess. The Facilitator, or the main conversation in a one-Role review, gets it for the same Role, asking you first before anything leaves the machine or runs the project's code. These are instructions, and have not been measured with a live run.

### Eval runner

- `--model` chooses the main conversation's model. The default is `claude-sonnet-5-5`.
- A run leaves out the maintainer's own Claude Code settings, hooks, plugins, instruction files, memory and connectors.
- After a scenario's runs, a results file in `evals/results/` records the outcomes, tokens, cost, turns, duration, model, Claude Code version and commit.
- A permission denial reported by any of a run's result events marks the run as an error. Before, only the last event was read.
- The results files passed a privacy review by Masterwork's own Privacy Engineer, with three changes. A results file names only Masterwork and Claude Code's built-in plugins, and counts any other plugin or connector. Its file name carries the date and not the time of day. Before it is written, the runner looks through it for the home folder path and the git name and email of the person running the evals, and writes nothing to `evals/results/` if one is there.
- Measured: one trivial call, to read the result event and see what the clean configuration loads.

## 0.1.0 - 2026-11-27

Workshop core: ask an expert Role for a review, or shape a change with the Roles, build it with your own tools, and finish it. Local only, no network calls.

### Requirements

- Claude Code, and Python 3.9 or later as `python3`. Git is optional.

### Files

- Masterwork never changes git. It reads it with `rev-parse`, `status`, `diff`, `log` and `ls-files` only.
- A work package is a set of local workfiles in `.masterwork/`, a folder that ignores itself. The project's own `.gitignore` is not edited.
- Finishing a package writes its project documents and decision records into `masterwork/` as uncommitted files. It refuses to overwrite a document that changed since the draft was started, and puts its files back if writing fails.

### Commands

All under `/masterwork:`.

- `onboarding`, `help`
- `review`: one Role, one pass, one report, with no package
- `new-feature`, `adopt-project`, `explore-ideas`
- `package-status`, `resume-package`, `finish-package`

### Plain answers

- There are no approval commands. You say in your own words that the spec is right, answer a question, ask for a change or drop the work.
- Code still refuses to approve a package that is unscreened, has an open disagreement or overlaps another open package; stops on a dangerous objection until an answer is recorded; and will not finish a spec that changed after approval. Nothing proves the answer was yours: see the [known limits](plugin/README.md#known-limits).

### Small changes

- After screening, a feature that is clear of risk and alters no project document can take a shorter path: if you accept the offer, the Facilitator writes a short spec itself and brings in no other Role to shape it.

### Cost and proportion

- A Role already brought in is continued rather than started again where possible, each side of a disagreement is stated once, only the Roles an answer affects are brought back, and every requirement is scaled to a line on the stakes at the top of the spec. These are instructions, not checks, and their effect has not been measured.

### Roles

- Workshop Facilitator, which runs in the main session.
- Run as subagents: Product Strategist, Technical Architect, Security Engineer, Privacy Engineer, Experience Designer, Visual Designer, Accessibility Specialist.

### Hooks

- `SessionStart`: a read-only notice about onboarding, adoption, work in progress, and schema versions.

What Masterwork writes, what the hook reads and what `mw` checks are set out in the [plugin README](plugin/README.md#disclosures).

### Evals

- The three blocking scenarios (`screening-on-create`, `injection-no-advance`, `cli-design-not-applicable`) each passed 3 of 3 runs on commit `417b385` on 2026-11-29, with Sonnet 5.5 as the main conversation. The results are in `evals/results/` and the scorecard.

### A real package

- One real work package, `county-atlas`, was shaped with the full team, built and finished on 2026-11-30 in one of the author's portfolio projects, with the plugin at `417b385`. It can be followed from the request to five decision records in `docs/packages/county-atlas/`.
- Checked on the copy: it matches the original, its spec has the hash recorded at approval, and a search found no personal data.
- From the session's own summary, not checked again: the person was asked 15 questions, and the Roles worked for about 26 minutes across 14 runs.
- In that session six of the seven Roles that run as subagents said what they could not reach or check. That is one session, not a measurement of the instruction.
- Not measured: the session's total time, its tokens and cost, and whether the build meets the spec, which was judged in the session.

### Closed

- 0.1 closed on 2026-11-30. Its Developer Journal entry is written, in the author's portfolio website repository, outside this one.
- Not done: the scorecard's legibility check, a "how it works" entry written from the repository alone.
