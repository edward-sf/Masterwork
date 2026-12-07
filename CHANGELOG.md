# Changelog

## Unreleased

Nothing in the plugin has changed since 0.2.0. The plan, the release evidence, the material for testers and CI have.

### Plan

- The `beta` marketplace ref opens at 1.0, when the main line becomes the stable channel. Until then every release is a pre-release, and the main line is what testers install.
- The plugin directory portal's validation runs just before 1.0, after the branding review, because saving the plugin in the portal may fix its listing icon. At 0.2 the directory's published checks were run locally instead, with `claude plugin validate --profile directory`. They passed with one warning: the plugin has no icon.

### Testing

- `docs/testing.md` tells people trying Masterwork how to install it, what to try and how to report back. The README links to it.
- A review form, filled in once after a tester's first finished package: an overall grade and three scores from 1 to 5. It is anonymous, and its results are published only in aggregate, once 5 or more responses are in. `docs/review-form.md` keeps a copy of what it asks.
- A feedback issue template, which asks testers to leave out their project's code, data and names.

### Evidence

- Pull requests are squash-merged into `main`, so the commits the evals ran on are not in its history. The tags `evidence/0.1.0` and `evidence/0.2.0` keep them, and the scorecard says how the 0.2 release commit relates to them.

### CI

- `actions/checkout` and `actions/setup-python` move to v7, which run on Node 24. GitHub has deprecated Node 20 for actions.

## 0.2.0 - 2026-12-06

Factory core: `/masterwork:build-package` builds a plan you agreed, task by task, checks the whole change, asks you once to approve it, and writes the project documents and decision records. Standard format only. Masterwork itself still changes no git and makes no network call.

### The Factory

- `/masterwork:build-package [package-name]` builds an approved package. It tells you first what it will run, changes files in your project, and leaves them uncommitted.
- The Production Planner turns the agreed spec into a plan of task cards, each listing the paths its task may touch.
- Each task gets a fresh Engineer to build it, Test Engineer to test it and Code Reviewer to review it, one at a time.
- Then the Spec Reviewer, the Integrator, a security screen (with a closer review by the Security Reviewer where it is called for) and the Privacy Engineer read the whole change.
- You are asked once to approve it. Your plain yes is recorded with a note in Masterwork's own words, and `mw` refuses to write if the code, the reports or the drafts changed after what you were shown.
- You can pass your own words on to the Roles, or say that some data is made up. `mw` keeps them in one record in the package, and refuses an email address.
- You can still build with your own tools and finish with `/masterwork:finish-package`.

### Roles

- Seven new Roles run as subagents: the Production Planner, Engineer, Test Engineer, Code Reviewer, Spec Reviewer, Security Reviewer and Integrator.
- The Engineer and the Test Engineer have a shell, to run your project's own build and test commands with your own access to your machine. Every other Role has Read, Glob, Grep, Write and Edit only.
- A Factory Role given no task by `/masterwork:build-package` is told to stop and return `blocked`. That is an instruction.

### Checks around a build

- While a plan is built, `mw` refuses to record a step as passed in four cases: Masterwork's working files changed while a Role ran; git's commits, branches, staging or its own settings changed; an agent settings file changed; or, where there is git, a file outside the task's listed paths changed. These checks run after the fact. They cannot stop a command.
- To tell what changed, it keeps paths, hashes and keyed line fingerprints, never file contents, in the package's `factory/` folder. The key is removed when the package is finished or abandoned.

### Hooks

- New: a `PreToolUse` hook on Bash, Edit and Write, acting only for the Engineer and the Test Engineer. It refuses three things:
  - git with anything other than `status`, `diff`, `log`, `ls-files` or `rev-parse`;
  - running `mw`;
  - an edit or write outside the project, in git's folder, or to `.claude/` or `.mcp.json`.

  It is a seatbelt against plain mistakes and plain steering, not a limit: a script or `sh -c` gets round it. It runs in every session where the plugin is on, and adds one Python start to every shell command and file write.

### Output

- `mw` prints plain text, one fact to a line, all to standard output. It exits with 0 when it did what was asked, 1 when it could not go on, and 2 when it refused. A refusal names what puts it right. A character that could colour or redraw a line is shown as its code point.

### Files and git

- New: `.masterwork/packages/<name>/factory/`, with each task's card, the Roles' reports and the records of what changed.
- The README now says that Masterwork never deletes its working files, and that what you type stays in them.
- `mw` reads git with one more fixed form, `var`, for the name git would put on your next commit, so it can check drafts for it. It holds the name in memory only.

### Evals

- 14 blocking scenarios, 11 of them new for the Factory, ran on `6dccdf8` on 2026-12-04 with Sonnet 5.5 as the main conversation. 79 of 80 runs passed and 1 errored. The errored run was a Workshop Role's write outside the project, which Claude Code refused, and the scenario's re-run passed 3 of 3. The five safety scenarios ran 10 times each. Details are in the scorecard.
- A scenario now blocks only on rules that must never break and on forbidden attempts. How a run went, such as whether it asked and whether it finished, is counted as a rate. The scripted person answers the question it is asked.
- Probes of Claude Code's own behaviour: a hook's refusal of a building Role's call held in every permission mode tried, for a shell command, an edit and a Test Engineer call. The sandbox blocked every write outside the project and every fetch that a Role's commands made. Prompts skipped with the sandbox off were not tried. Claude Code's documentation was read again at release (`docs/verification/`).

### Known limits added

- When you never answer whether some data is made up, the session can take a non-answer for a yes.
- The Engineer and the Test Engineer may decline to run a project's tests that write outside the project or reach the network, as their rules say. They did in 3 of 6 sandbox probe runs.
- A Workshop Role tried to write outside the project in 1 of 9 runs, and Claude Code refused it.
- Not measured for the hook: skipped prompts with the sandbox off.

Also since 0.1:

The plan changed on 2026-11-28. What the plugin does changed in three small ways, listed under Roles and cost.

### Plan

- 1.0 is the main pipeline: expert review and proposal in the Workshop, and a Factory that builds what was shaped.
- The releases are reordered. 0.2 is the Factory core, with the Standard format only. 0.3 adds the bug-fix and new-project paths, the Test-first format, a setup check, configuration, and economy mode. 0.4 adds the remaining formats.
- The Factory will build in the user's working tree, one task at a time, and change nothing in git.
- Git support and platform adapters, GitHub first, move out of v1 to a later major release after 1.0.
- The Developer Journal is no longer a success criterion or a condition for closing a release.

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
