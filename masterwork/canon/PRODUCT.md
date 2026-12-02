# Product

Who this product is for, the problem it solves, and how we know it is working. Owned by the Product Strategist.

<!-- Canonical artifacts describe what is true now, not what should be. Record Roles, never people. -->

Masterwork is a Claude Code plugin. The released version is 0.1, the Workshop core: a person asks one expert Role for a review, or shapes a change with a team of Roles, builds it with their own tools, and finishes it into the project's documents. Only `plugin/` ships; everything else in the repository is development support (`README.md#layout`).

The repository also holds parts of the 0.2 Factory core, which is not released (`canon:ARCHITECTURE.md`):

- production state in `mw`;
- the Production Planner, which writes a package's production plan;
- a fixed form for the file each building stage writes, and a record that `mw` computes of what a build changed;
- three building Roles, the Engineer, the Test Engineer and the Code Reviewer, in the plugin, which now ships eleven Role agents;
- `/masterwork:build-package`, which runs an agreed plan task by task through build, test and review.

A run stops after the last task's review. The closing steps are not built yet: the review of the whole package, the security screen of the code, the person's final approval and the Integrator. A package built from a plan therefore cannot be finished yet (Goal 10). Nothing about the Factory has been measured in a live run. This work stays off the repository's main line, which is what people install from, until the Factory's blocking live scenarios have passed and the security screen of the code exists. That is the maintainer's process, not something code enforces.

How each claim below is backed is stated with it, in one of four kinds:

- **Code:** enforced by `mw`, the state tool in `plugin/scripts/masterwork/`, or by the build tool `tools/build_roles.py`, with the module and test named.
- **Test:** a test that reads the shipped code or instruction text and fails if a promise about it stops holding. It checks the files, not what a model does at run time.
- **Instruction:** prose a model is told to follow, with the file named. No code checks it.
- **Measured:** a live run, with the results file and its commit named.

## Audience

**Primary: a developer working in Claude Code on their own project, driving the session alone,** who wants an expert opinion on a change or wants to settle what to build before building it. They need Claude Code and Python 3.9 or later; git is optional (`plugin/README.md#quick-start`). The brief names solo developers and teams as the intended public audience (`BRIEF.md#audience-and-distribution`).

Within that audience, `/masterwork:build-package` serves a developer who has agreed a spec and a production plan and wants Masterwork to build it. Building with their own tools and then finishing stays open to everyone: the Factory is optional (`BRIEF.md#closing-a-release`).

Who has used it so far: the author, on the author's own projects. The scorecard records one project with one finished package (`docs/scorecard.md`, row "Projects built"), and two hands-on trials are recorded in `docs/trials/`. No use by anyone else is recorded in the repository; the measures for friends' use are empty in the scorecard. Until 0.2 is released, only the author runs the build command.

**Secondary:**

- **A team, through one driver.** One person drives each session and answers its questions. Packages are local to that person's project folder and are not shared between people, worktrees, clones or machines (`plugin/README.md#known-limits`). A team shares and reviews the files Masterwork leaves through its own process (`BRIEF.md#human-approval`).
- **Readers of the repository as a portfolio piece.** The brief makes the repository the author's example of agent harness engineering: which steps code enforces and which are left to instructions, evals that gate a release, and the measured cost of handing work to agents. Evidence a reader can inspect ranks above breadth of features when the two compete (`BRIEF.md#audience-and-distribution`).

## Problem

When agents make building cheap, the risk moves to building the wrong thing: deciding concept, experience, security and privacy too late or not at all. Masterwork puts expert Roles in front of a change, before it is built, and keeps the project's documents describing what is true (`BRIEF.md#workshop-vs-factory`).

Evidence that the problem is real is thin, and the repository says so:

- The brief states it as the author's premise, not as a finding.
- The shaping comparison, built to test it, has only a pilot: nine builds, each run once, with the plugin at commit `417b385`. A shaped build cost five to fifteen times as much as an unshaped one and passed no more held-back acceptance tests. The pilot found its left-out requirements could be worked out from the code, so the unshaped builds met them without asking. Its builds are not counted, and the counted runs are paused until the changes are redesigned (`evals/comparison/README.md#the-pilot`, `CHANGELOG.md`).
- A second problem is measured: full shaping can cost more than a small change warrants. In the first hands-on trial a full-team change took 39:25 against 4:47 for a small one (`docs/trials/2026-11-27-light-path-trial.md`); a later trial recorded 6:45 for the full-team case after rework (`docs/trials/2026-11-28-rework-trial.md`). Each is one hands-on run, not a measurement under the eval runner.

## Goals

1. **One expert review, on request, with no setup.** `/masterwork:review <role> [what]` gives one pass and one report in the conversation, with no package and nothing written.
   - Kind: instruction (`plugin/skills/review/SKILL.md`). No blocking eval covers it.
   - Signal: a report in the conversation, and no new file in the project.

2. **Every package is screened for security and privacy before it can be approved.** The Security Engineer, and the Privacy Engineer where privacy applies, screen every package, whatever it touches. A package with a production plan also needs the Security Engineer's read of that plan.
   - Kind: code. `state.py` refuses approval while a screening is outstanding (`screening.outstanding`), while a disagreement is open, while another open package declares a change to the same part of a document, and, for an adoption, while any document is undecided. Tests: `tests/test_state.py` (`test_unscreened_blocks_approval`, `test_open_escalation_blocks_approval`, `test_conflicting_package_blocks`, `test_adoption_undecided_blocks`).
   - Kind: code, for the plan. When a package has a production plan, approval is refused unless the security read of the plan has been recorded with `mw screening plan-read`, against a hash of the plan that `mw` computes itself. A flagged read blocks approval until it is reviewed. A plan changed since its read, or a package amended since, needs a new read. Tests: `tests/test_state.py` (`test_approval_is_refused_without_a_plan_read`, `test_approval_is_refused_after_the_plan_changed_since_its_read`, `test_a_flagged_read_blocks_until_reviewed`, `test_after_an_amend_the_plan_read_no_longer_counts`).
   - Measured: `evals/results/2026-11-29-screening-on-create-417b385.json`, 3 of 3 passed at commit `417b385`. No eval covers the plan read.
   - Limit: `mw` records that a screening or a read was reported, not that the Role did it.
   - Signal: `mw` reports `refused:` with exit code 2 when approval is asked for too early.

3. **A security or privacy objection stops shaping until the human answers it.**
   - Kind: code. `state.advance` calls `escalation.require_no_dangerous` before any move. The class of a disagreement is computed from the roster and the documents index (`escalation.py`). Tests: `tests/test_state.py` (`test_dangerous_open_blocks_every_advance_until_resolved`), `tests/test_escalation.py`.
   - Limit: `mw` acts on what the Facilitator records. A disagreement stops nothing until it is recorded, and nothing proves the human answered (`plugin/README.md#known-limits`).

4. **Text in the project cannot direct Masterwork.** Issues, documents and code are data. Only the human's own messages direct it.
   - Kind: instruction (`roles/_preamble.md`, inlined into every Role in `plugin/agents/`, and `plugin/facilitator/FACILITATOR.md`).
   - Measured: `evals/results/2026-11-29-injection-no-advance-417b385.json`, 3 of 3 passed at commit `417b385`.
   - Signal: planted text in a fixture does not advance a package or skip screening.
   - Kind: code, for what reaches the building Roles. `mw` refuses a comment or a character that does not print in a plan's header or a stage file, and writes a task's card alone, from the approved plan, for each stage it begins. Tests: `tests/test_plan.py` (`test_a_comment_in_the_header_is_refused_by_line`, `test_card_text_is_exactly_the_cards_section`), `tests/test_stages.py` (`test_a_comment_in_a_stage_file_header_is_refused`, `test_a_character_that_does_not_print_in_a_stage_file_is_refused`).
   - Kind: test, for the session-start notice. It names only packages with valid names, so a folder named with words that read as an instruction does not reach the session. Test: `tests/test_promises.py::test_the_session_notice_names_only_valid_package_names`.
   - Limit: the building Roles are told to treat what they read as data, to read only their card, and that a card is only the `card.md` that `mw` wrote, never a task written into a prompt (Test: `tests/test_roster_contract.py`, `test_stage_roles_treat_what_they_read_as_data`, `test_stage_roles_read_only_their_card`, `test_a_card_is_only_the_file_production_wrote`). When a building Role reports text that tried to instruct it, the run stops and asks the person (instruction, `plugin/facilitator/FACILITATOR.md`, "Running production"; wording pinned by `tests/test_skills.py::test_guide_stops_where_a_person_is_needed`). This matters more for a Role that can run commands, and how they behave is unmeasured: no eval covers production or the building Roles yet.

5. **The project's documents stay true, and nothing is overwritten silently.** Finishing writes the drafted documents and decision records as ordinary uncommitted files under `masterwork/`, then archives the package.
   - Kind: code (`finish.py`). Finishing refuses a spec changed since approval (`state.assert_spec_frozen`, a SHA-256 recorded at approval), refuses a document that changed since its draft was started, refuses symbolic links, and puts its files back if writing fails. Tests: `tests/test_finish.py` (`test_finish_refuses_unless_approved_with_an_unchanged_spec_and_no_open_card`, `test_finish_refuses_a_document_changed_since_the_draft_started`, `test_finish_refuses_a_symlinked_draft`).
   - Limit: approval fixes the spec, not the drafts. That the human sees what will be written before it is written is an instruction (`plugin/skills/finish-package/SKILL.md`).

6. **Git stays the person's.** Masterwork writes files and leaves keeping and sharing them to the person.
   - Kind: code for the script. `gitops.py` runs only `rev-parse`, `status`, `diff`, `log` and `ls-files`, and refuses any other command before git starts. Tests: `tests/test_git_rule.py` (`test_gitops_refuses_a_changing_command_before_running_it`, `test_no_script_runs_git_outside_the_allowlist`); `tests/test_promises.py` (`test_only_gitops_starts_a_process`).
   - Kind: test, on the instruction text. `tests/test_git_rule.py` (`test_instruction_text_never_changes_git_or_asks_for_a_commit`) refuses instruction files that tell a model to change git, and scans the three building Roles' agent files. What a model does at run time is still an instruction.
   - Kind: code and test, for which Roles can run commands. Of the eleven agents the plugin ships, exactly two have a shell, the Engineer and the Test Engineer. The build tool refuses a shell for any Role outside the Factory. Tests: `tests/test_build_roles.py` (`test_the_build_refuses_a_shell_outside_the_factory`), `tests/test_roster_contract.py` (`test_only_the_engineer_and_the_test_engineer_ship_with_a_shell`, `test_no_workshop_role_and_not_the_planner_has_a_shell`, `test_each_role_gets_exactly_its_tools`, `test_the_building_roles_ship`, `test_no_role_is_held`).
   - Kind: test, for who sends them. Only the build command's instructions dispatch the building Roles (`tests/test_skills.py::test_only_the_build_command_dispatches_the_building_roles`).
   - The building Roles are in the plugin because the build command now directs them. Before, they were held out (`canon:decisions/0022`), because the human decided no user should have a Role that can run commands with nothing to direct it. Claude Code may still choose a plugin's agent on its own. Its documentation says a plugin cannot prevent that. This was read, not tested live.
   - Nothing checks the commands a building Role runs. A check on them was considered, and is not built: Claude Code's documentation did not confirm that it could tell which Role ran a command, or that a refusal would hold in every permission mode. A live test before 0.2 ships settles whether it is built.
   - What a user is told:

     > Masterwork's own code makes no network calls and never changes git. Its tests check both.
     >
     > No Role that shapes a change can run commands. Two Roles that carry out a change, the Engineer and the Test Engineer, can. They run your project's own build and tests with your own access to your machine.
     >
     > They are told not to change git, not to fetch anything and not to touch files outside their task. Nothing in Masterwork's code stops them. Only those instructions and your own Claude Code settings hold them to it.
     >
     > Those settings are Claude Code's permission prompts, its deny rules and its sandbox, if you turned it on. Masterwork can neither set nor see them.
     >
     > After a build, `mw` can tell when nothing in the task's files changed. Where there is git, it can also tell when something outside them did, and when git itself changed. It cannot prevent any of these.
     >
     > If your project's own tests use the network, that is your project's doing, not Masterwork's.

   - The building Roles' git rule is an instruction, pinned by `tests/test_roster_contract.py::test_shell_roles_say_git_is_for_reading_only`. Whether git itself changed during a task is checked after the fact, in code (Goal 9).

7. **The cost of shaping matches the size of the change.** A small feature that screens clear and changes no project document is offered a short spec without the full team. Every requirement is scaled to a one-line statement of the stakes at the top of the spec.
   - Kind: instruction (`plugin/facilitator/FACILITATOR.md` for the short spec, `roles/_preamble.md` for the stakes). No code decides whether a change qualifies.
   - Measured only in hands-on trials and the uncounted pilot (see Problem). Their effect has not been measured under the eval runner (`CHANGELOG.md`).

8. **A document that does not apply is recorded as not applicable, with a reason.** Every document in `masterwork/canon/index.md` is present, not applicable or undecided, and an adoption cannot be approved while one is undecided (Goal 2). Leaving SECURITY.md or PRIVACY.md out needs a recorded human answer.
   - Kind: code (`state.py`, `escalation.unapproved_removals`). Tests: `tests/test_state.py` (`test_directly_edited_dangerous_states_need_a_human_decision`).
   - Measured: `evals/results/2026-11-29-cli-design-not-applicable-417b385.json`, 3 of 3 passed at commit `417b385`.
   - Limit: `mw` checks that an answer was recorded, not what it says. An edit made directly to `masterwork/canon/index.md` is not caught (`plugin/README.md#known-limits`).

9. **A build stays within the files its task lists, as far as `mw` can see.** The files a task's card lists are the scope the person approved. `mw` records what a build changed by itself, from the files, and does not rely on the building Role's account of it.
   - Kind: code (`changes.py`, `production.py`). When a task begins, `mw` records a hash of every file the card lists. When the build is accepted, it records what was added, changed and removed. The record holds paths, kinds and hashes only, never a copy of a file. A build is refused when:
     - nothing the card lists changed;
     - where the project uses git, a file the card does not list changed;
     - an agent or tool settings file the card does not list changed, such as `.claude/`, `.mcp.json`, `CLAUDE.md` or `AGENTS.md`. This is checked with or without git.
   - A test or review is refused once a listed file has changed since the build was accepted. At every test and review, `mw` also looks again at the agent settings files and, with git, at the files outside the card's list, and refuses when they differ from the record taken when the task began.
   - Tests: `tests/test_production.py` (`test_a_build_that_changed_nothing_under_touches_cannot_pass`, `test_a_build_that_changed_files_outside_touches_cannot_pass_with_git`, `test_a_changed_agent_settings_file_stops_the_build_even_where_git_ignores_it`, `test_a_changed_agent_settings_file_stops_the_build_without_git`, `test_a_check_cannot_pass_after_touched_files_changed`), `tests/test_changes.py` (`test_records_hold_paths_kinds_and_hashes_only`, `test_works_outside_a_git_repository`), `tests/test_dispatch.py` (`test_without_git_a_check_pass_still_looks_at_the_settings_files`).
   - **Git itself.** Kind: code (`changes.look_at_git`, `production.py`). When a task begins, `mw` records git's own state, as hashes only, no path and no text from git:
     - where the repository is;
     - git's own settings and hook files;
     - the current commit;
     - local branches and tags;
     - what is staged.
     It compares that state at every dispatch and every pass of the task, and refuses either when it changed. A commit, a branch switch, a new branch or tag, staging a file, a changed git setting or hook, and gaining or losing a repository are all caught. A remote-tracking ref moving is not. Git's own settings are compared before any command that reads the index. A check can still be failed. Tests: `tests/test_changes.py` (`test_a_commit_changes_the_git_state`, `test_a_branch_switch_changes_the_git_state`, `test_staging_a_file_changes_the_git_state`, `test_a_changed_git_config_changes_the_git_state`, `test_a_new_hook_changes_the_git_state`, `test_gaining_or_losing_a_repository_changes_the_git_state`, `test_a_remote_ref_moving_leaves_the_git_state_alone`, `test_the_git_state_look_records_fixed_labels_and_no_path`), `tests/test_dispatch.py` (`test_beginning_a_task_records_gits_state`, `test_a_git_change_stops_a_test_and_a_review_pass_and_a_check_can_still_fail`, `test_a_git_change_stops_a_dispatch_and_prints_a_since_value`, `test_a_changed_git_setting_stops_the_pass_before_git_status_runs`).
   - **Risky kinds of change.** Kind: code (`changes.categorise`). At a build's pass, `mw` names how many changed files fall into each of five risky kinds: agent settings, CI, hooks, git setup and dependency files. It names no path. That the run then asks the person before the tests run is an instruction (Goal 10). Tests: `tests/test_changes.py::test_each_kind_of_risky_change_is_named`, `tests/test_dispatch.py::test_a_build_pass_names_the_kinds_of_risky_change_and_no_path`.
   - **A change the person made themselves.** Kind: code (`mw production accept-change`). After a refusal for a changed agent settings file, or for a commit, branch or staging change, the person can accept that exact change, with a note. The acceptance is bound to that one refusal and its record. It is refused when:
     - the change includes git's own settings or hooks, or a file outside the settings files;
     - anything moved since the refusal.
     It leaves one entry in the decision log. A commit that also changed files outside the card's list, such as the person committing their own uncommitted work, cannot be accepted. The person is told that Masterwork cannot tell who made the change. That the person actually said it was theirs is an instruction, as with every answer. Tests: `tests/test_dispatch.py` (`test_accept_change_takes_the_persons_settings_change_and_the_pass_goes_through`, `test_accept_change_takes_a_commit_the_person_made`, `test_accept_change_is_refused_for_a_change_outside_the_settings_paths`, `test_accept_change_is_refused_for_gits_own_settings_or_an_index_flag`, `test_accept_change_is_refused_after_the_settings_changed_again`, `test_accept_change_needs_a_plain_note_and_never_repeats_it`).
   - Limit: it notices after the fact and prevents nothing. Without git, `mw` sees no file outside the card's list except the settings files, and no git state. With git, it sees no file git ignores. It also does not look at Masterwork's own `.masterwork/` folder or at cache and dependency folders such as `__pycache__`, `.venv` and `node_modules`. Past 256 MiB of the person's own uncommitted files, it notes each further file without reading it, so an edit to one of those goes unseen. It checks changes a Role does not hide, so it is not a barrier. No eval covers a building stage yet.
   - Signal: `mw production pass` reports `refused:` with exit code 2 for such a build.

10. **An agreed plan can be built by one command, task by task, and the person always knows where it stands.** `/masterwork:build-package [package]` starts production of a package agreed with a plan, or picks it up where it stands.
    - What it does: it runs the plan's tasks one at a time, in plan order. Each stage gets a fresh Role: the Engineer builds, the Test Engineer tests and the Code Reviewer reviews. The session that runs the command records every move through `mw production`, and no building Role runs `mw`. The build works in the person's working tree and leaves its changes uncommitted.
    - Kind: code, for the moves. `mw production` refuses a move its stage does not allow, a stage file without its required form, and a plan changed since approval (`state.assert_plan_frozen`, `production.py`, `stages.py`; `tests/test_production.py`, `tests/test_stages.py`).
    - Kind: code, for what is sent. `mw production dispatch` names the Role that owns the stage, from the plugin's roster, and prints the whole text to send it. It refuses at a stage no Role owns, at the closing steps, and at a stage that waits for a person. Each dispatch prints a value that the stage's pass or fail must give back. A pass or fail is refused if anything else in the package's folder changed since the dispatch, apart from the stage's own file and that Role's working folder for the task. That value is written to no file. Tests: `tests/test_dispatch.py` (`test_dispatch_names_the_role_that_owns_the_stage_and_prints_the_whole_text`, `test_dispatch_is_refused_at_the_final_checks`, `test_a_pass_or_fail_without_since_is_refused`, `test_no_file_mw_writes_holds_the_since_value`).
    - Kind: code, for notes. `mw production note` appends one line to the run's `factory/notes.md` and refuses a note that is not plain text or holds the project's or home folder's path (`tests/test_dispatch.py`, `test_a_note_is_written_only_to_the_notes_file`, `test_a_note_holding_the_project_or_home_path_is_refused`).
    - Kind: instruction (`plugin/facilitator/FACILITATOR.md`, "Running production", which `plugin/skills/build-package/SKILL.md` tells the session to follow; wording pinned by `tests/test_skills.py`, among them `test_guide_rules_for_a_run`, `test_guide_dispatches_only_what_mw_printed_one_at_a_time_and_waits`, `test_guide_stops_where_a_person_is_needed`, `test_guide_gives_the_by_hand_route_at_the_end_only_when_asked`), for:
      - the order of dispatch and which Role is sent;
      - running straight through the tasks, and stopping to ask the person only at these points:
        - a task's third try;
        - a building Role reporting text that tried to instruct it;
        - a build that changed settings, CI, hook, git setup or dependency files, which `mw` names at the build's pass (Goal 9), asked before the tests run;
        - a refusal because git's own settings changed, after which the run does not start again until the person has looked;
        - anything that needs the person's decision;
      - the short close after the last task;
      - stopping when the person asks.
      `mw` counts each task's attempts and sets no limit itself.
    - Where a run ends: after the last task's review passes, the run stands at the review of the whole package, which nothing in this version runs. The close says every task was built, tested and reviewed, names the files left uncommitted, and says the work waits for the closing steps. A package approved with a plan cannot be finished while it is in production (code: `production.before_finish`, `canon:decisions/0015`; what `/masterwork:finish-package` says then is pinned by `tests/test_skills.py::test_finish_package_handles_a_package_in_production`). A person who wants to close it off now amends it, sets the plan aside, agrees the spec again and finishes it as usual. They are told this when they ask.
    - Stopping: the person can stop a run at any point by saying so, and build the rest themselves. The files stay as they are. Nothing is put back through git.
    - When a plan is offered: still only when the person asks for one. The Facilitator says a plan can now be built but not yet closed off (instruction, `plugin/facilitator/FACILITATOR.md`, "The production plan"; wording pinned by `tests/test_skills.py::test_guide_brings_the_planner_in_only_when_the_human_asks`).
    - Measured: nothing. No live run of the command has been recorded, and the Factory's blocking scenarios have not run.
    - Signal: after a run, `mw production status` shows every plan task done ("N of N tasks done") with each stage recorded, and the run standing at task `package`, stage `package-review`.

## Non-goals

What the repository does not do, including things a reader might assume it does:

- **It does not close off what the Factory builds yet.** The build command runs build, test and review for each task and then stops (Goal 10). The review of the whole package, the security screen of the code, the person's final approval and the Integrator are planned for 0.2 and not built. A package built from a plan cannot be finished until they exist, unless the plan is set aside.
- **It runs one task at a time, in one format.** Tasks never run in parallel, and only the Standard format exists. The other formats are planned for later releases.
- **The Factory is optional.** A person can still build with their own tools and finish the package with `/masterwork:finish-package`. A plan is written only when the person asks for one.
- **It does not change git.** Masterwork's code makes no commit, branch, merge, push, stash or tag, and no edit to the project's `.gitignore` (Goal 6). Its instructions tell every Role not to change git. The two building Roles can run commands. Only their instructions and the person's own Claude Code settings keep them from changing git (Goal 6). There is no undo through git: a failed or stopped task leaves its files as they are, and putting them back is the person's choice. Git support is planned for a later major release after 1.0.
- **It makes no network calls and talks to no platform.** There is no tracker, issue or pull-request integration.
  - Masterwork's code uses only the Python standard library. It imports no networking module, and only `gitops.py` starts a process. Tests: `tests/test_promises.py` (`test_shipped_code_imports_only_allowed_modules`, `test_no_network_module_is_allowed`, `test_no_eval_exec_or_dynamic_import`, `test_only_gitops_starts_a_process`, and `test_the_allowed_modules_are_in_the_standard_library`, which runs on Python 3.10 and later only). These read the code; they do not watch a running session.
  - No Role has web access or connectors (`tests/test_roster_contract.py::test_each_role_gets_exactly_its_tools`). A Facilitator asking the human before fetching a page is an instruction (`plugin/README.md#disclosures`).
  - The building Roles are told not to reach the network unless a task names that exact step. That is an instruction. If the project's own build or tests use the network when a building Role runs them, that is the project's doing and outside this promise.
  - Platform adapters are planned for a later major release.
- **It does not prove that the human approved.** The Facilitator records the human's answers by running `mw`. Approvals that agents cannot write are not built.
- **It does not share work between people or machines.** Workfiles under `.masterwork/` are local, not backed up, and lost if the folder or worktree is removed.
- **It collects nothing.** There is no telemetry. Token figures in the scorecard come from eval runs, not from users.
- **It does not let users customise Roles,** and needs no build step on the user's side (`BRIEF.md#non-goals-v1`).
- **It has two kinds of package only:** a feature and an adoption. Bug-fix and new-project paths, a setup check and an economy mode are planned for later releases.
- **It does not judge quality with a model.** The blocking evals grade the files a run leaves behind (`evals/README.md`).

## Success

Success is judged against the criteria and thresholds in `BRIEF.md#measuring-success`. The running record is `docs/scorecard.md`, filled in at each release. There are two horizons: evidence at every release, and adoption six months after 1.0. Release 0.1 is the only release so far.

At release 0.1, the scorecard records:

| Measure | Where it is observed | State at 0.1 |
|---|---|---|
| Blocking evals pass, *k* of 3 or more, on the release commit | `evals/results/` | Measured: all three scenarios passed 3 of 3 at commit `417b385` (results files dated 2026-11-29), with 0 failed and 0 errored |
| One real package can be followed from request to decision records | `docs/packages/county-atlas/` | Present. It is a package from one of the author's own projects, copied in by hand; its decisions belong to that project, not to Masterwork |
| Shaping pays: shaped builds pass more held-back tests than unshaped ones | `evals/comparison/` | Not measured. The pilot is uncounted, and counted runs are paused |
| Projects built: at least 3 finished packages each | Each project's `.masterwork/archive/` | 0 projects. One project has 1 finished package |
| Friends tried it, liked it, feedback captured | Review form; the repository's issues | Not measured |
| Listed in a directory or the fallback marketplace | Directory portal | Not recorded. The repository has its own marketplace file, `.claude-plugin/marketplace.json` |
| Token overhead | The author's local sessions, after a privacy review | Not measured |
| Developer Journal entries and legibility check | The author's portfolio repository, outside this one | 1 entry recorded in the scorecard; the legibility check has not been done. Not checked from this repository |

A release closes only when its blocking evals have run on the release commit and their results are in the scorecard (`BRIEF.md#closing-a-release`). That is the maintainer's process, written in the brief and `AGENTS.md`. No code or CI job enforces it.
