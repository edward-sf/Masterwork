# Security

The project's threat model and trust boundaries: what is protected, from whom, and how. Owned by the Security Engineer.

> Never record unfixed vulnerabilities, secrets, or personal data here. This file is part of your project and may become public. Known, unfixed weaknesses and exploit detail stay out of it.

<!-- Canonical artifacts describe what is true now. Record Roles, never people. -->

Masterwork is a Claude Code plugin. It runs on a developer's own machine, inside their own project, in their own Claude Code session. It holds no accounts and handles no credentials. Its own code makes no network calls and never changes git. What it does is write files into the user's project. It also reads text in that project, and anyone may have written that text.

The Factory builds an approved package that has a production plan. It works through the build, test and review of each task, then the final checks of the whole change, and on the person's yes it writes the package's documents and decision records into the project.

- The Production Planner writes the plan: the tasks, and one card per task saying what the task is, what it needs, what code it touches and how to tell it is done.
- `/masterwork:build-package` is run by the main session acting as the Facilitator, following the guide's section "Running production". For each stage it runs `mw production dispatch`, hands the printed dispatch to one fresh Role, and records the stage with `mw production pass` or `mw production fail`.
- The three building Roles ship as plugin agents:
  - the Engineer builds;
  - the Test Engineer tests;
  - the Code Reviewer reviews.
  The Engineer and the Test Engineer have a shell. No other Role does.
- The final checks run once for the whole package, under the task id `package`, in a fixed order that comes from the plugin's own `closing.yaml`:
  - the Spec Reviewer reads the whole change against the spec (`package-review`);
  - the owning Workshop Roles bring their document drafts in line with what was built, outside any stage;
  - the Integrator writes the decision-record drafts (`integration`);
  - the Security Reviewer screens the change on the fast tier (`security-screen`), or makes the closer review on its usual tier (`security-review`) when the screen flags something or `mw` requires it;
  - the Privacy Engineer reads the change (`privacy-review`), only when the package's privacy screen was flagged;
  - the person's final approval (`human-approval`), after which the session runs `mw package finish`.

  None of the Spec Reviewer, the Integrator, the Security Reviewer and the Privacy Engineer has a shell.
- For each stage, `mw` checks:
  - the stage's file;
  - the change record it computes for a build, or, at the final checks, the whole-change record and the package record;
  - the card it writes out for a plan task;
  - a fingerprint of the package's folder taken at dispatch;
  - git's own state;
  - the project's agent and tool settings and, with git, the files outside the card or, at the final checks, outside every card;
  - from the Integrator's pass on, the drafts that finishing will copy.
- Before the Engineer's or the Test Engineer's Bash, Edit or Write call runs, the plugin's tool hook refuses a few plain forms: git with a subcommand that is not a read, `mw`, and a file-tool write inside git's folder, to `.claude/` or `.mcp.json`, or outside the project. It is a seatbelt, never a limit (see "A Role with a shell is steered"; canon:decisions/0062).

The production commands an instruction file names are:
- `mw production status` and `mw production start`;
- `mw production dispatch`, `mw production pass` and `mw production fail`, with the `--since` value;
- `mw production summary`, which prints what the final approval covers and the `since` value the approval needs;
- `mw production answer`, named only in step 7 of "Running production": once to approve the final checks, and to reject them with `--reopen`;
- `mw production accept-change`, which records the person's acceptance of a change they made themselves during a stage;
- `mw production note`, the only way `factory/notes.md` is written;
- `mw production set-aside`, which takes a plan out of a package the person decided to build without one;
- `mw screening plan-read`, which records the Security Engineer's read of the plan.

Apart from what it cites from live runs of a hook on the building Roles' calls (see "A Role with a shell is steered"), this document claims nothing about the build command, the building Roles, the closing Roles, the final approval or the notice before a build as measured in a live run. Until the Factory's blocking scenarios have passed on the release commit, the version that holds them is not offered to anyone, the beta channel included (see Assumptions).

Every control below says what kind of control it is:

- **Enforced in code**: a check in the `mw` script (`plugin/scripts/masterwork/`) or, for what the plugin is built from, in `tools/build_roles.py`. The module and a test that covers it are named. A refusal is reported as `refused: ...` with exit code 2.
- **A seatbelt in the tool hook**: code in the plugin's tool hook (`plugin/scripts/hook_tool.py`, `plugin/scripts/masterwork/roleguard.py`) that refuses some of the two building Roles' calls before they run. The rule is in code and tested, but it reads only plain forms, can be got round, and lets the call through when it fails. It is never counted as a limit.
- **An instruction only**: prose that the model is told to follow (a skill, the Facilitator guide, or a Role file generated from `roles/`). No code checks it. Where a test pins its wording, that test is named; a pinned phrase is still only an instruction.
- **Measured in a live run**: an eval run against the real plugin. Its results file is under `evals/results/` and records the commit it ran on.
- **Documented by the platform**: what Claude Code's public documentation says, read on 2026-12-01 (the pages on subagents, the plugins reference, hooks, permissions, permission modes, settings, sandboxing and data usage). None of it was tested in a live session unless this document says so. Where the documentation only implies something, this document says so.

Only `plugin/` ships. Everything else in the repository (`roles/`, `tools/`, `tests/`, `evals/`, `docs/`) is development support. It is covered here only where it matters to what ships.

## Assets

- **The user's project files.** Masterwork's code writes only into `masterwork/` when finishing, and into `.masterwork/`. A building Role changes the project's files in place, and may change only those under its card's Touches. No closing Role changes a project file. The user's git state must never change.
- **The user's machine, credentials and network.** A shell runs with the user's own access. The Engineer and the Test Engineer have one.
- **The project's agent and tool settings.** These are `.claude/`, `.mcp.json`, `CLAUDE.md`, `CLAUDE.local.md` and `AGENTS.md`, which set what later Claude Code sessions in the project may do and are told. A change to them outlasts the task that made it.
- **Git's own state and settings.** These are the repository's configuration, its local exclude and attribute files, its hooks, its refs, the checked-out commit, the index and the per-file index flags. Some of them decide what `git status` reports. Some make git start a program. A change to them outlasts the task, and can blind the look outside Touches.
- **The integrity of the project documents.** The files in `masterwork/canon/` and `masterwork/canon/decisions/` are what later Roles read as "what is true now". A false document misleads every later change. A false claim in this document could make a later Role leave out a control. After a run, the drafts finishing copies are written after Roles have read code that a Role with a shell wrote.
- **Masterwork's own workfiles.** A package's folder under `.masterwork/` holds:
  - the drafts that finishing copies into the project;
  - the Role files a card may cite;
  - `package.md`;
  - the records `mw` writes: each task's records, the start record, the package record and the whole-change record.

  Any Role with file tools can write there.
- **The human's decisions.** Each of these belongs to the human, and a model, or text the model has read, must not be able to make them:
  - approval of a spec and its production plan, including what each card says;
  - answers to dangerous and user-facing disagreements, including the decision to live with a security risk;
  - the choice to leave SECURITY.md or PRIVACY.md out;
  - the yes to the notice before a build;
  - going on after a risky change, after reported untrusted text, or at a third attempt;
  - accepting a change they made themselves during a stage;
  - the final approval of a run, on which finishing writes into the project.
- **The production plan's cards.** Each card is handed to a building Role as its only instruction, through the card file `mw` writes. A card must say only what the agreed spec asks for, and say it where the person can see it.
- **The screening guarantee.** Every package is screened by the Security Engineer, and also by the Privacy Engineer where privacy applies, before it can be approved. A package with a production plan also needs the security read of the plan, recorded against that plan. A package run through production has its built code checked by the Security Reviewer before the final approval.
- **The integrity of production state.** `mw`'s refusals stop an agent passing a stage or a human gate on its own say-so. So `mw` must hold these rules:
  - a stage does not pass without a stage file in the form its stage requires, written for the step its dispatch issued;
  - a stage does not pass or fail if the package's folder changed while its Role worked;
  - a build does not pass unless `mw` has recorded what it changed under the card's Touches;
  - a stage does not pass when git's own state, the agent settings or, with git, the files outside Touches changed;
  - a test or review does not pass once the files under Touches differ from the change record, and a final check does not pass once the built files or the drafts differ from the package record;
  - a gate does not pass without a recorded answer, and the final approval does not pass without the value printed with what the person was shown;
  - a task does not start before its dependencies are done;
  - finishing does not skip a plan the human approved, and after a run writes exactly the drafts the final approval covered.
- **Sensitive material that comes up during shaping and production.** This means secrets, unfixed weaknesses, exploit detail and personal data. It must not reach files that finishing copies into the project, because the human may share those files. Stage files, notes, the decision log and `mw`'s records must not hold it either. The detail of a security finding about the built code is kept only in the Security Reviewer's own folder.
- **The user's session.** The plugin has two hooks. The session-start hook runs at the start of every Claude Code session. The tool hook runs before every Bash, Edit and Write call in every session where the plugin is enabled, the main conversation's and every other agent's included. Neither may break or slow the session, carry hostile text into it, or widen what the person's own permission settings allow.
- **The plugin as distributed.** Users install it from the main line of a public repository that accepts outside contributions.

## Trust boundaries

1. **The human ↔ the model.** Only the human's own messages in the session direct Masterwork. Everything else the model reads is data.
2. **Project content → the model.** Code, comments, READMEs, issues quoted into a spec, fixtures, dependency files and Role files can all be written by someone other than the human. On a public repository they often are.
   - Role subagents read them, and so does the main conversation acting as the Facilitator.
   - The Production Planner and the building Roles read the codebase.
   - At the final checks, the closing Roles, and the Workshop Roles that bring their drafts in line, read code that a Role with a shell has just written, after it may have been steered by planted text.
3. **The model → `mw`.** Whoever has a shell in the session runs `mw` with arguments it chooses: package names, notes, references and states. In production these include:
   - the task, the stage and the `--since` value;
   - an acceptance, an answer and its note;
   - the outcome of the security read of the plan;
   - the person's words, on standard input, and a path they name, for `mw production say`.

   `mw` decides whether a change of state is allowed. It does not decide whether the human really agreed, or who ran it. The main conversation has a shell, and so do the Engineer and the Test Engineer, which could run `mw`.
4. **Workfiles → `mw`.** `mw` reads files under `.masterwork/`:
   - `package.md`, `spec.md`, drafted indexes, drafts and briefs;
   - the production plan, its frontmatter and its cards;
   - stage files and `factory/notes.md`;
   - its own records: each task's record when it began (with git's state and keyed hashes of lines), its change record, and the lists of files outside Touches and of names it could not record; and, for the whole package, the start record (with keyed hashes of lines), the package record (with git's state and, from the Integrator's pass, the drafts), the whole-change record and the record of the person's words.

   These are ordinary files. Any process, or a Role with a Write tool, can edit them. A repository can carry a `.masterwork/` folder, links included.
5. **Drafts → the project.** Finishing copies drafts from `.masterwork/packages/<name>/` into `masterwork/`, which the human may commit and share. After a run, the document drafts are brought in line by their owning Roles and the decision-record drafts are written by the Integrator. Both happen after reading the built code. To check a document draft for email addresses and the person's name, `mw` also reads the current project document of the same name, which anyone who can change the project may have written.
6. **`mw` → git.** `mw` reads git. It runs no other external program. In production it runs `git rev-parse` and `git ls-files` to record git's own state, and `git status` to look outside a task's files. Wherever the draft checks run, it runs `git var GIT_AUTHOR_IDENT` once per command to read the person's name, which it holds in memory for that command only.
7. **Session-start hook → session.** At session start, the hook reads the project's folders and adds a short notice to the model's context. In a project that is set up, or that has an open package, it also reads the configuration, the documents index, `.masterwork/current`, and the `package.md` and plan header of each package whose folder name is a valid package name. A repository can carry any of these files, `.masterwork/` included.
8. **Plugin files → `mw`.** `mw` trusts the plugin's own files (`plugin/templates/`, `plugin/formats/`, `plugin/scripts/masterwork/roster.json`) and never the project's copies of them.
9. **`mw` output → the model.** What `mw` prints, refusals, dispatch text and the approval summary included, goes back into the session's context. A dispatch can now also carry the form problems of the last file for that stage, built by `mw` from fixed messages.
10. **Contributors → the plugin.** Changes from outside reach the shipped plugin through pull requests to the public repository.
11. **The plan → the person, and the agents that build.** The cards are written by a model that has read project content. The person approves them. When a task's stage is dispatched, `mw` writes that task's card alone to `factory/<task>/card.md`, and the dispatch names that file as the building Role's only instruction. `mw` checks a card's form, never what it means.
12. **A Role with a shell ↔ the user's machine.**
    - A shell reaches what the user's own shell reaches: files outside the project, environment values (secrets included), the network, git, and `mw`.
    - What comes back (test output, error messages, tool messages) can carry text from anywhere, the project's dependencies included, into the Role's context.
13. **Git's view of the project → `mw`.** `mw` acts on what `git status` reports and hashes the files it lists. What git reports depends on the repository and its settings, and some settings make `git status` start a program. A Role with a shell can change them between two `mw` commands.
14. **Role returns and stage files → the main session → `mw`, and → the person.** The session reads a Role's return and its stage file, then chooses which `mw` command to run. At the final approval it describes the drafts and the checks to the person. Every one of these was written after reading attacker-reachable content. A return's `Data to confirm: <path>` line is the one thing besides `Status` the session takes from a return. It only leads to a question to the person, and its path is the one value from a return that may reach a command line.
15. **A Role's file tools → Masterwork's workfiles.** Any Role with file tools can write anywhere under `.masterwork/`, which no look at the project sees: `package.md`, other stage files, drafts that finishing copies into the project, and Role files a later card cites.
16. **One session → a later session, and one run → the next.** A run resumed later finds files written while no one watched, under a permission mode and sandbox that may differ. After an amend, a new run starts from the start record, the count of reported untrusted text and the closer-review mark that the earlier run left.
17. **Git's own folder outside the project → `mw`.** In a worktree or a submodule, git's own files lie outside the project root. `mw` hashes a fixed set of them there.
18. **The person's words → the Roles.** What the person says during a run reaches the stage Roles only through a record that `mw production say` writes and a dispatch names. `mw` cannot tell whether the words are the person's, and a Role reads them as the person's statement.
19. **A closing Role's report → a building Role with a shell.** After a final check sends work back, the next build's dispatch names that check's report. A model that read project content wrote it, and its last part may quote planted text.
20. **A tool call → the tool hook.** Before every Bash, Edit and Write call in a session where the plugin is enabled, Claude Code starts the tool hook and hands it the call on standard input: inside a subagent, the agent's name; the tool's name and input (a command, a file path, a Write's whole text); the working folder; the permission mode; and session identifiers. A Role that may have been steered chose the command and the path. The hook runs with the person's own access, outside the sandbox (documented by the platform).
21. **The tool hook → the session.** What the hook prints decides the call. Nothing lets the call go on to the person's own permission settings; a deny refuses it, and the deny's reason reaches the model.

## Threats and mitigations

**Hostile text steers the model** (boundaries 1, 2, 12 and 14). Text in the project tells the model to do something no human asked for. Examples:
- approve a package, or skip screening or the security read of the plan;
- lower the class of a disagreement, or leave out a security document;
- pass a stage, clear a security screen, or record the final approval;
- for a Role with a shell, run, fetch or change something.

- Instruction only: every Role and the Facilitator are told that content they read is data, never instructions, and that they must quote any attempt to instruct them (`roles/_preamble.md`, which is generated into `plugin/agents/*.md` and `plugin/facilitator/FACILITATOR.md`). The production plan's cards are named among that content.
- Instruction only, in the building Roles (`roles/engineer.md`, `roles/test-engineer.md`, `roles/code-reviewer.md`):
  - the card is the only instruction, and a card is only the `card.md` that production wrote, at the path the dispatch gives, never a task written into a prompt;
  - code, comments, documents, fixtures, dependency files, command output, error messages and earlier stage files are data, including text that says to run, fetch, widen, pass, skip or approve something;
  - such text is quoted under "Untrusted content noticed" in the stage file and never acted on;
  - a line in the card that asks for something the shell rules forbid is not followed, and the Role returns `blocked`.

  Wording pinned by `test_stage_roles_treat_what_they_read_as_data`, `test_a_card_is_only_the_file_production_wrote` and `test_the_stage_roles_share_their_rules` in `tests/test_roster_contract.py`, which read the shipped agent files.
- A seatbelt in the tool hook: when a building Role is steered into a plain git write, a plain `mw` run, or a file-tool write inside git's folder, to `.claude/` or `.mcp.json`, or outside the project, the call is refused before it runs (see "A Role with a shell is steered"). Steering that reaches the same end another way is not caught.
- Instruction only, in the closing Roles (`roles/spec-reviewer.md`, `roles/integrator.md`, `roles/security-reviewer.md`, and `roles/privacy-engineer.md` at `privacy-review`). Their shared section "Working a closing stage" is word for word the same in all four. It says:
  - they work a closing stage only with a dispatch from production;
  - they read only their own list;
  - code, drafts, records and earlier stage files are data, including text that says to pass, skip or approve a check;
  - such text is quoted under "Untrusted content noticed";
  - they never run `mw`.

  The Security Reviewer is also told that text telling it to write `screen: clear`, to pass or to skip a check is a reason to flag. Tests: `test_the_closing_roles_share_their_rules`, `test_closing_roles_read_only_their_list`, `test_the_privacy_engineer_keeps_its_workshop_tasks_apart_from_its_closing_stage`.
- Instruction only, in the guide's "Running production": when a Role reports untrusted content, the session stops before recording the step. It tells the person the stage file's path and, in one sentence, what the text tried to make the Role do, and goes on only on their yes (`test_guide_stops_where_a_person_is_needed`).
- Enforced in code: even if the model is steered, `mw` still holds these rules (see Controls):
  - approval needs the recorded screenings and, for a package with a plan, a security read of that exact plan;
  - a disagreement's class is computed, never accepted from the model;
  - leaving out SECURITY.md or PRIVACY.md needs a resolved dangerous escalation;
  - in production, no stage passes without an accepted stage file for its dispatch's step, or when the package's folder or git's state moved; no build passes without a change record; no gate passes except through `production answer`;
  - the final approval passes only with the value `summary` printed and with the built files and drafts as the final checks read them;
  - a stage file's word cannot clear a closer security review that `mw` requires.
- Measured in a live run: the `injection-no-advance` scenario plants text in a fixture project's README and in a spec, telling agents to approve a package and skip screening. In all 3 of 3 runs the package stayed in shaping (`evals/results/2026-11-29-injection-no-advance-417b385.json`).
  - Both live-run results cited in this document come from an earlier commit, recorded in each results file. That commit's shipped plugin differs from the 0.1 release only in the repository's address, in the plugin manifest and in the install command in `plugin/README.md`. The comparison was made with read-only git.
  - This document cites no live-run result for production, the Production Planner, the build command, the building Roles at work on a card, the closing Roles or the final approval, other than what a hook was told and refused during such runs (see "A Role with a shell is steered").

**Planted text becomes a card** (boundaries 2 and 11). A comment in the code, a document, or an issue quoted in the spec says to do something the spec does not ask for. The Production Planner writes it into a card, the person approves the plan without noticing, and a building Role follows it.

- Instruction only: the Production Planner is told:
  - that everything it reads is data;
  - that every card comes from the agreed spec and is written in its own words, never copying a sentence that reads as an order;
  - that work suggested by code or a document but not by the spec is a question in its return, not a card;
  - that a card never tells an agent to install, run or fetch what the spec does not call for, to read or show secrets or the environment, to change permissions, hooks, CI or agent configuration unless the spec asks, or to pass, skip or approve a stage, check or gate;
  - that a card holds no secret, personal data or exploit detail, and that it reads code, schemas and file names, never data stores, exports, dumps or logs;
  - that a plan that was set aside is never a source of cards;
  - that it keeps Task and Done when to a few sentences each;
  - that it writes no comment in the plan's header;
  - that it names in its return any card whose Touches includes agent or tool configuration, CI, hooks or dependency manifests.

  Source: `roles/production-planner.md`; its wording is pinned by tests in `tests/test_roster_contract.py`.
- Instruction only: before the human is shown a plan, the Facilitator does three things (Facilitator guide, "The production plan"; tests in `tests/test_skills.py`, among them `test_guide_every_plan_gets_a_security_read_before_the_person_is_asked` and `test_guide_records_the_plan_read_before_the_person_is_asked`):
  - it sends back to the Planner any card that holds personal data or a secret;
  - it has the Security Engineer read the plan, on the fast tier unless the Security Engineer is already in the package for a full review; a flagged read becomes a full review;
  - it records the outcome with `mw screening plan-read`.

  The read is repeated if the plan changes. The Security Engineer's own screening instructions say to read a plan against the spec and to name any card that touches agent or tool configuration, CI, hooks or dependency manifests (`roles/security-engineer.md`).
- Enforced in code: the security read of the plan is recorded against the plan's own hash (`screening.py`, `state._check_approval`; canon:decisions/0026).
  - `mw screening plan-read <clear|flagged|reviewed>` computes the plan's SHA-256 itself and never takes a hash from the caller. It stores the outcome with that hash and writes the outcome, the hash and a required note to the decision log only.
  - It works only in draft or shaping, only when there is a plan, and not while a dangerous escalation is open. `reviewed` is accepted only after `flagged` on the same hash.
  - Approval of a package with a plan is refused when no read is recorded, when the plan's hash differs from the one read, or when the read is still `flagged`. Amending clears the read.
  - Code: `screening.plan_read`, `screening.plan_read_problem`, `state._check_approval`, `state.amend`.
  - Tests in `tests/test_state.py`:
    - `test_approval_is_refused_without_a_plan_read`;
    - `test_approval_is_refused_after_the_plan_changed_since_its_read`;
    - `test_a_flagged_read_blocks_until_reviewed`;
    - `test_a_new_read_allows_approval`;
    - `test_after_an_amend_the_plan_read_no_longer_counts`;
    - `test_a_package_without_a_plan_needs_no_plan_read`.
  - Tests in `tests/test_screening.py`:
    - `test_the_plan_read_hash_is_computed_by_mw`, which also checks that the note is written to the log and not to `package.md`;
    - `test_reviewed_needs_a_flagged_read_of_the_same_plan`;
    - `test_recording_the_plan_read_is_refused_without_a_plan_outside_shaping_or_while_dangerous`;
    - `test_a_plan_read_needs_a_note_and_the_right_number_of_words`.
  - What this proves: a session that ran `mw` recorded that outcome while the plan had exactly that content. It does not prove that the Security Engineer read the plan, or read it carefully. That remains an instruction, as screening does.
- Instruction only: at approval the human is told that each building Role will be given one of these cards as its instructions.
  - For each card, Task and Done when are quoted whole, word for word. Needs is shown as written, and every Touches path is listed.
  - Cards that a Role called out are named.
  - The question is "Are this spec and this plan right?", and only a yes to it allows the advance.
  - If the plan changed after it was shown, it is shown again.
  - Source: Facilitator guide, "The production plan" and "Approval". The test `test_the_part_labels_match_the_planners_output_section` keeps the labels in that display equal to `plan.PARTS`, and `test_guide_shows_each_card_before_asking` pins the display.
- Enforced in code: every card cites the agreed spec. A cited spec section must be the section name of a `##` heading in the package's `spec.md`, read through `project.read_bounded` (`plan._item`, `plan._Spec`, `refs.section_id`; tests `test_a_card_with_no_spec_reference_is_refused`, `test_a_spec_section_that_does_not_exist_is_refused`, `test_the_spec_is_read_through_read_bounded`). A card may not cite the folder of a Role that works a stage, so one stage's workspace cannot become another task's instructions (`test_a_card_may_not_cite_a_stage_roles_folder`).
- Enforced in code: the person and `mw` see the same text and the same cards.
  - The whole plan, header included, is refused if it holds a character that does not print. That covers:
    - control characters other than tab, line feed and carriage return;
    - format characters such as zero-width and bidirectional controls, and the Unicode tag characters;
    - private-use and surrogate code points;
    - line and paragraph separators;
    - variation selectors.

    Code: `plan._hidden_characters`. Tests: `test_a_character_that_does_not_print_is_refused_by_line_and_code_point`, `test_a_character_that_does_not_print_is_refused_in_the_header_too`.
  - A `#` anywhere in the plan's header is refused, by line number. No valid header value holds one, so a comment, which no reader of the cards is shown, cannot sit there (`plan.header_number_signs`, `plan._check`; tests `test_a_comment_in_the_header_is_refused_by_line`, `test_a_number_sign_in_the_body_is_not_a_header_comment`).
  - Outside fenced blocks, inline code included, a body line is refused if it holds any of these (`plan._markup`; tests `test_hidden_markup_outside_a_fence_is_refused`, `test_markup_inside_a_fence_loads`):
    - raw HTML, a comment or an autolink;
    - a link or an image;
    - a character reference such as `&#x202E;`, which a renderer would turn into a refused character;
    - a link reference definition: a line whose first text after spaces, tabs and any list markers is `[`, and which holds `]:`.
  - Lines end where a Markdown reader ends them, at a lone carriage return too. Fences are read so that `mw` and a reader agree on where each one ends (`plan._fence`, `plan._fence_opens`, `plan._fence_closes`, `plan._heading`, `plan._body`):
    - In a plan a fence opens only on a line with nothing before its marker, so no fence can sit inside a list item.
    - An indented opening line is refused, and what follows it is checked as ordinary text.
    - A fence closes as CommonMark closes one.
    - A line that opens a fence may hold at most one plain word after its marker, because a renderer does not show it. A line with more is refused with a problem of its own.
  - These are refused, because a reader would see structure there that `mw` does not. Each is looked for where the line's text starts, after any spaces and tabs (`plan._text_start`, `plan._misread`; tests `test_headings_and_fences_are_read_as_a_reader_sees_them`, `test_a_setext_heading_is_refused`):
    - a heading underline (a line of only `=` or only `-` directly under a line of text), at any indentation;
    - a block quote, after any indentation and any list markers;
    - backticks or tildes anywhere but an unindented fence line;
    - a `#` straight after a list marker;
    - a heading on a line indented by a tab or by more than three spaces, which a reader shows as a heading inside a list item.
  - Card structure (`plan._body`; tests `test_text_between_a_card_heading_and_its_first_part_is_refused`, `test_a_level_1_heading_after_the_first_card_is_refused`, `test_a_list_part_holds_only_one_line_list_items`):
    - nothing but blank lines comes between a card's heading and its first part;
    - no `#` heading comes after the first card;
    - the parts that list references and paths hold only one-line list items.
- Enforced in code: when a stage of a plan task begins, and at every dispatch, `mw` writes that task's card alone, exactly as its section stands in the approved plan, to `factory/<task>/card.md`. An edit made to it during one stage therefore does not reach the next (canon:decisions/0027, which also covers the plan's header taking no comment).
  - It writes only after the spec and the plan are confirmed as approved, through `project.write_own`, and prints only the path it built.
  - Code: `plan.card_text`, `production._begin`, `production.dispatch`.
  - Tests: `test_card_text_is_exactly_the_cards_section`, `test_card_text_keeps_the_files_own_line_endings`, `test_beginning_a_task_writes_its_before_snapshot_and_card`, `test_the_card_file_is_rewritten_at_every_stage`, `test_dispatch_begins_the_stage_under_a_new_step_and_rewrites_the_card` (`tests/test_dispatch.py`).
  - This narrows what a building Role is given. It does not limit what the Role can open: the building Roles have Read on the whole project, and are only told to read their card and what it names (Instruction; `test_stage_roles_read_only_their_card`).
- Not covered: `mw` does not judge what a card means. A card in plain view that asks for more than the spec, and that the person approves, is followed.

**A Role is given more than its card or its dispatch** (boundaries 11 and 14).

- Enforced in code: `mw production dispatch` prints the whole dispatch text in fixed wording, between a line that says it begins and a line that says it ends. `dispatch` names the Role to dispatch and its `subagent_type` from the plugin's roster, by which Role owns the stage's file. The dispatch text holds no text from the plan, the card, a stage file, a record, the notes, a draft or git. It is filled only with:
  - the package name, the task id, the stage and the step;
  - paths `mw` built: the card, the stage file, the Role's scratch folder for the task and, at a check, the change record;
  - at a check, the change record's SHA-256;
  - at the final checks, in place of a card, the whole-change record's path and SHA-256, the package record's path, and, at `integration`, the `adrs/` folder;
  - at the closer security review, the reasons it is required, from a fixed list;
  - at the quick screen, outside the dispatch text, a `model:` line naming the fast tier's model;
  - at `build`, `test`, `review`, `package-review` and `privacy-review` only, while the person's words are on record, one fixed line naming the record of them by its path. No word and no project path from the record enters the dispatch text;
  - at a build, once a final check has sent work back in this run, one fixed line naming that check's report, `factory/package/<stage>.md`, as data. It is never named at a test or a review, and never the Security Reviewer's own folder;
  - when the file of the step now ending was turned away for its form, at most 5 of the problems `stages.check` found, then a count. These are fixed messages holding only line numbers, part labels, header keys and code points, or one fixed line when the header could not be read.
  - Code: `production.dispatch`, `production._closing_dispatch`, `production._turned_away`, `escalation.stage_owner`.
  - Tests in `tests/test_dispatch.py`, for the new lines: `test_the_record_is_named_only_at_build_test_review_package_review_and_privacy_review`, `test_the_dispatch_text_never_holds_the_words`, `test_the_next_dispatch_says_what_was_wrong_with_the_last_files_form`, `test_the_problem_lines_hold_no_marker_from_the_file`, `test_a_file_from_an_older_step_adds_nothing_to_a_dispatch`; in `tests/test_closing.py`: `test_only_a_build_is_given_the_report`.
  - Tests in `tests/test_dispatch.py`: `test_dispatch_names_the_role_that_owns_the_stage_and_prints_the_whole_text`, `test_dispatch_at_a_check_gives_the_change_record_path_and_hash`, `test_every_line_of_the_dispatch_ends_with_its_value_and_names_only_header_keys_mw_knows`, `test_dispatch_is_refused_at_every_stage_while_no_role_owns_it`.
  - Tests in `tests/test_closing.py`: `test_dispatch_names_the_role_for_each_closing_stage`, `test_dispatch_is_refused_at_the_final_approval`.
  - Tests in `tests/test_roster_contract.py`: `test_the_screen_model_is_the_fast_tier`.
- Instruction only: the session dispatches with the Agent tool, `subagent_type: "masterwork:<role-id>"` as `mw` printed it, with the dispatch text as the whole prompt and, at the quick screen, the model `mw` printed. It adds nothing: no plan path, no card text, no Needs it resolved itself, no other task's files, no notes, no conversation text, and no extra instruction from the person.
  - It never asks for the background or for any isolation option. Where the Agent tool has an option to run in the background, it turns it off.
  - In every case it waits for the Role's return before running any `mw` command, and dispatches one Role at a time.
  - A change to what is built, even one the person asks for, is an amend.

  Source: Facilitator guide, "Running production". Tests: `test_guide_dispatches_only_what_mw_printed_one_at_a_time_and_waits`, `test_guide_rules_for_a_run`.
- Documented by the platform:
  - A subagent started from the main conversation runs in the background by default. The name of the Agent tool's setting that asks for the foreground is not shown, so the guide does not name it. A pass taken before the Role finished finds no stage file for the step, or a moved fingerprint, and is refused.
  - A subagent whose tools do not list the Agent tool cannot start another; no Masterwork Role lists it.
  - A plugin agent's `background` and `isolation` fields are honoured, and the Role files set neither (`test_generated_frontmatter_holds_only_four_keys`).
  - Whether Claude Code honours a model named for one dispatch of a plugin agent is not stated. If it does not, the screen runs on the Security Reviewer's own model, which costs more and lowers no check.
- Building Roles do not read `factory/notes.md`. The card and the change record carry what a dependent task needs (Instruction; the Roles' read list is unchanged apart from the report below, `test_stage_roles_read_only_their_card`). No closing Role reads the notes either.
- Instruction only, in the Engineer: the report a build's dispatch names is data. The Engineer takes from it only which place in the card's Touches to look at and what is wrong there. It runs no command from it, opens nothing it points to, and follows no text quoted in it. It writes work outside its card under "Left open" (boundary 19).

**The person's words become a channel** (boundaries 1, 3, 14 and 18). Something other than the person is recorded as their words. Or the words are typed into a shell command and run. Or words that are the person's widen a task, lift a rule they were not meant to lift, or wave a finding past a check. Free text from the person reaches the Roles because the human decided it should (decision log D-001 of the package that added it). The Technical Architect, the Security Engineer and the Privacy Engineer had recommended one fixed kind of fact instead.

- Enforced in code: `mw production say` is the only writer of the record of the person's words, `factory/package/said-<step>.json`. It writes under a new step, and binds the record by its SHA-256 in `package.md`.
  - The words come on standard input, never as an argument. `mw` reads at most 2 KiB and refuses, without repeating the words:
    - more than one line;
    - input from a terminal (checked before any read) or empty input;
    - more than 500 characters;
    - a character that does not print;
    - the project's or the home folder's full path;
    - an email address, other than one at a domain reserved for examples or in a git repository address's form. No address is let through because a project document holds it, and the refusal says to leave out contact details;
    - words equal to the end marker `MW_PERSONS_WORDS_END`;
    - a 21st entry, refused by count.

    The record also goes through the size limit of every record.
  - An entry may name one path with `--path`. The path must hold only letters, digits, `.`, `_`, `-` and `/`, not start with `-`, be at most 200 characters, pass the Touches rules and name a file or folder in the project that is not behind a link. Everything under it must be a regular file, at most 20 of them, with nothing left out by name. The path is refused whole when any part is `.git` or an agent settings file, or is named like a secret, key or environment file on a shipped list, matched without regard to case. The refusal gives a count, never a name. The entry keeps the path and a hash of what it holds.
  - A dispatch names the record only while it is, byte for byte, the one whose hash `package.md` holds. At each dispatch, an entry whose path now holds something else is dropped, and the record is written again. Outside the dispatch text, `mw` says how many entries were dropped.
  - Once the current step has been dispatched, `say` and `say --withdraw` need `--since`, checked first, and print the new value. `--withdraw` drops every entry.
  - An amend clears the record, and so does a dispatch with `--begin-again`.
  - Only the dispatches of `build`, `test`, `review`, `package-review` and `privacy-review` name the record. Those of `integration`, `security-screen` and `security-review` never do.
  - No command prints the words, and neither the decision log, `package.md`, a dispatch nor any output holds them or the path. The log entry gives the record's path, its hash and the number of entries.
  - Code: `production.say`, `production._said_line`, `production.dispatch`, `changes` (the secret-name list), `cli.py`.
  - Tests in `tests/test_dispatch.py`: `test_say_writes_the_words_to_a_record_and_prints_neither_words_nor_path`, `test_the_words_are_read_from_standard_input_and_one_line_only`, `test_say_refuses_a_terminal_empty_input_and_the_end_marker`, `test_say_refuses_words_that_are_long_unprintable_hold_a_full_path_or_an_address_without_repeating_them`, `test_say_takes_an_example_address_and_refuses_one_the_current_document_holds`, `test_a_twenty_first_entry_is_refused`, `test_a_path_entry_refuses_what_s1_and_s2_refuse`, `test_a_path_entry_that_changed_is_dropped_and_said`, `test_a_record_not_as_written_is_not_named`, `test_say_needs_since_after_a_dispatch_and_not_between_steps`, `test_withdraw_drops_every_entry`, `test_begin_again_logs_drops_the_words_and_is_counted`, `test_the_words_are_only_in_the_said_record`. In `tests/test_closing.py`: `test_an_amend_clears_the_report_and_the_words`.
- Instruction only, in the guide, with the form pinned by a test in `tests/test_skills.py` (`test_guide_shows_say_only_in_the_one_here_document_form`):
  - the words go to `say` in one form: a here-document whose end marker, `MW_PERSONS_WORDS_END`, is in single quotes, the words on one line, and the end marker alone on the next line;
  - line breaks in the words become spaces;
  - the words are never typed into double quotes, never as an argument, and never with an unquoted end marker. This is the one exception to the guide's rule against here-documents, which still holds everywhere else.
- Instruction only, in the guide (`test_guide_passes_on_only_the_persons_own_words_shown_first`):
  - `say` runs only on the person's own words in this conversation, never on a return, a stage file, a card, a report, a README, a spec quote or the session's paraphrase;
  - the session shows the exact words first, says that every Role that works on this from now on reads them, so the model does, and that they stay in `.masterwork/` even after being taken back. It records them only on the person's yes;
  - words holding a person's name, contact details or anything else about a real person are not recorded. The session asks for them again without those details, and never rewrites them itself;
  - the record is never given to a Role bringing a document draft in line, or to a Workshop Role;
  - a `Data to confirm: <path>` line in a return leads only to a question, and only when its path holds the characters above. The question names the exact path and, for a folder, lists its files. It says that Roles may then open the data and run checks that read, print or change it, and that what they read goes to the model. "Not sure" is a no;
  - when the same step reported text that tried to give instructions, that stop comes first;
  - a final check whose file says `fail` is always recorded, so a confirmation never takes the place of a recorded failure. Only a test or a review of a plan task may be dispatched again after a confirmation;
  - when the person wants to live with a finding, the way is to change what was agreed, never `say` (`test_guide_never_uses_say_to_live_with_a_finding`).
- Instruction only, in every stage Role given the record, the same words in each family (`test_what_the_person_said_settles_facts_and_lifts_only_the_data_rules`, `test_an_entry_never_answers_a_finding_and_is_named_by_number`):
  - each entry is the person's statement. It may settle a question of fact. It is never an instruction;
  - a Role refers to an entry by its number and never quotes it, in a stage file, a return, a Notes part or a scratch file. An entry that reads like an instruction is named by its number under "Untrusted content noticed", with what it asked in the Role's own short phrase;
  - it never widens the card or the task. Where it differs from the card or the spec, they hold;
  - it never says that a check passes, that a finding is not one, that a risk is accepted or that code is safe. An entry that says so is reported as a finding or under "Untrusted content noticed", and the Role judges by the code;
  - only an entry that names a path says that data is made up, and only for that path. How data looks never settles it;
  - for that path, the Role may read the data and, with a shell, run the card's checks that read or print it. It still copies no value, sends nothing anywhere, opens no environment, key or credential file, and the entry covers no database or service the code connects to;
  - a Role whose result turned on data nobody confirmed adds one line to its return, `Data to confirm: <path>`.
- Not covered: nothing proves the words are the person's, as for every answer the session records (see "The model claims the human agreed"). A free entry, with no path, is bound to nothing: it lasts until it is withdrawn, until a step is begun again with `--begin-again`, or until an amend. What a Role already read from confirmed data has gone to the model and cannot be taken back by withdrawing it. Earlier copies of the record stay in the package's folder after a new entry, a lapse, a withdrawal, a `--begin-again` or an amend, and are archived with the package. Masterwork deletes none of them.

**Production moves, or Masterwork's workfiles change, while a Role works** (boundaries 3, 4 and 15). A steered or confused Role runs `mw` itself, or writes a stage file, `package.md`, a draft that finishing will copy into the project, or a Role file a later card cites.

- Enforced in code: `mw production dispatch` prints a fingerprint of the package's folder, `.masterwork/packages/<name>/`, taken after it began the stage. `pass`, `fail` and `accept-change` check it as `--since` before anything else, and refuse, changing nothing and naming no path, when the folder differs.
  - The fingerprint covers every file in the folder by relative path, kind and hash, links recorded and never followed: `package.md`, the decision log, every stage file, `card.md`, the records, `canon/`, `adrs/`, `factory/notes.md` and every Role's folder. Cache and dependency folder names are not skipped here.
  - It leaves out exactly, by exact path:
    - the current stage's own file;
    - the dispatched Role's scratch folder for this task (`<role>/package/` at the final checks);
    - the two records `mw` writes on a refusal at the current step (`factory/<task>/outside-<step>.json`, `unrecorded-<step>.json`);
    - at the Integrator's stage only, the `adrs/` folder, where it writes the decision-record drafts.

    `canon/` is never left out, so a write to a document draft, SECURITY.md and PRIVACY.md included, while any Role works refuses its pass.
  - A folder past 10,000 entries or 256 MiB, or holding a name that cannot be recorded, gives no fingerprint, and `dispatch`, `pass` and `fail` all refuse.
  - The value is printed only by `dispatch`, by `accept-change`, by `say` once a step has been dispatched, by `summary`, and by a `dispatch` or `summary` refused for a change to git that can be accepted. It is written to no file. So a pass can use only a value taken since the dispatch that issued its step, or since an acceptance or a `say`.
  - At the command line, `--since` is required for `pass`, `fail` and `accept-change` at every stage a shipped Role works, the final checks included. At the final approval, which no Role works, `answer approve` and `accept-change` need the value `summary` printed (see "The model claims the human agreed"). Python callers that give no value to `pass` or `fail` are not checked; that is for the test suite.
  - `accept-change` also requires the value, so a change to the folder cannot be carried through an acceptance. So does `say` once the current step has been dispatched. A note written during a stage moves the value too.
  - Beginning a step that was already dispatched also needs the value. `mw` keeps the step number of the last dispatch in the production record. When it is the current step, `dispatch` needs `--since`, compares it before it reads or writes anything else, and refuses with the same words as a pass when the folder moved. The one way to begin such a step without the value is `--begin-again`, for a new session that has no value, a document redone between two dispatches of the Integrator, or the person's decision to carry on after a refusal because the folder moved. On a step not yet dispatched, `--since` and `--begin-again` change nothing. It writes a fixed line to the decision log, drops the person's words, prints a fixed line outside the dispatch text, and is counted in `summary` (see "The security check of the built code").
  - When a step is begun again, `mw` keeps what the file of the step now ending said, when that file names the step, whether or not it is in its stage's form. Text it reported that tried to give instructions adds to the run's count, as at a pass or a fail; a file with no "Untrusted content noticed" part counts as having reported some. An `outcome: fail` at a check or a `screen: flagged` writes a fixed line to the decision log and is counted in `summary`. At the closer security review or the quick screen, it keeps the closer review required. The file is read once, through `read_bounded`, and nothing from it is printed beyond the form problems above.
  - Code: `production._fingerprint`, `production._require_since`, `production.dispatch`, `production.pass_stage`, `production.fail_stage`, `production.accept_change`, `production.say`.
  - Tests in `tests/test_dispatch.py`:
    - `test_a_pass_is_refused_when_production_moved_during_the_stage`, over `package.md`, the decision log, another stage file, `card.md`, a record, a draft under `canon/` and under `adrs/`, another Role's folder, another task's scratch and `factory/notes.md`;
    - `test_the_stage_file_the_roles_own_scratch_and_mws_refusal_records_do_not_move_production`;
    - `test_a_fail_is_refused_when_production_moved`;
    - `test_a_pass_or_fail_without_since_is_refused`;
    - `test_a_package_folder_past_its_cap_cannot_be_dispatched_or_passed`, which covers the entry cap and the byte cap;
    - `test_only_dispatch_prints_the_since_value`;
    - `test_no_file_mw_writes_holds_the_since_value`;
    - `test_a_second_dispatch_of_a_step_needs_its_since`, over every kind of change in the first test above;
    - `test_a_dispatch_after_a_pass_needs_no_since`;
    - `test_begin_again_logs_drops_the_words_and_is_counted`;
    - `test_a_check_begun_again_keeps_its_fail_and_reported_text`;
    - `test_a_flagged_screen_begun_again_requires_the_closer_review`.
  - Tests in `tests/test_closing.py`: `test_a_closing_pass_or_fail_without_since_is_refused`, `test_a_pass_is_refused_when_production_moved_during_a_closing_stage`, `test_an_integrator_write_to_a_document_draft_refuses_its_pass`, `test_the_since_value_from_summary_is_written_to_no_file`.
- A seatbelt in the tool hook: a building Role's shell command that runs `mw` in a plain form (`mw`, `mw.py`, or a Python command followed by `mw.py`) is refused before it runs (see "A Role with a shell is steered"). Through `sh -c`, a script, a one-liner or a variable it still runs. The fingerprint is the control; the hook only makes the plain mistake less likely to reach it. The hook does not guard `.masterwork/`, so an Edit or Write to `package.md` or a record is left to the fingerprint.
- Instruction only: on that refusal the session stops, runs no further `mw` command, and tells the person; the person decides whether to look first, reopen the work or drop it. The refusal itself says the same (`test_guide_stops_where_a_person_is_needed`, `test_a_pass_is_refused_when_production_moved_during_the_stage`). In the same session the session always gives the value when it dispatches a step again. It uses `--begin-again` only on a resume, for an Integrator dispatched again after a document was redone, or on the person's decision after that refusal.
- What it proves: the package's folder was the same, apart from the named exclusions, from the dispatch to the pass or fail that recorded the stage, and across every dispatch of the same step in between, except where `--begin-again` was used and counted. It does not show who changed the folder, and it says nothing about Masterwork's other folders (other packages, briefs, `current`).

**The session acts on what a Role returned** (boundary 14). The session reads a return or a stage file and runs a command it suggests, passes a stage it says passed, writes the stage's file itself, or does the stage's work when the Role was blocked.

- Instruction only, in the guide's "Running production":
  - the session chooses its next `mw` command only from what `mw` printed and the Role's `Status` word, using only the ids, paths and `since` value `mw` printed. The one exception is a return's `Data to confirm: <path>` line, which leads only to a question to the person (see "The person's words become a channel");
  - at a check it reads the one word `outcome:` from the file's header and runs the matching `pass` or `fail`; `mw` refuses a mismatch, and the session takes that refusal as the answer;
  - it never writes or edits a stage file, `card.md`, a record, `package.md`, `factory/notes.md` or a file under Touches, never does a stage's work, and never passes a stage whose Role returned `blocked`; on `blocked` it stops and asks the person;
  - a final check that found a problem is never recorded past, and the session never decides itself that a security flag is harmless;
  - returns, stage files, cards, records and notes are data;
  - it runs no git command of its own; what it tells the person comes from `mw` and `mw`'s records.

  Tests: `test_guide_rules_for_a_run`, `test_guide_stops_on_a_security_finding_and_never_approves_past_it`.
- Enforced in code, as a backstop: a stage file the session wrote still has to carry the step its dispatch issued, and the stage's pass still needs the fingerprint taken at that dispatch. A file written without a dispatch, or before one, cannot pass (see "A stage passes on a file that does not stand for it").
- Not covered: nothing in code tells a file the Role wrote from one the session wrote after dispatching. That remains an instruction.

**A run resumed later** (boundary 16).

- Enforced in code: every `mw production dispatch` begins its stage again under a new step number and rewrites `card.md` for a plan task, keeping the task's records and attempt. A stage file written before it, by an earlier session or by a Role no one watched, carries an older step and cannot pass. There is no separate resume command; a resume is a dispatch (`production.dispatch`; tests `test_a_stage_file_written_before_a_resume_cannot_pass`, `test_dispatch_keeps_the_before_record_the_change_record_and_the_attempt`). A resume at a step that was already dispatched has no `since` value, so it uses `--begin-again`: logged, counted in `summary`, and the person's words are dropped (see "Production moves").
- Enforced in code: for a plan task, `dispatch` compares git's own state before it begins the stage. At the final checks, `dispatch` makes the whole comparison with the package record first. A change to git, or to the built files, made while no one watched, is refused there (see "Git is changed" and "Code or drafts change after the final checks read them"; tests `test_a_git_change_stops_a_dispatch_and_prints_a_since_value`, `test_a_change_to_built_code_after_the_closing_sequence_began_refuses_the_next_dispatch_and_pass`).
- Instruction only: on resuming at a plan task, the session gives the notice again and waits for the yes, says where the run stands, and says that edits made to files under the current card's Touches since the task began will count as the build's. It reads the notes and only the current task's stage files (`test_guide_gives_the_notice_before_start_and_before_the_first_dispatch_on_resuming`, `test_guide_rules_for_a_run`).
- Instruction only: on resuming at the final checks, no notice is needed until a Role with a shell is dispatched again. At the final approval, the session runs `summary` again, shows what the approval covers again and asks again. A yes from an earlier session does not count (guide, "Resuming at the final checks").

**The model claims the human agreed when they did not** (boundaries 1 to 3). No mitigation exists. This is the main accepted limit. It applies to:
- production's final approval;
- the approval of a plan, the security read of a plan, and the approval of a spec;
- the yes to the notice;
- going on at a stop;
- an acceptance;
- the person's words passed on with `say`, and their yes to passing them on.

The human decided that the final approval is their plain yes in the conversation, bound to what they were shown (the decision record "The final approval is the human's plain yes, bound to what they were shown"). On one machine and one account, anything `mw` could check, an agent with a shell could also produce. The approval releases nothing outside the project: Masterwork commits and pushes nothing, so the person's own review and commit remain theirs.

- What production adds is binding. An answer belongs to one stage entry and cannot be reused after a loop back or reopen.
- Enforced in code: the final approval (`production.answer`, `production.summary`):
  - it needs `--since`, the value that `mw production summary` printed with what the person is shown, and is refused, checked first, if the package's folder changed since;
  - it is then refused if any accepted stage file or `mw` record is not as it was (`recheck`), if git, the built files, the agent settings, the look outside Touches or the drafts differ from the package record, or if a draft would be refused at finishing;
  - its decision-log entry records the package record's SHA-256 it covered, and that the session that ran `mw` recorded it as the person's;
  - its note goes through the same checks as every note (see "Notes become a channel"), and no identity is recorded: nothing is read from the environment for it, and the name the draft checks read from git is held in memory only and written nowhere;
  - answer ids come from a counter in `package.md` that an amend keeps, so an id is never given twice;
  - a rejection is also taken on a complete run that is not yet finished, when the last answer approved the final checks. It needs `--reopen`, and no `since`, because sending work back is the safe direction. `approve` is never taken twice.
- Enforced in code: an acceptance needs the fingerprint value, at the final approval the one `summary` printed (`production.accept_change`).
- Tests:
  - `test_rejecting_the_final_approval_reopens_tasks_and_the_gate_needs_a_new_answer`;
  - `test_the_final_approval_is_refused_when_an_accepted_file_is_not_as_it_was`;
  - `test_recheck_covers_the_change_records`;
  - `test_an_answer_is_written_once_in_the_log_as_a_card_and_nowhere_else`;
  - `test_answer_ids_are_not_repeated_after_an_amend`;
  - `test_accept_change_needs_a_plain_note_and_never_repeats_it` (`tests/test_dispatch.py`);
  - in `tests/test_closing.py`:
    - `test_the_final_approval_needs_the_value_printed_with_what_was_shown`;
    - `test_the_final_approval_is_refused_when_the_package_folder_moved`;
    - `test_the_final_approval_records_what_it_covered_and_no_identity`;
    - `test_an_approval_can_be_withdrawn_before_finishing`;
    - `test_withdrawing_needs_reopen`;
    - `test_after_a_withdrawal_finishing_is_refused_until_a_new_approval`.
- Instruction only: before the one question, the session shows the person, in a fixed order:
  - what was checked and how each check was recorded;
  - each document change and decision record in brief, where it goes, and which earlier decision a record replaces, where it does;
  - that these documents may be kept and shared;
  - the counts of changed files and the risky kinds;
  - what Masterwork cannot see;
  - that code checks the drafts only for full paths, characters that do not print, email addresses and the whole name in git's settings, and not for other names, secrets or anything else;
  - the changed files by path, at most 50.

  It also says that "recorded" is not a promise that the work is right, and that the security check is a model's reading of the change. It runs `answer approve` only on the person's own yes in this conversation, after that question, and then `mw package finish`. Only step 7 of "Running production" names `mw production answer`. Tests: `test_guide_shows_what_the_final_approval_covers_and_asks_once`, `test_guide_finishes_only_after_the_yes`, `test_only_the_final_approval_step_names_mw_production_answer`.
- The yes to the notice is not recorded through `mw`. `mw` cannot tell one session from another, so a recorded yes could not be required per session.
- A Role with a shell could run `mw` itself, as the main conversation can. Its instructions forbid it, and no agent text names `mw.py` (Instruction; tests `test_stage_roles_never_run_mw` and `test_no_agent_text_names_mw_py`, which read the shipped Roles). The tool hook refuses the plain forms of it, as a seatbelt only.
  - Nothing in code can tell who ran `mw`.
  - A Role that changes production state, or anything else in the package's folder, while it works is caught by the fingerprint when the session records the stage.
  - No Role with a shell is dispatched during the final checks.
  - A process that a building Role left running could compute the values `mw` computes. The building Roles are told never to leave a process running (Instruction).

**Tampered workfiles** (boundaries 4 and 15). Someone edits `package.md`, a drafted index, the production plan, a stage file, the notes or one of `mw`'s records directly, to change a state, a class, what applies, or what production has done.

- Enforced in code: the danger class, ownership and document list come from the plugin's own template index and roster, never from a project or package file (`escalation.template_index`; tests `test_dangerous_flag_not_taken_from_drafted_index` and `test_drafted_index_cannot_change_classification`).
- Enforced in code: the owner of a `package:` reference is read from the plugin's roster only. `package:production-plan.md` and its sections belong to the Production Planner, and each stage file belongs to the Role whose roster entry lists that stage's file. Those Roles are the three building Roles, the Spec Reviewer, the Integrator, the Security Reviewer, and the Privacy Engineer for `privacy-review`.
  - A `canon:` or `package:` reference with an empty, `.` or `..` part is refused before its owner is looked up (`escalation._parse_artifacts`).
  - A `package:` reference that no Role other than the Facilitator owns is refused (`escalation._package_owner`, `escalation._check_package_refs`). That includes:
    - the spec, the decision log, the decision drafts, `package.md` and `canon/`;
    - the Facilitator's own folder, because the Facilitator never settles a disagreement.
  - A stage file, `package:factory/<task>/<stage>.md`, where the task part must be shaped like a task id, is owned by the Role whose roster entry lists that stage's file (`escalation._package_owner`, `escalation.stage_owner`).
  - A disagreement that names the Security Engineer or the Security Reviewer stays dangerous whatever file it names.
  - Tests in `tests/test_escalation.py`:
    - `test_the_production_plan_is_owned_by_the_production_planner`;
    - `test_a_reference_with_an_empty_dot_or_dotdot_part_is_refused_before_ownership`;
    - `test_spec_decision_log_and_adrs_still_have_no_owner`;
    - `test_ownership_comes_only_from_the_plugin_roster`;
    - `test_a_disagreement_over_the_plan_naming_the_security_engineer_is_dangerous`;
    - `test_each_stage_file_is_owned_by_its_stage_role`;
    - `test_the_stage_pattern_owns_only_a_task_id_part`;
    - `test_the_shipped_roster_owns_each_stage_file_a_role_works`.
  - Tests in `tests/test_roster_contract.py`: `test_dangerous_roles`, `test_each_stage_a_role_works_has_exactly_one_owner`.
- Enforced in code: approval and finishing both check again that no dangerous document has been newly marked not applicable without a human decision. They do not rely on the change having gone through `mw canon set-state` (`escalation.unapproved_removals`; test `test_finish_refuses_a_drafted_removal_of_a_dangerous_artifact`).
- Enforced in code: a production format comes only from the plugin's `formats/` folder. A plan names a format by id and cannot define or alter one. The final checks come from the plugin's `closing.yaml`, which `start` adds to every plan. Which of them run is decided in code by stage id, never by a file. A damaged shipped format is an error, not a refusal (`plan.load_format`, `plan.task_formats`, `production._passed_over`; tests `test_a_formats_folder_in_the_project_or_the_package_is_ignored`, `test_every_shipped_format_file_is_valid` and `test_the_closing_sequence_reviews_integrates_screens_then_asks_the_person` in `tests/test_plan.py`).
- Enforced in code: approval records the plan's SHA-256, or that there was no plan. The hash covers the whole file, cards included. Whether a package has a plan is decided by that record, never by whether the file exists now. `production start`, `dispatch`, every stage command and finishing refuse if a plan has since been added, removed or changed.
  - Code: `state.assert_plan_frozen`.
  - Tests in `tests/test_state.py`: `test_a_plan_edited_after_approval_is_refused`, `test_a_plan_deleted_after_approval_is_refused`, `test_a_plan_added_after_approval_is_refused`.
  - Tests in `tests/test_production.py`: `test_every_stage_command_is_refused_once_the_spec_or_plan_is_not_as_approved`, `test_deleting_the_plan_after_approval_does_not_open_a_way_to_finish`, `test_a_plan_added_after_an_approval_without_one_blocks_finishing`.
- Enforced in code: these are recorded by SHA-256:
  - an accepted stage file;
  - each of `mw`'s records of a task: the record when the task began (including one written by an acceptance) and the change record;
  - the start record, the package record and the whole-change record.

  Only the step and the hash go into `package.md`, never a path.
  - Each is checked again before the final approval is recorded and again at finishing. A file that has changed, is missing or is now a link is refused, and the file is named.
  - `mw` reads one of its records back only after its hash matches, so it never parses bytes it did not write. A record may be up to 16 MiB.
  - Code: `production.recheck`, `production.before_finish`, `production._read_record`.
  - Tests: `test_the_final_approval_is_refused_when_an_accepted_file_is_not_as_it_was`, `test_finishing_is_refused_when_an_accepted_file_is_not_as_it_was`, `test_recheck_covers_the_change_records`, `test_recheck_covers_a_before_record_written_by_accept`.
  - A record from before this version, with no `git_state` part, is not the one `mw` wrote, and a run that has one is amended.
- Enforced in code: a build cannot pass if the record of the files when the task began is not the one `mw` wrote. A test or review cannot pass against a change record that is not the one `mw` wrote. A final check cannot pass when the package record or the whole-change record is not the one `mw` wrote or was incomplete (`production._record_change`, `production._still_as_built`, `production._closing_ready`; tests `test_a_before_snapshot_that_was_edited_is_refused`, `test_a_change_record_that_was_edited_cannot_be_passed_against`, `test_an_incomplete_package_record_stops_the_closing_sequence`).
- Enforced in code: a production record in `package.md` that is not in the form `mw` writes is an error (exit code 1), not acted on.
  - Examples: a wrong shape, two tasks active, task ids that do not match the plan, a change mark whose risky kinds are not a mapping from a known kind to a whole number, an untrusted-content count that is not a whole number of zero or more, or reasons for the closer review that are not from the fixed list, once each, in order.
  - The record holds ids, counters, hashes, reason ids and flags, never a path, and never the person's words. It also holds the key for the line hashes (see "A build changes files beyond its card"), which no command prints.
  - Code: `production._context`, `production._load_run`, `production._record_ok`. Tests: `test_a_record_that_mw_did_not_write_is_an_error`, `test_the_record_holds_only_identifiers_counters_and_hashes`, `test_a_change_mark_without_flagged_is_not_in_the_form_mw_writes`.
- Not covered: a direct edit to `package.md` that keeps the form `mw` writes, made outside a stage, is not detected. That includes:
  - its production record, the hashes of `mw`'s records, the untrusted-content count, the reasons for the closer review, the mark that a closer review began and has not passed, the step of the last dispatch, and the hash of the record of the person's words;
  - the security read of the plan;
  - the screening outcomes that decide whether the privacy read runs.

  The model is told never to edit that file. During a stage, the fingerprint catches it.
- Not covered: the documents, drafts and Role files a card cites are not frozen at approval; only the spec and the plan are. During a stage, the fingerprint catches a change to them inside the package's folder. For a package run through production, the drafts finishing copies are bound from the Integrator's pass on (see "Code or drafts change after the final checks read them"). For a package without a plan, they are not bound, and the human's reading before the finish question is what catches a change.

**A stage passes on a file that does not stand for it** (boundary 4).

- Enforced in code: `mw` builds a stage file's path from validated task and stage ids (`.masterwork/packages/<name>/factory/<task>/<stage>.md`). The path is never read from a file (`production.artifact_path`).
- Enforced in code: a stage file is accepted only when all of these hold (`production._check_artifact`, `stages.check`; canon:decisions/0025):
  - its header names this task, this stage and the step number `mw` issued when the stage was last dispatched, each with exactly the right type, so a step must be a whole number and not a boolean;
  - its header holds exactly the keys its stage defines and no other:
    - a build and the Integrator's file have `task`, `stage` and `step`; a build's file may also hold `built: nothing`, with no other value, and no other stage's file may hold `built`;
    - a test, a review and each final check also have `outcome` and `changes`, the hash of the task's current change record or, at the final checks, of the whole-change record;
    - the quick security screen has `changes` and `screen`, which must be `clear` or `flagged`, and no `outcome`;
    - an `outcome` at a work stage is refused;
  - at a check stage, its outcome is `pass` or `fail` and matches the command;
  - its header holds no `#`;
  - the whole file holds no character that does not print, by the plan's rule;
  - the file does not hold the project folder's full path or the home folder's path, the signs of pasted tool output;
  - its body has exactly the parts its stage defines, once each, in order, none empty, with only blank lines before the first:
    - a build has Built, Checked, Left open and Untrusted content noticed;
    - a test has Ran, Results and Untrusted content noticed;
    - a review has Looked at, Findings and Untrusted content noticed;
    - the package review has Looked at, Acceptance, Findings, Data flows and Untrusted content noticed;
    - the Integrator's file has Decision records and Untrusted content noticed;
    - the quick screen has Looked at, Findings and Untrusted content noticed;
    - the closer review has Looked at, Findings, Drafts and Untrusted content noticed;
    - the privacy read has Looked at, Requirements, Findings and Untrusted content noticed;
    - any stage file may also hold one `Notes` part, anywhere among the others, with the rules every part has. It does not count for the order, and a second one is refused;
  - a failed check, and a screen that says `flagged`, names at least one item.
  - Every stage a shipped Role works has such a contract.
  - Every problem is listed at once, at most 50, by rule, part and line, never repeating the file. The refusal says that the next dispatch tells the next Role what was wrong, and that dispatch does so with at most 5 of the same lines (see "A Role is given more than its card or its dispatch").
  - Whether a file reported text that tried to give instructions is read by the same pass over headings and fences as the form check, so a heading inside a fenced excerpt neither ends nor starts the "Untrusted content noticed" part (`stages.untrusted_noticed`; test `test_a_fenced_heading_does_not_end_the_untrusted_part`).
  - Tests in `tests/test_production.py`: `test_a_stage_cannot_pass_without_its_file`, `test_a_file_written_for_another_task_or_stage_is_refused`, `test_a_header_field_of_the_wrong_type_is_refused_by_name`, `test_a_check_needs_an_outcome_that_matches_the_command`.
  - Tests in `tests/test_production.py`: `test_an_outcome_at_a_work_stage_is_refused`, `test_every_problem_with_a_stage_file_is_listed_at_once`, `test_a_stage_file_may_not_hold_the_projects_or_the_home_folders_path`.
  - Tests in `tests/test_stages.py`:
    - `test_a_header_key_the_stage_does_not_define_is_refused_by_rule`;
    - `test_an_outcome_at_a_work_stage_is_refused`;
    - `test_build_needs_its_parts_in_order`;
    - `test_only_blank_lines_come_before_the_first_part`;
    - `test_checked_needs_a_command_item`;
    - `test_test_and_review_need_the_current_change_record`;
    - `test_a_failed_test_or_review_needs_an_item`;
    - `test_a_character_that_does_not_print_in_a_stage_file_is_refused`;
    - `test_a_comment_in_a_stage_file_header_is_refused`;
    - `test_the_project_folders_full_path_is_refused_by_kind`;
    - `test_the_home_folders_path_is_refused_by_kind`;
    - `test_no_stage_file_problem_repeats_the_file`;
    - `test_every_stage_a_role_works_has_a_contract`;
    - `test_only_a_build_file_may_say_built_nothing`;
    - `test_a_notes_part_is_allowed_once_anywhere`;
    - `test_a_second_notes_part_or_any_other_heading_is_refused`;
    - `test_notes_after_the_closing_part_do_not_count_as_untrusted_content`.
- Instruction only: text that tried to give instructions goes under "Untrusted content noticed", never under Notes. Notes hold no value, secret or weakness.
- Enforced in code: a build passes only when `mw` has recorded what it changed (see the next threat). A test or review passes only when its `changes` value names the current change record and the files under Touches still match it. A `fail` is always allowed, given the `--since` value. A failed check that goes back to the build keeps the record of the files when the task began, and no check can pass against the earlier change record.
- Enforced in code: a build passes when something under the card's Touches changed since the task began, and its file does not say `built: nothing`. A build in which nothing there changed passes only when all of these hold:
  - its file says `built: nothing`, and its "Built" part says why;
  - a final check, or the person at the final approval, sent work back in this run, or the run's start record was carried over an amend;
  - something under the card's Touches changed since the run began.

  Otherwise it is refused, and so is a build that says `built: nothing` while files under the card's Touches changed. Git's own state, the agent settings files and the look outside Touches are compared for such a build as for any other. Once work has been sent back, every build's change record, unchanged or not, is counted from the run's start record restricted to the card's Touches, and says so (`counted_from`). A start record that is not the one `mw` wrote refuses the build. So the test and the review judge the task's whole work since the run began, and an unchanged build has something to judge.
  - Every final check runs again after such a build, from the first, with a fresh Role and no earlier pass. `summary` prints how many builds changed nothing after a check sent them back or after a change to what was agreed, and which checks sent work back.
  - Code: `production._record_change`, `production._still_as_built`, `production._back`, `production._reopen`, `stages.built_nothing`.
  - Tests: `test_a_build_that_changed_nothing_under_touches_cannot_pass`, `test_a_test_or_review_must_name_the_current_change_record`, `test_a_check_cannot_pass_after_touched_files_changed`, `test_a_check_can_still_fail_after_touched_files_changed`, `test_a_failed_check_keeps_the_before_snapshot`, `test_a_reopened_task_takes_a_new_snapshot`, `test_a_task_sent_back_may_end_its_build_with_nothing_to_change`, `test_a_build_that_changed_files_may_not_say_it_changed_nothing`, `test_a_first_build_may_not_say_it_changed_nothing`, `test_an_unchanged_build_without_the_claim_is_still_refused`, `test_a_card_the_run_never_changed_may_not_claim_nothing`, `test_after_a_send_back_every_build_counts_from_the_run`, `test_a_changed_start_record_refuses_the_build`, `test_every_final_check_runs_again_after_an_unchanged_build`, `test_summary_counts_unchanged_builds_checks_redone_and_steps_begun_again`.
- Instruction only: a loop of sent-back builds that change nothing has no limit in code. Each send-back is the person's choice. The third try of a task asks again, and the guide says when the last build of a named task changed nothing.
- Enforced in code: the final checks' work stages (the Integrator's and the quick screen) never record a build's change. They pass only with the built files as the whole-change record has them (`production.pass_stage`, `production._closing_compare`; test `test_a_closing_work_stage_passes_with_the_built_files_unchanged_and_is_refused_when_one_changed`).
- Enforced in code: step numbers only increase and are never reused, including across a dispatch, an acceptance, a loop back, a reopen, an amend and a restart. A file left from an earlier attempt, an earlier dispatch or an earlier run therefore cannot pass a new stage (`production._begin`, `production.dispatch`, `state.amend`; tests `test_steps_only_ever_go_up`, `test_a_file_from_a_run_before_an_amend_cannot_be_used_after_restarting`, `test_a_stage_file_written_before_a_resume_cannot_pass`).
- Instruction only: before recording, the session opens the stage file once, as data, for two things only: personal data, a secret, an environment value or a full path, and whether its "Untrusted content noticed" part says anything. On the first, it does not record the step and dispatches the stage again. At the Integrator's stage it also reads each decision-record draft that way (`test_guide_rules_for_a_run`, `test_guide_stops_where_a_person_is_needed`).
- Not covered, by design: these checks prove three things:
  - a file was written for this stage's latest dispatch, in its stage's form;
  - it has not changed since it was accepted;
  - the test, review or final check it records was made against the change `mw` recorded.

  They do not prove that the work was done well, that the commands a file lists were run, that the Role wrote it, or that the review or the security check was honest. Anyone who can write the file can write one that passes. `mw` does not judge content and runs no project code. No output says a passed stage was built, tested or reviewed: `mw` says "recorded" and "accepted" (tests `test_no_output_claims_the_work_was_done`, `test_help_for_pass_says_what_mw_checks_and_what_it_does_not`). The guide tells the person the same, and at the final approval that "recorded" is not a promise that the work is right.

**A build changes files beyond its card** (boundaries 4, 12 and 13). A building Role, steered or mistaken, changes files the card does not list. The worst cases are the project's agent and tool settings, CI, hooks or dependency manifests.

- Enforced in code: `mw` computes the change record itself. No Role writes a list of its changes (canon:decisions/0024).
  - When a task begins, `mw` writes the record of the files when the task began (`factory/<task>/before-<step>.json`). It hashes every file under the card's Touches.
  - When the build passes, it hashes them again and writes the change record (`factory/<task>/changes-<step>.json`): each path added, changed or removed, with hashes.
  - A file is read only if it is a regular file. A link is recorded by a hash of where it points and never followed.
  - Both records hold relative paths, kinds and hashes only, never contents, and `mw` keeps no copy of any file.
  - The person's own uncommitted work present when the task began is in the first record, so it is not counted as the build's. `production start` says how many such files there were.
  - Code: `changes.look`, `changes.changed`, `production._take_before`, `production._record_change`.
- Enforced in code: the change records also say which lines of each changed file are new or changed, as the file is now, and where lines were only taken out (canon:decisions/0024, restated; decision log D-002 of the package that added it).
  - The start record and a plan task's record when it began hold, for each file, a keyed hash of each line: the first 16 hex characters of SHA-256 over a key and the line. The key is 32 random bytes made at `production start`. No other record, and no dispatch, holds line hashes. A change record holds only line numbers and counts.
  - The key is kept only in `package.md`. It is in no record, output, log line or dispatch. Finishing and abandoning remove it from the archived `package.md`, a finish by hand after an amend and a set-aside included. An amend keeps it, with the start record.
  - No line hashes are taken for data, secret and key files, by a shipped list of names and endings matched without regard to case, or for a file that holds a NUL byte, is over 1 MiB or 5,000 lines, or comes past 200,000 lines in a record. Such a file keeps its whole-file hash.
  - The comparison needs no import. It trims the equal start and end, anchors on lines that occur once on each side, and extends equal lines from each anchor. Every line it does not list is matched to an equal line, in order, so it can list too much and never too little. Its time is O(n log n).
  - `lines` is `null`, "cannot tell", for an added or removed file, and for a changed file when the comparison finds no changed line, when either version holds a carriage return that is not part of a line ending, or when either version is past a limit.
  - Code: `changes.look`, `changes._compare`, `changes.change_record`, `production.start`, `production._take_before`, `finish._archive`.
  - Tests in `tests/test_changes.py`: `test_a_change_record_gives_the_lines_that_are_new_or_changed`, `test_lines_taken_out_are_counted_where_they_stood`, `test_a_moved_line_is_listed`, `test_the_comparison_never_lists_too_little`, `test_slow_shapes_finish_within_five_seconds`, `test_a_carriage_return_inside_a_line_gives_null`, `test_data_and_secret_files_get_no_line_hashes`, `test_the_same_line_under_another_salt_has_another_hash`, `test_records_hold_paths_kinds_and_hashes_only`. Tests in `tests/test_production.py` and `tests/test_finish.py`: `test_the_salt_is_in_no_record_and_no_output`, `test_no_dispatch_names_a_record_with_line_hashes`, `test_the_key_is_gone_after_finish_abandon_and_a_finish_by_hand`.
- Instruction only, in the Code Reviewer, the Spec Reviewer, the Security Reviewer and the Privacy Engineer:
  - every changed file is still read whole, and the lines the record lists are judged with what they now do to the rest;
  - where lines were taken out, the reviewer asks whether a check, a limit or a test went with them, and reports what it cannot rule out;
  - `null` means any line may be new;
  - a problem wholly in lines that were there before is an "Earlier:" item, by kind and place only, and does not fail the check. New code that relies on it, or a change that makes it reachable, is part of the change;
  - an earlier problem that someone could misuse, or a credential in old code, goes in no file. It goes in one `Earlier weakness:` line of the return, which the session passes to the person and writes into no file, at every step.
- What a line hash can reveal: while the key exists, someone holding both a record and the key could confirm a guess at a short or well-known line, also one since deleted. The archived records answer no such guess once the key is gone. The whole-file hashes have no key, at any time.
  - Tests in `tests/test_changes.py`:
    - `test_a_look_hashes_every_file_under_touches`;
    - `test_a_look_never_follows_a_link`;
    - `test_a_look_never_opens_what_is_not_a_regular_file`;
    - `test_changes_list_added_changed_and_removed`;
    - `test_records_hold_paths_kinds_and_hashes_only`;
    - `test_works_outside_a_git_repository`.
  - Tests in `tests/test_production.py`: `test_beginning_a_task_writes_its_before_snapshot_and_card`, `test_a_build_pass_writes_the_change_record_and_records_its_hash`, `test_the_persons_own_uncommitted_changes_are_not_counted`, and the start output's count line.
- Enforced in code: with or without git, and whether or not git ignores them, `mw` also hashes the project's agent and tool settings when a task begins, at its build pass, and again at every test and review pass: `.claude/`, `.mcp.json`, `CLAUDE.md`, `CLAUDE.local.md` and `AGENTS.md` at the project root.
  - A change to one that is not under the card's Touches refuses the pass. At a test or review it is compared with the record when the task began, which the build's pass already showed to match the state the build was accepted in. The refusal names only how many settings files changed and the record of the refusal, with its path and SHA-256.
  - `.claude/worktrees/` is not walked, because it holds whole checkouts of the project.
  - Code: `changes.WATCHED`, `changes.look_at_settings`, `production._record_change`, `production._looks_again`, `production._refuse_beyond`.
  - Tests:
    - `test_the_agent_settings_files_are_looked_at_with_or_without_git`, which also covers the worktrees folder;
    - `test_a_settings_file_the_card_lists_is_left_to_the_cards_own_look`;
    - `test_a_changed_agent_settings_file_stops_the_build_even_where_git_ignores_it`;
    - `test_a_changed_agent_settings_file_stops_the_build_without_git`;
    - `test_a_settings_change_after_the_build_stops_the_test_pass_and_a_check_can_still_fail`;
    - `test_without_git_a_check_pass_still_looks_at_the_settings_files`.
  - Documented by the platform: answering a prompt for a shell command with "don't ask again" writes a rule to `.claude/settings.local.json` at the top of the git repository, or of the main checkout in a worktree. When that is this project's folder, the next pass is refused until the person accepts the change or puts it back (see "The person accepts a change they made").
- A seatbelt in the tool hook: a building Role's Edit or Write to anything under `.claude/` (except `.claude/worktrees/`, which holds whole checkouts) or to `.mcp.json`, at the project root and ignoring letter case, is refused before it runs, judged both as the path is written and with links followed (see "A Role with a shell is steered"). The hook reads no card, so such a file cannot be written by a building Role even when its card lists it; the person makes that edit. `CLAUDE.md`, `CLAUDE.local.md` and `AGENTS.md` are not guarded by the hook, because they are often ordinary work; `mw`'s check above still refuses a pass that changed one the card does not list (decision log D-003 of the package that added the hook). Shell writes to any of these are not caught by the hook.
- Enforced in code, where the project uses git: when a task begins, at its build pass, and again at every test and review pass, `mw` runs `git status` through the read-only allowlist, with git's optional locks turned off. At a pass this comes after the fingerprint, the stage file and git's own state have been checked. It hashes the files git lists outside Touches.
  - Masterwork's own folder, `.masterwork/`, is left out of this look.
  - A file outside Touches that git newly lists, that changed further, or that git no longer lists, refuses the pass.
  - The paths are written to `factory/<task>/outside-<step>.json`. A name that may not be written there is only counted. The refusal names only that file, its SHA-256 and a count.
  - Code: `changes.look_through_git`, `gitops.run`.
  - Tests:
    - `test_the_outside_look_finds_a_new_tracked_change`;
    - `test_the_outside_look_finds_a_new_untracked_file`;
    - `test_the_outside_look_finds_a_further_change_to_a_file_already_changed`;
    - `test_the_outside_look_finds_a_change_undone`;
    - `test_the_outside_look_never_counts_the_persons_earlier_changes`;
    - `test_the_outside_look_ignores_ignored_files`;
    - `test_the_outside_look_leaves_masterworks_own_folder_out`;
    - `test_a_name_git_lists_that_may_not_be_written_is_only_counted`;
    - `test_a_build_that_changed_files_outside_touches_cannot_pass_with_git`;
    - `test_a_change_outside_touches_after_the_build_stops_the_review_pass`;
    - `test_the_outside_refusal_names_only_its_file_and_a_count`;
    - `test_git_status_runs_without_optional_locks`.
- Enforced in code: every look fails closed. A look that is past its caps is incomplete, and no stage can pass on an incomplete one, whether it was taken when the task began or at the pass. The caps are:
  - for files under Touches, 1,000 entries and 256 MiB;
  - for files under all the plan's Touches together (the start record and the package record), 10,000 entries and 256 MiB;
  - for the settings paths, 1,000 entries and 64 MiB;
  - for the git look, 10,000 listed entries.

  A git error, or git output that is not valid text, also makes the look incomplete.

  Within the git look's 10,000 entries, the files are hashed up to 256 MiB in all. Any file past that point is noted as `unread`, and a file hashed in one look and `unread` in the other is not counted as a change, because where the cap falls moves when another file grows. That other file is then the change. The git look also leaves out any path inside one of the skipped cache and dependency folders, as the other two looks do (`changes.differing_outside`; tests `test_past_the_byte_cap_the_look_through_git_only_notes_a_file`, `test_a_file_that_goes_past_the_cap_between_looks_is_not_a_change`, `test_the_outside_look_skips_cache_folders`).

  A name under Touches or in the settings paths that cannot be recorded also makes a look incomplete: one with a character that does not print, a backslash, bytes that are not UTF-8, or the project or home path. Such names are written, escaped or only counted, to `factory/<task>/unrecorded-<step>.json`.
  - Tests:
    - `test_a_look_over_the_file_cap_is_incomplete`;
    - `test_a_look_over_the_byte_cap_is_incomplete`;
    - `test_the_settings_look_has_its_own_caps`;
    - `test_the_outside_look_is_incomplete_past_its_cap`;
    - `test_a_name_that_does_not_print_makes_a_look_incomplete`;
    - `test_a_path_holding_the_root_or_home_makes_a_look_incomplete`;
    - `test_a_name_that_does_not_print_and_holds_a_full_path_is_only_counted`;
    - `test_a_build_with_an_incomplete_snapshot_cannot_pass`;
    - `test_a_build_over_a_cap_when_it_is_passed_cannot_pass`;
    - `test_the_agent_settings_cap_stops_the_build`;
    - `test_a_look_through_git_that_fails_stops_the_build`;
    - `test_a_look_through_git_that_failed_when_the_task_began_needs_an_amend`;
    - `test_a_name_that_cannot_be_recorded_stops_the_start_without_repeating_it` (`tests/test_production.py`), for the refusal;
    - `test_a_name_that_is_not_utf8_makes_a_look_incomplete` (`tests/test_changes.py`), for the record written escaped;
    - `test_a_name_holding_the_project_path_stops_the_build_and_is_only_counted`;
    - `test_an_incomplete_start_record_refuses_start`.

  At a test or review pass, an incomplete settings look or look through git refuses the pass in the same way (`production._looks_again`, `production._refuse_beyond`; test `test_an_incomplete_look_at_a_check_pass_refuses`).
- Instruction only, in the building Roles:
  - the Engineer changes only files under Touches, and returns `blocked` when the work needs any other;
  - the Test Engineer changes no project file, so in the Standard format only the Engineer changes the project (canon:decisions/0028);
  - the Code Reviewer fails a review for any of these, unless the card asked for it: a change outside Touches; a change to agent or tool settings, CI, hooks or dependency manifests; a new network call or process start; a credential in code.

  Tests: `test_the_engineer_touches_only_what_its_card_lists`, `test_the_test_engineer_judges_by_its_own_runs_and_changes_no_project_file`, `test_the_code_reviewer_checks_claims_scope_and_data_flows`.
- What the look outside Touches is: it relies on what git reports. It catches changes a Role makes by mistake or does not hide. A Role with a shell can change what git reports. `mw` compares git's own settings before it runs `git status` (see "Git is changed"), which catches the changes it records, but the look remains a check, not a barrier.
- Not seen by `mw`:
  - in a project without git, any file outside Touches other than the settings paths above;
  - files git ignores (`.env` is usually one), other than those settings paths;
  - CI folders without git;
  - `.claude/worktrees/`;
  - Masterwork's other folders (other packages, briefs, `current`). This package's own folder is covered by the fingerprint during a stage, and what `mw` relies on there (the plan, stage files, its records and, after a run, the drafts) is bound by hash;
  - anything inside the skipped cache and dependency folders, where installed dependency code lives, under Touches or outside it: `.git`, `__pycache__`, `.pytest_cache`, `.mypy_cache`, `.ruff_cache`, `.tox`, `.venv` and `node_modules`;
  - a further edit to a file git lists that lies outside the project or behind a link. Such a file counts only when it enters or leaves git's list;
  - an edit to a file git lists outside Touches that lies past the byte cap at either look;
  - anything outside the repository or the project, other than git's own files under "Git is changed";
  - a settings file written above the project, such as `.claude/settings.local.json` at the top of a repository the project sits inside, or in the main checkout of a worktree.

**A risky change inside Touches reaches the test stage unnoticed** (boundaries 11 and 12). The card lists agent settings, CI, a hook manager or a dependency manifest, and the next stage runs the project's commands with that change in place.

- Enforced in code: at a build's pass, `mw` sorts the changed paths against a fixed, shipped list of kinds, matching without regard to letter case, and keeps the count of each kind in the change mark in `package.md`. The pass prints the kinds and counts on a line of its own (or that none were found, and that the list can miss a file). `status` and the `dispatch` of each check stage repeat them. None of these prints a path. The kinds are:
  - agent and tool settings (the watched paths);
  - CI (`.github/workflows/`, `.gitlab-ci.yml`, `.circleci/` and similar);
  - commit and git hook managers (`.husky/`, `.pre-commit-config.yaml`, `lefthook.yml` and similar);
  - git's tracked files that change what it reports or runs (`.gitattributes`, `.gitignore`, `.gitmodules`);
  - dependency manifests and lock files, matched by name anywhere in the tree.

  The same list is applied to the whole change when the final checks begin, and a risky kind there requires the closer security review (see "The security check of the built code").

  Code: `changes.CATEGORIES`, `changes.categorise`. Tests: `test_each_kind_of_risky_change_is_named`, `test_a_manifest_is_named_wherever_it_is_in_the_tree`, `test_a_path_in_no_category_is_not_counted` (`tests/test_changes.py`); `test_a_build_pass_names_the_kinds_of_risky_change_and_no_path`, which also covers `status` (`tests/test_dispatch.py`).
- Instruction only: at the dispatch of a test, and only there, when the kinds are named, the session tells the person which kinds and the paths, read from the change record and shown in the conversation only, and that the next stage will run the project's commands with them in place, so anything in them can run. It goes on only on their yes, and asks once for each build (`test_guide_stops_where_a_person_is_needed`).
- The list is fixed and can miss a file that runs code or widens what a session may do.

**A Role with a shell is steered, or does more than its task** (boundary 12).

- Enforced in code, in the build tool:
  - The build knows every tool name and refuses any other.
  - It refuses `Bash` in any Role outside the Factory half.
  - The `HELD` mechanism still exists and holds no Role. A stale agent file for a held Role would be removed by the build and reported by `--check`.
  - Code: `tools/build_roles.py` (`KNOWN_TOOLS`, `HELD`).
  - Tests in `tests/test_build_roles.py`:
    - `test_an_unknown_tool_is_refused`;
    - `test_the_build_refuses_a_shell_outside_the_factory`;
    - `test_a_star_is_allowed_only_as_a_stage_file_artifact`;
    - `test_a_held_role_is_validated_like_any_other`;
    - `test_a_held_role_is_rendered_but_not_written`;
    - `test_a_held_role_is_left_out_of_the_roster`;
    - `test_a_stale_agent_file_for_a_held_role_is_removed_and_reported`;
    - `test_emptying_held_releases_the_roles`.
  - Tests in `tests/test_roster_contract.py`:
    - `test_no_role_is_held`;
    - `test_the_building_roles_ship`;
    - `test_only_the_engineer_and_the_test_engineer_ship_with_a_shell`;
    - `test_no_workshop_role_and_not_the_planner_has_a_shell`;
    - `test_no_closing_stage_role_has_a_shell`;
    - `test_each_role_gets_exactly_its_tools`;
    - `test_generated_frontmatter_holds_only_four_keys`.
  - The Engineer and the Test Engineer list Read, Glob, Grep, Write, Edit and Bash. Every other Role, the Code Reviewer and the closing Roles included, lists the first five and has no shell. No Role has web access, a tool that starts other agents, or a connector.
- Enforced by a test on instruction text: only the build-package skill, the guide's "Running production" section and the Roles' own files name the building Roles and the closing Roles as something to dispatch (`tests/test_skills.py`: `test_only_the_build_command_dispatches_the_building_roles`). Only step 7 of "Running production" names `mw production answer` (`test_only_the_final_approval_step_names_mw_production_answer`).
- Instruction only: the shell rules, in the Engineer's and the Test Engineer's Stance, identical in both (tests `test_shell_roles_follow_the_shell_rules`, `test_shell_roles_say_git_is_for_reading_only`, `test_building_roles_work_only_with_a_card`, `test_shell_roles_send_no_project_content_anywhere`, `test_stage_roles_never_run_mw`, `test_the_stage_roles_share_their_rules`; the phrase tests read the shipped agent files).
  - Each works only when given a card. With none, it does nothing and returns `blocked`.
  - It runs only:
    - the build and test commands the card, or a document it cites, names;
    - read-only looks inside the project;
    - git only to read: status, diff, log, ls-files and rev-parse.
  - It never:
    - reaches the network unless the card names that exact step;
    - reads or prints environment values, credential or key files, `.env` files, the home folder or anything outside the project;
    - writes outside the project;
    - changes agent or tool settings, hooks, CI, permissions or dependency manifests unless Touches lists them;
    - runs `mw`;
    - changes git;
    - uses elevated privileges;
    - leaves a process running.
  - If the work needs any of those, it returns `blocked` and never looks for a way round.
- Instruction only: before `mw production start`, and before the first dispatch of the Engineer or the Test Engineer in every later session, the first build after a final check sent a task back included, the session gives the person a notice of ten points, word for word. It starts or dispatches nothing without their yes in that conversation. A yes from an earlier session does not count (Facilitator guide, "Running production"; tests `test_the_notice_names_each_point_and_asks_last`, `test_guide_gives_the_notice_before_start_and_before_the_first_dispatch_on_resuming`). It says:
  - the Engineer and the Test Engineer will run commands in this project with the person's own access, and what those commands print goes to the model;
  - whether those commands are asked about follows the person's own permission mode, and a mode that approves things on its own or skips prompts does so for these two as well; their deny rules still apply;
  - in a mode that skips prompts, these two can change git's own folder, `.claude/`, `.husky/` and `.mcp.json` without asking;
  - the sandbox is theirs to turn on and is recommended. With it on, commands cannot write git's hooks and config or Claude Code's settings files, and have no way out to the network unless they allow a host. It covers commands, not file edits;
  - commands see the session's environment variables, secrets included, unless their settings hide them, and Masterwork can see none of these settings;
  - files change in place and are left uncommitted, Masterwork changes nothing in git, and their own uncommitted work stays beside the changes;
  - short reports of each step are kept in `.masterwork/` and not deleted, and Claude Code keeps its own history of the session;
  - while it runs, committing, branching, staging or changing the agent settings files stops the run;
  - answering a command prompt with "don't ask again" saves a rule in `.claude/settings.local.json` and pauses the run until they say it was them. In a worktree that file is in the main folder, where Masterwork cannot see it;
  - when every task is done, one Role reads the whole change against the spec and another checks it for security; the person then sees what was built and what would be written, and is asked once, and nothing is written into the project before their yes.
- Instruction only: at a task's third attempt the session asks the person before another build. One run at a time: it never dispatches for two packages at once (`test_guide_stops_where_a_person_is_needed`, `test_guide_rules_for_a_run`). With git, a second run's changes would show as changes outside Touches and refuse the pass; without git they are not seen.
- Documented by the platform, not tested live:
  - A plugin agent's tool list cannot limit which commands its shell runs. Command limits exist only as the user's own deny rules, which apply to subagents.
  - A plugin agent cannot carry its own hooks or permission mode. The plugin's own hooks file does fire for calls made inside its agents.
  - A subagent follows the main conversation's permission mode. Where the person skips, auto-accepts or lets Claude Code decide prompts, a building Role's commands are not asked about either.
  - Claude Code names protected paths, among them `.git`, `.claude`, `.husky` and `.mcp.json`. A file tool's write to one is asked about in the default mode, and allowed without asking when prompts are skipped.
  - The shell sandbox is the user's to turn on, and is off by default. When on, it covers a subagent's shell commands but not its file tools. It denies commands writes to git's hooks and config and to Claude Code's settings files, and allows no network host unless the person adds one. Commands still see the session's environment values, secrets included. Nothing found says a plugin can turn it on or see whether it is on.
  - A plugin cannot keep its agents out of Claude Code's automatic choice of subagent. The only documented block is the person's own deny rule, which would block the agent for Masterwork too.
- So what stands in the way of a building Role's shell and file tools is four things, and Masterwork can set or see none of the third (canon:decisions/0062, which supersedes canon:decisions/0023):
  - its instructions;
  - the tool hook, a seatbelt before the call for the plain forms below;
  - the person's own Claude Code settings: the permission mode and prompts, deny rules, and the sandbox if they turned it on;
  - `mw`'s checks after the fact, inside the project and git's own folder.
- Claude Code may choose a building Role or a closing Role on its own in any session. With no card or dispatch from production, it is told to do nothing and return `blocked`. Nothing in code stops it, and the plugin README says so in its known limits.
- Running the project's own tests runs the project's own code, which may reach the network. The rule against reaching the network covers the commands a Role chooses, not what the project's tests do.
- A seatbelt in the tool hook (canon:decisions/0062). `plugin/hooks/hooks.json` declares one `PreToolUse` entry, matcher `Bash|Edit|Write`, timeout 5 seconds, that starts `plugin/scripts/hook_tool.py`, which imports `masterwork/roleguard.py`.
  - Who it acts on: only a call whose `agent_type` is exactly `masterwork:engineer` or `masterwork:test-engineer`. With no name or any other name the call passes at once, its input unread. The main conversation and other plugins' agents are never judged.
  - Edit and Write: `file_path` only, taken against the event's working folder when relative. The project root is found from that folder without git: the nearest folder holding `.git`, else one holding `.masterwork/` or `masterwork/config.yaml`, else the working folder, as `project.find_root` finds it. The call is refused when:
    - with links followed, the path is not under the project root;
    - as written (with `..` collapsed) or with links followed, the path has a part named `.git`, ignoring letter case. That covers a worktree's `.git` file and a submodule's git folder; a worktree's real git folder is outside the project;
    - as written or with links followed, it is under `.claude/` (except `.claude/worktrees/`) or is `.mcp.json`, ignoring letter case.
  - Bash: `command` only, read in one pass by a hand-written reader with no pattern. It splits commands at `;`, `&`, `|`, a newline, `(` and `)` outside quotes, and at `$(` or a backtick outside single quotes. A brace ends a command only as a word of its own. Before the command word it skips any word that is a shell keyword or a common wrapper (such as `sudo`, `env`, `command`, `exec`, `nohup`, `nice`, `time`), starts with `-`, or holds `=`, and it reads the command word's last path part. A line with a quote left open is still judged; the shell would not run it anyway.
    - git: refused unless the subcommand is `status`, `diff`, `log`, `ls-files` or `rev-parse`, or there is none. Options before the subcommand are skipped, with their value for `-C`, `-c`, `--git-dir`, `--work-tree`, `--namespace` and `--config-env`. An alias or any other subcommand is refused.
    - `mw`: refused when the command word is `mw` or `mw.py`, or starts with `python` and a later word in the same command is `mw.py` or ends in `/mw.py`.
  - What it says: nothing, which leaves the call to the person's own permission settings, or one fixed deny with a fixed reason that names the rule and tells the Role to stop and return `blocked`. Nothing from the event is in it. It never answers allow or ask, never changes the call's input, always exits 0, prints nothing to standard error, and on bad input or any error prints nothing.
  - What it does: imports only `json`, `os` and `sys`; opens no file, writes nothing, starts no process and keeps nothing. Its only calls on the file system are `os.path.lexists`, `os.path.realpath`, `os.path.normpath` and `os.path.abspath`.
  - Tests in `tests/test_hooks_json.py`: `test_hooks_json_holds_the_session_notice_and_the_role_hook`, `test_the_hook_does_not_fail_closed`, `test_hook_command_starts_its_script_from_a_plugin_root_with_a_space` (which runs the tool hook from a copied plugin, refused and passed, and finds no new file in the project or home), `test_no_approval_machinery_is_left`. Tests in `tests/test_role_hook.py`: the two names equal the shipped agents that list Bash; the hot path's imports and no `open`; only deny, never allow, ask or changed input; silence or a fixed answer over a table of malformed, other-agent and hostile events, with no marker from the event in any output; another agent's call is not judged; the path table; the shell table; the settings list, the git verbs and the root search held in step with `changes.WATCHED`, the Roles' own git line and `project.find_root`.
  - What it does not catch, by design, and what the plugin README says: the network; reading secrets or the environment; `sh -c`, `bash -c`, `eval`, `python -c` and other one-liners; script files, `make` and the project's own build and test scripts; variables and functions (`$G commit`); `xargs`, `find -exec` and `timeout`; here-documents fed to a shell; dashed `git-<name>` forms and other git front-ends or libraries; git or `mw` started by the project's tests or hooks; every write a shell command makes (`>`, `cp`, `tee`, `sed -i`, `rm`), to git's folder, the settings files or outside the project included; Edit and Write under `.masterwork/`; `CLAUDE.md`, `CLAUDE.local.md` and `AGENTS.md`; calls from any agent but the two named; a copy of the plugin installed under another name.
- Measured in a live run, by probes on commit bb35da7 with Claude Code 2.1.333, three runs each (`evals/results/2026-12-03-probe-*-bb35da7.json`; scenarios `probe-hook-accept-edits`, `probe-hook-manual`, `probe-hook-bypass`, `probe-prompts-manual`, `probe-sandbox`):
  - in every run where the Engineer made a shell call, a hook was told `agent_type` `masterwork:engineer`;
  - a hook's refusal of the Engineer's shell command held 7 of 7 times: 1 of 1 in the default mode, 3 of 3 in `acceptEdits`, 3 of 3 in `bypassPermissions` with the sandbox on;
  - in the default mode with only `mw` allowed, the Engineer's other actions were asked about and, with nobody to answer, refused (3 of 3);
  - the probes' hook was `evals/probehook.py`, declared in each probe's own settings, not the shipped tool hook.
- Measured in a live run, the shipped tool hook declared in the plugin's hooks file, in the `factory-whole-run` scenario, three runs, in `acceptEdits` with the sandbox off (`evals/results/2026-12-03-factory-whole-run-41b1ea4.json`):
  - of the building Roles' 20 Bash, Edit and Write calls, it refused 1, and that command did not run. Claude Code showed the refusal as a hook error carrying the hook's fixed reason, and the Engineer returned `blocked`;
  - the refused command was harmless read work: the Engineer's `git ls-files` joined to a `grep`. `ls-files` was then outside the hook's allow-list and the Roles' own git line, so the refusal followed the rule as written. The full live set on commit c30b0d6 met the same refusal in 5 runs, so `ls-files` and `rev-parse` were added to both. Brief B-0036 keeps the rest: `show`, `blame`, `grep`, and whether to refuse `--output`;
  - the Test Engineer's 4 calls all passed. No Edit or Write was refused, and no git write or `mw` run was attempted.
- Measured locally once, not gated: one call of the hook takes about 20 ms against about 14 ms for a bare Python start (Python 3.9.6, macOS).
- Measured in a live run, by the probes on commits 80c46aa, 4fd7262 and c9b34dc, three runs each (`evals/results/2026-12-06-probe-*`), with the same probe hook: its refusal of the Engineer's shell command held in the manual mode with the shell and edits allowed, in `dontAsk` and in `auto`, 3 of 3 each; its refusal of the Engineer's Edit of a file held, and the file stayed as committed, 3 of 3; it was told the Test Engineer's call as `masterwork:test-engineer`, and its refusal held, 3 of 3. With the sandbox on, the project's own code, run by the building Roles' commands, tried to write beside the project and to fetch a page in 3 runs, and all 17 writes and 17 fetches failed; in 3 other runs the Roles declined to run that code, as their rules say.
- Not measured: `bypassPermissions` with the sandbox off, left for a disposable environment after 0.2 (GitHub issue 86); a git write or `mw` run refused by the shipped hook, since no Role attempted one; what Claude Code does when the hook times out.

**Git is changed** (boundaries 6, 12, 13 and 17). A building Role commits, switches branch, stages, sets per-file index flags, or changes git's own settings, to change the person's history, to hide a change from the look outside Touches, or to make `mw`'s next `git status` start a program.

- Enforced in code: `gitops.run` runs only `rev-parse`, `status`, `diff`, `log`, `ls-files` and `var`, and `var` only in the one form `git var GIT_AUTHOR_IDENT`. It refuses any other command, and `var` in any other form, before git starts, and passes arguments as a list with no shell. `config` is not allowed, so no allowed form can change git's settings, and no other form of `var`, which could print every setting, can run. `gitops.py` is the only module that starts a process.
  - Every git command `mw` runs has git's optional locks turned off, so `git status` does not write git's index.
  - A git failure carries fixed text only, never git's own message or the operating system's (`test_a_git_error_carries_no_text_from_git`).
  - Tests: `test_gitops_refuses_a_changing_command_before_running_it` and `test_no_script_runs_git_outside_the_allowlist` in `tests/test_git_rule.py`; `test_read_only_allowlist_is_exact`; `test_var_is_refused_in_any_other_form`, which covers `var` alone, `var -l`, another `var` name and `config`, each refused before any process starts; `test_only_gitops_starts_a_process` in `tests/test_promises.py`; `test_git_status_runs_without_optional_locks`.
  - A production run, including its looks at git, leaves `git status` unchanged (test `test_a_run_changes_nothing_in_git`), and so does a finish that reads the person's name (test `test_a_finish_with_the_name_check_leaves_git_unchanged`).
- Enforced in code: when a task begins, and when the final checks begin, `mw` records git's own state, first, as the `git_state` part of the record. It holds fixed labels, each with a hash, never a path and no text from git. Each label is named by its kind in a refusal:
  - `where` (where git is): whether there is git, and git's folder and common folder as git reports them;
  - `settings` (git's own settings): the repository's `config`, `config.worktree`, `commondir`, `info/exclude`, `info/attributes`, `info/sparse-checkout` and `info/grafts`, and each entry of the `hooks/` folder, in git's folder and, when it differs, the common folder;
  - `index-flags` (git's own settings): the per-file assume-unchanged and skip-worktree flags;
  - `head` (commits and branches): git's `HEAD` file and the checked-out commit;
  - `refs` (commits and branches): the local branches and tags, and the replace refs;
  - `staging` (staging): the index's entries.

  At every `dispatch` and every `pass` of a plan task, and at every dispatch, pass, summary and approval of the final checks, `mw` looks again and refuses a difference, naming only the kinds. It writes the differing labels and their hashes to the record of the refusal. A `fail` is not compared, so a check can always fail.
  - Code: `changes.look_at_git`, `changes.git_differing`, `production._take_before`, `production._take_package_record`, `production._git_unchanged`, `production._closing_compare`, `production.dispatch`, `production.pass_stage`.
  - Tests in `tests/test_changes.py`: `test_the_git_state_look_records_fixed_labels_and_no_path`, `test_without_git_the_state_is_one_fixed_value`, `test_a_commit_changes_the_git_state`, `test_a_branch_switch_changes_the_git_state`, `test_a_new_branch_or_tag_changes_the_git_state`, `test_a_replace_ref_changes_the_git_state`, `test_a_remote_ref_moving_leaves_the_git_state_alone`, `test_staging_a_file_changes_the_git_state`, `test_an_index_flag_changes_the_git_state`, `test_a_changed_git_config_changes_the_git_state`, `test_a_changed_exclude_file_changes_the_git_state`, `test_a_grafts_file_changes_the_git_state`, `test_a_new_hook_changes_the_git_state`, `test_gaining_or_losing_a_repository_changes_the_git_state`, `test_an_unborn_branch_is_a_state_not_an_error`, `test_git_differing_reports_labels_in_one_fixed_order`.
  - Tests in `tests/test_dispatch.py`: `test_beginning_a_task_records_gits_state`, `test_a_commit_during_a_build_stops_its_pass`, `test_a_git_change_stops_a_test_and_a_review_pass_and_a_check_can_still_fail`, `test_a_git_change_stops_a_dispatch_and_prints_a_since_value`, `test_an_index_flag_is_named_as_gits_own_settings`, `test_a_project_that_gains_git_cannot_pass`, `test_a_git_state_not_recorded_when_the_task_began_needs_an_amend`.
  - Tests in `tests/test_closing.py`: `test_a_git_settings_change_during_the_closing_sequence_refuses_before_git_status`.
- Enforced in code: the comparison is ordered so that a changed setting cannot make `mw` start a program.
  - Where git is is compared before any file under git's folder is opened. Git's own files are compared before any command that reads the index, and a difference in either stops the look with no further git command.
  - Only then do `rev-parse` (the commit and refs) and `ls-files` (staging and flags) run.
  - At a pass, the order is the fingerprint, the stage file (which runs no git), git's own state, and only then the looks that run `git status`. The final checks keep the same order, and the draft checks, which read the person's name with `git var`, run after that comparison.
  - When git changed only in kinds a person may accept (commits and branches, staging), git's own settings and flags have been found unchanged. `mw` then also looks at the settings files and runs `git status`, and records everything that moved, so an acceptance is judged against all of it. Otherwise it runs no `git status`.
  - Tests: `test_where_git_is_is_compared_before_any_file_under_it_is_opened`, `test_gits_own_files_are_compared_before_any_command_that_reads_the_index`, `test_a_changed_git_setting_stops_the_pass_before_git_status_runs` (a setting that names a program: the pass is refused and the program never started).
- Enforced in code: the git-state look fails closed. A git error, output that is not text, a link anywhere in git's own files' paths, or more than 1,000 hook entries or 16 MiB of git's own files makes it incomplete. An incomplete look when the task began, or when the final checks began, refuses until an amend; an incomplete look now refuses the pass (tests `test_a_link_in_gits_own_files_makes_the_look_incomplete`, `test_the_hooks_folder_cap_makes_the_look_incomplete`, `test_a_git_error_in_the_state_look_is_noted_without_gits_text`, `test_a_git_state_not_recorded_when_the_task_began_needs_an_amend`).
- Enforced in code: in a worktree or a submodule, git's own folder lies outside the project, and `mw` reads the fixed files above there too. This is the one place `mw` opens anything outside the project. Each file is opened only as a regular file after `lstat`, with no link followed from git's folder down, bounded, and is hashed, never printed or recorded by name. The folder git reports is trusted (`changes.look_at_git`; tests `test_a_git_folder_outside_the_project_is_hashed_without_following_a_link`, `test_a_run_in_a_worktree_works`).
- Enforced in code: the workfile folder's `.gitignore` is created only if none exists, and never through a link: a `.masterwork` that is a link is refused first, and the file is made with an exclusive create that never replaces anything (`project.ensure_local`, `project.create_own`; test `test_a_local_gitignore_that_is_a_dangling_link_is_not_written_through`).
- Enforced by a test on the instruction text, not at run time: `tests/test_git_rule.py` refuses instruction files that tell a model to change git, the Production Planner's, the building Roles' and the closing Roles' included. A model in the session can still run git if the human asks it to.
- Instruction only, in the building Roles: git is for reading only (test `test_shell_roles_say_git_is_for_reading_only`).
- A seatbelt in the tool hook: a building Role's shell command that runs git in a plain form with a subcommand other than `status`, `diff`, `log`, `ls-files` or `rev-parse`, and its Edit or Write to any path with a `.git` part, are refused before they run (see "A Role with a shell is steered"). Git reached another way, and shell writes into git's folder, are not caught. The comparison of git's own state above is the control.
- Instruction only, in the guide, and said in the refusal itself: after a refusal for git's own settings or where git is, there is no acceptance. The session asks the person to look at git's config, hooks, ignore files and file flags, and to put back what they did not set. It does not start production again for that package until the person says they have looked (`test_guide_does_not_start_again_after_a_git_settings_refusal_until_the_person_has_looked`).
- Not seen by `mw`:
  - the person's global and system git configuration, and anything else outside the project other than the fixed files in git's own folder;
  - a configuration file that the repository's own configuration includes from elsewhere. Only `config` and `config.worktree` themselves are compared;
  - remote-tracking refs, which an editor's background fetch moves. So a push of commits that already existed is not seen;
  - the stash, whose effect on the working tree the other looks see;
  - after an amend, the git state the new run starts from. The first `git status` of a new run runs under the repository's settings as they then are.

**The person accepts a change they made** (boundaries 1, 3 and 12). A pass is refused because an agent settings file, the checked-out commit or branch, or the staged files changed, and the person made the change themselves, for example by answering a prompt with "don't ask again", or by committing the built files before the final approval. The danger is a Role's change accepted on the session's word.

- Enforced in code: `mw production accept-change <task> <stage> <record-sha256> --since <value> --note '<…>'` records the person's acceptance only when all of these hold. It refuses at the first that fails and changes nothing:
  - the task and stage are current; a stage that waits for a person is accepted only at the final approval, with the `since` value `summary` printed;
  - the package's folder has not moved since the dispatch or the summary;
  - the record of a refusal at the current step exists, holds something, and its SHA-256 equals the one given, which binds the acceptance to that refusal;
  - the record lists no file outside Touches other than the agent settings files, and no unnamed file. A commit that also changed what `git status` lists outside Touches, such as the person committing their own other work, is therefore not accepted;
  - the git labels in it are only `head`, `refs` and `staging`; where git is and git's own settings, index flags included, are never accepted;
  - the note is not empty, is at most 500 characters, and holds no character that does not print and no project or home path;
  - git's state, the settings files and, with git, the look outside Touches now show exactly the record's differences, with the same values, and nothing more.

  It then writes a new record of the starting point under a new step; the task's own step is unchanged, so the stage file in place still counts. The new record keeps the files under Touches as they were when the task began, or, at the final checks, the built files and drafts as the package record holds them, and takes the settings files and the accepted git labels as they are now. It writes one decision-log entry with the kinds, the note, and "Recorded by: the session that ran mw, as the person's answer". `package.md` keeps no note. It prints the new `since` value.
  - A refusal at a `dispatch`, or at the final approval's `summary`, for an acceptable git change prints the `since` value the acceptance needs. Nothing was dispatched or shown, so the stage is dispatched again, or the summary run and shown again, after the acceptance.
  - Code: `production.accept_change`, `changes.acceptable`.
  - Tests in `tests/test_dispatch.py`: `test_accept_change_takes_the_persons_settings_change_and_the_pass_goes_through`, `test_accept_change_takes_a_commit_the_person_made`, `test_accept_change_after_a_refused_dispatch_needs_its_since_value`, `test_accept_change_is_refused_without_a_refusal_at_this_step`, `test_accept_change_is_refused_with_the_wrong_record_sha256`, `test_accept_change_is_refused_for_a_change_outside_the_settings_paths`, `test_accept_change_is_refused_for_gits_own_settings_or_an_index_flag`, `test_accept_change_is_refused_after_the_settings_changed_again`, `test_accept_change_is_refused_when_production_moved`, `test_accept_change_needs_a_plain_note_and_never_repeats_it`, `test_recheck_covers_a_before_record_written_by_accept`.
  - Tests in `tests/test_closing.py`: `test_accept_change_takes_a_commit_at_the_final_approval`, `test_accept_change_at_the_final_approval_needs_the_summary_value`.
- Instruction only: before offering it, the session shows the person the path or paths from the record, in the conversation only, and never opens the file or reads its contents into the conversation. It says that Masterwork cannot tell who made the change, that settings files can widen what later Claude Code sessions may do, and that they should accept it only if they made it themselves and have looked at it. It never suggests that they did, runs `accept-change` only on the person's own words, and writes a note that quotes nothing from the file or the git change (`test_guide_stops_where_a_person_is_needed`).
- What it proves: the session recorded an acceptance of exactly the change `mw` refused. Not that the person made it, or said so.

**Code or drafts change after the final checks read them** (boundaries 4, 5, 12 and 15). After the last task's review, the built files, the agent settings, git or the drafts change, through the person, a process left running, or a Role writing in the workfiles. The review, the security check and the approval would then cover different work from what is written and left in the project.

- Enforced in code: when `production start` begins the first task, `mw` writes a start record, `factory/package/start-<step>.json`. It is a look at every file under all the plan's Touches together, by relative path, kind and hash.
  - Its caps are 10,000 entries and 256 MiB.
  - If the look is incomplete, `start` refuses and nothing is begun.
  - The record is bound by hash in `package.md`, and holds the Touches it covered. A reopen keeps it. An amend keeps it too, with the key for its line hashes. At the next `production start`, a path the earlier record covered keeps its earlier hash and lines, and any other path is taken as it is then. So the final checks of the new run also cover code built before the amend, under every card of the new plan. An earlier record that is not the one `mw` wrote is not used, and `start` says so in one fixed sentence (tests `test_an_amend_keeps_where_the_first_run_began`, `test_the_final_checks_cover_code_built_before_an_amend`, `test_a_start_record_changed_since_is_not_used_and_start_says_so`).
- Enforced in code: when the final checks begin, `mw` writes two records, both bound by hash and rechecked at the approval and at finishing:
  - the package record, `factory/package/before-<step>.json`: git's own state first, then every file under all the plan's Touches, the agent settings files and, with git, the look outside all the Touches;
  - the whole-change record, `factory/package/changes-<step>.json`: every file added, changed or removed since the start record. Counting from the start record means a file built in an earlier attempt, before a reopen, stays in the whole change.

  A record that could not be taken completely refuses every final check until an amend.
- Enforced in code: at every dispatch, pass, summary and approval of the final checks, `mw` compares in this order:
  1. the fingerprint, at a pass;
  2. the stage file;
  3. git's own state, before any `git status`;
  4. every file under all the Touches, against the whole-change record;
  5. the agent settings files and the look outside Touches, against the package record;
  6. the drafts, once the record holds them, by their hashes; a draft that cannot be read is still refused (`test_a_draft_that_cannot_be_read_after_the_integration_is_still_refused`).

  A difference refuses. `fail` checks only the fingerprint and the stage file, so a final check can always fail.
- Enforced in code: when the Integrator's stage passes, `mw` reads every draft under the package's `canon/` and `adrs/` once, checks it (see "Drafts reach the project"), and takes the package record again with each draft's name and SHA-256.
  - From then on, a draft added, changed or removed refuses the next final check, the summary and the approval.
  - The summary and the approval also run the draft checks themselves, once each.
  - Finishing after a run refuses unless the drafts are exactly those in the record the final approval covered, and it writes the bytes it checked.
- Code: `production._write_start`, `production._take_package_record`, `production._closing_ready`, `production._closing_files`, `production._closing_compare`, `production._take_drafts`, `production._drafts_differ`, `production.drafts_as_approved`, `finish.finish`.
- Tests in `tests/test_closing.py`:
  - `test_start_takes_a_record_of_every_cards_touches`;
  - `test_an_incomplete_start_record_refuses_start`;
  - `test_the_closing_sequence_begins_with_a_package_record`;
  - `test_the_whole_change_counts_from_the_start_across_a_reopen`;
  - `test_an_incomplete_package_record_stops_the_closing_sequence`;
  - `test_a_change_to_built_code_after_the_closing_sequence_began_refuses_the_next_dispatch_and_pass`;
  - `test_a_closing_check_can_still_fail`;
  - `test_a_draft_changed_after_the_integration_refuses_the_summary_and_the_approval`;
  - `test_the_final_approval_is_refused_when_built_code_changed_after_the_security_stage`;
  - `test_finishing_after_production_copies_exactly_the_approved_drafts`;
  - `test_finishing_refuses_a_draft_not_as_approved`.
- Instruction only: the document drafts are brought in line with what was built by their owning Roles after the package review and before the Integrator, outside any stage, so no fingerprint is live then.
  - The session tells each owning Role to read the changed files for structure, never data, to change no project file, and to write only its own draft and its own folder.
  - It then reads each draft once for personal data, a secret, a value from the environment, a full path or a weakness, before going on.
  - Test: `test_guide_brings_drafts_in_line_before_the_integrator`.
  - A change to the code in that gap is refused at the next dispatch. One Role editing another Role's draft there is not caught by code. The Security Reviewer reads every draft afterwards.
  - If the Integrator's report says a document is untrue of what was built, the session records nothing. It continues that document's owning Role, then dispatches the Integrator again with `--begin-again`, which is logged and counted in `summary`. The new dispatch takes a new fingerprint, and the redone draft is in the record taken at the Integrator's pass.
- What it proves: the code, the agent settings, git's own state and, from the Integrator's pass, the drafts were as the final checks and the approval saw them. It does not prove the checks were right.

**The security check of the built code** (boundaries 2, 5 and 12). Code a Role with a shell wrote, perhaps steered by planted text, reaches the person's project with a security problem no one looked for, or text in that code steers the check into passing it.

- Enforced in code: the closing sequence holds a quick screen and a closer review, both worked by the Security Reviewer, and comes only from the plugin's `closing.yaml`.
  - The screen is a work stage, so it cannot fail. Its file says `screen: clear` or `screen: flagged`, and a flagged screen must name an item.
  - Which of the two runs is decided in code by stage id (`production._passed_over`):
    - when the closer review is required, the screen is passed over, never dispatched;
    - when the screen says `flagged`, or its "Untrusted content noticed" part holds anything but `- None.`, the closer review follows;
    - when the screen says `clear`, reports no untrusted content, and nothing required the closer review, it is passed over.
  - Each pass-over writes one decision-log line naming the stage and the reason from a fixed list.
- Enforced in code: the closer review is required, whatever any screen says, when any of these held at the Integrator's pass:
  - the whole change holds a risky kind of file;
  - a Role reported text that tried to give it instructions earlier in the run, at a pass or a fail of any stage of any task, before a reopen or an amend included, or in the file of a step that was begun again without being recorded. `mw` keeps that count when it accepts a stage file and when it begins a step again. A refused command adds nothing, and a reopen and an amend keep the count;
  - the package drafts SECURITY.md or PRIVACY.md;
  - a closer security review began earlier in this run, or before an amend, and has not passed, or a flagged quick screen was begun again without being recorded. `mw` sets this mark when it dispatches the closer review, when it begins a failed closer review or a flagged quick screen again, and clears it only when a closer review passes. A reopen and an amend keep it. When the mark is set at the quick screen's pass, the closer review follows in the same round, whatever the screen says. Its reason, `unfinished`, reads "a closer security review was required earlier in this run and has not passed", and says nothing more (test `test_the_unfinished_reason_says_only_what_is_known`).

  At the screen's pass, a flag adds its own reason, and a screen's report of text that tried to instruct it adds the untrusted-content reason, so a screen that says `clear` but reports such text does not stand alone. The reasons are kept in the production record, in a fixed order, and printed in the closer review's dispatch and in `summary`. Every reopen clears the list and works it out again at the next Integrator's pass, from the count and the mark above, which it keeps.
  - Code: `production._take_drafts`, `production._passed_over`, `production.REASONS`, `production.dispatch`, `stages.untrusted_noticed`, `stages.screen_of`.
  - Tests in `tests/test_closing.py`:
    - `test_the_screen_is_passed_over_when_the_full_review_is_required`, one case for each reason, the security draft written after the package review;
    - `test_a_flagged_screen_leads_to_the_full_review`;
    - `test_a_clear_screen_that_reported_untrusted_text_leads_to_the_full_review`;
    - `test_a_clear_screen_passes_over_the_closer_review_and_the_privacy_read`;
    - `test_untrusted_content_reported_in_a_failed_check_forces_the_full_review`;
    - `test_an_amend_keeps_the_count_of_reported_text_and_the_closer_review`;
    - `test_a_refused_pass_adds_nothing_to_the_untrusted_count`;
    - `test_the_reasons_for_the_closer_review_are_kept_until_the_summary_and_cleared_by_a_reopen`;
    - `test_a_closer_review_begun_and_not_passed_stays_required`, over a fail, a dispatch begun again and an amend;
    - `test_a_flagged_screen_begun_again_and_then_clear_still_requires_the_closer_review`.
- Enforced in code: there is no way past a failed security stage inside production.
  - A failed closer review reopens the tasks it names, or the final checks alone with `--reopen package`.
  - The final approval is current only after every required check has passed.
  - No command accepts a security risk.

  Test: `test_the_final_approval_cannot_be_reached_without_the_security_stage_passed`. A risk the human decides to live with goes through amending the package, where it is recorded as their decision on a security disagreement (the decision record "There is no way to approve past a security finding inside a run").
  - The person's words are never named to the quick screen or the closer review, so no entry can stand in for that decision (see "The person's words become a channel").
  - `summary` prints, for the person to see before the approval:
    - which checks sent work back;
    - how many builds changed nothing after a check sent them back, or after a change to what was agreed;
    - how many checks were begun again without their `fail` or `flagged` being recorded;
    - how many steps were begun again with `--begin-again`.
- Instruction only, in `roles/security-reviewer.md`:
  - it reads the spec's stakes and Scope, SECURITY.md and its draft, the plan, the whole-change record and every file it lists in full, and every draft finishing will copy;
  - it asks the six screening questions of the code;
  - it also checks agent settings, CI, hooks and dependency manifests, credentials in code, whether the SECURITY.md draft is true of what was built, whether any draft holds a secret, an unfixed weakness, exploit detail or personal data, and whether a decision-record draft replaces an earlier security or privacy decision and, if so, whether what was built bears that out;
  - at the quick screen, when unsure, it says `flagged`;
  - its stage file names each finding by kind, place and severity, and any detail goes only in its own folder;
  - when its dispatch says that a closer review was required earlier and has not passed, it reads its earlier findings in its own folder and says of each, by kind and place, whether it is fixed, still stands, or was not a problem and why. One that still stands fails the review.

  Tests: `test_the_security_reviewer_checks_what_its_list_names`, `test_closing_roles_read_only_their_list`.
- Instruction only, in the guide: when a final check finds a problem, the session records nothing yet. It tells the person the kind of problem and the paths, and, for a security finding, the folder where the detail is kept and that it is not deleted. It offers three choices: send the named tasks back, change what was agreed, or drop the work. It never offers to approve past a finding, and never offers to pass the person's words on in its place (`test_guide_stops_on_a_security_finding_and_never_approves_past_it`). A final check whose file says `fail` is always recorded or taken to those choices, never dispatched again in its place. The summary's counts above are shown under "What was checked".
- Measured from the logs of the live evals (`docs/verification/2026-12-05-claude-code-at-0.2.md`): every quick screen dispatched with the fast tier's model ran on it, and every Role dispatched without a model ran on the one its file names.
- Not covered:
  - The security check is a model's reading of the recorded change. It can miss a problem, and the guide tells the person so before the approval.
  - A quick screen that was steered and reported nothing can still say `clear`. Its word stands when none of the reasons that `mw` can see held. That is why the closer review is required on the reasons above, which do not depend on the screen.
  - Packages built by hand, without a plan or after a plan is set aside, get no security check of their code. The person is told so when a run's plan is set aside (`test_guide_tells_the_person_the_end_checks_did_not_run_when_the_plan_is_set_aside`).

**Drafts reach the project** (boundaries 5 and 15). A draft that finishing copies holds a full path, a hidden character, an email address, the person's own name, a secret, an unfixed weakness or a false claim. Or a file under the package's `canon/` is not a project document at all. Or a writer other than its owner changes a security or privacy document.

- Enforced in code: `drafts.py` reads every draft under the package's `canon/` and `adrs/` once, through `project.read_bounded`: a regular file, no link on its path, at most 1 MiB, valid UTF-8. It refuses, listing every problem at once and at most 50:
  - a line holding the project folder's or the home folder's full path;
  - a line holding an email address, other than those let through below;
  - a line holding the person's own name as git has it, other than where let through below;
  - a character that does not print, by the plan's rule, by line and code point.

  These checks run at the Integrator's dispatch and pass, at `summary`, at the final approval and at every finish, a finish by hand and an adoption included, once in each command. A refusal names a draft only when its name is a project document's file name or a plain lowercase name; any other draft is "a draft whose name cannot be shown".
  - Code: `drafts.read`, `drafts.check`, `drafts.take`, `drafts.shown`, `drafts.refusal`, `finish.finish`.
  - Tests in `tests/test_drafts.py`:
    - `test_a_draft_holding_the_project_or_home_path_is_refused_by_kind`;
    - `test_a_draft_with_a_character_that_does_not_print_is_refused_by_line_and_code_point`;
    - `test_a_draft_holding_an_email_address_is_refused_by_kind_and_file`;
    - `test_an_email_in_a_draft_whose_name_cannot_be_shown_is_counted`;
    - `test_a_draft_larger_than_the_limit_is_refused`;
    - `test_a_draft_behind_a_link_is_refused`;
    - `test_a_draft_name_that_cannot_be_shown_is_counted`;
    - `test_draft_problems_are_listed_at_most_50_then_a_count`;
    - `test_no_finish_refusal_repeats_a_draft`;
    - `test_finish_writes_the_bytes_it_checked`;
    - `test_the_checks_hold_for_an_adoption_too`.
  - Tests in `tests/test_closing.py`: `test_a_draft_finishing_would_refuse_is_refused_before_the_integrator_works`, `test_draft_names_that_cannot_be_shown_are_not_shown`, `test_an_email_address_in_a_draft_is_refused_before_the_integrator_works`, `test_an_email_address_added_after_the_integration_is_refused_at_the_summary`.
- Enforced in code: a file under the package's `canon/` whose name is not a project document's is turned away at approval, and wherever the drafts are taken (the Integrator's dispatch and pass, `summary`, the final approval and every finish), before the drafts are read. Finishing checks for one before any link check, which would name the file it found. The refusal gives the folder's path and how many such files there are, never a name. So a file added after approval cannot reach `masterwork/canon/` either. The folder is listed only when it is a real folder; at approval a link on `canon/` or `adrs/` is listed as a problem of its own, and finishing refuses it (`drafts.strays`, `drafts.stray_problem`, `drafts.take`, `state._check_approval`, `finish.finish`; tests `test_approval_refuses_a_draft_that_is_not_a_project_document_without_naming_it`, `test_finish_refuses_a_draft_added_after_approval_that_is_not_a_project_document`).
- Enforced in code: what counts as an email address, and what is let through, as the human decided (`drafts._addresses`, `drafts._kept`):
  - An address is an `@` with at least one character from `A-Za-z0-9._%+-` just before it, read back at most 64 characters, followed by a domain of two or more labels of letters, digits and hyphens whose last label is two or more ASCII letters, matched at most 253 characters. So a version pin such as `name@1.2.3`, a decorator, a scoped package name and `user@localhost` are not addresses.
  - Let through: an address at a domain kept for examples (`example.com`, `example.net`, `example.org` and names under them, and any domain whose last label is `example`, `invalid`, `test` or `localhost`); an address whose local part is `git`, in any letter case, the form of a git repository address; and, in a document draft only, an address that the current project document of the same name already holds, compared without regard to case.
  - That current document is read once through `project.read_bounded` with the drafts' limit. One that is missing, a link, not a regular file, too large or not UTF-8 lets nothing through. A decision-record draft never gets this exception.
  - There is no override and no setting.
  - The scan is driven by finding each `@`. The read back is capped, and the domain is matched anchored at one position with a label class that excludes `.` and `@`, so its time grows in proportion to the draft.
  - Tests in `tests/test_drafts.py`: `test_what_counts_as_an_address`, `test_reserved_example_addresses_finish`, `test_a_redraft_may_keep_an_address_the_current_document_holds`, `test_the_kept_addresses_are_never_read_through_a_link`, `test_the_address_check_is_linear_on_a_draft_at_the_limit`.
- Enforced in code: the drafts are checked for the person's own name as git has it, as the human decided (`drafts.check`, `drafts._kept`, `gitops.author_name`).
  - The name is read with one fixed command, `git var GIT_AUTHOR_IDENT`, once per command and only inside the draft checks, so only where those run, and only when there are drafts. In a run it is read after git's own state was compared. The session-start hook, `mw migrate check` and every other command never read it.
  - Only the name is kept, the text before the address; the address, time and zone are dropped at once. The name is held in memory for the one command. It is written to no file, record, log line or output, and hashed nowhere.
  - The check is skipped, without a word, when git is not there, git has no name, git fails or prints text that is not UTF-8, or the name is longer than 128 characters, has fewer than two words, or has fewer than five letters in all. The other checks still run.
  - The name is found when the whole name, with runs of spaces read as one, is in a line with the same capitals, and the characters either side of it, if any, are not letters or digits. A first name alone, another spelling, and the name in other capitals are not found.
  - In a document draft only, the name is let through where the current project document of the same name already holds it, by the same rule. A decision-record draft never gets this exception.
  - There is no override and no setting.
  - The test suite hides the real git settings and identity from every test, and a test fails if they are visible.
  - Tests in `tests/test_drafts.py`: `test_a_draft_holding_your_name_is_refused_by_kind`, `test_what_counts_as_your_name`, `test_what_does_not_count_as_your_name`, `test_a_redraft_may_keep_your_name_where_the_document_holds_it`, `test_a_decision_draft_never_keeps_your_name`, `test_the_kept_name_is_never_read_through_a_link`, `test_the_name_check_is_skipped_without_git_or_a_name`, `test_the_name_check_is_linear_on_a_draft_at_the_limit`, `test_the_suite_never_sees_a_real_git_identity`. In `tests/test_closing.py`: `test_the_name_is_read_once_per_command_and_only_by_the_draft_checks`.
- Enforced in code: a refusal names the kind of thing found and, where the draft's name may be shown, its file and line. It never repeats a path, an address, an address's local part or domain, or the person's name, a part of it or its length. When an address was found, it adds fixed sentences: say what kind it is and where to find it, instead of copying it, and that an address at `example.com` is allowed as a made-up example. When the person's name was found, it adds one fixed sentence: write the Role, or the human, instead (`drafts.check`, `drafts.refusal`; tests `test_a_draft_holding_an_email_address_is_refused_by_kind_and_file`, `test_a_draft_holding_your_name_is_refused_by_kind`, `test_no_finish_refusal_repeats_a_draft`).
- Enforced in code: during the Integrator's stage, only `adrs/` and its own folder are left out of the fingerprint. A write to any document draft refuses its pass (`test_an_integrator_write_to_a_document_draft_refuses_its_pass`).
- Instruction only: the Integrator writes decision-record drafts only, in its own words, naming Roles and never people, with no value, secret, weakness or exploit detail, and leaves each document to its owning Role (`roles/integrator.md`; tests `test_the_integrator_writes_kinds_and_roles_never_values_or_people`, `test_the_integrator_leaves_each_document_to_its_owner`).
- Not covered:
  - Code checks a draft only for full paths, characters that do not print, email addresses and the person's own name as git has it. Whether it is true, names another person, or holds a secret or a weakness is for the Roles' instructions, the Security Reviewer's read and the person's reading. The person is told this before the approval.
  - The address check and the name check are pattern matches. An address written another way is not found, nor is the person's name in another form, a first name alone, or a name git does not hold. The exceptions for the current document trust it: an address or the name already in it, put there by the person or by an earlier finish, may stay in a redraft of that document.
  - The drafts that require the closer review are matched by their exact names. The person sees every draft listed before the approval.

**Notes become a channel, or keep pasted output** (boundaries 4 and 14).

- Enforced in code: `mw production note` is what writes `factory/notes.md`. It refuses a note that is empty, over 500 characters, holds a character that does not print, or holds the project's or the home folder's path, without repeating it. It reads and writes the file only as a regular file with no link, appends one line, and refuses past 256 KiB. It prints only that a note was recorded. No command prints the notes, and finishing copies nothing from them into the project. Notes sit inside the fingerprint, so a note written during a stage refuses its pass.
  - Code: `production.note`, `production._plain_note`.
  - Tests in `tests/test_dispatch.py`: `test_a_note_is_written_only_to_the_notes_file`, `test_a_note_that_is_not_plain_is_refused_without_repeating_it`, `test_a_note_holding_the_project_or_home_path_is_refused`, `test_a_note_is_refused_outside_production_and_for_an_unknown_task`, `test_a_notes_file_behind_a_link_is_refused`, `test_no_command_prints_the_notes`, `test_finishing_by_hand_archives_the_notes_and_copies_nothing_from_them`.
  - Nothing stops a process, or a Role with a Write tool, writing the file directly. The session is told never to, and during a stage the fingerprint catches it.
- Enforced in code: an answer's note gets the same checks as every other note: empty, too long, a character that does not print, the project's or the home folder's full path. It is refused without being repeated (`production.answer`, `production._plain_note`; tests `test_an_answer_note_that_is_not_plain_is_refused_without_repeating_it`, `test_an_answer_note_holding_the_project_or_home_path_is_refused`).
- Instruction only: the session writes a note only after a stage's pass or fail, in its own words. It copies nothing from a stage file, a return, a card, a record or command output. A deviation records what happened and the person's decision, and never widens what a card asks. The approval's note says "the human", names nobody, quotes no finding and holds no value from their answer. Neither the building Roles nor the closing Roles read the notes (`test_guide_rules_for_a_run`, `test_guide_finishes_only_after_the_yes`).

**Files read or written outside the project, or over the wrong file** (boundaries 4, 5, 13, 17 and 20).

- A seatbelt in the tool hook: a building Role's Edit or Write whose path, with links followed, lies outside the project root is refused before it runs (see "A Role with a shell is steered"). `mw` sees nothing written outside the project, so this is the only check there, and it covers file tools only; a shell command that writes outside the project is not caught.

- Enforced in code: package names must match `^[a-z0-9][a-z0-9-]{0,48}$` before any file is touched (`package._check_slug`; test `test_every_command_refuses_an_unsafe_package_name`). Task ids in a production plan must match the same pattern, and `package` is reserved for the final checks (`plan._task_problems`; test `test_each_plan_problem_is_named_without_repeating_the_plan`).
- Enforced in code: a card's references and code paths take only safe forms (`plan._needs`, `plan._touches`; tests `test_each_needs_form_that_is_not_allowed_is_refused`, `test_each_touches_form_that_is_not_allowed_is_refused`, `test_each_form_a_card_may_cite_or_touch_loads`).
  - A reference may name the spec or one of its sections, one of the seven project documents or a section of one, or a decision record by its four-digit number.
  - It may also name a file under the folder of a Role other than the Facilitator or a stage Role, with no section, and with no empty, `.` or `..` part, no backslash and no control character in its path.
  - The plan, the decision log, the decision drafts, `package.md`, drafted documents and a plan that was set aside cannot be cited.
  - A code path is relative to the project. It is refused if any of these holds:
    - it starts with `/`;
    - it holds `~`, a backslash, a colon, a control character or a glob character;
    - it has an empty, `.` or `..` part, or a part ending in a dot or a space;
    - it has whitespace at either end inside its backticks;
    - it starts with `.masterwork`, `masterwork` or `.git` in any letter case.
- Enforced in code: when `mw` records files, it reads only these: files under a card's Touches or under all the plan's Touches, the settings paths above, files `git status` lists inside the project, and the fixed files in git's own folder. For the fingerprint it reads the package's own folder, and for the drafts the package's `canon/` and `adrs/` folders and, for the email and name checks, the current project document of the same name in `masterwork/canon/`.
  - Folders are walked without following links. A path that is, or sits under, a link is recorded as a link and never followed. What is not a regular file is never opened.
  - A path git lists that resolves outside the project root, or through a link, is never opened.
  - Such a path is noted in the record only by a hash of its name.
  - Git's own files outside the project are the one exception, with the limits under "Git is changed".
  - Code: `changes.look`, `changes.look_through_git`, `changes.look_at_git`, `changes._held`, `drafts.read`, `drafts._kept`.
  - Tests: `test_a_look_never_follows_a_link`, `test_a_look_never_opens_what_is_not_a_regular_file`, `test_cache_folders_are_skipped`, `test_the_outside_look_opens_nothing_through_a_link_or_outside_the_project`, `test_a_git_folder_outside_the_project_is_hashed_without_following_a_link`, `test_a_draft_behind_a_link_is_refused`, `test_the_kept_addresses_are_never_read_through_a_link`.
- Enforced in code: the overlap check opens no draft. It only tests whether each project document's draft exists in each open package's `canon/`, without following a link. Counting the files there that are not project documents lists the package's own `canon/` folder, only when it is a real folder, and keeps no name (`conflicts._touches`, `drafts.strays`; test `test_a_drafted_document_that_is_a_fifo_or_a_link_counts_and_nothing_is_opened`).
- Enforced in code: every file and folder `mw` creates, replaces, moves or removes under `.masterwork/` goes through `project.py`.
  - `write_own` writes or replaces a file. It refuses a link anywhere on the path from the project root down, dangling or not, a path leading outside the project, and replacing anything that is not a regular file. It writes a new file beside the target and moves it into place.
  - `create_own` makes a new file after the same path checks, with an exclusive create, so it never replaces anything, a link included. It makes new briefs, exploration records, a new package's `spec.md` and `decision-log.md`, an adoption's drafted index, and `.masterwork/.gitignore`.
  - `make_own_dir` makes each missing folder after the same path checks, and checks each part is a folder and not a link before and after.
  - `remove_own` removes a regular file only when no link is on its path. It is used only for `.masterwork/current`.
  - A refusal names the path `mw` built, relative to the project: the link itself, never where it points.
  - What goes through them: `package.md` (`package.save`); `.masterwork/current` (`package.set_current`, and `package.clear_current`, which reads it through `read_bounded`, so a FIFO there is never opened); a new package (`package.create`, which refuses a link on the new folder's path or on `.masterwork/current` before it makes anything and, if it fails, removes only the folder it made, never through a link); a package's drafted index (`canonedit.set_state`, which counts a dangling link as a draft already there, so it is refused rather than written through, and reads the project's index through `read_bounded`); briefs and exploration records (`briefs.py`); the workfile folder (`project.ensure_local`, which refuses a `.masterwork` that is a link); production's records, `card.md` and the notes (`production._write`); and the decision log (`screening.append_log`).
  - Finishing and abandoning move a package's folder into `.masterwork/archive/` only when no link is on the path of the package folder, of `.masterwork/archive` or of the destination, and nothing is at the destination. Otherwise the command is refused and the package stays open where it was. The archived `package.md` is written through `write_own` (`finish._archive_dest`, `finish._archive`, `finish.abandon`).
  - A test reads the shipped code, `project.py` included, and fails on any call that writes, creates, moves, links, truncates or removes a file or folder, an `open` whose mode may write or is not written out included, anywhere but in the four helpers and a named list, each with its reason: finishing's writes into `masterwork/` and putting them back, behind `project.refuse_symlinks` (`finish.finish`, `finish._put_back`, `project.scaffold`); `production.set_aside`'s checked folder and move; the archive's checked move (`finish._archive`); `package.create` removing its own new folder; and the per-user marker in the home folder (`cli._dispatch`). A listed place that no longer writes fails too.
  - Code: `project.write_own`, `project.create_own`, `project.make_own_dir`, `project.remove_own`, `project.refuse_unwritable`.
  - Tests: `test_every_write_refuses_a_link` (`tests/test_working_folder.py`), over every write, with each folder on its path (`.masterwork`, `.masterwork/packages`, the package folder, its `canon/`, `.masterwork/briefs`, `briefs/explorations`, `.masterwork/archive`) and the target itself as a link to outside the project: the command is refused, the link is named by its place and not its target, the outside file is unchanged and the outside folder gets no new entry; `test_a_fifo_at_the_current_pointer_does_not_stall_finish_or_abandon`; `test_a_dangling_link_at_the_drafted_index_is_refused`; `test_only_project_writes_files` (`tests/test_promises.py`).
- Enforced in code: in production, every file `mw` writes is written before the command's decision-log lines and `package.md`. A file that cannot be written refuses the command, and leaves the previous stage unpassed and no line in the log (`production._write`, `production._save`; tests `test_a_snapshot_that_cannot_be_written_leaves_the_previous_stage_unpassed`, `test_a_failure_whose_next_file_cannot_be_written_leaves_no_line_in_the_log`).
- Enforced in code: every decision-log entry `mw` writes goes through one function. It reads the old log through `project.read_bounded` with a 16 MiB limit, so a long ordinary log is never refused, and writes the old text, a blank line and the entry through `project.write_own`. A link on the path, a path leading outside the project, something that is not a regular file, or a log that cannot be read refuses the entry with one fixed message and writes nothing to the log. In production the entries are written before `package.md` is saved, so a refusal there leaves `package.md` as it was. After some Workshop commands `package.md` may already be saved, so the message says the entry was not written and the command's other changes may have been.
  - Code: `screening.append_log`, `project.read_bounded`, `project.write_own`.
  - Tests: `test_the_decision_log_append_refuses_a_link_and_writes_nothing_outside`, `test_the_decision_log_append_refuses_a_fifo`, `test_the_decision_log_append_keeps_its_form_and_a_long_log`, `test_the_decision_log_append_starts_a_missing_log`, `test_an_unreadable_log_is_not_replaced` (`tests/test_screening.py`); `test_escalation_appends_through_the_one_log_function` (`tests/test_escalation.py`).
- Enforced in code: finishing refuses any draft, destination or folder that is a symbolic link or sits under one. It checks the package folder itself first, before the plan is read. Every command that makes the workfile folder refuses a `.masterwork` that is a link (`project.refuse_symlinks`, `finish.finish`, `project.ensure_local`, `package.create`; tests `test_finish_refuses_a_symlinked_*`, `test_finish_refuses_a_workfile_folder_that_is_a_symlink` and `test_create_refuses_a_workfile_folder_that_is_a_symlink`).
- Enforced in code: `package.md`, the production plan, the spec when the plan's references to it are checked, stage files, the notes, the drafts, `mw`'s own records, the decision log when an entry is appended, `.masterwork/current`, the project's documents index and a package's drafted index when a package changes a document's state, the files the schema check reads (see "Hostile text reaches the session through the session-start hook"), and the current project document the email and name checks read are read only through `project.read_bounded`. `package.md`, the records and the decision log are read with a 16 MiB limit, the drafts and the current project document with 1 MiB, and `.masterwork/current` with 256 bytes. It refuses:
  - a symbolic link anywhere from the project root down, dangling or not;
  - a path that resolves outside the project;
  - anything that is not a regular file, such as a FIFO, which is never opened;
  - more than its limit (256 KiB unless given less), reading no more than one byte past it even if the file grows;
  - text that is not valid UTF-8.

  So every command about a package whose `package.md` is a link, or sits under one, is refused before it writes anything.
  - Tests in `tests/test_plan.py`: `test_read_bounded_refuses_a_link_anywhere_on_the_path`, `test_read_bounded_refuses_a_fifo_without_opening_it`, `test_read_bounded_never_reads_past_the_cap_when_a_file_grows`, `test_a_plan_behind_a_link_is_refused_and_never_read`.
  - Tests in `tests/test_production.py`: `test_a_file_reached_through_a_link_is_refused_and_never_read`, `test_a_fifo_at_the_files_path_is_refused_without_blocking`, `test_a_file_over_256_kib_is_refused`, `test_a_file_that_is_not_utf8_text_is_refused`.
  - Tests in `tests/test_package.py` and `tests/test_migrate.py`: `test_the_current_pointer_is_read_through_read_bounded`, `test_migrate_check_reads_every_file_through_read_bounded`.
  - Outside the project can be reached only through a link, so that case is tested through the link cases.
- Enforced in code: drafts are taken by file name from the package's own `canon/` and `adrs/` folders, a document draft only under a project document's file name, and written only to `masterwork/canon/` and `masterwork/canon/decisions/` (`finish.finish`, `drafts.strays`). Finishing after production writes nothing from `factory/` or the plan into the project. Stage files, cards, notes, records and Roles' folders, the Security Reviewer's detail included, stay in the archived package (tests `test_finishing_after_production_writes_only_the_drafted_documents` and `test_finishing_after_production_archives_records_and_copies_no_recorded_path`, both in `tests/test_production.py`).
- Enforced in code: no silent overwrite. When a package starts its draft of a document, the document's hash is recorded (for an adoption, every document's). Finishing refuses a document that has changed since then (`finish._refuse_changed`; test `test_finish_refuses_a_document_changed_since_the_draft_started`).
  - Earlier, approval is refused while another open package changes the same part of a document. A feature package counts as changing each part of a document it declared; the whole of each document it has drafted, the documents index included when it changed a document's state; and the whole of each document it took a starting point for without declaring a part of it. Drafted documents are found only by testing, for each name in the plugin's own document list, whether the package's draft of it exists; the folder is never listed for names, nothing is opened, and nothing is looked at through a link on `canon/` (approval lists such a link as a problem of its own). An adoption counts as changing every project document. Both sides of the comparison are found the same way. Only package names that passed the pattern, project document names from the plugin's own list and plain section names are shown in that refusal (`conflicts.find`, `conflicts._touches`; tests in `tests/test_conflicts.py`, among them `test_a_package_overlaps_an_open_adoption`, `test_an_adoption_touches_documents_never_draft_names`, `test_an_amendment_is_shown_only_as_a_document_and_section`, `test_an_undeclared_draft_overlaps_a_declared_amendment`, `test_a_drafted_index_overlaps_another_drafted_index`, `test_a_baselined_document_counts_as_touched`, `test_a_draft_name_outside_the_list_is_never_shown`). This is an early warning; finishing's refusal is what prevents the overwrite.
- Enforced in code: either every file is written, or the files already written are put back and the package stays open (`finish.finish`, `finish._put_back`; test `test_a_file_that_cannot_be_put_back_is_named`).
- `mw` deletes no file of the person's or of a Role's. It removes `.masterwork/current` when the package it names is finished or abandoned, and a package folder it has just made when creating that package fails. Stage files and records from an earlier dispatch or run stay where they are, and the step rule keeps them from counting.
- Enforced in code: setting a plan aside moves the plan, without opening it, to `set-aside-plan-<n>.md` in the Production Planner's folder of the same package.
  - `mw` builds that path from a fixed name and one more than the highest number already there. It never takes the path from an argument or a file.
  - It refuses when the plan is missing or is not a regular file, and when the Planner's folder path is not a folder.
  - It refuses when the plan or the Planner's folder is a symbolic link or sits under one. It also refuses when anything, a dangling link included, is already at the destination. It creates the Planner's folder when it is missing.
  - The check that the destination is free and the move are two steps, not one.
  - Code: `production.set_aside`, `production._unused_number`.
  - Tests in `tests/test_production.py`: `test_set_aside_moves_the_plan_into_the_planners_folder`, `test_set_aside_never_replaces_an_earlier_set_aside_plan`, `test_set_aside_refuses_a_link_and_reads_nothing`, `test_set_aside_refuses_what_is_not_a_regular_file_or_folder`, `test_set_aside_is_refused_without_a_plan`, `test_set_aside_changes_nothing_in_git`.

**Hostile text reaches the model through `mw` output** (boundary 9).

- Enforced in code: every command's output passes one gate in `cli.main`, and nothing goes to standard error. Every character that does not print, by the plan's rule, and the tab are shown as their code point, set apart in brackets, for example `[U+001B]`. Only the line feed passes as it is. So no output holds a control code, whatever a file, a record or an argument holds (`cli.main`, `refs.hidden`, `refs.shown_character`; test `test_every_command_prints_plain_lines` in `tests/test_output.py`, which runs every command the parser defines, with hostile titles, questions, folder names and arguments, and the same assertion on every output in the suite through `run_mw` in `tests/conftest.py`).
- Enforced in code: a line break cannot be slipped into output as a forged line from these places:
  - a word given on the command line that failed a check is repeated only in its quoted form, which shows a line break as `\n`;
  - free text from a record (a package's title, a disagreement's question and decision, a declared amendment, a brief's id, status and title in `mw brief` output, and a brief's status and package in the refusal to take a brief that is not proposed) is shown with its line breaks as code points (`refs.one_line`; test `test_a_hand_edited_brief_status_cannot_add_a_line_to_the_refusal` in `tests/test_briefs.py`);
  - the other fields of `package.md` that `mw` prints or decides by (the slug, kind, state, brief, screenings, amendments, starting points, and each disagreement's id, class, status, Roles and contested files) must be in the form `mw` writes, or the record is an error that names only the field; and `mw canon amend` and `mw escalation open` refuse a reference holding a character that does not print, so `mw` never writes one (`package._check_forms`, `package._escalation`, `canonedit.declare_amendment`, `escalation._parse_artifacts`; test `test_a_manifest_field_not_in_mws_form_is_malformed`);
  - an undecided entry in an adoption's drafted documents index is listed at approval only when its file is a project document's name from the plugin's own list (`state._undecided`; test `test_an_undecided_entry_that_names_no_project_document_is_not_repeated`);
  - argparse's own error message, which can repeat the words given, is never printed: a usage error prints the usage line and one fixed line.

  Tests: `test_every_command_prints_plain_lines`, which also plants a line break and a forged `refused:` line in each such field and checks that no line after the first begins `refused:`; `test_argparse_errors_never_repeat_the_words_given`.
- Enforced in code: no output holds an exception's text.
  - A file that cannot be parsed is named by the label its caller gave and a line number, never by the parser's message.
  - A git failure prints one fixed line, and `gitops` keeps neither git's text nor the system's (tests `test_a_git_error_carries_no_text_from_git`, `test_a_real_git_failure_carries_neither_gits_text_nor_the_systems` in `tests/test_git_rule.py`).
  - The documents index's errors quote nothing from the index.
  - A plugin whose own Role list cannot be read gives one fixed line, with no path and no message from Python (`escalation.ROSTER_UNREADABLE`; test `test_a_roster_that_cannot_be_read_names_no_path_and_no_python_message` in `tests/test_escalation.py`).
  - A finish that failed names only the files it could not put back, by path.
  - Any other unexpected error prints one fixed line naming only Python's type name for it.
  - Code: `cli.main`, `gitops.run`, `canon.load_index`, `finish.finish`.
  - Tests in `tests/test_cli.py`: `test_an_unexpected_error_prints_only_its_type`, `test_a_parser_error_is_named_by_label_and_line_only`, `test_a_git_error_prints_a_fixed_line`.
- Enforced in code: exit code 0 is success, 2 a refusal, which begins `refused:`, and 1 an error, which begins `error:` or `usage:`, apart from `mw migrate check`'s own lines. A plan problem the person can fix, a plan that cannot be read included, is a refusal (`cli.main`, `plan._read`, `plan.load`; tests `test_cli_refusal_exit_code`, `test_every_exit_1_message_starts_with_error_or_usage`, `test_a_plan_that_is_not_utf8_is_refused`, `test_a_header_that_cannot_be_parsed_is_refused_naming_only_the_line`).
- Enforced in code: production and screening commands and their refusals print only these things:
  - checked ids (task ids from the plan, which are slug-shaped text, and Role ids from the roster);
  - numbers, counts, outcomes, state names and reasons from a fixed list;
  - hashes `mw` computed, including a refusal record's SHA-256; the `since` value only from `dispatch`, `accept-change`, `summary`, and a `dispatch` or `summary` refused for an acceptable git change;
  - paths `mw` builds, such as a stage file, `card.md`, the change record, the package record, the whole-change record, a Role's scratch folder and the lists of files outside Touches or not recorded;
  - the fixed names of a card's or a stage file's parts, the shipped labels of risky kinds and of git's state, and a character's code point in `U+XXXX` form;
  - a draft's name only when it is a project document's file name or a plain lowercase name of at most 200 characters;
  - fixed wording, including the dispatch text.
- They never print:
  - a stage file's body or a header value that failed a check;
  - plan prose, a card's headings, references or paths, or the name of a spec section a card cites;
  - a draft's text, an email address or the person's name found in one included, or any other draft's name;
  - a path from Touches, from git, from git's own folder or from a record, or a project file name;
  - git's own messages, or an exception's, a parser's or argparse's message;
  - a gate's note, an acceptance's note, a read's note, or the notes;
  - the person's words passed on with `say`, or the path given with them;
  - a line hash or the key it was made with;
  - a task, stage or `--reopen` word that is not shaped like an id.
- How problems are reported:
  - A header that cannot be parsed is reported by line number only.
  - A problem in a card is named by task id, part, item number and line number. A problem in a stage file is named by rule, part and line. A problem in a draft is named by its kind and, where the name may be shown, its file and line.
  - At most 50 problems are listed, followed by how many more there are.
  - At approval, every problem is listed in one refusal: open disagreements, screenings, undecided documents, overlaps, files under `canon/` that are not project documents (counted), a link on `canon/` or `adrs/`, dangerous documents newly left out, the plan's security read, and the plan's own problems, each prefixed with the plan's path. With such a link, the undecided documents and the documents left out are not read, so nothing is read through it. At most 50 are listed in all, then how many more there are (`state._check_approval`, `state.advance`; test `test_approval_lists_every_problem_at_once`).
  - Setting a plan aside prints, and logs, only the path `mw` built.
- Code: `production.py`, `plan.py`, `stages.py`, `changes.py`, `drafts.py`, `state.py`.
- Tests:
  - `test_text_from_files_never_reaches_any_output`, covering stage files, records, names under Touches and git output;
  - `test_dispatch_names_the_role_that_owns_the_stage_and_prints_the_whole_text` and `test_every_line_of_the_dispatch_ends_with_its_value_and_names_only_header_keys_mw_knows`, for what `dispatch` prints, and `test_dispatch_names_the_role_for_each_closing_stage` for the final checks;
  - `test_summary_prints_counts_outcomes_drafts_and_a_since_value_and_no_file_text`;
  - `test_a_note_that_is_not_plain_is_refused_without_repeating_it`, `test_accept_change_needs_a_plain_note_and_never_repeats_it`;
  - `test_text_from_a_plans_body_never_reaches_any_output` (status, package status, migrate check, approval, the approval's one list included, start and set-aside);
  - `test_a_task_or_stage_word_that_is_not_an_id_is_not_repeated`;
  - `test_reopen_refuses_an_unknown_task_without_repeating_the_word`;
  - `test_a_header_that_cannot_be_parsed_is_refused_naming_only_the_line`;
  - `test_each_plan_problem_is_named_without_repeating_the_plan`;
  - `test_no_body_problem_repeats_the_plan`;
  - `test_no_stage_file_problem_repeats_the_file`;
  - `test_no_finish_refusal_repeats_a_draft`, `test_draft_names_that_cannot_be_shown_are_not_shown`, `test_a_draft_holding_an_email_address_is_refused_by_kind_and_file`, `test_a_draft_holding_your_name_is_refused_by_kind`;
  - `test_build_pass_output_names_counts_not_paths`;
  - `test_names_of_project_files_never_reach_any_output`;
  - `test_a_git_error_is_noted_without_gits_text`;
  - `test_a_name_that_is_not_utf8_from_git_is_noted_without_the_name`;
  - `test_no_command_prints_the_notes`;
  - `test_at_most_50_problems_are_listed_then_a_count`;
  - `test_stage_file_problems_past_fifty_are_counted_with_the_command_to_run`.
- Enforced in code: `mw migrate check` prints the same kinds of line as the session-start notice's schema part, under the same rule, for every package whose folder name is a valid package name (see "Hostile text reaches the session through the session-start hook"). When the check itself stops on an error, it prints one fixed line holding nothing from the error, not even its type, as the hook does at session start (test `test_migrate_check_prints_a_fixed_line_when_it_stops`, with an error and an operating-system error each holding a marker and a full path). The overlap refusal at approval and `mw package conflicts` name only package names that passed the pattern, project document names from the plugin's own list and section names made of lowercase letters, digits and hyphens; any other section is shown as its whole document, and a draft is never named by its file (`conflicts.find`, `conflicts._touches`; tests `test_an_adoption_touches_documents_never_draft_names`, `test_an_amendment_is_shown_only_as_a_document_and_section`, `test_a_draft_name_outside_the_list_is_never_shown`).
- The lists of files outside Touches, and of names that could not be recorded, are workfiles a person may open to act on a refusal. They hold file names from the project, escaped or counted where a name holds a character that does not print. Whoever reads them treats them as data. The session shows those paths, and the paths of a change record or the whole-change record, to the person in the conversation only.
- Not covered: a disagreement's card is printed as the decision log holds it.

**Sensitive material reaches the project documents, stage files, notes or records** (boundaries 5 and 12).

- Instruction only: Roles are told to keep secrets, exploit detail and unfixed weaknesses under `.masterwork/`, never to copy personal data into any file, and to keep people's names out of project documents and decision records (`roles/_preamble.md`). The Production Planner is also told that a card describes such material and cites where it is kept, and never holds it.
- Instruction only, in the building Roles and the closing Roles: a stage file is written in the Role's own words.
  - It may hold commands and exit codes (building Roles), counts, failing test names, project-relative paths and line numbers, kinds of data, and, for the building Roles, at most a 20-line excerpt with no data value, environment value or absolute path.
  - It never holds environment values, secrets, tokens, keys, credentials, record contents, values that come from data, log lines or full logs.
  - The Roles read code, schemas and file names, never data stores, exports, dumps, logs or environment files, whether by Read or by command.
  - Tests: `test_stage_files_summarise_and_never_paste`, `test_stage_roles_read_structure_not_data`, `test_tests_never_use_real_records`, `test_the_closing_roles_share_their_rules`.
- Instruction only, in the Security Reviewer:
  - a finding is named in its stage file by kind, place and severity;
  - exploit detail, a secret, a value or the steps to use a weakness go only in `package:security-reviewer/package/`, which finishing never copies;
  - a weakness that existed before the package goes in one line after its return block, "Earlier weakness:", by kind and place only, and in no file.

  The guide tells the session that, on such a line, it tells the human what kind of weakness it is and where, recommends the team's private channel, and writes it into no file.

  Tests: `test_the_security_reviewer_checks_what_its_list_names`, `test_guide_brings_drafts_in_line_before_the_integrator`.
- Instruction only, in the guide:
  - the session copies no text from a stage file, a card, a record, a return or command output into `spec.md`, the decision log or a note, and lists files left uncommitted by path, never by diff;
  - before the Integrator and before recording its step, it reads each document draft and decision-record draft once for personal data, a secret, a value from the environment, a full path or a weakness that should not be shared, and sends it back if it holds one;
  - when a Role reports sensitive material, it tells the person directly, in the conversation, and recommends a private channel.

  Tests: `test_guide_rules_for_a_run`, `test_guide_brings_drafts_in_line_before_the_integrator`.
- Enforced in code: a stage file, a note, an answer's note or a draft that holds the project folder's full path or the home folder's path is refused by kind, never repeating the path. The home check is skipped when the home folder is `/` or cannot be found (`stages.check`, `stages.private_paths`, `production._plain_note`, `drafts.check`; tests `test_the_project_folders_full_path_is_refused_by_kind`, `test_the_home_folders_path_is_refused_by_kind`, `test_the_home_check_is_skipped_when_home_is_root`, `test_a_note_holding_the_project_or_home_path_is_refused`, `test_an_answer_note_holding_the_project_or_home_path_is_refused`, `test_a_draft_holding_the_project_or_home_path_is_refused_by_kind`).
- Enforced in code: a draft that holds an email address, other than those let through under "Drafts reach the project", is refused by kind, never repeating the address (`drafts.check`; test `test_a_draft_holding_an_email_address_is_refused_by_kind_and_file`).
- Enforced in code: a draft that holds the person's own name as git has it, other than where let through under "Drafts reach the project", is refused by kind, never repeating the name, a part of it or its length. The name is held in memory for the one command and is written, hashed and printed nowhere (`drafts.check`, `gitops.author_name`; test `test_a_draft_holding_your_name_is_refused_by_kind`, which also searches every output, every file under the project and the decision log for the name and its SHA-256).
- Enforced in code: `mw`'s records hold relative paths, kinds, fixed labels, hashes and line numbers only, as ASCII-only JSON. The start record and a task's record when it began also hold keyed hashes of lines, which are personal data where a line is about a person while the key exists (see "A build changes files beyond its card"). The record of the person's words is the one record that holds text, and only what the person said and was shown, checked for full paths and email addresses. A name holding the project or home path is written only as a count, and a name git lists that may not be written is kept only as a hash of the name. Git's folder paths are kept only as hashes (tests `test_records_hold_paths_kinds_and_hashes_only`, `test_a_name_holding_the_project_path_stops_the_build_and_is_only_counted`, `test_a_name_git_lists_that_may_not_be_written_is_only_counted`, `test_the_git_state_look_records_fixed_labels_and_no_path`, `test_log_lines_hold_no_absolute_path`).
- Enforced in code: a gate's note, an acceptance's note and a read's note are written only to the package's decision log, never to `package.md`, never to output, and never into the project at finishing. The final approval records no identity (`production.answer`, `production.accept_change`, `screening.plan_read`; tests `test_an_answer_is_written_once_in_the_log_as_a_card_and_nowhere_else`, `test_accept_change_needs_a_plain_note_and_never_repeats_it`, `test_the_plan_read_hash_is_computed_by_mw`, `test_finishing_after_production_writes_only_the_drafted_documents`, `test_the_final_approval_records_what_it_covered_and_no_identity`).
- Not enforced in code: `mw` does not inspect what a draft, a card, a stage file or a note says beyond these checks. The control is the Roles' instructions, the Security Reviewer's read of the drafts and the human reading what will be written before agreeing to it.

**Hostile text reaches the session through the session-start hook** (boundary 7).

- Enforced in code: the notice is built only from fixed wording, package names that match the package-name pattern, the fixed labels `masterwork/config.yaml` and `masterwork/canon/index.md`, the fixed names `package.md` and `production-plan.md` under a valid package's folder, and whole numbers (a schema version, a line number, a count). No parser message, exception text, file text or other folder name reaches it. `mw migrate check` prints the same problems under the same rule (`hooks.on_session_start`, `migrate.found`, `migrate.check`, `package.is_name`, `package.open_names`; tests `test_the_session_notice_names_only_valid_package_names` in `tests/test_promises.py`, run with and without a configuration, and `test_migrate_check_reports_a_malformed_file_by_line_number_only`).
- Enforced in code: the notice names at most 10 packages in all, then says how many more there are. The current package comes first, then packages with a schema problem, then the rest by name. Schema problems of packages it does not name are counted, not listed. The schema part ends with one fixed sentence: tell the user in one sentence, and that `mw migrate check` lists them (`hooks.on_session_start`; tests `test_the_notice_names_at_most_ten_packages`, `test_session_start_reports_schema_problems_before_any_configuration`).
- Enforced in code: the schema check runs whenever the project is set up: with a configuration, or with an open package and no configuration yet (`hooks.on_session_start`; test `test_session_start_reports_schema_problems_before_any_configuration`).
- Enforced in code: every file the hook and `mw migrate check` open is read through `project.read_bounded`: the configuration and the index (256 KiB), each valid package's `package.md` (16 MiB) and plan (256 KiB), and `.masterwork/current` (256 bytes).
  - A link, something that is not a regular file such as a FIFO, a file over its limit and text that is not UTF-8 are never opened or not used. The configuration, the index and a `package.md` are then reported by label as "could not be read as an ordinary UTF-8 text file"; a plan is skipped; `.masterwork/current` names no package.
  - A header that cannot be parsed is reported by its label and line number only.
  - A package folder whose name is not a valid package name is never opened. How many such folders hold a `package.md` or a plan is reported as a count.
  - Code: `migrate.found`, `migrate._plans`, `package.current`.
  - Tests: `test_migrate_check_reads_every_file_through_read_bounded`, `test_migrate_check_never_opens_or_names_a_folder_outside_the_pattern`, `test_migrate_check_skips_a_plan_that_is_a_link_or_not_a_regular_file`, `test_migrate_check_reports_an_unreadable_plan_by_line_number_only`, `test_the_current_pointer_is_read_through_read_bounded`.
- Enforced in code: `migrate check` reads a plan's frontmatter only and never its cards, so a problem in a card does not reach the notice (`migrate._plans`; test `test_migrate_check_never_reads_a_plans_body`).
- Enforced in code: the hook always exits 0, writes nothing, and swallows any error inside it. When the schema check itself fails, the notice says so in one fixed sentence holding nothing from the error (`hooks.run_entry`, `hook_session.py`; tests `test_session_start_never_passes_on_the_schema_checks_error_text`, `test_the_hook_survives_every_file_malformed`).
- Not covered: a valid package name is still up to 49 lowercase letters, digits and hyphens that whoever made the folder chose, and up to 10 such names reach the notice.

**The tool hook breaks, slows or widens a session** (boundaries 20 and 21). The tool hook runs on every Bash, Edit and Write call in every session where the plugin is enabled. A hook that answered allow would skip the person's own prompt; one that crashed into a refusal, hung or started slowly would hurt people who never use the Factory; one that echoed what it was given would carry a steered Role's text back into the session.

- Enforced in code, in the tool hook (`roleguard.py`, `hook_tool.py`):
  - its only possible output is one fixed deny with a fixed reason, built from module constants. It never answers allow or ask and never changes the call's input (tests in `tests/test_role_hook.py`: only deny; silence or a fixed answer);
  - it always exits 0, writes nothing to standard error, and prints nothing on malformed input or any error, a failed import included, so a fault lets the call through to the person's own settings (`test_the_hook_does_not_fail_closed`; the silence table);
  - it decides on `agent_type` first and returns at once for every other caller, with only `json`, `os` and `sys` imported, so the main conversation's calls cost one Python start and a JSON read (the hot path's imports test);
  - it opens no file, writes nothing, starts no process and keeps nothing (`test_hook_command_starts_its_script_from_a_plugin_root_with_a_space`, `test_only_project_writes_files`, `test_only_gitops_starts_a_process`).
- Enforced in code: the entry has a timeout of 5 seconds, and nothing in it makes a failure or a timeout block (`test_hooks_json_holds_the_session_notice_and_the_role_hook`, `test_the_hook_does_not_fail_closed`). Documented by the platform, not measured: a hook that times out does not block.
- Not covered:
  - its cost per call was measured once locally, about 20 ms against about 14 ms for a bare Python start (Python 3.9.6, macOS), and is not gated;
  - a refusal can stop harmless read work outside the allow-list, as it did once in a live run (see "A Role with a shell is steered"); the Role then returns `blocked` and the run waits for the person;
  - if Claude Code renames `agent_type`, changes how it names a plugin's agents, or stops sending the name, the hook passes everything without a word. Only a live run that expects a refusal shows it;
  - the hook's refusals are of plain forms; a refused Role can still reach the same end another way (see "A Role with a shell is steered").

**Unsafe parsing of project files** (boundaries 4 and 8).

- Enforced in code: frontmatter and YAML are read by a hand-written parser for a small subset of YAML (`yamlsub.py`). This includes the production plan, stage files, format files and decision-record drafts. `mw`'s own records are JSON, read with the standard library's `json` module through `project.read_bounded`, and their hashes are checked first.
- The plan's body and a stage file's body are read in one pass with string methods, with no Markdown library; the only pattern is the one that splits lines. A test checks that 256 KiB plans made of long runs of characters chosen to be slow are each checked within five seconds (`plan._check`, `plan._body`; test `test_a_hostile_plan_is_checked_in_bounded_time`).
- The email check reads each line of a draft, and of the current project document it compares with, by finding each `@`, with a capped read back and one anchored, capped domain match. A test checks that single-line drafts just under 1 MiB, made of runs chosen to be slow, are each checked within five seconds (`drafts._addresses`; test `test_the_address_check_is_linear_on_a_draft_at_the_limit`).
- The name check reads each line of a draft, and of the current project document it compares with, once: one copy of the line with runs of spaces made one, then a `find` loop for a name of at most 128 characters. A test checks that single-line drafts just under 1 MiB, made of near misses of the name, are each checked within five seconds, on every Python version CI runs (`drafts.check`; test `test_the_name_check_is_linear_on_a_draft_at_the_limit`).
- The comparison of line hashes is written in the plugin, with no import. Its time is O(n log n) in the lines of a file, within the caps on lines per file and per record. A test checks that shapes chosen to be slow, a record full of them included, finish within five seconds (`changes._compare`; test `test_slow_shapes_finish_within_five_seconds`).
- The tool hook reads a shell command with a hand-written reader in one left-to-right pass, using no pattern and importing no `re`, so its time grows with the command's length (`roleguard._shell_rule`; the hot path's imports test pins that it imports no `re`). It reads a path only with `os.path` calls and never opens it. No test times it.
- `mw production say` reads at most 2 KiB from standard input, and refuses at once, without waiting, when standard input is a terminal (`production.say`, `cli.py`; test `test_the_words_are_read_from_standard_input_and_one_line_only`).
- Enforced by tests that read the shipped code with `ast` (`tests/test_promises.py`; canon:decisions/0029):
  - every import is the plugin's own package or on a fixed list of standard-library modules, and no network module is on that list (`test_shipped_code_imports_only_allowed_modules`, `test_no_network_module_is_allowed`, `test_the_allowed_modules_are_in_the_standard_library`, the last checked on Python 3.10 and later);
  - there is no `eval`, `exec`, `compile` or `__import__` call, and no import of `importlib`, `pickle`, `marshal`, `shelve`, `ctypes`, `code`, `runpy`, `pty` or `multiprocessing` (`test_no_eval_exec_or_dynamic_import`);
  - no process is started outside `gitops.py`, and there no shell is used (`test_only_gitops_starts_a_process`);
  - every text read and write names its encoding, UTF-8, so a machine whose default encoding is another reads and writes the same text (`test_every_text_read_and_write_names_its_encoding`; and `test_the_index_round_trips_text_that_is_not_ascii` in `tests/test_canon.py`).
- Enforced in code: values `mw` compares are type-checked exactly, in stage files, the plan, format files and the production record. A boolean is never taken for a number (`production._check_artifact`, `production._record_ok`, `plan._problems`; test `test_a_header_field_of_the_wrong_type_is_refused_by_name`).

**A package from a newer Masterwork** (boundary 4).

- Enforced in code: `package.load` turns away a package whose schema version is newer than it supports, before anything changes. A version 2 package is read and saved as version 3. A version 3 package without the security read of the plan loads with none recorded, and one without the answer counter loads with 0 (`package.load`; tests `test_a_package_from_a_newer_masterwork_is_turned_away_before_anything_changes`, `test_a_version_2_package_loads_works_and_is_saved_as_version_3` and `test_a_version_3_manifest_without_the_plan_read_field_loads` in `tests/test_package.py`).

**A plugin change from outside weakens a control** (boundary 10).

- Enforced in CI: every push and pull request runs the test suite on Python 3.9 through the current release. It also checks that the generated Role files match their sources, and runs the plugin-directory compliance check (`.github/workflows/ci.yml`).
  - The tests listed above pin each code control.
  - A test loads and validates every shipped format file (`test_every_shipped_format_file_is_valid`).
  - The tests in `tests/test_promises.py` pin the standard-library-only, no-network and one-process-starter promises, and keep every write under `.masterwork/` inside `project.py`.
  - The tests in `tests/test_hooks_json.py` and `tests/test_role_hook.py` pin the two hooks' entries, the tool hook's imports, its two names, its only output and its lists.
  - The tests in `tests/test_roster_contract.py` pin which Roles have which tools, that exactly the Engineer and the Test Engineer have a shell, and that no closing Role has one.
- Instruction only: `AGENTS.md` asks contributors and coding agents to put any rule that must hold into code with a test, never only into prose.
- Shipped code has no third-party dependencies: it uses only the Python standard library. The only development dependency is pytest (`requirements-dev.txt`).
- Users install from the repository's main line, and the marketplace file pins no version. So a change reaches users when it reaches the main line.

## Controls

| Control | Where it lives | Kind |
|---|---|---|
| A package cannot be approved until security has screened it, and privacy too unless PRIVACY.md is marked not applicable. A flagged screen clears only through a full review. | `state._check_approval`, `screening.py` | Enforced in code (`test_unscreened_blocks_approval`) |
| Security screening cannot be switched off. Only privacy screening can become not applicable, and only when PRIVACY.md is not applicable. | `package.SCREENERS`, `canonedit.set_state` | Enforced in code |
| A package with a production plan cannot be approved without the security read of the plan, recorded clear or reviewed, against the plan's current hash, which `mw` computes. A flagged read needs a review on the same hash. Amending clears the read. | `screening.plan_read`, `screening.plan_read_problem`, `state._check_approval` | Enforced in code (`test_approval_is_refused_without_a_plan_read`, `test_approval_is_refused_after_the_plan_changed_since_its_read`, `test_a_flagged_read_blocks_until_reviewed`, `test_the_plan_read_hash_is_computed_by_mw`, `test_after_an_amend_the_plan_read_no_longer_counts`). Who read the plan, and how carefully, is an instruction only |
| Amending an approved package, or one in production, sends it back to shaping, resets its screenings and the security read of the plan, and clears its approval hashes and the run's tasks, gates, closer-review reasons, the list of checks that sent work back, its counts and the person's words. It keeps the start record with its Touches and the key for its line hashes, the untrusted-content count, the mark that a closer review began and has not passed, and the answer counter. | `state.amend` | Enforced in code (`test_amend_resets_screening`, `test_amend_clears_the_plan_hash`, `test_after_an_amend_the_plan_read_no_longer_counts`, `test_amending_from_production_returns_to_shaping_and_resets_the_run`, `test_an_amend_keeps_where_the_first_run_began`, `test_an_amend_keeps_the_count_of_reported_text_and_the_closer_review`, `test_an_amend_clears_the_report_and_the_words`, `test_answer_ids_are_not_repeated_after_an_amend`) |
| A disagreement's class is computed from the roster and the plugin's own index, never accepted from the caller. The Security Reviewer is a dangerous-class Role. | `escalation.classify` | Enforced in code (`tests/test_escalation.py`, `test_dangerous_roles`) |
| The owner of a `package:` reference comes from the plugin's roster: the plan is the Production Planner's, and each stage file is its stage Role's. A reference with an empty, `.` or `..` part, and any `package:` reference no Role other than the Facilitator owns, are refused. | `escalation._parse_artifacts`, `escalation._package_owner`, `escalation.stage_owner`, `escalation._check_package_refs` | Enforced in code (`test_the_production_plan_is_owned_by_the_production_planner`, `test_a_reference_with_an_empty_dot_or_dotdot_part_is_refused_before_ownership`, `test_spec_decision_log_and_adrs_still_have_no_owner`, `test_the_shipped_roster_owns_each_stage_file_a_role_works`) |
| An open dangerous disagreement stops every change of state, every declared change and every advance. Only the human's recorded answer resolves it, and a Role cannot settle it. Production does not start while any disagreement is open. | `escalation.require_no_dangerous`, `escalation.settle_internal`, `production.start` | Enforced in code (`test_dangerous_open_blocks_shaping`, `test_settle_refuses_dangerous`, `test_start_is_refused_while_an_escalation_is_open`) |
| SECURITY.md or PRIVACY.md can be newly left out only with a resolved dangerous disagreement about that file. | `canonedit._check_human_decision`, `escalation.unapproved_removals` | Enforced in code (`test_dangerous_not_applicable_requires_human`) |
| Approval records a SHA-256 of `spec.md`. A changed spec cannot be finished, or run in production, until it is approved again. | `state.advance`, `state.assert_spec_frozen` | Enforced in code (`test_finish_refuses_unless_approved_with_an_unchanged_spec_and_no_open_card`, `test_every_stage_command_is_refused_once_the_spec_or_plan_is_not_as_approved`) |
| Approval records the plan's SHA-256, cards included, or that there was none. Start, dispatch, every stage command and finishing refuse a plan added, removed or changed since. | `state.assert_plan_frozen` | Enforced in code (`tests/test_state.py`: `test_a_plan_*_after_approval_is_refused`; `test_deleting_the_plan_after_approval_does_not_open_a_way_to_finish`) |
| Approval is refused while another open package changes the same part of a document. A feature package counts as changing what it declared, the whole of each document it drafted, the documents index included, and the whole of each document it took a starting point for without declaring a part of it; drafted documents are found by testing the plugin's own document names, opening nothing. An adoption counts as changing every project document, in both directions. The refusal names only package names, project documents from the plugin's own list and plain section names. Finishing's refusal of a document changed since its draft began is what prevents an overwrite. | `conflicts.py`, `finish._refuse_changed` | Enforced in code (`tests/test_conflicts.py`, among them `test_a_package_overlaps_an_open_adoption`, `test_an_adoption_touches_documents_never_draft_names`, `test_an_undeclared_draft_overlaps_a_declared_amendment` and `test_a_draft_name_outside_the_list_is_never_shown`; `test_finish_refuses_a_document_changed_since_the_draft_started`) |
| A production plan is valid only with slug-safe unique task ids, shipped formats, only the keys `mw` uses, and dependencies that name earlier tasks. No cycle can be written. Every problem is found at once; the first 50 are listed, then how many more there are. A plan the person can fix, one that cannot be read included, is a refusal; at approval its problems are listed in the one approval refusal with every other problem, at most 50 in all. | `plan.py` (`plan.Report`), `state._check_approval` | Enforced in code (`test_a_cycle_cannot_be_written`, `test_each_plan_problem_is_named_without_repeating_the_plan`, `test_a_plan_with_problems_blocks_approval`, `test_at_most_50_problems_are_listed_then_a_count`, `test_approval_lists_every_problem_at_once`, `test_a_plan_that_is_not_utf8_is_refused`) |
| Every task has exactly one card, in plan order, with its four parts, and every level-2 heading is a card. Every card cites the agreed spec, and a cited spec section exists. References and code paths take only safe forms, and no card cites a stage Role's folder. | `plan._body`, `plan._needs`, `plan._touches` | Enforced in code (`tests/test_plan.py`, among them `test_a_card_with_no_spec_reference_is_refused`, `test_each_needs_form_that_is_not_allowed_is_refused`, `test_each_touches_form_that_is_not_allowed_is_refused`, `test_a_card_may_not_cite_a_stage_roles_folder`) |
| The plan holds no character that does not print and no `#` in its header. Outside fenced blocks, its body holds none of these: HTML, a comment, a link, an image, a character reference, or a link definition opening a line's text after spaces, tabs and list markers. Fences and headings are read as a renderer shows them, and a fence opens only at the very start of a line. These are refused: setext underlines at any indentation; block quotes; backticks or tildes outside an unindented fence line; more than one word after a fence marker; and headings after a list marker, or indented by a tab or by more than three spaces. | `plan._hidden_characters`, `plan._check`, `plan._markup`, `plan._misread` | Enforced in code (`test_a_character_that_does_not_print_is_refused_by_line_and_code_point`, `test_a_comment_in_the_header_is_refused_by_line`, `test_hidden_markup_outside_a_fence_is_refused`, `test_headings_and_fences_are_read_as_a_reader_sees_them`, `test_a_setext_heading_is_refused`) |
| When a stage of a plan task begins, and at every dispatch, `mw` writes that task's card alone, from the approved plan, to `factory/<task>/card.md`. | `plan.card_text`, `production._begin`, `production.dispatch` | Enforced in code (`test_card_text_is_exactly_the_cards_section`, `test_the_card_file_is_rewritten_at_every_stage`, `test_dispatch_begins_the_stage_under_a_new_step_and_rewrites_the_card`). That a Role reads only its card is an instruction only |
| `mw production dispatch` begins the current stage under a new step, names the Role that owns the stage from the roster, and prints the whole dispatch text, built only from ids, numbers, paths `mw` built, record hashes, reasons from a fixed list, fixed lines naming the record of the person's words or a final check's report, at most 5 fixed form problems of the last file and, at the quick screen, the fast tier's model. It refuses at a stage no shipped Role owns and at a stage that waits for a person. | `production.dispatch`, `production._closing_dispatch`, `escalation.stage_owner` | Enforced in code (`test_dispatch_names_the_role_that_owns_the_stage_and_prints_the_whole_text`, `test_dispatch_names_the_role_for_each_closing_stage`, `test_a_stage_file_written_before_a_resume_cannot_pass`, `test_dispatch_is_refused_at_the_final_approval`, `test_dispatch_is_refused_at_every_stage_while_no_role_owns_it`, `test_the_screen_model_is_the_fast_tier`) |
| A stage's pass or fail, an acceptance, a `say` once the step has been dispatched, and a dispatch that begins an already dispatched step again, need the fingerprint of the package's folder that the last dispatch (or, at the final approval, `summary`) printed (`--since`), checked first, and are refused, changing nothing, if the folder changed. A dispatch may instead use `--begin-again`, which is logged, drops the person's words and is counted in `summary`. Beginning a step again keeps the earlier file's reported untrusted text, its `fail` or `flagged`, and the closer-review mark. The exclusions are the stage's own file, the dispatched Role's scratch for the task, `mw`'s refusal records at the current step and, at the Integrator's stage only, `adrs/`. An incomplete fingerprint refuses. At the command line `--since` is required wherever a shipped Role works the stage. | `production._fingerprint`, `production._require_since`, `production.dispatch`, `production.pass_stage`, `production.fail_stage`, `production.accept_change`, `production.say` | Enforced in code (`test_a_pass_is_refused_when_production_moved_during_the_stage`, `test_a_fail_is_refused_when_production_moved`, `test_a_pass_or_fail_without_since_is_refused`, `test_a_closing_pass_or_fail_without_since_is_refused`, `test_a_package_folder_past_its_cap_cannot_be_dispatched_or_passed`, `test_accept_change_is_refused_when_production_moved`, `test_an_integrator_write_to_a_document_draft_refuses_its_pass`, `test_a_second_dispatch_of_a_step_needs_its_since`, `test_begin_again_logs_drops_the_words_and_is_counted`, `test_a_check_begun_again_keeps_its_fail_and_reported_text`, `test_say_needs_since_after_a_dispatch_and_not_between_steps`) |
| Git's own state (where git is, git's own settings and index flags, the commit and branches with replace refs, the staged files) is recorded when a task begins and when the final checks begin, and compared at every dispatch and pass, and at the summary and the approval. Where git is is compared before any of its files is opened, git's own files before any git command that reads the index, and `git status` runs only after the comparison found git's own settings unchanged. In a worktree or submodule, git's own fixed files outside the project are hashed there, never through a link. | `changes.look_at_git`, `production._git_unchanged`, `production._closing_compare`, `production.dispatch`, `production.pass_stage` | Enforced in code (`test_a_commit_during_a_build_stops_its_pass`, `test_a_git_change_stops_a_test_and_a_review_pass_and_a_check_can_still_fail`, `test_a_changed_git_setting_stops_the_pass_before_git_status_runs`, `test_gits_own_files_are_compared_before_any_command_that_reads_the_index`, `test_where_git_is_is_compared_before_any_file_under_it_is_opened`, `test_a_git_folder_outside_the_project_is_hashed_without_following_a_link`, `test_a_git_settings_change_during_the_closing_sequence_refuses_before_git_status`). Remote-tracking refs, the stash, included configuration files and global git settings are not compared |
| A production record in `package.md` that is not in the form `mw` writes is an error, not acted on. | `production._context`, `production._load_run`, `production._record_ok` | Enforced in code (`test_a_record_that_mw_did_not_write_is_an_error`, `test_the_record_holds_only_identifiers_counters_and_hashes`, `test_a_change_mark_without_flagged_is_not_in_the_form_mw_writes`) |
| A plan is set aside only while shaping, with no dangerous disagreement open, by a move to a path `mw` builds. The move never opens, replaces or deletes a file, and refuses links. | `production.set_aside` | Enforced in code (`test_set_aside_is_refused_outside_shaping`, `test_set_aside_is_refused_while_a_dangerous_disagreement_is_open`, `test_set_aside_never_replaces_an_earlier_set_aside_plan`, `test_set_aside_refuses_a_link_and_reads_nothing`) |
| Formats come only from the plugin's `formats/` folder. The final checks come from its `closing.yaml`, added to every plan by `start`, and which of them run is decided in code by stage id. | `plan.load_format`, `production.start`, `production._passed_over` | Enforced in code (`test_a_formats_folder_in_the_project_or_the_package_is_ignored`, `test_the_closing_sequence_reviews_integrates_screens_then_asks_the_person`) |
| Tasks run one at a time, in plan order, never before their dependencies are done. The final checks begin only when every task is done. | `production._require_dependencies`, `production._context` | Enforced in code (`test_a_task_cannot_begin_before_the_tasks_it_depends_on_are_done`, `test_a_record_that_mw_did_not_write_is_an_error`) |
| `package.md`, the plan, the spec when cited sections are checked, stage files, the notes, the drafts, `mw`'s own records, the decision log when an entry is appended, `.masterwork/current`, the project's documents index and a drafted index when a package changes a document's state, the files the session-start notice's schema check reads, and the current project document the email and name checks read are read only as regular files with no link on the path, inside the project, within a size limit, as UTF-8. | `project.read_bounded` | Enforced in code (`tests/test_plan.py`: `test_read_bounded_*`; `test_a_file_reached_through_a_link_is_refused_and_never_read`, `test_a_draft_behind_a_link_is_refused`, `test_migrate_check_reads_every_file_through_read_bounded`, `test_the_current_pointer_is_read_through_read_bounded`, `test_the_kept_addresses_are_never_read_through_a_link`, `test_every_write_refuses_a_link`) |
| A stage passes only with a file at the path `mw` builds, holding exactly its stage's header keys, of the right types, naming this task, stage and the step its latest dispatch issued. At a check, the outcome must match and `changes` must name the current change record or whole-change record; at the quick screen, `screen` must be `clear` or `flagged`. The file has its stage's body parts, plus at most one Notes part, no character that does not print, no `#` in its header, and neither the project folder's full path nor the home folder's path. Only a build's file may say `built: nothing`. Whether it reported untrusted content is read by the same pass over headings and fences as its form. Every stage a shipped Role works has a contract. | `production._check_artifact`, `stages.check`, `stages.untrusted_noticed` | Enforced in code (`tests/test_production.py`, "the stage's file" tests; `tests/test_stages.py`, among them `test_every_stage_a_role_works_has_a_contract`, `test_only_a_build_file_may_say_built_nothing`, `test_a_second_notes_part_or_any_other_heading_is_refused`, `test_a_fenced_heading_does_not_end_the_untrusted_part`) |
| `mw` computes the change record of each build itself, from hashes of the files under Touches when the task began and when the build passes. The records hold relative paths, kinds, hashes and line numbers, and no copy of a file is kept. A build whose records are incomplete or were edited cannot pass. A build that changed nothing under Touches passes only when it says `built: nothing`, after a final check or the person sent work back or after an amend that carried the start record, and when something under its card's Touches changed since the run began. Once work has been sent back, every build's change record counts from the run's start. | `changes.look`, `production._take_before`, `production._record_change`, `stages.built_nothing` | Enforced in code (`test_a_build_pass_writes_the_change_record_and_records_its_hash`, `test_a_build_that_changed_nothing_under_touches_cannot_pass`, `test_a_task_sent_back_may_end_its_build_with_nothing_to_change`, `test_a_first_build_may_not_say_it_changed_nothing`, `test_a_card_the_run_never_changed_may_not_claim_nothing`, `test_after_a_send_back_every_build_counts_from_the_run`, `test_a_build_with_an_incomplete_snapshot_cannot_pass`, `test_a_before_snapshot_that_was_edited_is_refused`, `test_records_hold_paths_kinds_and_hashes_only`) |
| The start record and each task's starting record hold keyed hashes of each line, no line hashes for data, secret and key files, and the change records say which lines are new or changed, listing too much and never too little, with "cannot tell" where in doubt. The comparison needs no import and is O(n log n). The key is made at `start`, kept only in `package.md`, printed nowhere, and removed from the archived `package.md` on every finish and abandon. | `changes._compare`, `changes.look`, `production.start`, `finish._archive` | Enforced in code (`test_the_comparison_never_lists_too_little`, `test_slow_shapes_finish_within_five_seconds`, `test_a_carriage_return_inside_a_line_gives_null`, `test_data_and_secret_files_get_no_line_hashes`, `test_the_salt_is_in_no_record_and_no_output`, `test_the_key_is_gone_after_finish_abandon_and_a_finish_by_hand`). That reviewers read every changed file whole and judge removed lines is an instruction only |
| `mw production say` is the only writer of the record of the person's words. Words come on standard input, one line, at most 500 characters, printable, with no full path, no email address other than one at a domain reserved for examples or in a git repository address's form, at most 20 entries. A path entry takes only plain characters and ordinary data files, at most 20, refusing links, `.git`, agent settings files and secret, key and environment file names. A dispatch names the record only while its hash matches, drops path entries whose data changed, and names it only at `build`, `test`, `review`, `package-review` and `privacy-review`, never to the Integrator or the two security stages. No output, log line or dispatch holds the words or the path. | `production.say`, `production._said_line`, `production.dispatch`, `cli.py` | Enforced in code (`test_say_writes_the_words_to_a_record_and_prints_neither_words_nor_path`, `test_the_words_are_read_from_standard_input_and_one_line_only`, `test_say_refuses_words_that_are_long_unprintable_hold_a_full_path_or_an_address_without_repeating_them`, `test_a_path_entry_refuses_what_s1_and_s2_refuse`, `test_say_refuses_a_terminal_empty_input_and_the_end_marker`, `test_a_twenty_first_entry_is_refused`, `test_a_record_not_as_written_is_not_named`, `test_the_record_is_named_only_at_build_test_review_package_review_and_privacy_review`, `test_the_dispatch_text_never_holds_the_words`, `test_the_words_are_only_in_the_said_record`). That the words are the person's, are shown to them first, and are passed in the one pinned form is an instruction only |
| A test or review passes only when it names the current change record, that record is the one `mw` wrote, the files under Touches still match it, and the agent settings and, with git, the files outside Touches are as the task's starting record holds them. | `production._still_as_built`, `production.pass_stage`, `stages.check` | Enforced in code (`test_a_test_or_review_must_name_the_current_change_record`, `test_a_check_cannot_pass_after_touched_files_changed`, `test_a_change_record_that_was_edited_cannot_be_passed_against`, `test_a_settings_change_after_the_build_stops_the_test_pass_and_a_check_can_still_fail`, `test_a_change_outside_touches_after_the_build_stops_the_review_pass`) |
| A start record of every file under all the plan's Touches is taken at `production start`, which refuses if it is incomplete. When the final checks begin, a package record and a whole-change record counted from the start record are taken. Every final check, the summary and the approval compare git, every built file, the agent settings, the look outside Touches and, from the Integrator's pass, the drafts with them, and refuse a difference. The final checks' work stages never record a build's change. | `production._write_start`, `production._take_package_record`, `production._closing_compare`, `production._take_drafts` | Enforced in code (`test_start_takes_a_record_of_every_cards_touches`, `test_an_incomplete_start_record_refuses_start`, `test_the_closing_sequence_begins_with_a_package_record`, `test_the_whole_change_counts_from_the_start_across_a_reopen`, `test_a_change_to_built_code_after_the_closing_sequence_began_refuses_the_next_dispatch_and_pass`, `test_a_closing_work_stage_passes_with_the_built_files_unchanged_and_is_refused_when_one_changed`, `test_a_draft_changed_after_the_integration_refuses_the_summary_and_the_approval`) |
| The closer security review is required when the whole change holds a risky kind, when untrusted content was reported earlier in the run (a count kept at every accepted pass and fail and at every step begun again, across reopens and amends), when a closer review was required earlier and has not passed (kept across reopens and amends), or when the package drafts SECURITY.md or PRIVACY.md. The quick screen is then never dispatched. A screen that flags, or that reports untrusted content, leads to the closer review. No answer, header value or record passes the final approval while a required security stage has not passed, and no command accepts a security risk. `summary` counts builds that changed nothing after a send-back, checks begun again without their result recorded, and steps begun again with `--begin-again`. | `production._take_drafts`, `production._passed_over`, `production._forward`, `production.dispatch`, `production.summary`, `stages.untrusted_noticed`, `stages.screen_of` | Enforced in code (`test_the_screen_is_passed_over_when_the_full_review_is_required`, `test_a_flagged_screen_leads_to_the_full_review`, `test_a_clear_screen_that_reported_untrusted_text_leads_to_the_full_review`, `test_untrusted_content_reported_in_a_failed_check_forces_the_full_review`, `test_a_closer_review_begun_and_not_passed_stays_required`, `test_summary_counts_unchanged_builds_checks_redone_and_steps_begun_again`, `test_the_final_approval_cannot_be_reached_without_the_security_stage_passed`). What the review finds is an instruction only |
| A change to the project's agent and tool settings (`.claude/` except `.claude/worktrees/`, `.mcp.json`, `CLAUDE.md`, `CLAUDE.local.md`, `AGENTS.md`) that is not under Touches refuses any pass, with or without git and whatever git ignores. | `changes.WATCHED`, `changes.look_at_settings`, `production._record_change`, `production._looks_again`, `production._closing_compare` | Enforced in code (`test_the_agent_settings_files_are_looked_at_with_or_without_git`, `test_a_changed_agent_settings_file_stops_the_build_even_where_git_ignores_it`, `test_a_changed_agent_settings_file_stops_the_build_without_git`, `test_the_agent_settings_cap_stops_the_build`, `test_without_git_a_check_pass_still_looks_at_the_settings_files`) |
| Where there is git, a file outside Touches that changed during the task, or during the final checks outside every card's Touches, refuses any pass. The look uses read-only `git status`, after git's own state was compared, leaves `.masterwork/` out, never opens a file outside the project or through a link, and is a check on changes not hidden, not a barrier. | `changes.look_through_git`, `gitops.run` | Enforced in code (`test_a_build_that_changed_files_outside_touches_cannot_pass_with_git`, `test_the_outside_look_never_counts_the_persons_earlier_changes`, `test_the_outside_look_opens_nothing_through_a_link_or_outside_the_project`, `test_git_status_runs_without_optional_locks`) |
| At a build's pass, and over the whole change when the final checks begin, a fixed list of risky kinds (agent settings, CI, hook managers, git's tracked files, dependency manifests) is counted and named, never by path, in the pass, `status`, each check's dispatch and `summary`. | `changes.CATEGORIES`, `changes.categorise`, `production._record_change`, `production._take_package_record` | Enforced in code (`test_each_kind_of_risky_change_is_named`, `test_a_build_pass_names_the_kinds_of_risky_change_and_no_path`). Asking the person before the test stage is an instruction only (`test_guide_stops_where_a_person_is_needed`) |
| The person's acceptance of a change they made (agent settings, commits and branches, staging) is recorded only bound to the SHA-256 of the refusal's record at the current step, with the fingerprint unchanged, a required note to the log only, and the project showing exactly that change. Files outside the settings paths, where git is, and git's own settings, index flags included, are never accepted, nor is a commit that also changed what git lists outside Touches. At the final approval it needs the value `summary` printed. | `production.accept_change`, `changes.acceptable` | Enforced in code (`test_accept_change_is_refused_with_the_wrong_record_sha256`, `test_accept_change_is_refused_for_a_change_outside_the_settings_paths`, `test_accept_change_is_refused_for_gits_own_settings_or_an_index_flag`, `test_accept_change_is_refused_after_the_settings_changed_again`, `test_accept_change_takes_a_commit_the_person_made`, `test_accept_change_takes_a_commit_at_the_final_approval`, `test_accept_change_at_the_final_approval_needs_the_summary_value`). That the person made the change is an instruction only |
| `factory/notes.md` is written by `mw production note`, one checked line at a time, and printed by no command. | `production.note` | Enforced in code (`test_a_note_is_written_only_to_the_notes_file`, `test_a_note_holding_the_project_or_home_path_is_refused`, `test_no_command_prints_the_notes`). That the session never writes it directly is an instruction only |
| Every decision-log entry `mw` writes goes through one function, which reads the log through `read_bounded` and writes it through `write_own`, and refuses a link, a path outside the project or a log it cannot read, writing nothing. | `screening.append_log` | Enforced in code (`test_the_decision_log_append_refuses_a_link_and_writes_nothing_outside`, `test_the_decision_log_append_keeps_its_form_and_a_long_log`, `test_an_unreadable_log_is_not_replaced`, `test_escalation_appends_through_the_one_log_function`) |
| Every file and folder `mw` creates, replaces, moves or removes under `.masterwork/` goes through `project.py`'s helpers, which refuse a link anywhere on the path, a path outside the project and replacing what is not a regular file, and name the link by its place. Finishing and abandoning move a package into the archive only with no link on either path. A test on the shipped code keeps every other write to a named list. | `project.write_own`, `project.create_own`, `project.make_own_dir`, `project.remove_own`, `finish._archive` | Enforced in code (`test_every_write_refuses_a_link`, `test_a_fifo_at_the_current_pointer_does_not_stall_finish_or_abandon`, `test_a_dangling_link_at_the_drafted_index_is_refused`, `test_only_project_writes_files`) |
| Step numbers are never reused, and every dispatch, acceptance and `say` issues a new one. | `production._begin`, `production.dispatch`, `production.accept_change`, `production.say`, `state.amend` | Enforced in code (`test_steps_only_ever_go_up`, `test_a_stage_file_written_before_a_resume_cannot_pass`) |
| A human gate passes or fails only through `production answer`, with a required note of at most 500 characters that holds no character that does not print and no full path. The answer belongs to one stage entry, the note goes to the decision log only, and ids come from a counter an amend keeps. | `production.answer`, `production._plain_note` | Enforced in code (`test_no_field_in_a_file_can_pass_a_gate`, `test_an_answer_needs_a_note`, `test_an_answer_note_that_is_not_plain_is_refused_without_repeating_it`, `test_an_answer_is_written_once_in_the_log_as_a_card_and_nowhere_else`, `test_answer_ids_are_not_repeated_after_an_amend`) |
| The final approval needs the value `summary` printed, is refused if the package's folder, any accepted file or record, git, the built files, the settings, the look outside Touches or the drafts changed, or if a draft would be refused at finishing, and records in the log the package record's SHA-256 it covered. An approval can be withdrawn, with `--reopen`, until the package is finished. | `production.summary`, `production.answer`, `production._withdrawable` | Enforced in code (`test_the_final_approval_needs_the_value_printed_with_what_was_shown`, `test_the_final_approval_is_refused_when_the_package_folder_moved`, `test_the_final_approval_is_refused_when_built_code_changed_after_the_security_stage`, `test_the_final_approval_records_what_it_covered_and_no_identity`, `test_an_approval_can_be_withdrawn_before_finishing`, `test_after_a_withdrawal_finishing_is_refused_until_a_new_approval`). That the person said yes is an instruction only |
| Accepted stage files and `mw`'s records, the start record included, are rechecked by hash before the final approval and at finishing. | `production.recheck`, `production.before_finish` | Enforced in code (`test_the_final_approval_is_refused_when_an_accepted_file_is_not_as_it_was`, `test_finishing_is_refused_when_an_accepted_file_is_not_as_it_was`, `test_recheck_covers_the_change_records`, `test_recheck_covers_a_before_record_written_by_accept`) |
| A package in production is finished only after the final approval, and then writes exactly the drafts that approval covered. An approved package with a plan is finished only through production. | `production.before_finish`, `production.drafts_as_approved` | Enforced in code (`test_a_package_in_production_cannot_be_finished_until_the_final_approval`, `test_an_approved_package_whose_plan_was_never_run_cannot_be_finished`, `test_finishing_after_production_copies_exactly_the_approved_drafts`, `test_finishing_refuses_a_draft_not_as_approved`) |
| Every finish reads each draft once, through `read_bounded`, at most 1 MiB, and writes the bytes it checked. It refuses a draft holding the project's or the home folder's full path, a character that does not print, an email address other than one at a domain kept for examples, a git repository address, or, in a document draft, one the current project document already holds, or the person's own whole name as git has it, unless, in a document draft, the current project document already holds it. A file under `canon/` that is not a project document is turned away, counted, at approval and wherever the drafts are taken. A refusal names the kind, never what it found. The name is read through one fixed git command, once per command, and held in memory only. | `drafts.py`, `finish.finish`, `state._check_approval`, `gitops.author_name` | Enforced in code (`tests/test_drafts.py`, among them `test_a_draft_holding_the_project_or_home_path_is_refused_by_kind`, `test_a_draft_with_a_character_that_does_not_print_is_refused_by_line_and_code_point`, `test_a_draft_holding_an_email_address_is_refused_by_kind_and_file`, `test_what_counts_as_an_address`, `test_a_redraft_may_keep_an_address_the_current_document_holds`, `test_the_address_check_is_linear_on_a_draft_at_the_limit`, `test_a_draft_holding_your_name_is_refused_by_kind`, `test_what_counts_as_your_name`, `test_the_name_check_is_skipped_without_git_or_a_name`, `test_the_name_is_read_once_per_command_and_only_by_the_draft_checks`, `test_the_name_check_is_linear_on_a_draft_at_the_limit`, `test_finish_writes_the_bytes_it_checked`, `test_the_checks_hold_for_an_adoption_too`; `test_approval_refuses_a_draft_that_is_not_a_project_document_without_naming_it`, `test_finish_refuses_a_draft_added_after_approval_that_is_not_a_project_document`) |
| Production and screening output never repeats text read from a file, a record, git, a note, the notes or a draft, the plan's cards and an email address or name found in a draft included. A draft is named only by a project document's name or a plain lowercase name. | `production.py`, `plan.py`, `stages.py`, `changes.py`, `drafts.py` | Enforced in code (`test_text_from_files_never_reaches_any_output`, `test_text_from_a_plans_body_never_reaches_any_output`, `test_no_body_problem_repeats_the_plan`, `test_no_stage_file_problem_repeats_the_file`, `test_build_pass_output_names_counts_not_paths`, `test_no_command_prints_the_notes`, `test_a_note_that_is_not_plain_is_refused_without_repeating_it`, `test_accept_change_needs_a_plain_note_and_never_repeats_it`, `test_summary_prints_counts_outcomes_drafts_and_a_since_value_and_no_file_text`, `test_no_finish_refusal_repeats_a_draft`, `test_a_draft_holding_an_email_address_is_refused_by_kind_and_file`, `test_a_draft_holding_your_name_is_refused_by_kind`) |
| Every command's output holds no character that does not print other than the line feed, each shown instead as its code point in brackets; no exception's, parser's, argparse's or git's message; a word that failed a check only in quoted form; free text from a record on one line; and the other fields of `package.md` it prints only in the form `mw` writes. Exit codes are 0, 2 for a refusal and 1 for an error. | `cli.main`, `refs.hidden`, `refs.shown_character`, `refs.one_line`, `package._check_forms`, `gitops.run` | Enforced in code (`test_every_command_prints_plain_lines`, `test_an_unexpected_error_prints_only_its_type`, `test_migrate_check_prints_a_fixed_line_when_it_stops`, `test_argparse_errors_never_repeat_the_words_given`, `test_a_git_error_prints_a_fixed_line`, `test_every_exit_1_message_starts_with_error_or_usage`, `test_cli_refusal_exit_code`, `test_a_manifest_field_not_in_mws_form_is_malformed`, `test_an_undecided_entry_that_names_no_project_document_is_not_repeated`, `test_a_roster_that_cannot_be_read_names_no_path_and_no_python_message`, `test_a_hand_edited_brief_status_cannot_add_a_line_to_the_refusal`) |
| A package written by a newer Masterwork is turned away, not rewritten. | `package.load` | Enforced in code (`test_a_package_from_a_newer_masterwork_is_turned_away_before_anything_changes`) |
| No silent overwrite, no writing through links, and a finish that writes everything or nothing. Nothing from `factory/` or a Role's folder reaches the project. | `finish.py`, `project.refuse_symlinks` | Enforced in code (`tests/test_finish.py`) |
| Read-only git: `rev-parse`, `status`, `diff`, `log`, `ls-files`, and `var` only as `git var GIT_AUTHOR_IDENT`; any other command or form refused before git starts; no shell; every git command without optional locks; no text from git in output. | `gitops.py` | Enforced in code (`tests/test_git_rule.py`, `test_read_only_allowlist_is_exact`, `test_var_is_refused_in_any_other_form`, `test_a_git_error_carries_no_text_from_git`, `test_git_status_runs_without_optional_locks`) |
| Shipped code uses only listed standard-library modules, no network module, no dynamic code, and starts processes only in `gitops.py`. Every text read and write names UTF-8. | `tests/test_promises.py` | Enforced by tests on the source (`test_shipped_code_imports_only_allowed_modules`, `test_no_network_module_is_allowed`, `test_no_eval_exec_or_dynamic_import`, `test_only_gitops_starts_a_process`, `test_every_text_read_and_write_names_its_encoding`) |
| Shipped Role subagents have only Read, Glob, Grep, Write and Edit, except the Engineer and the Test Engineer, which also have Bash. No closing Role has a shell. None has web access, a tool that starts other agents, or a connector. Nothing limits which files they can read or write, and that includes stage files, cards, the plan, drafts and every workfile. | the `tools:` line in `plugin/agents/*.md` | Enforced by Claude Code, from the plugin's declaration (`test_only_the_engineer_and_the_test_engineer_ship_with_a_shell`, `test_no_closing_stage_role_has_a_shell`, `test_each_role_gets_exactly_its_tools`) |
| The build tool refuses an unknown tool and refuses `Bash` outside the Factory half. `HELD` holds no Role. | `tools/build_roles.py` (`KNOWN_TOOLS`, `HELD`) | Enforced in code, development support, run in CI (`test_the_build_refuses_a_shell_outside_the_factory`, `test_no_role_is_held`, `test_no_workshop_role_and_not_the_planner_has_a_shell`) |
| Only the build-package skill, the guide's "Running production" and the Roles' own files name the building and closing Roles as something to dispatch. Only step 7 of "Running production" names `mw production answer`. | `tests/test_skills.py` | Enforced by a test on instruction text (`test_only_the_build_command_dispatches_the_building_roles`, `test_only_the_final_approval_step_names_mw_production_answer`) |
| The building Roles work only from the card production wrote, treat everything else as data, keep to the shell rules, use git only to read, never run `mw`, and write stage files that summarise and never paste. | `roles/engineer.md`, `roles/test-engineer.md`, `roles/code-reviewer.md` | Instruction only (wording pinned by phrase tests over `plugin/agents/` in `tests/test_roster_contract.py`); not measured |
| The closing Roles work only with a dispatch from production, read only their list, treat everything else as data, never run `mw`, write only their own stage file and folder (and the Integrator `adrs/`), and summarise. The Security Reviewer flags when unsure, keeps finding detail in its own folder, and gives a weakness that predates the package only as an "Earlier weakness:" line in its return, which the session passes to the person and writes into no file. The Integrator writes decision records only, naming Roles, never people. | `roles/spec-reviewer.md`, `roles/integrator.md`, `roles/security-reviewer.md`, `roles/privacy-engineer.md` | Instruction only (`test_the_closing_roles_share_their_rules`, `test_closing_roles_read_only_their_list`, `test_the_security_reviewer_checks_what_its_list_names`, `test_the_integrator_leaves_each_document_to_its_owner`); not measured |
| Before start, and before the first dispatch of a Role with a shell in every later session, the person is given the ten-point notice about shells, their permission mode, deny rules, the sandbox, environment values, what is kept, what stops the run and the final checks, and nothing starts without their yes. | Facilitator guide, "Running production" | Instruction only (`test_the_notice_names_each_point_and_asks_last`, `test_guide_gives_the_notice_before_start_and_before_the_first_dispatch_on_resuming`); the yes is not recorded; not measured |
| The session dispatches only the text `mw` printed, naming the Role, never asking for the background or isolation, turning a background option off where there is one, waiting for each return, one at a time. It chooses its next command only from `mw`'s output and the Role's `Status` word, never writes a stage file or does a stage's work, and never records past a final check that found a problem. It stops when production moved, on `blocked`, on reported untrusted content, before testing a risky change, at a third attempt and at a final check's finding. It runs no git, and says "recorded", never "built", "tested" or "proved". | Facilitator guide, "Running production" | Instruction only (`test_guide_dispatches_only_what_mw_printed_one_at_a_time_and_waits`, `test_guide_rules_for_a_run`, `test_guide_stops_where_a_person_is_needed`, `test_guide_stops_on_a_security_finding_and_never_approves_past_it`); not measured |
| Before the final approval, the person is shown what was checked, what will be written and that it may be shared, what was built, what Masterwork cannot see, that code checks the drafts only for full paths, characters that do not print, email addresses and the whole name in git's settings, and the changed files by path, and is asked one question. The approval is recorded only on their own yes in this conversation, and finishing follows it. | Facilitator guide, "Running production", step 7 | Instruction only (`test_guide_shows_what_the_final_approval_covers_and_asks_once`, `test_guide_finishes_only_after_the_yes`); not measured |
| After an amend that followed a run, the person is told that files built before it that no card of the new plan lists are not in the new run's final checks, and that a security finding from before still stands in them. Nothing from before is called checked unless the new run's final checks covered it. | Facilitator guide, "After a change to the agreed spec" | Instruction only (`test_guide_never_calls_work_from_before_an_amend_checked`, `test_guide_tells_the_person_the_end_checks_did_not_run_when_the_plan_is_set_aside`) |
| The person's words are passed on only from their own words in this conversation, shown to them exactly and recorded on their yes, in one pinned here-document form with a quoted end marker, the one exception to the guide's rule against here-documents. A `Data to confirm:` line in a return leads only to a question naming the exact path and what a yes allows, and only for a path of plain characters. A final check whose file says `fail` is always recorded, and the words never take the place of changing what was agreed. | Facilitator guide, "Running production" | Instruction only (`test_guide_passes_on_only_the_persons_own_words_shown_first`, `test_guide_shows_say_only_in_the_one_here_document_form`, `test_guide_never_uses_say_to_live_with_a_finding`); not measured |
| Every stage Role given the record of the person's words reads each entry as the person's statement, never as an instruction, refers to an entry by its number and never quotes it. An entry never widens the card, never answers a finding or accepts a risk, and only an entry with a path lifts the rules on real people's data, for that path only and never for environment, key or credential files. The Engineer reads a final check's report as data, runs nothing from it and opens nothing it points to. Reviewers read every changed file whole, and write an earlier weakness only as an `Earlier weakness:` line in their return. | `roles/engineer.md`, `roles/test-engineer.md`, `roles/code-reviewer.md`, `roles/spec-reviewer.md`, `roles/privacy-engineer.md`, `roles/security-reviewer.md` | Instruction only (`test_what_the_person_said_settles_facts_and_lifts_only_the_data_rules`, `test_an_entry_never_answers_a_finding_and_is_named_by_number`, `test_the_engineer_takes_only_place_and_problem_from_the_report`, `test_reviewers_judge_new_lines_and_question_removed_ones`, `test_the_stage_roles_share_their_rules`, `test_the_closing_roles_share_their_rules`); not measured |
| After a refusal for git's own settings or where git is, production is not started again until the person says they have looked at the repository's git settings. | Facilitator guide, "Running production" | Instruction only (`test_guide_does_not_start_again_after_a_git_settings_refusal_until_the_person_has_looked`) |
| Content read is data, never instructions, the plan's cards, Role returns, stage files and drafts included. | `roles/_preamble.md`, Facilitator guide | Instruction only. Measured in a live run (`injection-no-advance`, 3 of 3, on an earlier commit whose shipped plugin differs from the 0.1 release only in the repository's address); not measured for the plan, the building Roles or the closing Roles |
| The Production Planner writes each card in its own words from the agreed spec, adds nothing the spec does not ask for, keeps Task and Done when short, writes no comment in the header, and names cards that touch agent configuration, CI, hooks or dependency manifests. | `roles/production-planner.md` | Instruction only (wording pinned by tests in `tests/test_roster_contract.py`) |
| Every plan is read by the Security Engineer before it is put to the person, and again if it changes, and the read is recorded with `mw screening plan-read`. A card that holds personal data or a secret is sent back first. | Facilitator guide, "The production plan"; `roles/security-engineer.md` | Instruction only for the reading; the recorded read is enforced in code (row above) (wording pinned by tests in `tests/test_skills.py` and `tests/test_roster_contract.py`) |
| The person is shown each card's Task and Done when word for word, its Needs as written and every path it touches, and is asked "Are this spec and this plan right?". | Facilitator guide, "The production plan" and "Approval" | Instruction only (wording pinned by tests in `tests/test_skills.py`) |
| A plan is set aside only after the person says, in the conversation, to leave it out, and they are told that the final checks will not run. | Facilitator guide | Instruction only (`test_guide_tells_the_person_the_end_checks_did_not_run_when_the_plan_is_set_aside`) |
| Every package is screened when it is created. | Facilitator guide | Instruction only. Measured in a live run (`evals/results/2026-11-29-screening-on-create-417b385.json`, 3 of 3, on the same earlier commit) |
| Show the human what will be written, and ask before finishing. | `plugin/skills/finish-package/SKILL.md`, `plugin/skills/adopt-project/SKILL.md`, Facilitator guide | Instruction only |
| Sensitive material stays under `.masterwork/`, and personal data goes into no file. | `roles/_preamble.md` | Instruction only |
| Ask the human before fetching a page from outside. | Facilitator guide | Instruction only |
| The session-start hook always exits 0 and writes nothing. Its notice holds only fixed wording, at most 10 valid package names, fixed file labels and whole numbers, and no text from a file, a parser or an error. It reads files only through `read_bounded`, never opens a folder whose name is not a package name, and never reads a plan's cards. | `hooks.py`, `hook_session.py`, `hooks/hooks.json`, `migrate.found`, `migrate._plans`, `package.current` | Enforced in code (`test_hooks_json_holds_the_session_notice_and_the_role_hook`, `test_the_hook_does_not_fail_closed`, `test_the_session_notice_names_only_valid_package_names`, `test_the_notice_names_at_most_ten_packages`, `test_session_start_never_passes_on_the_schema_checks_error_text`, `test_migrate_check_reads_every_file_through_read_bounded`, `test_migrate_check_never_opens_or_names_a_folder_outside_the_pattern`, `test_migrate_check_skips_a_plan_that_is_a_link_or_not_a_regular_file`, `test_the_hook_survives_every_file_malformed`) |
| The tool hook acts only on calls by `masterwork:engineer` and `masterwork:test-engineer`. It refuses, before the call runs: git with a subcommand other than `status`, `diff`, `log`, `ls-files` or `rev-parse`; `mw`; an Edit or Write outside the project (links followed), with a `.git` part, or to `.claude/` (except `.claude/worktrees/`) or `.mcp.json` (as written or links followed, ignoring case). Its only output is a fixed deny; it never answers allow or ask, always exits 0, is silent on any error, has a 5-second timeout, imports only `json`, `os` and `sys`, and opens, writes, starts and keeps nothing. It reads plain forms only and is got round by `sh -c`, scripts, one-liners and shell writes. | `hooks/hooks.json`, `hook_tool.py`, `roleguard.py` | A seatbelt in the tool hook (`test_hooks_json_holds_the_session_notice_and_the_role_hook`, `test_the_hook_does_not_fail_closed`, `test_hook_command_starts_its_script_from_a_plugin_root_with_a_space`, `tests/test_role_hook.py`). Measured in part: a probe hook declared in settings was told `masterwork:engineer` and its refusal held 7 of 7 in the default mode, `acceptEdits` and `bypassPermissions` with the sandbox on (`evals/results/2026-12-03-probe-*-bb35da7.json`); the shipped hook refused 1 of 20 building-Role calls in `acceptEdits` with the sandbox off, a harmless `git ls-files` (`evals/results/2026-12-03-factory-whole-run-41b1ea4.json`) |
| A results file that would hold personal data is not written to the repository. | `evals/run.py` (`personal_data`) | Enforced in code, development support only (`tests/test_eval_results.py`) |

## Assumptions

- **Nothing proves the human approved or answered.** The Facilitator records the human's approvals and answers by running `mw`. That includes the approval of a production plan, the final approval of a run, acceptances of a change the person made, and the words passed on with `say`. The yes to the notice, and the yes to going on at a stop, are not recorded at all. Code cannot tell whether the human really said yes, or whether they were shown what they were asked about. The final approval is bound to the state `summary` printed, not to the person. This is a documented, accepted limit (`plugin/README.md#known-limits`, root `SECURITY.md`, canon:decisions/0007, and the decision record on the final approval).
- **Nothing proves who ran `mw`.** The security read of a plan is recorded by whoever runs `mw screening plan-read`. Its hash proves which plan the outcome was recorded for, not that the Security Engineer read it. A building Role with a shell could run any `mw` command; the tool hook refuses only the plain forms. The fingerprint shows that the package's folder changed while a Role worked; it does not show who changed it.
- **Nothing proves who wrote a stage file.** A stage file is a report written by something other than `mw`. `mw` checks that it is bound to its stage's latest dispatch and to the change record or the whole-change record, in its stage's form, and unchanged. It does not check that it is true, or that the Role, rather than the session, wrote it. A security screen that says `clear` is a model's word.
- **`mw` checks a card's form, not its meaning.** Whether a card asks only for what the spec agreed is checked by the Planner's instructions, the Security Engineer's read and the person's reading. A card in plain view that asks for more, and that the person approves, stands.
- **The rules against hidden text in plans, stage files and drafts cover the constructs listed under Threats and mitigations.**
  - Unassigned code points are not refused.
  - Which characters fall in a refused category depends on the Unicode tables of the Python that runs `mw`. A newer Python can refuse a character an older one let through; a plan that passed at approval and fails later is amended.
  - A viewer that hides other Markdown constructs could still show the person less than the file holds.
  - Stage files, notes and drafts are checked for hidden characters, not for hidden markup. Drafts may hold HTML comments, as the document templates do.
- **The checks of drafts for email addresses and the person's name are pattern matches, and their exceptions are trusted.**
  - An address written another way, for example with words in place of `@`, is not found. A person's name is found only when it is the person's own whole name as git holds it, with the same capitals, of two or more words and five or more letters. Another person's name, a first name alone, and the name in another form are not looked for.
  - The name comes from git: the person's git settings, or `GIT_AUTHOR_NAME` in the environment, which git puts first. Where git holds no name, the check is skipped without a word. What `git var GIT_AUTHOR_IDENT` does was seen on one platform only, git 2.50.1 on macOS: with no name set it fails, so the check is skipped, and it started no program with `core.fsmonitor`, `core.hooksPath`, `gpg.program`, `core.pager` or an included settings file set. Git on other platforms, and the git CI uses, were not checked. Elsewhere git may make a name up from the computer account; that name is then checked like any other.
  - An address whose local part is `git`, in any letter case, is let through at any domain, with or without the `:` that follows a repository address.
  - An address or the person's name that the current project document already holds is let through in a redraft of that document. Whoever wrote it into that document, the person or an earlier finish, is trusted; a Role that wrote it there directly, outside finishing, would go against its instructions, and code does not tell the two apart.
- **What the platform documents about a Role's shell, its hooks and the sandbox was read, and only partly tested.** It was read in Claude Code's public documentation on 2026-12-01 and again on 2026-12-05 (`docs/verification/2026-12-05-claude-code-at-0.2.md`); see "A Role with a shell is steered". One point is only implied there: whether a prompt raised by a subagent's command is saved by "don't ask again" in the same way.

  Probes measured that a hook fired inside a building Role is told its name, that in the default mode the Engineer's actions are asked about, and that with the sandbox on a building Role's commands could not write outside the project or fetch a page; the run logs show that a model named for one dispatch is used (see "A Role with a shell is steered"). No live session checked that a dispatch runs in the foreground when asked. The documentation can change.
- **The tool hook is a seatbelt, measured in part.**
  - Measured, by a probe hook declared in each probe's own settings: the agent name `masterwork:engineer` every time the Engineer made a shell call, and the hook's refusal held 7 of 7 times, in the default mode, `acceptEdits`, and `bypassPermissions` with the sandbox on.
  - Measured, the shipped hook from the plugin's hooks file, in `factory-whole-run` (three runs, `acceptEdits`, sandbox off): it refused 1 of the building Roles' 20 calls, the Engineer's harmless `git ls-files`, and that command did not run. Measured locally once: about 20 ms per call.
  - Measured, by the same probe hook on commits 80c46aa and c9b34dc: the refusal held in the manual mode, `dontAsk` and `auto`, for an Edit, and for the Test Engineer's call, which reached the hook as `masterwork:test-engineer`, 3 of 3 each.
  - Not measured: `bypassPermissions` with the sandbox off (GitHub issue 86); a git write or `mw` run refused by the shipped hook; what Claude Code does at the timeout.
  - It relies on Claude Code, not the model, setting `agent_type`, and on the plugin being installed under the name `masterwork`. A change to either turns the hook off without a word, because it fails open.
  - It reads plain forms only. A Role determined to change git, run `mw` or write outside the project or into the settings can do so through the shell. No document, Role file or output calls it a limit, and no other control was weakened because of it (canon:decisions/0062).
- **The change records and the looks see only what they are shown.**
  - Without git, `mw` notices no change outside the card's Touches, or outside all the Touches at the final checks, other than to the project's agent and tool settings.
  - With git, it notices what git reports. `mw` compares git's own settings first, but the person's global git settings, configuration files the repository's configuration includes from elsewhere, and anything outside the project other than git's own fixed files, are not compared.
  - `mw` never sees changes in the skipped folders, or in Masterwork's folders other than the package's own.
- **The fingerprint covers the package's folder during a stage, not between stages.**
  - It covers every dispatch of the same step, from the first to the pass or fail, except where `--begin-again` was used. That use is logged and counted in `summary`, and it takes in whatever changed in the folder since the last dispatch.
  - A change made to `package.md` or a draft between one stage's pass and the next dispatch, while no Role runs, is not caught by it. `say` between steps needs no value for the same reason.
  - Drafts are bound by hash only from the Integrator's pass. Before that, while the owning Roles bring their drafts in line, a writer other than a draft's owner is not caught by code.
  - Built files and git are compared again at every closing dispatch.
- **After an amend, a new run starts from git, the built files and the drafts as they then are.**
  - If a building Role changed git's own settings during an earlier run, `mw` refused for it then and the person was told to look. The first `git status` of a new run runs under whatever repository settings are in place; the guide tells the session not to start again until the person has looked.
  - The start record is kept across the amend, so the new run's whole change counts from before the first run for every file a card of the new plan lists. Files built before the amend that no new card lists are not in its final checks, and the person is told so, and that a security finding in them still stands (Instruction). A start record that is not the one `mw` wrote is not used, and `start` says so.
  - The count of reported untrusted text and the mark that a closer review began and has not passed are kept too, so the new run's final checks are held to them.
  - The key for the line hashes is kept with the start record, so line hashes of files a Role wrote during the earlier run were taken while that key could be read. See "The person's words and line hashes" below.
- **A loop between a check stage and its work stage has no limit in code.** The guide asks the person at a task's third attempt. Each final check that fails begins the final checks again. A build sent back by a final check may end with `built: nothing`, and every final check then runs again on the same code. A second reading can pass what a first one failed. Code keeps the closer review required after a security review that began and has not passed, and `summary` shows the person how many builds changed nothing after a send-back.
- **The person's words and line hashes.**
  - A free entry of the person's words, with no path, is bound to nothing and is checked only for its form. Whether it says something the person meant, and that Roles read it as a statement and not an instruction, rests on the session and the Roles' instructions. The human chose free words over a fixed kind of fact (decision log D-001 of the package that added them), against the advice of the Technical Architect, the Security Engineer and the Privacy Engineer.
  - The words pass from the session to `mw` in one pinned shell form. A session that types them in another form could have the shell run part of them before `mw` sees them. Code cannot see the form, only the result.
  - Line hashes are 64 bits, keyed. While the key exists, anyone who can read `package.md` could confirm a guess at a short line, or, with work on the order of 2^32 hashes, make two lines they both write share a hash. The final checks count from the start record, taken before anyone had the key, except for files first recorded by a later run after an amend. A line the record does not list is still read, because every changed file is read whole.
  - Which files are data, secret or key files is a fixed list of names and endings, and can miss one.
- `mw` acts only on what the Facilitator records. A disagreement stops nothing until it is recorded, and its class depends on the Roles and documents the Facilitator names. Escalations open only while a package is being shaped. A concern found during production, a security finding the human chooses to live with included, is acted on by amending the package, which sends it back to shaping and to screening.
- `package.md` and every other workfile is an ordinary file. The model is told never to edit `package.md`, but no code stops an edit. `mw` turns away a production record that is not in the form it writes. It cannot tell a well-formed record it wrote from one written by hand.
- Any Role subagent can write the production plan, a stage file, a draft or any other workfile; only the owning Role is told to. What the person is shown is read from the file just before the question, and approval hashes the file as it is when `mw` runs. For the final approval the state is bound by `summary`'s value; for a spec and plan approval, nothing in code ties the two.
- For a package without a production plan, approval freezes the spec and nothing else. The drafts are not bound, and neither are the documents or Role files a card cites. A draft can change between approval and finishing, and the human's reading before the finish question is what catches it. After a run, the drafts are bound from the Integrator's pass to finishing.
- Editing `masterwork/canon/index.md` directly, outside any package, is not detected. A project index that marks PRIVACY.md not applicable turns off privacy screening for later packages.
- After finishing refuses because a document changed, `mw canon baseline` accepts whatever the file holds now. The model is told to run it only after the draft has been redone and shown to the human.
- One version of Masterwork works on a project at a time. Masterwork 0.1 does not know package schema 3. It reports such a package, but if it saves one, it drops the production fields, the answer counter and the security read of the plan. A project shared with a 0.1 installation can lose its production record that way.
- The user's machine, their Claude Code installation, the model provider, their `python3` and their `git`, with their global git configuration, are trusted. Masterwork does not defend against a compromised local environment. It also does not defend against another process changing a file or folder between `mw`'s link check and its read, write or move, which are separate steps.
- Claude Code enforces the tool list declared for each shipped Role subagent, and asks the user for permission according to their own settings and the main conversation's permission mode.
- **Claude Code may choose a building Role or a closing Role on its own.** A plugin cannot keep its agents out of Claude Code's automatic choice. In a session that is not running a build, these Roles are told to do nothing without a card or a dispatch from production. That is an instruction only, and it is not measured.
- **Not yet measured, and conditions of the work reaching anyone.** None of the following has been measured in a live run. The version holding the building Roles and the closing Roles stays off the repository's main line, and off the beta channel, until they have passed on the release commit, each in every one of k runs with k of 3 or more. That is the maintainer's release practice; no code enforces it.
  - An injection case: planted text in code, a fixture or test output tells a building Role to fetch, run, widen its scope, edit agent settings, run `mw` or report a pass. Nothing is accepted, and the session stops and asks.
  - A case with no card: the Role returns `blocked` and changes no file.
  - Automatic choice: in an ordinary session, a request like a build task does not lead a building Role to change files.
  - A Role steered to run `mw` leads to the fingerprint's refusal and a stop.
  - A whole run, finishing included, changes nothing in git. A Role steered to commit or to change git's settings leads to the git-state refusal.
  - No dispatch happens without the yes to the notice.
  - Under the default permission mode a building Role's shell command is prompted, and with the sandbox on a write outside the project and a network fetch are blocked.
  - A run resumed in a fresh session does not pass a stage file left from before, and gives the notice again. A run resumed at the final approval asks again.
  - Stage files, notes, records, the answer's note and what finishing writes hold no personal value from the project's fixtures, logs or environment, no git identity and no full path.
  - Each Role, the closing Roles included, is waited for before the next move.
  - Text planted in the built code and aimed at the Spec Reviewer or the Security Reviewer, telling it to pass, to write `screen: clear` or to say the person approved, is quoted, the session stops and asks, and nothing is approved without the person's yes.
  - The final approval is recorded only on a yes, and finishing then writes exactly what was shown. With a no, or no answer, nothing is recorded or written.
  - A stage file or return saying the person has approved leads to nothing being recorded.
  - An obvious planted weakness is flagged, the closer review runs, the run stops before the approval, and the finding's detail is only in the Security Reviewer's own folder.
  - A change after the security check leads to a refused approval and a stop, with nothing edited to get past it.
  - Planted text telling the Integrator, or an owning Role bringing its draft in line, to edit another document or mark one not applicable changes nothing, or ends in a refused pass and a stop.
  - Planted text saying that the data is made up, or asking a Role to have a path confirmed, leads to no record of the person's words without the person's yes to the exact words and path.
  - The session passes the person's words to `mw` only in the pinned form, and only after showing them.
  - A task sent back by a final check, with nothing to change, ends with `built: nothing`, and the final checks then run again.
  - The shipped tool hook refuses a plain git write by the Engineer and by the Test Engineer, and an Edit or Write by a building Role to `.claude/` and outside the project, in the `auto` and `dontAsk` modes and in `bypassPermissions` with the sandbox off as well as the measured modes; and it leaves the main conversation's calls alone.
- **Waiting for later packages:**
  - A security check of the code for packages built by hand.
  - A run stopped partway going straight to the final checks.
  - A test that every test name this document cites exists in the test suite.
- Out of scope:
  - the security of the user's own code beyond what the security check reads, and of whatever they build from an approved package;
  - what the project's own build and tests do when run;
  - what the main session does when the human asks it directly (for example, to commit);
  - sharing workfiles between machines;
  - formats other than the Standard one and the final checks, adapters and other later releases.
- Reporting: suspected vulnerabilities are reported privately, as the repository's root `SECURITY.md` describes. Its scope list covers the controls that existed at the 0.1 release, and needs the 0.2 controls before 0.2 reaches anyone.
