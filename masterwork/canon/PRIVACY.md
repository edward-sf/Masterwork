# Privacy

The personal data the product handles, why, for how long, and how people control it. Owned by the Privacy Engineer.

> Never record unfixed vulnerabilities, secrets, or personal data here. This file is part of your project and may become public. Describe categories of personal data. Never copy real values or name individuals.

<!-- Canonical artifacts describe what is true now. Record Roles, never people. -->

Masterwork is a Claude Code plugin that runs on the user's own machine, inside the user's own project. It has no accounts, no server and no telemetry. It collects no identifier about the person using it. The personal data it handles is incidental: what the person types into a session, and whatever personal data the person's project already holds and the Roles read.

Each claim about a control below says what kind of claim it is:

- **Code:** enforced in code. The module is named, and so is the test where there is one.
- **Instruction:** an instruction to a model. The file is named, and nothing checks that the model follows it.
- **Property:** a property of the code as read for this document. No test keeps it true.

No privacy behaviour has been measured in a live run: none of the scenarios under `evals/scenarios/` tests one.

## Data inventory

### In a user's project, when the plugin runs

| Category | Source | Where it is stored | Who can access it |
|---|---|---|---|
| Free text the person types: requests, answers, decisions, package and brief titles | The session. The Facilitator records it through `mw` or in package files | `.masterwork/packages/<name>/` (`spec.md`, `decision-log.md`, `package.md`, each Role's notes folder), `.masterwork/briefs/`, `.masterwork/briefs/explorations/`; after finishing or abandoning, `.masterwork/archive/<name>/` | Anyone who can read the project folder on that machine. The folder is kept out of git by its own `.gitignore` (see Consent and controls) |
| Personal data already in the user's project (in code, fixtures, documents, or issue text quoted into a spec) | Read by Roles and the Facilitator during a session | Not stored by Masterwork's code. A Role or the Facilitator could copy it into a workfile or a draft; they are told not to (see Consent and controls) | The Claude Code session that read it |
| Drafted project documents and decision records | Written by Roles in `.masterwork/packages/<name>/canon/` and `adrs/` | Copied on finishing into `masterwork/canon/` and `masterwork/canon/decisions/`, as uncommitted files meant to be kept and shared | Anyone the person shares the project with |
| Whether this person has taken the tour | `mw onboarding mark-toured` | `~/.masterwork/onboarded`, an empty file outside every project (code: `masterwork/cli.py`, `masterwork/hooks.py`; test: `tests/test_skills.py::test_mark_toured_creates_marker`) | That user account |
| Dates | The system clock | In the names and headings of exploration records (code: `masterwork/briefs.py`) | As for the workfiles |

Masterwork's code writes no git identity, user name, home-folder path or absolute project path into any file. This is a property of `plugin/scripts/masterwork/`, read for this document. One narrow case is tested: finishing renders a decision record without the git user's name and without a deciders field (code: `masterwork/finish.py`; test: `tests/test_finish.py::test_adr_has_roles_not_people`).

**The session-start hook stores nothing.** It reads the session's working folder, asks git for the top of the repository, and checks whether a few Masterwork files exist. It passes into the session the folder names of open packages and nothing from inside them (code: `masterwork/hooks.py`; tests: `tests/test_skills.py::test_session_start_says_when_work_is_in_progress_and_how_to_carry_on`, which checks that a package's title is not passed on and that no file changes, and `test_session_start_tour_notice_when_marker_missing`).

**Git is only read.** Masterwork's script runs only `rev-parse`, `status`, `diff`, `log` and `ls-files`, and its code calls only `rev-parse` and `ls-files` (code: `masterwork/gitops.py`; tests: `tests/test_git_rule.py::test_read_only_allowlist_is_exact`, `test_no_script_runs_git_outside_the_allowlist`). Nothing in the plugin reads commit authors. The one-Role review reads the uncommitted changes through `git status` and `git diff` in the main session (instruction: `plugin/skills/review/SKILL.md`).

### In this repository

- **The plugin's public attribution.** The plugin manifest (`plugin/.claude-plugin/plugin.json`) and the marketplace entry (`.claude-plugin/marketplace.json`) name the author and the repository. The install commands in `README.md` and `plugin/README.md` hold the repository owner's account handle. The author chose to publish these.
- **Contributor names and email addresses in git history.** Every commit carries a sign-off line under the Developer Certificate of Origin (`CONTRIBUTING.md`), as well as git's own author fields. This document makes no further claim about history, which was not read for it.
- **Test and eval identities are placeholders**, not real people. They are in `tests/` and `evals/`.
- **Results files hold no session text.** The files under `evals/results/` and `evals/comparison/results/` hold numbers, model and plugin names, versions and commit hashes. Before writing one, each runner looks in it for the home-folder path, git name and git email of the person running it. If any is there, the runner writes the figures to a temporary file outside the repository instead, and reports only which kind it found (code: `evals/run.py` `identity` and `personal_data`, reused by `evals/comparison/compare.py`; tests: `tests/test_eval_results.py::test_personal_data_names_the_kind_and_never_the_value`, `test_a_results_file_holding_personal_data_is_kept_out_of_the_repository`, `tests/test_comparison_runner.py::test_results_that_hold_personal_data_are_not_written_there`).
- **Material from other projects is theirs, not Masterwork's.** That covers material under `docs/packages/`, `evals/scenarios/*/fixture/` and `evals/comparison/changes/`, which belongs to other projects or to test fixtures. It is not Masterwork's own data and does not describe Masterwork's controls.

## Purposes

- **Free text in workfiles:** to shape a change with the person, and to keep why each decision was made for the Roles that resume or review the work.
- **Drafted documents and decision records:** to describe the project as it is, for later work. They are meant to describe categories of data, never values, and to name Roles, never people.
- **Tour marker:** so the session-start notice stops suggesting the tour to someone who has taken it.
- **Dates in exploration records:** to order them and keep each file name unique.
- **Personal data in the user's project:** Masterwork has no purpose for it. Roles may read it only as far as a task needs, and must describe it rather than copy it.
- **Repository attribution and DCO sign-offs:** to credit the published plugin, and to certify each contributor's right to submit a change.
- **The results-file check:** results files are published, so it keeps the identity of the person running an eval out of them.

## Retention

- **Workfiles in `.masterwork/`** are kept until the person deletes them. Finishing or abandoning a package moves its whole folder to `.masterwork/archive/` with no expiry, and never overwrites an earlier archive (code: `masterwork/finish.py`; test: `tests/test_finish.py::test_archive_never_overwrites`). Briefs and exploration records are kept the same way. No command deletes or prunes workfiles.
- **Workfiles are lost with their folder.** They are lost if the folder or its worktree is removed, or by `git clean -x`. They are not copied between worktrees, clones or machines (the README, Known limits).
- **Finishing copies only drafted documents and decision records.** It copies `canon/*.md` and `adrs/*.md` from the package and nothing else: Role notes, the spec and the decision log stay in the archive (code: `masterwork/finish.py`; test: `tests/test_finish.py::test_finish_writes_uncommitted_files_and_archives_the_package`). What it writes stays until the person changes or deletes it.
- **The tour marker** stays until the person deletes `~/.masterwork/onboarded`.
- **Git history** in this repository is permanent, sign-offs included.

## Consent and controls

- **The person runs everything.** Masterwork acts only through the commands the person runs and the session the person is in. Finishing asks before it writes into the project (instruction: `plugin/facilitator/FACILITATOR.md`; the README says no code checks that the person was asked).
- **Workfiles stay out of git by default.** Masterwork creates `.masterwork/` with a `.gitignore` holding `*`, so nothing in it shows in git (code: `masterwork/project.py` `ensure_local`; test: `tests/test_project.py::test_local_folder_ignores_itself`). A `.gitignore` already in that folder is left as it is (test: `test_an_existing_local_gitignore_is_left_alone`). In that case workfiles can show in git status, which the README says under Known limits.
- **Nothing goes into `masterwork/` before a finish.** Writes there happen only when a package is finished (test: `tests/test_project.py::test_nothing_under_masterwork_before_finish`). The files are left uncommitted, so the person decides what to keep or share.
- **Personal data is described, never copied.** Every Role is told never to copy personal data into any file, workfiles included, and to describe it by kind and place (instruction: `roles/_preamble.md`, built into `plugin/agents/*.md`; the wording is pinned by `tests/test_roster_contract.py`). The Facilitator is told the same (instruction: `plugin/facilitator/FACILITATOR.md`; pinned by `tests/test_skills.py`). The decision-log template says to record no personal data, and the decision-record template says to name Roles, never people (instruction: `plugin/templates/package/decision-log.md`, `plugin/templates/adr.md`). No code checks a draft for personal data before finishing writes it.
- **Every package is screened for privacy.** Each new package needs a privacy screening before approval, unless the project's documents index marks this document not-applicable (code: `masterwork/package.py`, `masterwork/screening.py`, `masterwork/state.py`; tests: `tests/test_state.py::test_unscreened_blocks_approval`, `tests/test_package.py::test_privacy_not_applicable_in_the_project_index_sets_screening_na`).
- **Leaving this document out takes the person's answer.** A package can mark it not-applicable only with a reason and a settled card that the person answered (code: `masterwork/canonedit.py`; test: `tests/test_canon_amend.py::test_dangerous_not_applicable_requires_human`). It also cannot be marked that way while a privacy screening is flagged (test: `test_privacy_na_refused_while_flagged`). `mw` checks that an answer was recorded, not what it says. An edit made directly to `masterwork/canon/index.md` is not caught, and it switches privacy screening off for later packages (the README, Known limits).
- **Seeing and deleting.** All of Masterwork's data is in ordinary files the person can read, edit and delete: `.masterwork/`, `masterwork/` and `~/.masterwork/onboarded`. There is no separate store, export or deletion command.

## Sharing

- **Masterwork's script makes no network call.** No module under `plugin/scripts/` imports a network library, and only `masterwork/gitops.py` starts a process, which is the local `git` (property, read for this document; the process rule is tested in `tests/test_git_rule.py::test_no_script_runs_git_outside_the_allowlist`). No test checks for network imports.
- **The model provider receives what the session reads.** Roles and the Facilitator run inside the person's Claude Code session, so what they read from the project (personal data included) goes to the model provider under the person's own Claude Code arrangement, like anything else in that session. Masterwork adds no processor of its own.
- **Roles have no shell, web access or connectors.** Each Role is declared with the tools Read, Glob, Grep, Write and Edit (the declaration is in `plugin/agents/*.md`, checked by `tests/test_roster_contract.py`). Claude Code applies the declaration; no Masterwork test or eval checks that it does. The list does not limit which files a Role can read or write.
- **Fetching a page needs the person's say-so.** The Facilitator is told to ask the person before anything that leaves the machine, such as fetching a page (instruction: `plugin/facilitator/FACILITATOR.md`).
- **Sharing is the person's choice.** Files are shared only when the person shares them: `masterwork/` documents are left uncommitted, and `.masterwork/` ignores itself.
- **For this repository**, published material (the plugin manifest, README, results files and git history) is public through the hosting platform.
