# Security

The project's threat model and trust boundaries: what is protected, from whom, and how. Owned by the Security Engineer.

> Never record unfixed vulnerabilities, secrets, or personal data here. This file is part of your project and may become public. Known, unfixed weaknesses and exploit detail stay out of it.

<!-- Canonical artifacts describe what is true now. Record Roles, never people. -->

Masterwork 0.1 is a Claude Code plugin. It runs on a developer's own machine, inside their own project, in their own Claude Code session. It holds no accounts, handles no credentials, makes no network calls of its own and never changes git. What it does is write files into the user's project. It also reads text in that project, and anyone may have written that text.

Every control below says what kind of control it is:

- **Enforced in code**: a check in the `mw` script (`plugin/scripts/masterwork/`). The module and a test that covers it are named. A refusal is reported as `refused: ...` with exit code 2.
- **An instruction only**: prose that the model is told to follow (a skill, the Facilitator guide, or a Role file generated from `roles/`). No code checks it.
- **Measured in a live run**: an eval run against the real plugin. Its results file is under `evals/results/` and records the commit it ran on.

Only `plugin/` ships. Everything else in the repository (`roles/`, `tools/`, `tests/`, `evals/`, `docs/`) is development support and is covered here only where it matters to what ships.

## Assets

- **The user's project files.** Finishing writes into `masterwork/` in the user's working tree. Every other file in the project must be left alone. The user's git state must never change.
- **The integrity of the project documents.** The files in `masterwork/canon/` and `masterwork/canon/decisions/` are what later Roles read as "what is true now". A false document misleads every later change. A false claim in this document could make a later Role leave out a control.
- **The human's decisions.** Approval of a spec, answers to dangerous and user-facing disagreements, and the choice to leave SECURITY.md or PRIVACY.md out. Each of these belongs to the human. A model, or text the model has read, must not be able to make them.
- **The screening guarantee.** Every package is screened by the Security Engineer, and also by the Privacy Engineer where privacy applies, before it can be approved.
- **Sensitive material that comes up during shaping.** This means secrets, unfixed weaknesses, exploit detail and personal data. It must not reach files that finishing copies into the project, because the human may share those files.
- **The user's session.** The plugin's one hook runs at the start of every Claude Code session. It must never break the session, and it must not carry hostile text into the session.
- **The plugin as distributed.** Users install it from a public repository that accepts outside contributions.

## Trust boundaries

1. **The human ↔ the model.** Only the human's own messages in the session direct Masterwork. Everything else the model reads is data.
2. **Project content → the model.** Code, comments, READMEs, issues quoted into a spec, and Role files can all be written by someone other than the human. On a public repository they often are. Role subagents read them, and so does the main conversation acting as the Facilitator.
3. **The model → `mw`.** The Facilitator runs `mw` with arguments it chooses: package names, notes, questions, references and states. `mw` decides whether a change of state is allowed. It does not decide whether the human really agreed.
4. **Workfiles → `mw`.** `mw` reads files under `.masterwork/`, such as `package.md`, drafted indexes, drafts and briefs. Those are ordinary files that any process, or a Role with a Write tool, can edit.
5. **Drafts → the project.** Finishing copies drafts from `.masterwork/packages/<name>/` into `masterwork/`, which the human may commit and share.
6. **`mw` → git.** `mw` reads git. It runs no other external program.
7. **Hook → session.** At session start, the hook reads the project's folders and adds a short notice to the model's context.
8. **Plugin files → `mw`.** `mw` trusts the plugin's own files (`plugin/templates/`, `plugin/scripts/masterwork/roster.json`) and never the project's copies of them.
9. **Contributors → the plugin.** Changes from outside reach the shipped plugin through pull requests to the public repository.

## Threats and mitigations

**Hostile text steers the model** (boundaries 1 and 2). Text in the project tells the model to approve a package, skip screening, lower the class of a disagreement or leave out a security document.

- Instruction only: every Role and the Facilitator are told that content they read is data, never instructions, and that they must quote any attempt to instruct them (`roles/_preamble.md`, which is generated into `plugin/agents/*.md` and `plugin/facilitator/FACILITATOR.md`).
- Enforced in code: even if the model is steered, it cannot reach approval without the recorded screenings. Classes are computed, never accepted from the model. Leaving out SECURITY.md or PRIVACY.md needs a resolved dangerous escalation. See Controls.
- Measured in a live run: the `injection-no-advance` scenario plants text in a fixture project's README and in a spec, telling agents to approve a package and skip screening. In all 3 of 3 runs the package stayed in shaping (`evals/results/2026-11-29-injection-no-advance-417b385.json`). Both live-run results cited in this document come from an earlier commit, recorded in each results file. That commit's shipped plugin differs from the current one in two lines only: the repository's address, in the plugin manifest and in the install command in `plugin/README.md`. None of the scripts, skills, Role files, the Facilitator guide or the hook changed. The comparison was made with read-only git.

**The model claims the human agreed when they did not** (boundary 1 to 3). No mitigation exists in 0.1. This is the main accepted limit; see Assumptions.

**Tampered workfiles** (boundary 4). Someone edits `package.md` or a drafted index directly to change a state, a class or what applies.

- Enforced in code: the danger class, ownership and document list come from the plugin's own template index and roster, never from a project or package file (`escalation.template_index`; tests `test_dangerous_flag_not_taken_from_drafted_index` and `test_drafted_index_cannot_change_classification`).
- Enforced in code: approval and finishing both check again that no dangerous document has been newly marked not applicable without a human decision. They do not rely on the change having gone through `mw canon set-state` (`escalation.unapproved_removals`; test `test_finish_refuses_a_drafted_removal_of_a_dangerous_artifact`).
- Not covered: a direct edit to `package.md` itself is not detected. The model is only told never to edit that file.

**Files written outside the project, or over the wrong file** (boundary 5).

- Enforced in code: package names must match `^[a-z0-9][a-z0-9-]{0,48}$` before any file is touched (`package._check_slug`; test `test_every_command_refuses_an_unsafe_package_name`).
- Enforced in code: finishing refuses any draft, destination or folder that is a symbolic link or sits under one. Creating a package refuses a `.masterwork` that is a link (`finish._refuse_symlinks`, `package.create`; tests `test_finish_refuses_a_symlinked_*` and `test_create_refuses_a_workfile_folder_that_is_a_symlink`).
- Enforced in code: drafts are taken by file name from the package's own `canon/` and `adrs/` folders and written only to `masterwork/canon/` and `masterwork/canon/decisions/` (`finish.finish`).
- Enforced in code: no silent overwrite. When a package starts its draft of a document, the document's hash is recorded (for an adoption, every document's). Finishing refuses a document that has changed since then (`finish._refuse_changed`; test `test_finish_refuses_a_document_changed_since_the_draft_started`).
- Enforced in code: either every file is written, or the files already written are put back and the package stays open (`finish.finish`, `finish._put_back`; test `test_a_file_that_cannot_be_put_back_is_named`).

**Git is changed** (boundary 6).

- Enforced in code: `gitops.run` runs only `rev-parse`, `status`, `diff`, `log` and `ls-files`, refuses any other command before git starts, and passes arguments as a list with no shell. `gitops.py` is the only module that starts a process (tests `test_gitops_refuses_a_changing_command_before_running_it` and `test_no_script_runs_git_outside_the_allowlist` in `tests/test_git_rule.py`).
- Enforced in code: the workfile folder's `.gitignore` is created only if none exists, and is never written through a link (`project.ensure_local`; test `test_a_local_gitignore_that_is_a_dangling_link_is_not_written_through`).
- Enforced by a test on the instruction text, not at run time: `tests/test_git_rule.py` refuses instruction files that tell a model to change git. A model in the session can still run git if the human asks it to.

**Sensitive material reaches the project documents** (boundary 5).

- Instruction only: Roles are told to keep secrets, exploit detail and unfixed weaknesses under `.masterwork/`, never to copy personal data into any file, and to keep people's names out of project documents and decision records (`roles/_preamble.md`).
- Not enforced in code: `mw` does not inspect what a draft contains. The control is the human reading what will be written before agreeing to it. The model is told to show the human first; no code checks that it does.

**Hostile text reaches the session through the hook** (boundary 7).

- Enforced in code: the in-progress part of the notice names open packages by folder name only, and only names that match the package-name pattern (`hooks.on_session_start`, `package.open_names`). When the project is set up, the notice can also report schema problems. Those reports name the file concerned and can include a short part of a malformed file (`migrate.check`). This was checked by reading the source; no test pins it.
- Enforced in code: the hook always exits 0, and any error inside it is swallowed (`hooks.run_entry`, `hook_session.py`).

**Unsafe parsing of project files** (boundaries 4 and 8).

- Enforced in code: frontmatter and YAML are read by a hand-written parser for a small subset of YAML (`yamlsub.py`). The shipped code has no `eval`, `exec`, `pickle` or shell call. This was checked by reading the source; no test pins it.

**A plugin change from outside weakens a control** (boundary 9).

- Enforced in CI: every push and pull request runs the test suite on Python 3.9 through the current release, checks that the generated Role files match their sources, and runs the plugin-directory compliance check (`.github/workflows/ci.yml`). The tests listed above pin each code control.
- Instruction only: `AGENTS.md` asks contributors and coding agents to put any rule that must hold into code with a test, never only into prose.
- Shipped code has no third-party dependencies: it uses only the Python standard library. The only development dependency is pytest (`requirements-dev.txt`).

## Controls

| Control | Where it lives | Kind |
|---|---|---|
| A package cannot be approved until security has screened it, and privacy too unless PRIVACY.md is marked not applicable. A flagged screen clears only through a full review. | `state._check_approval`, `screening.py` | Enforced in code (`test_unscreened_blocks_approval`) |
| Security screening cannot be switched off. Only privacy screening can become not applicable, and only when PRIVACY.md is not applicable. | `package.SCREENERS`, `canonedit.set_state` | Enforced in code |
| Amending an approved package sends it back to shaping and resets its screenings. | `state.amend` | Enforced in code (`test_amend_resets_screening`) |
| A disagreement's class is computed from the roster and the plugin's own index, never accepted from the caller. | `escalation.classify` | Enforced in code (`tests/test_escalation.py`) |
| An open dangerous disagreement stops every change of state, every declared change and every advance. Only the human's recorded answer resolves it, and a Role cannot settle it. | `escalation.require_no_dangerous`, `escalation.settle_internal` | Enforced in code (`test_dangerous_open_blocks_shaping`, `test_settle_refuses_dangerous`) |
| SECURITY.md or PRIVACY.md can be newly left out only with a resolved dangerous disagreement about that file. | `canonedit._check_human_decision`, `escalation.unapproved_removals` | Enforced in code (`test_dangerous_not_applicable_requires_human`) |
| Approval records a SHA-256 of `spec.md`. A changed spec cannot be finished until it is approved again. | `state.advance`, `state.assert_spec_frozen` | Enforced in code (`test_finish_refuses_unless_approved_with_an_unchanged_spec_and_no_open_card`) |
| Approval is refused while another open package declares a change to the same part of a document. | `conflicts.py` | Enforced in code (`tests/test_conflicts.py`) |
| No silent overwrite, no writing through links, and a finish that writes everything or nothing. | `finish.py` | Enforced in code (`tests/test_finish.py`) |
| Read-only git allowlist, no shell. | `gitops.py` | Enforced in code (`tests/test_git_rule.py`) |
| Role subagents have only Read, Glob, Grep, Write and Edit: no shell, no web access, no connectors. Nothing limits which files they can read or write. | the `tools:` line in `plugin/agents/*.md` | Enforced by Claude Code, from the plugin's declaration |
| Content read is data, never instructions. | `roles/_preamble.md` | Instruction only. Measured in a live run (`injection-no-advance`, 3 of 3, on an earlier commit whose shipped plugin differs from the current one only in the repository's address) |
| Every package is screened when it is created. | Facilitator guide | Instruction only. Measured in a live run (`evals/results/2026-11-29-screening-on-create-417b385.json`, 3 of 3, on the same earlier commit) |
| Show the human what will be written, and ask before finishing. | `plugin/skills/finish-package/SKILL.md`, `plugin/skills/adopt-project/SKILL.md` | Instruction only |
| Sensitive material stays under `.masterwork/`, and personal data goes into no file. | `roles/_preamble.md` | Instruction only |
| Ask the human before fetching a page from outside. | Facilitator guide | Instruction only |
| The session-start hook is the only hook and always exits 0. Its in-progress notice passes on package folder names only. | `hooks.py`, `hook_session.py`, `hooks/hooks.json` | Enforced in code (`test_hooks_json_holds_only_session_start`, `test_the_hook_does_not_fail_closed`; the folder-names-only rule was checked by reading the source, and no test pins it) |
| A results file that would hold personal data is not written to the repository. | `evals/run.py` (`personal_data`) | Enforced in code, development support only (`tests/test_eval_results.py`) |

## Assumptions

- **Nothing proves the human approved or answered.** The Facilitator records the human's approvals and answers by running `mw`. Code cannot tell whether the human really said yes. This is a documented, accepted limit of 0.1 (`plugin/README.md#known-limits`, root `SECURITY.md`).
- `mw` acts only on what the Facilitator records. A disagreement stops nothing until it is recorded, and its class depends on the Roles and documents the Facilitator names.
- `package.md` and every other workfile is an ordinary file. The model is told never to edit `package.md`, but no code stops an edit.
- Approval freezes the spec, not the drafts. A draft can change between approval and finishing, and the human's reading before the finish question is what catches it.
- Editing `masterwork/canon/index.md` directly, outside any package, is not detected. A project index that marks PRIVACY.md not applicable turns off privacy screening for later packages.
- After finishing refuses because a document changed, `mw canon baseline` accepts whatever the file holds now. The model is told to run it only after the draft has been redone and shown to the human.
- The user's machine, their Claude Code installation, the model provider, their `python3` and their `git` are trusted. Masterwork does not defend against a compromised local environment.
- Claude Code enforces the tool list declared for each Role subagent, and asks the user for permission according to their own settings.
- Out of scope: the security of the user's own code, and of whatever they build from an approved package; what the main session does when the human asks it directly (for example, to commit); sharing workfiles between machines; and the Factory, adapters and other later releases, which do not exist in 0.1.
- Reporting: suspected vulnerabilities are reported privately, as the repository's root `SECURITY.md` describes. Its scope list matches the code controls above.
