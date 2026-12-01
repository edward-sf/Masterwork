# Product

Who this product is for, the problem it solves, and how we know it is working. Owned by the Product Strategist.

<!-- Canonical artifacts describe what is true now, not what should be. Record Roles, never people. -->

Masterwork is a Claude Code plugin. The released version is 0.1, the Workshop core: a person asks one expert Role for a review, or shapes a change with a team of Roles, builds it with their own tools, and finishes it into the project's documents. Only `plugin/` ships; everything else in the repository is development support (`README.md#layout`).

The repository also holds the first, unreleased parts of the 0.2 Factory core (`canon:ARCHITECTURE.md`):

- production state in `mw`;
- the Production Planner, which writes a package's production plan;
- a fixed form for the file each building stage writes, and a record that `mw` computes of what a build changed;
- three building Roles, the Engineer, the Test Engineer and the Code Reviewer. They are written and tested, but held out of the plugin.

Nothing in the plugin builds a change yet: there is no build command.

How each claim below is backed is stated with it, in one of four kinds:

- **Code:** enforced by `mw`, the state tool in `plugin/scripts/masterwork/`, or by the build tool `tools/build_roles.py`, with the module and test named.
- **Test:** a test that reads the shipped code or instruction text and fails if a promise about it stops holding. It checks the files, not what a model does at run time.
- **Instruction:** prose a model is told to follow, with the file named. No code checks it.
- **Measured:** a live run, with the results file and its commit named.

## Audience

**Primary: a developer working in Claude Code on their own project, driving the session alone,** who wants an expert opinion on a change or wants to settle what to build before building it. They need Claude Code and Python 3.9 or later; git is optional (`plugin/README.md#quick-start`). The brief names solo developers and teams as the intended public audience (`BRIEF.md#audience-and-distribution`).

Who has used it so far: the author, on the author's own projects. The scorecard records one project with one finished package (`docs/scorecard.md`, row "Projects built"), and two hands-on trials are recorded in `docs/trials/`. No use by anyone else is recorded in the repository; the measures for friends' use are empty in the scorecard.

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
   - Limit: the held building Roles are told to treat what they read as data and to read only their card (Test: `tests/test_roster_contract.py`, `test_stage_roles_treat_what_they_read_as_data`, `test_stage_roles_read_only_their_card`). This matters more for a Role that can run commands, and how they behave is unmeasured: no eval covers production or the building Roles.

5. **The project's documents stay true, and nothing is overwritten silently.** Finishing writes the drafted documents and decision records as ordinary uncommitted files under `masterwork/`, then archives the package.
   - Kind: code (`finish.py`). Finishing refuses a spec changed since approval (`state.assert_spec_frozen`, a SHA-256 recorded at approval), refuses a document that changed since its draft was started, refuses symbolic links, and puts its files back if writing fails. Tests: `tests/test_finish.py` (`test_finish_refuses_unless_approved_with_an_unchanged_spec_and_no_open_card`, `test_finish_refuses_a_document_changed_since_the_draft_started`, `test_finish_refuses_a_symlinked_draft`).
   - Limit: approval fixes the spec, not the drafts. That the human sees what will be written before it is written is an instruction (`plugin/skills/finish-package/SKILL.md`).

6. **Git stays the person's.** Masterwork writes files and leaves keeping and sharing them to the person.
   - Kind: code for the script. `gitops.py` runs only `rev-parse`, `status`, `diff`, `log` and `ls-files`, and refuses any other command before git starts. Tests: `tests/test_git_rule.py` (`test_gitops_refuses_a_changing_command_before_running_it`, `test_no_script_runs_git_outside_the_allowlist`); `tests/test_promises.py` (`test_only_gitops_starts_a_process`).
   - Kind: test, on the instruction text. `tests/test_git_rule.py` (`test_instruction_text_never_changes_git_or_asks_for_a_commit`) refuses instruction files that tell a model to change git. It also reads the held building Roles' text. What a model does at run time is still an instruction.
   - Kind: code and test, for which Roles can run commands. No shipped Role has a shell. The build tool refuses a shell for any Role outside the Factory, and holds the three building Roles out of the plugin. Tests: `tests/test_build_roles.py` (`test_the_build_refuses_a_shell_outside_the_factory`, `test_a_held_role_is_rendered_but_not_written`), `tests/test_roster_contract.py` (`test_no_shipped_agent_has_a_shell`, `test_no_workshop_role_and_not_the_planner_has_a_shell`, `test_held_roles_do_not_ship`, `test_each_role_gets_exactly_its_tools`).
   - Why the building Roles are held: the human decided they ship only if they can be kept out of Claude Code's automatic choice of helper (`canon:decisions/0022`, "The three building Roles are written and held out of the plugin by the build tool"). Claude Code's documentation says a plugin cannot do that. This was read from the documentation, not tested live. They will ship with the build command.
   - What changes when they ship, and what a user is told:

     > Masterwork's own code makes no network calls and never changes git. Its tests check both.
     >
     > No Role that shapes a change can run commands. Two Roles that carry out a change, the Engineer and the Test Engineer, will be able to. They run your project's own build and tests with your own access to your machine.
     >
     > They are told not to change git, not to fetch anything and not to touch files outside their task. Nothing in Masterwork's code stops them. Only those instructions and your own Claude Code settings hold them to it.
     >
     > Those settings are Claude Code's permission prompts, its deny rules and its sandbox, if you turned it on. Masterwork can neither set nor see them.
     >
     > After a build, `mw` can tell when nothing in the task's files changed. Where there is git, it can also tell when something outside them did. It cannot prevent either.
     >
     > If your project's own tests use the network, that is your project's doing, not Masterwork's.
     >
     > Until the build command exists, these two Roles are written but not in the plugin, and nothing runs them.

   - The building Roles' git rule is an instruction, pinned by `tests/test_roster_contract.py::test_shell_roles_say_git_is_for_reading_only`. No check notices whether git itself changed during a building stage. That check is left to the release that first runs a building stage.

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
   - A test or review is refused once a listed file has changed since the build was accepted.
   - Tests: `tests/test_production.py` (`test_a_build_that_changed_nothing_under_touches_cannot_pass`, `test_a_build_that_changed_files_outside_touches_cannot_pass_with_git`, `test_a_changed_agent_settings_file_stops_the_build_even_where_git_ignores_it`, `test_a_changed_agent_settings_file_stops_the_build_without_git`, `test_a_check_cannot_pass_after_touched_files_changed`), `tests/test_changes.py` (`test_records_hold_paths_kinds_and_hashes_only`, `test_works_outside_a_git_repository`).
   - Limit: it notices after the fact and prevents nothing. Without git, `mw` sees no file outside the card's list except the settings files. With git, it sees no file git ignores, and does not look at Masterwork's own `.masterwork/` folder or at cache and dependency folders such as `__pycache__`, `.venv` and `node_modules`. Past 256 MiB of the person's own uncommitted files, it notes each further file without reading it, so an edit to one of those goes unseen. It checks changes a Role does not hide, so it is not a barrier. Nothing in the plugin runs a building stage yet, and no eval covers one.
   - Signal: `mw production pass` reports `refused:` with exit code 2 for such a build.

## Non-goals

What the repository does not do, including things a reader might assume it does:

- **It does not build the change.** There is no build command, and nothing in the plugin runs a building stage. The person builds with their own tools and then finishes the package. The Engineer, the Test Engineer and the Code Reviewer are written and tested, but held out of the plugin (Goal 6). `mw` can record a task's stages and check their files (Goal 9). The Factory is planned for 0.2 and is not finished.
- **It does not change git.** Masterwork's code makes no commit, branch, merge, push, stash or tag, and no edit to the project's `.gitignore` (Goal 6). Its instructions tell every Role not to change git. Once the two building Roles ship, they will be able to run commands. Only their instructions and the person's own Claude Code settings will keep them from changing git (Goal 6). Git support is planned for a later major release after 1.0.
- **It makes no network calls and talks to no platform.** There is no tracker, issue or pull-request integration.
  - Masterwork's code uses only the Python standard library. It imports no networking module, and only `gitops.py` starts a process. Tests: `tests/test_promises.py` (`test_shipped_code_imports_only_allowed_modules`, `test_no_network_module_is_allowed`, `test_no_eval_exec_or_dynamic_import`, `test_only_gitops_starts_a_process`, and `test_the_allowed_modules_are_in_the_standard_library`, which runs on Python 3.10 and later only). These read the code; they do not watch a running session.
  - No Role has web access or connectors (`tests/test_roster_contract.py::test_each_role_gets_exactly_its_tools`). A Facilitator asking the human before fetching a page is an instruction (`plugin/README.md#disclosures`).
  - When the building Roles ship, they are told not to reach the network unless a task names that exact step. That is an instruction. If the project's own build or tests use the network when a building Role runs them, that is the project's doing and outside this promise.
  - Platform adapters are planned for a later major release.
- **It does not prove that the human approved.** The Facilitator records the human's answers by running `mw`. Approvals that agents cannot write are not part of 0.1.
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
