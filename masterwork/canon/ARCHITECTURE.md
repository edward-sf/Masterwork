# Architecture

The system's structure, stack, and constraints as they are now. Owned by the Technical Architect.

<!-- Decisions and their reasons live in decision records (canon:decisions/ and the record's four-digit number); cite them here rather than repeating them. Record Roles, never people. -->

This document describes the plugin as it is in the repository: the Workshop core of release 0.1, plus the parts of the Factory built so far.

- **Production state in `mw`.** An approved package with a plan runs task by task and stage by stage.
  - Each stage's file must have the form its stage needs.
  - A record of what each build changed is computed by `mw` itself.
  - So is a record of git's own state.
  - A fingerprint of the package's folder shows whether production moved while a Role worked.
- **The Production Planner**, the first Factory Role, which writes a package's production plan.
- **Three building Roles**, the Engineer, the Test Engineer and the Code Reviewer, which ship as agents. Two of them, the Engineer and the Test Engineer, have a shell.
- **The build command**, `/masterwork:build-package`. It runs an agreed plan task by task through build, test and review, and dispatches one fresh building Role per stage.

The run stops where the closing stages begin, because no Role in this version works the package review. A package run with a plan cannot yet be finished (canon:decisions/0015). The Security Reviewer, the final approval and the Integrator are not built.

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
  - eleven Role agents in `plugin/agents/`: seven Workshop Roles, the Production Planner and the three building Roles.
- **Code**, the state tool `mw`: `plugin/scripts/mw.py` is a thin entry point to the `plugin/scripts/masterwork/` package. There is also one hook script, `plugin/scripts/hook_session.py`.

**The main path for a work package:**

1. The person runs a skill, for example `/masterwork:new-feature`.
2. The skill tells the main session to read the Facilitator guide and act as the Workshop Facilitator.
3. The Facilitator dispatches Roles as subagents. They read files and write their drafts under `.masterwork/packages/<name>/`.
4. The Facilitator records every state change by running `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mw.py" <subcommand>`. `mw` checks the change, updates `package.md`, and appends to `decision-log.md`.
5. Once the package is approved and the human has built the change with their own tools, `mw package finish` copies the drafts into `masterwork/canon/` as uncommitted files and archives the package.

**When the person asks, in their own words, for Masterwork to build a package, or for a plan:**

1. The Facilitator first says what a plan is for: it is carried out by `/masterwork:build-package`, and the package review and approval that would close the work are not in this version. Only on a yes does it bring in the Production Planner, late in shaping.
2. The Planner writes `production-plan.md`: the tasks in its frontmatter and one card per task in its body.
3. The Security Engineer reads the plan. The Facilitator records the outcome of that read with `mw screening plan-read`.
4. The person approves the plan together with the spec. Approval checks the plan, needs a recorded security read of the plan as it is now, and records the plan's hash. (Instruction: the guide's "The production plan" and "Approval". Code: `state._check_approval`.)
5. `mw` can then hold the package's production state, through `mw production` commands.

**When an agreed package has a plan, and the person runs `/masterwork:build-package`** (Instruction: `plugin/skills/build-package/SKILL.md` and the guide's "Running production"):

1. The main session reads the guide and acts as the Facilitator.
2. Before `mw production start`, and before the first dispatch in every later session that picks the run up again, it tells the person what running the building Roles means, and goes on only on their yes.
3. For each stage, it runs `mw production dispatch`. `mw` begins the stage under a new step and prints the Role, the paths, the dispatch text and a `since` value.
4. The session starts that one Role with the printed text as its whole prompt, and waits for its return.
5. It then records the stage with `mw production pass` or `mw production fail`, giving `--since`.
6. The run goes on until `dispatch` is refused at the closing stages. The session then tells the person what was recorded and what was left uncommitted.
7. No Role runs `mw`.

**The three building Roles ship.**

- Claude Code gives a plugin no way to keep one of its agents out of Claude Code's own choice of helper. So these Roles can be chosen in any session, not only by the build command.
- What stops them working without a card from production is their instructions (Instruction: `roles/engineer.md`, `roles/test-engineer.md`, `roles/code-reviewer.md`).
- They were held out of the plugin until a command could give them a task (canon:decisions/0022). This package released them together with that command, after the checks the Security and Privacy Engineers set were built.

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
- **Commands named.** Instruction text may name only the `/masterwork:` commands that ship (Code: `tests/test_skills.py::test_no_instruction_mentions_the_old_model`). `mw`'s own output may name only slash commands that ship as skills (Code: `tests/test_skills.py::test_mw_names_only_slash_commands_that_ship`). No instruction names `mw production answer` (Code: `tests/test_skills.py::test_no_instruction_records_an_answer_to_the_closing_steps`).
- **A package in production.** `finish-package` says that a run has started and cannot be closed off yet (Code: `tests/test_skills.py::test_finish_package_handles_a_package_in_production`).
- **The building Roles.** Only the `build-package` skill and the guide's "Running production" section name the three building Roles as something to dispatch, by id or by name. No other skill and no Workshop Role does (Code: `tests/test_skills.py::test_only_the_build_command_dispatches_the_building_roles`).

### Facilitator guide (`plugin/facilitator/FACILITATOR.md`)

Generated from `roles/workshop-facilitator.md` and `roles/_preamble.md`.

- It is not a subagent: the main session reads it and acts on it. In a package, it is the only Role that talks to the person and the only one that runs `mw`. That includes the session running the build command (Instruction: the guide and `roles/_preamble.md`).
- Its frontmatter names a model, but the main session reads the file as text, so nothing in the repository shows that field taking effect (Observed).

**"The production plan"** sits between "Keeping the spec current" and "Approval". It says when the Production Planner is brought in:

- only when the person asks, after a fixed question that says what the plan is for and that the work cannot yet be closed off once it has been run;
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

After approval with a plan, "Approval" names `/masterwork:build-package` as the next thing to do. "Building and finishing" keeps the route for building by hand: amend, then `mw production set-aside`, then the spec agreed again. That route now covers a package in production as well (Instruction).

**"Running production"** sits between "Approval" and "Building and finishing" (test `test_guide_running_production_sits_between_approval_and_building`). The `build-package` skill reads the guide and follows this section (test `test_build_package_reads_the_guide_and_follows_running_production`). It is Instruction throughout, each point pinned by a phrase or order test in `tests/test_skills.py`.

- **The notice.** One notice of nine numbered points, given once in each session: before `mw production start`, or before the first dispatch of a resumed run. A yes from an earlier session does not count, and the session goes on only on the person's yes in this conversation. The notice says:
  - two Roles will run commands with the person's own access, and what those commands print goes to the model;
  - the person's own permission mode, deny rules and sandbox apply, and Masterwork can't see any of these settings;
  - commands see the session's environment, secrets included, unless the person's settings hide them;
  - files change in place and are left uncommitted, git is not changed, and the person's own uncommitted work stays beside the changes;
  - short reports are kept in `.masterwork/` and not deleted, and Claude Code keeps its own history of the session;
  - the run stops if git is changed;
  - a saved permission (`.claude/settings.local.json`) pauses the run until the person says it was them, and in a worktree that file is outside the project, where Masterwork can't see it.

  The yes is not recorded through `mw`. Tests: `test_the_notice_names_each_point_and_asks_last`, `test_guide_gives_the_notice_before_start_and_before_the_first_dispatch_on_resuming`.
- **Each step.**
  - Run `mw production dispatch`, then start the printed Role with the text between the lines that mark where the dispatch text begins and ends as the whole prompt, and nothing added.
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

  Test: `test_guide_rules_for_a_run`.
- **Where the run stops to ask the person.** Production moved while a Role worked. At a test's dispatch, risky kinds of file. A settings or git change to accept or not: the session shows the path and never the contents, and never suggests who made it. A task's next build would be its third try. A Role reported text that tried to instruct it. A Role returned `blocked`. Git's own settings changed. A stage file held personal data and was sent back to be rewritten.

  After a refusal for git's own settings or for where git is, `mw production start` is not run again for that package until the person says they have looked at the repository's git settings. Tests: `test_guide_stops_where_a_person_is_needed`, `test_guide_does_not_start_again_after_a_git_settings_refusal_until_the_person_has_looked`.
- **At the end of the last task.** The session says:
  - that the work cannot be closed off in this version;
  - what `mw` recorded, and that this is not a promise the work is right;
  - that Masterwork changed nothing in git;
  - the files left uncommitted, by path from each task's latest change record, never as a diff;
  - what Masterwork can't see;
  - that the reports stay.

  It gives the by-hand route only if the person asks how to finish. Test: `test_guide_gives_the_by_hand_route_at_the_end_only_when_asked`.
- **No instruction records an answer to the closing steps** (test `test_no_instruction_records_an_answer_to_the_closing_steps`).

The Security Engineer's screening Method says what to look for when the material includes a plan (Instruction: `roles/security-engineer.md`; test `tests/test_roster_contract.py::test_security_screening_reads_a_production_plan`).

### Role agents (`plugin/agents/*.md`)

Eleven subagents ship.

- **Seven Workshop Roles:** product-strategist, technical-architect, security-engineer, privacy-engineer, experience-designer, visual-designer, accessibility-specialist.
- **Four Factory Roles:** production-planner, engineer, test-engineer, code-reviewer.

Each is generated from `roles/<id>.md`, with the shared preamble prepended.

- **Frontmatter.** A generated agent's frontmatter holds only `name`, `description`, `model` and `tools` (Code: `build_roles._render`; test `tests/test_roster_contract.py::test_generated_frontmatter_holds_only_four_keys`). No building Role carries a `background` key. Whether a plugin's agent may carry one, and whether `false` would change anything, is inferred from Claude Code's documentation, not checked.
- **Tools.** Every shipped agent carries `Read, Glob, Grep, Write, Edit`. Exactly two, the Engineer and the Test Engineer, also carry `Bash` (Code: `tests/test_roster_contract.py::test_only_the_engineer_and_the_test_engineer_ship_with_a_shell`, which reads the files in `plugin/agents/` and asserts the exact map). No agent has web access or connectors, and none lists the Agent tool, so none can start another subagent (Claude Code's documentation, read for this package; not tested live). The nine Roles without a shell cannot run `mw` or git.
- **Writing.** A Role has `Write` and `Edit`, so "write only your own files" is an Instruction (`roles/_preamble.md`), not a limit in code. A Role can therefore write a production plan or a stage file, though only a Role with a shell can run the command that accepts one. Production's fingerprint catches a write in the package folder made while a stage was being worked (see Interfaces).
- **The preamble's shell sentence.** Two of the preamble's rules ("Masterwork writes files and leaves git to the human" and "Say what you could not reach") say "Unless your tools include a shell, you have none" (Instruction; test `tests/test_roster_contract.py::test_preamble_says_what_to_do_about_something_out_of_reach`).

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
- **The Code Reviewer** treats the earlier stage files as claims. It fails a change outside Touches, a change to agent or tool settings, CI, hooks or dependency manifests, a new network call or process start, and a credential in code. It reports personal data newly sent anywhere (`test_the_code_reviewer_checks_claims_scope_and_data_flows`).
- **Examples.** Each Role's Output example passes `mw`'s stage-file check (`test_each_stage_roles_example_passes_mws_check`, `test_the_failing_examples_are_in_the_form_a_fail_needs`).

The git-rule scan, the `mw.py` scan and the old-model scan read their shipped text.

**A shell's limits.** From Claude Code's documentation, read twice and not tested live:

- An agent file cannot limit which commands its shell runs.
- A plugin agent cannot carry its own hooks or permission mode.
- A subagent follows the main conversation's permission mode, so prompts the person skipped are skipped for it too. The person's own deny rules apply to it.
- The shell sandbox is the person's to turn on. When on, it covers a subagent's shell commands, but not its file tools, and those commands still see the session's environment.
- A subagent started from the main conversation runs in the background by default.

So what a building Role's shell may do is limited only by its instructions and by the person's own Claude Code settings, which Masterwork can neither set nor see. Behind those stand `mw`'s checks after the fact (see Change records, and the git state). A Role with a shell could run `mw`, change git, or write outside the project, and nothing in Masterwork's code stops it. `mw` refuses the next pass when it sees the result. A project's own tests may reach the network through the project's code: the rule against reaching the network concerns the commands a Role chooses (Instruction).

### Roster (`plugin/scripts/masterwork/roster.json`)

Generated by `tools/build_roles.py`. It lists the twelve Roles (Code: `tests/test_roster_contract.py::test_twelve_roles`).

- **Fields.** For each Role: name, half, disciplines, `dangerous`, tier, mode, and its `reads` and `artifacts` references.
- **Dangerous Roles.** A Role is dangerous when a discipline contains "security", "privacy", "compliance" or "legal" (Code: `build_roles._is_dangerous`; test `tests/test_roster_contract.py::test_dangerous_roles`).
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

So `package:<role-id>/...` belongs to that Role, `package:production-plan.md` belongs to the Production Planner, and each Standard stage's file belongs to its building Role. The build allows `*` only in the stage-file form (Code: `build_roles._validate`; test `tests/test_build_roles.py::test_a_star_is_allowed_only_as_a_stage_file_artifact`).

The pattern match is in `escalation.stage_of_pattern` and `escalation._package_owner` (tests `tests/test_escalation.py::test_each_stage_file_is_owned_by_its_stage_role`, `test_the_stage_pattern_owns_only_a_task_id_part`, `test_the_shipped_roster_owns_each_standard_stage_file`). The refusal that lists owned paths names stage files in one phrase and never shows a `*` (test `test_the_refusal_names_stage_files_in_one_phrase_and_never_shows_a_star`).

`escalation.stage_owner(stage_id, roster=None)` returns the Role whose roster artifacts hold `package:factory/*/<stage>.md`, read from the plugin's own roster, or none. The closing stages have no owner.

**Unsafe references.** Ownership is read only from the plugin's own roster. Any `canon:` or `package:` reference with an empty, `.` or `..` part is refused before the index or ownership is looked at, so `package:production-plan.md/../spec.md` cannot borrow the Planner's ownership.

**References that cannot be contested.** A disagreement can be opened only on a `package:` reference that has an owner. So these are refused:

- `package:spec.md`, `package:decision-log.md`, `package:adrs/`, `package:package.md` and `package:canon/`;
- anything under `factory/` other than a Standard stage's file;
- the Facilitator's own folder.

The Facilitator never settles a disagreement. Escalations open only while shaping, so a stage file is not contested during a run. Code: `escalation._parse_artifacts`, `escalation._package_owner`, `escalation._check_package_refs`, `refs.has_unsafe_part`. Tests: `tests/test_escalation.py::test_the_production_plan_is_owned_by_the_production_planner`, `test_spec_decision_log_and_adrs_still_have_no_owner`, `test_a_reference_with_an_empty_dot_or_dotdot_part_is_refused_before_ownership`, `test_ownership_comes_only_from_the_plugin_roster`.

**The review table.** The review command's table lists the seven Workshop Roles. Its test compares it with the roster's Roles of half `workshop`, less the Facilitator, so a Factory Role is not offered for a review (Code: `tests/test_skills.py::test_review_skill_maps_every_name_to_a_roster_role`).

### The `mw` package (`plugin/scripts/masterwork/`)

| Module | Responsibility | Depends on |
|---|---|---|
| `cli.py` | Argument parsing, dispatch, output and exit codes | every module below |
| `state.py` | The package state machine; the approval checks, including validating a production plan and its formats, requiring a matching security read of the plan, and recording the plan's hash; `amend`; the check that the plan is still as approved | `package`, `screening`, `escalation`, `conflicts`, `plan` |
| `package.py` | The manifest (`package.md`) model, load and save, create, resume, list, the current-package pointer, spec and document hashes | `project`, `canon`, `frontmatter`, `briefs` |
| `plan.py` | Reading and checking a package's `production-plan.md` (its characters, frontmatter and body) and the shipped format files; the plan's problems as a `Report`; the plan's hash; one card's exact text (`card_text`). No writes | `package`, `project`, `frontmatter`, `yamlsub`, `refs`, `escalation` (roster and shipped index), standard library `unicodedata` |
| `production.py` | Production state: start, dispatch, pass, fail, answers at a stage that waits for a person, accepting a change the person made, notes, reopening, status; the package folder's fingerprint; checking stage files through `stages`; taking and comparing change records and git's state through `changes`; writing `card.md` and `factory/notes.md`; setting a plan aside; what finishing needs of production | `package`, `plan`, `state`, `stages`, `changes`, `project`, `frontmatter`, `yamlsub`, `escalation`, `screening` (decision-log append) |
| `stages.py` | The stage library's file contracts (`CONTRACTS`), keyed by stage id: header keys, body parts, and the checks every stage file gets (`check`); the project and home paths a stage file, record or note may not hold (`private_paths`) | `plan` (line, fence and heading readers, character check, `Report`), `frontmatter` |
| `changes.py` | Looks at a card's Touches (`look`), at the watched agent-settings paths (`look_at_settings`, `is_watched`), through `git status` (`look_through_git`) and at git's own state (`look_at_git`, `git_differing`, `git_kinds`, `acceptable`); the risky categories (`CATEGORIES`, `categorise`, `risky_said`); the before, change, outside and unrecorded records | `project`, `gitops`, `plan` (character check), `stages` (`private_paths`), standard library `hashlib`, `json`, `os`, `stat` |
| `screening.py` | Security and privacy screening outcomes; the security read of a production plan (`plan_read`, `plan_read_problem`, `plan_read_line`); appends to the decision log | `package`, `plan` and `escalation` (imported inside the plan-read functions) |
| `escalation.py` | Classifying, opening, settling and resolving disagreements; ownership of references, stage-file patterns included; the Role that works a stage (`stage_owner`); paused Roles; the human-decision check for leaving out a dangerous document | `roster.json`, `canon`, `refs`, `package`, `project` |
| `canonedit.py` | Document states in the package's drafted index, declared amendments, and document starting points (baselines) | `canon`, `escalation`, `package`, `refs` |
| `conflicts.py` | Overlapping declared amendments across open packages | `package`, `refs` |
| `finish.py` | Finishing (write drafts and decision records, archive) and abandoning | `package`, `state`, `production`, `escalation`, `briefs`, `frontmatter`, `project` |
| `briefs.py` | Feature briefs and exploration records | `frontmatter`, `project` |
| `canon.py` | Reading and writing the documents index | `frontmatter` |
| `project.py` | Project layout, root discovery, the self-ignoring workfile folder, scaffolding, the symbolic-link refusal; `read_bounded`, the one reader for the plan, stage files, notes and `mw`'s records; `write_own`, the writer for files `mw` owns under a package | `gitops` |
| `gitops.py` | The only place git is run, through a read-only allowlist, with optional locks off; output read as UTF-8, with `NotText` for anything else | standard library `os`, `subprocess` |
| `hooks.py` | The session-start notice and the per-user folder | `gitops`, `migrate`, `package`, `project` |
| `migrate.py` | Schema-version check, production plans included | `frontmatter`, `package`, `project`, `yamlsub` |
| `refs.py` | Parsing and overlap of `canon:`, `package:`, `brief:` references; `section_id`, the one rule for a heading's section name; `has_unsafe_part` | none |
| `frontmatter.py`, `yamlsub.py` | Markdown frontmatter and a hand-written YAML subset | none |

### Formats (`plugin/formats/*.yaml`)

Formats are shipped data, read only from the plugin's own `formats/` folder (`project.FORMATS`), never from the project or the package (Code: `plan.load_format`, `plan.task_formats`; test `tests/test_plan.py::test_a_formats_folder_in_the_project_or_the_package_is_ignored`). The Production Planner reads them as files, given their path by the Facilitator (Instruction).

There are two files:

- **`standard.yaml`**: each task's stages. `build` is a work stage. `test` and `review` are check stages, and each goes back to `build` on a fail.
- **`closing.yaml`**: run once for the package, after its last task, under the reserved task id `package`. It has `package-review` (check) and `human-approval` (a stage that waits for a person). A failure or rejection at either reopens tasks.

**What a format can say.**

- A stage's kind (`work`, `check`, `gate`) has its meaning in `production.py`, and a stage's file contract is in `stages.py`. A format composes stages; it cannot define a kind or a contract.
- Format validation requires exactly `schema_version` (1), `id` (matching the file name) and `stages`.
- Stage ids must be shaped like package names, unique, and not `waiting` or `done`, which the production record uses for a task's own state.
- A work stage has no `on_fail`. A check or gate has an `on_fail` naming an earlier stage, or `reopen` in the closing sequence only. (Code: `plan._format_problem`, `plan.RESERVED_STAGES`; tests `tests/test_plan.py::test_every_shipped_format_file_is_valid`, `test_the_standard_format_is_build_test_review_with_checks_going_back_to_build`, `test_the_closing_sequence_is_a_review_then_a_human_gate_and_both_reopen`.)

**Ownership of stages.** Each stage of the Standard format is owned by exactly one shipped Role (Code: `tests/test_roster_contract.py::test_each_standard_stage_has_exactly_one_owner`). The closing stages have no owning Role, so `mw production dispatch` refuses them.

**Damage and other formats.** A damaged format file is an error (exit 1), not a refusal (Code: `plan.load_format`; tests `tests/test_plan.py::test_a_damaged_format_file_is_an_error_not_a_refusal`, `tests/test_production.py::test_a_damaged_shipped_format_is_an_error_for_every_command`). No other format exists.

### Session-start hook (`plugin/hooks/hooks.json`, `plugin/scripts/hook_session.py`)

- **The only hook.** The plugin's only hook is `SessionStart` (Code: test `tests/test_hooks_json.py::test_hooks_json_holds_only_session_start`). No hook checks the building Roles' shell commands (canon:decisions/0023).
- **What it does.** It reads the project and prints a context note suggesting onboarding or adoption. It names open packages by folder name only, and only names matching the package-name pattern (Code: `package._is_open`; test `tests/test_promises.py::test_the_session_notice_names_only_valid_package_names`). It also reports schema problems, production plans included.
- **What it never does.** It writes nothing. It returns exit 0 on any input or error (Code: `hooks.run_entry` and the guarded import in `hook_session.py`; test `tests/test_hooks_json.py::test_the_hook_does_not_fail_closed`).

### Templates (`plugin/templates/`)

The templates are:

- the package files (the manifest template carries `schema_version: 3`);
- the seven document templates;
- the documents index;
- `config.yaml`;
- the decision-record template, the brief template and the escalation card.

There is no production-plan or stage-file template. The plan's form is in the Production Planner's Output section. The stage files' forms are in `stages.py` and in the building Roles' Output sections.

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
- **`tests/`**: the pytest suite, with no model calls. Much of it asserts on the wording of instruction files and public documents.
  - Production is covered by `tests/test_plan.py`, `tests/test_production.py`, `tests/test_dispatch.py` (dispatch, the fingerprint, git's state, the looks at every check, risky kinds, accepting a change, notes), `tests/test_stages.py` and `tests/test_changes.py`, with changes in `tests/test_state.py`, `tests/test_screening.py`, `tests/test_package.py`, `tests/test_finish.py` and `tests/test_migrate.py`.
  - The Roles are covered in `tests/test_roster_contract.py` and `tests/test_build_roles.py`, and ownership in `tests/test_escalation.py`.
  - The promises about shipped code are covered in `tests/test_promises.py`.
- **`evals/`**: live runs of the real plugin through the `claude` CLI against fixture projects (`evals/run.py`, `evals/scenarios/`), and the shaping comparison (`evals/comparison/`).
  - The runner itself initializes git in temporary copies as test setup. That is evaluation tooling, not Masterwork.
  - Fixtures and change cards under `evals/` are test material, not Masterwork's own data or decisions.
  - No eval covers production, the Production Planner, the building Roles or the build command. The blocking scenarios for them, L1 to L11, are listed in the package that added the command and are not yet written.

## Stack

- **Runtime:** Python 3.9 or later, standard library only, for everything in `plugin/scripts/`. Every import is the plugin's own package or one of an explicit allowlist of standard-library modules, kept in the test. On Python 3.10 and later, that allowlist is checked against `sys.stdlib_module_names`; that check is skipped on 3.9 (Code: tests `tests/test_promises.py::test_shipped_code_imports_only_allowed_modules`, `test_the_allowed_modules_are_in_the_standard_library`; canon:decisions/0029). Python 3.9 compatibility is checked by CI running the suite on 3.9.
- **Host:** Claude Code, which loads the plugin through `plugin/.claude-plugin/plugin.json` (name, version 0.1.0, description, license Apache-2.0, an author field and a repository field). It expands `${CLAUDE_PLUGIN_ROOT}` in skills and the hook command.
- **External program:** `git`, read only, when the project is a repository. `mw` works without git (Code: `project.find_root`; tests `tests/test_finish.py::test_finish_works_outside_a_git_repository`, `tests/test_changes.py::test_works_outside_a_git_repository`).
- **Models:** chosen per Role by tier in `roles/tiers.yaml`, and written into each agent's `model` field at build time.
- **Development:** pytest (`requirements-dev.txt`: `pytest>=7,<9`). `pytest.ini` puts `plugin/scripts` and `tools` on the import path. CI (`.github/workflows/ci.yml`) runs the suite, `tools/build_roles.py --check` and `tools/check_compliance.py plugin` on Python 3.9, 3.10, 3.11, 3.12, 3.13 and the current 3.x, with the 3.9 job on Ubuntu 24.04. CI runs no evals.
- **Network:** the plugin's code imports no network module and makes no network calls. It calls no `eval`, `exec`, `compile` or `__import__`, and imports no dynamic-code or serialisation module. Only `gitops.py` starts a process, always from a list and never through a shell (Code: tests `tests/test_promises.py::test_no_network_module_is_allowed`, `test_no_eval_exec_or_dynamic_import`, `test_only_gitops_starts_a_process`). The `claude` CLI that hosts the plugin is outside this repository.

## Interfaces

### Skills and the Facilitator to `mw`

The only way an instruction changes package state is by running `mw` in the exact form `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mw.py" <subcommand>`, one call per Bash command, with package names and free text in single quotes (Instruction: the skills and the Facilitator guide). `tests/test_skills.py::test_skills_show_mw_only_in_the_exact_form` checks that every `mw.py` mention in each skill is in that form, with no shell variables. The form is a rule for the instruction text; `mw` itself accepts any invocation. No agent text names `mw.py` (Code: `tests/test_roster_contract.py::test_no_agent_text_names_mw_py`).

Subcommands (Code: `cli._build_parser`):

- `package create|status|list|resume|advance|amend|finish|abandon|conflicts`
- `production start|dispatch|pass|fail|answer|accept-change|note|status|set-aside`
- `screening record|reviewed|plan-read`
- `escalation open|settle|resolve|paused-roles`
- `canon set-state|amend|baseline`
- `brief create|status|list`
- `exploration record`
- `migrate check`
- `onboarding mark-toured`

Most package commands, the `production` commands included, take an optional package name, and otherwise act on the current package named in `.masterwork/current` (Code: `cli._named`, `package.resolve`; tests `tests/test_cli_names.py`, `tests/test_production.py::test_the_package_name_is_optional_for_production_commands`, `test_an_unknown_package_is_refused_by_every_production_command`).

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

**Production commands** (Code: `production.py`, `cli._production`; tests `tests/test_production.py`):

- **`production start`** moves an approved package with a production plan to `in-production`, and begins the first task at its first stage. With git, its output also gives how many files git listed outside the first card's Touches when it began, which are left as they are and not counted as the build's. Without git, it says that it cannot tell (Observed: `production.start`).
- **`production dispatch`** prepares the current stage for one building Role (see "Dispatching a stage" below).
- **`production pass <task> <stage> --since <value>`** accepts the current stage's file and moves on. It is refused at a stage that waits for a person. For a work stage, it also takes the change record (see Change records).
- **`production fail <task> <stage> --since <value> [--reopen <tasks>]`** is for a check stage whose file reports a failure.
  - It is refused at a work stage and at a stage that waits for a person.
  - At the closing `package-review`, `--reopen` is required. Anywhere else it is refused.
- **`production answer <task> <stage> approve|reject --note '<text>' [--reopen <tasks>]`** records an answer at a stage that waits for a person. It is the only way past one. Rejecting the closing approval needs `--reopen`; approving refuses it. It takes no `--since`.
- **`production accept-change <task> <stage> <record-sha256> --since <value> --note '<text>'`** records the person's acceptance of a change they made themselves (see "Accepting a change the person made").
- **`production note <task> --note '<text>'`** appends one line to the package's notes (see "Notes").
- **`production status`** shows:
  - each task's format, stage and attempt;
  - each answer's identifier and outcome;
  - a `change records:` block, with one row per task that has a record: its step, its counts, and whether git was used to look outside Touches, ending with `record at <path>`. A `risky kinds:` line follows a row whose build found some.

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

**Dispatching a stage** (Code: `production.dispatch`, `escalation.stage_owner`; tests in `tests/test_dispatch.py`). `mw production dispatch [<package>]`:

1. Is refused unless the package is in production with the spec and plan as approved (test `test_dispatch_is_refused_when_not_in_production`).
2. Is refused when production is complete, at a stage that waits for a person, and at any stage no Role of the plugin's roster owns. For the closing task, the refusal says that no Role in this version works the review and approval of the whole package, that the run ends there, and that the package cannot be finished yet. For any other stage, it says the plugin may not be installed whole. Tests: `test_dispatch_is_refused_at_the_final_checks`, `test_dispatch_is_refused_at_every_stage_while_no_role_owns_it`.
3. For a plan task, compares git's state with the task's before record (see "Git's own state"), and is refused on a difference before anything changes. It runs no `git status` for this unless the differing kinds can all be accepted, and git's own settings were found unchanged first (see "Accepting a change the person made"). On a refusal whose kinds can be accepted, it writes the refusal record and prints its path and SHA-256 and a `since` value. Test: `test_a_git_change_stops_a_dispatch_and_prints_a_since_value`.
4. Begins the current stage again under a new step. It rewrites `card.md`, and keeps the before record, the change record's entry and the attempt. It saves with no decision-log line. Tests: `test_dispatch_begins_the_stage_under_a_new_step_and_rewrites_the_card`, `test_dispatch_keeps_the_before_record_the_change_record_and_the_attempt`.
5. Prints, one item to a line, each line ending in its value:
   - the task, stage, step and attempt;
   - `Role:` and `subagent_type: masterwork:<role-id>`;
   - at a check whose build found any, the risky kinds (at a test with a sentence saying the next step runs the project's commands with those files as they are, and at a review the kinds only);
   - one instruction line;
   - the dispatch text between the lines `dispatch text begins` and `dispatch text ends`: the package, task, stage and step; the header keys the stage file needs; the card's path; the stage file's path; at a check, the change record's path and its SHA-256 as the `changes` value; and the Role's scratch folder for the task;
   - last, `since <value>`.

   The text holds only ids, numbers, paths `mw` built and that hash. Tests: `test_dispatch_names_the_role_that_owns_the_stage_and_prints_the_whole_text`, `test_dispatch_at_a_check_gives_the_change_record_path_and_hash`, `test_every_line_of_the_dispatch_ends_with_its_value_and_names_only_header_keys_mw_knows`.

Because every dispatch issues a new step, a stage file written before it can never pass. Picking a run up in a new session is simply a dispatch (test `test_a_stage_file_written_before_a_resume_cannot_pass`). Step numbers therefore rise at every dispatch, and the step a pass issues when it moves the run on is never used by a file (Observed).

**The fingerprint and `--since`** (Code: `production._fingerprint`, and `production.fingerprint` for the tests; tests in `tests/test_dispatch.py`).

- **What it covers.** It is one SHA-256 over a look at the whole package folder, `.masterwork/packages/<name>/`: every file by relative path, kind and hash, links recorded and never followed, and cache folder names not skipped. That includes `package.md`, the decision log, every stage file, `card.md`, the records, `canon/`, `adrs/`, `factory/notes.md` and every Role's folder.
- **What it leaves out.** Exactly these, by exact path:
  - the current stage's own file;
  - the scratch folder of the Role that owns the stage, for this task, `<role-id>/<task>`;
  - `factory/<task>/outside-<s>.json` and `unrecorded-<s>.json` at the current step, which `mw` itself writes on a refusal.

  The same names at an earlier step are covered.
- **Caps.** `production.PACKAGE_MAX_ENTRIES` (10,000) and `PACKAGE_MAX_BYTES` (256 MiB). A look past a cap, or one meeting a name that cannot be recorded, gives no value, and the command that needs one is refused (test `test_a_package_folder_past_its_cap_cannot_be_dispatched_or_passed`, which covers `dispatch` and `pass`, at both caps).
- **Where it is printed.** Only by `dispatch` (also when refused for a git change that can be accepted) and by `accept-change`. No file `mw` writes holds it (test `test_no_file_mw_writes_holds_the_since_value`, which covers the values printed by a dispatch, a refused dispatch and an acceptance).
- **What `pass`, `fail` and `accept-change` do with it.** At the command line, `--since` is required for a stage that a Role of the roster owns. A missing value is refused in plain words, not as a usage error. The closing stages, which no Role owns, can still be passed or failed by hand without it.

  A value that differs from the fingerprint now is refused before anything else, changing nothing: production changed while the step was being worked on. The refusal tells the session to stop, run no other `mw` command, and tell the person. Tests:
  - `test_a_pass_or_fail_without_since_is_refused`;
  - `test_a_pass_is_refused_when_production_moved_during_the_stage`, over `package.md`, the decision log, another Role's folder, `card.md`, a before record, another stage of the task, another task's stage file, a draft under `canon/` or `adrs/`, another task's scratch, `factory/notes.md`, and a refusal record at an earlier step;
  - `test_the_stage_file_the_roles_own_scratch_and_mws_refusal_records_do_not_move_production`;
  - `test_a_fail_is_refused_when_production_moved`;
  - `test_accept_change_is_refused_when_production_moved`.
- **What it proves.** Only that no file in the package folder changed since the value was taken. A value is printed only by a dispatch, which issues the step, or by an acceptance. So a pass needs a dispatch for its step, and a Role that runs `mw` or writes in the package folder while it works is caught at the next pass. It does not show who made a change.
- **Inside Python.** The functions take `since=None` and `required=False`, and then skip the check. That is for the test suite, whose helper `tests/test_production.py::_with_since` gives the value as it is at the moment of the call (Observed).

**The order of checks at a pass** (Code: `production.pass_stage`):

1. the package, the task and stage, the refusal at a stage that waits for a person, and dependencies;
2. `--since`;
3. the stage file, which runs no git command;
4. for a plan task, git's state: first where git is, then git's own files, then its HEAD, refs, staging and index flags;
5. at a build: the change record (Touches, the settings paths, then `git status`) and the risky categories. At a check: the tree under Touches, then the settings paths and `git status`.

`git status` runs only after step 4 has passed (test `test_a_changed_git_setting_stops_the_pass_before_git_status_runs`). `fail` runs steps 1 to 3 only, so a check can always fail (tests `test_a_git_change_stops_a_test_and_a_review_pass_and_a_check_can_still_fail`, `test_a_settings_change_after_the_build_stops_the_test_pass_and_a_check_can_still_fail`).

**Accepting a change the person made** (Code: `production.accept_change`; tests in `tests/test_dispatch.py`). The guide runs it only on the person's own words, after showing the path and saying that Masterwork can't tell who made the change (Instruction).

- **The refusal record.** A refusal for a change to agent settings files, to files outside Touches, or to git's state writes `factory/<task>/outside-<s>.json` at the current step. It holds:
  - `paths`: files outside Touches that are not agent settings files;
  - `unnamed`;
  - `settings`: each differing agent settings file, with what it holds now;
  - `git`: each differing git-state label, with its hash now.
- **When git's kinds can all be accepted.** The refusal first looks at the agent settings files and, with git, runs `git status`, after git's own settings were found unchanged. It records everything that moved, so an acceptance is judged against all of it.
- **What the refusal prints.** The record's path and SHA-256. For git's own settings or where git is, which cannot be accepted, it prints the path only.
- **What `accept-change` needs, checked in this order and refused at the first that fails:**
  1. the task and stage are current, and are neither a stage that waits for a person nor the closing task;
  2. `--since` equals the fingerprint now;
  3. a refusal record at the current step exists and holds something;
  4. its SHA-256 is the one given;
  5. it holds no `paths` and no `unnamed`;
  6. its `git` labels are only `head`, `refs` and `staging`;
  7. the note is plain: not empty, at most 500 characters, no character that does not print, no project or home path, and the refusal never repeats it;
  8. git's state, the agent settings files and the look outside Touches now differ from the before record in exactly the record's ways, with the same values.

  Git's own settings (which include the index flags) and where git is can never be accepted.
- **Commits.** A commit can be accepted only when what `git status` lists outside Touches did not change with it: an empty commit, a commit of files under Touches, a new branch or tag, or a switch to the same tree. A commit of the person's own other uncommitted work changes that list, and is refused (Observed; the limit of decision record 0037).
- **What a refusal says to do next.** When an acceptance is refused because the record holds other changes, or because things changed again since the record was written, the refusal tells the session to run the command that was refused again, naming both `mw production pass <n> <t> <s>` and `mw production dispatch <n>`. The record may have been written by either.
- Tests: `test_accept_change_is_refused_without_a_refusal_at_this_step`, `test_accept_change_is_refused_with_the_wrong_record_sha256`, `test_accept_change_is_refused_for_a_change_outside_the_settings_paths`, `test_accept_change_is_refused_for_gits_own_settings_or_an_index_flag`, `test_accept_change_is_refused_after_the_settings_changed_again`, `test_accept_change_needs_a_plain_note_and_never_repeats_it`, `test_accept_change_after_a_refused_dispatch_needs_its_since_value`.
- **What it does.**
  - It writes a new before record under a newly issued step. The Touches part is unchanged, and the task's own step is unchanged. The agent settings part is as it is now, the settings entries in the outside part are as they are now, and the accepted git labels are as they are now.
  - It points the task's `before` mark at the new record.
  - It writes one decision-log entry, `## Accepted change: task <t>, stage <s>`, with the task, stage, step, the kinds accepted, the note, and "Recorded by: the session that ran mw, as the person's answer".
  - It prints the kinds and a new `since` value.

  `package.md` holds no note. Tests: `test_accept_change_takes_the_persons_settings_change_and_the_pass_goes_through`, `test_accept_change_takes_a_commit_the_person_made`, `test_recheck_covers_a_before_record_written_by_accept`.
- **Who answered.** As with every answer, nothing proves the person gave it (canon:decisions/0007).

**Notes** (Code: `production.note`; tests in `tests/test_dispatch.py`). `mw production note [<package>] <task> --note '<text>'`:

- It is allowed only in production, with the spec and plan as approved, for any task of the run, `package` included.
- The note is squeezed to one line and checked as an acceptance's note is. Each refusal names its rule, and never the text.
- `mw` reads `factory/notes.md` through `read_bounded`. It refuses a link or anything that is not a regular file, and creates the file with a `# Notes` heading if it is missing. It appends `- <task>, step <n>: <note>` through `write_own`, refusing past 256 KiB.
- It prints only `recorded a note for task <t>.`
- No command prints the notes, and finishing copies nothing from them into `masterwork/`.
- A note written while a step is being worked on moves the fingerprint, so the guide writes notes only after a pass or fail.

Tests: `test_a_note_is_written_only_to_the_notes_file`, `test_a_note_that_is_not_plain_is_refused_without_repeating_it`, `test_a_note_holding_the_project_or_home_path_is_refused`, `test_a_note_is_refused_outside_production_and_for_an_unknown_task`, `test_a_notes_file_behind_a_link_is_refused`, `test_no_command_prints_the_notes`, `test_finishing_by_hand_archives_the_notes_and_copies_nothing_from_them`.

**Naming tasks and stages.**

- `--reopen` takes comma-separated task ids.
- `task` and `stage` given to `pass`, `fail`, `answer` and `accept-change` must be the current ones. Naming any other is refused, and once production is complete, every stage command is refused (Code: `production._locate`; test `test_only_the_current_stage_can_be_passed`).
- A wrong number of words is a usage error, exit 1 (test `test_a_wrong_word_count_is_a_usage_error`).

**Where the run stands.** Each state-changing command ends with a position line, in this order (Code: `production._position`; tests `test_each_stage_passes_with_its_file_and_the_next_position_is_printed`, `test_the_position_line_ends_with_the_hash_and_prints_no_path_twice`):

1. the task, its stage and the step issued for that stage;
2. for a plan task, the path of its `card.md`;
3. the path of the file the stage needs, or the `answer` command it waits for;
4. at a check stage after a build, last, the path of the change record and its SHA-256.

**What a pass prints.**

- **A build's pass** prints the change record's counts and one sentence saying whether git was used to look outside Touches. Without git, it says that only the card's files and the agent settings files were seen. It always adds a line on risky kinds of file, before the line saying where the run now stands: the kinds found with a count of each, or "none found", and that the list is fixed and can miss a file (tests `test_build_pass_output_names_counts_not_paths`, `test_a_run_works_without_git_and_says_what_was_not_looked_at`, `tests/test_dispatch.py::test_a_build_pass_names_the_kinds_of_risky_change_and_no_path`).
- **A check's pass** says the files under Touches still match the change record (test `test_no_output_claims_the_work_was_done`).

**Help text.** The `--note` help says the note is one line of up to 500 characters in the recorder's own words, names Roles or "the human" and never people, and holds no personal data or secrets. The `production` help defines step, attempt and since. `dispatch`, `accept-change` and `note` have help of their own, and `pass`'s one-line help is "record a stage's file as passed and move to the next stage" (Code: `cli.NOTE_HELP`, `cli.PRODUCTION_HELP`, `cli.SINCE_HELP`, `cli.DISPATCH_HELP`, `cli.ACCEPT_HELP`, `cli.RUN_NOTE_HELP`; tests `test_help_defines_step_and_attempt_and_says_what_a_note_may_hold`, `tests/test_dispatch.py::test_help_defines_dispatch_since_accept_change_and_what_a_note_may_hold`). Whether a note keeps to that is not checked, beyond the refusals of `note` and `accept-change`.

**What production output contains.**

- Output and refusals print only:
  - validated ids, numbers and counts;
  - outcomes;
  - category labels from the shipped list;
  - git-state kind names from a fixed list;
  - hashes `mw` computed;
  - paths `mw` built from ids, relative to the project root;
  - slash commands that ship as skills.
- They never print:
  - a stage file's body or header text;
  - the plan's prose, keys, headings, references or paths;
  - a path from a card's Touches, from `git status`, from a watched path as found on disk, from any record, or from git's own folder;
  - a dependency or `--reopen` word that is not a task of the plan;
  - a task or stage word not shaped like an id;
  - a note.
- Code: `production.py`, `plan.py`, `stages.py`, `changes.py`. Tests:
  - `tests/test_production.py::test_text_from_files_never_reaches_any_output`, `test_names_of_project_files_never_reach_any_output`, `test_one_name_for_each_thing_in_what_mw_prints`. These two do not run `dispatch`, `accept-change` or `note`. The dispatch is checked for the plan's text in `tests/test_dispatch.py::test_dispatch_names_the_role_that_owns_the_stage_and_prints_the_whole_text`, and a note is never repeated (tests under Notes);
  - `test_text_from_a_plans_body_never_reaches_any_output`, which covers `package advance`, `package status`, `production start`, `production status`, `production set-aside` and `migrate check`;
  - `test_build_pass_output_names_counts_not_paths`, `test_reopen_refuses_an_unknown_task_without_repeating_the_word`, `test_a_task_or_stage_word_that_is_not_an_id_is_not_repeated`, `tests/test_dispatch.py::test_a_commit_during_a_build_stops_its_pass`;
  - every output in `tests/test_production.py` and `tests/test_dispatch.py`, which goes through a helper that refuses an absolute path, and anything that is not plain ASCII;
  - `tests/test_plan.py::test_each_plan_problem_is_named_without_repeating_the_plan` (the header), `test_no_body_problem_repeats_the_plan`;
  - `tests/test_stages.py::test_no_stage_file_problem_repeats_the_file`;
  - `tests/test_skills.py::test_mw_names_only_slash_commands_that_ship`.
- A problem in the plan or a stage file is named by task id, position, part label, item number, line number, the name of the rule it breaks, or a code point as `U+XXXX`. A header that cannot be parsed is named by line number only, because the parser's own message can quote the file.
- No output says that a passed stage means the work was built, tested or reviewed. It says what `mw` recorded, accepted or looked at (Observed in the wording).

**Exit codes in production.**

- Rule refusals are `GuardError`, exit 2 (test `test_functions_refuse_with_guard_errors_not_plain_ones`).
- These are errors (exit 1), not refusals:
  - a damaged shipped format file;
  - a package written by a newer Masterwork;
  - a plan that is not UTF-8 text, or whose header cannot be parsed;
  - a production record in `package.md` that is not in the form `mw` writes, including one whose task ids do not match the plan's.
- Code: `plan.load_format`, `package.load`, `plan._read`, `plan.load`, `production._context`, `production._load_run`. Tests: `test_a_record_that_mw_did_not_write_is_an_error`, `tests/test_plan.py::test_a_plan_that_is_not_utf8_is_an_error`, `test_a_header_that_cannot_be_parsed_is_an_error_naming_only_the_line`.

**Changes to existing commands** (Code: `state._hint`, `cli.py`, `production.status_line`, `production.before_finish`; tests `tests/test_production.py`, `tests/test_state.py::test_cli_advance_and_amend`):

- **`package advance`**, refused from `approved`, suggests `mw production start` if the package has a plan, or else `mw package finish`. From `in-production`, it suggests `mw package finish` once production is complete. The hint does not check whether the package has a plan.
- **`package amend`** from `in-production` prints a second line: production was reset, and the files under the package's `factory/` folder were left where they are. When a plan read had been recorded, it prints a line saying the plan needs a new read. With no read, it says nothing about one (tests `test_amending_an_approved_package_says_its_plan_needs_a_new_read`, `tests/test_state.py::test_amending_a_package_with_no_read_says_nothing_about_one`).
- **`package status`** adds the `security read of the plan:` line when the package has a plan, and one `production:` line only for a package approved with a plan or in production. Any other package's output is unchanged (tests `test_package_status_gains_lines_only_when_there_is_a_plan_or_a_run`, `test_package_status_without_a_plan_prints_what_it_always_printed`).
- **`package finish`** has two refusals for a package with a plan.
  - Never run: it names `/masterwork:build-package`, and the amend-then-set-aside route for building by hand.
  - Still in production: it says the closing steps are not in this version, and gives the same by-hand route.

**Output and exit codes, in general** (Code: `cli.main`; tests `tests/test_state.py::test_cli_refusal_exit_code`, `tests/test_project.py::test_usage_error_exit_1`):

- Everything prints to stdout, usage errors included.
- Exit 0 on success.
- Exit 2 with `refused: <reason>` when a rule refuses (`GuardError`).
- Exit 1 for other `MasterworkError`s, usage errors, and any unexpected exception, printed as one line with no traceback.
- `migrate check` exits 1 when it finds problems.

### The production plan (`.masterwork/packages/<name>/production-plan.md`)

**Who writes and reads it.** The Production Planner writes it (Instruction), and `mw` reads it but never writes it; `production set-aside` only moves it.

**How `mw` reads it.** Wherever `mw` reads the plan (approval, `production start`, every stage command, both status commands, `screening plan-read`'s hash, and finishing), it reads the file once, through `project.read_bounded`. It checks, in this order:

1. characters that do not print;
2. the frontmatter;
3. each task with no card;
4. the body's problems, in file order.

**How problems are reported.** `mw` refuses with all the problems in one message, one per line: at most 50 (`plan.MAX_LISTED`), then one line, not marked as a list item, saying how many more there are. The first line gives the total. (Code: `plan.load`, `plan.Report`, `plan.examine`, `plan.problems`; tests `tests/test_plan.py::test_every_problem_is_listed_at_once_one_per_line`, `test_at_most_50_problems_are_listed_then_a_count`.)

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
- a task id that does not match `^[a-z0-9][a-z0-9-]{0,48}$`, repeats, or is `package` (reserved for the closing sequence);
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
  - `package:<role-id>/<path>`, with no section, for a roster Role other than the Facilitator and other than a Role that owns a stage file, whose path has no empty, `.` or `..` part, backslash or control character;
  - `canon:<FILE>` or `canon:<FILE>#<section>` for one of the seven documents in the shipped index;
  - `canon:decisions/` followed by exactly four digits, such as `canon:decisions/0007`.

  `package:production-plan.md`, `decision-log.md`, `package.md`, `adrs` and `canon`, and a set-aside plan, cannot be cited. A card whose items cite nothing from the spec is refused. (Tests `test_each_needs_form_that_is_not_allowed_is_refused`, `test_a_card_with_no_spec_reference_is_refused`, `test_a_spec_section_that_does_not_exist_is_refused`, `test_the_spec_is_read_through_read_bounded`, `test_a_card_may_not_cite_a_stage_roles_folder`.)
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
- A plan behind a link, not a regular file, or over 256 KiB is refused (test `test_a_plan_behind_a_link_is_refused_and_never_read`).
- `migrate check`, and so the session-start hook:
  - reads the frontmatter only, never the body and never the character check (test `tests/test_migrate.py::test_migrate_check_never_reads_a_plans_body`);
  - skips a plan that is a link or not a regular file without opening it;
  - reports a plan whose header cannot be parsed by line number only.

### Stage files (`.masterwork/packages/<name>/factory/<task>/<stage>.md`)

**The path.** `mw` builds the path from the task and stage ids in its own record; it is never read from a file. The closing sequence uses the task id `package`.

**Who writes them.** The building Role of that stage, given the path and step by the dispatch text (Instruction). The session that runs the build never writes one (Instruction: the guide's "Running production").

**When a file is accepted.** A file is accepted at `pass` or `fail` only when all of these hold (Code: `project.read_bounded`, `production._check_artifact`, `stages.check`; tests `tests/test_plan.py::test_read_bounded_*`, `tests/test_production.py`, `tests/test_stages.py`):

- **No link.** No part of the path, from the project root down, is a symbolic link, dangling or not, and the resolved path lies inside the project (test `test_a_file_reached_through_a_link_is_refused_and_never_read`).
- **A regular file, within size.**
  - It is a regular file, checked with `lstat` before opening (test `test_a_fifo_at_the_files_path_is_refused_without_blocking`).
  - At most 256 KiB plus one byte is read, and a file over 256 KiB is refused, even one that grows after its size was checked.
  - It is UTF-8.
- **The right task, stage and step.** The header has `task` and `stage` as text equal to this task and stage, and `step` as a whole number, not a boolean, equal to the step `mw` issued when the stage began, which is the step of the latest dispatch.
- **Exactly the keys its stage defines** (test `test_a_header_key_the_stage_does_not_define_is_refused_by_rule`):
  - `build`: `task`, `stage`, `step`;
  - `test` and `review`: those, plus `outcome` and `changes`;
  - any other check: those three, plus `outcome`.

  `outcome` at a work stage is refused (test `test_an_outcome_at_a_work_stage_is_refused`).
- **The outcome.** At a check stage, `outcome` is `pass` or `fail` and matches the command (test `test_a_check_needs_an_outcome_that_matches_the_command`).
- **The change record.** At `test` and `review`, `changes` equals the SHA-256 `mw` recorded for the task's current change record. The value is compared as it is written on the line, with one pair of quotes allowed around it, so no reading of it can differ from what a person sees (tests `tests/test_stages.py::test_test_and_review_need_the_current_change_record`, `tests/test_production.py::test_a_test_or_review_must_name_the_current_change_record`).
- **No hidden text.** There is no character that does not print, under the plan's rule, and no `#` on a header line (tests `test_a_character_that_does_not_print_in_a_stage_file_is_refused`, `test_a_comment_in_a_stage_file_header_is_refused`).
- **No full paths.** No line holds the project root (as given or as resolved), or the home folder, as a fixed string. A line holding the project path is not also reported for the home path inside it. The home check is skipped when the home folder is empty, not absolute, or `/`. The refusal names the line and the kind of thing found, never the text (Code: `stages.private_paths`; tests `test_the_project_folders_full_path_is_refused_by_kind`, `test_the_home_folders_path_is_refused_by_kind`, `test_the_home_check_is_skipped_when_home_is_root`, `tests/test_production.py::test_a_stage_file_may_not_hold_the_projects_or_the_home_folders_path`). The match is on the text, so a path that only begins like the home folder's is refused too (Observed).
- **The body.** Only blank lines come between the header and the first part (test `test_only_blank_lines_come_before_the_first_part`). The body holds the parts its stage defines (`stages.CONTRACTS`), as `##` headings, once each, in order, none empty; a part holding only `- None.` counts as not empty (tests `test_build_needs_its_parts_in_order`, `test_a_part_with_nothing_in_it_is_refused`, `test_a_heading_inside_a_fence_is_not_a_part`):
  - `build`: `Built`, `Checked` (at least one item naming a command in backticks), `Left open`, `Untrusted content noticed`;
  - `test`: `Ran` (at least one command item), `Results`, `Untrusted content noticed`;
  - `review`: `Looked at`, `Findings`, `Untrusted content noticed`;
  - on `fail`, `Results` or `Findings` holds at least one item (test `test_a_failed_test_or_review_needs_an_item`);
  - a stage without a contract (`package-review` today) needs only some body text (test `test_a_stage_without_a_contract_keeps_todays_parts`).

Fences in a stage file are read as an ordinary Markdown reader reads them, not by the plan's strict rule. The hidden-markup rule does not apply to stage files.

The checks for header keys, characters, full paths and parts are listed together in one refusal: characters first, then the header, then full paths, then the parts, with missing parts last. At most 50 are listed, then a count (Code: `stages.check`; tests `test_all_problems_are_listed_at_once_and_in_order`, `test_problems_past_fifty_are_counted_not_listed`, `tests/test_production.py::test_every_problem_with_a_stage_file_is_listed_at_once`). The contracts are code, keyed by stage (canon:decisions/0025).

**What acceptance shows, and what it does not.**

- `mw` records the SHA-256 of each accepted file.
- The checks show that a file has the form its stage needs. They also show that it was written for this dispatch of this stage, and is not left over from an earlier dispatch, attempt or run: step numbers are never issued twice (tests `test_a_failed_check_goes_back_and_the_work_is_redone_under_a_new_step`, `test_a_file_from_a_run_before_an_amend_cannot_be_used_after_restarting`, `test_steps_only_ever_go_up`, `test_a_stage_file_written_before_a_resume_cannot_pass`). And a check file is bound to the exact change record it names. Where the file is rechecked later, they show it is unchanged since it was accepted.
- They do not show that the commands listed were run, that the results are true, or that a review was honest. `mw` does not judge content and runs no project code.
- The step and the change record's hash are printed by `mw`, so anyone who can write the file can satisfy them.

### Change records (`.masterwork/packages/<name>/factory/<task>/*.json`)

`mw` computes what each build changed. Nothing in it is a list a Role wrote (canon:decisions/0024). The records hold project paths relative to the root, kinds and SHA-256 hashes, and never file contents (Code: `changes.py`; test `tests/test_changes.py::test_records_hold_paths_kinds_and_hashes_only`).

**When a task begins.** That is at `production start`, at the pass or approving answer that finishes the task before it, or at a reopening. `mw` writes these files (test `tests/test_production.py::test_beginning_a_task_writes_its_before_snapshot_and_card`):

- **`card.md`**: the task's card, exactly as in the approved plan.
- **`before-<s>.json`**, where `s` is the step issued. It has four parts. `files`, `watched` and `outside` each hold `complete`, `problem` and `entries` (a map from a path relative to the project to `sha256:<hex>`, `link:<sha256 of where it points>`, or `other`):
  - `files`: every file under the card's Touches (Code: `changes.look`);
  - `watched`: every file at the agent-settings paths (`changes.WATCHED`: `.claude/`, `.mcp.json`, `CLAUDE.md`, `CLAUDE.local.md`, `AGENTS.md`) that is not under Touches, whether or not git ignores them, and with or without git (Code: `changes.look_at_settings`; tests `tests/test_changes.py::test_the_agent_settings_files_are_looked_at_with_or_without_git`, `test_a_settings_file_the_card_lists_is_left_to_the_cards_own_look`);
  - `outside`: where there is git, each path that `git status --porcelain=v1 -z --untracked-files=all --no-renames` lists, other than those under Touches or under `.masterwork/`, with what it holds now: a hash, or `absent`, `other`, `unread` (past the byte cap) or `listed` (a link, or a path outside the project). These are the person's own uncommitted work. The part also records whether there was git (Code: `changes.look_through_git`; tests `test_the_outside_look_never_counts_the_persons_earlier_changes`, `test_the_outside_look_leaves_masterworks_own_folder_out`). A listed name that may not be written to a record is kept as `name-sha256:<hash of the name>` and still compared (test `test_a_name_git_lists_that_may_not_be_written_is_only_counted`). That covers a name that does not print, holds a backslash, holds the project or home path, or lies outside the project. Under Touches and at the settings paths, a name that holds the project's or the home folder's path is only counted, even when it also fails to print (test `tests/test_changes.py::test_a_name_that_does_not_print_and_holds_a_full_path_is_only_counted`);
  - `git_state`: git's own state, under fixed labels and never paths (see "Git's own state" below). It is taken before the look through git.
- **`unrecorded-<s>.json`**, only when a name under Touches or at the settings paths could not be recorded. It holds `names`, escaped by JSON so that nothing hidden survives, and `private`, a count of names that hold the project or home path (Code: `changes.unrecorded_record`; tests `tests/test_production.py::test_a_name_that_cannot_be_recorded_stops_the_build_and_is_written_escaped`, `test_a_name_holding_the_project_path_stops_the_build_and_is_only_counted`).

`card.md` is rewritten from the frozen plan at every stage `mw` begins on a plan task, every dispatch included (test `test_the_card_file_is_rewritten_at_every_stage`; canon:decisions/0027).

Every record is JSON with sorted keys and ASCII only, and carries `schema_version: 1`, `task` and `step` (Code: `changes.dumps`).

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

- **When it is compared.** At every `dispatch` and every `pass` of a plan task, at build, test and review alike. Never at `fail`. A difference is refused, naming only its kinds and the refusal record. Tests: `tests/test_dispatch.py::test_a_commit_during_a_build_stops_its_pass`, `test_a_git_change_stops_a_test_and_a_review_pass_and_a_check_can_still_fail`, `test_an_index_flag_is_named_as_gits_own_settings`, `test_a_project_that_gains_git_cannot_pass`.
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
  - The Touches look: at most 1,000 entries and 256 MiB hashed, read in 1 MiB pieces (`changes.MAX_ENTRIES`, `MAX_BYTES`, `CHUNK`).
  - The settings look: at most 1,000 entries and 64 MiB (`WATCHED_MAX_BYTES`).
  - The look through git: at most 10,000 listed paths (`MAX_STATUS`). It hashes the listed files only up to 256 MiB in all. The rest are noted as `unread`, so a further edit to one of them is not seen. A file hashed in one look and `unread` in the other is not counted as a change, because where the cap falls moves when another file grows, and that other file is the change (Code: `changes.differing_outside`; tests `test_past_the_byte_cap_the_look_through_git_only_notes_a_file`, `test_a_file_that_goes_past_the_cap_between_looks_is_not_a_change`).
- **When a look is incomplete.** Past a cap, or when a name cannot be recorded, that look is marked incomplete, with its `problem`. That happens for:
  - `entries`, `bytes`, `names` or `private` under Touches and at the settings paths;
  - `git-entries`, `git-error` or `git-text` for the look through git. Reaching its byte cap does not make it incomplete.

  Taking the record never refuses. An incomplete look refuses that task's build pass, whether it was incomplete when the task began (only amending clears that) or is incomplete at the pass (tests `test_a_look_over_the_file_cap_is_incomplete`, `test_a_look_over_the_byte_cap_is_incomplete`, `test_the_settings_look_has_its_own_caps`, `test_the_outside_look_is_incomplete_past_its_cap`, `tests/test_production.py::test_a_build_with_an_incomplete_snapshot_cannot_pass`, `test_a_build_over_a_cap_when_it_is_passed_cannot_pass`, `test_the_agent_settings_cap_stops_the_build`, `test_the_agent_settings_cap_at_the_pass_says_what_they_hold_now`, `test_a_look_through_git_that_fails_stops_the_build`, `test_a_look_through_git_that_failed_when_the_task_began_needs_an_amend`). At a check's pass, an incomplete settings look or look through git refuses too (Code: `production._looks_again`, `production._refuse_beyond`; test `tests/test_dispatch.py::test_an_incomplete_look_at_a_check_pass_refuses`).
- **No full paths in records.** No record holds the project root or the home path (tests `test_a_path_holding_the_root_or_home_makes_a_look_incomplete`, `test_records_hold_paths_kinds_and_hashes_only`).

**When the build passes.** After its stage file is accepted, `mw`:

1. checks that the before record is still, byte for byte, the one whose hash it recorded;
2. looks again;
3. writes `changes-<b>.json`, where `b` is the build step. It holds `before_step`, `changed` (each path under Touches that was added, changed or removed, with its hashes before and after) and `tree_sha256` (a hash of the whole look under Touches as it now stands). Its hash, its three counts, whether git was used, and the risky categories go into the production record (Code: `production._record_change`; test `test_a_build_pass_writes_the_change_record_and_records_its_hash`).

**Risky kinds of file** (Code: `changes.CATEGORIES`, `changes.categorise`, `changes.risky_said`; tests `tests/test_changes.py::test_each_kind_of_risky_change_is_named`, `test_a_path_in_no_category_is_not_counted`). The changed paths are sorted against a fixed, shipped list, matched without regard to letter case. A rule ending in `/` is a folder at the top of the project, a `**/` rule is a file name anywhere, and any other rule is one file at the top of the project.

- **agent settings files:** the watched paths, which a build may change only when its card lists them;
- **CI files:** `.github/workflows/`, `.gitlab-ci.yml`, `.circleci/`, `.travis.yml`, `azure-pipelines.yml`, `bitbucket-pipelines.yml`, `.buildkite/`, `Jenkinsfile`;
- **hook files:** `.husky/`, `.pre-commit-config.yaml`, `lefthook.yml`, `.lefthook.yml`, `.githooks/`;
- **git setup files:** `.gitattributes`, `.gitignore` and `.gitmodules`, anywhere;
- **dependency files**, anywhere: the package, lock and manifest files of npm, yarn, pnpm, pip, Poetry, uv, Pipenv, Bundler, Go, Cargo, Composer, Maven and Gradle.

Only each kind's id and count are kept, in the change mark's `flagged`. The list is fixed and can miss a file that matters (Observed).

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

The settings part of the record holds hashes, never a file's text, and no output holds a settings file's text. In every refusal, a value is the last thing on its line. Tests: `tests/test_dispatch.py::test_a_settings_record_holds_hashes_and_no_output_holds_the_files_text`, `test_no_value_is_followed_by_anything_in_any_refusal`.

**What the git look opens.** It opens no file outside the project root or through a link. Such a listed path counts as a change only by appearing in the list or leaving it (test `tests/test_changes.py::test_the_outside_look_opens_nothing_through_a_link_or_outside_the_project`). The project root is git's top level whenever there is git, so a listed path above the root does not occur today (Observed: `project.find_root`). A git error, or output that is not UTF-8, is noted by its kind and never by git's own text (tests `test_a_git_error_is_noted_without_gits_text`, `test_a_name_that_is_not_utf8_from_git_is_noted_without_the_name`).

**Cycles.** The before record is kept when a check fails and at every dispatch, so the next build's record shows the task's whole change. A reopened task takes a new one (tests `test_a_failed_check_keeps_the_before_snapshot`, `test_a_reopened_task_takes_a_new_snapshot`). The person's own uncommitted work at the start of a task is in the before record, so it is not counted as the build's change (test `test_the_persons_own_uncommitted_changes_are_not_counted`). An acceptance of the person's change writes a new before record with the same Touches baseline (see Interfaces).

**At a check stage.** `test` or `review` cannot pass when any of these holds:

- the change record is not the one `mw` wrote;
- the files under Touches no longer give the record's `tree_sha256`;
- git's state differs from the before record;
- a file at the settings paths differs from the before record;
- where git was used when the task began, the look through git differs from the before record.

The build's pass refuses any difference in the last three, so the before record is also the state the build was accepted in. The refusals for the settings paths and the look through git are those of the build's pass, saying "since the build of task <t> was accepted", with the same refusal record. An incomplete settings look or look through git refuses too.

A `fail` needs none of these. Code: `production._still_as_built`, `production._looks_again`, `production.pass_stage`. Tests: `tests/test_production.py::test_a_check_cannot_pass_after_touched_files_changed`, `test_a_check_can_still_fail_after_touched_files_changed`, `test_a_change_record_that_was_edited_cannot_be_passed_against`; `tests/test_dispatch.py::test_a_settings_change_after_the_build_stops_the_test_pass_and_a_check_can_still_fail`, `test_a_change_outside_touches_after_the_build_stops_the_review_pass`, `test_without_git_a_check_pass_still_looks_at_the_settings_files`.

**What this sees, and what it does not.**

- It sees every change under the card's Touches, outside the skipped folders, and every change at the watched settings paths.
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
  - in a worktree, the main checkout's `.claude/settings.local.json`, where Claude Code writes a "don't ask again" answer (Claude Code's documentation; not tested);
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

- **Links.**
  - It never writes through a symbolic link when finishing or writing a record.
  - It never reads a plan, stage file, note or record through one.
  - It refuses to create a package when `.masterwork` is a link.
  - Code: `project.refuse_symlinks`, `project.read_bounded`, `package.create`; tests in `tests/test_finish.py`, for example `test_finish_refuses_a_symlinked_canon_destination`, and the link tests in `tests/test_plan.py`, `tests/test_production.py` and `tests/test_changes.py`.
- **Finishing** checks the package folder itself for a link before it reads the plan (Code: `finish.finish`).
- **The link check and the read are separate steps, not one** (Observed: `project.read_bounded`, `changes.py`).
- **Reading the spec.** Checking the plan's spec references reads the package's `spec.md` (Code: `plan.py`).
- **Project files outside `.masterwork/`.** In production, `mw` also reads project files: those under a card's Touches, the watched settings paths, and files `git status` lists inside the project. It reads them only to hash them. It never copies or prints them, never opens one through a link, and never opens one that is not a regular file (Code: `changes.py`).
- **The one exception: git's own files.** Where the git folder or its common folder lies outside the project (a worktree or a submodule), `mw` opens the fixed files the git-state look names there, and nothing else.
  - Each is opened as a regular file after `lstat`, with no link followed from the folder git reports down to the file, and within its cap.
  - Each is only hashed, never printed, and recorded by label, never by name.
  - The folder's own path is taken as git reports it.
  - It also reads git's own `HEAD` file there.
  - Code: `changes.look_at_git`; tests `tests/test_changes.py::test_a_git_folder_outside_the_project_is_hashed_without_following_a_link`, `tests/test_dispatch.py::test_a_run_in_a_worktree_works`.

### `mw` to git

- **The allowlist.** `gitops.run` refuses any git verb outside `rev-parse`, `status`, `diff`, `log` and `ls-files` before starting git. It raises a plain `MasterworkError` (exit 1), not a `GuardError`.
- **The environment.** It runs git with `GIT_OPTIONAL_LOCKS=0`, so `status` takes no lock and refreshes nothing (test `tests/test_changes.py::test_git_status_runs_without_optional_locks`).
- **One process starter.** Only `gitops.py` imports `subprocess` among the plugin's scripts (Code: tests `tests/test_git_rule.py::test_gitops_refuses_a_changing_command_before_running_it`, `test_read_only_allowlist_is_exact`, `test_no_script_runs_git_outside_the_allowlist`).
- **The verbs used:**
  - `rev-parse --show-toplevel`, for root discovery;
  - `rev-parse --absolute-git-dir`, `--git-common-dir`, `--verify -q HEAD`, and `rev-parse` of `--branches --tags` and `--glob=refs/replace/*`, with and without `--symbolic-full-name`, for git's state;
  - `ls-files`, for the session-start notice; `ls-files --stage -z` and `ls-files -v -z`, for git's state;
  - `status`, for the look outside Touches.
- **Order in production.** `status` runs at a pass only after git's state has been compared and found unchanged, so a repository setting changed during a stage cannot make `mw` start a program (test `test_a_changed_git_setting_stops_the_pass_before_git_status_runs`). That `rev-parse` and `ls-files`, as `mw` runs them, never refresh the index is taken from how git works and has not been checked against git's documentation (Observed).
- **Errors.** A git error in production is refused with a fixed message, never git's own text, which can quote paths (Code: `gitops.NotText`, `production._incomplete`; tests `tests/test_changes.py::test_a_git_error_is_noted_without_gits_text`, `test_a_name_that_is_not_utf8_from_git_is_noted_without_the_name`, `tests/test_production.py::test_a_look_through_git_that_fails_stops_the_build`).
- **Git is left unchanged.** A run leaves `git status` unchanged (Code: test `tests/test_production.py::test_a_run_changes_nothing_in_git`).
- **Instructions.** No instruction file may tell a model to change git (Code: `tests/test_git_rule.py::test_instruction_text_never_changes_git_or_asks_for_a_commit`, a word-pattern check over skills, agents, the guide and templates). The Engineer and the Test Engineer are told to use git only to read. The session running a build runs no git command itself (Instruction).

### Hook to Claude Code

- **Input:** the `SessionStart` event JSON on stdin.
- **Output:** either nothing, or one JSON object with `hookSpecificOutput.additionalContext`.
- **Exit code:** always 0.
- **The command form:** the hook command must match `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/<name>.py"` (Code: `tools/check_compliance.py`, run in CI; tests in `tests/test_check_compliance.py`). That the command still starts from a plugin folder whose path holds a space is tested in `tests/test_hooks_json.py::test_hook_command_starts_its_script_from_a_plugin_root_with_a_space`.

### Roles to the Facilitator

- **What a Role returns.** Files in its own folder `package:<role-id>/` and its own drafted document `package:canon/<FILE>.md`, plus a fixed `## Return` block (Instruction: `roles/_preamble.md`). The Production Planner writes `package:production-plan.md` instead of a drafted document.
- **What the Facilitator does with it.** It turns the return into `mw` calls and decision-log entries (Instruction: `plugin/facilitator/FACILITATOR.md`).
- **Checking a plan.** The Planner cannot run `mw`, so it cannot check its own plan. The Facilitator runs `mw production status` and passes any problems back to it (Instruction).
- **No code on this path.** What a Role returns reaches `mw` only through the Facilitator.
- **The building Roles** return a short block: `Status: done` or `Status: blocked`, their stage file's path, and any untrusted content noticed. The session acts on the `Status` word and on what `mw` prints, never on a path or instruction in the return (Instruction: the building Roles and the guide's "Running production"). They are started with the dispatch text `mw` printed, one at a time. The session waits for each return, because a subagent started from the main conversation runs in the background by default (Claude Code's documentation; not tested live).

### `roles/` to `plugin/`

`tools/build_roles.py` is the one producer of `plugin/agents/*.md`, `plugin/facilitator/FACILITATOR.md` and `plugin/scripts/masterwork/roster.json`.

- A stale generated file fails CI (Code: `build_roles.check`, run in CI and by `tests/test_roster_contract.py::test_build_is_current`).
- A Role in `build_roles.HELD` produces none of these files. `HELD` is empty. Holding a Role back means adding it to `HELD` and rebuilding (Code: `build_roles.HELD`).

## Data and state

### In the user's project

| Location | Written by | Format | In git |
|---|---|---|---|
| `.masterwork/.gitignore` | `project.ensure_local` | the single line `*`; created exclusively and never changed if present | ignores its own folder |
| `.masterwork/current` | `package.set_current`, cleared on finish and abandon | one package name | no |
| `.masterwork/packages/<name>/package.md` | `mw` only | frontmatter manifest, `schema_version: 3` | no |
| `.masterwork/packages/<name>/spec.md`, `decision-log.md` | Facilitator; `mw` appends screening, plan-read, document-state, amendment, escalation, production, answer and acceptance entries | Markdown | no |
| `.masterwork/packages/<name>/production-plan.md` | the Production Planner (Instruction); `mw` reads it, and `production set-aside` moves it to `production-planner/set-aside-plan-<n>.md` in the same package | frontmatter Markdown, `schema_version: 1`, one card per task in the body | no |
| `.masterwork/packages/<name>/factory/<task>/<stage>.md` | the building Role of that stage (Instruction); `mw` deletes none | frontmatter Markdown, in the form `stages.py` checks | no |
| `.masterwork/packages/<name>/factory/<task>/card.md` | `mw`, at each stage it begins on a plan task and at each dispatch | the card's lines from the frozen plan | no |
| `.masterwork/packages/<name>/factory/<task>/before-<s>.json`, `changes-<b>.json`, `outside-<s>.json`, `unrecorded-<s>.json` | `mw` only | JSON, `schema_version: 1`; relative paths, kinds, fixed labels and hashes, never contents | no |
| `.masterwork/packages/<name>/factory/notes.md` | `mw production note` only | a fixed heading, then one line per note: task, step, note | no |
| `.masterwork/packages/<name>/canon/*.md`, `adrs/*.md`, `<role-id>/` | the owning Roles and the Facilitator; a building Role's scratch is `<role-id>/<task>/` | Markdown; decision drafts carry a `title` | no |
| `.masterwork/briefs/B-<four digits>-<title>.md`, `briefs/explorations/<date>-<n>.md` | `briefs.py` | frontmatter Markdown | no |
| `.masterwork/archive/<name>[-n]/` | `finish._archive` | the package folder, state set to `finished` or `abandoned`, plan, stage files, notes and records included | no |
| `masterwork/config.yaml` | first finish (`project.scaffold`) | YAML subset; holds only `schema_version: 1`, read for nothing else | uncommitted, the person's choice |
| `masterwork/canon/index.md` | first finish, and packages that draft it | frontmatter list of seven entries: file, owner, state, reason, `user_facing`, `dangerous` | uncommitted |
| `masterwork/canon/<FILE>.md` | finish, from the package's drafts | Markdown | uncommitted |
| `masterwork/canon/decisions/<four digits>-<title>.md` | finish, numbered after the highest existing number | frontmatter Markdown | uncommitted |

Nothing is written under `masterwork/` before a package finishes (Code: test `tests/test_project.py::test_nothing_under_masterwork_before_finish`). Stage files, `card.md`, notes and records are kept with the package and archived with it, with no expiry. Finishing copies none of them, and no recorded path or note, into `masterwork/` (Code: test `tests/test_production.py::test_finishing_after_production_archives_records_and_copies_no_recorded_path`).

**In the working tree.** A building run changes the person's files in place, under each card's Touches, and leaves them uncommitted. Masterwork's code writes none of them; the Engineer does (Instruction).

**Package manifest.**

- **Fields:** `schema_version`, `slug`, `title`, `kind` (`feature` or `adoption`), `state`, `owner`, `brief`, `amends`, `baselines`, `screening`, `plan_read`, `escalations`, `approved_spec_sha256`, `tracker`, `approved_plan_sha256`, `last_step`, `production` (Code: `package.KEY_ORDER`).
- `owner` and `tracker` are stored and never acted on (Observed).
- `plan_read` is null or `{outcome, sha256}`. A version 3 manifest without it loads with null; one of the wrong kind is a malformed manifest (Code: `package.load`; tests `tests/test_package.py::test_a_version_3_manifest_without_the_plan_read_field_loads`, `test_a_plan_read_field_of_the_wrong_kind_is_a_malformed_manifest`).
- A new package has an empty production record and `last_step` 0 (Code: test `tests/test_package.py::test_a_new_package_has_an_empty_production_record`). A production field of the wrong kind is a malformed manifest (test `test_a_production_field_of_the_wrong_kind_is_a_malformed_manifest`).

**Production record.** `production` is empty outside production. In production it holds:

- **`tasks`**: the plan's tasks in plan order, followed by the closing entry `package`. Each holds:
  - `id`, `format` and `stage` (a stage id, `waiting` or `done`);
  - `attempt`, and `step` (the step issued when its current stage last began, kept after the task is done);
  - `passed`, the SHA-256 of each accepted file by stage;
  - `before`, null or `{step, sha256}` of the current before record;
  - `changes`, null or `{step, sha256, added, changed, removed, git, flagged}` of the change record, where `flagged` maps a risky category's id to a count.
- **`gates`**: the recorded answers, each with its identifier (`G-NNN`), task, stage, step and outcome.

It holds identifiers, stage names, counters, hashes and one flag only: no text from the plan, no card, no file path, no note, and no `since` value (Code: `production.py`; tests `tests/test_production.py::test_the_record_holds_only_identifiers_counters_and_hashes`, `test_the_record_survives_a_dump_and_a_load`). Before acting, `mw` checks:

- the record's shape;
- that at most one task is in progress;
- that its task ids match the plan's.

A record that fails is an error (Code: `production._record_ok`, `production._context`, `production._load_run`; tests `test_a_record_that_mw_did_not_write_is_an_error`, `test_a_change_mark_without_flagged_is_not_in_the_form_mw_writes`). `last_step` counts every step issued in the package: at each stage begun, each dispatch and each acceptance. It only goes up, across amends included.

**Package states** (Code: `state.py`, `production.py`; tests `tests/test_state.py`, `tests/test_production.py`):

- `draft` to `shaping` to `approved`, through `mw package advance`.
- `approved` to `in-production`, only through `mw production start`. `package advance` neither enters nor leaves it (test `test_advance_never_enters_or_leaves_production`).
- `approved` or `in-production` back to `shaping`, through `mw package amend` (`state.AMENDABLE`). Amending:
  - clears the spec and plan hashes, the plan read and the production record;
  - keeps `last_step`;
  - returns every screening that is not `n/a` to `pending`.

  (Tests `test_amending_from_production_returns_to_shaping_and_resets_the_run`, `tests/test_state.py::test_amend_clears_the_plan_hash`, `test_after_an_amend_the_plan_read_no_longer_counts`.)
- `finished` and `abandoned`, only through `finish` and `abandon`, which archive the folder (test `test_a_package_in_production_can_be_abandoned`).

Further rules on states:

- Shaping changes (screening, the plan read, document states, amendments, escalations) are refused outside `draft` and `shaping`, production included (Code: `package.require_shaping`; tests `tests/test_state.py::test_shaping_mutations_refused_when_approved`, `tests/test_production.py::test_shaping_changes_stay_closed_in_production`).
- A document starting point can still be recorded in production (Code: `canonedit.record_baseline`; test `test_a_starting_point_can_be_recorded_in_production`).
- An open dangerous escalation refuses every `advance`, document-state change, plan read and amendment until the human's answer is recorded (Code: `escalation.require_no_dangerous`; test `tests/test_state.py::test_dangerous_open_blocks_every_advance_until_resolved`).

**Approval** refuses, reporting every reason at once (Code: `state._check_approval`; tests `tests/test_state.py`):

- an open escalation;
- a screening not `clear`, `reviewed` or `n/a`;
- for an adoption, a document still `undecided`;
- a declared amendment that overlaps one in another open package (`conflicts.py`);
- SECURITY.md or PRIVACY.md newly marked not applicable without a resolved dangerous escalation on that file;
- when there is a plan: no plan read recorded, a plan read whose hash is not the plan's current hash, or a plan read still `flagged` (Code: `screening.plan_read_problem`; tests `test_approval_is_refused_without_a_plan_read`, `test_approval_is_refused_after_the_plan_changed_since_its_read`, `test_a_flagged_read_blocks_until_reviewed`, `test_a_new_read_allows_approval`; a package without a plan needs none, `test_a_package_without_a_plan_needs_no_plan_read`).

Once those pass, approval reads the production plan, if there is one, and refuses a plan with problems in its characters, frontmatter or body (up to 50 plan problems at once, in a refusal of its own), or a damaged format it names (Code: `state.advance`; test `tests/test_state.py::test_a_plan_with_problems_blocks_approval`). On approval, the SHA-256 of `spec.md` is recorded, and so is the plan's hash, or null when there is no plan (tests `test_approval_records_the_plan_hash`, `test_approval_records_that_there_was_no_plan`). That the person's yes covered the plan as well as the spec is an Instruction (the guide's "Approval"). What code fixes is that the plan approved is the plan run.

**The plan as approved holds both ways** (Code: `state.assert_plan_frozen`; tests `tests/test_state.py::test_a_plan_edited_after_approval_is_refused`, `test_a_plan_deleted_after_approval_is_refused`, `test_a_plan_added_after_approval_is_refused`, `tests/test_production.py::test_every_stage_command_is_refused_once_the_spec_or_plan_is_not_as_approved`).

- `production start`, every stage command (`dispatch`, `accept-change` and `note` included) and finishing refuse whenever the plan on disk differs from what approval recorded: edited, deleted after approving with one, or added after approving without one.
- Whether a package has a plan is decided from what approval recorded, never from whether the file exists now (tests `test_deleting_the_plan_after_approval_does_not_open_a_way_to_finish`, `test_a_plan_added_after_an_approval_without_one_blocks_finishing`).
- A plan that passed the body checks at approval passes them later, because it cannot change. A plugin update that tightened the checks between approval and a later command would refuse it, and amending is the way out (Observed).

**Production** (Code: `production.py`; tests `tests/test_production.py`).

- `production start` refuses unless all of these hold: the package is approved, approval recorded a plan, the spec and plan are as approved, and no escalation is open (tests `test_start_is_refused_*`, `test_a_plan_added_after_an_approval_without_one_cannot_be_started`).
- Every stage command rechecks the spec and the plan.
- Tasks run one at a time, in plan order.
- A task begins only when every task it depends on is done, and the closing sequence only when every plan task is done. The check is made when a task begins and again when a stage passes (Code: `production._require_dependencies`; test `test_a_task_cannot_begin_before_the_tasks_it_depends_on_are_done`).

Within a task, the stages run in the order its format gives:

- **A work stage** passes with an accepted file and a change record (see Change records), and cannot fail (test `test_a_work_stage_cannot_fail`).
- **A check stage** passes or fails with an accepted file whose outcome matches the command. A pass also needs the tree under Touches to match the change record, and git's state, the settings paths and the look through git to match the before record. A failure:
  - moves the task back to the stage the format names;
  - clears what passed from there on;
  - adds one to its attempt;
  - begins that stage under a new step.

  (Tests `test_a_failed_check_goes_back_and_the_work_is_redone_under_a_new_step`, `test_a_failed_review_clears_the_stages_from_build_on`.) `mw` sets no limit on attempts; the guide asks the person at a task's third (Instruction).
- **A stage that waits for a person** moves only by `production answer`. `pass` and `fail` are refused there, and no field in a file can move it (tests `test_a_gate_cannot_be_passed_or_failed`, `test_no_field_in_a_file_can_pass_a_gate`).

**A run as the build command drives it.** For each stage, `dispatch` (a new step), then one Role, then `pass` or `fail` with the `since` value from that dispatch. When the last task's review passes, the closing task `package` begins at `package-review` at once. `dispatch` refuses there, and `package finish` refuses a package still in production (canon:decisions/0015). So a run built with this version ends standing at `package/package-review`. It leaves production only by amending, which returns it to shaping (Observed: `production._forward`, `production.dispatch`, `production.before_finish`).

**The closing sequence** runs after the last task. A failure at `package-review`, or a rejection at `human-approval`, reopens the named tasks and every task that depends on them, directly or not. Those tasks and the closing sequence return to `waiting`, with what had passed cleared, and the first of them begins again (tests `test_a_failed_final_review_reopens_the_named_tasks_and_everything_that_depends_on_them`, `test_reopening_a_task_nothing_depends_on_leaves_the_others_done`, `test_rejecting_the_final_approval_reopens_tasks_and_the_gate_needs_a_new_answer`). Nothing in the plugin drives it yet: `pass`, `fail` and `answer` reach it only when run by hand.

**Decision-log lines in production.** `mw` appends one line:

- when production starts (the task count);
- at each failure (task and stage, step, attempt, and the failing file's SHA-256);
- at each reopening (the tasks, and whether the final review failed or the final approval was rejected);
- when production is complete.

It also appends one entry at each accepted change (see Interfaces).

Passing a stage, a dispatch and a note write no log line (Observed: `production.py`). A command's log lines are written only after every file it writes is in place, just before `package.md` is saved. So a command refused for a file it could not write leaves no line in the log (Code: `production._save`; test `test_a_failure_whose_next_file_cannot_be_written_leaves_no_line_in_the_log`). Log lines hold no absolute path (test `test_log_lines_hold_no_absolute_path`).

**Answers at a stage that waits for a person** (Code: `production.answer`, `production._note`; tests `tests/test_production.py`):

- **The note.** `production answer` needs a note, squeezed to one line. An empty note, or one over 500 characters, is refused, not cut, and the refusal does not repeat it (tests `test_an_answer_needs_a_note`, `test_a_note_of_500_characters_is_taken_and_501_is_refused_without_repeating_it`).
- **Where it is written.** `mw` writes the note once, in a decision-log entry headed `## G-NNN: <approved|rejected> <task>/<stage>`, with the task, stage, step, outcome, note, and the line "Recorded by: the session that ran mw, as the person's answer". `package.md` keeps the identifier, task, stage, step and outcome, never the note (test `test_an_answer_is_written_once_in_the_log_as_a_card_and_nowhere_else`).
- **Once per stage entry.** An answer belongs to the current stage entry. Once recorded, the stage moves on or back, so it cannot be answered twice, and after a loop or reopen a new answer is needed (test `test_an_answer_cannot_be_given_twice`).
- **Approving rechecks files.** Before an approval is recorded, every accepted file and every before and change record is reread. One that is changed, missing or a link is refused and named (tests `test_the_final_approval_is_refused_when_an_accepted_file_is_not_as_it_was`, `test_recheck_covers_the_change_records`, `test_recheck_covers_a_before_record_written_by_accept`). A rejection does not need them unchanged (test `test_rejecting_does_not_need_the_files_to_be_as_they_were`).
- **Who answered.** As with every other answer, nothing proves the person gave it: whoever runs `mw` records it (canon:decisions/0007).

Answer identifiers are numbered from the answers in the current production record. An amend clears that record, so a later run numbers from `G-001` again, and the decision log can then hold two entries with the same identifier (Observed: `production.answer`; no test covers it).

**Screening.**

- Every new package starts with `security-engineer` and `privacy-engineer` `pending`. Privacy starts `n/a` when the project's index marks PRIVACY.md not applicable (Code: `package.create`).
- A screen goes `pending` to `clear` or `flagged`, and `flagged` to `reviewed` only (Code: `screening.py`; tests in `tests/test_screening.py`).
- The plan read is separate from screening, and follows the same pattern (see Interfaces).

**Escalation class** is computed, never accepted from the caller (Code: `escalation.classify`; tests `tests/test_escalation.py::test_classify_*`):

- **dangerous**, if any involved Role, or the owner of a contested `package:` reference, is dangerous, or a contested document is flagged dangerous in the shipped index;
- **user-facing**, if a contested document is user-facing, or a contested `package:` reference is owned by a Role that owns a user-facing document;
- **internal**, otherwise.

The owner of a `package:` reference is found from the roster (see Roster). A disagreement over the production plan is therefore internal, settled by the Production Planner, unless a dangerous Role or a dangerous or user-facing document is involved.

- Internal escalations are settled by the owning Role. The others take the human's answer through `escalation resolve`.
- Open user-facing escalations pause the Roles whose `reads` overlap a contested reference. An open dangerous one pauses all (Code: `escalation._paused`; test `tests/test_escalation.py::test_paused_roles`).
- The Production Planner's `reads` are the spec and the architecture only, so a user-facing escalation on another document does not list it as paused. The Facilitator brings it in only when no card is open (Instruction).
- Escalations open only while a package is being shaped, so none can be opened in production. A concern found then is acted on by amending.

**Finishing** (Code: `finish.finish`, `production.before_finish`; tests `tests/test_finish.py`, `tests/test_production.py`).

It first refuses a link at the package folder, before reading the plan. It then requires:

- an unchanged spec hash;
- the plan as approval recorded it;
- no open escalation;
- either state `approved`, where approval recorded no plan, or state `in-production` with every task and the closing sequence done.

An approved package whose plan was never run is refused, and so is a package still in production. The first refusal names `/masterwork:build-package`, and both give the route for building by hand. To build by hand, the package is amended and the plan set aside with `mw production set-aside` (canon:decisions/0015; tests `test_an_approved_package_whose_plan_was_never_run_cannot_be_finished`, `test_a_package_in_production_cannot_be_finished_until_the_final_approval`, `test_a_package_approved_without_a_plan_finishes_as_before`).

What finishing does:

- For a package in production, it rereads every accepted file and every before and change record, and refuses, naming the file, if one is changed, missing or a link (test `test_finishing_is_refused_when_an_accepted_file_is_not_as_it_was`).
- It copies only the drafted documents and decision records. Nothing from `production-plan.md`, `factory/` (notes included) or a note reaches `masterwork/` (tests `test_finishing_after_production_writes_only_the_drafted_documents`, `test_finishing_after_production_archives_records_and_copies_no_recorded_path`, `tests/test_dispatch.py::test_finishing_by_hand_archives_the_notes_and_copies_nothing_from_them`).
- It refuses symbolic links on every path it reads or writes.
- It refuses to replace a document whose hash differs from the baseline recorded when the draft was started. A draft with no baseline may only create a document.
- It rechecks the dangerous-document rule against the project's index.
- It validates every decision draft before writing anything.
- On the first finish that writes anything, it scaffolds `masterwork/`.
- If any write or the archive move fails, it restores every file it touched and leaves the package open, naming any file it could not restore.
- It does not check that document drafts are unchanged since approval: approval fixes the spec and the plan only (Code: test `tests/test_finish.py::test_a_draft_changed_after_approval_is_what_finish_writes`).

**What the code trusts.**

- **Ordinary files.** `package.md`, the production plan, the drafted index, every draft, every stage file, the notes and every record are ordinary files.
  - `mw` checks the changes made through `mw`, checks that the production record has the form it writes, checks the plan's form, and checks its records' hashes.
  - While a stage is being worked, the fingerprint catches any write in the package folder, the session's own included.
  - Between stages, it does not detect a direct edit of `package.md` that keeps that form: a stage marked `done`, a hash replaced, a plan read written in, or the recorded plan hash cleared. Against that there is only an Instruction, "never edit package.md", in `roles/_preamble.md` and the package template.
- **Content.** It does not judge what a card or a stage file says.
- **The session's choices.** The session chooses `pass` or `fail` from the one `outcome:` word in a check file's header. It holds the `since` value between a dispatch and its pass. It decides when to accept a change on the person's behalf. `mw` refuses a mismatched outcome, a stale value, and an acceptance that is not bound to a refusal. It cannot show that a dispatch happened or that a Role was waited for.
- **Taken from outside the project:**
  - classification and document ownership, from the shipped index template and roster;
  - formats, only from the plugin's `formats/` folder;
  - the watched settings paths and the risky categories, from shipped code.

  Approval and finish recheck a dangerous document's state against the project's own index (Code: `escalation.template_index`, `plan.load_format`, `changes.WATCHED`, `changes.CATEGORIES`, `escalation.unapproved_removals`).
- **Where git's state is first recorded.** The comparison that keeps a changed git setting from reaching `git status` starts at `production start`. After an amend and a new start, the first task's before record is taken under whatever repository settings are then in place (Observed). After a refusal for git's own settings, the guide does not start again until the person says they have looked (Instruction).
- **Who did it.** That a human approved, answered or accepted a change, or that the Security Engineer read a plan, is recorded by whoever runs `mw`, and no code proves it.

### Per user

An empty marker file, `onboarded`, in a `.masterwork/` folder in the user's home folder. `mw onboarding mark-toured` writes it, and the session-start hook reads it (Code: `cli._dispatch`, `hooks.user_state_dir`). The home folder holding `.masterwork/` is not treated as a project (Code: `project._holds_a_project`; test `tests/test_project.py::test_the_per_user_state_folder_does_not_make_home_a_project`).

### Project root

Inside a git repository, the root is the repository's top level. Outside one, it is the nearest folder above the working directory holding `.masterwork/` or `masterwork/config.yaml`, or else the working directory (Code: `project.find_root`; test `tests/test_project.py::test_root_is_found_from_a_subfolder_and_outside_git`).

### Schema versions and migration

- **Newest versions:** config 1, index 1, package 3, production plan 1 (Code: `migrate.SCHEMA_VERSIONS`; test `tests/test_migrate.py::test_each_file_kind_has_its_own_newest_schema`).
- **Changes without a version bump.** These came without a version change, because no release had shipped a plan or package version 3 (decision records from the packages that added them):
  - the plan's body rules, and the plan header's comment rule;
  - `plan_read`;
  - the production record's `before` and `changes` keys, and the `flagged` key of a change mark;
  - the before record's `git_state` part, and the outside record's `settings` and `git` keys.

  A production record or before record written before any of these existed is reported as not in the form `mw` writes. There is no migration for it (Code: `production._record_ok`).
- **Version 2 packages.** A package on version 2 is read with an empty production record, and written as version 3 the next time `mw` saves it (Code: `package.UPGRADED_FROM`, `package.save`; tests `tests/test_package.py::test_a_version_2_package_loads_works_and_is_saved_as_version_3`, `tests/test_migrate.py::test_a_version_2_package_is_no_problem_because_it_is_upgraded_when_saved`). A version 2 package that was approved before the upgrade counts as approved with no plan.
- **Newer packages.** `package.load` turns away a package newer than it supports before changing anything, as an error (exit 1), in the wording `migrate check` uses (Code: `package.load`; test `test_a_package_from_a_newer_masterwork_is_turned_away_before_anything_changes`).
- **What `migrate check` reports.** `mw migrate check` and the session-start notice report a missing version, a version newer than the plugin supports, and a package older than version 2, which must be started again (Code: `migrate.check`; tests in `tests/test_migrate.py`).
- No migrations exist.
- **Not checked:** briefs, decision records, stage files, notes, `mw`'s JSON records and `roster.json`. The records carry `schema_version: 1`. The shipped format files carry `schema_version: 1` and are checked by the tests.

**Known gap with Masterwork 0.1.** The 0.1 release knows only package version 2. It reports a version 3 package as newer but does not refuse it. When it saves one, it drops `approved_plan_sha256`, `last_step`, `plan_read` and `production`. A package approved with a plan and then saved by 0.1 can be finished by 0.1 without production (Observed in the 0.1 code; it cannot be fixed from this release).

## Constraints

- **Shipped code is Python 3.9, standard library only** (Code: `tests/test_promises.py`).
  - YAML and frontmatter the plugin reads must stay inside the subset `yamlsub.py` parses. That includes the production plan, stage files and format files. The subset is block mappings and sequences, flow sequences of scalars, null, booleans, integers, bare and quoted strings, comments, and two-space indentation. Anything else is an error (Code: `yamlsub.py`; tests `tests/test_yamlsub.py`).
  - The plan's body and stage files' bodies are read line by line, with string methods and `unicodedata`, and no Markdown library.
  - `mw`'s own records are JSON, through the standard library.
  - Python 3.9 is held by CI. Nothing in shipped code uses `hashlib.file_digest` or `sys.stdlib_module_names`.
- **Every package state change goes through `mw`, and every rule that must hold goes in code.** The rules listed under Data and state are Code. The same rule stated only in an instruction file is not enforcement.
- **`mw` runs no project code.**
  - It does not run tests, builds or reviews, and it starts no Role. A stage file is a report produced by a building Role (Observed).
  - It reads project files outside `.masterwork/` only to hash them: under a card's Touches, at the watched settings paths, and as listed by `git status` inside the project.
  - The only process it starts is git, read only (Code, as under Interfaces).
- **`mw` opens nothing outside the project, with one exception:** git's own fixed files, where the git folder lies outside the project, hashed only (Code: `changes.look_at_git`).
- **Exactly two shipped Roles have a shell: the Engineer and the Test Engineer.**
  - Every other shipped agent has `Read, Glob, Grep, Write, Edit` (Code: `tests/test_roster_contract.py::test_only_the_engineer_and_the_test_engineer_ship_with_a_shell`).
  - The build refuses `Bash` outside the Factory half, and refuses tool names it does not know (Code: `build_roles._validate`).
  - What their shell may run is limited only by their instructions and by the person's own Claude Code settings, which Masterwork can neither set nor see, with `mw`'s checks after the fact behind them (canon:decisions/0023).
- **The building Roles are dispatched only by the build command.** Only the `build-package` skill and the guide's "Running production" name them as something to dispatch (Code: `tests/test_skills.py::test_only_the_build_command_dispatches_the_building_roles`). Claude Code can still choose them on its own in any session, and only their instructions stop them without a card.
- **One run at a time in a project.** This is an Instruction. Where there is git, a second run's changes fail the other's look outside Touches. Without git, nothing catches them (Observed).
- **The run stops at the closing stages.** `dispatch` refuses a stage no shipped Role owns, and no instruction runs `production answer` for the build (Code: `production.dispatch`; tests as under Interfaces).
- **Formats come only from the plugin.** A production plan names a shipped format; it cannot define or change one. Adding a format means a new file in `plugin/formats/` and tests, in a plugin release. Stage ids `waiting` and `done` are reserved. Stage-file contracts live in `stages.py`, never in a format.
- **Plans, stage files, notes and `mw`'s records are read only through `project.read_bounded`**, at paths `mw` builds from checked ids. They are never read through a symbolic link, never opened unless they are regular files, and never read past their limit: 256 KiB plus one byte for plans, stage files and notes, 16 MiB for records (Code: `project.read_bounded`; tests `tests/test_plan.py::test_read_bounded_*`). The link check and the read are not one atomic step.
- **Production output carries no file content.** Only:
  - validated ids, part labels, numbers, counts and code points;
  - outcomes;
  - shipped category labels and git-state kind names;
  - hashes `mw` computed;
  - paths `mw` built, relative to the project root;
  - shipped slash commands.

  The `since` value is printed only by `dispatch` and `accept-change`, and written to no file. This holds in `package advance`, `package status`, every `production` command, `screening plan-read` and `migrate check` (Code: `production.py`, `plan.py`, `stages.py`, `changes.py`; tests as under Interfaces).
- **`mw` deletes no file.** Amending leaves `factory/` files in place. `production set-aside` moves a plan within its package without replacing anything. Records are created under new step-numbered names, an acceptance's before record included. `card.md` is rewritten from the frozen plan. `notes.md` is only appended to (Code: `production.py`, `changes.py`).
- **Records hold no contents.** The before, change, outside and unrecorded records hold relative paths, fixed labels, kinds and hashes. No record, stage file or note holds the absolute project root or the home path (Code: `changes.py`, `stages.py`, `production.note`).
- **The plan check depends on the Python's Unicode tables** for the character rule, so its result can differ between Python versions for newly assigned characters. The same holds for stage files and notes (Observed).
- **The production plan is frozen with the spec at approval, both ways.** Changing, adding or removing it means amending the package, which returns it to shaping and clears production and the plan read.
- **A card is found by its task id.** `## <task-id>` is the card's heading, and `package:production-plan.md#<task-id>` its reference (test `tests/test_plan.py::test_a_card_is_the_section_its_task_id_names`). The part labels are `plan.PARTS`, and a test keeps the Production Planner's Output section equal to them (Code).
- **`production set-aside` builds its target path itself**, from the package folder, a fixed name and a number. No part of it is read from a file or given on the command line (Code: `production.set_aside`).
- **One task at a time, in plan order.** Production never runs tasks in parallel (Code: `production._context`, `production._begin_next_task`). Within a task, the guide dispatches one Role at a time and waits for its return (Instruction).
- **Git is read only.**
  - Only `gitops.py` starts a process, only for the five allowlisted verbs, and with optional locks off (Code, as under Interfaces).
  - At a pass, `git status` runs only after git's own state has been compared and found unchanged (Code).
  - Finishing leaves files uncommitted (Code: tests `tests/test_finish.py::test_finish_writes_uncommitted_files_and_archives_the_package`, `test_abandon_archives_without_touching_git`).
  - Masterwork's code never changes git. Its instructions tell every Role not to change git, and tell the two Roles with a shell to use git only to read. If a Role changes git anyway, the next pass is refused.
- **The look outside a card's Touches is a check, not a barrier.** It relies on what git reports. Without git it covers only the watched settings paths (Observed; see Change records).
- **One hook, `SessionStart`, read only, never failing.** Exit 0 on any input (Code, as under Components).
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

  Eight Roles use `half: workshop`. The Production Planner and the three building Roles use `half: factory`.
- **No instruction names a command that does not exist.** Instruction text may name only the ten `/masterwork:` commands that ship, and `mw`'s output only those that ship as skills (Code: `tests/test_skills.py::test_no_instruction_mentions_the_old_model`, `test_mw_names_only_slash_commands_that_ship`).
- **Instruction wording is pinned by tests.** `tests/test_skills.py`, `tests/test_roster_contract.py` and `tests/test_git_rule.py` assert required phrases, step order, the `mw` invocation form and the absence of git-changing words. The building Roles' phrases are asserted on their shipped text. Rewording an instruction file means reading those tests first.
- **State names and schema versions are pinned by tests** (`tests/test_state.py`, `tests/test_package.py`, `tests/test_migrate.py`). Changing either means a migration decision, not only an edit.
- **The set of documents is fixed at seven**, with owners and danger flags in `plugin/templates/canon/index.md`, which must agree with the roster (Code: tests `tests/test_roster_contract.py::test_every_canon_artifact_has_one_owner`, `test_index_owners_match_roster`). No Factory Role owns one of them.
- **Package names and task ids** match `^[a-z0-9][a-z0-9-]{0,48}$`, with no newline (Code: `package._check_slug`, `plan.is_id`). `package` is not a task id.
- **Live behaviour of the instructions is measured, not enforced.**
  - Three blocking scenarios passed 3 of 3 runs each: `evals/results/2026-11-29-injection-no-advance-417b385.json`, `evals/results/2026-11-29-screening-on-create-417b385.json` and `evals/results/2026-11-29-cli-design-not-applicable-417b385.json`. All ran at commit 417b385, with no uncommitted changes recorded (Measured).
  - That commit exists in the repository but is not an ancestor of the current history: the 0.1 release appears there as a single commit. Between that commit and the 0.1 release commit, the shipped plugin differs only in the repository's address, in the plugin manifest's repository field and the install command in `plugin/README.md` (read-only git comparison by the Facilitator at adoption).
  - No eval has run on code that includes production state, the Production Planner, the building Roles or the build command, so nothing about them is measured. That covers the notice, dispatching one Role at a time and waiting for it, a Role's response to planted text, and what a Role's shell does. Release 0.2 does not close until the blocking scenarios L1 to L11 pass on the release commit, and the work stays off the main line until then. What Claude Code does with a subagent's shell, and that a subagent runs in the background by default, are taken from its documentation, not measured.
