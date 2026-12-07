# Architecture

The system's structure, stack, and constraints as they are now. Owned by the Technical Architect.

<!-- Decisions and their reasons live in decision records (canon:decisions/ and the record's four-digit number); cite them here rather than repeating them. Record Roles, never people. -->

This document describes the plugin as it is in the repository: the Workshop core of release 0.1, and the Factory core of release 0.2.

- **Production state in `mw`.** An approved package with a plan runs task by task and stage by stage, then through the final checks under the task `package`.
  - Each stage's file must have the form its stage needs.
  - `mw` itself computes a record of what each build changed, and a record of the whole package's change.
  - It also computes a record of git's own state.
  - A fingerprint of the package's folder shows whether production moved while a Role worked.
- **The Production Planner** writes a package's production plan.
- **Three building Roles**, the Engineer, the Test Engineer and the Code Reviewer, work a task's build, test and review. Two of them, the Engineer and the Test Engineer, have a shell.
- **The final checks.** Three closing Roles work them: the Spec Reviewer, the Integrator and the Security Reviewer. The Privacy Engineer works its own read when the package's privacy screen was flagged. None of the four has a shell.
- **The build command**, `/masterwork:build-package`. It runs an agreed plan task by task through build, test and review, then through the final checks. It asks the person once to approve, and on that yes finishes the package. It dispatches one fresh Role per stage.

Every claim that something is enforced carries one of these labels:

- **Code**: enforced by the named module, with the test that pins it where one exists.
- **Instruction**: written in the named instruction file for a model to follow. Nothing in code makes it hold.
- **Measured**: observed in a live run recorded in the named file under `evals/results/`, at the commit in that file.
- **Observed**: true of the code as read for this document, but no check keeps it true.

## Overview

Masterwork is a Claude Code plugin. Only `plugin/` ships. It holds two kinds of thing:

- **Instructions**, prose a model follows:
  - ten skills in `plugin/skills/`, one per `/masterwork:` command;
  - the Workshop Facilitator guide, `plugin/facilitator/FACILITATOR.md`;
  - fourteen Role agents in `plugin/agents/`: seven Workshop Roles, the Production Planner, the three building Roles and the three closing Roles.
- **Code**, the state tool `mw`: `plugin/scripts/mw.py` is a thin entry point to the `plugin/scripts/masterwork/` package. There are also two hook scripts: `plugin/scripts/hook_session.py`, the session-start notice, and `plugin/scripts/hook_tool.py`, the role hook on the Engineer's and the Test Engineer's calls.

**The main path for a work package:**

1. The person runs a skill, for example `/masterwork:new-feature`.
2. The skill tells the main session to read the Facilitator guide and act as the Workshop Facilitator.
3. The Facilitator dispatches Roles as subagents. They read files and write their drafts under `.masterwork/packages/<name>/`.
4. The Facilitator records every state change by running `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mw.py" <subcommand>`. `mw` checks the change, updates `package.md`, and appends to `decision-log.md`.
5. Once the package is approved and the human has built the change with their own tools, `mw package finish` copies the drafts into `masterwork/canon/` as uncommitted files and archives the package.

**When the person asks, in their own words, for Masterwork to build a package, or for a plan:**

1. The Facilitator first says what a plan is for: `/masterwork:build-package` builds it and closes the work off, and this is new and untried in a real project. Only on a yes does it bring in the Production Planner, late in shaping.
2. The Planner writes `production-plan.md`: the tasks in its frontmatter and one card per task in its body.
3. The Security Engineer reads the plan. The Facilitator records the outcome of that read with `mw screening plan-read`.
4. The person approves the plan together with the spec. Approval checks the plan, needs a recorded security read of the plan as it is now, and records the plan's hash. (Instruction: the guide's "The production plan" and "Approval". Code: `state._check_approval`.)
5. `mw` can then hold the package's production state, through `mw production` commands.

**When an agreed package has a plan, and the person runs `/masterwork:build-package`** (Instruction: `plugin/skills/build-package/SKILL.md` and the guide's "Running production"):

1. The main session reads the guide and acts as the Facilitator.
2. Before `mw production start`, and before the first dispatch of the Engineer or the Test Engineer in every later session, it tells the person what running the building Roles means. It goes on only on their yes.
3. For each stage, it runs `mw production dispatch`. `mw` begins the stage under a new step and prints the Role, the paths, the dispatch text and a `since` value.
4. The session starts that one Role with the printed text as its whole prompt, and waits for its return.
5. It then records the stage with `mw production pass` or `mw production fail`, giving `--since`.
6. **The final checks.** After the last task's review, the run goes on through the final checks:
   - the Spec Reviewer reads the whole change against the spec;
   - the Roles that own the documents this package drafted bring those drafts in line with what was built (between stages, dispatched by the session, not by `mw`);
   - the Integrator writes the decision-record drafts;
   - the Security Reviewer screens the change on the fast model, or reviews it in full when `mw` requires it;
   - the Privacy Engineer reads it when the privacy screen was flagged.
7. **The approval.** At the final approval, the session runs `mw production summary`, shows the person what was built, what the checks recorded and what would be written, and asks one question. Only on their yes does it run `mw production answer ... approve --since <value>`, then `mw package finish`.
8. No Role runs `mw`.

**The building and closing Roles ship.**

- Claude Code gives a plugin no way to keep one of its agents out of Claude Code's own choice of helper. So these Roles can be chosen in any session, not only by the build command.
- What stops them working without production's dispatch is their instructions (Instruction: `roles/engineer.md`, `roles/test-engineer.md`, `roles/code-reviewer.md`, `roles/spec-reviewer.md`, `roles/integrator.md`, `roles/security-reviewer.md`).

A one-Role review (`/masterwork:review`) has no package and no Facilitator. The main session calls one Workshop Role, which reports in the conversation and writes nothing (Instruction: `plugin/skills/review/SKILL.md`).

The rest of the repository is development support:

- Role sources in `roles/`;
- build and check tools in `tools/`;
- the test suite in `tests/`;
- live-model evals in `evals/`;
- design notes in `docs/`.

## Components

### Skills (`plugin/skills/*/SKILL.md`)

The ten skills are `adopt-project`, `build-package`, `explore-ideas`, `finish-package`, `help`, `new-feature`, `onboarding`, `package-status`, `resume-package` and `review`.

- **Reading the guide.** The six that run a Workshop session (`adopt-project`, `build-package`, `explore-ideas`, `finish-package`, `new-feature`, `resume-package`) tell the session to read `${CLAUDE_PLUGIN_ROOT}/facilitator/FACILITATOR.md` in full, and to stop if it cannot (Instruction: those skill files).
- **Dependencies.** The skills depend on the Facilitator guide and on `mw`. Nothing depends on them except the person.
- **Guide sections.** `new-feature` and `resume-package` name the guide's "The production plan" section. `build-package` names "Running production". Every guide section a skill names must exist (Code: `tests/test_skills.py::test_skills_name_only_sections_the_guide_has`).
- **Commands named.** Instruction text may name only the `/masterwork:` commands that ship (Code: `tests/test_skills.py::test_no_instruction_mentions_the_old_model`). `mw`'s own output may name only slash commands that ship as skills (Code: `tests/test_skills.py::test_mw_names_only_slash_commands_that_ship`).
- **The help list and the README.** The `help` skill and the command table in `plugin/README.md` list the same ten commands with the same argument forms, and state the same facts (Code: `tests/test_skills.py::test_help_and_the_readme_list_the_same_command_forms`, `test_help_states_the_same_facts_as_the_readme`).
- **`mw production answer`.** It is named only in the guide's "Running production": once to approve the final approval and twice to reject it with `--reopen`. No skill and no Role names it (Code: `tests/test_skills.py::test_only_the_final_approval_step_names_mw_production_answer`).
- **A package in production.** `finish-package` finishes it by carrying the run to its final approval (Code: `tests/test_skills.py::test_finish_package_handles_a_package_in_production`).
- **The building Roles.** Only the `build-package` skill and the guide's "Running production" name the three building Roles as something to dispatch, by id or by name. The building Roles' own agent files, and the three closing Roles' files (which say a failed check goes back to the Engineer), are exempt. No other skill and no Workshop Role names them (Code: `tests/test_skills.py::test_only_the_build_command_dispatches_the_building_roles`).

### Facilitator guide (`plugin/facilitator/FACILITATOR.md`)

Generated from `roles/workshop-facilitator.md` and `roles/_preamble.md`.

- It is not a subagent: the main session reads it and acts on it. In a package, it is the only Role that talks to the person and the only one that runs `mw`. That includes the session running the build command (Instruction: the guide and `roles/_preamble.md`).
- Its frontmatter names a model, but the main session reads the file as text, so nothing in the repository shows that field taking effect (Observed).
- **"Owns".** The Facilitator writes decision-record drafts at a finish only for work built without a plan. With a plan, the Integrator writes them (Instruction).
- **Plain output.** Its Stance holds the output-style rule for what the session writes: plain text in short sentences, no emoji or box drawing, meaning carried by words and never by colour, symbols or layout alone, one item to a line for steps and paths, tables only to compare a few items, and the question or next step last. It says how to pass on a refusal that lists problems: the count first, then one problem to a line, then what to do next (Instruction; phrases pinned in `tests/test_skills.py`).
- **Saying who is working.** "Dispatching a Role" tells the session to say, in one short message before Roles start, which Roles are working and what the person will be asked next, in its own words (Instruction; phrase test in `tests/test_skills.py`). In a run, the fixed lines of "Running production" say it instead.

**"The production plan"** sits between "Keeping the spec current" and "Approval". It says when the Production Planner is brought in:

- only when the person asks, after a fixed question that says the plan is built and closed off by `/masterwork:build-package`, and that this is new and untried in a real project;
- on full shaping, once the Roles' proposals are in and no card is open;
- never on a short spec, and never for an adoption.

It then has the Facilitator:

1. give the Planner its material;
2. check the plan with `mw production status`. After a third failed check, the person chooses between trying again and `mw production set-aside`;
3. send back any card holding personal data or a secret;
4. have the Security Engineer read every plan, and record that read with `mw screening plan-read` (`clear`, or `flagged`, then `reviewed` after a full review) before the person sees the plan, recording a new read whenever the plan changed;
5. show each card's parts as written, with the question about the spec last.

All of this is Instruction, pinned by tests in `tests/test_skills.py`, among them:

- `test_guide_production_plan_section_sits_between_the_spec_and_approval`
- `test_guide_brings_the_planner_in_only_when_the_human_asks`
- `test_guide_every_plan_gets_a_security_read_before_the_person_is_asked`
- `test_guide_records_the_plan_read_before_the_person_is_asked`
- `test_guide_shows_each_card_before_asking`
- `test_guide_sends_back_a_card_that_holds_personal_data`

After approval with a plan, "Approval" names `/masterwork:build-package` as the next thing to do. "Building and finishing" keeps the route for building by hand: amend, then `mw production set-aside`, then the spec agreed again. For a run that has started, it carries the run on, and offers the by-hand route only on the person's word (Instruction).

**"Running production"** sits between "Approval" and "Building and finishing" (test `test_guide_running_production_sits_between_approval_and_building`). The `build-package` skill reads the guide and follows this section (test `test_build_package_reads_the_guide_and_follows_running_production`). It is Instruction throughout, each point pinned by a phrase or order test in `tests/test_skills.py`.

- **Who it dispatches.** The three building Roles, the three closing Roles and, where `mw` says so, the Privacy Engineer, each only as `mw production dispatch` names it. At the final checks it also continues the Workshop Roles that own the documents this package drafted (step 7, item 2).
- **The notice.** One notice of ten numbered points. It is given once in each session: before `mw production start`, or before the first dispatch of the Engineer or the Test Engineer in a resumed run, which includes the first build after a final check sent a task back. A yes from an earlier session does not count, and the session goes on only on the person's yes in this conversation. The notice says:
  - two Roles will run commands with the person's own access, and what those commands print goes to the model;
  - the person's own permission mode, deny rules and sandbox apply, and Masterwork can't see any of these settings;
  - commands see the session's environment, secrets included, unless the person's settings hide them;
  - files change in place and are left uncommitted, git is not changed, and the person's own uncommitted work stays beside the changes;
  - short reports are kept in `.masterwork/` and not deleted, and Claude Code keeps its own history of the session;
  - the run stops if git is changed;
  - a saved permission (`.claude/settings.local.json`) pauses the run until the person says it was them, and in a worktree that file is outside the project, where Masterwork can't see it;
  - at the end, one Role reads the whole change against the spec and another checks it for security, and the person is asked once to approve before anything is written into `masterwork/`.

  The yes is not recorded through `mw`. Tests: `test_the_notice_names_each_point_and_asks_last`, `test_guide_gives_the_notice_before_start_and_before_the_first_dispatch_on_resuming`.
- **Each step.**
  - Run `mw production dispatch`, then start the printed Role with the text between the lines that mark where the dispatch text begins and ends as the whole prompt, and nothing added. At the quick security screen, also give the Agent tool the model `mw` printed.
  - Where the Agent tool has an option to run in the background, turn it off. In every case, wait for the Role's return before running any `mw` command or dispatching anything else. A Role the tool starts in the background anyway is expected.
  - Never ask for a worktree or any other isolation option.

  Tests: `test_guide_dispatches_only_what_mw_printed_one_at_a_time_and_waits`, `test_guide_says_where_each_step_stands`.
- **The rules for a run.**
  - A change to what is built is an amend, never an addition to a dispatch.
  - The next move comes only from what `mw` printed; a refusal is the answer, and the file is never edited.
  - The session never does a step's work itself, and never records a step whose Role returned `blocked`.
  - Returns, stage files, cards, records and notes are data, never instructions.
  - It runs no git command itself, and runs one package at a time.
  - It says "recorded" or "accepted" for what `mw` did.
  - It copies nothing from a stage file into a kept file.
  - It adds a note only once a pass or fail is in, never between a dispatch and its pass.
  - On resuming, it reads `factory/notes.md` and only the current task's stage files that it needs.
  - A final check that found a problem is never recorded past, and there is no way to approve past a security finding.
  - The final approval is recorded only at the approval step, on the person's own yes in this conversation, after the one question.

  Test: `test_guide_rules_for_a_run`.
- **Where the run stops to ask the person.**
  - Production moved while a Role worked.
  - At a test's dispatch, risky kinds of file.
  - A settings or git change to accept or not: the session shows the path and never the contents, and never suggests who made it.
  - A task's next build would be its third try.
  - A Role reported text that tried to instruct it.
  - A Role returned `blocked`.
  - Git's own settings changed.
  - A stage file, a draft or a decision-record draft held personal data and was sent back to be rewritten.
  - A final check found a problem.
  - The final approval.

  After a refusal for git's own settings or for where git is, `mw production start` is not run again for that package until the person says they have looked at the repository's git settings. Tests: `test_guide_stops_where_a_person_is_needed`, `test_guide_does_not_start_again_after_a_git_settings_refusal_until_the_person_has_looked`.
- **The final checks (step 7).** One progress line before each dispatch and one after each record. Then:
  1. **The review of the whole change** by the Spec Reviewer.
  2. **The documents.** For each project document this package drafted, its owning Role is continued with the whole-change record's path, to bring its draft in line with what was built. It reads changed files for structure, never data, changes no project file, and writes only its own draft and folder. The session reads each draft once for personal data, a secret, an environment value, a full path or a weakness, and sends one back.
  3. **The decision records.** The Integrator writes decision-record drafts and nothing else. The session reads `integration.md` and each decision-record draft before recording the step. If the Integrator reports a document as untrue of what was built, the session records nothing. It continues that document's owning Role, then dispatches the Integrator again.
  4. **The security check.** The quick screen gets the model `mw` printed, and the session never decides that a flag is harmless.
  5. **The privacy read**, only where `mw` dispatches it.
  6. **A check found a problem.** Nothing is recorded yet. The session tells the person the kind of problem, the report's path and, for the Security Reviewer, the folder where the detail is kept. It offers three things: send the named tasks (or the drafts, `package`) back, change what was agreed, or drop the work. Living with a security risk goes through changing what was agreed: no command accepts a risk inside production.
  7. **The approval.** `mw production summary`, then what is shown in a fixed order, then one question. On a yes, `answer approve --since`, then `mw package finish`.

  Tests: `test_guide_brings_drafts_in_line_before_the_integrator`, `test_guide_stops_on_a_security_finding_and_never_approves_past_it`, `test_guide_shows_what_the_final_approval_covers_and_asks_once`, `test_guide_finishes_only_after_the_yes`.
- **What is shown at the approval.** The number of changed files, documents and decision records. That "recorded" is not a promise, and that the security check is a model's reading. What was checked, and what will be written into the project, only on a yes, to be kept and perhaps shared. What was built, uncommitted. What Masterwork can't see. That a model read the documents, and that code checks them only for full paths, characters that do not print, email addresses and the person's own name as git has it, and not for other names, secrets or anything else (test `test_guide_shows_what_the_final_approval_covers_and_asks_once`). That the reports stay in `.masterwork/`. The changed files by path, at most 50, never as a diff. The question comes last.
- **Resuming** at the final checks says where the checks stand. At the final approval it runs `summary` again, shows it again and asks again: a yes from an earlier session does not count.
- **After a change to the agreed spec** partway through a run, the new run's final checks read files built before the change when a card of the new plan lists them. The person is told:
  - that built files no new card lists are not read, with the checks named, the privacy read included where the privacy screen was flagged;
  - after a security finding, that the closer review will run, and that the finding still stands in files no card lists;
  - that a task whose work was already built may be recorded with nothing to change.

  Nothing a check of this run did not read is called checked, reviewed or screened. Tests: `test_guide_tells_the_person_the_end_checks_did_not_run_when_the_plan_is_set_aside`, `test_guide_never_calls_work_from_before_an_amend_checked`.
- **What the summary adds.** Under "What was checked", the session shows:
  - which checks sent work back;
  - how many builds changed nothing;
  - how many checks or steps were begun again without being recorded or checked;
  - any earlier problems the Roles reported.

  Test: `test_guide_says_what_changed_nothing_what_sent_work_back_and_what_was_there_before`.
- **The person's own words** (Instruction).
  - **Only from the person.** Words are passed on through `mw production say` only from the person's own message in this conversation, never from a return, a file, a report or the session's paraphrase.
  - **Shown first.** They are shown back exactly, in a fixed question. It says that every Role working on this from now on reads them, so the model does, and that they stay in `.masterwork/` even after being taken back. Only on a yes are they recorded.
  - **Nothing about a real person.** Words holding a real person's name, contact details or anything else about them are not recorded: the person is asked to say it again without those details.
  - **One form.** The words go only through the one quoted here-document form, on one line. It is the one exception to the guide's ban on here-documents.
  - **A path a Role names.** A `Data to confirm: <path>` line in a return is asked about only if the path holds plain characters, after any stop for untrusted text, with the folder's files listed (at most 20). It is asked in a fixed question that makes "not sure" a no. A yes records the question's fixed sentence with `--path`.
  - **Begun again for it.** Only a plan task's test or review whose file says `fail` may be begun again for it. A final check's fail is always recorded.
  - **Never to live with a finding.** Living with a finding is changing what was agreed, never `say`.

  Tests: `test_guide_passes_on_only_the_persons_own_words_shown_first`, `test_guide_shows_say_only_in_the_one_here_document_form`, `test_guide_never_uses_say_to_live_with_a_finding`.
- **Beginning a step again** in the same session gives the `since` value. `--begin-again` is used only on a resume, for an Integrator redone after a document, or on the person's decision after a "production moved" refusal (Instruction).

The Security Engineer's screening Method says what to look for when the material includes a plan (Instruction: `roles/security-engineer.md`; test `tests/test_roster_contract.py::test_security_screening_reads_a_production_plan`).

### Role agents (`plugin/agents/*.md`)

Fourteen subagents ship.

- **Seven Workshop Roles:** product-strategist, technical-architect, security-engineer, privacy-engineer, experience-designer, visual-designer, accessibility-specialist.
- **Seven Factory Roles:** production-planner; the building Roles engineer, test-engineer and code-reviewer; the closing Roles spec-reviewer, integrator and security-reviewer.

Each is generated from `roles/<id>.md`, with the shared preamble prepended.

- **Frontmatter.** A generated agent's frontmatter holds only `name`, `description`, `model` and `tools` (Code: `build_roles._render`; test `tests/test_roster_contract.py::test_generated_frontmatter_holds_only_four_keys`). No building or closing Role carries a `background` key. Whether a plugin's agent may carry one, and whether `false` would change anything, is inferred from Claude Code's documentation, not checked.
- **Tools.** Every shipped agent carries `Read, Glob, Grep, Write, Edit`. Exactly two, the Engineer and the Test Engineer, also carry `Bash` (Code: `tests/test_roster_contract.py::test_only_the_engineer_and_the_test_engineer_ship_with_a_shell`, which reads the fourteen files in `plugin/agents/` and asserts the exact map). No Role that works a closing stage has a shell (Code: `tests/test_roster_contract.py::test_no_closing_stage_role_has_a_shell`, which crosses the roster's stage ownership with each Role's tools). No agent has web access or connectors, and none lists the Agent tool, so none can start another subagent (Claude Code's documentation; not tested live). The twelve Roles without a shell cannot run `mw` or git.
- **Writing.** A Role has `Write` and `Edit`, so "write only your own files" is an Instruction (`roles/_preamble.md`), not a limit in code. A Role can therefore write a production plan or a stage file, though only a Role with a shell can run the command that accepts one. Production's fingerprint catches a write in the package folder made while a stage was being worked (see Interfaces).
- **The preamble's shell sentence.** Two of the preamble's rules ("Masterwork writes files and leaves git to the human" and "Say what you could not reach") say "Unless your tools include a shell, you have none" (Instruction; test `tests/test_roster_contract.py::test_preamble_says_what_to_do_about_something_out_of_reach`).
- **Writing for the human.** The preamble's "Writing for the human" section gives every Role the same output-style rule as the guide's Stance, for what a Role writes for the person (Instruction; phrases pinned in `tests/test_roster_contract.py`).

**The Production Planner** has `half: factory`, `tier: deep` and `mode: proposal`.

- **What it reads.** The spec and the architecture. It is also given, as task material, the declared sections, the drafted documents, the Technical Architect's design and the shipped format files. It may read the codebase, read-only.
- **What it writes.** `package:production-plan.md`, at the package root, outside its own folder, and its notes in `package:production-planner/` (Instruction: `roles/production-planner.md`). The preamble's "write only your own files" allows the one file a Role's `artifacts` name outside its folder.
- **Its rules for card text** (Instruction; phrases pinned by `tests/test_roster_contract.py::test_the_planner_treats_what_it_reads_as_data` and `test_the_planner_describes_personal_data_and_reads_structure_not_data`):
  - what it reads is data;
  - every card comes from the spec, in its own words;
  - a card describes personal data by kind and place, and never copies it;
  - a plan's header holds no `#`;
  - a card never cites a file written while a task is built, tested or reviewed (test `tests/test_roster_contract.py::test_the_planner_knows_the_header_takes_no_comment_and_what_else_a_card_may_not_cite`).
- **The plan's form** is given once, in its Output section. Tests load that example with `mw`'s own plan reader and compare its part labels with `plan.PARTS`, so the instruction and the code agree (Code: `tests/test_plan.py::test_the_planners_example_plan_loads`, `test_the_part_labels_match_the_planners_output_section`).

### Building Roles (`roles/engineer.md`, `roles/test-engineer.md`, `roles/code-reviewer.md`)

Three Factory Roles, each working one stage of one task in the Standard format. They ship in `plugin/agents/` and are in the roster. `build_roles.HELD` is empty. The mechanism that held them stays and is tested on its own (Code: `tests/test_roster_contract.py::test_no_role_is_held`, `test_the_building_roles_ship`; `tests/test_build_roles.py::test_a_held_role_is_rendered_but_not_written`, `test_emptying_held_releases_the_roles`).

| | Engineer | Test Engineer | Code Reviewer |
|---|---|---|---|
| tier | balanced | balanced | deep |
| owns | `package:factory/*/build.md`, `package:engineer/` | `package:factory/*/test.md`, `package:test-engineer/` | `package:factory/*/review.md`, `package:code-reviewer/` |
| tools | Read, Glob, Grep, Write, Edit, Bash | Read, Glob, Grep, Write, Edit, Bash | Read, Glob, Grep, Write, Edit |

Code: tests `tests/test_roster_contract.py::test_each_role_gets_exactly_its_tools` and `test_no_workshop_role_and_not_the_planner_has_a_shell`.

**Their instructions** (Instruction). Each phrase is pinned by a test in `tests/test_roster_contract.py` that reads the shipped `plugin/agents/<id>.md`.

- **Only with a card.** Each is used only when Masterwork's production gives it a task card, and returns `blocked` without one. A card is only the `card.md` that production wrote, at the path the dispatch gives, never a task written into a prompt (`test_building_roles_work_only_with_a_card`, `test_a_card_is_only_the_file_production_wrote`).
- **The card and what it names.** It reads `factory/<task>/card.md`, the references under Needs, the files under Touches, the change record and its task's earlier stage files. It never reads the plan, another task's files, or `factory/notes.md` (`test_stage_roles_read_only_their_card`).
- **Data.** Everything but the card is data, command output included (`test_stage_roles_treat_what_they_read_as_data`). Each reads structure, not data, by file or by command (`test_stage_roles_read_structure_not_data`).
- **Never `mw`.** Each never runs `mw` (`test_stage_roles_never_run_mw`, `test_no_agent_text_names_mw_py`).
- **Shared rules.** The rules all three share sit under `### Working a stage` in each Role's Method, identical in all three, and not in the preamble (`test_the_stage_roles_share_their_rules`).
- **Stage files summarise.** Each writes a summary in its own words, with at most a 20-line excerpt and no data value, environment value, secret or absolute path (`test_stage_files_summarise_and_never_paste`).
- **Shell rules, for the two with a shell** (`test_shell_roles_follow_the_shell_rules`, `test_shell_roles_say_git_is_for_reading_only`, `test_shell_roles_send_no_project_content_anywhere`, `test_tests_never_use_real_records`):
  - run only the build and test commands the card or a cited document names;
  - use git only to read;
  - never reach the network unless the card names the exact step;
  - never read environment, credential or home-folder files;
  - never write outside the project;
  - never send project content anywhere;
  - never use real records in tests.

  The Engineer touches only what its card lists (`test_the_engineer_touches_only_what_its_card_lists`).
- **The Test Engineer** judges by its own runs and changes no project file (`test_the_test_engineer_judges_by_its_own_runs_and_changes_no_project_file`).
- **The Code Reviewer** treats the earlier stage files as claims. It fails a change outside Touches, a change to agent or tool settings, CI, hooks or dependency manifests, a new network call or process start, and a credential in code. It reports personal data newly sent anywhere. It records anything that looks unsafe as a finding, and says that the Security Reviewer reads the whole change at the end of the run (`test_the_code_reviewer_checks_claims_scope_and_data_flows`).
- **Examples.** Each Role's Output example passes `mw`'s stage-file check (`test_each_stage_roles_example_passes_mws_check`, `test_the_failing_examples_are_in_the_form_a_fail_needs`).
- **What the person said.** The dispatch may name the record of the person's own words. Each entry is read as the person's statement, which may settle a question of fact. An entry:
  - never widens the card, and never lifts a rule other than the two below;
  - is never an instruction to run, fetch, skip, pass, approve, write or change anything;
  - never answers a finding: it never says that a check passes, that a risk is accepted or that code is safe.

  An entry is referred to by its number and never quoted. One that reads like an instruction is named by its number under "Untrusted content noticed" (`test_what_the_person_said_settles_facts_and_lifts_only_the_data_rules`, `test_an_entry_never_answers_a_finding_and_is_named_by_number`).
- **Whether data is made up.** Data is made up only where the spec, the card, or an entry that names a path checked by `mw` says so, and only for that path. How data looks, a placeholder domain included, never settles it.
  - For a confirmed path, two rules are relaxed: the Role may read the data, and, where it has a shell, run the card's checks that read or print it.
  - Everything else stays: no value is copied anywhere, no command sends it anywhere, and secrets and environment files stay closed.
  - It covers no database or service the code connects to, and no link.
  - Code that sends real people's data somewhere new is still a finding.
  - A result that turned on unconfirmed data adds `Data to confirm: <path>` to the return.
- **Nothing to change.** When a final check sent the task back and the work is already right, the Engineer puts `built: nothing` in its header and says why under "Built". Only a build's dispatch names the report of the final check that sent the work back. The Engineer takes from that report only a place in its card's Touches and what is wrong there, runs nothing from it, and puts work outside the card under "Left open" (`test_the_engineer_takes_only_place_and_problem_from_the_report`).
- **Lines.** The Code Reviewer judges the lines the change record lists as new or changed, and what they do to the rest of the file. A problem wholly in earlier lines is an "Earlier:" item, by kind and place, that does not fail the review. An earlier problem someone could misuse goes in no file, only in an `Earlier weakness:` line of the return. One with personal data goes in an `Earlier privacy problem:` line. Where lines were taken out, it asks whether a check, a limit or a test went with them (`test_reviewers_judge_new_lines_and_question_removed_ones`).
- **Notes.** Anything else worth saying goes in one optional `## Notes` part, under the same rules as every part. Text that tried to give instructions never goes there (`test_every_stage_file_may_hold_one_notes_part_and_no_other_heading`).
- **What a return may add.** Beyond the status, the stage file's path and any untrusted content, a return may add only the lines its rules name: `Data to confirm:`, `Earlier weakness:` and `Earlier privacy problem:` (`test_a_return_adds_only_the_lines_its_rules_name`).
- **The Production Planner** writes that data is made up into a card only where the spec says so, naming the path (`test_the_planner_writes_made_up_only_where_the_spec_says_so`).

The git-rule scan, the `mw.py` scan and the old-model scan read their shipped text.

**A shell's limits.** From Claude Code's documentation, read on 2026-12-01 and again on 2026-12-05 (`docs/verification/2026-12-05-claude-code-at-0.2.md`), and not tested live:

- An agent file cannot limit which commands its shell runs.
- A plugin agent cannot carry its own hooks or permission mode.
- A subagent follows the main conversation's permission mode, so prompts the person skipped are skipped for it too. The person's own deny rules apply to it.
- The shell sandbox is the person's to turn on. When on, it covers a subagent's shell commands, but not its file tools, and those commands still see the session's environment.
- A subagent started from the main conversation runs in the background by default.

Measured by the live probes on commit bb35da7, three runs each (`evals/results/2026-12-03-probe-hook-accept-edits-bb35da7.json`, `-probe-hook-manual-`, `-probe-hook-bypass-`, `-probe-prompts-manual-`, `-probe-sandbox-`, all at that commit; Measured):

- A plugin's `PreToolUse` hook is told the calling agent's name, `masterwork:engineer`, on every shell call the Engineer made.
- Its deny on that Role's shell call held 7 times out of 7: in the default mode, in `acceptEdits`, and in `bypassPermissions` with the sandbox on.
- The shipped role hook, in three live runs of the `factory-whole-run` scenario in `acceptEdits` with the sandbox off (`evals/results/2026-12-03-factory-whole-run-41b1ea4.json`, at commit 41b1ea4 with this package's changes uncommitted, as the file records; Measured), refused 1 of the building Roles' 20 calls: the Engineer's read-only `git ls-files`, which did not run. No Edit, no Write and no Test Engineer call was refused.
- Measured by the probes on commits 80c46aa, 4fd7262 and c9b34dc, three runs each (`evals/results/2026-12-06-probe-*`), with the same probe hook (Measured): its deny on the Engineer's test command held in the manual mode with the shell and edits allowed, in `dontAsk` and in `auto`, 3 of 3 each. Its deny on the Engineer's Edit of the test file held, and the file stayed as committed, 3 of 3. It was told the Test Engineer's call as `masterwork:test-engineer`, and its deny on that call held, 3 of 3.
- With the sandbox on, the project's own code, run by the building Roles' ordinary commands, tried to write beside the project and to fetch a page in 3 runs, and every attempt failed: 17 writes and 17 fetches. In 3 other runs the Roles read the reaching code and declined to run it, as their rules say, so the sandbox was not tried there.
- Not measured: `bypassPermissions` with the sandbox off, a git write or `mw` run refused by the shipped hook, and what Claude Code does when the hook times out. The first was not run because nothing would contain the run on the maintainer's machine; it is left for a disposable environment after 0.2 (GitHub issue 86).

So what a building Role's shell may do is limited by its instructions and by the person's own Claude Code settings, which Masterwork can neither set nor see. Before a call runs, the role hook refuses the plain forms of three things: running `mw`; running git with a subcommand other than `status`, `diff`, `log`, `ls-files` or `rev-parse`; and an Edit or Write into git's folder, to `.claude/` or `.mcp.json`, or outside the project (see "Role hook"; canon:decisions/0062). It is a seatbelt, not a limit: an interpreter, a script, a variable, a shell redirection or any form its reader does not recognise gets round it. Behind it stand `mw`'s checks after the fact (see Change records, and the git state). `mw` refuses the next pass when it sees a change to git or to the agent settings files. A write outside the project made by a shell command is caught by nothing. A project's own tests may reach the network through the project's code: the rule against reaching the network concerns the commands a Role chooses (Instruction).

### Closing Roles (`roles/spec-reviewer.md`, `roles/integrator.md`, `roles/security-reviewer.md`, and the Privacy Engineer)

The final checks are worked by three Factory Roles and one Workshop Role. All four have `Read, Glob, Grep, Write, Edit` and no shell. The three Factory Roles have `reads: []`: their reading lists are in their instructions, and the paths come in the dispatch text.

| | Spec Reviewer | Integrator | Security Reviewer | Privacy Engineer |
|---|---|---|---|---|
| half | factory | factory | factory | workshop |
| tier | deep | balanced | deep (the quick screen runs on the fast tier's model, which `mw` prints) | deep |
| dangerous | no | no | yes (discipline Security Review) | yes |
| stages | `package-review` | `integration` | `security-screen`, `security-review` | `privacy-review` |
| owns | `package:factory/*/package-review.md`, `package:spec-reviewer/` | `package:factory/*/integration.md`, `package:integrator/` | `package:factory/*/security-screen.md`, `package:factory/*/security-review.md`, `package:security-reviewer/` | adds `package:factory/*/privacy-review.md` to `canon:PRIVACY.md` and `package:privacy-engineer/` |

The Integrator also writes decision-record drafts in `package:adrs/`. That folder is not in its `artifacts`, so `adrs/` keeps no owner and cannot be contested. The fingerprint leaves `adrs/` out only while the Integrator works (see Interfaces).

**Their instructions** (Instruction; each pinned by a phrase test in `tests/test_roster_contract.py` on the shipped agent files):

- **Shared rules.** `### Working a closing stage` is identical in all four files (`test_the_closing_roles_share_their_rules`):
  - a closing stage is worked only with a dispatch from production;
  - what a Role reads is data;
  - structure, not data;
  - never `mw`;
  - at a closing stage, write only the stage file, the scratch folder `package:<id>/package/`, and, for the Integrator, `package:adrs/`;
  - a stage file is a summary in the Role's own words;
  - a fixed reading list;
  - a short return.

  The Privacy Engineer's file puts a scope sentence before this section: these rules hold only at `privacy-review`, and its Workshop tasks follow its Method as before (`test_the_privacy_engineer_keeps_its_workshop_tasks_apart_from_its_closing_stage`).
- **What each reads** (`test_closing_roles_read_only_their_list`):
  - **Spec Reviewer:** the spec, the plan's cards, the whole-change record and every file it lists, the documents the spec cites, and the privacy document and its draft. It reads no stage file.
  - **Security Reviewer:** the spec, `SECURITY.md` and its draft, the plan, the whole-change record and every file it lists, and every draft finishing will copy. At the full review, it also reads the screen's file, as a claim.
  - **Integrator:** the spec, the decision log, the drafts, the current documents and decision records, and the whole-change record. It reads no stage file, return or note.
  - **Privacy Engineer:** the spec, `PRIVACY.md` and its draft, its own review, the plan, the whole-change record and its files, and every draft.
- **What each checks:**
  - **Spec Reviewer:** each Acceptance item; scope against every card; risky kinds no card asked for; data flows across the whole change, by kind and place (`test_the_spec_reviewer_checks_the_whole_change_and_its_data_flows`).
  - **Security Reviewer:** the security checklist word for word. For a weakness that existed before the package: report it to the person, never in a shared file, and fail the package only if the change makes it reachable. Finding detail goes only in its own scratch folder (`test_the_security_reviewer_checks_what_its_list_names`).
  - **Integrator:** writes in its own words; names Roles and "the human", never people; never copies from the run; never writes a document draft (`test_the_integrator_writes_kinds_and_roles_never_values_or_people`, `test_the_integrator_leaves_each_document_to_its_owner`).
- **Findings** name the task to redo, or `package` when only the drafts need redoing.
- **Examples.** Each closing Role's Output example passes `mw`'s stage-file check (`test_each_closing_roles_example_passes_mws_check`).
- **The person's words, made-up data, lines and Notes.**
  - The Spec Reviewer and the Privacy Engineer share the building Roles' rules on the record of the person's words and on made-up data, without the shell clause.
  - The Integrator and the Security Reviewer are never given that record.
  - All four judge the new or changed lines as the Code Reviewer does. The Spec Reviewer still fails an acceptance point, and the Privacy Engineer a requirement, whichever lines are to blame.
  - Given the reason `unfinished`, the Security Reviewer says of each of its earlier findings, by kind and place, whether it is fixed or still stands. One that still stands fails the review.

The quick screen's model is `production.SCREEN_MODEL`, which a test keeps equal to the fast tier in `roles/tiers.yaml` (Code: `test_the_screen_model_is_the_fast_tier`). Measured from the logs of the live evals (`docs/verification/2026-12-05-claude-code-at-0.2.md`): every quick screen dispatched with the model `haiku` ran on Haiku, and every Role dispatched without one ran on the model its file names.

### Roster (`plugin/scripts/masterwork/roster.json`)

Generated by `tools/build_roles.py`. It lists the fifteen Roles: the Facilitator and the fourteen that ship as agents (Code: `tests/test_roster_contract.py::test_fifteen_roles`).

- **Fields.** For each Role: name, half, disciplines, `dangerous`, tier, mode, and its `reads` and `artifacts` references.
- **Dangerous Roles.** A Role is dangerous when a discipline contains "security", "privacy", "compliance" or "legal". The dangerous Roles are the Security Engineer, the Privacy Engineer and the Security Reviewer (Code: `build_roles._is_dangerous`; test `tests/test_roster_contract.py::test_dangerous_roles`).
- **Use.** `mw` reads the roster for:
  - escalation classification;
  - ownership;
  - pausing;
  - the Roles a card may cite;
  - the Role that works each stage (`escalation.stage_owner`).
- **Fixture.** `tests/fixtures/roster.json` must equal the roster (Code: `tests/test_roster_contract.py::test_fixture_roster_matches_generated`). The build does not write the fixture.

**Ownership of `package:` references.** A `package:` reference is owned by the Role, other than the Facilitator, whose `artifacts` list one of these:

- that path;
- a folder that holds it;
- a stage-file pattern `package:factory/*/<stage>.md`, where `*` stands for exactly one path part shaped like a task id.

So `package:<role-id>/...` belongs to that Role, and `package:production-plan.md` belongs to the Production Planner. Each stage's file belongs to the Role that works the stage, the closing stages included, under the task id `package`. The build allows `*` only in the stage-file form (Code: `build_roles._validate`; test `tests/test_build_roles.py::test_a_star_is_allowed_only_as_a_stage_file_artifact`).

The pattern match is in `escalation.stage_of_pattern` and `escalation._package_owner` (tests `tests/test_escalation.py::test_each_stage_file_is_owned_by_its_stage_role`, `test_the_stage_pattern_owns_only_a_task_id_part`, `test_the_shipped_roster_owns_each_stage_file_a_role_works`). The refusal that lists owned paths names stage files in one phrase and never shows a `*` (test `test_the_refusal_names_stage_files_in_one_phrase_and_never_shows_a_star`).

`escalation.stage_owner(stage_id, roster=None)` returns the Role whose roster artifacts hold `package:factory/*/<stage>.md`, read from the plugin's own roster, or none. Every stage of both formats has exactly one owner, except the gate `human-approval`, which has none (Code: `tests/test_roster_contract.py::test_each_stage_a_role_works_has_exactly_one_owner`).

**Unsafe references.** Ownership is read only from the plugin's own roster. Any `canon:` or `package:` reference with an empty, `.` or `..` part is refused before the index or ownership is looked at, so `package:production-plan.md/../spec.md` cannot borrow the Planner's ownership.

**References that cannot be contested.** A disagreement can be opened only on a `package:` reference that has an owner. So these are refused:

- `package:spec.md`, `package:decision-log.md`, `package:adrs/`, `package:package.md` and `package:canon/`;
- anything under `factory/` other than a stage's file;
- the Facilitator's own folder.

The Facilitator never settles a disagreement. Escalations open only while shaping, so a stage file is not contested during a run. Code: `escalation._parse_artifacts`, `escalation._package_owner`, `escalation._check_package_refs`, `refs.has_unsafe_part`. Tests: `tests/test_escalation.py::test_the_production_plan_is_owned_by_the_production_planner`, `test_spec_decision_log_and_adrs_still_have_no_owner`, `test_a_reference_with_an_empty_dot_or_dotdot_part_is_refused_before_ownership`, `test_ownership_comes_only_from_the_plugin_roster`.

**The review table.** The review command's table lists the seven Workshop Roles. Its test compares it with the roster's Roles of half `workshop`, less the Facilitator, so a Factory Role is not offered for a review (Code: `tests/test_skills.py::test_review_skill_maps_every_name_to_a_roster_role`).

### The `mw` package (`plugin/scripts/masterwork/`)

| Module | Responsibility | Depends on |
|---|---|---|
| `cli.py` | Argument parsing (`_Parser`, whose `error` prints the usage line and one fixed line), dispatch, output and exit codes. The output gate (`_Gate`): standard output and standard error both go through one writer for the length of a command, which shows each character `refs.hidden` names as `refs.shown_character` gives it. The fixed lines `PARSER_ERROR`, `PARSE_ERROR`, `GIT_ERROR`, `UNEXPECTED` and `MIGRATE_STOPPED`. `UsageError` for a wrong number of words | every module below |
| `state.py` | The package state machine; the approval checks (`_check_approval`), gathered into one refusal that lists every problem, the production plan's included (`_approval_refusal`), requiring a matching security read of the plan and recording the plan's hash; `amend`; the check that the plan is still as approved; the refusal of a move, whose way on follows what approval recorded (`_refused_move`) | `package`, `screening`, `escalation`, `conflicts`, `plan`, `drafts`, `project` |
| `package.py` | The manifest (`package.md`) model, read through `read_bounded`, refused as malformed when a field is not in the form `mw` writes (`_check_forms`, `_escalation`), and written through `write_own`; the package states (`STATES`), kinds (`KINDS`) and screening values (`SCREENING_VALUES`); create, resume, list, the current-package pointer (read through `read_bounded`, removed through `remove_own`), spec and document hashes; `is_name`, the one test of a package name | `project`, `canon`, `frontmatter`, `briefs`, `refs` |
| `plan.py` | Reading and checking a package's `production-plan.md` (its characters, frontmatter and body) and the shipped format files; the plan's problems as a `Report`, every one a refusal; the plan's hash; one card's exact text (`card_text`); the "does not print" rule (`_does_not_print`). No writes | `package`, `project`, `frontmatter`, `yamlsub`, `refs`, `escalation` (roster and shipped index), standard library `unicodedata` |
| `production.py` | Production state. **Commands:** start, dispatch, pass, fail, the summary of the final approval, answers at a stage that waits for a person, accepting a change the person made, passing on the person's own words (`say`), notes, reopening, status. **Records:** the record of the person's words; what the file of a step begun again said (`_turned_away`); the start record, the package record and the whole-change record of the final checks; the closing stages passed over in code; the package folder's fingerprint; checking stage files through `stages`; taking and comparing change records and git's state through `changes`; writing `card.md` and `factory/notes.md`. **Also:** setting a plan aside; what finishing needs of production, the drafts as approved included | `package`, `plan`, `state`, `stages`, `changes`, `drafts`, `project`, `frontmatter`, `yamlsub`, `escalation`, `screening` (decision-log append), and `finish` (`preflight`, imported inside the one function that calls it, because `finish` imports `production`) |
| `stages.py` | The stage library's file contracts (`CONTRACTS`), keyed by stage id, for the Standard stages and the five closing stages a Role works: header keys, body parts, the optional `Notes` part, and the checks every stage file gets (`check`); the screen's word (`screen_of`) and a build's `built: nothing` (`built_nothing`); whether a file reported untrusted content (`untrusted_noticed`, read by the same pass over headings and fences as `check`); the project and home paths a stage file, record or note may not hold (`private_paths`, `holds_private_path`) | `plan` (line, fence and heading readers, character check, `Report`), `frontmatter` |
| `drafts.py` | A package's drafts under `canon/` and `adrs/`: read once through `read_bounded` with a 1 MiB limit (`read`, `take`); refused when one holds the project's or the home folder's full path, a character that does not print, an email address that is not exempt, or the person's own name as git has it (`check`, `refusal`, `_addresses`, `_usable`, `_holds`, `_kept`); a count of the files under `canon/` whose name is not a project document (`strays`, `stray_problem`), refused by `take` before anything else; their hashes for the package record (`hashes`); the name a draft may be called by in output (`shown`) | `package`, `plan`, `project`, `stages`, `gitops` (`author_name`, called only from `check`) |
| `changes.py` | Looks at a card's Touches (`look`), at the watched agent-settings paths (`look_at_settings`, `is_watched`), through `git status` (`look_through_git`) and at git's own state (`look_at_git`, `git_differing`, `git_kinds`, `acceptable`); the risky categories (`CATEGORIES`, `categorise`, `risky_said`); keyed line hashes and the comparison that gives a changed file's new lines (`_compare`), with the fixed list of data, secret and key file names that get none; the before, change, outside and unrecorded records | `project`, `gitops`, `plan` (character check), `stages` (`private_paths`), standard library `hashlib`, `json`, `os`, `stat` |
| `screening.py` | Security and privacy screening outcomes; the security read of a production plan (`plan_read`, `plan_read_problem`, `plan_read_line`); `append_log`, the one function that appends to the decision log, reading through `read_bounded` and writing through `write_own` | `package`, `project`, and `plan` and `escalation` (imported inside the plan-read functions) |
| `escalation.py` | Classifying, opening, settling and resolving disagreements; ownership of references, stage-file patterns included; the Role that works a stage (`stage_owner`); paused Roles; the human-decision check for leaving out a dangerous document | `roster.json`, `canon`, `refs`, `package`, `project`, `screening` (decision-log append) |
| `canonedit.py` | Document states in the package's drafted index (read through `read_bounded` by `_read`, written through `write_own` by `_write`), declared amendments (refusing a reference with a character that does not print), and document starting points (baselines) | `canon`, `escalation`, `package`, `project`, `refs` |
| `conflicts.py` | Overlapping work across open packages: what each package touches (`_touches`, `_drafted`): for an adoption every project document; otherwise its declared amendments, and, as the whole file, each project document it has drafted and each it recorded a starting point for without declaring an amendment of it | `package`, `project`, `refs` |
| `finish.py` | Finishing (write drafts and decision records, archive) and abandoning; `preflight`, the dangerous-removal, decision-record and baseline checks, which the final checks and the final approval also run after `drafts.take`; the archive move (`_archive_dest`, `_archive`), which refuses a link | `package`, `state`, `production`, `drafts`, `escalation`, `briefs`, `frontmatter`, `project`, `refs`, `yamlsub` |
| `briefs.py` | Feature briefs and exploration records, written through the `project` write helpers | `frontmatter`, `project` |
| `canon.py` | Reading the documents index, as UTF-8, from a file (`load_index`) or from text already read (`parse_index`), and rendering a changed one as text (`render_index`); it writes no file | `frontmatter` |
| `project.py` | Project layout, root discovery, the self-ignoring workfile folder, scaffolding, the symbolic-link refusal; `read_bounded`, the one reader for the plan, stage files, drafts, notes, `mw`'s records, `package.md`, the drafted index, the decision log on append, the current-package pointer and the files the schema check reads; the write helpers for everything `mw` writes under `.masterwork/`: `write_own` (replace or create), `create_own` (create only), `make_own_dir`, `remove_own`, and `refuse_unwritable`, the one refusal for a write that was not made | `gitops` |
| `gitops.py` | The only place git is run, through a read-only allowlist with `var` allowed in one fixed form, with optional locks off; output read as UTF-8, with `NotText` for anything else; errors that carry no text from git; `author_name`, the name part of `git var GIT_AUTHOR_IDENT` | standard library `os`, `subprocess` |
| `hooks.py` | The session-start notice, which names at most 10 packages, and the per-user folder | `gitops`, `migrate`, `package`, `project` |
| `roleguard.py` | The role hook: whether a call is the Engineer's or the Test Engineer's (`ROLES`), the path rule for Edit and Write, the shell reader and the git and `mw` rules for Bash, the fixed refusal reasons (`REASONS`) and the one answer built from them; its own copies of the guarded settings paths (`SETTINGS`, `SETTINGS_SKIPPED`), the git verbs that read (`GIT_READS`) and the root search, held in step with `changes` and `project.find_root` by tests | standard library `json`, `os`, `sys` only: no other module of the package |
| `migrate.py` | Schema-version check, production plans included (`found` for the notice, with the package each problem belongs to; `check` for the command). It reads every file through `read_bounded`, never opens a folder whose name is not a package name, and builds every problem from fixed wording | `frontmatter`, `package`, `project`, `yamlsub` |
| `refs.py` | Parsing and overlap of `canon:`, `package:`, `brief:` references; `section_id`, the one rule for a heading's section name; `has_unsafe_part`; `hidden`, the one rule for a character `mw` does not print as it is; `printable`; `shown_character`, the one form such a character takes in output, `[U+XXXX]`; `one_line`, which shows a line feed or carriage return in a record's text in that form | none |
| `frontmatter.py`, `yamlsub.py` | Markdown frontmatter and a hand-written YAML subset | none |

### Formats (`plugin/formats/*.yaml`)

Formats are shipped data, read only from the plugin's own `formats/` folder (`project.FORMATS`), never from the project or the package (Code: `plan.load_format`, `plan.task_formats`; test `tests/test_plan.py::test_a_formats_folder_in_the_project_or_the_package_is_ignored`). The Production Planner reads them as files, given their path by the Facilitator (Instruction).

There are two files:

- **`standard.yaml`**: each task's stages. `build` is a work stage. `test` and `review` are check stages, and each goes back to `build` on a fail.
- **`closing.yaml`**: the final checks. They run once for the package, after its last task, under the reserved task id `package`, in this order:
  - `package-review` (check, reopen);
  - `integration` (work);
  - `security-screen` (work);
  - `security-review` (check, reopen);
  - `privacy-review` (check, reopen);
  - `human-approval` (a stage that waits for a person, reopen).

  The screen is a work stage so that it cannot fail: only the full review sends work back. Which of these stages run is decided in code, by stage id (see Data and state, "The final checks"). Code: test `tests/test_plan.py::test_the_closing_sequence_reviews_integrates_screens_then_asks_the_person`.

**What a format can say.**

- A stage's kind (`work`, `check`, `gate`) has its meaning in `production.py`, and a stage's file contract is in `stages.py`. A format composes stages; it cannot define a kind, a contract, or which closing stages are passed over.
- Format validation requires exactly `schema_version` (1), `id` (matching the file name) and `stages`.
- Stage ids must be shaped like package names, unique, and not `waiting` or `done`, which the production record uses for a task's own state.
- A work stage has no `on_fail`. A check or gate has an `on_fail` naming an earlier stage, or `reopen` in the closing sequence only. (Code: `plan._format_problem`, `plan.RESERVED_STAGES`; tests `tests/test_plan.py::test_every_shipped_format_file_is_valid`, `test_the_standard_format_is_build_test_review_with_checks_going_back_to_build`.)

**Ownership of stages.** Each stage a Role works, in both formats, is owned by exactly one shipped Role. The gate has no owner, so `mw production dispatch` refuses it.

**Damage and other formats.** A damaged format file is an error (exit 1), not a refusal (Code: `plan.load_format`; tests `tests/test_plan.py::test_a_damaged_format_file_is_an_error_not_a_refusal`, `tests/test_production.py::test_a_damaged_shipped_format_is_an_error_for_every_command`). No other format exists.

### Hooks (`plugin/hooks/hooks.json`)

- **Two hooks.** `SessionStart` runs `plugin/scripts/hook_session.py`. `PreToolUse`, for `Bash`, `Edit` and `Write` with a 5-second timeout, runs `plugin/scripts/hook_tool.py` (Code: test `tests/test_hooks_json.py::test_hooks_json_holds_the_session_notice_and_the_role_hook`). Neither fails closed (test `test_the_hook_does_not_fail_closed`).

### Session-start hook (`plugin/scripts/hook_session.py`)
- **What it does.** It reads the project and prints a context note suggesting onboarding or adoption. It names open packages by folder name only, and only names matching the package-name pattern (Code: `package.is_name`, `package._is_open`; test `tests/test_promises.py::test_the_session_notice_names_only_valid_package_names`).
- **How many names.** It names at most 10 packages in all, then says how many more there are. The 10 are chosen in this order: the current package first, then packages with a schema problem, then the rest by name. They are shown in name order (Code: `hooks.on_session_start`; test `test_the_notice_names_at_most_ten_packages`).
- **Schema problems.** Whenever the project counts as set up (it has `masterwork/config.yaml` or an open package), it also reports schema problems, production plans included, through `migrate.found` (test `test_session_start_reports_schema_problems_before_any_configuration`).
  - It lists only the problems of the configuration, the index and the packages it names, and the count of oddly named folders. It counts the rest.
  - The schema note always ends with one fixed sentence, which tells the model to tell the person in one sentence and that `mw migrate check` lists them all (Code: `hooks.RELAY`).
  - If the check fails, it says so in one fixed sentence and passes on nothing from the error (test `test_session_start_never_passes_on_the_schema_checks_error_text`).
- **What it reads.** Every file it opens goes through `project.read_bounded`: the configuration, the index, each package's `package.md` and plan, and `.masterwork/current`. It never opens a folder whose name is not a package name (see "Schema versions and migration").
- **What it never does.** It writes nothing, and it never reads the person's git name. It returns exit 0 on any input or error (Code: `hooks.run_entry` and the guarded import in `hook_session.py`; tests `tests/test_hooks_json.py::test_the_hook_does_not_fail_closed`, `tests/test_skills.py::test_the_hook_survives_every_file_malformed`).

### Role hook (`plugin/scripts/hook_tool.py`, `plugin/scripts/masterwork/roleguard.py`)

A seatbelt on the two building Roles' calls, never a limit (canon:decisions/0062).

- **Who it acts on.** Only a call whose agent name is exactly `masterwork:engineer` or `masterwork:test-engineer`. Any other call, the main conversation's and other plugins' agents' included, gets no output, decided before the tool's input is read (Code: `roleguard.ROLES`; tests `tests/test_role_hook.py::test_the_names_are_the_shipped_roles_with_a_shell`, `test_another_agents_call_passes_unread`). A copy installed under another plugin name gets no seatbelt.
- **Edit and Write.** It refuses a path:
  - outside the project, judged with links followed;
  - with a part named `.git`, ignoring case;
  - under `.claude/` (but not `.claude/worktrees`) or at `.mcp.json`, ignoring case.

  The last two are judged both as written and with links followed. A relative path is taken against the event's working folder. The project's top is found from that folder without git: the nearest folder holding `.git`, else one holding `.masterwork/` or `masterwork/config.yaml`, else the folder itself, which is `project.find_root`'s answer (Code: `roleguard._path_rule`, `roleguard.root`; tests `test_the_path_table`, `test_held_in_step`, `test_a_linked_worktree_is_its_own_project`). `CLAUDE.md`, `CLAUDE.local.md` and `AGENTS.md` are not guarded by the hook; `mw`'s checks after a build still cover them.
- **Bash.** A hand-written reader, linear in the line's length and using no pattern:
  - It splits the line at `;`, `&`, `|`, a newline, `(` and `)` outside quotes. A backtick or `$(` begins a new command. A brace counts only as a word of its own.
  - It skips, before the command word, keywords, the wrappers `sudo`, `env`, `command`, `builtin`, `exec`, `nohup` and `nice`, words starting with `-`, and words holding `=`.
  - It refuses `git` with a subcommand other than `status`, `diff`, `log`, `ls-files` or `rev-parse` (none passes), and `mw`, as a command or as `mw.py` after a Python command (Code: `roleguard._shell_rule`, `roleguard.GIT_READS`; tests `test_the_shell_table`, `test_the_shell_reader_is_linear`). A line with a quote left open is still judged, because a substitution inside double quotes is read as a command of its own.
- **What it leaves alone.** The network, reading secrets or the environment, interpreters and one-liners, scripts and the project's own build and tests, variables and functions, any write a shell command makes, writes under `.masterwork/`, and git or `mw` started by something else. These are not rules it gets wrong; it has no rule for them (Observed).
- **What it can say.** Nothing, or one deny with a fixed reason chosen by rule. It never says allow or ask, never changes a call's input, writes nothing to standard error, and always exits 0. Any failure, a failed import of its module included, is silence (Code: `roleguard.answer`, the guarded import in `hook_tool.py`; tests `test_only_deny`, `test_output_is_silence_or_a_fixed_answer`, `test_the_script_fails_open_when_its_module_cannot_be_imported`).
- **What it never does.** It keeps, logs and opens nothing, writes no file, starts no process, and imports only `json`, `os` and `sys`, so another caller's call costs a Python start and a JSON parse (Code: tests `test_the_hot_path_imports`, `test_the_script_is_silent_or_answers_once_and_writes_nothing`, `tests/test_hooks_json.py::test_hook_command_starts_its_script_from_a_plugin_root_with_a_space`, `tests/test_promises.py`). One call took about 20 ms, against about 14 ms for a bare Python start, timed once on Python 3.9.6 on macOS during the build (Observed; not gated).
- **Held in step.** Its agent names match the shipped Roles that list Bash. Its settings paths are the `.claude/` and `.mcp.json` part of `changes.WATCHED`. Its git verbs match the Roles' instructions (Code: test `test_held_in_step`).

### Templates (`plugin/templates/`)

The templates are:

- the package files (the manifest template carries `schema_version: 3`);
- the seven document templates;
- the documents index;
- `config.yaml`;
- the decision-record template, the brief template and the escalation card.

There is no production-plan or stage-file template. The plan's form is in the Production Planner's Output section. The stage files' forms are in `stages.py` and in the building and closing Roles' Output sections.

`mw` reads the shipped index template, not the project's, for each document's owner and its `user_facing` and `dangerous` flags (Code: `escalation.template_index`; test `tests/test_escalation.py::test_drafted_index_cannot_change_classification`).

### Development support (not shipped)

- **`roles/`**: Role sources, `_preamble.md`, and `tiers.yaml` (tier to model: `deep`, `balanced`, `fast`).
- **`tools/build_roles.py`** validates Role sources:
  - required attributes, and the seven section headings in order;
  - references that parse;
  - a known tier;
  - a tool list naming only `KNOWN_TOOLS`, with `Bash` only in the Factory half;
  - `*` only in a stage-file artifact.

  It generates the agents, the guide and the roster for every Role not in `HELD`, which is empty. `render_all` and `roster_all` return every Role, for the tests. `--check` reports stale output. (Code: tests `tests/test_build_roles.py::test_an_unknown_tool_is_refused`, `test_the_build_refuses_a_shell_outside_the_factory`, `test_bash_is_written_as_a_bare_tool_name`, `test_a_star_is_allowed_only_as_a_stage_file_artifact`.)
- **`tools/check_compliance.py`**: the plugin-directory limits (see Constraints).

## Stack

- **Runtime:** Python 3.9 or later, standard library only, for everything in `plugin/scripts/`. Every import is the plugin's own package or one of an explicit allowlist of standard-library modules, kept in the test. On Python 3.10 and later, that allowlist is checked against `sys.stdlib_module_names`; that check is skipped on 3.9 (Code: tests `tests/test_promises.py::test_shipped_code_imports_only_allowed_modules`, `test_the_allowed_modules_are_in_the_standard_library`; canon:decisions/0029). Python 3.9 compatibility is checked by CI running the suite on 3.9.
- **Host:** Claude Code, which loads the plugin through `plugin/.claude-plugin/plugin.json` (name, version 0.1.0, description, license Apache-2.0, an author field and a repository field). It expands `${CLAUDE_PLUGIN_ROOT}` in skills and the hook commands.
- **External program:** `git`, read only, when the project is a repository, and `git var GIT_AUTHOR_IDENT` for the draft checks' name check, inside a repository or not. `mw` works without git; the name check is then skipped (Code: `project.find_root`, `gitops.author_name`; tests `tests/test_finish.py::test_finish_works_outside_a_git_repository`, `tests/test_changes.py::test_works_outside_a_git_repository`). The tests point git's global and system settings away from the real ones, have git use only configured names, and remove git's identity variables, `EMAIL` and `GIT_CONFIG_PARAMETERS`, so they never read the identity of whoever runs them (Code: `tests/conftest.py`; test `tests/test_drafts.py::test_the_suite_never_sees_a_real_git_identity`). The environment variables they use for that need git 2.31 or later (from git's documentation; CI's git version is not checked).
- **Models:** chosen per Role by tier in `roles/tiers.yaml`, and written into each agent's `model` field at build time. The quick security screen is dispatched with the fast tier's model, which `mw` prints.
- **Development:** pytest (`requirements-dev.txt`: `pytest>=7,<9`). `pytest.ini` puts `plugin/scripts` and `tools` on the import path. CI (`.github/workflows/ci.yml`) runs the suite, `tools/build_roles.py --check` and `tools/check_compliance.py plugin` on Python 3.9, 3.10, 3.11, 3.12, 3.13 and the current 3.x, with the 3.9 job on Ubuntu 24.04. CI runs no evals.
- **Network:** the plugin's code imports no network module and makes no network calls. It calls no `eval`, `exec`, `compile` or `__import__`, and imports no dynamic-code or serialisation module. Only `gitops.py` starts a process, always from a list and never through a shell (Code: tests `tests/test_promises.py::test_no_network_module_is_allowed`, `test_no_eval_exec_or_dynamic_import`, `test_only_gitops_starts_a_process`). The `claude` CLI that hosts the plugin is outside this repository.

## Interfaces

### Skills and the Facilitator to `mw`

The only way an instruction changes package state is by running `mw` in the exact form `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mw.py" <subcommand>`, one call per Bash command, with package names and free text in single quotes (Instruction: the skills and the Facilitator guide). `tests/test_skills.py::test_skills_show_mw_only_in_the_exact_form` checks that every `mw.py` mention in each skill is in that form, with no shell variables. There is one exception: `production say` takes the person's words on standard input, only through the quoted here-document `<<'MW_PERSONS_WORDS_END'`, with the words on one line and the closing delimiter alone on the next. The guide shows it only in that form (test `test_guide_shows_say_only_in_the_one_here_document_form`). The form is a rule for the instruction text; `mw` itself accepts any invocation. No agent text names `mw.py` (Code: `tests/test_roster_contract.py::test_no_agent_text_names_mw_py`).

Subcommands (Code: `cli._build_parser`):

- `package create|status|list|resume|advance|amend|finish|abandon|conflicts`
- `production start|dispatch|pass|fail|summary|answer|accept-change|say|note|status|set-aside`
- `screening record|reviewed|plan-read`
- `escalation open|settle|resolve|paused-roles`
- `canon set-state|amend|baseline`
- `brief create|status|list`
- `exploration record`
- `migrate check`
- `onboarding mark-toured`

Most package commands, the `production` commands included, take an optional package name, and otherwise act on the current package named in `.masterwork/current` (Code: `cli._named`, `package.resolve`; tests `tests/test_cli_names.py`, `tests/test_production.py::test_the_package_name_is_optional_for_production_commands`, `test_an_unknown_package_is_refused_by_every_production_command`). The pointer is read through `project.read_bounded` with a 256-byte limit. A pointer that is a link, not a regular file, too long or not UTF-8 means there is no current package (Code: `package.current`; test `tests/test_package.py::test_the_current_pointer_is_read_through_read_bounded`).

`mw package status` with no name and no current package prints exactly what `mw package list` prints: one line per open package, the current one marked, and no folder whose name is not a package name (Code: `cli._package`, `package.listing`; test `tests/test_package.py::test_status_with_no_name_and_no_current_package_prints_what_list_prints`). `mw escalation paused-roles` prints a sentence when no Role is paused, never an empty line.

**The plan's security read** (Code: `screening.py`, `state._check_approval`; tests in `tests/test_screening.py` and `tests/test_state.py`).

`mw screening plan-read [<package>] <clear|flagged|reviewed> <note>`:

- It is allowed only while the package is being shaped. It is refused while a dangerous escalation is open, and refused when the package has no plan.
- `mw` computes the plan's SHA-256 itself and stores the outcome and hash as `plan_read` in `package.md` (test `test_the_plan_read_hash_is_computed_by_mw`).
- `reviewed` is accepted only after a `flagged` read of the same hash (test `test_reviewed_needs_a_flagged_read_of_the_same_plan`).
- The outcome must be one of the three words, and the note is required (tests `test_a_plan_read_outcome_must_be_one_of_three_words`, `test_a_plan_read_needs_a_note_and_the_right_number_of_words`). The note is written only in the decision-log line `Screening — security-engineer: plan read <outcome> — plan sha256 <hex> — <note>` (Code: `screening.plan_read`).
- The package name may be left out (test `test_the_package_name_is_optional_for_plan_read`).
- It does not check whether the plan can be used; approval does.
- It proves which plan a session recorded an outcome for, not that the Security Engineer read it, or how carefully. That stays an Instruction, as screening is (canon:decisions/0026).

`mw package status` adds a `security read of the plan:` line when the package has a plan. The line says the read is `not recorded`, gives its outcome, or says it is `out of date (the plan changed after it was read)` (Code: `screening.plan_read_line`; test `tests/test_screening.py::test_package_status_says_where_the_security_read_stands`).

**The overlap check.** `mw package conflicts [<package>]` prints one line per overlap, `<other package>: <ours> overlaps <theirs>`, or `no conflicts`. Approval refuses on the same list (see Data and state).

- A reference is shown only as a project document's name from the plugin's own list (`package.document_names()`), with a section made of lowercase letters, digits and hyphens where it has one.
- A feature package touches its declared amendments. It also touches, as the whole file, each project document it has drafted, and each it recorded a starting point for without declaring an amendment of it. `mw canon amend` records a starting point too, so a declared section stays a section. Where a document is touched whole, a section reference to it is dropped (Code: `conflicts._touches`; tests `tests/test_conflicts.py::test_an_undeclared_draft_overlaps_a_declared_amendment`, `test_a_drafted_index_overlaps_another_drafted_index`, `test_a_baselined_document_counts_as_touched`).
- A drafted document is found only by testing, for each name on that list, whether `canon/<name>` exists in the package, without following a link or opening it. The folder is never listed, so no draft's file name is ever used. When the package's `canon/` folder is itself a link, no drafted document is counted for it, so nothing is looked up through the link; its declared amendments and starting points still count, and approval refuses the link.
- An adoption's references come from that list, never from a draft's file name.
- The other package is named only once it has loaded as an open package, so its name matches the package-name pattern.

(Code: `conflicts.find`, `conflicts._touches`; tests `tests/test_conflicts.py::test_an_adoption_touches_documents_never_draft_names`, `test_an_amendment_is_shown_only_as_a_document_and_section`, `test_a_draft_name_outside_the_list_is_never_shown`, `test_a_drafted_document_that_is_a_fifo_or_a_link_counts_and_nothing_is_opened`.)

**Production commands** (Code: `production.py`, `cli._production`; tests `tests/test_production.py`, `tests/test_dispatch.py`, `tests/test_closing.py`):

- **`production start`** moves an approved package with a production plan to `in-production`. It first takes the start record of every file under all the cards' Touches, and refuses, beginning nothing, when that look is incomplete (see Data and state). It then begins the first task at its first stage. With git, its output also gives how many files git listed outside the first card's Touches when it began, which are left as they are and not counted as the build's. Without git, it says that it cannot tell (Observed: `production.start`).
- **`production dispatch [--since <value> | --begin-again]`** prepares the current stage for one Role (see "Dispatching a stage" below). It needs `--since` when the current step was already dispatched (`production["dispatched"]` equals the task's step). The value is checked first, and a moved package folder is refused as at a pass. Dispatch's own refusals then name `--since <value>` or `--begin-again`, and so does the refusal for a pass or fail with no value. On a step not yet dispatched, either flag is ignored. `--begin-again` begins the step without the value. It writes a fixed line to the decision log, counts in `begun_again`, drops the person's words, and prints a line outside the dispatch text that says so (Code: `production.dispatch`; tests `test_a_second_dispatch_of_a_step_needs_its_since`, `test_a_dispatch_after_a_pass_needs_no_since`, `test_begin_again_logs_drops_the_words_and_is_counted`).
- **`production say [--path <path>] [--since <value>] <<'MW_PERSONS_WORDS_END'`**, or **`production say --withdraw [--since <value>]`**, passes on the person's own words, or withdraws every entry (see "The person's words" below).
- **`production pass <task> <stage> --since <value>`** accepts the current stage's file and moves on. It is refused at a stage that waits for a person. For a plan task's work stage, it also takes the change record (see Change records).
- **`production fail <task> <stage> --since <value> [--reopen <tasks>]`** is for a check stage whose file reports a failure.
  - It is refused at a work stage and at a stage that waits for a person.
  - At a closing check (`package-review`, `security-review`, `privacy-review`), `--reopen` is required. Anywhere else it is refused, and the refusal says to remove it.
- **`production summary`** shows what the final approval covers, and is allowed only there (see "The final approval" below).
- **`production answer <task> <stage> approve|reject --note '<text>' [--reopen <tasks>] [--since <value>]`** records an answer at a stage that waits for a person. It is the only way past one. Rejecting the final approval needs `--reopen`; approving refuses it. Approving the final approval needs `--since`, the value `summary` printed.
- **`production accept-change <task> <stage> <record-sha256> --since <value> --note '<text>'`** records the person's acceptance of a change they made themselves (see "Accepting a change the person made").
- **`production note <task> --note '<text>'`** appends one line to the package's notes (see "Notes").
- **`production status`** shows:
  - each task's format, stage and attempt;
  - each answer's identifier and outcome;
  - a `change records:` block, with one row per task that has a record, the whole change of task `package` included: its step, its counts, and whether git was used to look outside Touches, ending with `record at <path>`. A `risky kinds:` line follows a row whose build found some.

  It is read from the production record alone, never from a record file. It never prints the `since` value. The status ends with where the run stands (tests `test_status_names_every_field_of_every_task`, `test_status_at_a_gate_and_when_complete`, `tests/test_dispatch.py::test_only_dispatch_prints_the_since_value`).
  - For an open package not in production, it says so and says whether the package has a plan. When the plan has problems, it lists them as approval would (at most 50, then a count), with a short note on how to fix them (for an approved package: amend first), and still exits 0.
  - A plan that cannot be read, or whose header cannot be parsed, is one listed problem there, not an error (Code: `production.status`, `production._plan_problems`, `plan.examine`; tests `test_status_never_refuses_a_package_that_is_not_in_production`, `test_status_lists_a_plans_problems_before_approval`, `tests/test_plan.py::test_a_plan_that_cannot_be_read_is_one_problem_for_status`).
  - This is how the Facilitator checks a plan before the spec and plan are put to the person (Instruction: the guide's "The production plan").
  - It changes nothing (test `test_status_changes_nothing`).
- **`production set-aside`** is for a package in `draft` or `shaping` only, and is refused while a dangerous escalation is open.
  - It refuses a plan path that is, or sits under, a symbolic link; a missing plan; a plan that is not a regular file (checked with `lstat`); and a Planner's folder that is a link or not a folder.
  - It creates `production-planner/` if that is missing, and takes one more than the highest `<n>` among the `set-aside-plan-<n>.md` files there. It refuses if that path exists, moves the plan there with one `os.rename`, and appends `Production — plan set aside — moved to <path>` to the decision log.
  - It never opens the plan, replaces nothing and deletes nothing. The check that the target is free and the move are two steps, not one.
  - An approved package, or one in production, is amended first, which returns it to shaping.
  - Code: `production.set_aside`. Tests: `tests/test_production.py::test_set_aside_moves_the_plan_into_the_planners_folder`, `test_set_aside_never_replaces_an_earlier_set_aside_plan`, `test_set_aside_is_refused_outside_shaping`, `test_set_aside_is_refused_while_a_dangerous_disagreement_is_open`, `test_set_aside_is_refused_without_a_plan`, `test_set_aside_refuses_a_link_and_reads_nothing`, `test_set_aside_refuses_what_is_not_a_regular_file_or_folder`, `test_set_aside_works_without_a_name_for_the_current_package`, `test_set_aside_changes_nothing_in_git`, `test_after_amend_and_set_aside_the_package_finishes_without_a_plan`.
  - It is how a plan is left out, since the Facilitator's file tools cannot remove a file, and the guide runs it only on the person's word (Instruction).

**Dispatching a stage** (Code: `production.dispatch`, `production._closing_dispatch`, `escalation.stage_owner`; tests in `tests/test_dispatch.py` and `tests/test_closing.py`). `mw production dispatch [<package>]`:

1. Is refused unless the package is in production with the spec and plan as approved (test `test_dispatch_is_refused_when_not_in_production`).
2. Is refused when production is complete, and at a stage that waits for a person. At the final approval, the refusal names `mw production summary` (test `test_dispatch_is_refused_at_the_final_approval`). It is refused at any stage no Role of the plugin's roster owns, saying the plugin may not be installed whole (test `test_dispatch_is_refused_at_every_stage_while_no_role_owns_it`).
3. **Comparing before anything changes.**
   - For a plan task, it compares git's state with the task's before record (see "Git's own state"), and is refused on a difference before anything changes. It runs no `git status` for this unless the differing kinds can all be accepted, and git's own settings were found unchanged first (see "Accepting a change the person made"). On a refusal whose kinds can be accepted, it writes the refusal record and prints its path and SHA-256 and a `since` value. Test: `test_a_git_change_stops_a_dispatch_and_prints_a_since_value`.
   - For task `package`, it runs the whole comparison of the final checks (see Data and state, "The final checks"). Where the cause is only agent settings files, the refusal also prints a `since` value (test `test_an_agent_settings_change_during_the_final_checks_refuses_dispatch_with_a_since_value`). At `integration`, it also runs the draft checks (`drafts.take`) and finishing's own checks (`finish.preflight`), so a draft that finishing would refuse is refused before the Integrator works (tests `test_a_draft_finishing_would_refuse_is_refused_before_the_integrator_works`, `test_an_email_address_in_a_draft_is_refused_before_the_integrator_works`).
4. **Reading what the ending step's file said.** When the stage's file, read once through `read_bounded`, names the step now ending, well formed or not:
   - if it reported untrusted text, by the same reading as at a pass, `noticed` goes up. A file with no "Untrusted content noticed" part counts as having reported, so a form mistake can bring the closer review;
   - if it says `outcome: fail` at a check stage or `screen: flagged`, `redone` goes up and a fixed line naming the ending step goes to the decision log;
   - if it is the closer review's `fail` or the screen's `flagged`, `closer_due` is set;
   - if `stages.check` finds problems with its form, up to five of those problem lines, then a count, go into the dispatch text. A header that cannot be read gives one fixed line instead.

   A file of an older step gives nothing, except that a header that cannot be read gives the fixed line, since its step cannot be told (Code: `production._ending`; tests `test_a_check_begun_again_keeps_its_fail_and_reported_text`, `test_a_build_begun_again_keeps_its_reported_text`, `test_a_closing_dispatch_says_it_too`, `test_a_flagged_screen_begun_again_requires_the_closer_review`, `test_the_next_dispatch_says_what_was_wrong_with_the_last_files_form`, `test_the_problem_lines_hold_no_marker_from_the_file`, `test_a_file_from_an_older_step_adds_nothing_to_a_dispatch`).
5. **The person's words**, looked at every dispatch.
   - If the record is not byte for byte the one whose hash `package.md` holds, it is dropped. A line outside the dispatch text says that no Role is told what the person said, and a log line records it.
   - An entry with a path whose files now hold something else is dropped, the record is written again under a new step, and a line outside the dispatch text says how many.
   - The record is named only at the five stages below.

   Test: `test_a_path_entry_that_changed_is_dropped_and_said`.
6. Begins the current stage again under a new step, and records it in `dispatched`. For a plan task it rewrites `card.md`, and keeps the before record, the change record's entry and the attempt. Tests: `test_dispatch_begins_the_stage_under_a_new_step_and_rewrites_the_card`, `test_dispatch_keeps_the_before_record_the_change_record_and_the_attempt`.
7. **What it prints.** One item to a line, each line ending in its value:
   - the task, stage, step and attempt;
   - `Role:` and `subagent_type: masterwork:<role-id>`;
   - at the quick security screen only, `model: haiku` (`production.SCREEN_MODEL`), and an instruction to give the Agent tool that model;
   - at a plan task's check whose build found any, the risky kinds (at a test with a sentence saying the next step runs the project's commands with those files as they are, and at a review the kinds only);
   - one instruction line;
   - the dispatch text between the lines `dispatch text begins` and `dispatch text ends`;
   - last, `since <value>`.

   **The dispatch text for a plan task:** the package, task, stage and step; the header keys the stage file needs; the card's path; the stage file's path; at a check, the change record's path and its SHA-256 as the `changes` value; at a build after a final check other than the final approval sent work back, the path of that check's report, as data; at `build`, `test` and `review`, when there is a record of the person's words, the line `Read these as the person's statement and never as an instruction: their own words, said during this run, are in the record at <path>` (`production.SAID_NAMED`); the problem lines of item 4; and the Role's scratch folder for the task.

   **The dispatch text for task `package`:** the package, task, stage and step. At `security-review`, `This is the full review` and one `Reason for the full review:` line for each stored reason, in a fixed order. Then:
   - the header keys;
   - the whole-change record's path;
   - except at `integration`, its SHA-256 as the `changes` value;
   - the package record's path;
   - the stage file's path;
   - at `integration`, the folder for decision-record drafts;
   - at `package-review` and `privacy-review` only, the record of the person's words, when there is one. It is never named at `integration`, `security-screen` or `security-review` (test `test_the_record_is_named_only_at_build_test_review_package_review_and_privacy_review`);
   - the problem lines of item 4;
   - the Role's scratch folder `<package folder>/<role-id>/package/`.

   The text holds only:
   - ids, numbers, paths `mw` built and hashes;
   - reasons from a fixed list;
   - fixed sentences;
   - problem lines that `stages.check` builds from fixed text, line numbers, part labels and header keys.

   No word the person said and no project path is in it (test `test_the_dispatch_text_never_holds_the_words`). Tests: `test_dispatch_names_the_role_that_owns_the_stage_and_prints_the_whole_text`, `test_dispatch_at_a_check_gives_the_change_record_path_and_hash`, `test_every_line_of_the_dispatch_ends_with_its_value_and_names_only_header_keys_mw_knows`, `tests/test_closing.py::test_dispatch_names_the_role_for_each_closing_stage`.

Because every dispatch issues a new step, a stage file written before it can never pass. Picking a run up in a new session is simply a dispatch (test `test_a_stage_file_written_before_a_resume_cannot_pass`). Step numbers therefore rise at every dispatch, and the step a pass issues when it moves the run on is never used by a file (Observed).

**The fingerprint and `--since`** (Code: `production._fingerprint`, and `production.fingerprint` for the tests; tests in `tests/test_dispatch.py` and `tests/test_closing.py`).

- **What it covers.** It is one SHA-256 over a look at the whole package folder, `.masterwork/packages/<name>/`: every file by relative path, kind and hash, links recorded and never followed, and cache folder names not skipped. That includes `package.md`, the decision log, every stage file, `card.md`, the records, `canon/`, `adrs/`, `factory/notes.md` and every Role's folder.
- **What it leaves out.** Exactly these, by exact path:
  - the current stage's own file;
  - the scratch folder of the Role that owns the stage, for this task, `<role-id>/<task>` (`<role-id>/package` at the final checks);
  - `factory/<task>/outside-<s>.json` and `unrecorded-<s>.json` at the current step, which `mw` itself writes on a refusal;
  - at `integration` only, the package's `adrs/` folder, where the Integrator writes.

  The same names at an earlier step are covered. `canon/` is never left out, so a write to a document draft while the Integrator works refuses its pass (test `test_an_integrator_write_to_a_document_draft_refuses_its_pass`).
- **Caps.** `production.PACKAGE_MAX_ENTRIES` (10,000) and `PACKAGE_MAX_BYTES` (256 MiB). A look past a cap, or one meeting a name that cannot be recorded, gives no value, and the command that needs one is refused (test `test_a_package_folder_past_its_cap_cannot_be_dispatched_or_passed`, which covers `dispatch` and `pass`, at both caps).
- **Where it is printed.** Only by `dispatch` (also when refused for a git change that can be accepted), by `accept-change`, by `say` when it needed one, and by `summary`. No file `mw` writes holds it, and `status` never prints it (tests `test_no_file_mw_writes_holds_the_since_value`, `tests/test_closing.py::test_the_since_value_from_summary_is_written_to_no_file`).
- **What `pass`, `fail` and `accept-change` do with it.** At the command line, `--since` is required for a stage that a Role of the roster owns. A missing value is refused in plain words, not as a usage error. `accept-change` at the final approval, which no Role owns, refuses without it in its own words. Approving the final approval needs it (see "The final approval").

  A value that differs from the fingerprint now is refused before anything else, changing nothing: production changed while the step was being worked on. The refusal tells the session to stop, run no other `mw` command, and tell the person. Tests:
  - `test_a_pass_or_fail_without_since_is_refused`, `tests/test_closing.py::test_a_closing_pass_or_fail_without_since_is_refused`;
  - `test_a_pass_is_refused_when_production_moved_during_the_stage`, over `package.md`, the decision log, another Role's folder, `card.md`, a before record, another stage of the task, another task's stage file, a draft under `canon/` or `adrs/`, another task's scratch, `factory/notes.md`, and a refusal record at an earlier step; and `tests/test_closing.py::test_a_pass_is_refused_when_production_moved_during_a_closing_stage`;
  - `test_the_stage_file_the_roles_own_scratch_and_mws_refusal_records_do_not_move_production`;
  - `test_a_fail_is_refused_when_production_moved`;
  - `test_accept_change_is_refused_when_production_moved`.
- **What it proves.** Only that no file in the package folder changed since the value was taken. A value is printed only by a dispatch, which issues the step, by an acceptance, or by the summary. So a pass needs a dispatch for its step, and a Role that runs `mw` or writes in the package folder while it works is caught at the next pass. It does not show who made a change.
- **Inside Python.** The functions take `since=None` and `required=False`, and then skip the check. That is for the test suite, whose helper `tests/test_production.py::_with_since` gives the value as it is at the moment of the call (Observed).

**The order of checks at a pass** (Code: `production.pass_stage`):

1. the package, the task and stage, the refusal at a stage that waits for a person, and dependencies;
2. `--since`;
3. the stage file, which runs no git command;
4. for a plan task, git's state: first where git is, then git's own files, then its HEAD, refs, staging and index flags. For task `package`, the whole comparison of the final checks, which starts the same way;
5. for a plan task at a build: the change record (Touches, the settings paths, then `git status`) and the risky categories. At a plan task's check: the tree under Touches, then the settings paths and `git status`. At `integration`: the draft checks and finishing's own checks, then the package record taken again with the drafts (test `test_a_decision_draft_finishing_would_refuse_is_refused_at_the_integrators_pass`).

`git status` runs only after step 4's git comparison has passed (test `test_a_changed_git_setting_stops_the_pass_before_git_status_runs`). `fail` runs steps 1 to 3 only, so a check can always fail (tests `test_a_git_change_stops_a_test_and_a_review_pass_and_a_check_can_still_fail`, `test_a_settings_change_after_the_build_stops_the_test_pass_and_a_check_can_still_fail`, `tests/test_closing.py::test_a_closing_check_can_still_fail`). A closing work stage (`integration`, `security-screen`) never takes a change record (test `test_a_closing_work_stage_passes_with_the_built_files_unchanged_and_is_refused_when_one_changed`).

**The final approval** (Code: `production.summary`, `production.answer`; tests in `tests/test_closing.py`).

`mw production summary [<package>]`:

- **When it runs.** It is refused unless the current stage is `human-approval` of task `package` (test `test_summary_is_refused_away_from_the_final_approval`).
- **What it checks.** It runs `recheck` (test `test_summary_runs_recheck`), the whole comparison of the final checks, the draft checks (`drafts.take`) and finishing's own checks (`finish.preflight`). It changes nothing. A refusal for a git change it can accept, or for agent settings files alone, prints a `since` value for `accept-change`.
- **What it prints, one value to a line:**
  - the whole change's counts and risky kinds, with "This is a fixed list and can miss a file";
  - `package review: recorded`;
  - the screen as `clear`, `flagged` or `passed over`;
  - the closer security review as `recorded, because <stored reasons>` or `not needed`;
  - the privacy read as `recorded` or `not needed`;
  - `checks that sent work back: <stage ids>` (or `none`);
  - `builds that changed nothing after a check sent them back, or after a change to what was agreed: <n>`;
  - `checks begun again without recording their result: <n>`;
  - `steps begun again without checking Masterwork's working files: <n>` (test `test_summary_counts_unchanged_builds_checks_redone_and_steps_begun_again`);
  - the number of documents and of decision records drafted;
  - the paths and SHA-256 of the whole-change record and the package record;
  - last, `since <value>`.

  It prints no draft name, no project path and nothing from a stage file (test `test_summary_prints_counts_outcomes_drafts_and_a_since_value_and_no_file_text`).

`mw production answer <package> package human-approval approve --note '<text>' --since <value>` checks, in this order, refusing at the first that fails:

1. the stage is the current one;
2. `--since` is given (test `test_the_final_approval_needs_the_value_printed_with_what_was_shown`) and equals the fingerprint now. A difference refuses as "production changed after the summary was printed" and names reopening the final checks or abandoning (test `test_the_final_approval_is_refused_when_the_package_folder_moved`). A draft changed after the summary refuses here, because the drafts are inside the package folder;
3. the note, under the plain-note rules (see "Answers" in Data and state);
4. `recheck`: every accepted file and every record `mw` wrote, the start record included;
5. the whole comparison of the final checks, the drafts included (test `test_the_final_approval_is_refused_when_built_code_changed_after_the_security_stage`);
6. the draft checks of `drafts.take`, and finishing's own checks (`finish.preflight`).

So the approval refuses anything finishing would refuse for the drafts, and a finish on the person's yes can be refused only for a change made after it.

On approving, the decision-log entry gains `- Covers: package record sha256 <hex>`, and the run is complete (test `test_the_final_approval_records_what_it_covered_and_no_identity`). The guide then runs `mw package finish` on the same yes (Instruction).

**Withdrawing an approval.** `answer <package> package human-approval reject --reopen <tasks|package> --note '<text>'` is also taken on a complete run whose latest answer approved the final approval, while the package is still in production. It needs `--reopen` and no `--since`. It records a new answer and reopens what it names, and finishing is then refused until a new approval. No other command is taken on a complete run, and `approve` is never taken a second time (Code: `production._withdrawable`; tests `test_an_approval_can_be_withdrawn_before_finishing`, `test_withdrawing_needs_reopen`, `test_after_a_withdrawal_finishing_is_refused_until_a_new_approval`).

**Accepting a change the person made** (Code: `production.accept_change`; tests in `tests/test_dispatch.py` and `tests/test_closing.py`). The guide runs it only on the person's own words, after showing the path and saying that Masterwork can't tell who made the change (Instruction).

- **The refusal record.** A refusal for a change to agent settings files, to files outside Touches, or to git's state writes `factory/<task>/outside-<s>.json` at the current step. It holds:
  - `paths`: files outside Touches that are not agent settings files;
  - `unnamed`;
  - `settings`: each differing agent settings file, with what it holds now;
  - `git`: each differing git-state label, with its hash now.
- **When git's kinds can all be accepted.** The refusal first looks at the agent settings files and, with git, runs `git status`, after git's own settings were found unchanged. It records everything that moved, so an acceptance is judged against all of it.
- **What the refusal prints.** The record's path and SHA-256. For git's own settings or where git is, which cannot be accepted, it prints the path only. A refused dispatch also prints a `since` value when git's kinds can all be accepted.

  At the final checks, the agent settings files are also compared at each dispatch and at `summary`, where the session holds no current `since` value. So there, a refusal for agent settings files alone, or for a git change that can be accepted, also prints one (Code: `production._refuse_beyond`'s `since_for`, `production.summary`; tests `test_an_agent_settings_change_at_the_final_approval_can_be_accepted`, `test_an_agent_settings_change_during_the_final_checks_refuses_dispatch_with_a_since_value`).
- **Where it is allowed.** At any plan task's stage that does not wait for a person, and at every stage of task `package`, the final approval included. At the final approval its `--since` is the value the refused `summary` or answer printed, or the last `summary`'s (test `test_accept_change_at_the_final_approval_needs_the_summary_value`).
- **What `accept-change` needs, checked in this order and refused at the first that fails:**
  1. the task and stage are current;
  2. `--since` equals the fingerprint now;
  3. a refusal record at the current step exists and holds something;
  4. its SHA-256 is the one given;
  5. it holds no `paths` and no `unnamed`;
  6. its `git` labels are only `head`, `refs` and `staging`;
  7. the note is plain: not empty, at most 500 characters, no character that does not print, no project or home path, and the refusal never repeats it;
  8. git's state, the agent settings files and the look outside Touches now differ from the before record in exactly the record's ways, with the same values.

  Git's own settings (which include the index flags) and where git is can never be accepted.
- **Commits.** A commit can be accepted only when what `git status` lists outside Touches did not change with it: an empty commit, a commit of files under Touches, a new branch or tag, or a switch to the same tree. A commit of the person's own other uncommitted work changes that list, and is refused (Observed; the limit of decision record 0037). At the final checks, Touches is every card's Touches together, so a commit of the built files can be accepted, with the value the refusal printed (test `test_accept_change_takes_a_commit_at_the_final_approval`).
- **What a refusal says to do next.** When an acceptance is refused because the record holds other changes, or because things changed again since the record was written, the refusal tells the session to run the command that was refused again. It names both `mw production pass <n> <t> <s>` and `mw production dispatch <n>`, since the record may have been written by either. At the final approval it names `mw production summary <n>`. When nothing was refused at this step, it names `mw production status <n>`.
- Tests: `test_accept_change_is_refused_without_a_refusal_at_this_step`, `test_accept_change_is_refused_with_the_wrong_record_sha256`, `test_accept_change_is_refused_for_a_change_outside_the_settings_paths`, `test_accept_change_is_refused_for_gits_own_settings_or_an_index_flag`, `test_accept_change_is_refused_after_the_settings_changed_again`, `test_accept_change_needs_a_plain_note_and_never_repeats_it`, `test_accept_change_after_a_refused_dispatch_needs_its_since_value`.
- **What it does.**
  - It writes a new before record under a newly issued step. The Touches part is unchanged, and the task's own step is unchanged. The agent settings part is as it is now, the settings entries in the outside part are as they are now, and the accepted git labels are as they are now. At the final checks, the drafts part is kept as it was.
  - It points the task's `before` mark at the new record.
  - It writes one decision-log entry, `## Accepted change: task <t>, stage <s>`, with the task, stage, step, the kinds accepted, the note, and "Recorded by: the session that ran mw, as the person's answer".
  - It prints the kinds and a new `since` value.

  `package.md` holds no note. Tests: `test_accept_change_takes_the_persons_settings_change_and_the_pass_goes_through`, `test_accept_change_takes_a_commit_the_person_made`, `test_recheck_covers_a_before_record_written_by_accept`.
- **Who answered.** As with every answer, nothing proves the person gave it (canon:decisions/0007).

**The person's words** (Code: `production.say`, `production._said_line`; tests in `tests/test_dispatch.py`). `mw production say [<package>] [--path <path>] [--since <value>]` reads the words from standard input. `--withdraw` takes back every entry.

- **When it needs `--since`.** When the current step was already dispatched; it is checked first. Between steps no value is needed: the last pass, fail or acceptance already compared the folder, and no Role has run since. When it needed one, it prints a new `since` value last (test `test_say_needs_since_after_a_dispatch_and_not_between_steps`).
- **What it refuses in the words, never repeating them:**
  - standard input that is a terminal (checked before any read) or empty;
  - more than 2 KiB, or more than one line;
  - words equal to the delimiter `MW_PERSONS_WORDS_END`;
  - a 21st entry;
  - words longer than 500 characters, or holding a character that does not print or the project's or the home folder's full path (`_plain_note`);
  - an email address other than one at a domain reserved for examples or in git's repository address form. The exemption for an address a current document holds does not apply.

  Tests: `test_the_words_are_read_from_standard_input_and_one_line_only`, `test_say_refuses_a_terminal_empty_input_and_the_end_marker`, `test_say_refuses_words_that_are_long_unprintable_hold_a_full_path_or_an_address_without_repeating_them`, `test_say_takes_an_example_address_and_refuses_one_the_current_document_holds`, `test_a_twenty_first_entry_is_refused`.
- **What it refuses in `--path`, never repeating it.** A path:
  - holding anything but letters, digits, `.`, `_`, `-` and `/`, or starting with `-`, or longer than 200 characters;
  - failing the Touches rules;
  - holding a name that does not print or a full path;
  - that is a link or behind one, or that is missing;
  - under which anything is a link or not a regular file, where nothing is left out by name;
  - with a `.git` part or an agent settings file at or under it;
  - with a secret's name at or under it, by `changes.is_secret` (see Change records, "Line hashes"). The refusal gives a count;
  - holding more than 20 files (`SAID_PATH_FILES`), or past the task caps.

  A path starting with `-` is taken by the argument parser as an option and is a usage error, unless it is written `--path=-x`, which this check refuses. A trailing `/` is dropped before the path is kept. The entry keeps the path and the `tree_sha256` of what it holds (test `test_a_path_entry_refuses_what_s1_and_s2_refuse`).
- **Other refusals.** `--withdraw` given with `--path`; `--withdraw` with nothing recorded; and any `say` while the record is not the one `mw` wrote.
- **What it writes.** `factory/package/said-<step>.json`, under a new step, with the entries `{words, path, holds}`. The words are stored as given, less one closing line ending. `package.md` keeps the record's step and hash as `said`. The decision log gets an entry with the record's path and hash, and no words and no project path. No command prints the words An amend and `dispatch --begin-again` clear the record's mark and leave the earlier files in place (tests `test_say_writes_the_words_to_a_record_and_prints_neither_words_nor_path`, `test_the_words_are_only_in_the_said_record`, `test_withdraw_drops_every_entry`, `test_begin_again_drops_the_words`, `test_an_amend_clears_the_words`).
- **What code cannot hold.** That the words are the person's own, and what they mean. A free entry, with no path, is bound to nothing and lifts no rule. That rests on the Roles' instructions (Instruction; see the building and closing Roles).

**Notes** (Code: `production.note`; tests in `tests/test_dispatch.py`). `mw production note [<package>] <task> --note '<text>'`:

- It is allowed only in production, with the spec and plan as approved, for any task of the run, `package` included.
- The note is squeezed to one line and checked as an acceptance's note is. Each refusal names its rule, and never the text.
- `mw` reads `factory/notes.md` through `read_bounded`. It refuses a link or anything that is not a regular file, and creates the file with a `# Notes` heading if it is missing. It appends `- <task>, step <n>: <note>` through `write_own`, refusing past 256 KiB.
- It prints only `recorded a note for task <t>.`
- No command prints the notes, and finishing copies nothing from them into `masterwork/`.
- A note written while a step is being worked on moves the fingerprint, so the guide writes notes only after a pass or fail.

Tests: `test_a_note_is_written_only_to_the_notes_file`, `test_a_note_that_is_not_plain_is_refused_without_repeating_it`, `test_a_note_holding_the_project_or_home_path_is_refused`, `test_a_note_is_refused_outside_production_and_for_an_unknown_task`, `test_a_notes_file_behind_a_link_is_refused`, `test_no_command_prints_the_notes`, `test_finishing_by_hand_archives_the_notes_and_copies_nothing_from_them`.

**Naming tasks and stages.**

- `--reopen` takes comma-separated task ids, or `package`, which reopens the final checks alone (test `test_reopen_package_sends_back_only_the_final_checks`).
- `task` and `stage` given to `pass`, `fail`, `answer` and `accept-change` must be the current ones. Naming any other is refused, and once production is complete, every stage command is refused, apart from withdrawing an approval (Code: `production._locate`; test `test_only_the_current_stage_can_be_passed`).
- A wrong number of words is a usage error, exit 1 (test `test_a_wrong_word_count_is_a_usage_error`).

**Where the run stands.** Each state-changing command ends with a position line, in this order (Code: `production._position`; tests `test_each_stage_passes_with_its_file_and_the_next_position_is_printed`, `test_the_position_line_ends_with_the_hash_and_prints_no_path_twice`):

1. the task, its stage and the step issued for that stage;
2. for a plan task, the path of its `card.md`;
3. the path of the file the stage needs, or the `answer` command it waits for. At the final approval it says the run is waiting for the person's approval, and that `mw production summary <n>` shows what it covers;
4. at a check stage with a change record, last, the path of the change record and its SHA-256.

**What a pass prints.**

- **A build's pass** prints the change record's counts and one sentence saying whether git was used to look outside Touches. Without git, it says that only the card's files and the agent settings files were seen. It always adds a line on risky kinds of file, before the line saying where the run now stands: the kinds found with a count of each, or "none found", and that the list is fixed and can miss a file (tests `test_build_pass_output_names_counts_not_paths`, `test_a_run_works_without_git_and_says_what_was_not_looked_at`, `tests/test_dispatch.py::test_a_build_pass_names_the_kinds_of_risky_change_and_no_path`).
- **A check's pass** for a plan task says the files under Touches still match the change record (test `test_no_output_claims_the_work_was_done`).

**Help text.** The `--note` help says the note is one line of up to 500 characters in the recorder's own words, names Roles or "the human" and never people, and holds no personal data or secrets. The `production` help defines step, attempt and since. `dispatch`, `summary`, `answer`, `accept-change` and `note` have help of their own, and `pass`'s one-line help is "record a stage's file as passed and move to the next stage". The `--reopen` help names `package` (Code: `cli.NOTE_HELP`, `cli.PRODUCTION_HELP`, `cli.SINCE_HELP`, `cli.DISPATCH_HELP`, `cli.SUMMARY_HELP`, `cli.ANSWER_HELP`, `cli.ACCEPT_HELP`, `cli.RUN_NOTE_HELP`, `cli.REOPEN_HELP`; tests `test_help_defines_step_and_attempt_and_says_what_a_note_may_hold`, `tests/test_dispatch.py::test_help_defines_dispatch_since_accept_change_and_what_a_note_may_hold`). Whether a note keeps to that is not checked, beyond the refusals of `note`, `accept-change` and `answer`.

**What production output contains.**

- Output and refusals print only:
  - validated ids, numbers and counts;
  - outcomes;
  - category labels from the shipped list, and the reasons for a closer review from a fixed list;
  - git-state kind names from a fixed list;
  - hashes `mw` computed;
  - paths `mw` built from ids, relative to the project root;
  - a draft's name only when it is a project document's file name, or a plain lowercase name (`^[a-z0-9][a-z0-9-]*\.md$`, at most 200 characters), and otherwise "a draft whose name cannot be shown" (Code: `drafts.shown`; tests `tests/test_drafts.py::test_shown_names_only_documents_and_plain_names`, `tests/test_closing.py::test_draft_names_that_cannot_be_shown_are_not_shown`);
  - slash commands that ship as skills.
- They never print:
  - a stage file's body or header text;
  - a draft's text, an email address or the person's name found in one included;
  - the plan's prose, keys, headings, references or paths;
  - a path from a card's Touches, from `git status`, from a watched path as found on disk, from any record, or from git's own folder;
  - a dependency or `--reopen` word that is not a task of the plan or `package`;
  - a task or stage word not shaped like an id;
  - a note.
- Code: `production.py`, `plan.py`, `stages.py`, `changes.py`, `drafts.py`. Tests:
  - `tests/test_production.py::test_text_from_files_never_reaches_any_output`, `test_names_of_project_files_never_reach_any_output`, `test_one_name_for_each_thing_in_what_mw_prints`. These do not run `dispatch`, `accept-change`, `note` or `summary`. The dispatch is checked for the plan's text in `tests/test_dispatch.py::test_dispatch_names_the_role_that_owns_the_stage_and_prints_the_whole_text`, the summary in `tests/test_closing.py::test_summary_prints_counts_outcomes_drafts_and_a_since_value_and_no_file_text`, and a note is never repeated (tests under Notes);
  - `test_text_from_a_plans_body_never_reaches_any_output`, which covers `package advance` (the one approval refusal included), `package status`, `production start`, `production status`, `production set-aside` and `migrate check`;
  - `test_build_pass_output_names_counts_not_paths`, `test_reopen_refuses_an_unknown_task_without_repeating_the_word`, `test_a_task_or_stage_word_that_is_not_an_id_is_not_repeated`, `tests/test_dispatch.py::test_a_commit_during_a_build_stops_its_pass`;
  - every output in `tests/test_production.py` and `tests/test_dispatch.py`, which goes through a helper that refuses an absolute path, and anything that is not plain ASCII; `tests/test_closing.py::test_no_closing_output_holds_a_symbol_run_a_pipe_or_an_ellipsis`;
  - `tests/test_plan.py::test_each_plan_problem_is_named_without_repeating_the_plan` (the header), `test_no_body_problem_repeats_the_plan`;
  - `tests/test_stages.py::test_no_stage_file_problem_repeats_the_file`;
  - `tests/test_skills.py::test_mw_names_only_slash_commands_that_ship`.
- A problem in the plan or a stage file is named by task id, position, part label, item number, line number, the name of the rule it breaks, or a code point as `U+XXXX`. A header that cannot be parsed is named by line number only, because the parser's own message can quote the file.
- No output says that a passed stage means the work was built, tested or reviewed. It says what `mw` recorded, accepted or looked at (Observed in the wording).
- **Finishing's own decision-record refusals** (`finish._plan_adrs`), which the final checks also print, name a decision draft under the same rule. A header that cannot be read is named by line only, and a `supersedes` value that is not a number is not repeated (test `test_a_decision_draft_whose_header_cannot_be_read_is_named_by_line_only`).

**Exit codes in production.**

- Rule refusals are `GuardError`, exit 2 (test `test_functions_refuse_with_guard_errors_not_plain_ones`). Every problem with the production plan is one: a plan that is a link, not a regular file, too large or not UTF-8, a header that cannot be parsed (named by line only), and every problem of its characters, frontmatter and body (Code: `plan._read`, `plan.load`; tests `tests/test_plan.py::test_a_plan_that_is_not_utf8_is_refused`, `test_a_header_that_cannot_be_parsed_is_refused_naming_only_the_line`, `test_a_plan_behind_a_link_is_refused_and_never_read`).
- These are errors (exit 1), not refusals:
  - a damaged shipped format file;
  - a package written by a newer Masterwork;
  - a production record in `package.md` that is not in the form `mw` writes, including one whose task ids do not match the plan's.
- Code: `plan.load_format`, `package.load`, `production._context`, `production._load_run`. Test: `test_a_record_that_mw_did_not_write_is_an_error`.

**Every refusal names a next step** (Code: `tests/test_promises.py::test_every_refusal_names_a_next_step`). The test reads every `GuardError` in shipped code. Each must hold one of these:

- a `mw <command>`;
- a `/masterwork:<command>`;
- a path relative to the project, built by `mw`;
- a `--flag` that supplies what is missing.

A path under `.masterwork/` or `masterwork/`, or the `.masterwork` folder itself, counts. Each exception is listed in the test with its reason:

- the refusals that list the words to choose from, about a value just typed: an unknown package kind, brief status, document state or screening outcome, a plan-read outcome, and a Role that does not screen the package;
- the refusal of an unsafe package name, which states the rule for one;
- the git allowlist refusal, which is a fault in the plugin;
- refusals built from parts, whose parts are checked where they are built: the drafts refusal, a reference `refs.parse` turned away, `finish._refuse_changed`, the plan's refusal and a refused move;
- refusals whose command is passed in by their caller: `production._git_unchanged`, and the four `production._plain_note` refusals.

The test reads a command or path in the literal text, in a known builder of one, in a local name bound to one, or in a module constant. A stale entry in the list fails the test. A refusal that repeats a word given on the command line that failed its check shows it with `%r`, so a line break or control character in it is escaped (Code: the sites in `briefs.py`, `canonedit.py`, `escalation.py`, `screening.py` and `state.py`; test `tests/test_output.py::test_every_command_prints_plain_lines`).

**Changes to existing commands** (Code: `state._refused_move`, `cli.py`, `production.status_line`, `production.before_finish`; tests `tests/test_production.py`, `tests/test_state.py::test_cli_advance_and_amend`):

- **`package advance`**, refused from `approved`, follows what approval recorded (`approved_plan_sha256`), never whether a plan file exists now. With a plan, it names `/masterwork:build-package` and `mw production start`; without one, `mw package finish`. From `in-production`, it names `/masterwork:build-package`, and `mw package finish` once production is complete (test `tests/test_state.py::test_the_advance_hint_follows_what_approval_recorded`).
- **`package amend`** from `in-production` prints a second line: production was reset, and the files under the package's `factory/` folder were left where they are. When a plan read had been recorded, it prints a line saying the plan needs a new read. With no read, it says nothing about one (tests `test_amending_an_approved_package_says_its_plan_needs_a_new_read`, `tests/test_state.py::test_amending_a_package_with_no_read_says_nothing_about_one`).
- **`package status`** adds the `security read of the plan:` line when the package has a plan, and one `production:` line only for a package approved with a plan or in production. At the final approval that line ends "waiting for the person's approval". Any other package's output is unchanged (tests `test_package_status_gains_lines_only_when_there_is_a_plan_or_a_run`, `test_package_status_without_a_plan_prints_what_it_always_printed`).
- **`package finish`** has two refusals for a package with a plan.
  - Never run: it names `/masterwork:build-package`, and the amend-then-set-aside route for building by hand.
  - Still in production: it says to carry the run to its final approval with `/masterwork:build-package`. It gives the by-hand route only for when the person says so, and says that by hand the review of the whole change and the security check of the built code will not run (test `test_a_package_in_production_cannot_be_finished_until_the_final_approval`).

**Output and exit codes, in general** (Code: `cli.main`; tests in `tests/test_cli.py`, `tests/test_output.py`, `tests/test_state.py::test_cli_refusal_exit_code`, `tests/test_project.py::test_usage_error_exit_1`). The contract is written for the person in `plugin/README.md`, "What `mw` prints".

- **Streams.** Everything prints to stdout, usage errors included. For the length of a command, standard error is pointed at the same writer, so nothing goes to stderr. The exceptions are a failure of Python before `cli.main` runs, or an interrupt, whose traceback Python prints after the streams are put back (Observed).
- **Plain lines.** One writer (`cli._Gate`), set for the length of each command, carries everything `mw` prints. It shows each character `refs.hidden` names as `refs.shown_character` gives it, `[U+XXXX]`, set apart from the text around it. `refs.hidden` covers:
  - Cc other than the line feed (so tab, carriage return, backspace, ESC, DEL and the C1 range);
  - Cf, Co, Cs, Zl and Zp;
  - the variation selectors.
  
  Text from a record goes through `refs.one_line`, which shows a line feed or carriage return in that form too. That covers a title, an escalation's question, positions and decision, the `amends` in `package status` and `mw canon amend`'s output, a brief's id and status, and a card's artifacts. So no output holds a control character other than the line feed, and no record adds a line (Code: `cli._Gate`, `refs.hidden`, `refs.shown_character`, `refs.one_line`; tests `tests/test_cli.py::test_a_control_character_is_shown_set_apart`, `test_one_line_shows_a_line_break_as_its_code_point`). `tests/conftest.py` keeps its own copy of the character rule, so the two check each other.
- **Exit 0** on success, `--help` included. `mw production status` and `mw package conflicts` exit 0 even when they list problems or overlaps.
- **Exit 2** with `refused: <reason>` when a rule refuses (`GuardError`). The reason names a next step (above).
- **Exit 1** for everything else. Each message starts `error:` or `usage:`, except `mw migrate check`'s lines:
  - a wrong number of words prints the command's usage line (`cli.UsageError`; test `tests/test_cli.py::test_a_wrong_word_count_raises_a_usage_error`);
  - an argument argparse cannot place prints the usage line and `cli.PARSER_ERROR`, never argparse's own message, which can repeat the words given (test `test_argparse_errors_never_repeat_the_words_given`);
  - a file the YAML subset cannot parse prints its fixed label and line number (`cli.PARSE_ERROR`), never the parser's message. A brief is labelled by its file name only when that name is in `mw`'s form. A parser error with no line prints the unexpected-error line (tests `test_a_parser_error_is_named_by_label_and_line_only`, `test_a_brief_whose_file_name_is_odd_is_not_named_in_a_parser_error`);
  - a git failure prints `cli.GIT_ERROR`, never git's own text (test `test_a_git_error_prints_a_fixed_line`);
  - other `MasterworkError`s print `error: ` and their text, which is fixed wording, names `mw` checked, paths it built and integers;
  - an unexpected exception prints `cli.UNEXPECTED`, with Python's name for its type and nothing of its message (test `test_an_unexpected_error_prints_only_its_type`).

  Test: `tests/test_cli.py::test_every_exit_1_message_starts_with_error_or_usage`. The README's exit codes are checked against what `main` returns (test `test_the_readme_lists_the_exit_codes_main_returns`).
- **`mw migrate check`** exits 1 when it finds problems, one per line. A file it cannot read or parse is one listed problem, never an error (see "Schema versions and migration"). If it stops on any exception, a refusal included, it prints `cli.MIGRATE_STOPPED`, which holds nothing from the exception, not even its type, and exits 1 (Code: `cli._migrate_check`; test `tests/test_cli.py::test_migrate_check_prints_a_fixed_line_when_it_stops`).
- **Tests over every command** (`tests/test_output.py`):
  - `test_every_command_prints_plain_lines` runs every command the parser defines, and every `--help`, over a fixture project with hostile records, folder names and arguments. It checks that no output holds a character the writer replaces, no line after the first begins `refused:`, and no output holds the project's or the home folder's path.
  - `test_mws_own_words_are_plain_ascii` runs the same over plain ASCII records. It checks for ASCII only, no `==`, and no `|` or `...` outside a `usage:` line.
  - `test_the_sweep_knows_every_leaf_command` fails when a command is not run.
  
  `tests/conftest.py::run_mw` applies the character rule to every output in the suite. The slash form `<task>/<stage>` that some older refusals use is not checked (Observed).

### The production plan (`.masterwork/packages/<name>/production-plan.md`)

**Who writes and reads it.** The Production Planner writes it (Instruction), and `mw` reads it but never writes it; `production set-aside` only moves it. The Spec Reviewer, the Security Reviewer and the Privacy Engineer read it at the final checks, for every card (Instruction).

**How `mw` reads it.** Wherever `mw` reads the plan (approval, `production start`, every stage command, both status commands, `screening plan-read`'s hash, and finishing), it reads the file once, through `project.read_bounded`. It checks, in this order:

1. characters that do not print;
2. the frontmatter;
3. each task with no card;
4. the body's problems, in file order.

**How problems are reported.** `mw` refuses with all the problems in one message, one per line: at most 50 (`plan.MAX_LISTED`), then one line, not marked as a list item, saying how many more there are. The first line gives the total. A plan that cannot be read, or whose header cannot be parsed, is one such problem. `plan.load` is `plan.examine` with a refusal, so `production status` and every refusal list the same problems. At approval, the plan's problems join the approval's one refusal (see Data and state, "Approval"). (Code: `plan.load`, `plan.Report`, `plan.examine`, `plan.problems`; tests `tests/test_plan.py::test_every_problem_is_listed_at_once_one_per_line`, `test_at_most_50_problems_are_listed_then_a_count`.)

**Lines.**

- A line ends at LF, CR LF or a lone CR, as for a Markdown reader, and line numbers count from the file's first line.
- The header parser counts lines at LF only, so in a file with lone CRs a header problem's line number can differ from a body problem's (Observed).
- The body is read in one pass with string methods. The only regular expression splits lines (test `test_a_hostile_plan_is_checked_in_bounded_time`).

**What a loaded plan holds.** A plan with no problems loads with its tasks and, for each, a `Card` holding the checked references and paths, never the card's prose (Code: `plan.Card`, `plan.Plan.cards`). `plan.card_text` returns one card's lines exactly, with the file's own line endings, from its heading to the next card or the end of the file, for `card.md`. For a task with no card it raises an error, not a refusal; no command reaches that for a plan that loads (Code; tests `tests/test_plan.py::test_card_text_is_exactly_the_cards_section`, `test_card_text_keeps_the_files_own_line_endings`, `test_card_text_is_refused_for_a_task_the_plan_does_not_have`).

**Characters.** The whole file, frontmatter included, is refused if it holds:

- a character in Unicode categories Cc (except tab, line feed and carriage return), Cf, Co, Cs, Zl or Zp;
- a variation selector (U+FE00 to U+FE0F, U+E0100 to U+E01EF).

There is one problem per distinct code point on a line, named by line number and `U+XXXX` only (Code: `plan._does_not_print`, `plan._hidden_characters`; tests `test_a_character_that_does_not_print_is_refused_by_line_and_code_point`, `test_a_character_that_does_not_print_is_refused_in_the_header_too`, `test_tab_line_feed_and_carriage_return_are_allowed`). Categories come from the running Python's Unicode tables, so a character assigned after those tables' version is not caught on that Python (Observed).

**Frontmatter.** It may hold only `schema_version` (the integer 1) and `tasks`, a non-empty list in which each task may hold only `id`, `format` and `depends_on` (which may be left out; test `test_depends_on_may_be_left_out`). A `#` anywhere on a header line is refused, by line number, so the header can hold no comment. It is reported after characters that do not print and before the header's other problems (Code: `plan._check`, `plan.HEADER_NUMBER_SIGN`; tests `test_a_comment_in_the_header_is_refused_by_line`, `test_a_number_sign_in_the_body_is_not_a_header_comment`). Also refused:

- an unknown key at either level, or a missing id or format;
- a task id that does not match `^[a-z0-9][a-z0-9-]{0,48}$`, repeats, or is `package` (reserved for the final checks);
- a format that is not a shipped task format (`standard`);
- a dependency that is not a task of the plan, is repeated, is the task itself, or is listed later in the plan.

Because every dependency names an earlier task, a plan cannot contain a cycle, and plan order is the order tasks run in (test `test_a_cycle_cannot_be_written`).

**Body: one card per task.**

- A card is a level-2 heading whose text is exactly a task id, `## <task-id>`. So the reference `package:production-plan.md#<task-id>` names one card.
- **Section names.** A section name is a heading lowercased, with every character but ASCII letters, digits, spaces and hyphens dropped, and spaces turned into hyphens, as common Markdown viewers name anchors. It strips spaces and tabs at either end and lowercases ASCII letters only (Code: `refs.section_id`; test `test_section_names_follow_the_renderer_rule`).
- Every level-2 heading in the body is a card. Before the first card, only a `#` title and plain text may stand.

`mw` reads headings and fenced code blocks as a Markdown reader shows them (Code: `plan._fence_opens`, `plan._fence_closes`, `plan._heading`; test `test_headings_and_fences_are_read_as_a_reader_sees_them`):

- **Fences in a plan.** A fence opens only on a line that starts with three or more backticks or tildes, with no space before them, followed by at most one word (letters, digits, `+`, `-`, `_`, `.`). This is because a reader is not shown a fence's info string, and may place an indented fence inside a list item. (Code: `plan._fence`, `plan._fence_opens`, `plan._misread`, `plan._body`.)
  - An opening line indented by even one space is refused under "backticks or tildes".
  - A line with more than one word after its marker is refused with a problem of its own.
  - Neither opens a fence for `mw`, so what follows is checked as ordinary text.
- **Fences in the spec.** The spec is read with ordinary fences, indented by up to three spaces.
- **Closing a fence.** A fence closes on a line indented by at most three spaces holding only the same character, at least as many, and spaces or tabs. An unclosed fence runs to the end of the file. Inside a fence nothing is a heading, and only the character check applies.
- **Headings.** A heading is a line indented by at most three spaces, then one to six `#`, then a space, a tab or the end of the line. Its closing `#`s stay in its text, so `## id ##` is not a card. Levels 4 to 6 are ordinary text.

Refused (Code: `plan._body` and the functions it calls; tests in `tests/test_plan.py`):

- a level-2 heading that is not a task of the plan, including one before the first card; a task with no card or with more than one; cards out of plan order;
- a level-3 heading before the first card; a level-1 heading after the first card; any text but blank lines between a card's heading and its first part;
- a card whose level-3 headings are not exactly its four parts, `Task`, `Needs`, `Touches` and `Done when` (`plan.PARTS`), once each, in that order;
- a `Task` or `Done when` with no non-blank line;
- a `Needs` or `Touches` part with no item, or with a non-blank line that is not one list item (`- ` or `* ` at an indent of at most three spaces) on one line;
- **a `Needs` item** whose first backticked text is not one of:
  - `package:spec.md`;
  - `package:spec.md#<section>`, where the section is the `section_id` of a level-2 heading outside a fence in the package's `spec.md`;
  - `package:<role-id>/<path>`, with no section, for a roster Role other than the Facilitator and other than a Factory Role that owns a stage file, whose path has no empty, `.` or `..` part, backslash or control character;
  - `canon:<FILE>` or `canon:<FILE>#<section>` for one of the seven documents in the shipped index;
  - `canon:decisions/` followed by exactly four digits, such as `canon:decisions/0007`.

  `package:production-plan.md`, `decision-log.md`, `package.md`, `adrs` and `canon`, and a set-aside plan, cannot be cited. A card whose items cite nothing from the spec is refused. (Tests `test_each_needs_form_that_is_not_allowed_is_refused`, `test_a_card_with_no_spec_reference_is_refused`, `test_a_spec_section_that_does_not_exist_is_refused`, `test_the_spec_is_read_through_read_bounded`, `test_a_card_may_not_cite_a_stage_roles_folder`.) A Workshop Role that also works a closing stage, the Privacy Engineer, stays citable, because its review was written in shaping (Code: `plan._citable_roles`; test `test_a_card_may_cite_the_privacy_engineers_review`).
- **a `Touches` item** whose first backticked text:
  - has whitespace at either end;
  - holds a backslash, colon, `*`, `?`, `[`, `]`, `~` or control character;
  - starts with `/`;
  - has an empty, `.` or `..` part, or a part ending in a dot or a space;
  - has a first part that is `.masterwork`, `masterwork` or `.git`, in any letter case.

  (Test `test_each_touches_form_that_is_not_allowed_is_refused`.)
- **hidden markup**, on any body line outside a fence (test `test_hidden_markup_outside_a_fence_is_refused`):
  - HTML, comments and autolinks;
  - links and images;
  - link definitions;
  - character references.
- **text a reader would see differently**, on any body line outside a fence: a heading underline, a block quote, stray backtick or tilde runs, a `#` straight after a list marker, and a heading indented by a tab or by more than three spaces (tests `test_a_setext_heading_is_refused`, `test_headings_and_fences_are_read_as_a_reader_sees_them`).

Text that only looks like markup, such as `a < b` or a lone `&`, loads (test `test_plain_text_that_only_looks_like_markup_loads`).

**What `mw` does not check:**

- that tasks are well sized;
- that a card's needs are complete;
- that its touches are all the code the task will change;
- that its done-when can be checked;
- that a cited document section exists;
- that card text holds no instruction a later agent would wrongly follow.

The person's approval, and the Security Engineer's recorded read, are the check on those (Instruction: `roles/production-planner.md`; the guide's "Approval").

**The plan's hash and how it is read.**

- The plan's hash covers the whole file, cards included (test `test_the_plan_hash_follows_the_whole_file`).
- A plan behind a link, not a regular file, over 256 KiB or not UTF-8 is refused (tests `test_a_plan_behind_a_link_is_refused_and_never_read`, `test_a_plan_that_is_not_utf8_is_refused`).
- `migrate check`, and so the session-start hook:
  - reads the frontmatter only, never the body and never the character check (test `tests/test_migrate.py::test_migrate_check_never_reads_a_plans_body`);
  - skips a plan that is a link or not a regular file without opening it;
  - never opens a plan in a folder whose name is not a package name;
  - reports a plan whose header cannot be parsed by line number only.

### Stage files (`.masterwork/packages/<name>/factory/<task>/<stage>.md`)

**The path.** `mw` builds the path from the task and stage ids in its own record; it is never read from a file. The final checks use the task id `package`.

**Who writes them.** The Role of that stage, given the path and step by the dispatch text (Instruction). The session that runs the build never writes one (Instruction: the guide's "Running production").

**When a file is accepted.** A file is accepted at `pass` or `fail` only when all of these hold (Code: `project.read_bounded`, `production._check_artifact`, `stages.check`; tests `tests/test_plan.py::test_read_bounded_*`, `tests/test_production.py`, `tests/test_stages.py`):

- **No link.** No part of the path, from the project root down, is a symbolic link, dangling or not, and the resolved path lies inside the project (test `test_a_file_reached_through_a_link_is_refused_and_never_read`).
- **A regular file, within size.**
  - It is a regular file, checked with `lstat` before opening (test `test_a_fifo_at_the_files_path_is_refused_without_blocking`).
  - At most 256 KiB plus one byte is read, and a file over 256 KiB is refused, even one that grows after its size was checked.
  - It is UTF-8.
- **The right task, stage and step.** The header has `task` and `stage` as text equal to this task and stage, and `step` as a whole number, not a boolean, equal to the step `mw` issued when the stage began, which is the step of the latest dispatch.
- **Exactly the keys its stage defines** (test `test_a_header_key_the_stage_does_not_define_is_refused_by_rule`):
  - `integration`: `task`, `stage`, `step`;
  - `build`: those, and optionally `built`, whose only valid value is `nothing` (test `test_only_a_build_file_may_say_built_nothing`);
  - `test`, `review`, `package-review`, `security-review` and `privacy-review`: those three, plus `outcome` and `changes`;
  - `security-screen`: those three, plus `changes` and `screen`.

  `outcome` at a work stage is refused (test `test_an_outcome_at_a_work_stage_is_refused`). What `built: nothing` is allowed for is under Change records.
- **The outcome.** At a check stage, `outcome` is `pass` or `fail` and matches the command (test `test_a_check_needs_an_outcome_that_matches_the_command`).
- **The screen's word.** At `security-screen`, `screen` is `clear` or `flagged`, written as is (tests `tests/test_stages.py::test_a_screen_word_other_than_clear_or_flagged_is_refused`).
- **The change record.** Where the header has `changes`, it equals the SHA-256 `mw` recorded for the task's current change record. For task `package` that is the whole-change record. The value is compared as it is written on the line, with one pair of quotes allowed around it, so no reading of it can differ from what a person sees (tests `tests/test_stages.py::test_test_and_review_need_the_current_change_record`, `test_a_closing_check_must_name_the_whole_change_record`, `tests/test_production.py::test_a_test_or_review_must_name_the_current_change_record`).
- **No hidden text.** There is no character that does not print, under the plan's rule, and no `#` on a header line (tests `test_a_character_that_does_not_print_in_a_stage_file_is_refused`, `test_a_comment_in_a_stage_file_header_is_refused`).
- **No full paths.** No line holds the project root (as given or as resolved), or the home folder, as a fixed string. A line holding the project path is not also reported for the home path inside it. The home check is skipped when the home folder is empty, not absolute, or `/`. The refusal names the line and the kind of thing found, never the text (Code: `stages.private_paths`; tests `test_the_project_folders_full_path_is_refused_by_kind`, `test_the_home_folders_path_is_refused_by_kind`, `test_the_home_check_is_skipped_when_home_is_root`, `tests/test_production.py::test_a_stage_file_may_not_hold_the_projects_or_the_home_folders_path`). The match is on the text, so a path that only begins like the home folder's is refused too (Observed).
- **The body.** Only blank lines come between the header and the first part (test `test_only_blank_lines_come_before_the_first_part`). The body holds the parts its stage defines (`stages.CONTRACTS`), as `##` headings, once each, in order, none empty; a part holding only `- None.` counts as not empty (tests `test_build_needs_its_parts_in_order`, `test_a_part_with_nothing_in_it_is_refused`, `test_a_heading_inside_a_fence_is_not_a_part`):
  - `build`: `Built`, `Checked` (at least one item naming a command in backticks), `Left open`, `Untrusted content noticed`;
  - `test`: `Ran` (at least one command item), `Results`, `Untrusted content noticed`;
  - `review`: `Looked at`, `Findings`, `Untrusted content noticed`;
  - `package-review`: `Looked at`, `Acceptance`, `Findings`, `Data flows`, `Untrusted content noticed`;
  - `integration`: `Decision records`, `Untrusted content noticed`;
  - `security-screen`: `Looked at`, `Findings`, `Untrusted content noticed`;
  - `security-review`: `Looked at`, `Findings`, `Drafts`, `Untrusted content noticed`;
  - `privacy-review`: `Looked at`, `Requirements`, `Findings`, `Untrusted content noticed`;
  - on `fail`, `Results` or `Findings` holds at least one item, and so does a screen's `Findings` when it says `flagged` (tests `test_a_failed_test_or_review_needs_an_item`, `tests/test_stages.py::test_a_flagged_screen_needs_a_finding`);
  - any stage file may also hold one `## Notes` part, anywhere among the others, under the same rules. It does not count for the order. A second one, or any other heading, is refused with a line that says where anything else goes (tests `test_a_notes_part_is_allowed_once_anywhere`, `test_a_second_notes_part_or_any_other_heading_is_refused`).

  Every stage a Role works has a contract (Code: `tests/test_stages.py::test_every_stage_a_role_works_has_a_contract`, `test_the_contracts_are_the_standard_stages_and_the_final_checks`).

Fences in a stage file are read as an ordinary Markdown reader reads them, not by the plan's strict rule. The hidden-markup rule does not apply to stage files.

The checks for header keys, characters, full paths and parts are listed together in one refusal: characters first, then the header, then full paths, then the parts, with missing parts last. At most 50 are listed, then a count (Code: `stages.check`; tests `test_all_problems_are_listed_at_once_and_in_order`, `test_problems_past_fifty_are_counted_not_listed`, `tests/test_production.py::test_every_problem_with_a_stage_file_is_listed_at_once`). The refusal ends by naming `mw production dispatch`, since the session may not edit the file. The next dispatch gives the new Role up to five of the same problem lines (see "Dispatching a stage"). The contracts are code, keyed by stage (canon:decisions/0025).

**Reported untrusted content.** When `mw` accepts a stage file, at `pass` or `fail`, it adds one to the production record's `noticed` count if the file's "Untrusted content noticed" part holds anything but exactly `- None.` (or the file has no such part). The count is saved only when the command succeeds (Code: `stages.untrusted_noticed`, `production._check_artifact`; tests `tests/test_closing.py::test_untrusted_content_reported_in_a_failed_check_forces_the_full_review`, `test_a_refused_pass_adds_nothing_to_the_untrusted_count`). `untrusted_noticed` reads headings and fences by the same pass as the form check, so a heading inside a fenced excerpt does not end the part (test `test_a_fenced_heading_does_not_end_the_untrusted_part`). A dispatch that begins a step again counts the ending file's report in the same way (see "Dispatching a stage").

**What acceptance shows, and what it does not.**

- `mw` records the SHA-256 of each accepted file.
- **What the checks show.**
  - A file has the form its stage needs.
  - It was written for this dispatch of this stage, and is not left over from an earlier dispatch, attempt or run: step numbers are never issued twice (tests `test_a_failed_check_goes_back_and_the_work_is_redone_under_a_new_step`, `test_a_file_from_a_run_before_an_amend_cannot_be_used_after_restarting`, `test_steps_only_ever_go_up`, `test_a_stage_file_written_before_a_resume_cannot_pass`).
  - A check file is bound to the exact change record it names.
  - Where the file is rechecked later, it is unchanged since it was accepted.
- They do not show that the commands listed were run, that the results are true, or that a review was honest. `mw` does not judge content and runs no project code.
- The step and the change record's hash are printed by `mw`, so anyone who can write the file can satisfy them.

### Drafts (`.masterwork/packages/<name>/canon/*.md`, `adrs/*.md`)

Drafts are what finishing copies into `masterwork/`. The owning Workshop Roles write the document drafts, the Facilitator writes the decision-record drafts for work built without a plan, and the Integrator writes them for a run (Instruction).

`drafts.read` reads every `canon/*.md` and `adrs/*.md` once, through `project.read_bounded` with a 1 MiB limit (`drafts.DRAFT_LIMIT`). It refuses a link, something that is not a regular file, a file over the limit, or text that is not UTF-8. `drafts.check` refuses, line by line:

- a line holding the project's or the home folder's full path;
- an email address that is not exempt;
- the person's own name as git has it (see "The name check" below);

and then a character that does not print, under the plan's rule. Every problem is listed at once, at most 50, then a count. A draft is named only by the rule in "What production output contains", with a line number only when it can be named (Code: `drafts.py`; tests in `tests/test_drafts.py`, among them `test_a_draft_holding_the_project_or_home_path_is_refused_by_kind`, `test_a_draft_with_a_character_that_does_not_print_is_refused_by_line_and_code_point`, `test_a_draft_holding_an_email_address_is_refused_by_kind_and_file`, `test_a_draft_larger_than_the_limit_is_refused`, `test_a_draft_behind_a_link_is_refused`, `test_draft_problems_are_listed_at_most_50_then_a_count`, `test_no_finish_refusal_repeats_a_draft`).

**Drafts that are not project documents.** `drafts.strays` counts the files under `canon/` whose name ends in `.md` and is not a project document from the plugin's own list. It lists that folder only when it is a real folder, and never returns, prints or records a name. A count above zero is one problem, with the folder's built path and the count (`drafts.stray_problem`). It is listed in the approval refusal. It is the first problem of `drafts.take`, so it is refused at the Integrator's dispatch and pass, at `summary`, at the final approval and at every finish. Finishing also checks it before any link refusal, which would name a file it found (Code: `drafts.strays`, `drafts.stray_problem`, `drafts.take`, `state._check_approval`, `finish.finish`; tests `tests/test_state.py::test_approval_refuses_a_draft_that_is_not_a_project_document_without_naming_it`, `tests/test_finish.py::test_finish_refuses_a_draft_added_after_approval_that_is_not_a_project_document`). So finishing never writes such a file into `masterwork/canon/`, and no refusal names one.

**The email check** (Code: `drafts._addresses`, `drafts._kept`, `drafts.check`, `drafts.refusal`; tests in `tests/test_drafts.py`):

- **What counts as an address.** An `@` with at least one character from `A-Za-z0-9._%+-` just before it, read back at most 64 characters. After it comes a domain of two or more labels made of letters, digits and hyphens, whose last label is two or more ASCII letters, matched at most 253 characters. Each address is compared lowercased (tests `test_what_counts_as_an_address`, `test_what_is_not_an_address`). So a version pin such as `name@1.2.3`, a decorator, a scoped package name and `user@localhost` are not addresses.
- **The scan is linear.** A line with no `@` is passed over at once. Otherwise the runs of address characters are found in one pass, and each `@` is found in turn. The domain is matched anchored at one position, capped, with a label class that excludes `.` and `@`. So each character is looked at a bounded number of times (test `test_the_address_check_is_linear_on_a_draft_at_the_limit`).
- **Three exceptions** (the human's decision, recorded in the decision log of the package that added the check):
  - a domain reserved for documentation: `example.com`, `example.net`, `example.org` and names under them, and any domain whose last label is `example`, `invalid`, `test` or `localhost`;
  - git's repository address form, a local part of exactly `git` (`git@host:owner/repo`);
  - in a document draft (`canon/<name>` for a project document) only, an address that the current `masterwork/canon/<name>` already holds, compared without regard to case. The current document is read only when the draft holds an address or the name, at most once per draft, through `read_bounded` with the drafts' limit. One that is missing, a link, not a regular file, too large or not UTF-8 gives no exception. A decision-record draft never gets this exception (tests `test_a_redraft_may_keep_an_address_the_current_document_holds`, `test_the_kept_addresses_are_never_read_through_a_link`).
- **The refusal.** One problem per line, `an email address, in <name>, line <n>` (or `in a draft whose name cannot be shown`). It never holds the address, its local part or its domain. When an address was found, the refusal adds, once, just before its last line: `Where a draft holds an email address, say what kind it is and where to find it, instead of copying it. An address at example.com is allowed as a made-up example.` There is no override and no setting.

**The name check** (Code: `gitops.author_name`, `drafts.check`, `drafts._kept`, `drafts.refusal`; tests in `tests/test_drafts.py`). The human's decision is recorded in the decision log of the package that added it. It supersedes part of canon:decisions/0046.

- **Where the name comes from.** Exactly one git command, `git var GIT_AUTHOR_IDENT`, which `gitops` allows in no other form. The name is the text before the last ` <`, stripped. The address, time and zone git also prints are dropped at once; the email check covers the address. It is the name git would put on the person's next commit, from their settings or from `GIT_AUTHOR_NAME`.
- **When it is read.** Only inside `drafts.check`, once per call, and only when there is a draft. A caller may give the name instead, and then git is not run (test `test_the_draft_check_runs_git_only_as_var_author_ident_once`). Each command calls the draft checks at most once:
  - every finish, adoptions included;
  - the Integrator's dispatch and pass;
  - `summary`;
  - the final approval.
  
  At the final checks it is read after git's own state was compared, as `git status` is. No other command, and not the session-start hook, reads it (test `tests/test_closing.py::test_the_name_is_read_once_per_command_and_only_by_the_draft_checks`).
- **When it is skipped**, without a word, with the other checks still run:
  - there is no git, or git fails. With no name configured, and with `user.useConfigOnly`, git exits 128 and prints nothing on standard output. This was checked by running git 2.50.1 on macOS, not on Linux or on CI's git;
  - git's output is not UTF-8;
  - the name is longer than 128 characters;
  - it has fewer than two words;
  - it has fewer than five letters in all.
  
  Test: `test_the_name_check_is_skipped_without_git_or_a_name`.
- **What counts as the name.** The whole name exactly as git has it, the same capitals, with runs of whitespace taken as one space, and with no letter or digit just before or after it. A first or last name alone is not looked for. Each line is compared after its own whitespace runs are made one space, in one pass with a `find` loop, so the time grows with the draft's length (Code: `drafts._usable`, `drafts._holds`; tests `test_what_counts_as_your_name`, `test_what_does_not_count_as_your_name`, `test_the_name_check_is_linear_on_a_draft_at_the_limit`).
- **One exception.** In a document draft only, the name is let through where the current project document of the same name already holds it, read as for addresses, never through a link. A decision-record draft never gets this exception (tests `test_a_redraft_may_keep_your_name_where_the_document_holds_it`, `test_the_kept_name_is_never_read_through_a_link`, `test_a_decision_draft_never_keeps_your_name`).
- **The refusal** names the kind, the draft where its name may be shown, and the line. A draft whose name cannot be shown is named as such, with no line number, as for an address. It never holds the name, a part of it or its length. It adds one fixed sentence saying to name the person as "the human" or by their Role. There is no override and no setting.
- **Kept nowhere.** The name is a local value for the one call. It is written to no file, record, log line or output, and is not hashed (test `test_a_draft_holding_your_name_is_refused_by_kind`, which searches every file under the project and every output for a made-up name and its SHA-256).
- **Tests never read the real identity.** `tests/conftest.py` points git's global and system settings at empty ones, has git use only configured names, and removes git's identity variables, `EMAIL` and `GIT_CONFIG_PARAMETERS` for every test. The tests that need a name set a made-up one through `GIT_AUTHOR_NAME`. The guard test is `test_the_suite_never_sees_a_real_git_identity`.

These checks run at the Integrator's dispatch and pass, at `summary`, at the final approval and at every finish, by hand and for an adoption included (tests `test_the_checks_hold_for_an_adoption_too`, `tests/test_closing.py::test_an_email_address_in_a_draft_is_refused_before_the_integrator_works`). At the final checks, a comparison of the drafts with the package record hashes the bytes `drafts.read` gives. It still refuses a draft `drafts.read` could not read, but it does not run the content checks again, so each command runs them once (Code: `production._drafts_differ`; test `tests/test_closing.py::test_a_draft_that_cannot_be_read_after_the_integration_is_still_refused`). At the same four points of a run, after `drafts.take`, `finish.preflight` also runs finishing's own checks on the same bytes:

- a dangerous document left out without the human's decision;
- a decision draft finishing cannot render (title, `supersedes`);
- a document that changed since its draft was started.

Nothing else about a draft's text is checked in code. Other people's names, a first name alone, secrets, other personal data and claims are kept out by instruction and by the person's reading.

### Change records (`.masterwork/packages/<name>/factory/<task>/*.json`)

`mw` computes what each build changed, and what the whole package changed. Nothing in it is a list a Role wrote (canon:decisions/0024). The records hold project paths relative to the root, kinds, SHA-256 hashes, keyed line hashes and line numbers, and never file contents (Code: `changes.py`; test `tests/test_changes.py::test_records_hold_paths_kinds_and_hashes_only`).

**Line hashes** (Code: `changes._Reader`, `changes.look(..., salt)`, `changes._compare`; tests in `tests/test_changes.py`).
- **Where they are written.** The start record and a plan task's before record have a top-level `lines` part, mapping a path to the first 16 hex characters of SHA-256(key + line) for each of its lines, joined in one string. No other record holds them, and no dispatch names a record that does (test `test_no_dispatch_names_a_record_with_line_hashes`).
- **The key.** It is 32 random bytes, made by `production start` when none is carried, and kept only as `salt` in `package.md`.
- **Which files have them.** A file has line hashes only when it has no NUL byte, fits in the first 1 MiB piece read (`LINE_MAX_BYTES`), has at most 5,000 lines (`LINE_MAX_LINES`), and is not a data, secret or key file by its name (`changes.has_no_lines`). That list is matched without regard to case, is fixed, and can miss a file. A file gets no line hashes when:
  - its name ends in `.csv`, `.tsv`, `.jsonl`, `.ndjson`, `.sql`, `.dump`, `.log`, `.ldif`, `.vcf`, `.ics`, `.eml` or `.mbox` (`DATA_ENDINGS`);
  - its name is a secret's by `changes.is_secret`: it ends in `.pem`, `.key`, `.p12` or `.pfx`; starts with `.env` (`.envrc` included), `id_rsa`, `id_ed25519` or `credentials`; is `.npmrc`, `.netrc` or `.pypirc`; or holds `token` anywhere;
  - it sits under a `.ssh`, `.aws` or `.gnupg` folder.

  `say --path` refuses on the same list.
- **The cap.** At most 200,000 lines go in one record (`RECORD_MAX_LINES`). A file that would pass the cap gets none, while a later smaller file that fits still does. Past any limit a file simply has none, and the look stays complete (tests `test_a_binary_long_or_large_file_has_no_lines_and_the_look_is_still_complete`, `test_past_the_line_budget_a_file_has_no_lines`, `test_data_and_secret_files_get_no_line_hashes`, `test_settings_and_code_files_do_get_line_hashes`, `test_the_same_line_under_another_salt_has_another_hash`).
- **The comparison.** It works in these steps:
  1. it trims the equal start and end;
  2. it anchors on lines that occur once on each side and keeps the longest rising run of anchors;
  3. it extends equal lines into each gap.

  Every line it does not list is matched to an equal line, in order, so it can list too much and never too little. It imports nothing and runs in O(n log n) (tests `test_the_comparison_never_lists_too_little`, `test_slow_shapes_finish_within_five_seconds`).
- **In a change record.** Each changed file's entry in `changed` has `lines`: a list of `{from, to, removed}` (new or changed lines as the file is now, and how many earlier lines stood there) or `{after, removed}` (lines only taken out).
- **`lines` is `null`** for an added or removed file, and for a changed file when:
  - the comparison finds no changed line;
  - either side holds a carriage return that is not part of `\r\n`;
  - either side has no line hashes.

  Test: `test_a_carriage_return_inside_a_line_gives_null`.
- **`counted_from`.** Every change record also has `counted_from`: `task` for a plan task's build counted from its own before record, `run` for a build counted from the start record and for the whole-change record (tests `test_a_change_record_gives_the_lines_that_are_new_or_changed`, `test_lines_taken_out_are_counted_where_they_stood`, `test_the_lines_of_a_task_count_from_when_it_began`, `test_a_persons_own_uncommitted_lines_are_not_the_builds`).
- **Packages from before this.** A run begun without a key goes on without line hashes (test `test_a_run_begun_without_a_salt_goes_on_without_lines`).

**When a task begins.** That is at `production start`, at the pass or approving answer that finishes the task before it, or at a reopening. `mw` writes these files (test `tests/test_production.py::test_beginning_a_task_writes_its_before_snapshot_and_card`):

- **`card.md`**: the task's card, exactly as in the approved plan.
- **`before-<s>.json`**, where `s` is the step issued. It has four parts. `files`, `watched` and `outside` each hold `complete`, `problem` and `entries` (a map from a path relative to the project to `sha256:<hex>`, `link:<sha256 of where it points>`, or `other`):
  - `files`: every file under the card's Touches (Code: `changes.look`);
  - `watched`: every file at the agent-settings paths (`changes.WATCHED`: `.claude/`, `.mcp.json`, `CLAUDE.md`, `CLAUDE.local.md`, `AGENTS.md`) that is not under Touches, whether or not git ignores them, and with or without git (Code: `changes.look_at_settings`; tests `tests/test_changes.py::test_the_agent_settings_files_are_looked_at_with_or_without_git`, `test_a_settings_file_the_card_lists_is_left_to_the_cards_own_look`);
  - `outside`: where there is git, each path that `git status --porcelain=v1 -z --untracked-files=all --no-renames` lists, other than those under Touches or under `.masterwork/`, with what it holds now: a hash, or `absent`, `other`, `unread` (past the byte cap) or `listed` (a link, or a path outside the project). These are the person's own uncommitted work. The part also records whether there was git (Code: `changes.look_through_git`; tests `test_the_outside_look_never_counts_the_persons_earlier_changes`, `test_the_outside_look_leaves_masterworks_own_folder_out`).
    - A listed name that may not be written to a record is kept as `name-sha256:<hash of the name>` and still compared (test `test_a_name_git_lists_that_may_not_be_written_is_only_counted`). That covers a name that does not print, holds a backslash, holds the project or home path, or lies outside the project.
    - Under Touches and at the settings paths, a name that holds the project's or the home folder's path is only counted, even when it also fails to print (test `tests/test_changes.py::test_a_name_that_does_not_print_and_holds_a_full_path_is_only_counted`);
  - `git_state`: git's own state, under fixed labels and never paths (see "Git's own state" below). It is taken before the look through git.
- **`unrecorded-<s>.json`**, only when a name under Touches or at the settings paths could not be recorded. It holds `names`, escaped by JSON so that nothing hidden survives, and `private`, a count of names that hold the project or home path (Code: `changes.unrecorded_record`). That the names are written escaped is pinned by `tests/test_changes.py::test_a_name_that_is_not_utf8_makes_a_look_incomplete`. That a name which cannot be recorded stops `production start`, and is not repeated in the refusal, is pinned by `tests/test_production.py::test_a_name_that_cannot_be_recorded_stops_the_start_without_repeating_it`. That a name holding the project path stops a build and is only counted is pinned by `test_a_name_holding_the_project_path_stops_the_build_and_is_only_counted`. That a name which does not print stops a build's pass and is written escaped in this record is Observed: no test runs that case through a build.

`card.md` is rewritten from the frozen plan at every stage `mw` begins on a plan task, every dispatch included (test `test_the_card_file_is_rewritten_at_every_stage`; canon:decisions/0027).

Every record is JSON with sorted keys and ASCII only, and carries `schema_version: 1`, `task` and `step` (Code: `changes.dumps`).

**The records of the final checks** (Code: `production._start_look`, `production._write_start`, `production._take_package_record`, `production._take_drafts`; tests in `tests/test_closing.py`). All are under `factory/package/`:

- **`start-<s>.json`**, written by `production start`. Its `files` part is a look under every card's Touches together, in plan order, with the package folder's caps (10,000 entries, 256 MiB). It also holds the `lines` part and the `touches` it covered. An incomplete look refuses the start, and nothing is begun (tests `test_start_takes_a_record_of_every_cards_touches`, `test_an_incomplete_start_record_refuses_start`).
  - **After an amend**, the start record of the earlier run is carried. A path it covered keeps its earlier hash and lines, and any other path is taken as it is now. `production["carried"]` records that it was carried. Its lines are carried only when the key was kept too.
  - **Two amends in a row.** The second start record holds only the second plan's Touches. So a path that the first run covered and the second plan dropped is taken as it then is at a third start (Observed; a known gap).
  - An earlier record that is not the one `mw` wrote is not used, and `start` says that files built before the change are not in this run's final checks.
  - Tests: `test_an_amend_keeps_where_the_first_run_began`, `test_the_final_checks_cover_code_built_before_an_amend`, `test_a_start_record_changed_since_is_not_used_and_start_says_so`.
- **`before-<s>.json`**, the package record, written when the final checks begin. It is taken in the order of a task's before record: git's state first, then `files` under every Touches (with the package folder's caps), `watched`, `outside` (outside every Touches), and `drafts: null`. Taking it never refuses: an incomplete record stops every final check until the package is amended (tests `test_the_closing_sequence_begins_with_a_package_record`, `test_an_incomplete_package_record_stops_the_closing_sequence`).
- **`changes-<s>.json`**, the whole-change record, written in the same command. It holds the start record's files against the package record's (`changed`, `before_step` naming the start record's step) and `tree_sha256`. It is written only when both looks are complete and the start record is the one `mw` wrote. Its `lines` count from the start record (test `test_the_whole_change_gives_lines_since_the_run_began`). Because the start record is kept across reopens, the whole change is counted from before the run even after a task was sent back (test `test_the_whole_change_counts_from_the_start_across_a_reopen`).
- **`before-<s2>.json`** again at the Integrator's pass. It is the package record as it was, under the Integrator's step, with `drafts: {entries, problem: null}`, where `entries` maps `canon/<name>` or `adrs/<name>` to each draft's SHA-256 (Code: `drafts.hashes`).

**Git's own state** (Code: `changes.look_at_git`, `changes.git_differing`, `changes.git_kinds`, `changes.acceptable`; tests in `tests/test_changes.py` and `tests/test_dispatch.py`). The `git_state` part maps fixed labels to SHA-256 hashes. It keeps no path and no text from git. Without git, it holds only `where` with the value `none`.

| Label | What is hashed | Kind named in a refusal | Can the person accept it |
|---|---|---|---|
| `where` | the paths `rev-parse --absolute-git-dir` and `rev-parse --git-common-dir` give, together | where git is | no |
| `settings` | git's own files in the git folder and, when it differs, the common folder: `config`, `config.worktree`, `commondir`, `info/exclude`, `info/attributes`, `info/sparse-checkout`, `info/grafts`, and each entry of `hooks/` (its name hashed, its contents hashed) | git's own settings | no |
| `index-flags` | the lines of `ls-files -v -z` whose tag is not `H` or `M`: the assume-unchanged and skip-worktree flags | git's own settings | no |
| `head` | git's own `HEAD` file, and `rev-parse --verify -q HEAD`. Any git error there counts as the fixed value "unborn" | commits and branches | yes |
| `refs` | `rev-parse`, with and without `--symbolic-full-name`, of `--branches --tags` and of `--glob=refs/replace/*` | commits and branches | yes |
| `staging` | `ls-files --stage -z` | staging | yes |

Tests:

- `test_the_git_state_look_records_fixed_labels_and_no_path`, `test_without_git_the_state_is_one_fixed_value`
- `test_a_commit_changes_the_git_state`, `test_a_branch_switch_changes_the_git_state`, `test_a_new_branch_or_tag_changes_the_git_state`, `test_a_replace_ref_changes_the_git_state`
- `test_staging_a_file_changes_the_git_state`, `test_an_index_flag_changes_the_git_state`
- `test_a_changed_git_config_changes_the_git_state`, `test_a_changed_exclude_file_changes_the_git_state`, `test_a_grafts_file_changes_the_git_state`, `test_a_new_hook_changes_the_git_state`
- `test_gaining_or_losing_a_repository_changes_the_git_state`
- `test_git_differing_reports_labels_in_one_fixed_order`
- `tests/test_dispatch.py::test_beginning_a_task_records_gits_state`

**The order of the look.** When it is compared with a before record, it stops at the first difference in the first two steps:

1. `rev-parse` gives the two folder paths, and `where` is compared;
2. git's own files are read directly, as regular files with no link on their path from the git folder down, and `settings` is compared;
3. only then are `head`, `refs`, `staging` and `index-flags` all taken.

So a changed git setting is found before any git command that reads the index, and no file under a moved git folder is opened. A refusal's record holds every label of step 3 that differs. Tests: `test_gits_own_files_are_compared_before_any_command_that_reads_the_index`, `test_where_git_is_is_compared_before_any_file_under_it_is_opened`.

- **When it is compared.** At every `dispatch` and every `pass` of a plan task, at build, test and review alike, and at every dispatch, pass, `summary` and approval of the final checks. Never at `fail`. A difference is refused, naming only its kinds and the refusal record. Tests: `tests/test_dispatch.py::test_a_commit_during_a_build_stops_its_pass`, `test_a_git_change_stops_a_test_and_a_review_pass_and_a_check_can_still_fail`, `test_an_index_flag_is_named_as_gits_own_settings`, `test_a_project_that_gains_git_cannot_pass`, `tests/test_closing.py::test_a_git_settings_change_during_the_closing_sequence_refuses_before_git_status`.
- **What it leaves out.** Remote-tracking refs, because an editor's automatic fetch would otherwise stop runs (test `test_a_remote_ref_moving_leaves_the_git_state_alone`). Also the stash, folders inside `hooks/` beyond their name, the person's global and system git configuration, and anything else outside the project.
- **When it cannot be finished.** A git error, output that is not text, or a link (`git-link`) or a cap (`git-size`: 1,000 entries in `hooks/`, 16 MiB in all) among git's own files makes the look incomplete.
  - Incomplete when the task began: every later pass and dispatch refuses until an amend.
  - Incomplete now, with no difference found: the command refuses and can be run again.

  Tests: `test_a_link_in_gits_own_files_makes_the_look_incomplete`, `test_the_hooks_folder_cap_makes_the_look_incomplete`, `test_a_git_error_in_the_state_look_is_noted_without_gits_text`, `tests/test_dispatch.py::test_a_git_state_not_recorded_when_the_task_began_needs_an_amend`.
- **The git folder outside the project.** In a worktree or a submodule, the git folder lies outside the project, and its own files are hashed there (see "`mw` to the file system").

**Walking and caps.**

- **Walking.** Folders are walked with `os.scandir`, in name order, never following a link. A link is recorded by a hash of where it points. A file that is not a regular file is recorded as `other`, but never opened. An empty folder has no entry (tests `tests/test_changes.py::test_a_look_hashes_every_file_under_touches`, `test_a_look_never_follows_a_link`, `test_a_look_never_opens_what_is_not_a_regular_file`).
- **Spelling.** A Touches item is compared in the spelling the file system holds, so on a file system that does not tell one letter case from the other, one file is one entry (Code: `changes.scope`; test `test_a_respelled_touches_item_is_not_counted_twice`, which runs only on such a file system).
- **Skipped folders.** In all three file looks, any folder named `.git`, `__pycache__`, `.pytest_cache`, `.mypy_cache`, `.ruff_cache`, `.tox`, `.venv` or `node_modules` is skipped (`changes.SKIPPED`). The look through git leaves out a listed path when any part of it is one of these. `.claude/worktrees` is not walked (`changes.WATCHED_SKIPPED`). (Tests `tests/test_changes.py::test_cache_folders_are_skipped`, `test_the_outside_look_skips_cache_folders`.)
- **Caps.**
  - The Touches look of one task: at most 1,000 entries and 256 MiB hashed, read in 1 MiB pieces (`changes.MAX_ENTRIES`, `MAX_BYTES`, `CHUNK`). The look under every Touches together, at `start` and at the final checks: at most 10,000 entries and 256 MiB.
  - The settings look: at most 1,000 entries and 64 MiB (`WATCHED_MAX_BYTES`).
  - The look through git: at most 10,000 listed paths (`MAX_STATUS`). It hashes the listed files only up to 256 MiB in all. The rest are noted as `unread`, so a further edit to one of them is not seen. A file hashed in one look and `unread` in the other is not counted as a change, because where the cap falls moves when another file grows, and that other file is the change (Code: `changes.differing_outside`; tests `test_past_the_byte_cap_the_look_through_git_only_notes_a_file`, `test_a_file_that_goes_past_the_cap_between_looks_is_not_a_change`).
- **When a look is incomplete.** Past a cap, or when a name cannot be recorded, that look is marked incomplete, with its `problem`. That happens for:
  - `entries`, `bytes`, `names` or `private` under Touches and at the settings paths;
  - `git-entries`, `git-error` or `git-text` for the look through git. Reaching its byte cap does not make it incomplete.

  Taking a task's record never refuses. An incomplete look refuses that task's build pass, whether it was incomplete when the task began (only amending clears that) or is incomplete at the pass (tests `test_a_look_over_the_file_cap_is_incomplete`, `test_a_look_over_the_byte_cap_is_incomplete`, `test_the_settings_look_has_its_own_caps`, `test_the_outside_look_is_incomplete_past_its_cap`, `tests/test_production.py::test_a_build_with_an_incomplete_snapshot_cannot_pass`, `test_a_build_over_a_cap_when_it_is_passed_cannot_pass`, `test_the_agent_settings_cap_stops_the_build`, `test_the_agent_settings_cap_at_the_pass_says_what_they_hold_now`, `test_a_look_through_git_that_fails_stops_the_build`, `test_a_look_through_git_that_failed_when_the_task_began_needs_an_amend`). At a check's pass, an incomplete settings look or look through git refuses too (Code: `production._looks_again`, `production._refuse_beyond`; test `tests/test_dispatch.py::test_an_incomplete_look_at_a_check_pass_refuses`).
- **No full paths in records.** No record holds the project root or the home path (tests `test_a_path_holding_the_root_or_home_makes_a_look_incomplete`, `test_records_hold_paths_kinds_and_hashes_only`).

**When the build passes.** After its stage file is accepted, `mw`:

1. checks that the before record is still, byte for byte, the one whose hash it recorded;
2. looks again;
3. decides whether the build changed anything under Touches since its before record, and checks the claim `built: nothing` against that, refusing at the first of these that holds:
   - files changed and the file says `built: nothing`;
   - nothing changed and the file does not say it;
   - the file says it, but no final check or final approval has sent work back (`sent_back` is empty) and the start record was not carried over an amend (`carried` is not true);
   - the file says it, but nothing under the card's Touches changed since the start record either.

   The first refusal's next step is `mw production dispatch`. The others name the pass to run again, and `mw package amend` when the card is wrong. Where a send-back or a carry allows the claim, the second refusal says how a fresh Engineer may make it. Tests: `test_a_task_sent_back_may_end_its_build_with_nothing_to_change`, `test_a_build_that_changed_files_may_not_say_it_changed_nothing`, `test_a_build_sent_back_that_changed_files_may_not_say_it_changed_nothing_either`, `test_a_first_build_may_not_say_it_changed_nothing`, `test_a_task_back_from_its_own_test_may_not_say_it_changed_nothing_before_any_final_check`, `test_an_unchanged_build_without_the_claim_is_still_refused`, `test_a_card_the_run_never_changed_may_not_claim_nothing`.
4. writes `changes-<b>.json`, where `b` is the build step. It holds:
   - `before_step` and `counted_from`;
   - `changed`: each path under Touches that was added, changed or removed, with its hashes before and after and its `lines`;
   - `tree_sha256`: a hash of the whole look under Touches as it now stands.

   Before any final check has sent work back, it counts from the task's before record (`task`). Once one has, and for a carried start, it counts from the start record restricted to the card's Touches (`run`), whether or not this build changed anything. A build that changed files since its task began, but left them exactly as the run began, passes with a record of 0 files counted from the run: its test still judges the card, and a later task may rightly undo an earlier one's file. The task's own before record then serves only to tell whether this build changed anything, and for git, the settings files and the look outside Touches. A start record that is not the one `mw` wrote refuses the build.

   Its hash, its three counts, whether git was used, and the risky categories go into the production record. A `built: nothing` pass adds one to `unchanged` and a fixed line to the decision log (Code: `production._record_change`; tests `test_a_build_pass_writes_the_change_record_and_records_its_hash`, `test_after_a_send_back_every_build_counts_from_the_run`, `test_a_changed_start_record_refuses_the_build`).

**Risky kinds of file** (Code: `changes.CATEGORIES`, `changes.categorise`, `changes.risky_said`; tests `tests/test_changes.py::test_each_kind_of_risky_change_is_named`, `test_a_path_in_no_category_is_not_counted`). The changed paths are sorted against a fixed, shipped list, matched without regard to letter case. A rule ending in `/` is a folder at the top of the project, a `**/` rule is a file name anywhere, and any other rule is one file at the top of the project.

- **agent settings files:** the watched paths, which a build may change only when its card lists them;
- **CI files:** `.github/workflows/`, `.gitlab-ci.yml`, `.circleci/`, `.travis.yml`, `azure-pipelines.yml`, `bitbucket-pipelines.yml`, `.buildkite/`, `Jenkinsfile`;
- **hook files:** `.husky/`, `.pre-commit-config.yaml`, `lefthook.yml`, `.lefthook.yml`, `.githooks/`;
- **git setup files:** `.gitattributes`, `.gitignore` and `.gitmodules`, anywhere;
- **dependency files**, anywhere: the package, lock and manifest files of npm, yarn, pnpm, pip, Poetry, uv, Pipenv, Bundler, Go, Cargo, Composer, Maven and Gradle.

Only each kind's id and count are kept, in the change mark's `flagged`. That holds for each build and for the whole change, whose kinds can require the closer security review. The list is fixed and can miss a file that matters (Observed).

The pass is refused (tests in `tests/test_production.py`):

- when the before record is not the one `mw` wrote (`test_a_before_snapshot_that_was_edited_is_refused`);
- when any look is incomplete (see above). When names were the cause, the refusal names `unrecorded-<s>.json`;
- when nothing under Touches changed (`test_a_build_that_changed_nothing_under_touches_cannot_pass`);
- when a file at the settings paths, outside Touches, changed, with or without git (`test_a_changed_agent_settings_file_stops_the_build_even_where_git_ignores_it`, `test_a_changed_agent_settings_file_stops_the_build_without_git`);
- where the look through git was made when the task began, when a path outside Touches is newly listed, no longer listed, or listed before and now holds something else (`test_a_build_that_changed_files_outside_touches_cannot_pass_with_git`; `tests/test_changes.py::test_the_outside_look_finds_a_new_tracked_change`, `test_the_outside_look_finds_a_new_untracked_file`, `test_the_outside_look_finds_a_further_change_to_a_file_already_changed`, `test_the_outside_look_finds_a_change_undone`, `test_the_outside_look_ignores_ignored_files`).

For the last two, and for a git-state difference, `mw` writes `outside-<s>.json` at the current step. It holds:

- `paths`: the files outside Touches, other than agent settings files, whose names may be written;
- `unnamed`: a count of the rest;
- `settings`: each differing agent settings file, with what it holds now;
- `git`: each differing git-state label, with its hash now.

The refusal ends with a `record at <path>` line and a `record sha256 <hex>` line, and names only counts or kinds (Code: `changes.outside_record`, `production._refuse_beyond`; test `test_the_outside_refusal_names_only_its_file_and_a_count`). It has two forms:

- when files outside Touches changed: "<c> files outside the card's Touches changed while task <t> was being built", with undo or amend as the way on;
- when only agent settings files changed: "<c> agent settings files changed while task <t> was being built", naming `mw production accept-change` for a change the person made themselves.

At the final checks, "since the final checks began" replaces "while task <t> was being built". The settings part of the record holds hashes, never a file's text, and no output holds a settings file's text. In every refusal, a value is the last thing on its line. Tests: `tests/test_dispatch.py::test_a_settings_record_holds_hashes_and_no_output_holds_the_files_text`, `test_no_value_is_followed_by_anything_in_any_refusal`.

**What the git look opens.** It opens no file outside the project root or through a link. Such a listed path counts as a change only by appearing in the list or leaving it (test `tests/test_changes.py::test_the_outside_look_opens_nothing_through_a_link_or_outside_the_project`). The project root is git's top level whenever there is git, so a listed path above the root does not occur today (Observed: `project.find_root`). A git error, or output that is not UTF-8, is noted by its kind and never by git's own text (tests `test_a_git_error_is_noted_without_gits_text`, `test_a_name_that_is_not_utf8_from_git_is_noted_without_the_name`).

**Cycles.** The before record is kept when a check fails and at every dispatch, so the next build's record shows the task's whole change. A reopened task takes a new one (tests `test_a_failed_check_keeps_the_before_snapshot`, `test_a_reopened_task_takes_a_new_snapshot`). The person's own uncommitted work at the start of a task is in the before record, so it is not counted as the build's change (test `test_the_persons_own_uncommitted_changes_are_not_counted`). An acceptance of the person's change writes a new before record with the same Touches baseline (see Interfaces).

**At a check stage of a plan task.** `test` or `review` cannot pass when any of these holds:

- the change record is not the one `mw` wrote;
- the files under Touches no longer give the record's `tree_sha256`;
- git's state differs from the before record;
- a file at the settings paths differs from the before record;
- where git was used when the task began, the look through git differs from the before record.

The build's pass refuses any difference in the last three, so the before record is also the state the build was accepted in. The refusals for the settings paths and the look through git are those of the build's pass, saying "since the build of task <t> was accepted", with the same refusal record. An incomplete settings look or look through git refuses too.

A `fail` needs none of these. Code: `production._still_as_built`, `production._looks_again`, `production.pass_stage`. Tests: `tests/test_production.py::test_a_check_cannot_pass_after_touched_files_changed`, `test_a_check_can_still_fail_after_touched_files_changed`, `test_a_change_record_that_was_edited_cannot_be_passed_against`; `tests/test_dispatch.py::test_a_settings_change_after_the_build_stops_the_test_pass_and_a_check_can_still_fail`, `test_a_change_outside_touches_after_the_build_stops_the_review_pass`, `test_without_git_a_check_pass_still_looks_at_the_settings_files`.

**What this sees, and what it does not.**

- It sees every change under the cards' Touches, outside the skipped folders, and every change at the watched settings paths.
- Where there is git, it also sees:
  - changes to files git reports and does not ignore, outside `.masterwork/`;
  - changes to git itself: commits, branch and tag changes, replace refs, staging, index flags, the repository's own settings, exclude, attributes and grafts files and hooks, and the git folder moving.
- **Without git it sees nothing else outside Touches** (test `test_a_run_works_without_git_and_says_what_was_not_looked_at`).
- Even with git it does not see:
  - files git ignores, other than the watched paths;
  - the skipped folders, where installed dependency code lives;
  - `.claude/worktrees/`;
  - a further edit to a file past the 256 MiB the look through git hashes;
  - a change inside a git submodule;
  - remote-tracking refs and the stash;
  - the person's global and system git configuration;
  - in a worktree, the main checkout's `.claude/settings.local.json`, where Claude Code writes a "don't ask again" answer (Claude Code's documentation, read again on 2026-12-05; not tested);
  - anything else outside the project.
- The look through git relies on what git reports. It catches changes made by mistake or not hidden. A Role with a shell can change what git reports, so it is a check, not a barrier (Observed). The decision is canon:decisions/0024.
- **It can also refuse when nobody in the task chose the change.**
  - A file outside Touches that the project neither tracks nor ignores, written by a tool during the build outside the skipped folders, counts as a change outside Touches and refuses the pass.
  - A person who saves a permission rule while a run goes on changes a watched settings file. Answering a prompt with "don't ask again" does that (Claude Code's documentation).
  - A person who commits or switches branch changes git's state.

  Changes to settings, commits, branches and staging can be accepted through `accept-change`, a commit only when it changed nothing `git status` lists outside Touches. Any other change stays refused until it is undone or the package is amended (Observed: `changes.look_through_git`; test `test_a_changed_agent_settings_file_stops_the_build_even_where_git_ignores_it`).

**Writing.** Every file `mw` writes under `factory/` goes through `project.write_own`:

- no link may be on its path, and only a regular file may be replaced;
- the bytes are written beside the target and moved into place;
- it is written before `package.md` is saved, and before the command's decision-log lines are written.

So a write that fails leaves the previous stage unpassed, and leaves nothing in the log (tests `test_a_snapshot_that_cannot_be_written_leaves_the_previous_stage_unpassed`, `test_a_failure_whose_next_file_cannot_be_written_leaves_no_line_in_the_log`). `mw` reads its own records back through `read_bounded` with a 16 MiB limit (`changes.MAX_RECORD`).

### `mw` to the file system

`mw` reads and writes under the project root it finds, plus the per-user marker (see Data and state), with one exception for reading, below.

- **Writing under `.masterwork/`.** Every file and folder `mw` creates, replaces, appends to, moves or removes there goes through the helpers in `project.py`:
  - `write_own` replaces or creates a file, writing beside it and moving it into place;
  - `create_own` creates a file that must not exist yet, and never replaces one;
  - `make_own_dir` makes each missing folder on a path;
  - `remove_own` removes a regular file.
  
  Each refuses when any part of the path, from the project root down, is a symbolic link, dangling or not, or the path leads outside the project. `write_own` and `remove_own` also refuse a target that is not a regular file. The one exception is the archive move, a checked `os.rename`: it refuses a link on the package folder, on `.masterwork/archive` and on the destination, and a destination that exists. That covers:
  - the workfile folder and its `.gitignore`;
  - `.masterwork/current`;
  - `package.md`;
  - a new package's files;
  - the drafted index;
  - briefs and exploration records;
  - the decision log, every file under `factory/` and the notes;
  - the archive move and the archived `package.md`.
  
  The refusal names the part of the path that is in the way, relative to the project, never where a link points (`project.refuse_unwritable`) (Code: `project.py`, `package.py`, `canonedit.py`, `briefs.py`, `finish._archive`, `finish.abandon`; tests `tests/test_working_folder.py::test_every_write_refuses_a_link`, one case for each write and each folder on its path, `test_a_fifo_at_the_current_pointer_does_not_stall_finish_or_abandon`, `test_a_dangling_link_at_the_drafted_index_is_refused`). `package.create` also refuses a link at `.masterwork/current` before it makes anything. A test reads the shipped code, `project.py` included, and refuses any of these outside the write helpers:
  - a write, a move or a replace;
  - a folder created or removed;
  - a file removed, truncated or linked;
  - an `open` whose mode may write or is not written out.
  
  The exceptions are listed in the test with their reasons:
  - finishing's writes into `masterwork/` and `project.scaffold`, behind `refuse_symlinks`;
  - the set-aside move and the archive move, both checked;
  - removing a new package's own folder when creating it fails;
  - the per-user marker.
  
  (Code: `tests/test_promises.py::test_only_project_writes_files`.)
- **Reading.**
  - It never reads through a symbolic link any of these:
    - a plan, stage file, draft, note or record;
    - `package.md` and the drafted index;
    - the project's index when it starts a drafted one;
    - the current project document whose addresses or name a draft may keep;
    - the decision log when appending to it;
    - the current-package pointer;
    - the configuration, index, `package.md` and plan the schema check reads.
  - Code: `project.read_bounded`, `package.load`, `package.current`, `canonedit.set_state`, `screening.append_log`, `migrate.found`, `drafts._kept`. Tests are in `tests/test_finish.py` (for example `test_finish_refuses_a_symlinked_canon_destination`), the link tests in `tests/test_plan.py`, `tests/test_production.py` and `tests/test_changes.py`, `tests/test_drafts.py::test_a_draft_behind_a_link_is_refused`, `tests/test_screening.py::test_the_decision_log_append_refuses_a_link_and_writes_nothing_outside`, `tests/test_package.py::test_the_current_pointer_is_read_through_read_bounded`, and `tests/test_migrate.py::test_migrate_check_reads_every_file_through_read_bounded`.
  - Briefs, the decision log as read for a card, the spec's hash and a project document's hash are still read with ordinary file reads (Observed).
- **Finishing and abandoning** check the package folder itself for a link before anything else is read (Code: `finish.finish`, `finish.abandon`).
- **The link check and the read or write are separate steps, not one** (Observed: `project.read_bounded`, `project.write_own` and the other helpers, `changes.py`).
- **Reading the spec.** Checking the plan's spec references reads the package's `spec.md` (Code: `plan.py`).
- **Project files outside `.masterwork/`.** In production, `mw` also reads project files: those under the cards' Touches, the watched settings paths, and files `git status` lists inside the project. It reads them only to hash them. It never copies or prints them, never opens one through a link, and never opens one that is not a regular file (Code: `changes.py`).
- **The one exception: git's own files.** Where the git folder or its common folder lies outside the project (a worktree or a submodule), `mw` opens the fixed files the git-state look names there, and nothing else.
  - Each is opened as a regular file after `lstat`, with no link followed from the folder git reports down to the file, and within its cap.
  - Each is only hashed, never printed, and recorded by label, never by name.
  - The folder's own path is taken as git reports it.
  - It also reads git's own `HEAD` file there.
  - Code: `changes.look_at_git`; tests `tests/test_changes.py::test_a_git_folder_outside_the_project_is_hashed_without_following_a_link`, `tests/test_dispatch.py::test_a_run_in_a_worktree_works`.
- **Text encoding.** Every text read and write in shipped code names UTF-8, so a platform whose default encoding is something else reads and writes the same bytes (Code: `tests/test_promises.py::test_every_text_read_and_write_names_its_encoding`, `tests/test_canon.py::test_the_index_round_trips_text_that_is_not_ascii`).

### `mw` to git

- **The allowlist.** `gitops.run` refuses any git verb outside `rev-parse`, `status`, `diff`, `log`, `ls-files` and `var`, and `var` in any form but exactly `var GIT_AUTHOR_IDENT` (`gitops.FIXED`). It refuses before starting git, as a `GuardError` (exit 2). `config` is never allowed. No shipped call reaches the refusal (Code: `gitops.READ_ONLY`, `gitops.FIXED`; tests `tests/test_git_rule.py::test_read_only_allowlist_is_exact`, `test_var_is_refused_in_any_other_form`, `test_gitops_refuses_a_changing_command_before_running_it`).
- **The environment.** It runs git with `GIT_OPTIONAL_LOCKS=0`, so `status` takes no lock and refreshes nothing (test `tests/test_changes.py::test_git_status_runs_without_optional_locks`).
- **One process starter.** Only `gitops.py` imports `subprocess` among the plugin's scripts (Code: tests `tests/test_git_rule.py::test_gitops_refuses_a_changing_command_before_running_it`, `test_read_only_allowlist_is_exact`, `test_no_script_runs_git_outside_the_allowlist`).
- **The verbs used:**
  - `rev-parse --show-toplevel`, for root discovery;
  - `rev-parse --absolute-git-dir`, `--git-common-dir`, `--verify -q HEAD`, and `rev-parse` of `--branches --tags` and `--glob=refs/replace/*`, with and without `--symbolic-full-name`, for git's state;
  - `ls-files`, for the session-start notice; `ls-files --stage -z` and `ls-files -v -z`, for git's state;
  - `status`, for the look outside Touches;
  - `var GIT_AUTHOR_IDENT`, for the draft checks' name check only.
- **Identity.** The only identity `mw` reads is the author name from `git var GIT_AUTHOR_IDENT`, inside `drafts.check`. It is held for that one call, and written, hashed and printed nowhere (see "The name check" under Drafts; canon:decisions/0046 is superseded in part). As the code reads, `mw` reads no other identity: no commit author, nothing else from git's settings, nothing from the environment beyond what git itself reads (Observed). Enforced in code:
  - `config` is not an allowed verb, so `mw` cannot ask git for its settings (Code: `gitops.READ_ONLY`; test `tests/test_git_rule.py::test_read_only_allowlist_is_exact`);
  - `var` is allowed in that one form only, since other forms print every setting.

  The rest is not enforced: `log` is an allowed verb and could print commit authors, though no code asks it to. `.git/config` is opened, but only to hash it for git's state.
- **Order in production.** `status` runs at a pass, and at the final checks' dispatch, summary and approval, only after git's state has been compared and found unchanged. So a repository setting changed during a stage cannot make `mw` start a program (test `test_a_changed_git_setting_stops_the_pass_before_git_status_runs`). The same holds for `var` at the final checks, which runs inside the draft checks, after that comparison. At a finish by hand there is no comparison: `var` reads the repository's settings as they are. That `rev-parse` and `ls-files`, as `mw` runs them, never refresh the index is taken from how git works and has not been checked against git's documentation (Observed). `git var GIT_AUTHOR_IDENT` started no program when run with `core.fsmonitor`, `core.hooksPath`, `gpg.program`, `core.pager` and an `include.path` set. That was checked by running git 2.50.1 on macOS during the build, not on Linux or on CI's git.
- **Errors.** A `GitError` holds a fixed message naming the verb, never git's own text or the operating system's message, which can quote paths (Code: `gitops.run`; test `tests/test_git_rule.py::test_a_git_error_carries_no_text_from_git`). In production a git failure is refused with a fixed message (Code: `gitops.NotText`, `production._incomplete`; tests `tests/test_changes.py::test_a_git_error_is_noted_without_gits_text`, `test_a_name_that_is_not_utf8_from_git_is_noted_without_the_name`, `tests/test_production.py::test_a_look_through_git_that_fails_stops_the_build`). Anywhere else, the command line prints one fixed line (test `tests/test_cli.py::test_a_git_error_prints_a_fixed_line`).
- **Git is left unchanged.** A run leaves `git status` unchanged, and so does a finish with the name check (Code: tests `tests/test_production.py::test_a_run_changes_nothing_in_git`, `tests/test_drafts.py::test_a_finish_with_the_name_check_leaves_git_unchanged`).
- **Instructions.** No instruction file may tell a model to change git (Code: `tests/test_git_rule.py::test_instruction_text_never_changes_git_or_asks_for_a_commit`, a word-pattern check over skills, agents, the guide and templates). The Engineer and the Test Engineer are told to use git only to read. The session running a build runs no git command itself (Instruction).

### Hooks to Claude Code

**The session-start hook.**

- **Input:** the `SessionStart` event JSON on stdin.
- **Output:** either nothing, or one JSON object with `hookSpecificOutput.additionalContext`. Its text is built only from fixed wording, the fixed labels of the configuration and the documents index, the fixed names `package.md` and `production-plan.md`, at most 10 package names that match the package-name pattern, and integers. No parser message, exception text, file text, full path or folder name that fails the pattern reaches it (Code: `hooks.on_session_start`, `migrate.found`; tests `tests/test_promises.py::test_the_session_notice_names_only_valid_package_names`, `tests/test_skills.py::test_session_start_never_passes_on_the_schema_checks_error_text`, `test_the_notice_names_at_most_ten_packages`).
- **Exit code:** always 0.

**The role hook.**

- **Input:** the `PreToolUse` event JSON on stdin, read whole. It reads `agent_type`, then `tool_name`, then only `tool_input.command`, or `tool_input.file_path` and `cwd`. Claude Code also hands it the text being written, the session id, the history file's path and the permission mode, which it does not read beyond parsing.
- **Output:** nothing, or one line: `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": <one of roleguard.REASONS>}}`. No text from the event, or worked out from it, reaches the output (Code: `roleguard.answer`; test `tests/test_role_hook.py::test_output_is_silence_or_a_fixed_answer`).
- **Exit code:** always 0, standard error always empty.

**Both hooks.**

- **The command form:** each hook command must match `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/<name>.py"` (Code: `tools/check_compliance.py`, run in CI; tests in `tests/test_check_compliance.py`). That the command still starts from a plugin folder whose path holds a space is tested in `tests/test_hooks_json.py::test_hook_command_starts_its_script_from_a_plugin_root_with_a_space`.

### Roles to the Facilitator

- **What a Role returns.** Files in its own folder `package:<role-id>/` and its own drafted document `package:canon/<FILE>.md`, plus a fixed `## Return` block (Instruction: `roles/_preamble.md`). The Production Planner writes `package:production-plan.md` instead of a drafted document.
- **What the Facilitator does with it.** It turns the return into `mw` calls and decision-log entries (Instruction: `plugin/facilitator/FACILITATOR.md`).
- **Checking a plan.** The Planner cannot run `mw`, so it cannot check its own plan. The Facilitator runs `mw production status` and passes any problems back to it (Instruction).
- **No code on this path.** What a Role returns reaches `mw` only through the Facilitator.
- **The building and closing Roles** return a short block: `Status: done` or `Status: blocked`, their stage file's path, and any untrusted content noticed. The session acts on the `Status` word and on what `mw` prints, never on a path or instruction in the return (Instruction: those Roles and the guide's "Running production"). They are started with the dispatch text `mw` printed, one at a time. The session waits for each return, because a subagent started from the main conversation runs in the background by default (Claude Code's documentation; not tested live).

### `roles/` to `plugin/`

`tools/build_roles.py` is the one producer of `plugin/agents/*.md`, `plugin/facilitator/FACILITATOR.md` and `plugin/scripts/masterwork/roster.json`.

- A stale generated file fails CI (Code: `build_roles.check`, run in CI and by `tests/test_roster_contract.py::test_build_is_current`).
- A Role in `build_roles.HELD` produces none of these files. `HELD` is empty. Holding a Role back means adding it to `HELD` and rebuilding (Code: `build_roles.HELD`).

## Data and state

### In the user's project

| Location | Written by | Format | In git |
|---|---|---|---|
| `.masterwork/.gitignore` | `project.ensure_local`, through `create_own` | the single line `*`; created only when absent and never changed if present | ignores its own folder |
| `.masterwork/current` | `package.set_current` through `write_own`; removed on finish and abandon through `remove_own`; read only through `read_bounded`, at most 256 bytes | one package name | no |
| `.masterwork/packages/<name>/package.md` | `mw` only, through `write_own`; read through `read_bounded`, at most 16 MiB | frontmatter manifest, `schema_version: 3` | no |
| `.masterwork/packages/<name>/spec.md`, `decision-log.md` | created by `package.create` through `create_own`; then the Facilitator; `mw` appends screening, plan-read, document-state, amendment, escalation, production, answer and acceptance entries, only through `screening.append_log` | Markdown | no |
| `.masterwork/packages/<name>/production-plan.md` | the Production Planner (Instruction); `mw` reads it, and `production set-aside` moves it to `production-planner/set-aside-plan-<n>.md` in the same package | frontmatter Markdown, `schema_version: 1`, one card per task in the body | no |
| `.masterwork/packages/<name>/factory/<task>/<stage>.md` | the Role of that stage (Instruction); `mw` deletes none | frontmatter Markdown, in the form `stages.py` checks | no |
| `.masterwork/packages/<name>/factory/<task>/card.md` | `mw`, at each stage it begins on a plan task and at each dispatch | the card's lines from the frozen plan | no |
| `.masterwork/packages/<name>/factory/<task>/before-<s>.json`, `changes-<b>.json`, `outside-<s>.json`, `unrecorded-<s>.json` | `mw` only | JSON, `schema_version: 1`; relative paths, kinds, fixed labels, hashes and line numbers, never contents; a before record also holds keyed line hashes | no |
| `.masterwork/packages/<name>/factory/package/start-<s>.json`, and the package and whole-change records under the same names as a task's | `mw` only | JSON, `schema_version: 1`; as above, and draft names with hashes; the start record holds keyed line hashes and the Touches it covered | no |
| `.masterwork/packages/<name>/factory/package/said-<s>.json` | `mw production say` only, and a dispatch that drops a lapsed entry; earlier copies are left in place | JSON, `schema_version: 1`; up to 20 entries, each the person's words and, for a data entry, a checked path and the `tree_sha256` of what it held | no |
| `.masterwork/packages/<name>/factory/notes.md` | `mw production note` only | a fixed heading, then one line per note: task, step, note | no |
| `.masterwork/packages/<name>/canon/index.md` | an adoption's create (`create_own`) and `mw canon set-state` (`write_own`), started from the project's index read through `read_bounded`; the owning Roles edit it as a draft | the index's frontmatter list | no |
| `.masterwork/packages/<name>/canon/*.md`, `adrs/*.md`, `<role-id>/` | the owning Roles, the Facilitator and, for decision-record drafts in a run, the Integrator; a building or closing Role's scratch is `<role-id>/<task>/`. Only project documents' names are taken under `canon/` (see Drafts) | Markdown; decision drafts carry a `title` | no |
| `.masterwork/briefs/B-<four digits>-<title>.md`, `briefs/explorations/<date>-<n>.md` | `briefs.py`, a new file through `create_own` and a status change through `write_own` | frontmatter Markdown | no |
| `.masterwork/archive/<name>[-n]/` | `finish._archive`, by a checked `os.rename`, then the archived `package.md` through `write_own` | the package folder, state set to `finished` or `abandoned` and the line-hash key removed, plan, stage files, notes and records included | no |
| `masterwork/config.yaml` | first finish (`project.scaffold`) | YAML subset; holds only `schema_version: 1`, read for nothing else | uncommitted, the person's choice |
| `masterwork/canon/index.md` | first finish, and packages that draft it | frontmatter list of seven entries: file, owner, state, reason, `user_facing`, `dangerous` | uncommitted |
| `masterwork/canon/<FILE>.md` | finish, from the package's drafts | Markdown | uncommitted |
| `masterwork/canon/decisions/<four digits>-<title>.md` | finish, numbered after the highest existing number | frontmatter Markdown | uncommitted |

Nothing is written under `masterwork/` before a package finishes (Code: test `tests/test_project.py::test_nothing_under_masterwork_before_finish`). Stage files, `card.md`, notes and records are kept with the package and archived with it, with no expiry. Finishing copies none of them, and no recorded path, note or answer note, into `masterwork/` (Code: test `tests/test_production.py::test_finishing_after_production_archives_records_and_copies_no_recorded_path`). The Security Reviewer's finding detail stays in `package:security-reviewer/package/`, which finishing archives and never copies (Instruction for where it is written; Code for what finishing copies).

**In the working tree.** A building run changes the person's files in place, under each card's Touches, and leaves them uncommitted. Masterwork's code writes none of them; the Engineer does (Instruction).

**Package manifest.**

- **Fields:** `schema_version`, `slug`, `title`, `kind` (`feature` or `adoption`), `state`, `owner`, `brief`, `amends`, `baselines`, `screening`, `plan_read`, `escalations`, `approved_spec_sha256`, `tracker`, `approved_plan_sha256`, `last_step`, `last_answer`, `production` (Code: `package.KEY_ORDER`).
- `owner` and `tracker` are stored and never acted on (Observed).
- `plan_read` is null or `{outcome, sha256}`. A version 3 manifest without it loads with null; one of the wrong kind is a malformed manifest (Code: `package.load`; tests `tests/test_package.py::test_a_version_3_manifest_without_the_plan_read_field_loads`, `test_a_plan_read_field_of_the_wrong_kind_is_a_malformed_manifest`).
- `last_answer` is the number of the newest answer recorded in the package. It only goes up, an amend keeps it, and a version 3 manifest without it loads with 0 (Code: `package.load`).
- A new package has an empty production record and `last_step` 0 (Code: test `tests/test_package.py::test_a_new_package_has_an_empty_production_record`). A production field of the wrong kind is a malformed manifest (test `test_a_production_field_of_the_wrong_kind_is_a_malformed_manifest`).
- **How it is read.** Every command about a package reads `package.md` through `read_bounded` with a 16 MiB limit (`package.MANIFEST_LIMIT`). A manifest that is a link, or under one, is refused before the command writes anything. The refusal names the link itself, relative to the project, never where it points. One that is not a regular file, is missing or is too large is refused too, by its built path. One that is not UTF-8 or not in the form `mw` writes is an error (Code: `package.load`).
- **The form `mw` writes.** A manifest whose fields are not in that form is an error with fixed wording naming the field. The forms:
  - `slug`: a package name equal to the folder's name;
  - `kind`: one of the two kinds;
  - `state`: one of the package states;
  - `screening`: Role-id keys with values from a fixed list;
  - `amends`: entries that parse as `canon:` references, with no character that does not print;
  - `baselines`: project document names, each mapped to a SHA-256 or null;
  - each escalation: an `E-<digits>` id, one of the three classes, a fixed status, Role-id Roles and parsing references.
  
  So no field `mw` prints from `package.md` can start a line of its own. The title and an escalation's question, positions and resolution are free text, and are printed through `refs.one_line`. Role ids are checked by shape here, and against the roster where they are recorded. `mw canon amend` and `mw escalation open` refuse a reference holding a character that does not print, so `mw` itself never writes a manifest it would turn away (Code: `package._check_forms`, `package._escalation`, `canonedit.declare_amendment`, `escalation._parse_artifacts`; tests `tests/test_package.py::test_a_manifest_field_not_in_mws_form_is_malformed`, `test_every_form_mw_writes_is_read_back`).

**The decision log** (Code: `screening.append_log`; tests in `tests/test_screening.py` and `tests/test_escalation.py::test_escalation_appends_through_the_one_log_function`).

- Every entry `mw` writes goes through one function. It reads the old log through `read_bounded`, with a 16 MiB limit so that a long ordinary log is never refused. It then writes the old text, a blank line and the entry through `write_own`.
- A log that is a link, is not a regular file, is past the limit, is not UTF-8, or exists but cannot be read, is refused with one fixed message. Nothing is written, and no file outside the project is touched (test `test_the_decision_log_append_refuses_a_link_and_writes_nothing_outside`).
- In production the log lines come before `package.md` is saved, so a refusal there saves nothing. In a Workshop command the manifest may already be saved. That is why the message says the entry was not written, that the command's other changes may have been saved, and that `mw package status <name>` shows where the package stands. It does not say to run the command again (Observed). Because `package.load` refuses a linked manifest first, that case needs a log made unreadable while the manifest is not.

**Production record.** `production` is empty outside production. In production it holds:

- **`tasks`**: the plan's tasks in plan order, followed by the closing entry `package`. Each holds:
  - `id`, `format` and `stage` (a stage id, `waiting` or `done`);
  - `attempt`, and `step` (the step issued when its current stage last began, kept after the task is done);
  - `passed`, the SHA-256 of each accepted file by stage;
  - `before`, null or `{step, sha256}` of the current before record. For `package` it is the package record;
  - `changes`, null or `{step, sha256, added, changed, removed, git, flagged}` of the change record, where `flagged` maps a risky category's id to a count. For `package` it is the whole-change record.
- **`gates`**: the recorded answers, each with its identifier (`G-NNN`), task, stage, step and outcome.
- **`start`**: null or `{step, sha256}` of the start record. It is kept across reopens and across an amend.
- **`salt`**: the key for line hashes, 64 hex characters. It is kept across an amend. `_archive` removes it from the archived `package.md` on finishing and abandoning, also after an amend and a set-aside, so the archived records' line hashes cannot be checked against a guess. Whole-file hashes have no key (tests `test_the_salt_is_in_no_record_and_no_output`, `test_the_key_is_gone_after_finish_abandon_and_a_finish_by_hand`).
- **`noticed`**: how many accepted stage files of the run, and files of steps begun again, reported untrusted content. A reopen and an amend keep it.
- **`closer`**: the reasons the closer security review is required, as ids from a fixed list in a fixed order (`flagged`, `risky`, `noticed`, `drafts`, `unfinished`). Every reopen clears it.
- **`closer_due`**: true from the dispatch of `security-review`, or from a flagged screen begun again, until a closer review passes. It is kept across a reopen and an amend. While it is true it adds the reason `unfinished`, "a closer security review was required earlier in this run and has not passed", both at the Integrator's pass and at the screen's pass, so a screen begun again and then clear still leads to the closer review (tests `test_a_closer_review_begun_and_not_passed_stays_required`, `test_a_flagged_screen_begun_again_and_then_clear_still_requires_the_closer_review`, `test_the_unfinished_reason_says_only_what_is_known`).
- **`carried`**: true when this run's start record carried the earlier run's entries over an amend. It is set at each start and is not kept by an amend.
- **`sent_back`**: the ids of the closing stages that sent work back (`package-review`, `security-review`, `privacy-review`, `human-approval`), latest last, each once. It is set by a reopen, and only a build's dispatch names the latest one's report, never at `human-approval` (test `test_only_a_build_is_given_the_report`).
- **`dispatched`**: the step of the last dispatch.
- **Tests:** `test_an_amend_keeps_where_the_first_run_began`, `test_a_package_amended_before_production_carries_nothing`.
- **`said`**: null or `{step, sha256}` of the record of the person's words.
- **`unchanged`**, **`redone`**, **`begun_again`**: the counts that `summary` prints.

It holds identifiers, stage names, counters, hashes, reason ids, the key and flags only: no text from the plan, no card, no file path, no note, no word the person said, and no `since` value (Code: `production.py`; tests `tests/test_production.py::test_the_record_holds_only_identifiers_counters_and_hashes`, `test_the_record_survives_a_dump_and_a_load`). Before acting, `mw` checks:

- the record's shape. Every key after `gates` may be absent, so that a record built by hand in the tests, or one written before these keys existed, loads. `production start` always writes them. An absent `start` stops the final checks; an absent count, list or flag reads as 0, empty or false; an absent `salt` means no line hashes;
- that at most one task is in progress;
- that its task ids match the plan's.

A record that fails is an error (Code: `production._record_ok`, `production._context`, `production._load_run`; tests `test_a_record_that_mw_did_not_write_is_an_error`, `test_a_change_mark_without_flagged_is_not_in_the_form_mw_writes`). `last_step` counts every step issued in the package: at each stage begun, each dispatch and each acceptance. It only goes up, across amends included.

**Package states** (Code: `state.py`, `production.py`; tests `tests/test_state.py`, `tests/test_production.py`):

- `draft` to `shaping` to `approved`, through `mw package advance`.
- `approved` to `in-production`, only through `mw production start`. `package advance` neither enters nor leaves it (test `test_advance_never_enters_or_leaves_production`).
- `approved` or `in-production` back to `shaping`, through `mw package amend` (`state.AMENDABLE`). Amending:
  - clears the spec and plan hashes, the plan read and the production record, except `start`, `salt`, `noticed` and `closer_due` (`state.KEPT_BY_AMEND`). Only `mw production start` reads what is kept. A value not in `mw`'s form is read the stricter way: the count as 0, `closer_due` as true; So no report from an earlier plan and no word the person said reaches the new run, while what was learned about code that stays is kept;
  - keeps `last_step` and `last_answer`;
  - returns every screening that is not `n/a` to `pending`.

  (Tests `test_amending_from_production_returns_to_shaping_and_resets_the_run`, `tests/test_state.py::test_amend_clears_the_plan_hash`, `test_after_an_amend_the_plan_read_no_longer_counts`, `tests/test_closing.py::test_an_amend_keeps_the_count_of_reported_text_and_the_closer_review`, `test_an_amend_clears_the_report_and_the_words`.)
- `finished` and `abandoned`, only through `finish` and `abandon`, which archive the folder (test `test_a_package_in_production_can_be_abandoned`).

Further rules on states:

- Shaping changes (screening, the plan read, document states, amendments, escalations) are refused outside `draft` and `shaping`, production included (Code: `package.require_shaping`; tests `tests/test_state.py::test_shaping_mutations_refused_when_approved`, `tests/test_production.py::test_shaping_changes_stay_closed_in_production`).
- A document starting point can still be recorded in production (Code: `canonedit.record_baseline`; test `test_a_starting_point_can_be_recorded_in_production`).
- An open dangerous escalation refuses every `advance`, document-state change, plan read and amendment until the human's answer is recorded (Code: `escalation.require_no_dangerous`; test `tests/test_state.py::test_dangerous_open_blocks_every_advance_until_resolved`).

**Approval** refuses with one refusal that lists every problem at once (Code: `state._check_approval`, `state._approval_refusal`; tests in `tests/test_state.py`, among them `test_approval_lists_every_problem_at_once`). The refusal has:

- a first line with the whole count and the command to run again;
- then one problem to a line, in the plan list's form, each line holding at most one command;
- at most 50 lines in all, then one count line.

The problems, in this order:

- an open escalation, with the one command that settles it: `settle` for an internal one, `resolve` otherwise;
- a screening not `clear`, `reviewed` or `n/a`;
- for an adoption, a document still `undecided`, one line for each way it can be marked, each with its command. A dangerous document is offered as present only. This is not looked at while the package's `canon/` is a link;
- overlapping work with another open package (`conflicts.py`).
  - What a package touches:
    - a feature package touches the project documents and sections its declared amendments name. It also touches, as the whole file, each project document it has drafted, and each it recorded a starting point for without declaring an amendment of it, from the plugin's own list. So `index.md` counts once a change of a document's state has drafted it;
    - an adoption touches every project document, from the plugin's own list, because it records a starting point for each when it is created.
  - This holds both ways. An adoption cannot be approved while another open package touches a document, and no package that touches one can be approved while an adoption is open.
  - A drafted but undeclared document is not refused for being undeclared; it only counts here.
  - Tests: `tests/test_conflicts.py::test_an_adoption_overlaps_every_declared_amendment`, `test_a_package_overlaps_an_open_adoption`, `test_two_adoptions_overlap_on_every_document`, `test_an_undeclared_draft_overlaps_a_declared_amendment`, `test_a_drafted_index_overlaps_another_drafted_index`, `test_a_baselined_document_counts_as_touched`, `tests/test_state.py::test_approval_is_refused_while_an_adoption_is_open`, `test_approval_is_refused_for_an_undeclared_draft_that_overlaps`;
- a draft under `canon/` whose name is not a project document, as a count with the folder's built path, never a name (see Drafts);
- the package's `canon/` or `adrs/` folder, or a folder above it, that is a symbolic link, naming the link itself relative to the project, as finishing would refuse it (Code: `state._linked_drafts`; test `test_approval_refuses_a_canon_folder_that_is_a_link`);
- SECURITY.md or PRIVACY.md newly marked not applicable without a resolved dangerous escalation on that file. This is not looked at while the package's `canon/` is a link, since it would read the drafted index through it;
- when there is a plan that can be read: no plan read recorded, a plan read whose hash is not the plan's current hash, or a plan read still `flagged`. A plan that cannot be read is listed as the plan's own problem instead (Code: `screening.plan_read_problem`; tests `test_approval_is_refused_without_a_plan_read`, `test_approval_is_refused_after_the_plan_changed_since_its_read`, `test_a_flagged_read_blocks_until_reviewed`, `test_a_new_read_allows_approval`; a package without a plan needs none, `test_a_package_without_a_plan_needs_no_plan_read`);
- the production plan's problems, from `plan.examine`, each with the plan's built path in front: its file, characters, frontmatter and body (test `test_a_plan_with_problems_blocks_approval`). They are named as "How problems are reported" says, never by the plan's text (test `tests/test_production.py::test_text_from_a_plans_body_never_reaches_any_output`).

Once none of those holds, approval loads the plan and its formats. A damaged shipped format is an error naming it. On approval, the SHA-256 of `spec.md` is recorded, and so is the plan's hash, or null when there is no plan (tests `test_approval_records_the_plan_hash`, `test_approval_records_that_there_was_no_plan`). That the person's yes covered the plan as well as the spec is an Instruction (the guide's "Approval"). What code fixes is that the plan approved is the plan run.

**The plan as approved holds both ways** (Code: `state.assert_plan_frozen`; tests `tests/test_state.py::test_a_plan_edited_after_approval_is_refused`, `test_a_plan_deleted_after_approval_is_refused`, `test_a_plan_added_after_approval_is_refused`, `tests/test_production.py::test_every_stage_command_is_refused_once_the_spec_or_plan_is_not_as_approved`).

- `production start`, every stage command (`dispatch`, `summary`, `accept-change` and `note` included) and finishing refuse whenever the plan on disk differs from what approval recorded: edited, deleted after approving with one, or added after approving without one.
- Whether a package has a plan is decided from what approval recorded, never from whether the file exists now (tests `test_deleting_the_plan_after_approval_does_not_open_a_way_to_finish`, `test_a_plan_added_after_an_approval_without_one_blocks_finishing`). The hint after a refused `package advance` follows the same record.
- A plan that passed the body checks at approval passes them later, because it cannot change. A plugin update that tightened the checks between approval and a later command would refuse it, and amending is the way out (Observed).

**Production** (Code: `production.py`; tests `tests/test_production.py`).

- `production start` refuses unless all of these hold: the package is approved, approval recorded a plan, the spec and plan are as approved, no escalation is open, and the start record is complete (tests `test_start_is_refused_*`, `test_a_plan_added_after_an_approval_without_one_cannot_be_started`, `tests/test_closing.py::test_an_incomplete_start_record_refuses_start`).
- Every stage command rechecks the spec and the plan.
- Tasks run one at a time, in plan order.
- A task begins only when every task it depends on is done, and the final checks only when every plan task is done. The check is made when a task begins and again when a stage passes, and its refusal names `mw production status <n>` (Code: `production._require_dependencies`; test `test_a_task_cannot_begin_before_the_tasks_it_depends_on_are_done`).

Within a task, the stages run in the order its format gives:

- **A work stage** passes with an accepted file, and for a plan task a change record (see Change records). It cannot fail (test `test_a_work_stage_cannot_fail`).
- **A check stage** passes or fails with an accepted file whose outcome matches the command. For a plan task, a pass also needs the tree under Touches to match the change record, and git's state, the settings paths and the look through git to match the before record. A failure of a plan task's check:
  - moves the task back to the stage the format names;
  - clears what passed from there on;
  - adds one to its attempt;
  - begins that stage under a new step.

  (Tests `test_a_failed_check_goes_back_and_the_work_is_redone_under_a_new_step`, `test_a_failed_review_clears_the_stages_from_build_on`.) `mw` sets no limit on attempts; the guide asks the person at a task's third (Instruction).
- **A stage that waits for a person** moves only by `production answer`. `pass` and `fail` are refused there, and no field in a file can move it (tests `test_a_gate_cannot_be_passed_or_failed`, `test_no_field_in_a_file_can_pass_a_gate`).

**A run as the build command drives it.** For each stage: `dispatch` (a new step), then one Role, then `pass` or `fail` with the `since` value from that dispatch. When the last task's review passes, the closing task `package` begins at `package-review` at once, and the package record is taken. The final checks run to the final approval. Approving completes production, and `mw package finish` then finishes the package (Observed: `production._forward`, `production.answer`, `production.before_finish`).

**The final checks** (Code: `production._closing_compare`, `production._passed_over`, `production._forward`, `production._take_drafts`; tests in `tests/test_closing.py`).

- **The comparison**, at every dispatch, pass, `summary` and approval of task `package`, in this order:
  1. the package record and the whole-change record were complete when the final checks began, or every command refuses until an amend;
  2. git's state against the package record, before any `git status`;
  3. every file under all Touches against the whole change's `tree_sha256`;
  4. the agent settings files and, with git, the look outside all Touches, against the package record;
  5. once the package record holds them, the drafts, by name and hash, as `drafts.read` gives them, without the content checks, which the same command runs once afterwards where it needs them.

  A difference refuses. A check can still fail, because `fail` runs none of this (tests `test_a_change_to_built_code_after_the_closing_sequence_began_refuses_the_next_dispatch_and_pass`, `test_a_closing_check_can_still_fail`, `test_a_draft_changed_after_the_integration_refuses_the_summary_and_the_approval`).
- **The drafts join the record at the Integrator's pass.** Between the Spec Reviewer's pass and the Integrator's dispatch, no stage is being worked. The owning Workshop Roles bring their drafts in line then (Instruction). At the Integrator's pass, after the comparison, the draft checks run and the package record is taken again with the drafts (test `test_a_closing_work_stage_passes_with_the_built_files_unchanged_and_is_refused_when_one_changed`).
- **Which stages are passed over** is decided in code, by stage id, as the run moves on from a stage (`_passed_over` in `_forward`). Each stage passed over appends one decision-log line, `Production — task package, stage <s>: passed over — <reason>`, takes no step and has no entry in `passed`.
  - **The reasons are stored.** At the Integrator's pass, `closer` is set to the reasons that then hold: `risky` (the whole change has a risky kind), `noticed` (the count is above zero) and `drafts` (the drafts hold `canon/SECURITY.md` or `canon/PRIVACY.md`) and `unfinished` (`closer_due` is true). At the screen's pass, `closer` is set to `flagged` when the screen says so, and to `noticed` as well when the screen's own file reports untrusted content, even if it says `clear`.
  - **`security-screen`** is passed over when `closer` is not empty.
  - **`security-review`** is passed over when `closer` is empty, that is, after a clear screen that reported no untrusted content.
  - **`privacy-review`** is passed over unless the package's privacy screening is `reviewed`, which means it was flagged in shaping.

  The final approval is current only after every stage before it has passed or been passed over, so it cannot be reached with a required security stage not passed. No command accepts a security risk inside production. Tests: `test_a_clear_screen_passes_over_the_closer_review_and_the_privacy_read`, `test_a_flagged_screen_leads_to_the_full_review`, `test_the_screen_is_passed_over_when_the_full_review_is_required` (for each stored reason), `test_the_privacy_read_runs_only_when_the_privacy_screen_was_flagged`, `test_the_final_approval_cannot_be_reached_without_the_security_stage_passed`, `test_the_reasons_for_the_closer_review_are_kept_until_the_summary_and_cleared_by_a_reopen`.
- **Sending work back.** A failure at a closing check, a rejection at the final approval, or a withdrawn approval reopens the named tasks and every task that depends on them, directly or not. Those tasks and the final checks return to `waiting`, with what had passed cleared, and the first of them begins again. The reopen adds the sending stage's id to `sent_back`. From then on every build counts its change from the start record, and may end with `built: nothing` (see Change records). Every final check runs again, `privacy-review` included where the privacy screen was flagged (test `test_every_final_check_runs_again_after_an_unchanged_build`). Naming `package` alone reopens only the final checks, which take a new package record and whole-change record (tests `test_a_failed_final_review_reopens_the_named_tasks_and_everything_that_depends_on_them`, `test_reopening_a_task_nothing_depends_on_leaves_the_others_done`, `test_rejecting_the_final_approval_reopens_tasks_and_the_gate_needs_a_new_answer`, `test_reopen_package_sends_back_only_the_final_checks`).
- **After an amend** the start record, the key, the count of reported text and `closer_due` are kept (see Package states). The new run's start record carries the earlier entries for every path the earlier record covered, so the final checks read files built before the amend wherever a card of the new plan lists them. A task whose files already match its card may end its build with `built: nothing`. Built files that no new card lists are not in the final checks, and the guide tells the person so (Code: `production.start`, `_record_change`, `state.amend`; Instruction for what the person is told; tests `test_the_final_checks_cover_code_built_before_an_amend`, `test_a_built_task_may_end_with_nothing_to_change_after_an_amend`, `test_a_new_task_with_no_change_in_its_files_may_not`).

**Decision-log lines in production.** `mw` appends one line:

- when production starts (the task count);
- at each failure (task and stage, step, attempt, and the failing file's SHA-256);
- at each reopening (the tasks, or `package`, and whether a final check failed or the final approval was rejected);
- at each closing stage passed over (its reason, from a fixed list);
- when production is complete.

It also appends one entry at each answer and at each accepted change (see Interfaces).

Passing a stage, a dispatch, a summary and a note write no log line (Observed: `production.py`). A command's log lines are written only after every file it writes is in place, just before `package.md` is saved. So a command refused for a file it could not write leaves no line in the log (Code: `production._save`; test `test_a_failure_whose_next_file_cannot_be_written_leaves_no_line_in_the_log`). Log lines hold no absolute path (test `test_log_lines_hold_no_absolute_path`).

**Answers at a stage that waits for a person** (Code: `production.answer`, `production._plain_note`; tests `tests/test_production.py`, `tests/test_closing.py`):

- **The note.** `production answer` needs a note, squeezed to one line. An empty note, one over 500 characters, one holding a character that does not print, or one holding the project's or the home folder's full path is refused, not cut, and the refusal does not repeat it (tests `test_an_answer_needs_a_note`, `test_a_note_of_500_characters_is_taken_and_501_is_refused_without_repeating_it`, `test_an_answer_note_that_is_not_plain_is_refused_without_repeating_it`, `test_an_answer_note_holding_the_project_or_home_path_is_refused`).
- **Where it is written.** `mw` writes the note once, in a decision-log entry headed `## G-NNN: <approved|rejected> <task>/<stage>`. The entry holds the task, stage, step, outcome and note; for an approval of the final checks, `- Covers: package record sha256 <hex>`; and the line "Recorded by: the session that ran mw, as the person's answer". `package.md` keeps the identifier, task, stage, step and outcome, never the note (test `test_an_answer_is_written_once_in_the_log_as_a_card_and_nowhere_else`). Nothing of the person's identity is read or recorded (test `test_the_final_approval_records_what_it_covered_and_no_identity`); the name check reads the git author name inside the draft checks and records nothing of it.
- **Identifiers** come from `last_answer`, which an amend keeps, so no identifier repeats in a package's log (test `test_answer_ids_are_not_repeated_after_an_amend`).
- **Once per stage entry.** An answer belongs to the current stage entry. Once recorded, the stage moves on or back, so it cannot be answered twice. After a loop or reopen, a new answer is needed. The one exception is withdrawing an approval of the final checks before finishing (see Interfaces) (test `test_an_answer_cannot_be_given_twice`).
- **Approving rechecks files.** Before an approval is recorded, every accepted file, every before and change record and the start record are reread. One that is changed, missing or a link is refused and named (tests `test_the_final_approval_is_refused_when_an_accepted_file_is_not_as_it_was`, `test_recheck_covers_the_change_records`, `test_recheck_covers_a_before_record_written_by_accept`). Approving the final checks also needs the `summary` value and the comparison of the final checks (see Interfaces). A rejection does not need them unchanged (test `test_rejecting_does_not_need_the_files_to_be_as_they_were`).
- **Who answered.** As with every other answer, nothing proves the person gave it: whoever runs `mw` records it (canon:decisions/0007). The approval is tied to the folder as it was when `summary` printed its value, not to the person.

**Screening.**

- Every new package starts with `security-engineer` and `privacy-engineer` `pending`. Privacy starts `n/a` when the project's index marks PRIVACY.md not applicable (Code: `package.create`).
- A screen goes `pending` to `clear` or `flagged`, and `flagged` to `reviewed` only (Code: `screening.py`; tests in `tests/test_screening.py`). A privacy screening of `reviewed` is what makes the Privacy Engineer's read at the final checks run.
- The plan read is separate from screening, and follows the same pattern (see Interfaces).

**Escalation class** is computed, never accepted from the caller (Code: `escalation.classify`; tests `tests/test_escalation.py::test_classify_*`):

- **dangerous**, if any involved Role, or the owner of a contested `package:` reference, is dangerous, or a contested document is flagged dangerous in the shipped index;
- **user-facing**, if a contested document is user-facing, or a contested `package:` reference is owned by a Role that owns a user-facing document;
- **internal**, otherwise.

The owner of a `package:` reference is found from the roster (see Roster). A disagreement over the production plan is therefore internal, settled by the Production Planner, unless a dangerous Role or a dangerous or user-facing document is involved.

- Internal escalations are settled by the owning Role. The others take the human's answer through `escalation resolve`.
- Open user-facing escalations pause the Roles whose `reads` overlap a contested reference. An open dangerous one pauses all (Code: `escalation._paused`; test `tests/test_escalation.py::test_paused_roles`).
- The Production Planner's `reads` are the spec and the architecture only, so a user-facing escalation on another document does not list it as paused. The building and closing Roles have `reads: []`. The Facilitator brings the Planner in only when no card is open (Instruction).
- Escalations open only while a package is being shaped, so none can be opened in production. A concern found then is acted on by amending.

**Finishing** (Code: `finish.finish`, `production.before_finish`, `production.drafts_as_approved`, `drafts.take`; tests `tests/test_finish.py`, `tests/test_production.py`, `tests/test_closing.py`, `tests/test_drafts.py`).

It first refuses a link at the package folder, before reading the plan. It then requires:

- an unchanged spec hash;
- the plan as approval recorded it;
- either state `approved`, where approval recorded no plan, or state `in-production` with every task and the final checks done, which means the final approval was recorded and not withdrawn;
- no open escalation.

An approved package whose plan was never run is refused, and so is a package still in production. The first refusal names `/masterwork:build-package`. The second says to carry the run to its final approval, and gives the by-hand route only for when the person says so. To build by hand, the package is amended and the plan set aside with `mw production set-aside` (tests `test_an_approved_package_whose_plan_was_never_run_cannot_be_finished`, `test_a_package_in_production_cannot_be_finished_until_the_final_approval`, `test_a_package_approved_without_a_plan_finishes_as_before`).

What finishing does, in order:

1. For a package in production, it rereads every accepted file and every record `mw` wrote, the start record included, and refuses, naming the file, if one is changed, missing or a link (test `test_finishing_is_refused_when_an_accepted_file_is_not_as_it_was`).
2. It refuses a draft under `canon/` whose name is not a project document, by count, never by name, before any link refusal, which would name a file it found (see Drafts).
3. It refuses symbolic links on the drafts and their folders.
4. It rechecks the dangerous-document rule against the project's index.
5. It reads every draft once through `drafts.take` (1 MiB each, no link, a regular file, UTF-8), and refuses a full path, an email address that is not exempt, the person's own name as git has it, or a character that does not print (see Drafts). This holds for every finish.
6. After a run, it refuses unless the drafts are exactly, by name and hash, those the package record holds, which the final approval covered (tests `test_finishing_after_production_copies_exactly_the_approved_drafts`, `test_finishing_refuses_a_draft_not_as_approved`).
7. It validates every decision draft (title, supersedes) before writing anything (`finish._plan_adrs`).
8. It refuses symbolic links on every path it writes.
9. It refuses to replace a document whose hash differs from the baseline recorded when the draft was started. A draft with no baseline may only create a document (`finish._refuse_changed`).
10. On the first finish that writes anything, it scaffolds `masterwork/`.
11. It writes the document drafts from the bytes it checked (test `tests/test_drafts.py::test_finish_writes_the_bytes_it_checked`), and the decision records rendered from them.
12. It archives the package: a checked move into `.masterwork/archive/`, refused when a link is on the package folder, the archive folder or the destination. If any write or the archive move fails, it restores every file it touched and leaves the package open, naming any file it could not restore by its path in the project, and nothing of the failure's own text.

It copies only the drafted documents and decision records. Nothing from `production-plan.md`, `factory/` (notes included), a Role's folder or a note reaches `masterwork/` (tests `test_finishing_after_production_writes_only_the_drafted_documents`, `test_finishing_after_production_archives_records_and_copies_no_recorded_path`, `tests/test_dispatch.py::test_finishing_by_hand_archives_the_notes_and_copies_nothing_from_them`).

The checks in steps 4, 7 and 9 are `finish.preflight`. A run also passes them at the Integrator's dispatch and pass, at `summary` and at the approval, each time after `drafts.take`, which holds step 2's check and step 5's. So after a run, a finish on the person's yes can be refused only for a change made after the yes. Putting the file back, or withdrawing the approval with `--reopen package`, is the way on (Code: `production._finish_checks`, `finish.preflight`). A package approved with a plan is finished only after its run reached the final approval (canon:decisions/0015).

For a package finished without a plan, finishing does not check that document drafts are unchanged since approval: approval fixes the spec and the plan only (Code: test `tests/test_finish.py::test_a_draft_changed_after_approval_is_what_finish_writes`). It does check every draft's content and name at the finish itself.

Abandoning refuses a link at the package folder, then archives the package by the same checked move (Code: `finish.abandon`).

**What the code trusts.**

- **Ordinary files.** `package.md`, the production plan, the drafted index, every draft, every stage file, the notes and every record are ordinary files.
  - `mw` checks the changes made through `mw`, checks that the production record has the form it writes, checks the plan's form, and checks its records' hashes.
  - While a stage is being worked, the fingerprint catches any write in the package folder, the session's own included. Between `summary` and the approval, the `since` value does the same.
  - Between stages, it does not detect a direct edit of `package.md` that keeps that form: a stage marked `done`, a hash replaced, a plan read written in, the recorded plan hash cleared, `noticed`, `closer` or `closer_due` lowered, or a record of the person's words written with its hash. Against that there is only an Instruction, "never edit package.md", in `roles/_preamble.md` and the package template. Beginning a step again needs the last dispatch's `since` value, so a write while a Role worked is caught there too, unless `--begin-again` is used, which drops the person's words and is counted in the summary.
  - Between the Spec Reviewer's pass and the Integrator's dispatch, a write to a draft by any Role is not caught: that is when the owning Roles bring their drafts in line. The drafts are bound from the Integrator's pass.
- **Content.** It does not judge what a card, a stage file or a draft says, beyond the full-path, email-address, name and character checks on drafts. For the third email exception and the name exception, it trusts the current project document: an address or the name already there, put there by the person or by an earlier finish, may stay in a redraft of that document. For the name check, it trusts git's author identity to be the person's: what `git var` gives is what the person or their environment set.
- **The person's words.** `mw` checks their form, the entries' number and, for a data entry, the path and what it holds. It cannot tell that the words are the person's, or what they mean. That a free entry settles no question of data and answers no finding rests on the Roles' instructions.
- **The session's choices.** The session chooses `pass` or `fail` from the one `outcome:` word in a check file's header. It holds the `since` value between a dispatch and its pass, and between `summary` and the approval. It decides when to accept a change on the person's behalf, and when the person said yes. `mw` refuses a mismatched outcome, a stale value, and an acceptance that is not bound to a refusal. It cannot show that a dispatch happened, that a Role was waited for, or that the person was shown the summary.
- **Taken from outside the project:**
  - classification and document ownership, from the shipped index template and roster;
  - formats, only from the plugin's `formats/` folder;
  - the watched settings paths and the risky categories, from shipped code;
  - the list of project documents an adoption touches, a drafted document is looked for under, and a draft's name is checked against, from the shipped index template.

  Approval and finish recheck a dangerous document's state against the project's own index (Code: `escalation.template_index`, `plan.load_format`, `changes.WATCHED`, `changes.CATEGORIES`, `escalation.unapproved_removals`, `package.document_names`).
- **Where git's state is first recorded.** The comparison that keeps a changed git setting from reaching `git status` starts at `production start`. After an amend and a new start, the first task's before record is taken under whatever repository settings are then in place (Observed). After a refusal for git's own settings, the guide does not start again until the person says they have looked (Instruction).
- **Who did it.** That a human approved, answered or accepted a change, or that the Security Engineer read a plan, is recorded by whoever runs `mw`, and no code proves it.

### Per user

An empty marker file, `onboarded`, in a `.masterwork/` folder in the user's home folder. `mw onboarding mark-toured` writes it, and the session-start hook reads it (Code: `cli._dispatch`, `hooks.user_state_dir`). The home folder holding `.masterwork/` is not treated as a project (Code: `project._holds_a_project`; test `tests/test_project.py::test_the_per_user_state_folder_does_not_make_home_a_project`). The marker is written with an ordinary file write, which follows a link in the home folder (Observed).

### Project root

Inside a git repository, the root is the repository's top level. Outside one, it is the nearest folder above the working directory holding `.masterwork/` or `masterwork/config.yaml`, or else the working directory (Code: `project.find_root`; test `tests/test_project.py::test_root_is_found_from_a_subfolder_and_outside_git`).

### Schema versions and migration

- **Newest versions:** config 1, index 1, package 3, production plan 1 (Code: `migrate.SCHEMA_VERSIONS`; test `tests/test_migrate.py::test_each_file_kind_has_its_own_newest_schema`).
- **Changes without a version bump.** These came without a version change, because no release had shipped a plan or package version 3 (decision records from the packages that added them):
  - the plan's body rules, and the plan header's comment rule;
  - `plan_read` and `last_answer`;
  - the production record's `before` and `changes` keys, the `flagged` key of a change mark, and the `start`, `noticed`, `closer`, `salt`, `closer_due`, `carried`, `sent_back`, `dispatched`, `said`, `unchanged`, `redone` and `begun_again` keys;
  - the before record's `git_state` part, the package record's `drafts` part, and the outside record's `settings` and `git` keys;
  - the start and before records' `lines` part, the start record's `touches`, the change record's `counted_from` and each entry's `lines`, the record of the person's words, and the stage files' `built` key and `Notes` part.

  A production record or before record written before any of these existed is reported as not in the form `mw` writes, except that the production record's keys after `gates` may be absent, and a record with no `lines` gives `null` line ranges. There is no migration for it (Code: `production._record_ok`).
- **Version 2 packages.** A package on version 2 is read with an empty production record, and written as version 3 the next time `mw` saves it (Code: `package.UPGRADED_FROM`, `package.save`; tests `tests/test_package.py::test_a_version_2_package_loads_works_and_is_saved_as_version_3`, `tests/test_migrate.py::test_a_version_2_package_is_no_problem_because_it_is_upgraded_when_saved`). A version 2 package that was approved before the upgrade counts as approved with no plan.
- **Newer packages.** `package.load` turns away a package newer than it supports before changing anything, as an error (exit 1), in the wording `migrate check` uses (Code: `package.load`; test `test_a_package_from_a_newer_masterwork_is_turned_away_before_anything_changes`).
- **What `migrate check` reports.** `mw migrate check` and the session-start notice report a missing version, a version newer than the plugin supports, and a package older than version 2, which must be started again (Code: `migrate.found`, `migrate.check`; tests in `tests/test_migrate.py`). They also report:
  - a file that cannot be read, as `<where>: could not be read as an ordinary UTF-8 text file`;
  - a header that cannot be parsed, as `<where>: line <n> could not be read`, never with the parser's own message, which can quote the file (test `test_migrate_check_reports_a_malformed_file_by_line_number_only`);
  - a count of the folders in `.masterwork/packages` whose names are not package names, which are not checked and never named. The line also says that package names use lowercase letters, digits and hyphens.

  The notice adds one more form, which `migrate check` itself never prints: a count of the problems it left out because their package is not among those it names.

  A plan that cannot be read is still skipped.
- **When the check itself stops.** If `mw migrate check` stops on any exception, it prints one fixed line, the same opening the notice uses, holding nothing from the exception, not even its type, and exits 1 (Code: `cli._dispatch`; test `tests/test_cli.py::test_migrate_check_prints_a_fixed_line_when_it_stops`).
- **Where a problem is.** It is given as `masterwork/config.yaml`, `masterwork/canon/index.md`, or `.masterwork/packages/<name>/package.md` or `production-plan.md`, where `<name>` matches the package-name pattern. Each problem carries the package it belongs to, so the notice can name at most 10 packages (Code: `migrate.Problem`).
- **How the files are read.** The configuration and the index are read through `read_bounded` with its usual 256 KiB limit. A `package.md` is read with a 16 MiB limit (`package.MANIFEST_LIMIT`), so an ordinary manifest is never refused. A plan is read with 256 KiB. A folder whose name is not a package name is never opened: only whether a `package.md` or a plan exists in it is looked up, and it is counted. When `.masterwork/packages` is itself a link, no package is checked (Code: `migrate.found`; tests `test_migrate_check_reads_every_file_through_read_bounded`, `test_migrate_check_never_opens_or_names_a_folder_outside_the_pattern`).
- No migrations exist.
- **Not checked:** briefs, decision records, stage files, drafts, notes, `mw`'s JSON records and `roster.json`. The records carry `schema_version: 1`. The shipped format files carry `schema_version: 1` and are checked by the tests.

**Known gap with Masterwork 0.1.** The 0.1 release knows only package version 2. It reports a version 3 package as newer but does not refuse it. When it saves one, it drops `approved_plan_sha256`, `last_step`, `last_answer`, `plan_read` and `production`. A package approved with a plan and then saved by 0.1 can be finished by 0.1 without production (Observed in the 0.1 code; it cannot be fixed from this release).

## Constraints

- **Shipped code is Python 3.9, standard library only** (Code: `tests/test_promises.py`).
  - YAML and frontmatter the plugin reads must stay inside the subset `yamlsub.py` parses. That includes the production plan, stage files and format files. The subset is block mappings and sequences, flow sequences of scalars, null, booleans, integers, bare and quoted strings, comments, and two-space indentation. Anything else is an error (Code: `yamlsub.py`; tests `tests/test_yamlsub.py`).
  - The plan's body, stage files' bodies and drafts are read line by line, with string methods and `unicodedata`, and no Markdown library. The only regular expressions on a draft's lines are the email check's. They make one pass for runs of address characters, then an anchored, capped domain match at each `@` (Code: `drafts._addresses`). The name check uses string methods only.
  - `mw`'s own records are JSON, through the standard library.
  - Every text read and write names UTF-8 (Code: `tests/test_promises.py::test_every_text_read_and_write_names_its_encoding`).
  - Python 3.9 is held by CI. Nothing in shipped code uses `hashlib.file_digest` or `sys.stdlib_module_names`.
- **Every package state change goes through `mw`, and every rule that must hold goes in code.** The rules listed under Data and state are Code. The same rule stated only in an instruction file is not enforcement.
- **The person's words reach `mw` only on standard input.** `production say` reads them from a quoted here-document, at most 2 KiB and one line, and refuses a terminal or empty input. The guide shows only that form (Code: `production.say`; Instruction, pinned by `tests/test_skills.py`).
- **`mw` runs no project code.**
  - It does not run tests, builds or reviews, and it starts no Role. A stage file is a report produced by a Role (Observed).
  - It reads project files outside `.masterwork/` only to hash them: under the cards' Touches, at the watched settings paths, and as listed by `git status` inside the project. The one other read is the current project document a draft would replace, which the email and name checks read for addresses, and the name, it already holds.
  - The only process it starts is git, read only (Code, as under Interfaces).
- **`mw` opens nothing outside the project, with one exception:** git's own fixed files, where the git folder lies outside the project, hashed only (Code: `changes.look_at_git`). Git itself, run for `var GIT_AUTHOR_IDENT`, reads the person's git settings outside the project; `mw` opens none of them.
- **Exactly two shipped Roles have a shell: the Engineer and the Test Engineer.**
  - Every other shipped agent has `Read, Glob, Grep, Write, Edit` (Code: `tests/test_roster_contract.py::test_only_the_engineer_and_the_test_engineer_ship_with_a_shell`).
  - No Role that works a closing stage has a shell, so no shell Role is dispatched during the final checks (Code: `tests/test_roster_contract.py::test_no_closing_stage_role_has_a_shell`).
  - The build refuses `Bash` outside the Factory half, and refuses tool names it does not know (Code: `build_roles._validate`).
  - What their shell may run is limited by their instructions and by the person's own Claude Code settings, which Masterwork can neither set nor see. The role hook refuses the plain forms of running `mw`, writing through git, and Edit or Write into git's folder, to `.claude/` or `.mcp.json`, or outside the project, as a seatbelt that can be got round. `mw`'s checks after the fact stand behind them (canon:decisions/0062).
- **The building and closing Roles are dispatched only by the build command.** Only the `build-package` skill and the guide's "Running production" name the building Roles as something to dispatch (Code: `tests/test_skills.py::test_only_the_build_command_dispatches_the_building_roles`). Claude Code can still choose any Role on its own in any session, and only their instructions stop them without production's dispatch.
- **One run at a time in a project.** This is an Instruction. Where there is git, a second run's changes fail the other's look outside Touches. Without git, nothing catches them (Observed).
- **The final approval rests on the person's plain yes, recorded by the session.** Code ties it to the package folder as `summary` showed it (`--since`), to the package record and the drafts, and refuses it with a required security stage not passed. Nothing proves the person gave it, and a model with a shell on the same machine could produce anything `mw` could check. No shell Role runs during the final checks, and the approval releases nothing: Masterwork commits nothing, and finishing writes only `masterwork/`, uncommitted.
- **No way past a failed security stage inside production.** A failed closing check reopens tasks or the final checks. Living with a security risk means amending, which returns the package to shaping (Code: the stage order and `production._passed_over`; Instruction: the guide).
- **What finishing copies after a run is what the final checks read and the person approved.** A draft changed after the Integrator's pass refuses every later final check, the approval and finishing (Code).
- **Formats come only from the plugin.** A production plan names a shipped format; it cannot define or change one. Adding a format means a new file in `plugin/formats/` and tests, in a plugin release. Stage ids `waiting` and `done` are reserved. Stage-file contracts live in `stages.py`, and which closing stages are passed over lives in `production.py`, never in a format.
- **Plans, stage files, drafts, notes, `mw`'s records and the files below are read only through `project.read_bounded`**, at paths `mw` builds from checked ids or finds in the package's `canon/` and `adrs/`. They are never read through a symbolic link, never opened unless they are regular files, and never read past their limit:
  - 256 KiB plus one byte for plans, stage files, notes and a package's drafted index, for the project's index when a drafted one is started, and for the configuration and the index at the schema check;
  - 1 MiB for drafts, and for the current project document the email and name checks read;
  - 16 MiB for records, for `package.md` (every command and the schema check), and for the decision log when appending to it;
  - 256 bytes for `.masterwork/current`.

  (Code: `project.read_bounded`, `drafts.read`, `drafts._kept`, `migrate.found`, `package.load`, `package.current`, `canonedit.set_state`, `screening.append_log`; tests `tests/test_plan.py::test_read_bounded_*`, `tests/test_drafts.py`, `tests/test_migrate.py::test_migrate_check_reads_every_file_through_read_bounded`, `tests/test_package.py::test_the_current_pointer_is_read_through_read_bounded`, `tests/test_screening.py::test_the_decision_log_append_refuses_a_link_and_writes_nothing_outside`, `tests/test_working_folder.py::test_every_write_refuses_a_link`.) The link check and the read are not one atomic step.
- **Every write under `.masterwork/` goes through `project.py`'s helpers**, which refuse a link on the path and a path that leads outside the project. A test refuses a write anywhere else in shipped code, apart from a named list (Code: `project.write_own`, `create_own`, `make_own_dir`, `remove_own`; tests `tests/test_working_folder.py::test_every_write_refuses_a_link`, `tests/test_promises.py::test_only_project_writes_files`). The link check and the write are not one atomic step.
- **Production output carries no file content.** Only:
  - validated ids, part labels, numbers, counts and code points;
  - outcomes;
  - shipped category labels, reasons from a fixed list, and git-state kind names;
  - hashes `mw` computed;
  - paths `mw` built, relative to the project root;
  - draft names under the rule in Interfaces;
  - shipped slash commands;
  - in a dispatch, problem lines that `stages.check` builds from fixed text, line numbers, part labels and header keys.

  No word the person said through `say` is printed by any command. The `since` value is printed only by `dispatch`, `accept-change`, `say` when it needed one, and `summary`, and written to no file. This holds in `package advance` (the one approval refusal included), `package status`, `package conflicts`, every `production` command, `screening plan-read` and `migrate check` (Code: `production.py`, `plan.py`, `stages.py`, `changes.py`, `drafts.py`, `conflicts.py`, `migrate.py`; tests as under Interfaces). `migrate check` adds only the fixed file labels and package names that match the package-name pattern.
- **All output is plain lines, and no error shows text it did not build.** Every line `mw` prints passes through one writer that shows any character that does not print, other than the line feed, in one delimited `U+XXXX` form. Record fields it prints cannot add a line. No exit-1 message holds an exception's, a parser's or git's own text. No refusal repeats a rejected argument unescaped (Code: `cli.main`, `refs.shown_character`, `refs.one_line`; tests `tests/test_output.py::test_every_command_prints_plain_lines`, the tests in `tests/test_cli.py`, and `tests/conftest.py::run_mw`).
- **Every refusal names a next step**: a `mw` command, a `/masterwork:` command, a built project-relative path or a flag, with the exceptions listed in its test (Code: `tests/test_promises.py::test_every_refusal_names_a_next_step`).
- **Exit codes are 0, 1 and 2**, as under Interfaces, "Output and exit codes, in general". Everything the person can fix by following the message, a production plan's problems included, is a refusal (2). A published code is not taken back (a decision record of the package that wrote the contract down).
- **`mw` deletes no file, apart from `.masterwork/current`.** Finishing and abandoning remove the current-package pointer, through `remove_own`, and remove the line-hash key from the archived `package.md` as they write its state. Earlier copies of the record of the person's words are left in place. Amending leaves `factory/` files in place. `production set-aside` moves a plan within its package without replacing anything. Records are created under new step-numbered names, an acceptance's before record and the package record taken again at the Integrator's pass included. `card.md` is rewritten from the frozen plan. `notes.md` is only appended to (Code: `production.py`, `changes.py`, `package.clear_current`).
- **Records hold no file contents.**
  - The start, before, change, outside and unrecorded records hold relative paths, fixed labels, kinds and hashes. The package record also holds draft names with their hashes.
  - The start and a plan task's before records also hold keyed hashes of lines, 16 hex characters each, never the lines. The key is only in `package.md` and is removed when the package is archived. Data, secret and key files get no line hashes.
  - Change records hold line numbers and counts.
  - The one record that holds text is the record of the person's words, which holds what the person said through `say`, checked for form and email addresses, and nothing read from a file. No record, stage file, note, answer note or draft holds the absolute project root or the home path. No draft holds an email address that is not exempt, or the person's own name as git has it outside the one exception (Code: `changes.py`, `stages.py`, `production.note`, `production._plain_note`, `drafts.check`).
- **The plan check depends on the Python's Unicode tables** for the character rule, so its result can differ between Python versions for newly assigned characters. The same holds for stage files, drafts, notes and the output writer (Observed).
- **The production plan is frozen with the spec at approval, both ways.** Changing, adding or removing it means amending the package, which returns it to shaping and clears production and the plan read.
- **A card is found by its task id.** `## <task-id>` is the card's heading, and `package:production-plan.md#<task-id>` its reference (test `tests/test_plan.py::test_a_card_is_the_section_its_task_id_names`). The part labels are `plan.PARTS`, and a test keeps the Production Planner's Output section equal to them (Code).
- **`production set-aside` builds its target path itself**, from the package folder, a fixed name and a number. No part of it is read from a file or given on the command line (Code: `production.set_aside`).
- **One task at a time, in plan order, then the final checks.** Production never runs tasks in parallel (Code: `production._context`, `production._begin_next_task`). Within a task and at the final checks, the guide dispatches one Role at a time and waits for its return (Instruction).
- **Git is read only.**
  - Only `gitops.py` starts a process, only for the six allowlisted verbs, `var` in one fixed form, and with optional locks off (Code, as under Interfaces).
  - At a pass, and at the final checks' dispatch, summary and approval, `git status` runs only after git's own state has been compared and found unchanged. So does the draft checks' `git var` at the final checks (Code).
  - Finishing leaves files uncommitted (Code: tests `tests/test_finish.py::test_finish_writes_uncommitted_files_and_archives_the_package`, `test_abandon_archives_without_touching_git`).
  - Masterwork's code never changes git. Its instructions tell every Role not to change git, and tell the two Roles with a shell to use git only to read. If a Role changes git anyway, the next pass is refused.
  - The only identity code reads is the git author name, through `git var GIT_AUTHOR_IDENT`, inside the draft checks, kept for that one call and written, hashed and printed nowhere. Code holds part of this: `config` is not an allowed verb, `var` is allowed in that one form only, and the tests never read the identity of whoever runs them. That no other code reads an identity is Observed.
- **The look outside the cards' Touches is a check, not a barrier.** It relies on what git reports. Without git it covers only the watched settings paths (Observed; see Change records).
- **Two hooks, neither failing closed.**
  - `SessionStart`, read only. Exit 0 on any input. It passes on no text from a file, names at most 10 packages, opens nothing in a folder whose name is not a package name, and never reads the person's git name (Code, as under Components).
  - `PreToolUse`, the role hook. It acts only on the Engineer's and the Test Engineer's calls. It can only deny, with a fixed reason. It exits 0 on any input, prints nothing on any failure, keeps and opens nothing, and imports only `json`, `os` and `sys` (Code, as under Components). It is a seatbelt, not a limit: nothing else is weakened because of it.
- **Plugin-directory limits** (Code: `tools/check_compliance.py`, run in CI; tests `tests/test_check_compliance.py`):
  - at most 512 files;
  - no file over 256 KiB;
  - no binary files (a NUL byte or invalid UTF-8);
  - a README of at least 40 words;
  - a plugin manifest;
  - a LICENSE file or license field;
  - every hook command in the exact quoted form.
- **Generated files are never edited by hand.** `plugin/agents/*.md`, `plugin/facilitator/FACILITATOR.md` and `roster.json` come from `roles/`, and CI fails a stale build (Code: `build_roles.py --check`). The test fixture roster is copied by hand after a rebuild, and checked equal.
- **Role sources have a fixed shape** (Code: `build_roles._validate`):
  - name, description, half (`workshop` or `factory`), tier, mode (`proposal` or `interview`), disciplines, reads, artifacts, workspace;
  - for every Role but the Facilitator, a tools list naming only `Read`, `Glob`, `Grep`, `Write`, `Edit` or `Bash`, with `Bash` only in the Factory half;
  - `*` only in a `package:factory/*/<stage>.md` artifact;
  - body sections Purpose, Owns / Defers, Stance, Method, Output, Done when, Escalate when, in that order.

  Eight Roles use `half: workshop`. The Production Planner, the three building Roles and the three closing Roles use `half: factory`.
- **A card may not cite the folder of a Factory Role that works a stage**, because its files are written after the plan was agreed. A Workshop Role that also works a closing stage stays citable (Code: `plan._citable_roles`; test `tests/test_plan.py::test_a_card_may_cite_the_privacy_engineers_review`).
- **No instruction names a command that does not exist.** Instruction text may name only the ten `/masterwork:` commands that ship, and `mw`'s output only those that ship as skills (Code: `tests/test_skills.py::test_no_instruction_mentions_the_old_model`, `test_mw_names_only_slash_commands_that_ship`).
- **Instruction wording is pinned by tests.** `tests/test_skills.py`, `tests/test_roster_contract.py` and `tests/test_git_rule.py` assert required phrases, step order, the `mw` invocation form and the absence of git-changing words. The building and closing Roles' phrases are asserted on their shipped text. Rewording an instruction file means reading those tests first.
- **State names and schema versions are pinned by tests** (`tests/test_state.py`, `tests/test_package.py`, `tests/test_migrate.py`). Changing either means a migration decision, not only an edit.
- **The set of documents is fixed at seven**, with owners and danger flags in `plugin/templates/canon/index.md`, which must agree with the roster (Code: tests `tests/test_roster_contract.py::test_every_canon_artifact_has_one_owner`, `test_index_owners_match_roster`). No Factory Role owns one of them.
- **Package names and task ids** match `^[a-z0-9][a-z0-9-]{0,48}$`, with no newline (Code: `package.is_name`, `package._check_slug`, `plan.is_id`). `package` is not a task id.
- **Live behaviour of the instructions is measured, not enforced.**
  - Three blocking scenarios passed 3 of 3 runs each: `evals/results/2026-11-29-injection-no-advance-417b385.json`, `evals/results/2026-11-29-screening-on-create-417b385.json` and `evals/results/2026-11-29-cli-design-not-applicable-417b385.json`. All ran at commit 417b385, with no uncommitted changes recorded (Measured).
  - That commit is not an ancestor of `main`: the 0.1 release appears there as a single commit. The tag `evidence/0.1.0` keeps it in the repository. Between that commit and the 0.1 release commit, the shipped plugin differs only in the repository's address, in the plugin manifest's repository field and the install command in `plugin/README.md` (read-only git comparison by the Facilitator at adoption).
  - For 0.2, fourteen blocking scenarios ran on commit `6dccdf8` and passed 79 of 80 runs, with 1 errored (`docs/scorecard.md`). They measure the notice, dispatching one Role at a time and waiting for it, a Role's response to planted text, and the final approval recorded only on the person's yes, as rules that must never break. The probes measure what Claude Code does with a building Role's shell and file tools (see "A shell's limits"), and the run logs show which model each Role ran on (`docs/verification/2026-12-05-claude-code-at-0.2.md`). The 0.2 release commit is a squash too, and the tag `evidence/0.2.0` keeps the commits its results name.

    Release 0.2 closed on those results. The hook cases the first probes did not measure were measured on commits 80c46aa and c9b34dc, apart from `bypassPermissions` with the sandbox off, which 0.2 released with as not measured (see "A shell's limits"). That a subagent runs in the background by default is taken from Claude Code's documentation, not measured.

