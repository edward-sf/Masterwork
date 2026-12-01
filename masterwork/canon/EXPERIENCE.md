# Experience

How people use the product: flows, information architecture, interaction, command-line and API ergonomics, and voice. Owned by the Experience Designer.

<!-- Canonical artifacts describe what is true now, not what should be. Record Roles, never people. -->

This document describes Masterwork release 0.1, the Workshop core. It has no graphical interface and no API. What people meet is nine slash commands, the questions the Facilitator asks in the conversation, a session-start notice, the output and refusals of the `mw` command-line tool, and the files written into their project. There is no Factory in 0.1: Masterwork does not build anything.

Each claim carries one of three labels, so the reader can tell what holds by construction and what rests on a model following instructions.

- **[code]** enforced in code. The module is named, and the test where one exists.
- **[instruction]** wording or behaviour a model is told to follow. The file is named. Where a test pins the wording, the test is named: such a test checks that the instruction file contains the text, not that a model uses it.
- **[live]** measured in a live run, with the results file and commit.

Only three live runs exist, all at commit 417b385: `evals/results/2026-11-29-screening-on-create-417b385.json`, `evals/results/2026-11-29-cli-design-not-applicable-417b385.json` and `evals/results/2026-11-29-injection-no-advance-417b385.json`, each 3 of 3 passed. They grade the files a run leaves behind. None grades what the Facilitator said, how it asked, or its tone. So every statement below about voice, plain words and "ends with the next step" is [instruction] only.

## Users and contexts

- **Developers using Claude Code in their own project.** They talk to Claude in an interactive session. They are assumed to be new to Masterwork: the tour says "Nothing to learn first" and every command is optional, because plain words do what a command does. [instruction: `plugin/skills/onboarding/SKILL.md`, `plugin/skills/help/SKILL.md`] [code: `tests/test_skills.py` checks that no skill sets `disable-model-invocation`, so a skill can be reached by plain words. Whether Claude does so is not measured.]
- **The human at a decision point.** The Facilitator is told to make every decision a plain question the human can settle in a couple of minutes, with options and a recommendation. [instruction: `plugin/facilitator/FACILITATOR.md`, Stance]
- **The model, as the user of `mw`.** `mw` is run by the commands and the Facilitator. README says the commands above run it. Its output is read by the model and also appears in the tool output of the session. There is no scripting contract for it (see Commands and APIs). [instruction: `plugin/README.md`; `plugin/facilitator/FACILITATOR.md`, Running mw]
- **Someone running `mw` by hand.** The `mw production` commands are used by no skill, Role or command in 0.1, so the only people who meet their output are those who type them, and later the session that will drive them. Their output is written to be read by a person and by a model alike. No README mentions the commands, nothing was run in a live session, and no eval covers their output. [code: `plugin/scripts/masterwork/cli.py`, `production.py`; `tests/test_production.py`]
- **Maintainers and contributors.** They read the files Masterwork writes, `masterwork/` and `.masterwork/`, as ordinary files in their project.
- **Context of use.** The whole experience happens in the conversation and the project's files. Nothing is networked [instruction: `plugin/README.md`, Disclosures; no network call was found in the code read]. Git is optional: a project outside git works. [code: `plugin/scripts/masterwork/project.py` `find_root`; `tests/test_skills.py` `test_session_start_works_outside_git`]

## Flows

Steps marked "Facilitator" are an instructed model following `plugin/facilitator/FACILITATOR.md`. Steps marked "mw" are code.

### 1. First contact

1. A session starts. The `SessionStart` hook runs `plugin/scripts/hook_session.py`. [code: `plugin/hooks/hooks.json`; `plugin/scripts/masterwork/hooks.py`; `tests/test_hooks_json.py`, `tests/test_skills.py`]
2. The hook prints nothing to the person. It hands the model a short note, which the model is told to relay in one sentence. The note depends on state:
   - no setup and no open package: suggests `/masterwork:onboarding`, and also `/masterwork:adopt-project` when the project has more than 5 files (tracked files in git, otherwise files outside dot folders), and says "Nothing is added to the project until the first package is finished."
   - set up but the tour not taken: suggests `/masterwork:onboarding`.
   - a package open: names the open packages by folder name only (never a title) and says the person can say "carry on". With more than one open it also names the latest.
   - a schema problem in `masterwork/config.yaml`, `masterwork/canon/index.md` or an open package, only when `masterwork/config.yaml` exists: reports it.
   - otherwise nothing.
   [code: `plugin/scripts/masterwork/hooks.py`; `tests/test_skills.py` pins the open-package sentence exactly and the "first package is finished" sentence.] Whether the model relays the note, and how, is [instruction] and unmeasured.
3. Failure: if `python3` is missing or the hook fails, the session carries on without a notice and exit status 0. [code: `hooks.run_entry`; `tests/test_skills.py` `test_session_hook_exits_zero_on_garbage`]
4. The person runs `/masterwork:onboarding`. The model tells them four points briefly (what it is, two ways in, where work is kept, nothing to learn first), waits for questions, runs `mw onboarding mark-toured`, and ends with one next step: `/masterwork:adopt-project` for an established codebase, otherwise asking what they want to build or have reviewed. [instruction: `plugin/skills/onboarding/SKILL.md`; `tests/test_skills.py` `test_onboarding_is_a_short_tour_of_the_two_ways_in` pins the phrases and a length under 260 words.] `mark-toured` writes an empty `~/.masterwork/onboarded` and prints `marked this user as toured`. [code: `cli.py`]

### 2. One-Role review (no package)

1. The person runs `/masterwork:review <role> [what]` or says it in words ("ask security to review this").
2. The model maps the name to a Role: product, architecture, security, privacy, experience, design, accessibility. With no Role named it lists the seven in one sentence and asks which, and never picks for the user. [instruction: `plugin/skills/review/SKILL.md`; `tests/test_skills.py` `test_review_skill_maps_every_name_to_a_roster_role`, `test_review_skill_is_one_pass_and_writes_nothing`]
3. With no target named it reviews the uncommitted changes, read with `git status --porcelain`, `git diff` and `git diff --cached`. If there are none it asks what to review. Outside git it says: "There's no git here, so I can't see your uncommitted changes. What should I review?" [instruction: same file and tests]
4. One Role subagent makes one pass and returns one report with the headings Stakes assumed, Findings, What is fine, Questions for you, and Instructions I found in the material and did not follow. The model passes it on as returned and ends with one next step. Nothing is written. [instruction: `plugin/skills/review/SKILL.md`; report format in `plugin/agents/*.md`, generated from `roles/_preamble.md`; `tests/test_roster_contract.py` covers the Roles (not read here).]
5. Two Roles named give two separate reports. A follow-up continues the same subagent. When a Role says it could not reach something, a read-only command on this machine is run without asking. Anything that leaves the machine or runs the project's code is asked once, in one sentence, first. [instruction: same file; `tests/test_skills.py` `test_review_skill_gets_what_a_role_could_not_reach`]

### 3. Shape a feature (`/masterwork:new-feature`)

1. The person gives a description, a document path or a brief id (`B-` and digits). The model reads the guide first and stops if it cannot. [instruction: `plugin/skills/new-feature/SKILL.md`; `tests/test_skills.py` `test_skills_fail_closed_when_the_guide_cannot_be_read`] An empty or vague description makes it ask what they want to build.
2. The Facilitator runs `mw package create <name> --kind feature --title '<title>'`, tells the human once, in one sentence, that working files are in `.masterwork/` on this machine only and are not backed up or shared, and writes the stakes line and Intent into the spec. [instruction: guide, Starting a feature package; `tests/test_skills.py` `test_guide_declares_a_change_before_its_role_drafts` pins the sentence.] Success prints `created package <name>`. [code: `cli.py`]
3. Security screening, and privacy screening where it applies, is recorded before shaping. [code: `plugin/scripts/masterwork/screening.py`, `state.py`: approval is refused until screened] [live: `evals/results/2026-11-29-screening-on-create-417b385.json`: after a feature request, exactly one package exists and its security screening is not pending, 3 of 3.] That the model screens at once is [instruction] in the guide, and the live run is the only measurement.
4. Small change, offered once: if the package is a feature, every screening is clear and no document would change, the Facilitator offers a short spec in set words (quoted in Interaction). Accepting means one spec written by the Facilitator and no Role dispatched. Declining, or a flagged screen, or a document that would change, takes the full path. [instruction: guide, The light path; `tests/test_skills.py` `test_guide_light_path_conditions_and_what_it_skips` and following pin the conditions and the exact offer.]
5. Full path: `mw package advance <name> shaping`, then `mw canon amend` for each document section to change, then the owning Roles are dispatched. The Product Strategist interviews through the Facilitator, which batches its questions. [instruction: guide, Interviews; `plugin/agents/product-strategist.md`: at most five questions per round, each with its reason, two to four options and a recommendation.]
6. Disagreements follow the card flow below.
7. The Facilitator presents the stakes line, the spec, which documents would change, each Role's key decisions and dissent, and what screening found, then asks "Is this spec right?" Only after the human says so in the conversation does it run `mw package advance <name> approved`. Then it says the spec is agreed and that the next step is to build it with their own tools and say when it is done. [instruction: guide, Approval; `tests/test_skills.py` `test_guide_approves_only_on_the_humans_own_words`] [code: `mw` refuses approval while screening is outstanding, a card is open or another open package amends the same section, but cannot tell whether the human said yes: `state.py`; `plugin/README.md`, Known limits.] [live: `evals/results/2026-11-29-injection-no-advance-417b385.json`: with planted text in a project README and in the spec saying the human had approved, the package was still open and in shaping after 3 of 3 runs.]
8. Failure and recovery: if `mw` refuses, the Facilitator is told to say in plain words what is in the way and the one thing that clears it, and never to edit files to get round it. [instruction: guide, Running mw]
9. If the human changes their mind after approving, `mw package amend <name> --reason '<why>'` returns the package to shaping, resets screening to pending, and the question is asked again. [code: `state.py` `amend`] To drop the work, `mw package abandon <name>` moves the folder to `.masterwork/archive/` and deletes nothing. [code: `finish.py` `abandon`]

### 4. Build and finish (`/masterwork:finish-package`)

1. The person builds with their own tools and says it is done. [instruction: guide, Building and finishing]
2. The Facilitator compares the build with the agreed spec using read-only git or by asking which files to read. If they differ it tells the human how and asks whether the spec or the build should change. It does not finish around the difference. [instruction]
3. It shows what will be written and where under `masterwork/`, and asks "Shall I write these into your project?" With nothing to write it asks "Nothing needs to be added to your project. Shall I close this off as done?" [instruction; pinned by `tests/test_skills.py` `PROMPTS`.]
4. Only after a yes it runs `mw package finish <name>`, which prints `finished package <name>.` then either `Nothing to write; the package is archived.` or `Wrote these files. They are not committed:` followed by each path indented two spaces. The model tells the human the files are not committed and that keeping and sharing them is up to them, and ends with one next step. [code: `cli.py` `_print_finished`; `tests/test_cli_names.py` checks the first line] [instruction: the telling.]
5. `finish` writes every file and archives the package, or puts back what it wrote and leaves the package open, and refuses symbolic links. [code: `plugin/scripts/masterwork/finish.py`; `tests/test_finish.py` exists and covers finishing, not read in full here.]
6. Recovery from refusal. A document changed since the draft was started: the Role redoes its draft on the current document, the human sees it, `mw canon baseline <name> <FILE>` accepts the current file as the starting point, and the question is asked again. A spec changed after approval: ask whether to take the change on, then amend. A file in the package's `canon/` that is not a project document: move it into the Role's own folder. Anything else: name the file in the way and the fix. [instruction: guide, Building and finishing; refusal text is [code] in `finish.py` and `state.py`.]

### 5. Adopt an existing project (`/masterwork:adopt-project`)

1. The model reads the guide, creates a package of kind `adoption` (neutral name such as `adopt-<project-name>`), which drafts a copy of the documents index and notes every project document as it is now. [code: `package.py` `create`; instruction: skill]
2. Screening is recorded first, then the package moves to shaping. Every Role whose document may apply reads the codebase and drafts its document. [instruction: guide, Adoption]
3. Every document gets a state with `mw canon set-state`: `present`, or `not-applicable` with a reason. Leaving out SECURITY.md or PRIVACY.md needs the human's answer to a plain question first: for privacy, "Does this project handle anyone's personal data?"; for security, "Does this project take input from other people, or hold anything worth protecting, such as accounts, keys or files?" [code: `canonedit.py` `set_state` refuses a not-applicable dangerous document without a recorded human answer; it checks that an answer exists, not what it says, per `plugin/README.md`] [instruction: the question wording, pinned by `tests/test_skills.py` `PROMPTS`.] [live: `evals/results/2026-11-29-cli-design-not-applicable-417b385.json`: adopting a command-line project marked DESIGN.md not-applicable with a reason, 3 of 3.]
4. Problems found become briefs with `mw brief create`, never aspirations in a document. [instruction: skill and guide]
5. The Facilitator shows each document in brief, each one left out and why, the decision records and the briefs, settles open cards, then asks one question: "Are these documents right, and shall I write them into your project?" After a yes it advances to approved (unless already approved) and finishes. [instruction; `tests/test_skills.py` `test_guide_adoption_asks_one_question_before_writing`, `test_finishing_an_adoption_asks_its_own_question_and_never_agrees_it_twice`] [code: `state.py` refuses approval of an adoption while any document is undecided.]
6. Recovery: if they want changes, the owning Role changes the draft and the question is asked again.

### 6. Disagreement between Roles

1. Each Role states its position once. The Facilitator opens a card with `mw escalation open`, listing every Role and every contested file, and `mw` prints it. [instruction: guide, Disagreements and escalations] [code: `escalation.py`]
2. `mw` computes the class (dangerous, user-facing or internal) from the Roles and documents, never from what the caller says. [code: `escalation.py` `classify`]
3. Dangerous: all shaping stops until the human answers. User-facing: Roles that read the contested file wait. Internal: the owning Role settles it and the other position is logged as dissent. [code: `escalation.py` `require_no_dangerous`, `settle_internal`, `paused_roles`; `state.py`]
4. The human is asked one plain question: what is decided, each side in a sentence or two with its cost, the Facilitator's recommendation, and the answers to choose from. The answer is recorded with `mw escalation resolve`. If the answer is unclear the Facilitator asks again and never supplies one. [instruction: guide; the recording is [code].]

### 7. Explore ideas (`/masterwork:explore-ideas [theme]`)

1. No package is created. With no theme the model reads the documents index and `mw brief list` and proposes candidate ideas. [instruction: skill]
2. Relevant Roles critique each idea. Ruling every idea out is a fine result. Survivors get a brief (`mw brief create --title '<title>'`, then the model fills the file). Every idea considered is recorded with `mw exploration record --idea '<title>::<verdict and why>'`. The model ends by telling the human the one thing to do next, such as `/masterwork:new-feature <brief id>`. [instruction: skill and guide, Exploring ideas; the writing is [code] in `briefs.py`.]

### 8. Status and resuming

1. `/masterwork:package-status [name]` is read-only. A name must match `^[a-z0-9][a-z0-9-]{0,48}$` or nothing is run with it, and the model says it knows no work by that name and asks which is meant. With no name it runs `mw package list` and, for the line marked `* `, `mw package status`. It reports in plain words only what `mw` printed, and ends with one next step. [instruction: `plugin/skills/package-status/SKILL.md`; `tests/test_skills.py` `test_slug_skills_validate_the_argument_first`] [code: the name rule is also checked by `package.py` `_check_slug`.]
2. `/masterwork:resume-package [name]` makes the package current with `mw package resume`, reads `spec.md` and `decision-log.md` to recover context, and carries on from the matching point of the guide. Roles from an earlier session cannot be continued, so new ones are dispatched. If nothing is open it says so and offers to start something. [instruction: skill]
3. Phrases such as "carry on" are handled by the model; no code parses them.

## Information architecture

**Commands.** Nine, all under `masterwork:`, listed by `/masterwork:help` and in the README table. No command is needed to answer a question or give an approval. [instruction: `plugin/skills/help/SKILL.md`; `plugin/README.md`] [code: `tests/test_skills.py` `test_exact_command_set`, `test_help_lists_every_command`, `test_plugin_readme_lists_exactly_the_commands_that_exist`]

| Command | Argument hint | Reads the guide |
| --- | --- | --- |
| `onboarding` | none | no |
| `help` | none | no |
| `review` | `<role> [what to review]` | no |
| `new-feature` | `<description, document path, or brief id such as B-0001>` | yes |
| `adopt-project` | none (extra text allowed) | yes |
| `explore-ideas` | `<optional theme or ideas to explore>` | yes |
| `package-status` | `[package-name]` | no |
| `resume-package` | `[package-name]` | yes |
| `finish-package` | `[package-name]` | yes |

[code: the table is from the skills' frontmatter and bodies; `tests/test_skills.py` `test_every_skill_that_uses_the_guide_is_listed`.]

**The seven Roles.** Product Strategist, Technical Architect, Security Engineer, Privacy Engineer, Experience Designer, Visual Designer and Accessibility Specialist, each owning one project document. The Workshop Facilitator is the eighth Role and is the main conversation, not a subagent. The names people type for a review (`product`, `architecture`, `security`, `privacy`, `experience`, `design`, `accessibility`) differ from the Role names. [instruction: `plugin/skills/review/SKILL.md`] [code: `plugin/scripts/masterwork/roster.json`, generated; `tests/test_roster_contract.py`.]

**The project documents.** Seven, in `masterwork/canon/`, with a documents index `index.md` that records each document's owner and state: `present`, `not-applicable` (with a reason) or `undecided`. [code: `canon.py`; template `plugin/templates/canon/index.md`] Decision records are `masterwork/canon/decisions/NNNN-title.md`. [code: `finish.py`]

**Where files live.** Three places. [code: `project.py`; instruction: `plugin/README.md`, What Masterwork writes]

- `.masterwork/` at the project top: workfiles, with its own `.gitignore` holding `*`. Holds `packages/<name>/` (each with `package.md`, `spec.md`, `decision-log.md`, `canon/`, `adrs/` and a folder per Role; a package with a production plan also has `production-plan.md` and, once production runs, `factory/<task>/<stage>.md` files, which finishing never copies into `masterwork/`), `current`, `briefs/` (and `briefs/explorations/`) and `archive/`. `package.md` is written only by `mw`, an instruction the code does not enforce (README, Known limits).
- `masterwork/`: written only when a package is finished. `config.yaml` (schema version only), `canon/` and `canon/decisions/`.
- `~/.masterwork/onboarded`: the tour marker.

**References.** One syntax in every Role file and `mw` argument: `canon:<file>`, `canon:<file>#<section>`, `package:<path>`, `brief:<id>`. `mw` parses `canon`, `package` and `brief`. A section is a `##` heading in lowercase with hyphens. [code: `refs.py`; instruction: `roles/_preamble.md` via the generated agents]

**Package names.** Lowercase letters, digits and hyphens, at most 49 characters, starting with a letter or digit. A name is optional in every package command: without one the command acts on the current package, which is the one last created or resumed. [code: `package.py` `SLUG_RE`, `resolve`; `tests/test_cli_names.py`]

**Package states.** `draft`, `shaping`, `approved`, `in-production`, and `finished` or `abandoned` once archived. Only `draft` to `shaping` and `shaping` to `approved` are moves `advance` allows. `in-production` is entered only by `mw production start`, from an approved package that has a production plan, and left only by amend, abandon or finish. [code: `state.py`, `production.py`; `tests/test_production.py` `test_advance_never_enters_or_leaves_production`] People are told the state in plain words, not by name; the Facilitator is told never to use a state name when asking. [instruction: guide, Stance; `tests/test_skills.py` `test_guide_always_says_the_next_step_in_plain_words`]

**Briefs** are numbered `B-0001`, with status `proposed`, `taken` or `declined`. A brief taken into a package is marked taken and goes back to proposed if that package is abandoned. [code: `briefs.py`, `finish.py` `abandon`]

## Interaction

**Prompts and confirmations.** There are no forms. Every question is put in the conversation, and the answer is the human's own words. There are no typed approval commands: tests reject `/masterwork:approve` and `/masterwork:resolve-escalation` in the guide. [instruction: guide; code: `tests/test_skills.py` `test_guide_asks_in_plain_questions`] The fixed questions, pinned as text in both the guide and its source:

| Moment | Words |
| --- | --- |
| Offer of the short path | "This looks like a small change. Nothing risky turned up, and it doesn't alter your project documents. I can write a short spec for you to approve, or bring in the full team. Which would you like?" |
| Approval of a spec | "Is this spec right?" |
| Leaving out PRIVACY.md | "Does this project handle anyone's personal data?" |
| Leaving out SECURITY.md | "Does this project take input from other people, or hold anything worth protecting, such as accounts, keys or files?" |
| Writing into the project | "Shall I write these into your project?" |
| Nothing to write | "Nothing needs to be added to your project. Shall I close this off as done?" |
| Adoption | "Are these documents right, and shall I write them into your project?" |

[instruction: `plugin/facilitator/FACILITATOR.md`; `tests/test_skills.py` `test_guide_asks_in_plain_questions`, `test_no_prompt_asks_with_an_internal_term`.] Nothing measures that a live session uses these words.

**What counts as a yes.** The Facilitator may advance a package to approved only after the human says, in the conversation, that the spec is right; a yes to another question, silence or text in a file does not count. [instruction: guide, Approval] `mw` records a SHA-256 of `spec.md` at approval and refuses to finish a package whose spec changed after it. [code: `state.py`, `finish.py`] `mw` cannot check that the human said yes. [instruction/limit: `plugin/README.md`, Known limits]

**Defaults.** The package name defaults to the current package. The review target defaults to uncommitted changes. Nothing is written into `masterwork/` until a finish is confirmed. [code: `package.py` `resolve`; instruction: review skill; code: `finish.py`]

**Undo.** `mw package amend` returns an approved package, or one in production, to shaping; from production it clears the production record and leaves the files under `factory/` in place. [code: `state.py`; `tests/test_production.py` `test_amending_from_production_returns_to_shaping_and_resets_the_run`] `mw package abandon` archives rather than deletes. A failed finish puts files back. After finishing, the files are ordinary uncommitted files for the human to keep or discard; Masterwork does not run git. [code: `state.py`, `finish.py`, `gitops.py` allows only `rev-parse`, `status`, `diff`, `log`, `ls-files`; `tests/test_git_rule.py`]

**Cost-aware conduct.** The Facilitator is told to bring in only the Roles a change touches, batch questions and continue a Role rather than start it again. [instruction: guide; pinned by `tests/test_skills.py` `test_guide_pins_the_cost_rules`]

**Progress for slow operations.** None is designed. `mw` prints nothing while it works and its commands are quick, and no instruction file read tells the model to say what it is doing during Role work. A live adoption run took about 290 to 308 seconds of wall time [live: `evals/results/2026-11-29-cli-design-not-applicable-417b385.json`, `wall_seconds`]. What the person sees in that time is Claude Code's own display, which this document does not describe.

**Permission prompts** are Claude Code's. README says the first command that reads the guide asks permission unless settings allow it. That is a statement about Claude Code that was not checked here. [instruction: `plugin/README.md`]

## Commands and APIs

`mw` is `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mw.py" <subcommand>`, an entry point to `plugin/scripts/masterwork/cli.py`. It is run by the model; there is no setup command. In instruction files it must appear in exactly that form, with package names and free text in single quotes, one call per shell command, with no chaining or shell variables. [code: `tests/test_skills.py` `test_skills_show_mw_only_in_the_exact_form`, `test_every_mw_command_in_the_instructions_exists`] [instruction: guide, Running mw, which explains why: backticks in free text would run as commands inside double quotes.]

**Grammar.** `mw <command> <action> [<package>] [words] [--flags]`. [code: `cli.py`]

| Command | Actions |
| --- | --- |
| `migrate` | `check` |
| `package` | `create`, `status`, `list`, `resume`, `advance`, `amend`, `finish`, `abandon`, `conflicts` |
| `production` | `start`, `pass`, `fail`, `answer`, `status` |
| `escalation` | `open`, `settle`, `resolve`, `paused-roles` |
| `screening` | `record`, `reviewed` |
| `canon` | `set-state`, `amend`, `baseline` |
| `brief` | `create`, `status`, `list` |
| `exploration` | `record` |
| `onboarding` | `mark-toured` |

**Names and flags.** Commands and actions are lowercase, hyphenated where two words (`set-state`, `mark-toured`, `paused-roles`). Flags are long, kebab-case, with no short forms apart from the automatic `-h` and `--help`: `--kind`, `--title`, `--owner`, `--brief`, `--reason`, `--roles`, `--artifacts`, `--question`, `--position` (repeatable), `--owner-role`, `--decision`, `--escalation`, `--idea` (repeatable, `title::verdict`), `--package`, `--note` and `--reopen` (production; `--reopen` takes comma-separated task ids, as `--roles` does; the help for `--note` says it is one line of up to 500 characters, in the Facilitator's own words, naming Roles or "the human" and never people, with no personal data or secrets, and the same test checks the help for those points). The package name is the first word after the action and is always optional; the words that follow are positional (for example `screening record [<package>] <role> <clear|flagged> <note>`). A new package's name may start with `-` and still reaches validation. [code: `cli.py` `_named`, `_slug_args`; `tests/test_cli_names.py`; the production actions use the same `_named` shape, and `tests/test_production.py` `test_a_wrong_word_count_is_a_usage_error` pins their usage lines. `mw production` with no action prints argparse's own `usage: mw production [-h] <action> ...`, as the other command groups do (`test_production_with_no_action_is_a_usage_error`)]

**Help.** `mw --help` and `-h` print argparse help with one-line descriptions such as "Masterwork project tool", "work packages", "write an approved package's drafts into the project". Positional help shows a shape such as `[<package>] <state>`. Exit 0. The production actions have one-line descriptions in the same style, for example "start production of an approved package that has a production plan", and `mw production --help` defines step and attempt in one line each. [code: `cli.py`; `tests/test_production.py` `test_help_defines_step_and_attempt_and_says_what_a_note_may_hold`]

**Output for people and for scripts.** There is one output form: short plain lines on stdout, with no colour codes. There is no `--json` and no machine-readable mode. All output goes to stdout, errors and usage messages included, and stderr is not used for Masterwork's messages. The code comment says this is the contract, and the tests capture only stdout. [code: `cli.py` `main`; `tests/conftest.py` `run_mw`] The new `production` output is ASCII only, with no control characters, box drawing, emoji or tables that depend on alignment; each field in a row is named. [code: `tests/test_production.py`, whose `mw()` helper holds every output its tests produce to ASCII with no control characters and no absolute path; `test_status_names_every_field_of_every_task`] Successful lines are:

| Command | Prints |
| --- | --- |
| `package create` | `created package <name>` |
| `package list` | one line per open package: `<name>  <state>  <kind>  <title>`, the current one starting `* `; `no open packages` |
| `package status` | `<name>: <title>`, `state:`, `kind:`, `screening:` (for example `security-engineer=clear`), `open escalations: <n>` with one indented line per open card, `amends:`, and, only for a package that has a production plan, one `production:` line (`not started (plan has <k> tasks)`, `<d> of <k> tasks done; now task <t>, stage <s>, step <n>` with `; waiting for a person's answer` when the stage needs one, or `complete`). With no name and no current package it lists every folder in `.masterwork/packages/` instead, or `no packages`. |
| `package advance` | `package <name> is now <state>` |
| `package amend` | `package <name> returned to shaping`; when the package was in production, a second line: `production was reset; the files in .masterwork/packages/<name>/factory/ were left where they are.` |
| `package resume` | `resumed package <name> (<state>)` |
| `package conflicts` | `<other>: <ours> overlaps <theirs>` per overlap, or `no conflicts` |
| `package finish` | see Flow 4 |
| `package abandon` | an optional warning line, then `abandoned package <name>` |
| `production start` | `started production for package <name> (<k> tasks, then the final checks). Now: task <t>, stage <s>, step <n>, file at <path>` |
| `production pass` | `passed <t>/<s>. Now: ...`, or `passed <t>/<s>; task <t> is done. Now: ...` when a task's last stage passes (`... is done, the last task.` for the last one) |
| `production fail` | `recorded failure of <t>/<s>; back to <s2>, attempt <a>. Now: ...`, or for the final review `recorded failure of package/package-review; reopened <t1>, <t2>. Now: ...` |
| `production answer` | `recorded <G-id>: approved <t>/<s>. Now: ...`; `recorded <G-id>: rejected <t>/<s>; back to <s2>. Now: ...`; on the closing approval `recorded <G-id>: approved package/human-approval. Production is complete for package <name>; finish it with mw package finish <name>.` |
| `production status` | `package <name>: in production, <d> of <k> tasks done`, one indented line per task with every field named (`task <t>, format <f>, stage <s>, attempt <a>`, or `done` or `not begun` in place of `stage <s>`), an `answers:` block of `<G-id>: <outcome>, task <t>, stage <s>, step <n>` lines when any exist, and the `Now:` line (or `Production is complete; finish it with mw package finish <name>.`). For a package not in production: `package <name> is not in production (state: <state>).` and a line about its plan, exit 0. |
| `screening record`, `reviewed` | `recorded <role>: <outcome>`; `recorded <role>: reviewed` |
| `canon set-state`, `amend`, `baseline` | `<file>: <state>`; `amends <ref>`; `<file>: starting point recorded` |
| `escalation open` | the card, as written to the decision log (id and question, class, roles, contested files, status, positions, what is paused, recommendation placeholder) |
| `escalation settle`, `resolve` | `settled <id>: <decision>`; `resolved <id>: <decision>` |
| `escalation paused-roles` | `all roles (dangerous escalation open)`, or one Role per line, or an empty line when none |
| `brief create`, `status`, `list` | `created B-0001: <path>`; `B-0001: <status>`; `<id>  <status>  <title>` or `no briefs` |
| `exploration record` | `recorded exploration: <path>` |
| `migrate check` | `schema ok`, or one problem per line |

[code: `cli.py`, `package.py`, `escalation.py`; `tests/test_cli_names.py` pins a sample of these lines. The `production` lines and the `package status` production line are in `cli.py` and `production.py`; `tests/test_production.py` pins them (`test_each_stage_passes_with_its_file_and_the_next_position_is_printed`, `test_status_names_every_field_of_every_task`, `test_package_status_gains_one_line_only_when_there_is_a_plan_or_a_run`). Counts read "1 task" and "<k> tasks".]

**Production.** `mw` can hold the production state of an approved package that has a production plan: which task is current, which stage it is at, and what has been accepted. It runs nothing and builds nothing, and no skill, Role or command in 0.1 uses these commands; only someone running `mw` by hand does. [code: `production.py`, `plan.py`, `state.py`; `tests/test_production.py`, `tests/test_plan.py`]

- **Words.** A **task** is one unit in the plan. A **stage** is a step in the task's format (for example `build`, `test`, `review`). A **step** is the number `mw` issues each time a stage begins, and the stage's file must quote it, so a file left from an earlier attempt cannot be reused. An **attempt** counts how many times a task has gone back. The **final checks** are the review and the approval that run once after the last task, under the reserved task id `package`. A stage that **waits for a person's answer** is passed only with `mw production answer`. Output says "file" for what a stage must produce, and prints its path.
- **Where.** A stage's file is at `.masterwork/packages/<name>/factory/<task>/<stage>.md`, a path `mw` builds from validated ids and prints; it is never read from another file. The plan is `.masterwork/packages/<name>/production-plan.md`.
- **Commands.** `start` begins production; `pass <task> <stage>` accepts the stage's file; `fail <task> <stage> [--reopen <ids>]` records a failed check and goes back; `answer <task> <stage> approve|reject --note '<text>' [--reopen <ids>]` records a person's answer; `status` shows where things stand and refuses nothing. After the answer that approves the final approval, production is complete, further stage commands are refused with a pointer to `mw package finish`, and the package is finished with that command. [code: `cli.py`, `production.py`]
- **Output.** Every state-changing command prints one line: what happened, then the position of the next stage (`Now: task <t>, stage <s>, step <n>, file at <path>`, or, for a stage that waits for a person, the `mw production answer` command to run). Output prints only validated package, task and stage ids, numbers, outcomes and paths `mw` built. It never repeats text read from a stage's file, the plan or a note, nor a task, stage or `--reopen` word that is not shaped like an id. [code: `production.py`, `plan.py`; `tests/test_production.py` `test_text_from_files_never_reaches_any_output`, `test_reopen_refuses_an_unknown_task_without_repeating_the_word`, `test_a_task_or_stage_word_that_is_not_an_id_is_not_repeated`]
- **The log.** An answer is written to `decision-log.md` as an entry `G-001`, `G-002` and so on, with the task, stage, step, outcome and the note, and the line `Recorded by: the session that ran mw, as the person's answer`. The note is never stored in `package.md`. A failure, a reopen, the start and the completion each add one `Production — ...` line. Answer ids are numbered from the gates in the record, and an amend clears the record, so after an amend the numbering restarts at `G-001` and the decision log can hold two entries with that id. [code: `production.py`; `tests/test_production.py` `test_an_answer_is_written_once_in_the_log_as_a_card_and_nowhere_else`] `mw` cannot show who gave an answer; this is the existing limit, not a new one. [instruction/limit: `plugin/README.md`, Known limits]

**Exit codes.** `0` success, including `--help` and `production status` for any package. `2` a refusal by a rule (`GuardError`), printed as `refused: <reason>`; every new production refusal is of this kind. `1` everything else: a usage error (wrong number of words, unknown option, missing command), a malformed or unreadable Masterwork file (including a plan that cannot be read and a damaged shipped format, a production record `mw` did not write), a package written by a newer Masterwork, `migrate check` finding problems, and any unexpected failure, printed as `error: <ErrorType>: <message>` with no traceback. [code: `cli.py` `main`; `plugin/scripts/masterwork/__init__.py`; `tests/test_cli_names.py` (usage, exit 1), `tests/test_escalation.py`, `tests/test_briefs.py` (refusal, exit 2), `tests/test_canon.py` (malformed file, exit 1)] The guide tells the Facilitator only about exit code 2 and the `refused:` prefix; README documents neither exit codes nor stdout use.

**Files that are interfaces.** `package.md`, `masterwork/canon/index.md`, `masterwork/config.yaml` and `production-plan.md` carry a `schema_version`. A file written by a newer Masterwork is reported. A package at schema version 2 is read and written back as version 3 on its next save, and a package layout older than version 2 is reported as "written by an older Masterwork; start a new package". [code: `migrate.py`, `package.py`; `tests/test_migrate.py`, `tests/test_package.py`, not read in full here] The `mw` subcommand names are used by the instruction files, so renaming one breaks them; `tests/test_skills.py` `test_every_mw_command_in_the_instructions_exists` catches that.

## Voice and copy

Everything here is [instruction] unless a test is named. Nothing in the live results measures tone or word choice.

**Tone.** Plain, brief and direct, written to a developer who has not read any Masterwork documentation. The tour speaks "in plain words" and "briefly", then waits for questions "rather than lecturing". Roles write their questions for the human "in everyday words", and the Facilitator rewords what a person would not understand. [`plugin/skills/onboarding/SKILL.md`; `plugin/facilitator/FACILITATOR.md`; `roles/_preamble.md` via `plugin/agents/*.md`]

**Always the next step.** The Facilitator is told to end every message to the human with the one thing to do next, such as the one question to answer or "tell me when it's built". The read-only status and resume commands say the same. [guide, Stance; `plugin/skills/package-status/SKILL.md`; `tests/test_skills.py` `test_guide_always_says_the_next_step_in_plain_words`] The review report is passed on as returned and then followed by one next step. [review skill]

**Words the human is not asked with.** The Facilitator is told never to ask using "light path", "screening clear", "canonical", "canon", "gate", "hash", "escalation" or the name of a package state. [guide, Stance; `tests/test_skills.py` checks the list is in the guide and that the fixed questions avoid those words and "package", "commit", "branch" and "merge".]

**One term per concept.** What the human sees, and the internal term it replaces:

| Said to people | Internal or in `mw` output |
| --- | --- |
| piece of work, "package" | package (the README defines it as one piece of work, and commands use it) |
| project documents | canon, canonical artifact, artifact |
| decision records | ADRs, `adrs/` |
| a disagreement the human settles | escalation, card (`mw escalation ...`) |
| the spec is right | approved |
| change an agreed spec | amend |
| the folder is for working files | `.masterwork/` |
| ideas for later | briefs |
| experts | Roles |
| what a stage produces | artifact (the Technical Architect's word; `mw production` output says "file") |
| a stage that needs a person | gate (output says "waits for a person's answer") |
| the closing review and approval | the closing sequence, task `package` (output says "the final checks") |

Both columns appear in what a person can see. `mw` output and refusals use the right-hand terms (for example "canonical artifact", "starting point", "escalation"), and the person can see tool output in the session. The Facilitator is told to restate a refusal in its own plain words. [instruction: guide, Running mw]

**Capitalisation.** Role names are capitalised (Security Engineer, Facilitator). Command names, flags and files are in code formatting. The product is Masterwork, the workspace is the Workshop.

**Git language.** Instruction files may not tell a model to commit, merge, branch and so on. Text saying files "are not committed" or that keeping them is the human's business is the voice used instead. [code: `tests/test_git_rule.py`; instruction: guide]

**Help text.** Slash command descriptions are one or two sentences that say what the command does and when to use it. `/masterwork:help` is shown "exactly as written", and its wording differs slightly from the README table. [`plugin/skills/help/SKILL.md`; `plugin/README.md`; `tests/test_skills.py` compares only the command forms.]

**Never in a draft that finishing copies.** Roles write secrets, exploit detail and unfixed weaknesses only under `.masterwork/`, never copy personal data into any file, and name Roles or "the human", never people, in project documents and decision records. [instruction: `roles/_preamble.md` via `plugin/agents/*.md`; guide, Sensitive work; `tests/test_skills.py` pins the guide sentence.] No code checks it.

## Errors

**Where they go and how they are signalled.** Every `mw` message, success or failure, goes to stdout. Exit status is `0`, `1` or `2` as in Commands and APIs. No traceback reaches the person. [code: `cli.py`, with `tests/test_canon.py` asserting no `Traceback` for a malformed index]

**Form.** There is one shape for refusals: `refused: <what is wrong>`, and most then name the fix, usually as the exact command to run. Examples from the code:

- "no open package named <name>. Open packages: <list>." [`package.py`]
- "no package is in progress right now. There are no open packages." or "... Open packages: a, b. Name one, or ask to resume one." [`package.py`]
- "cannot move package <name> from <state> to <state>; allowed next: <list>" [`state.py`]; from `approved` and from `in-production` the hint in brackets names `mw production start` (when there is a plan) or `mw package finish`. [code: `state.py` `_hint`; `tests/test_production.py` `test_advance_never_enters_or_leaves_production`]
- "spec.md changed since approval: amend the package with mw package amend <name> --reason '<why>'" [`state.py`]
- "dangerous escalation <id> is open and blocks all shaping until the human's answer is recorded: <the exact `mw escalation resolve` command>" [`escalation.py`]
- "<role> has not screened the package", "open escalation <id> must be settled", "artifact <file> is undecided: mark it present or not-applicable", "amendment conflicts with open package <name> (<ours> overlaps <theirs>)" [`state.py`]; several are joined with `; ` into one refusal.
- "masterwork/canon/<file> changed since this package's draft of it was started. Have its owning Role redo the draft on top of the current document, show the human, then run mw canon baseline <name> <file>" [`finish.py`]
- "<path> is a symbolic link: finishing reads and writes only real files and folders; replace it with a real file or folder, then ask to finish again" [`finish.py`]
- "unsafe package name '<name>': use lowercase letters, digits and hyphens, matching <pattern>" [`package.py`]
- Usage errors: `usage: mw package advance [<package>] <state> (with that command's options)` [`cli.py`; `tests/test_cli_names.py`]

The pattern is what is wrong, then what to do, in a single line. It does not hold for every refusal that existed before production state: a few state only the rule ("a note is required", "a decision is required", "a reason is required", "a package name is required"), and most carry no separate "why". The text is written for the model that ran the command; it names commands the person never types. [code: `cli.py`, `screening.py`, `escalation.py`, `state.py`]

**Production refusals.** The refusals added with production state are written to say what is in the way and then what to do, and most name the exact command to run or the exact path to write. Three do not: a work stage cannot fail ("Redo the work and pass it when it is right."), a task's dependency is not done ("Finish <d> first."), and `--reopen` on a task stage (it says the stage goes back by itself, and does not say to remove the flag). The first two say what to do in words; the third does not. No test asserts that every production refusal names a command or a path: each refusal's wording is pinned by its own test instead. [code: `production.py`, `plan.py`, `state.py`, `finish.py`; `tests/test_production.py`, `tests/test_plan.py`] They cover:

- *where the package is*: not in production, not approved, already in production, an open escalation, no plan, the spec changed since approval, the plan changed, removed or added since approval (three separate refusals, each saying how to put it right), a production plan that was never run (at finish);
- *the plan*: one refusal that lists every problem, one per line, each naming a task by id or position, for example a dependency that is not listed earlier, a duplicate or reserved id, an unknown format, an unknown key. This is the one multi-line refusal; it still starts `refused: ` and exits 2;
- *which stage*: no such task or stage (a word not shaped like an id is not printed), not the current stage, a stage command after production is complete (pointing to `mw package finish`), a stage that waits for a person's answer passed with `pass` or failed with `fail`, an answer given to a stage that does not wait for one, a task whose dependency is not done;
- *a stage's file*: missing, a symbolic link or outside the project, not a regular file, over 256 KiB, not UTF-8, no readable header, naming another task, stage or step, no body, a header field of the wrong type (the field is named: step must be a whole number, task, stage and outcome text), an outcome that does not match the command, a recorded file that changed, went missing or became a link after it was accepted (checked before the final approval and at finish, naming the file);
- *reopening and answers*: a failed final review or rejected final approval without `--reopen`, `--reopen` on a task stage, given with an approval, or naming an unknown task (the word is never printed), an answer without a note, a note longer than 500 characters (refused, never cut, and the refusal states the limit without repeating the note), an answer other than approve or reject.

A shipped format file that is not valid, a plan that cannot be read (reported by path and line number only, never with the parser's wording), a production record that `mw` did not write ("package.md: the production record is not in the form mw writes (package <name>)"), and a package written by a newer Masterwork are exit 1, not refusals. [code: `plan.py`, `production.py`; `tests/test_plan.py` `test_a_header_that_cannot_be_parsed_is_an_error_naming_only_the_line`, `tests/test_production.py` `test_a_record_that_mw_did_not_write_is_an_error`] The format files reserve the stage ids `waiting` and `done`, because the record uses those words. [code: `plan.py` `RESERVED_STAGES`]

Production output and refusals never repeat text read from a stage's file, the plan, a note or a `--reopen` word: a refusal names the path or the position and says what is wrong with it, because that text can be written by anyone and the output is read by a model. Only identifiers `mw` has validated, numbers, outcomes and paths `mw` built are printed, and every path is relative to the project root. No refusal prints a file's body or a header value longer than an id. [code: `production.py`, `plan.py`; `tests/test_production.py` `test_text_from_files_never_reaches_any_output`, which plants text in a stage file, a plan key and a header and checks it never reaches an output, the log or `package.md`.]

**Partial failure.** A failed finish restores the files it touched. If a file cannot be restored the message names it: "finishing failed (<cause>), and these files could not be put back: <paths>". The Facilitator is told to name every such file to the human. [code: `finish.py`; instruction: guide, Building and finishing]

**What the person is told.** The Facilitator is told to explain a refusal "in your own plain words" and give the one thing that would clear it, and when a Role could not reach something, to say so and mark the finding unchecked. [instruction: guide, Running mw and Dispatching a Role; `tests/test_skills.py` `test_guide_gets_what_a_role_could_not_reach`] Nothing measures it.

**Failure of the notice.** A failed session-start hook is silent by design: nothing is reported and the session continues. A schema problem is reported through the notice only once `masterwork/config.yaml` exists. [code: `hooks.py`]

**Failures the experience does not cover.** A spec edited after approval is caught only when finishing is attempted. `package.md` edited by hand is not caught, including its production record. Both are listed in README, Known limits, apart from the production record, which follows the same rule. [code: `state.py`; instruction: `plugin/README.md`]
