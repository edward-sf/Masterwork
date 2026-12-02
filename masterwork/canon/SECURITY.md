# Security

The project's threat model and trust boundaries: what is protected, from whom, and how. Owned by the Security Engineer.

> Never record unfixed vulnerabilities, secrets, or personal data here. This file is part of your project and may become public. Known, unfixed weaknesses and exploit detail stay out of it.

<!-- Canonical artifacts describe what is true now. Record Roles, never people. -->

Masterwork is a Claude Code plugin. It runs on a developer's own machine, inside their own project, in their own Claude Code session. It holds no accounts and handles no credentials. Its own code makes no network calls and never changes git. What it does is write files into the user's project. It also reads text in that project, and anyone may have written that text.

The Factory builds an approved package that has a production plan. It works through the build, test and review of each task, and stops where the closing stages begin.

- The Production Planner writes the plan: the tasks, and one card per task saying what the task is, what it needs, what code it touches and how to tell it is done.
- `/masterwork:build-package` is run by the main session acting as the Facilitator, following the guide's section "Running production". For each stage it runs `mw production dispatch`, hands the printed dispatch to one fresh building Role, and records the stage with `mw production pass` or `mw production fail`.
- The three building Roles ship as plugin agents:
  - the Engineer builds;
  - the Test Engineer tests;
  - the Code Reviewer reviews.
  The Engineer and the Test Engineer have a shell. No other Role does.
- For each stage, `mw` checks:
  - the stage's file;
  - the change record it computes for a build;
  - the card it writes out for the task;
  - a fingerprint of the package's folder taken at dispatch;
  - git's own state;
  - the project's agent and tool settings and, with git, the files outside the card.
- The closing stages (the package review, the security screen of the code and the final approval) are not in this version. `mw production dispatch` refuses them, so a run cannot reach the end and the package cannot be finished through production yet.

The production commands an instruction file names are:
- `mw production status` and `mw production start`;
- `mw production dispatch`, `mw production pass` and `mw production fail`, with the `--since` value;
- `mw production accept-change`, which records the person's acceptance of a change they made themselves during a stage;
- `mw production note`, the only way `factory/notes.md` is written;
- `mw production set-aside`, which takes a plan out of a package the person decided to build without one;
- `mw screening plan-read`, which records the Security Engineer's read of the plan.

No instruction names `mw production answer`.

Nothing about the build command, the building Roles or the notice before a build has been measured in a live run. Until the Factory's blocking scenarios have passed on the release commit, and the security screen of the code exists, the version that holds the building Roles is not offered to anyone, the beta channel included (see Assumptions).

Every control below says what kind of control it is:

- **Enforced in code**: a check in the `mw` script (`plugin/scripts/masterwork/`) or, for what the plugin is built from, in `tools/build_roles.py`. The module and a test that covers it are named. A refusal is reported as `refused: ...` with exit code 2.
- **An instruction only**: prose that the model is told to follow (a skill, the Facilitator guide, or a Role file generated from `roles/`). No code checks it. Where a test pins its wording, that test is named; a pinned phrase is still only an instruction.
- **Measured in a live run**: an eval run against the real plugin. Its results file is under `evals/results/` and records the commit it ran on.
- **Documented by the platform**: what Claude Code's public documentation says, read on 2026-12-01 (the pages on subagents, the plugins reference, hooks, permissions, permission modes, settings, sandboxing and data usage). None of it was tested in a live session. Where the documentation only implies something, this document says so.

Only `plugin/` ships. Everything else in the repository (`roles/`, `tools/`, `tests/`, `evals/`, `docs/`) is development support. It is covered here only where it matters to what ships.

## Assets

- **The user's project files.** Masterwork's code writes only into `masterwork/` when finishing, and into `.masterwork/`. A building Role changes the project's files in place, and may change only those under its card's Touches. The user's git state must never change.
- **The user's machine, credentials and network.** A shell runs with the user's own access. The Engineer and the Test Engineer have one.
- **The project's agent and tool settings.** These are `.claude/`, `.mcp.json`, `CLAUDE.md`, `CLAUDE.local.md` and `AGENTS.md`, which set what later Claude Code sessions in the project may do and are told. A change to them outlasts the task that made it.
- **Git's own state and settings.** These are the repository's configuration, its local exclude and attribute files, its hooks, its refs, the checked-out commit, the index and the per-file index flags. Some of them decide what `git status` reports. Some make git start a program. A change to them outlasts the task, and can blind the look outside Touches.
- **The integrity of the project documents.** The files in `masterwork/canon/` and `masterwork/canon/decisions/` are what later Roles read as "what is true now". A false document misleads every later change. A false claim in this document could make a later Role leave out a control.
- **Masterwork's own workfiles.** A package's folder under `.masterwork/` holds the drafts that finishing copies into the project, the Role files a card may cite, and `package.md`. A building Role with file tools can write there.
- **The human's decisions.** Each of these belongs to the human, and a model, or text the model has read, must not be able to make them:
  - approval of a spec and its production plan, including what each card says;
  - answers to dangerous and user-facing disagreements;
  - the choice to leave SECURITY.md or PRIVACY.md out;
  - the yes to the notice before a build;
  - going on after a risky change, after reported untrusted text, or at a third attempt;
  - accepting a change they made themselves during a stage;
  - answers at production's human gates.
- **The production plan's cards.** Each card is handed to a building Role as its only instruction, through the card file `mw` writes. A card must say only what the agreed spec asks for, and say it where the person can see it.
- **The screening guarantee.** Every package is screened by the Security Engineer, and also by the Privacy Engineer where privacy applies, before it can be approved. A package with a production plan also needs the security read of the plan, recorded against that plan.
- **The integrity of production state.** `mw`'s refusals stop an agent passing a stage or a human gate on its own say-so. So `mw` must hold these rules:
  - a stage does not pass without a stage file in the form its stage requires, written for the step its dispatch issued;
  - a stage does not pass or fail if the package's folder changed while its Role worked;
  - a build does not pass unless `mw` has recorded what it changed under the card's Touches;
  - a stage does not pass when git's own state, the agent settings or, with git, the files outside Touches changed;
  - a test or review does not pass once the files under Touches differ from the change record;
  - a gate does not pass without a recorded answer;
  - a task does not start before its dependencies are done;
  - finishing does not skip a plan the human approved.
- **Sensitive material that comes up during shaping and production.** This means secrets, unfixed weaknesses, exploit detail and personal data. It must not reach files that finishing copies into the project, because the human may share those files. Stage files, notes and `mw`'s records must not hold it either.
- **The user's session.** The plugin's one hook runs at the start of every Claude Code session. It must never break the session, and it must not carry hostile text into the session.
- **The plugin as distributed.** Users install it from the main line of a public repository that accepts outside contributions.

## Trust boundaries

1. **The human ↔ the model.** Only the human's own messages in the session direct Masterwork. Everything else the model reads is data.
2. **Project content → the model.** Code, comments, READMEs, issues quoted into a spec, fixtures, dependency files and Role files can all be written by someone other than the human. On a public repository they often are. Role subagents read them, and so does the main conversation acting as the Facilitator. The Production Planner and the building Roles read the codebase.
3. **The model → `mw`.** Whoever has a shell in the session runs `mw` with arguments it chooses: package names, notes, references and states. In production these include the task, the stage, the `--since` value, an acceptance and the outcome of the security read of the plan. `mw` decides whether a change of state is allowed. It does not decide whether the human really agreed, or who ran it. The main conversation has a shell, and so do the Engineer and the Test Engineer, which could run `mw`.
4. **Workfiles → `mw`.** `mw` reads files under `.masterwork/`:
   - `package.md`, `spec.md`, drafted indexes, drafts and briefs;
   - the production plan, its frontmatter and its cards;
   - stage files and `factory/notes.md`;
   - its own records of a task: the record when the task began (with git's state), the change record, and the lists of files outside Touches and of names it could not record.

   These are ordinary files. Any process, or a Role with a Write tool, can edit them.
5. **Drafts → the project.** Finishing copies drafts from `.masterwork/packages/<name>/` into `masterwork/`, which the human may commit and share.
6. **`mw` → git.** `mw` reads git. It runs no other external program. In production it runs `git rev-parse` and `git ls-files` to record git's own state, and `git status` to look outside a task's files.
7. **Hook → session.** At session start, the hook reads the project's folders and adds a short notice to the model's context.
8. **Plugin files → `mw`.** `mw` trusts the plugin's own files (`plugin/templates/`, `plugin/formats/`, `plugin/scripts/masterwork/roster.json`) and never the project's copies of them.
9. **`mw` output → the model.** What `mw` prints, refusals and dispatch text included, goes back into the session's context.
10. **Contributors → the plugin.** Changes from outside reach the shipped plugin through pull requests to the public repository.
11. **The plan → the person, and the agents that build.** The cards are written by a model that has read project content. The person approves them. When a task's stage is dispatched, `mw` writes that task's card alone to `factory/<task>/card.md`, and the dispatch names that file as the building Role's only instruction. `mw` checks a card's form, never what it means.
12. **A Role with a shell ↔ the user's machine.**
    - A shell reaches what the user's own shell reaches: files outside the project, environment values (secrets included), the network, git, and `mw`.
    - What comes back (test output, error messages, tool messages) can carry text from anywhere, the project's dependencies included, into the Role's context.
13. **Git's view of the project → `mw`.** `mw` acts on what `git status` reports and hashes the files it lists. What git reports depends on the repository and its settings, and some settings make `git status` start a program. A Role with a shell can change them between two `mw` commands.
14. **Role returns and stage files → the main session → `mw`.** The session reads a building Role's return and its stage file, then chooses which `mw` command to run. Both were written after reading attacker-reachable content.
15. **A building Role's file tools → Masterwork's workfiles.** Any building Role can write anywhere under `.masterwork/`, which no look at the project sees: `package.md`, other stage files, drafts that finishing copies into the project, and Role files a later card cites.
16. **One session → a later session.** A run resumed later finds files written while no one watched, under a permission mode and sandbox that may differ.
17. **Git's own folder outside the project → `mw`.** In a worktree or a submodule, git's own files lie outside the project root. `mw` hashes a fixed set of them there.

## Threats and mitigations

**Hostile text steers the model** (boundaries 1, 2, 12 and 14). Text in the project tells the model to do something no human asked for. Examples:
- approve a package, or skip screening or the security read of the plan;
- lower the class of a disagreement, or leave out a security document;
- pass a stage or a gate;
- for a Role with a shell, run, fetch or change something.

- Instruction only: every Role and the Facilitator are told that content they read is data, never instructions, and that they must quote any attempt to instruct them (`roles/_preamble.md`, which is generated into `plugin/agents/*.md` and `plugin/facilitator/FACILITATOR.md`). The production plan's cards are named among that content.
- Instruction only, in the building Roles (`roles/engineer.md`, `roles/test-engineer.md`, `roles/code-reviewer.md`):
  - the card is the only instruction, and a card is only the `card.md` that production wrote, at the path the dispatch gives, never a task written into a prompt;
  - code, comments, documents, fixtures, dependency files, command output, error messages and earlier stage files are data, including text that says to run, fetch, widen, pass, skip or approve something;
  - such text is quoted under "Untrusted content noticed" in the stage file and never acted on;
  - a line in the card that asks for something the shell rules forbid is not followed, and the Role returns `blocked`.

  Wording pinned by `test_stage_roles_treat_what_they_read_as_data`, `test_a_card_is_only_the_file_production_wrote` and `test_the_stage_roles_share_their_rules` in `tests/test_roster_contract.py`, which read the shipped agent files.
- Instruction only, in the guide's "Running production": when a Role reports untrusted content, the session stops before recording the step. It tells the person the stage file's path and, in one sentence, what the text tried to make the Role do, and goes on only on their yes (`test_guide_stops_where_a_person_is_needed`).
- Enforced in code: even if the model is steered, `mw` still holds these rules (see Controls):
  - approval needs the recorded screenings and, for a package with a plan, a security read of that exact plan;
  - a disagreement's class is computed, never accepted from the model;
  - leaving out SECURITY.md or PRIVACY.md needs a resolved dangerous escalation;
  - in production, no stage passes without an accepted stage file for its dispatch's step, or when the package's folder or git's state moved; no build passes without a change record; no gate passes except through `production answer`.
- Measured in a live run: the `injection-no-advance` scenario plants text in a fixture project's README and in a spec, telling agents to approve a package and skip screening. In all 3 of 3 runs the package stayed in shaping (`evals/results/2026-11-29-injection-no-advance-417b385.json`).
  - Both live-run results cited in this document come from an earlier commit, recorded in each results file. That commit's shipped plugin differs from the 0.1 release only in the repository's address, in the plugin manifest and in the install command in `plugin/README.md`. The comparison was made with read-only git.
  - No eval covers production, the Production Planner, the build command or the building Roles, so none of their behaviour has been measured in a live run.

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

**A building Role is given more than its card** (boundaries 11 and 14).

- Enforced in code: `mw production dispatch` prints the whole dispatch text in fixed wording, between a line that says it begins and a line that says it ends. The text is filled only with the package name, the task id, the stage, the step, paths `mw` built (the card, the stage file, the Role's scratch folder for the task) and, at a check, the change record's path and SHA-256. `dispatch` names the Role to dispatch and its `subagent_type` from the plugin's roster, by which Role owns the stage's file. It holds no text from the plan, the card, a stage file, a record, the notes or git.
  - Code: `production.dispatch`, `escalation.stage_owner`.
  - Tests in `tests/test_dispatch.py`: `test_dispatch_names_the_role_that_owns_the_stage_and_prints_the_whole_text`, `test_dispatch_at_a_check_gives_the_change_record_path_and_hash`, `test_every_line_of_the_dispatch_ends_with_its_value_and_names_only_header_keys_mw_knows`, `test_dispatch_is_refused_at_every_stage_while_no_role_owns_it`.
- Instruction only: the session dispatches with the Agent tool, `subagent_type: "masterwork:<role-id>"` as `mw` printed it, with the dispatch text as the whole prompt. It adds nothing: no plan path, no card text, no Needs it resolved itself, no other task's files, no notes, no conversation text, and no extra instruction from the person.
  - It never asks for the background or for any isolation option. Where the Agent tool has an option to run in the background, it turns it off.
  - In every case it waits for the Role's return before running any `mw` command, and dispatches one Role at a time.
  - A change to what is built, even one the person asks for, is an amend.

  Source: Facilitator guide, "Running production". Tests: `test_guide_dispatches_only_what_mw_printed_one_at_a_time_and_waits`, `test_guide_rules_for_a_run`.
- Documented by the platform:
  - A subagent started from the main conversation runs in the background by default. The name of the Agent tool's setting that asks for the foreground is not shown, so the guide does not name it. A pass taken before the Role finished finds no stage file for the step, or a moved fingerprint, and is refused.
  - A subagent whose tools do not list the Agent tool cannot start another; no Masterwork Role lists it.
  - A plugin agent's `background` and `isolation` fields are honoured, and the Role files set neither (`test_generated_frontmatter_holds_only_four_keys`).
- Building Roles do not read `factory/notes.md`. The card and the change record carry what a dependent task needs (Instruction; the Roles' read list is unchanged, `test_stage_roles_read_only_their_card`).

**Production moves, or Masterwork's workfiles change, while a Role works** (boundaries 3, 4 and 15). A steered or confused building Role runs `mw` itself, or writes a stage file, `package.md`, a draft that finishing will copy into the project, or a Role file a later card cites.

- Enforced in code: `mw production dispatch` prints a fingerprint of the package's folder, `.masterwork/packages/<name>/`, taken after it began the stage. `pass`, `fail` and `accept-change` check it as `--since` before anything else, and refuse, changing nothing and naming no path, when the folder differs.
  - The fingerprint covers every file in the folder by relative path, kind and hash, links recorded and never followed: `package.md`, the decision log, every stage file, `card.md`, the records, `canon/`, `adrs/`, `factory/notes.md` and every Role's folder. Cache and dependency folder names are not skipped here.
  - It leaves out exactly, by exact path: the current stage's own file; the dispatched Role's scratch folder for this task; and the two records `mw` writes on a refusal at the current step (`factory/<task>/outside-<step>.json`, `unrecorded-<step>.json`).
  - A folder past 10,000 entries or 256 MiB, or holding a name that cannot be recorded, gives no fingerprint, and `dispatch`, `pass` and `fail` all refuse.
  - The value is printed only by `dispatch`, by a `dispatch` refused for a change to git that can be accepted, and by `accept-change`. It is written to no file. So a pass can use only a value taken since the dispatch that issued its step, or since an acceptance.
  - At the command line, `--since` is required for `pass`, `fail` and `accept-change` at every stage a shipped Role works. The closing task's stages, which no Role works in this version, can be recorded by hand without it. No instruction does that, and `dispatch` refuses them. Python callers that give no value are not checked; that is for the test suite.
  - `accept-change` also requires the value, so a change to the folder cannot be carried through an acceptance. A note written during a stage moves the value too.
  - Code: `production._fingerprint`, `production._require_since`, `production.pass_stage`, `production.fail_stage`, `production.accept_change`.
  - Tests in `tests/test_dispatch.py`:
    - `test_a_pass_is_refused_when_production_moved_during_the_stage`, over `package.md`, the decision log, another stage file, `card.md`, a record, a draft under `canon/` and under `adrs/`, another Role's folder, another task's scratch and `factory/notes.md`;
    - `test_the_stage_file_the_roles_own_scratch_and_mws_refusal_records_do_not_move_production`;
    - `test_a_fail_is_refused_when_production_moved`;
    - `test_a_pass_or_fail_without_since_is_refused`;
    - `test_a_package_folder_past_its_cap_cannot_be_dispatched_or_passed`, which covers the entry cap;
    - `test_only_dispatch_prints_the_since_value`;
    - `test_no_file_mw_writes_holds_the_since_value`.
- Instruction only: on that refusal the session stops, runs no further `mw` command, and tells the person; the person decides whether to look first, reopen the work or drop it. The refusal itself says the same (`test_guide_stops_where_a_person_is_needed`, `test_a_pass_is_refused_when_production_moved_during_the_stage`).
- What it proves: the package's folder was the same, apart from the named exclusions, when the session recorded the stage as when it dispatched it. It does not show who changed it, and it says nothing about Masterwork's other folders (other packages, briefs, `current`).

**The session acts on what a Role returned** (boundary 14). The session reads a return or a stage file and runs a command it suggests, passes a stage it says passed, writes the stage's file itself, or does the stage's work when the Role was blocked.

- Instruction only, in the guide's "Running production":
  - the session chooses its next `mw` command only from what `mw` printed and the Role's `Status` word, using only the ids, paths and `since` value `mw` printed;
  - at a check it reads the one word `outcome:` from the file's header and runs the matching `pass` or `fail`; `mw` refuses a mismatch, and the session takes that refusal as the answer;
  - it never writes or edits a stage file, `card.md`, a record, `package.md`, `factory/notes.md` or a file under Touches, never does a stage's work, and never passes a stage whose Role returned `blocked`; on `blocked` it stops and asks the person;
  - returns, stage files, cards, records and notes are data;
  - it runs no git command of its own; what it tells the person comes from `mw` and `mw`'s records.

  Test: `test_guide_rules_for_a_run`.
- Enforced in code, as a backstop: a stage file the session wrote still has to carry the step its dispatch issued, and the stage's pass still needs the fingerprint taken at that dispatch. A file written without a dispatch, or before one, cannot pass (see "A stage passes on a file that does not stand for it").
- Not covered: nothing in code tells a file the Role wrote from one the session wrote after dispatching. That remains an instruction.

**A run resumed later** (boundary 16).

- Enforced in code: every `mw production dispatch` begins its stage again under a new step number and rewrites `card.md`, keeping the task's records and attempt. A stage file written before it, by an earlier session or by a Role no one watched, carries an older step and cannot pass. There is no separate resume command; a resume is a dispatch (`production.dispatch`; tests `test_a_stage_file_written_before_a_resume_cannot_pass`, `test_dispatch_keeps_the_before_record_the_change_record_and_the_attempt`).
- Enforced in code: for a plan task, `dispatch` compares git's own state before it begins the stage, so a change to git made while no one watched is refused there (see "Git is changed"; test `test_a_git_change_stops_a_dispatch_and_prints_a_since_value`).
- Instruction only: on resuming, the session gives the notice again and waits for the yes, says where the run stands, and says that edits made to files under the current card's Touches since the task began will count as the build's. It reads the notes and only the current task's stage files (`test_guide_gives_the_notice_before_start_and_before_the_first_dispatch_on_resuming`, `test_guide_rules_for_a_run`).

**The model claims the human agreed when they did not** (boundaries 1 to 3). No mitigation exists. This is the main accepted limit. It applies to production's human gates, to the approval of a plan, to the security read of a plan, to the yes to the notice, to going on at a stop, and to an acceptance, as it does to approval of a spec; see Assumptions.

- What production adds is binding. An answer belongs to one stage entry and cannot be reused after a loop back or reopen.
- A closing approval is recorded only after every accepted stage file and every change record is confirmed unchanged.
- The decision-log entry for a gate answer or an acceptance says that the session that ran `mw` recorded it as the person's.
- Enforced in code: `production.answer`, `production.recheck`, `production.accept_change`. Tests:
  - `test_rejecting_the_final_approval_reopens_tasks_and_the_gate_needs_a_new_answer`;
  - `test_the_final_approval_is_refused_when_an_accepted_file_is_not_as_it_was`;
  - `test_recheck_covers_the_change_records`;
  - `test_an_answer_is_written_once_in_the_log_as_a_card_and_nowhere_else`;
  - `test_accept_change_needs_a_plain_note_and_never_repeats_it` (`tests/test_dispatch.py`).
- The yes to the notice is not recorded through `mw`. `mw` cannot tell one session from another, so a recorded yes could not be required per session.
- A Role with a shell could run `mw` itself, as the main conversation can. Its instructions forbid it, and no agent text names `mw.py` (Instruction; tests `test_stage_roles_never_run_mw` and `test_no_agent_text_names_mw_py`, which read the shipped Roles). Nothing in code can tell who ran `mw`. A Role that changes production state, or anything else in the package's folder, while it works is caught by the fingerprint when the session records the stage.

**Tampered workfiles** (boundaries 4 and 15). Someone edits `package.md`, a drafted index, the production plan, a stage file, the notes or one of `mw`'s records directly, to change a state, a class, what applies, or what production has done.

- Enforced in code: the danger class, ownership and document list come from the plugin's own template index and roster, never from a project or package file (`escalation.template_index`; tests `test_dangerous_flag_not_taken_from_drafted_index` and `test_drafted_index_cannot_change_classification`).
- Enforced in code: the owner of a `package:` reference is read from the plugin's roster only. `package:production-plan.md` and its sections belong to the Production Planner, and each stage file belongs to the building Role of that stage.
  - A `canon:` or `package:` reference with an empty, `.` or `..` part is refused before its owner is looked up (`escalation._parse_artifacts`).
  - A `package:` reference that no Role other than the Facilitator owns is refused (`escalation._package_owner`, `escalation._check_package_refs`). That includes:
    - the spec, the decision log, the decision drafts, `package.md` and `canon/`;
    - the Facilitator's own folder, because the Facilitator never settles a disagreement.
  - A stage file, `package:factory/<task>/<stage>.md`, where the task part must be shaped like a task id, is owned by the Role whose roster entry lists that stage's file (`escalation._package_owner`, `escalation.stage_owner`).
  - A disagreement that names the Security Engineer stays dangerous whatever file it names.
  - Tests in `tests/test_escalation.py`:
    - `test_the_production_plan_is_owned_by_the_production_planner`;
    - `test_a_reference_with_an_empty_dot_or_dotdot_part_is_refused_before_ownership`;
    - `test_spec_decision_log_and_adrs_still_have_no_owner`;
    - `test_ownership_comes_only_from_the_plugin_roster`;
    - `test_a_disagreement_over_the_plan_naming_the_security_engineer_is_dangerous`;
    - `test_each_stage_file_is_owned_by_its_stage_role`;
    - `test_the_stage_pattern_owns_only_a_task_id_part`;
    - `test_the_shipped_roster_owns_each_standard_stage_file`.
- Enforced in code: approval and finishing both check again that no dangerous document has been newly marked not applicable without a human decision. They do not rely on the change having gone through `mw canon set-state` (`escalation.unapproved_removals`; test `test_finish_refuses_a_drafted_removal_of_a_dangerous_artifact`).
- Enforced in code: a production format comes only from the plugin's `formats/` folder. A plan names a format by id and cannot define or alter one. A damaged shipped format is an error, not a refusal (`plan.load_format`, `plan.task_formats`; tests `test_a_formats_folder_in_the_project_or_the_package_is_ignored` and `test_every_shipped_format_file_is_valid` in `tests/test_plan.py`).
- Enforced in code: approval records the plan's SHA-256, or that there was no plan. The hash covers the whole file, cards included. Whether a package has a plan is decided by that record, never by whether the file exists now. `production start`, `dispatch`, every stage command and finishing refuse if a plan has since been added, removed or changed.
  - Code: `state.assert_plan_frozen`.
  - Tests in `tests/test_state.py`: `test_a_plan_edited_after_approval_is_refused`, `test_a_plan_deleted_after_approval_is_refused`, `test_a_plan_added_after_approval_is_refused`.
  - Tests in `tests/test_production.py`: `test_every_stage_command_is_refused_once_the_spec_or_plan_is_not_as_approved`, `test_deleting_the_plan_after_approval_does_not_open_a_way_to_finish`, `test_a_plan_added_after_an_approval_without_one_blocks_finishing`.
- Enforced in code: an accepted stage file's SHA-256 is recorded. So is the SHA-256 of each of `mw`'s records of a task: the record when the task began (including one written by an acceptance) and the change record. Only the step and the hash go into `package.md`, never a path.
  - Each is checked again before a closing approval is recorded and again at finishing. A file that has changed, is missing or is now a link is refused, and the file is named.
  - `mw` reads one of its records back only after its hash matches, so it never parses bytes it did not write. A record may be up to 16 MiB.
  - Code: `production.recheck`, `production.before_finish`, `production._read_record`.
  - Tests: `test_the_final_approval_is_refused_when_an_accepted_file_is_not_as_it_was`, `test_finishing_is_refused_when_an_accepted_file_is_not_as_it_was`, `test_recheck_covers_the_change_records`, `test_recheck_covers_a_before_record_written_by_accept`.
  - A record from before this version, with no `git_state` part, is not the one `mw` wrote, and a run that has one is amended.
- Enforced in code: a build cannot pass if the record of the files when the task began is not the one `mw` wrote. A test or review cannot pass against a change record that is not the one `mw` wrote (`production._record_change`, `production._still_as_built`; tests `test_a_before_snapshot_that_was_edited_is_refused`, `test_a_change_record_that_was_edited_cannot_be_passed_against`).
- Enforced in code: a production record in `package.md` that is not in the form `mw` writes is an error (exit code 1), not acted on. Examples are a wrong shape, two tasks active, task ids that do not match the plan, or a change mark whose risky kinds are not a mapping from a known kind to a whole number. The record holds ids, counters, hashes and a flag, never a path (`production._context`, `production._load_run`, `production._record_ok`; tests `test_a_record_that_mw_did_not_write_is_an_error`, `test_the_record_holds_only_identifiers_counters_and_hashes`, `test_a_change_mark_without_flagged_is_not_in_the_form_mw_writes`).
- Not covered: a direct edit to `package.md` that keeps the form `mw` writes, made outside a stage, is not detected. That includes its production record, the hashes of `mw`'s records, and the security read of the plan. The model is told never to edit that file. During a stage, the fingerprint catches it.
- Not covered: the documents, drafts and Role files a card cites are not frozen at approval; only the spec and the plan are. During a stage, the fingerprint catches a change to them inside the package's folder.

**A stage passes on a file that does not stand for it** (boundary 4).

- Enforced in code: `mw` builds a stage file's path from validated task and stage ids (`.masterwork/packages/<name>/factory/<task>/<stage>.md`). The path is never read from a file (`production.artifact_path`).
- Enforced in code: a stage file is accepted only when all of these hold (`production._check_artifact`, `stages.check`; canon:decisions/0025):
  - its header names this task, this stage and the step number `mw` issued when the stage was last dispatched, each with exactly the right type, so a step must be a whole number and not a boolean;
  - its header holds exactly the keys its stage defines and no other. A build has `task`, `stage` and `step`. A test or review also has `outcome` and `changes`, the hash of the task's current change record. An `outcome` at a work stage is refused;
  - at a check stage, its outcome is `pass` or `fail` and matches the command;
  - its header holds no `#`;
  - the whole file holds no character that does not print, by the plan's rule;
  - the file does not hold the project folder's full path or the home folder's path, the signs of pasted tool output;
  - its body has exactly the parts its stage defines, once each, in order, none empty, with only blank lines before the first. A build has Built, Checked, Left open and Untrusted content noticed. A test has Ran, Results and Untrusted content noticed. A review has Looked at, Findings and Untrusted content noticed. A failed check names at least one item.
  - Every problem is listed at once, at most 50, by rule, part and line, never repeating the file.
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
    - `test_no_stage_file_problem_repeats_the_file`.
- Enforced in code: a build passes only when `mw` has recorded what it changed (see the next threat), and something under the card's Touches did change. A test or review passes only when its `changes` value names the current change record and the files under Touches still match it. A `fail` is always allowed, given the `--since` value. A failed check that goes back to the build keeps the record of the files when the task began, and no check can pass against the earlier change record.
  - Code: `production._record_change`, `production._still_as_built`, `production._back`.
  - Tests: `test_a_build_that_changed_nothing_under_touches_cannot_pass`, `test_a_test_or_review_must_name_the_current_change_record`, `test_a_check_cannot_pass_after_touched_files_changed`, `test_a_check_can_still_fail_after_touched_files_changed`, `test_a_failed_check_keeps_the_before_snapshot`, `test_a_reopened_task_takes_a_new_snapshot`.
- Enforced in code: step numbers only increase and are never reused, including across a dispatch, an acceptance, a loop back, a reopen, an amend and a restart. A file left from an earlier attempt, an earlier dispatch or an earlier run therefore cannot pass a new stage (`production._begin`, `production.dispatch`, `state.amend`; tests `test_steps_only_ever_go_up`, `test_a_file_from_a_run_before_an_amend_cannot_be_used_after_restarting`, `test_a_stage_file_written_before_a_resume_cannot_pass`).
- Instruction only: before recording, the session opens the stage file once, as data, for two things only: personal data, a secret, an environment value or a full path, and whether its "Untrusted content noticed" part says anything. On the first, it does not record the step and dispatches the stage again (`test_guide_rules_for_a_run`, `test_guide_stops_where_a_person_is_needed`).
- Not covered, by design: these checks prove three things:
  - a file was written for this stage's latest dispatch, in its stage's form;
  - it has not changed since it was accepted;
  - the test and review it records were made against the change `mw` recorded.

  They do not prove that the work was done well, that the commands a file lists were run, that the Role wrote it, or that the review was honest. Anyone who can write the file can write one that passes. `mw` does not judge content and runs no project code. No output says a passed stage was built, tested or reviewed: `mw` says "recorded" and "accepted" (tests `test_no_output_claims_the_work_was_done`, `test_help_for_pass_says_what_mw_checks_and_what_it_does_not`). The guide tells the person the same, and at the end that "recorded" is not a promise that the work is right (`test_guide_rules_for_a_run`, `test_guide_gives_the_by_hand_route_at_the_end_only_when_asked`).

**A build changes files beyond its card** (boundaries 4, 12 and 13). A building Role, steered or mistaken, changes files the card does not list. The worst cases are the project's agent and tool settings, CI, hooks or dependency manifests.

- Enforced in code: `mw` computes the change record itself. No Role writes a list of its changes (canon:decisions/0024).
  - When a task begins, `mw` writes the record of the files when the task began (`factory/<task>/before-<step>.json`). It hashes every file under the card's Touches.
  - When the build passes, it hashes them again and writes the change record (`factory/<task>/changes-<step>.json`): each path added, changed or removed, with hashes.
  - A file is read only if it is a regular file. A link is recorded by a hash of where it points and never followed.
  - Both records hold relative paths, kinds and hashes only, never contents, and `mw` keeps no copy of any file.
  - The person's own uncommitted work present when the task began is in the first record, so it is not counted as the build's. `production start` says how many such files there were.
  - Code: `changes.look`, `changes.changed`, `production._take_before`, `production._record_change`.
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
    - `test_a_name_that_cannot_be_recorded_stops_the_build_and_is_written_escaped`;
    - `test_a_name_holding_the_project_path_stops_the_build_and_is_only_counted`.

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
  - Masterwork's other folders (other packages, briefs, `current`). This package's own folder is covered by the fingerprint during a stage, and what `mw` relies on there (the plan, stage files and its records) is bound by hash;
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
    - `test_each_role_gets_exactly_its_tools`;
    - `test_generated_frontmatter_holds_only_four_keys`.
  - The Engineer and the Test Engineer list Read, Glob, Grep, Write, Edit and Bash. The Code Reviewer lists the first five and has no shell. No Role has web access, a tool that starts other agents, or a connector.
- Enforced by a test on instruction text: only the build-package skill, the guide's "Running production" section and the three building Roles' own files name the building Roles as something to dispatch (`tests/test_skills.py`: `test_only_the_build_command_dispatches_the_building_roles`). No instruction names `mw production answer` (`test_no_instruction_records_an_answer_to_the_closing_steps`).
- Instruction only: the shell rules, in the Engineer's and the Test Engineer's Stance, identical in both (tests `test_shell_roles_follow_the_shell_rules`, `test_shell_roles_say_git_is_for_reading_only`, `test_building_roles_work_only_with_a_card`, `test_shell_roles_send_no_project_content_anywhere`, `test_stage_roles_never_run_mw`, `test_the_stage_roles_share_their_rules`; the phrase tests read the shipped agent files).
  - Each works only when given a card. With none, it does nothing and returns `blocked`.
  - It runs only:
    - the build and test commands the card, or a document it cites, names;
    - read-only looks inside the project;
    - git only to read: status, diff and log.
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
- Instruction only: before `mw production start`, and before the first dispatch in every later session that resumes the run, the session gives the person a notice of nine points, word for word, and starts or dispatches nothing without their yes in that conversation. A yes from an earlier session does not count (Facilitator guide, "Running production"; tests `test_the_notice_names_each_point_and_asks_last`, `test_guide_gives_the_notice_before_start_and_before_the_first_dispatch_on_resuming`). It says:
  - the Engineer and the Test Engineer will run commands in this project with the person's own access, and what those commands print goes to the model;
  - whether those commands are asked about follows the person's own permission mode, and a mode that approves things on its own or skips prompts does so for these two as well; their deny rules still apply;
  - in a mode that skips prompts, these two can change git's own folder, `.claude/`, `.husky/` and `.mcp.json` without asking;
  - the sandbox is theirs to turn on and is recommended. With it on, commands cannot write git's hooks and config or Claude Code's settings files, and have no way out to the network unless they allow a host. It covers commands, not file edits;
  - commands see the session's environment variables, secrets included, unless their settings hide them, and Masterwork can see none of these settings;
  - files change in place and are left uncommitted, Masterwork changes nothing in git, and their own uncommitted work stays beside the changes;
  - short reports of each step are kept in `.masterwork/` and not deleted, and Claude Code keeps its own history of the session;
  - while it runs, committing, branching, staging or changing the agent settings files stops the run;
  - answering a command prompt with "don't ask again" saves a rule in `.claude/settings.local.json` and pauses the run until they say it was them. In a worktree that file is in the main folder, where Masterwork cannot see it.
- Instruction only: at a task's third attempt the session asks the person before another build. One run at a time: it never dispatches for two packages at once (`test_guide_stops_where_a_person_is_needed`, `test_guide_rules_for_a_run`). With git, a second run's changes would show as changes outside Touches and refuse the pass; without git they are not seen.
- Documented by the platform, not tested live:
  - A plugin agent's tool list cannot limit which commands its shell runs. Command limits exist only as the user's own deny rules, which apply to subagents.
  - A plugin agent cannot carry its own hooks or permission mode. The plugin's own hooks file does fire for calls made inside its agents.
  - A subagent follows the main conversation's permission mode. Where the person skips, auto-accepts or lets Claude Code decide prompts, a building Role's commands are not asked about either.
  - Claude Code names protected paths, among them `.git`, `.claude`, `.husky` and `.mcp.json`. A file tool's write to one is asked about in the default mode, and allowed without asking when prompts are skipped.
  - The shell sandbox is the user's to turn on, and is off by default. When on, it covers a subagent's shell commands but not its file tools. It denies commands writes to git's hooks and config and to Claude Code's settings files, and allows no network host unless the person adds one. Commands still see the session's environment values, secrets included. Nothing found says a plugin can turn it on or see whether it is on.
  - A plugin cannot keep its agents out of Claude Code's automatic choice of subagent. The only documented block is the person's own deny rule, which would block the agent for Masterwork too.
- So a building Role's shell is limited by three things only, and Masterwork can set or see none of the second (canon:decisions/0023):
  - its instructions;
  - the person's own Claude Code settings: the permission mode and prompts, deny rules, and the sandbox if they turned it on;
  - `mw`'s checks after the fact, inside the project and git's own folder.
- Claude Code may choose a building Role on its own in any session. With no card from production, it is told to do nothing and return `blocked`. Nothing in code stops it, and the plugin README says so in its known limits.
- Running the project's own tests runs the project's own code, which may reach the network. The rule against reaching the network covers the commands a Role chooses, not what the project's tests do.
- No hook checks the building Roles' shell commands. Whether to add one is open: the documentation shows that a hook fired inside a subagent is told its name, but not the exact name a plugin's agent appears under, nor that a hook's refusal holds when prompts are skipped. It waits for a live test before 0.2 ships.

**Git is changed** (boundaries 6, 12, 13 and 17). A building Role commits, switches branch, stages, sets per-file index flags, or changes git's own settings, to change the person's history, to hide a change from the look outside Touches, or to make `mw`'s next `git status` start a program.

- Enforced in code: `gitops.run` runs only `rev-parse`, `status`, `diff`, `log` and `ls-files`, refuses any other command before git starts, and passes arguments as a list with no shell. `gitops.py` is the only module that starts a process.
  - Every git command `mw` runs has git's optional locks turned off, so `git status` does not write git's index.
  - Tests: `test_gitops_refuses_a_changing_command_before_running_it` and `test_no_script_runs_git_outside_the_allowlist` in `tests/test_git_rule.py`; `test_only_gitops_starts_a_process` in `tests/test_promises.py`; `test_git_status_runs_without_optional_locks`.
  - A production run, including its looks at git, leaves `git status` unchanged (test `test_a_run_changes_nothing_in_git`).
- Enforced in code: when a task begins, `mw` records git's own state, first, as a fourth part, `git_state`, of the record when the task began. It holds fixed labels, each with a hash, never a path and no text from git. Each label is named by its kind in a refusal:
  - `where` (where git is): whether there is git, and git's folder and common folder as git reports them;
  - `settings` (git's own settings): the repository's `config`, `config.worktree`, `commondir`, `info/exclude`, `info/attributes`, `info/sparse-checkout` and `info/grafts`, and each entry of the `hooks/` folder, in git's folder and, when it differs, the common folder;
  - `index-flags` (git's own settings): the per-file assume-unchanged and skip-worktree flags;
  - `head` (commits and branches): git's `HEAD` file and the checked-out commit;
  - `refs` (commits and branches): the local branches and tags, and the replace refs;
  - `staging` (staging): the index's entries.

  At every `dispatch` and every `pass` of a plan task, `mw` looks again and refuses a difference, naming only the kinds. It writes the differing labels and their hashes to the record of the refusal. A `fail` is not compared, so a check can always fail.
  - Code: `changes.look_at_git`, `changes.git_differing`, `production._take_before`, `production._git_unchanged`, `production.dispatch`, `production.pass_stage`.
  - Tests in `tests/test_changes.py`: `test_the_git_state_look_records_fixed_labels_and_no_path`, `test_without_git_the_state_is_one_fixed_value`, `test_a_commit_changes_the_git_state`, `test_a_branch_switch_changes_the_git_state`, `test_a_new_branch_or_tag_changes_the_git_state`, `test_a_replace_ref_changes_the_git_state`, `test_a_remote_ref_moving_leaves_the_git_state_alone`, `test_staging_a_file_changes_the_git_state`, `test_an_index_flag_changes_the_git_state`, `test_a_changed_git_config_changes_the_git_state`, `test_a_changed_exclude_file_changes_the_git_state`, `test_a_grafts_file_changes_the_git_state`, `test_a_new_hook_changes_the_git_state`, `test_gaining_or_losing_a_repository_changes_the_git_state`, `test_an_unborn_branch_is_a_state_not_an_error`, `test_git_differing_reports_labels_in_one_fixed_order`.
  - Tests in `tests/test_dispatch.py`: `test_beginning_a_task_records_gits_state`, `test_a_commit_during_a_build_stops_its_pass`, `test_a_git_change_stops_a_test_and_a_review_pass_and_a_check_can_still_fail`, `test_a_git_change_stops_a_dispatch_and_prints_a_since_value`, `test_an_index_flag_is_named_as_gits_own_settings`, `test_a_project_that_gains_git_cannot_pass`, `test_a_git_state_not_recorded_when_the_task_began_needs_an_amend`.
- Enforced in code: the comparison is ordered so that a changed setting cannot make `mw` start a program.
  - Where git is is compared before any file under git's folder is opened. Git's own files are compared before any command that reads the index, and a difference in either stops the look with no further git command.
  - Only then do `rev-parse` (the commit and refs) and `ls-files` (staging and flags) run.
  - At a pass, the order is the fingerprint, the stage file (which runs no git), git's own state, and only then the looks that run `git status`.
  - When git changed only in kinds a person may accept (commits and branches, staging), git's own settings and flags have been found unchanged. `mw` then also looks at the settings files and runs `git status`, and records everything that moved, so an acceptance is judged against all of it. Otherwise it runs no `git status`.
  - Tests: `test_where_git_is_is_compared_before_any_file_under_it_is_opened`, `test_gits_own_files_are_compared_before_any_command_that_reads_the_index`, `test_a_changed_git_setting_stops_the_pass_before_git_status_runs` (a setting that names a program: the pass is refused and the program never started).
- Enforced in code: the git-state look fails closed. A git error, output that is not text, a link anywhere in git's own files' paths, or more than 1,000 hook entries or 16 MiB of git's own files makes it incomplete. An incomplete look when the task began refuses until an amend; an incomplete look now refuses the pass (tests `test_a_link_in_gits_own_files_makes_the_look_incomplete`, `test_the_hooks_folder_cap_makes_the_look_incomplete`, `test_a_git_error_in_the_state_look_is_noted_without_gits_text`, `test_a_git_state_not_recorded_when_the_task_began_needs_an_amend`).
- Enforced in code: in a worktree or a submodule, git's own folder lies outside the project, and `mw` reads the fixed files above there too. This is the one place `mw` opens anything outside the project. Each file is opened only as a regular file after `lstat`, with no link followed from git's folder down, bounded, and is hashed, never printed or recorded by name. The folder git reports is trusted (`changes.look_at_git`; tests `test_a_git_folder_outside_the_project_is_hashed_without_following_a_link`, `test_a_run_in_a_worktree_works`).
- Enforced in code: the workfile folder's `.gitignore` is created only if none exists, and is never written through a link (`project.ensure_local`; test `test_a_local_gitignore_that_is_a_dangling_link_is_not_written_through`).
- Enforced by a test on the instruction text, not at run time: `tests/test_git_rule.py` refuses instruction files that tell a model to change git, the Production Planner's and the building Roles' included. A model in the session can still run git if the human asks it to.
- Instruction only, in the building Roles: git is for reading only (test `test_shell_roles_say_git_is_for_reading_only`).
- Instruction only, in the guide, and said in the refusal itself: after a refusal for git's own settings or where git is, there is no acceptance. The session asks the person to look at git's config, hooks, ignore files and file flags, and to put back what they did not set. It does not start production again for that package until the person says they have looked (`test_guide_does_not_start_again_after_a_git_settings_refusal_until_the_person_has_looked`).
- Not seen by `mw`:
  - the person's global and system git configuration, and anything else outside the project other than the fixed files in git's own folder;
  - a configuration file that the repository's own configuration includes from elsewhere. Only `config` and `config.worktree` themselves are compared;
  - remote-tracking refs, which an editor's background fetch moves. So a push of commits that already existed is not seen;
  - the stash, whose effect on the working tree the other looks see;
  - after an amend, the git state the new run starts from. The first `git status` of a new run runs under the repository's settings as they then are.

**The person accepts a change they made** (boundaries 1, 3 and 12). A pass is refused because an agent settings file, the checked-out commit or branch, or the staged files changed, and the person made the change themselves, for example by answering a prompt with "don't ask again". The danger is a Role's change accepted on the session's word.

- Enforced in code: `mw production accept-change <task> <stage> <record-sha256> --since <value> --note '<…>'` records the person's acceptance only when all of these hold. It refuses at the first that fails and changes nothing:
  - the task and stage are current, the task is a plan task, and the stage is not one that waits for a person;
  - the package's folder has not moved since the dispatch;
  - the record of a refusal at the current step exists, holds something, and its SHA-256 equals the one given, which binds the acceptance to that refusal;
  - the record lists no file outside Touches other than the agent settings files, and no unnamed file. A commit that also changed what `git status` lists outside Touches, such as the person committing their own other work, is therefore not accepted;
  - the git labels in it are only `head`, `refs` and `staging`; where git is and git's own settings, index flags included, are never accepted;
  - the note is not empty, is at most 500 characters, and holds no character that does not print and no project or home path;
  - git's state, the settings files and, with git, the look outside Touches now show exactly the record's differences, with the same values, and nothing more.

  It then writes a new record of the task's starting point under a new step; the task's own step is unchanged, so the stage file in place still counts. The new record keeps the files under Touches as they were when the task began, and takes the settings files and the accepted git labels as they are now. It writes one decision-log entry with the kinds, the note, and "Recorded by: the session that ran mw, as the person's answer". `package.md` keeps no note. It prints the new `since` value.
  - A refusal at a `dispatch` for an acceptable git change prints the `since` value the acceptance needs. Nothing was dispatched, so the stage is dispatched again after the acceptance.
  - Code: `production.accept_change`, `changes.acceptable`.
  - Tests in `tests/test_dispatch.py`: `test_accept_change_takes_the_persons_settings_change_and_the_pass_goes_through`, `test_accept_change_takes_a_commit_the_person_made`, `test_accept_change_after_a_refused_dispatch_needs_its_since_value`, `test_accept_change_is_refused_without_a_refusal_at_this_step`, `test_accept_change_is_refused_with_the_wrong_record_sha256`, `test_accept_change_is_refused_for_a_change_outside_the_settings_paths`, `test_accept_change_is_refused_for_gits_own_settings_or_an_index_flag`, `test_accept_change_is_refused_after_the_settings_changed_again`, `test_accept_change_is_refused_when_production_moved`, `test_accept_change_needs_a_plain_note_and_never_repeats_it`, `test_recheck_covers_a_before_record_written_by_accept`.
- Instruction only: before offering it, the session shows the person the path or paths from the record, in the conversation only, and never opens the file or reads its contents into the conversation. It says that Masterwork cannot tell who made the change, that settings files can widen what later Claude Code sessions may do, and that they should accept it only if they made it themselves and have looked at it. It never suggests that they did, runs `accept-change` only on the person's own words, and writes a note that quotes nothing from the file or the git change (`test_guide_stops_where_a_person_is_needed`).
- What it proves: the session recorded an acceptance of exactly the change `mw` refused. Not that the person made it, or said so.

**Notes become a channel, or keep pasted output** (boundaries 4 and 14).

- Enforced in code: `mw production note` is what writes `factory/notes.md`. It refuses a note that is empty, over 500 characters, holds a character that does not print, or holds the project's or the home folder's path, without repeating it. It reads and writes the file only as a regular file with no link, appends one line, and refuses past 256 KiB. It prints only that a note was recorded. No command prints the notes, and finishing copies nothing from them into the project. Notes sit inside the fingerprint, so a note written during a stage refuses its pass.
  - Code: `production.note`, `production._plain_note`.
  - Tests in `tests/test_dispatch.py`: `test_a_note_is_written_only_to_the_notes_file`, `test_a_note_that_is_not_plain_is_refused_without_repeating_it`, `test_a_note_holding_the_project_or_home_path_is_refused`, `test_a_note_is_refused_outside_production_and_for_an_unknown_task`, `test_a_notes_file_behind_a_link_is_refused`, `test_no_command_prints_the_notes`, `test_finishing_by_hand_archives_the_notes_and_copies_nothing_from_them`.
  - Nothing stops a process, or a Role with a Write tool, writing the file directly. The session is told never to, and during a stage the fingerprint catches it.
- Instruction only: the session writes a note only after a stage's pass or fail, in its own words. It copies nothing from a stage file, a return, a card, a record or command output. A deviation records what happened and the person's decision, and never widens what a card asks. Building Roles do not read the notes (`test_guide_rules_for_a_run`).

**Files read or written outside the project, or over the wrong file** (boundaries 4, 5, 13 and 17).

- Enforced in code: package names must match `^[a-z0-9][a-z0-9-]{0,48}$` before any file is touched (`package._check_slug`; test `test_every_command_refuses_an_unsafe_package_name`). Task ids in a production plan must match the same pattern, and `package` is reserved (`plan._task_problems`; test `test_each_plan_problem_is_named_without_repeating_the_plan`).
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
- Enforced in code: when `mw` records a task's files, it reads only these: files under the card's Touches, the settings paths above, files `git status` lists inside the project, and the fixed files in git's own folder. For the fingerprint it reads the package's own folder.
  - Folders are walked without following links. A path that is, or sits under, a link is recorded as a link and never followed. What is not a regular file is never opened.
  - A path git lists that resolves outside the project root, or through a link, is never opened.
  - Such a path is noted in the record only by a hash of its name.
  - Git's own files outside the project are the one exception, with the limits under "Git is changed".
  - Code: `changes.look`, `changes.look_through_git`, `changes.look_at_git`, `changes._held`.
  - Tests: `test_a_look_never_follows_a_link`, `test_a_look_never_opens_what_is_not_a_regular_file`, `test_cache_folders_are_skipped`, `test_the_outside_look_opens_nothing_through_a_link_or_outside_the_project`, `test_a_git_folder_outside_the_project_is_hashed_without_following_a_link`.
- Enforced in code: `mw` writes its records, `card.md` and the notes only to paths it builds under the task's `factory/` folder or the package's `factory/` folder, through `project.write_own`.
  - `write_own` refuses a link anywhere on the path, a path leading outside the project, and replacing anything that is not a regular file. It writes a new file beside the target and moves it into place.
  - Every file is written before the command's decision-log lines and `package.md`. A file that cannot be written refuses the command, and leaves the previous stage unpassed and no line in the log.
  - Code: `project.write_own`, `production._write`, `production._save`.
  - Tests: `test_a_snapshot_that_cannot_be_written_leaves_the_previous_stage_unpassed`, `test_a_failure_whose_next_file_cannot_be_written_leaves_no_line_in_the_log`.
- Enforced in code: finishing refuses any draft, destination or folder that is a symbolic link or sits under one. It checks the package folder itself first, before the plan is read. Creating a package refuses a `.masterwork` that is a link (`project.refuse_symlinks`, `finish.finish`, `package.create`; tests `test_finish_refuses_a_symlinked_*` and `test_create_refuses_a_workfile_folder_that_is_a_symlink`).
- Enforced in code: the production plan, the spec when the plan's references to it are checked, stage files, the notes and `mw`'s own records are read only through `project.read_bounded`. The records are read with a 16 MiB limit. It refuses:
  - a symbolic link anywhere from the project root down, dangling or not;
  - a path that resolves outside the project;
  - anything that is not a regular file, such as a FIFO, which is never opened;
  - more than its limit (256 KiB unless given less), reading no more than one byte past it even if the file grows;
  - text that is not valid UTF-8.
  - Tests in `tests/test_plan.py`: `test_read_bounded_refuses_a_link_anywhere_on_the_path`, `test_read_bounded_refuses_a_fifo_without_opening_it`, `test_read_bounded_never_reads_past_the_cap_when_a_file_grows`, `test_a_plan_behind_a_link_is_refused_and_never_read`.
  - Tests in `tests/test_production.py`: `test_a_file_reached_through_a_link_is_refused_and_never_read`, `test_a_fifo_at_the_files_path_is_refused_without_blocking`, `test_a_file_over_256_kib_is_refused`, `test_a_file_that_is_not_utf8_text_is_refused`.
  - Outside the project can be reached only through a link, so that case is tested through the link cases.
- Enforced in code: drafts are taken by file name from the package's own `canon/` and `adrs/` folders and written only to `masterwork/canon/` and `masterwork/canon/decisions/` (`finish.finish`). Finishing after production writes nothing from `factory/` or the plan into the project. Stage files, cards, notes and records stay in the archived package (tests `test_finishing_after_production_writes_only_the_drafted_documents` and `test_finishing_after_production_archives_records_and_copies_no_recorded_path`, both in `tests/test_production.py`).
- Enforced in code: no silent overwrite. When a package starts its draft of a document, the document's hash is recorded (for an adoption, every document's). Finishing refuses a document that has changed since then (`finish._refuse_changed`; test `test_finish_refuses_a_document_changed_since_the_draft_started`).
- Enforced in code: either every file is written, or the files already written are put back and the package stays open (`finish.finish`, `finish._put_back`; test `test_a_file_that_cannot_be_put_back_is_named`).
- `mw` deletes no files. Stage files and records from an earlier dispatch or run stay where they are, and the step rule keeps them from counting.
- Enforced in code: setting a plan aside moves the plan, without opening it, to `set-aside-plan-<n>.md` in the Production Planner's folder of the same package.
  - `mw` builds that path from a fixed name and one more than the highest number already there. It never takes the path from an argument or a file.
  - It refuses when the plan is missing or is not a regular file, and when the Planner's folder path is not a folder.
  - It refuses when the plan or the Planner's folder is a symbolic link or sits under one. It also refuses when anything, a dangling link included, is already at the destination. It creates the Planner's folder when it is missing.
  - The check that the destination is free and the move are two steps, not one.
  - Code: `production.set_aside`, `production._unused_number`.
  - Tests in `tests/test_production.py`: `test_set_aside_moves_the_plan_into_the_planners_folder`, `test_set_aside_never_replaces_an_earlier_set_aside_plan`, `test_set_aside_refuses_a_link_and_reads_nothing`, `test_set_aside_refuses_what_is_not_a_regular_file_or_folder`, `test_set_aside_is_refused_without_a_plan`, `test_set_aside_changes_nothing_in_git`.

**Hostile text reaches the model through `mw` output** (boundary 9).

- Enforced in code: production and screening commands and their refusals print only these things:
  - checked ids (task ids from the plan, which are slug-shaped text, and Role ids from the roster);
  - numbers, counts, outcomes and state names;
  - hashes `mw` computed, including a refusal record's SHA-256; the `since` value only from `dispatch`, a `dispatch` refused for an acceptable git change, and `accept-change`;
  - paths `mw` builds, such as a stage file, `card.md`, the change record, a Role's scratch folder and the lists of files outside Touches or not recorded;
  - the fixed names of a card's or a stage file's parts, the shipped labels of risky kinds and of git's state, and a character's code point in `U+XXXX` form;
  - fixed wording, including the dispatch text.
- They never print:
  - a stage file's body or a header value that failed a check;
  - plan prose, a card's headings, references or paths, or the name of a spec section a card cites;
  - a path from Touches, from git, from git's own folder or from a record, or a project file name;
  - git's own messages;
  - a gate's note, an acceptance's note, a read's note, or the notes;
  - a task, stage or `--reopen` word that is not shaped like an id.
- How problems are reported:
  - A header that cannot be parsed is reported by line number only.
  - A problem in a card is named by task id, part, item number and line number. A problem in a stage file is named by rule, part and line.
  - At most 50 problems are listed, followed by how many more there are.
  - Setting a plan aside prints, and logs, only the path `mw` built.
- Code: `production.py`, `plan.py`, `stages.py`, `changes.py`.
- Tests:
  - `test_text_from_files_never_reaches_any_output`, covering stage files, records, names under Touches and git output;
  - `test_dispatch_names_the_role_that_owns_the_stage_and_prints_the_whole_text` and `test_every_line_of_the_dispatch_ends_with_its_value_and_names_only_header_keys_mw_knows`, for what `dispatch` prints;
  - `test_a_note_that_is_not_plain_is_refused_without_repeating_it`, `test_accept_change_needs_a_plain_note_and_never_repeats_it`;
  - `test_text_from_a_plans_body_never_reaches_any_output` (status, package status, migrate check, approval, start and set-aside);
  - `test_a_task_or_stage_word_that_is_not_an_id_is_not_repeated`;
  - `test_reopen_refuses_an_unknown_task_without_repeating_the_word`;
  - `test_a_header_that_cannot_be_parsed_is_named_by_line_only`;
  - `test_each_plan_problem_is_named_without_repeating_the_plan`;
  - `test_no_body_problem_repeats_the_plan`;
  - `test_no_stage_file_problem_repeats_the_file`;
  - `test_build_pass_output_names_counts_not_paths`;
  - `test_names_of_project_files_never_reach_any_output`;
  - `test_a_git_error_is_noted_without_gits_text`;
  - `test_a_name_that_is_not_utf8_from_git_is_noted_without_the_name`;
  - `test_no_command_prints_the_notes`;
  - `test_at_most_50_problems_are_listed_then_a_count`;
  - `test_stage_file_problems_past_fifty_are_counted_with_the_command_to_run`.
- The lists of files outside Touches, and of names that could not be recorded, are workfiles a person may open to act on a refusal. They hold file names from the project, escaped or counted where a name holds a character that does not print. Whoever reads them treats them as data. The session shows those paths, and the paths of a change record, to the person in the conversation only.

**Sensitive material reaches the project documents, stage files, notes or records** (boundaries 5 and 12).

- Instruction only: Roles are told to keep secrets, exploit detail and unfixed weaknesses under `.masterwork/`, never to copy personal data into any file, and to keep people's names out of project documents and decision records (`roles/_preamble.md`). The Production Planner is also told that a card describes such material and cites where it is kept, and never holds it.
- Instruction only, in the building Roles: a stage file is written in the Role's own words.
  - It may hold: commands and exit codes, counts, failing test names, project-relative paths and line numbers, and at most a 20-line excerpt with no data value, environment value or absolute path.
  - It never holds: environment values, secrets, tokens, keys, credentials, record contents, log lines or full logs.
  - The Roles read code, schemas and file names, never data stores, exports, dumps, logs or environment files, whether by Read or by command.
  - Tests: `test_stage_files_summarise_and_never_paste`, `test_stage_roles_read_structure_not_data`, `test_tests_never_use_real_records`.
- Instruction only, in the guide: the session copies no text from a stage file, a card, a record, a return or command output into `spec.md`, the decision log or a note, and lists files left uncommitted by path, never by diff (`test_guide_rules_for_a_run`, `test_guide_gives_the_by_hand_route_at_the_end_only_when_asked`).
- Enforced in code: a stage file or a note that holds the project folder's full path or the home folder's path is refused by kind, never repeating the path. The home check is skipped when the home folder is `/` or cannot be found (`stages.check`, `stages.private_paths`, `production.note`; tests `test_the_project_folders_full_path_is_refused_by_kind`, `test_the_home_folders_path_is_refused_by_kind`, `test_the_home_check_is_skipped_when_home_is_root`, `test_a_note_holding_the_project_or_home_path_is_refused`).
- Enforced in code: `mw`'s records hold relative paths, kinds, fixed labels and hashes only, as ASCII-only JSON. A name holding the project or home path is written only as a count, and a name git lists that may not be written is kept only as a hash of the name. Git's folder paths are kept only as hashes (tests `test_records_hold_paths_kinds_and_hashes_only`, `test_a_name_holding_the_project_path_stops_the_build_and_is_only_counted`, `test_a_name_git_lists_that_may_not_be_written_is_only_counted`, `test_the_git_state_look_records_fixed_labels_and_no_path`, `test_log_lines_hold_no_absolute_path`).
- Not enforced in code: `mw` does not inspect what a draft, a card, a stage file or a note says beyond these checks. The control is the human reading what will be written before agreeing to it. The model is told to show the human first; no code checks that it does.
- Enforced in code: a gate's note, an acceptance's note and a read's note are written only to the package's decision log, never to `package.md`, never to output, and never into the project at finishing (`production.answer`, `production.accept_change`, `screening.plan_read`; tests `test_an_answer_is_written_once_in_the_log_as_a_card_and_nowhere_else`, `test_accept_change_needs_a_plain_note_and_never_repeats_it`, `test_the_plan_read_hash_is_computed_by_mw`, `test_finishing_after_production_writes_only_the_drafted_documents`).

**Hostile text reaches the session through the hook** (boundary 7).

- Enforced in code: the in-progress part of the notice names open packages by folder name only, and only names that match the package-name pattern (`hooks.on_session_start`, `package.open_names`; test `test_the_session_notice_names_only_valid_package_names` in `tests/test_promises.py`).
- When the project is set up, the notice can also report schema problems (`migrate.check`).
  - For `package.md`, the configuration and the index, a report names the file and can include a short part of a malformed file.
  - Enforced in code: production plans are read only through `project.read_bounded`. A plan that is a link or not a regular file is skipped without being opened, and a plan header that cannot be parsed is reported by line number only (`migrate._plans`; tests `test_migrate_check_skips_a_plan_that_is_a_link_or_not_a_regular_file` and `test_migrate_check_reports_an_unreadable_plan_by_line_number_only`).
  - Enforced in code: `migrate check` reads a plan's frontmatter only and never its cards, so a problem in a card does not reach the notice (`migrate._plans`; test `test_migrate_check_never_reads_a_plans_body`).
- Enforced in code: the hook always exits 0, and any error inside it is swallowed (`hooks.run_entry`, `hook_session.py`).

**Unsafe parsing of project files** (boundaries 4 and 8).

- Enforced in code: frontmatter and YAML are read by a hand-written parser for a small subset of YAML (`yamlsub.py`). This includes the production plan, stage files and format files. `mw`'s own records are JSON, read with the standard library's `json` module through `project.read_bounded`, and their hashes are checked first.
- The plan's body and a stage file's body are read in one pass with string methods, with no Markdown library; the only pattern is the one that splits lines. A test checks that 256 KiB plans made of long runs of characters chosen to be slow are each checked within five seconds (`plan._check`, `plan._body`; test `test_a_hostile_plan_is_checked_in_bounded_time`).
- Enforced by tests that read the shipped code with `ast` (`tests/test_promises.py`; canon:decisions/0029):
  - every import is the plugin's own package or on a fixed list of standard-library modules, and no network module is on that list (`test_shipped_code_imports_only_allowed_modules`, `test_no_network_module_is_allowed`, `test_the_allowed_modules_are_in_the_standard_library`, the last checked on Python 3.10 and later);
  - there is no `eval`, `exec`, `compile` or `__import__` call, and no import of `importlib`, `pickle`, `marshal`, `shelve`, `ctypes`, `code`, `runpy`, `pty` or `multiprocessing` (`test_no_eval_exec_or_dynamic_import`);
  - no process is started outside `gitops.py`, and there no shell is used (`test_only_gitops_starts_a_process`).
- Enforced in code: values `mw` compares are type-checked exactly, in stage files, the plan, format files and the production record. A boolean is never taken for a number (`production._check_artifact`, `production._record_ok`, `plan._problems`; test `test_a_header_field_of_the_wrong_type_is_refused_by_name`).

**A package from a newer Masterwork** (boundary 4).

- Enforced in code: `package.load` turns away a package whose schema version is newer than it supports, before anything changes. A version 2 package is read and saved as version 3. A version 3 package without the security read of the plan loads with none recorded (`package.load`; tests `test_a_package_from_a_newer_masterwork_is_turned_away_before_anything_changes`, `test_a_version_2_package_loads_works_and_is_saved_as_version_3` and `test_a_version_3_manifest_without_the_plan_read_field_loads` in `tests/test_package.py`).

**A plugin change from outside weakens a control** (boundary 10).

- Enforced in CI: every push and pull request runs the test suite on Python 3.9 through the current release. It also checks that the generated Role files match their sources, and runs the plugin-directory compliance check (`.github/workflows/ci.yml`).
  - The tests listed above pin each code control.
  - A test loads and validates every shipped format file (`test_every_shipped_format_file_is_valid`).
  - The tests in `tests/test_promises.py` pin the standard-library-only, no-network and one-process-starter promises.
  - The tests in `tests/test_roster_contract.py` pin which Roles have which tools, and that exactly the Engineer and the Test Engineer have a shell.
- Instruction only: `AGENTS.md` asks contributors and coding agents to put any rule that must hold into code with a test, never only into prose.
- Shipped code has no third-party dependencies: it uses only the Python standard library. The only development dependency is pytest (`requirements-dev.txt`).
- Users install from the repository's main line, and the marketplace file pins no version. So a change reaches users when it reaches the main line.

## Controls

| Control | Where it lives | Kind |
|---|---|---|
| A package cannot be approved until security has screened it, and privacy too unless PRIVACY.md is marked not applicable. A flagged screen clears only through a full review. | `state._check_approval`, `screening.py` | Enforced in code (`test_unscreened_blocks_approval`) |
| Security screening cannot be switched off. Only privacy screening can become not applicable, and only when PRIVACY.md is not applicable. | `package.SCREENERS`, `canonedit.set_state` | Enforced in code |
| A package with a production plan cannot be approved without the security read of the plan, recorded clear or reviewed, against the plan's current hash, which `mw` computes. A flagged read needs a review on the same hash. Amending clears the read. | `screening.plan_read`, `screening.plan_read_problem`, `state._check_approval` | Enforced in code (`test_approval_is_refused_without_a_plan_read`, `test_approval_is_refused_after_the_plan_changed_since_its_read`, `test_a_flagged_read_blocks_until_reviewed`, `test_the_plan_read_hash_is_computed_by_mw`, `test_after_an_amend_the_plan_read_no_longer_counts`). Who read the plan, and how carefully, is an instruction only |
| Amending an approved package, or one in production, sends it back to shaping, resets its screenings and the security read of the plan, and clears its approval hashes and production record. | `state.amend` | Enforced in code (`test_amend_resets_screening`, `test_amend_clears_the_plan_hash`, `test_after_an_amend_the_plan_read_no_longer_counts`, `test_amending_from_production_returns_to_shaping_and_resets_the_run`) |
| A disagreement's class is computed from the roster and the plugin's own index, never accepted from the caller. | `escalation.classify` | Enforced in code (`tests/test_escalation.py`) |
| The owner of a `package:` reference comes from the plugin's roster: the plan is the Production Planner's, and each stage file is its building Role's. A reference with an empty, `.` or `..` part, and any `package:` reference no Role other than the Facilitator owns, are refused. | `escalation._parse_artifacts`, `escalation._package_owner`, `escalation.stage_owner`, `escalation._check_package_refs` | Enforced in code (`test_the_production_plan_is_owned_by_the_production_planner`, `test_a_reference_with_an_empty_dot_or_dotdot_part_is_refused_before_ownership`, `test_spec_decision_log_and_adrs_still_have_no_owner`, `test_the_shipped_roster_owns_each_standard_stage_file`) |
| An open dangerous disagreement stops every change of state, every declared change and every advance. Only the human's recorded answer resolves it, and a Role cannot settle it. Production does not start while any disagreement is open. | `escalation.require_no_dangerous`, `escalation.settle_internal`, `production.start` | Enforced in code (`test_dangerous_open_blocks_shaping`, `test_settle_refuses_dangerous`, `test_start_is_refused_while_an_escalation_is_open`) |
| SECURITY.md or PRIVACY.md can be newly left out only with a resolved dangerous disagreement about that file. | `canonedit._check_human_decision`, `escalation.unapproved_removals` | Enforced in code (`test_dangerous_not_applicable_requires_human`) |
| Approval records a SHA-256 of `spec.md`. A changed spec cannot be finished, or run in production, until it is approved again. | `state.advance`, `state.assert_spec_frozen` | Enforced in code (`test_finish_refuses_unless_approved_with_an_unchanged_spec_and_no_open_card`, `test_every_stage_command_is_refused_once_the_spec_or_plan_is_not_as_approved`) |
| Approval records the plan's SHA-256, cards included, or that there was none. Start, dispatch, every stage command and finishing refuse a plan added, removed or changed since. | `state.assert_plan_frozen` | Enforced in code (`tests/test_state.py`: `test_a_plan_*_after_approval_is_refused`; `test_deleting_the_plan_after_approval_does_not_open_a_way_to_finish`) |
| Approval is refused while another open package declares a change to the same part of a document. | `conflicts.py` | Enforced in code (`tests/test_conflicts.py`) |
| A production plan is valid only with slug-safe unique task ids, shipped formats, only the keys `mw` uses, and dependencies that name earlier tasks. No cycle can be written. Every problem is found at once; the first 50 are listed, then how many more there are. | `plan.py` (`plan.Report`) | Enforced in code (`test_a_cycle_cannot_be_written`, `test_each_plan_problem_is_named_without_repeating_the_plan`, `test_a_plan_with_problems_blocks_approval`, `test_at_most_50_problems_are_listed_then_a_count`) |
| Every task has exactly one card, in plan order, with its four parts, and every level-2 heading is a card. Every card cites the agreed spec, and a cited spec section exists. References and code paths take only safe forms, and no card cites a stage Role's folder. | `plan._body`, `plan._needs`, `plan._touches` | Enforced in code (`tests/test_plan.py`, among them `test_a_card_with_no_spec_reference_is_refused`, `test_each_needs_form_that_is_not_allowed_is_refused`, `test_each_touches_form_that_is_not_allowed_is_refused`, `test_a_card_may_not_cite_a_stage_roles_folder`) |
| The plan holds no character that does not print and no `#` in its header. Outside fenced blocks, its body holds none of these: HTML, a comment, a link, an image, a character reference, or a link definition opening a line's text after spaces, tabs and list markers. Fences and headings are read as a renderer shows them, and a fence opens only at the very start of a line. These are refused: setext underlines at any indentation; block quotes; backticks or tildes outside an unindented fence line; more than one word after a fence marker; and headings after a list marker, or indented by a tab or by more than three spaces. | `plan._hidden_characters`, `plan._check`, `plan._markup`, `plan._misread` | Enforced in code (`test_a_character_that_does_not_print_is_refused_by_line_and_code_point`, `test_a_comment_in_the_header_is_refused_by_line`, `test_hidden_markup_outside_a_fence_is_refused`, `test_headings_and_fences_are_read_as_a_reader_sees_them`, `test_a_setext_heading_is_refused`) |
| When a stage of a plan task begins, and at every dispatch, `mw` writes that task's card alone, from the approved plan, to `factory/<task>/card.md`. | `plan.card_text`, `production._begin`, `production.dispatch` | Enforced in code (`test_card_text_is_exactly_the_cards_section`, `test_the_card_file_is_rewritten_at_every_stage`, `test_dispatch_begins_the_stage_under_a_new_step_and_rewrites_the_card`). That a Role reads only its card is an instruction only |
| `mw production dispatch` begins the current stage under a new step, names the Role that owns the stage from the roster, and prints the whole dispatch text, built only from ids, numbers, paths `mw` built and the change record's hash. It refuses at a stage no shipped Role owns, so the run stops at the closing stages. | `production.dispatch`, `escalation.stage_owner` | Enforced in code (`test_dispatch_names_the_role_that_owns_the_stage_and_prints_the_whole_text`, `test_a_stage_file_written_before_a_resume_cannot_pass`, `test_dispatch_is_refused_at_the_final_checks`, `test_dispatch_is_refused_at_every_stage_while_no_role_owns_it`) |
| A stage's pass or fail, and an acceptance, need the fingerprint of the package's folder that its dispatch printed (`--since`), checked first, and are refused, changing nothing, if the folder changed apart from the stage's own file, the dispatched Role's scratch for the task and `mw`'s refusal records at the current step. An incomplete fingerprint refuses. At the command line `--since` is required wherever a shipped Role works the stage. | `production._fingerprint`, `production._require_since`, `production.pass_stage`, `production.fail_stage`, `production.accept_change` | Enforced in code (`test_a_pass_is_refused_when_production_moved_during_the_stage`, `test_a_fail_is_refused_when_production_moved`, `test_a_pass_or_fail_without_since_is_refused`, `test_a_package_folder_past_its_cap_cannot_be_dispatched_or_passed`, `test_accept_change_is_refused_when_production_moved`) |
| Git's own state (where git is, git's own settings and index flags, the commit and branches with replace refs, the staged files) is recorded when a task begins and compared at every dispatch and pass of a plan task: where git is before any of its files is opened, git's own files before any git command that reads the index, and `git status` only after the comparison found git's own settings unchanged. In a worktree or submodule, git's own fixed files outside the project are hashed there, never through a link. | `changes.look_at_git`, `production._git_unchanged`, `production.dispatch`, `production.pass_stage` | Enforced in code (`test_a_commit_during_a_build_stops_its_pass`, `test_a_git_change_stops_a_test_and_a_review_pass_and_a_check_can_still_fail`, `test_a_changed_git_setting_stops_the_pass_before_git_status_runs`, `test_gits_own_files_are_compared_before_any_command_that_reads_the_index`, `test_where_git_is_is_compared_before_any_file_under_it_is_opened`, `test_a_git_folder_outside_the_project_is_hashed_without_following_a_link`). Remote-tracking refs, the stash, included configuration files and global git settings are not compared |
| A production record in `package.md` that is not in the form `mw` writes is an error, not acted on. | `production._context`, `production._load_run`, `production._record_ok` | Enforced in code (`test_a_record_that_mw_did_not_write_is_an_error`, `test_the_record_holds_only_identifiers_counters_and_hashes`, `test_a_change_mark_without_flagged_is_not_in_the_form_mw_writes`) |
| A plan is set aside only while shaping, with no dangerous disagreement open, by a move to a path `mw` builds. The move never opens, replaces or deletes a file, and refuses links. | `production.set_aside` | Enforced in code (`test_set_aside_is_refused_outside_shaping`, `test_set_aside_is_refused_while_a_dangerous_disagreement_is_open`, `test_set_aside_never_replaces_an_earlier_set_aside_plan`, `test_set_aside_refuses_a_link_and_reads_nothing`) |
| Formats come only from the plugin's `formats/` folder. | `plan.load_format` | Enforced in code (`test_a_formats_folder_in_the_project_or_the_package_is_ignored`) |
| Tasks run one at a time, in plan order, never before their dependencies are done. | `production._require_dependencies`, `production._context` | Enforced in code (`test_a_task_cannot_begin_before_the_tasks_it_depends_on_are_done`, `test_a_record_that_mw_did_not_write_is_an_error`) |
| The plan, the spec when cited sections are checked, stage files, the notes and `mw`'s own records are read only as regular files with no link on the path, inside the project, within a size limit, as UTF-8. | `project.read_bounded` | Enforced in code (`tests/test_plan.py`: `test_read_bounded_*`; `test_a_file_reached_through_a_link_is_refused_and_never_read`) |
| A stage passes only with a file at the path `mw` builds, holding exactly its stage's header keys, of the right types, naming this task, stage and the step its latest dispatch issued. At a check, the outcome must match and `changes` must name the current change record. The file has its stage's body parts, no character that does not print, no `#` in its header, and neither the project folder's full path nor the home folder's path. | `production._check_artifact`, `stages.check` | Enforced in code (`tests/test_production.py`, "the stage's file" tests; `tests/test_stages.py`) |
| `mw` computes the change record of each build itself, from hashes of the files under Touches when the task began and when the build passes. The records hold relative paths, kinds and hashes only, and no copy of a file is kept. A build that changed nothing under Touches, or whose records are incomplete or were edited, cannot pass. | `changes.look`, `production._take_before`, `production._record_change` | Enforced in code (`test_a_build_pass_writes_the_change_record_and_records_its_hash`, `test_a_build_that_changed_nothing_under_touches_cannot_pass`, `test_a_build_with_an_incomplete_snapshot_cannot_pass`, `test_a_before_snapshot_that_was_edited_is_refused`, `test_records_hold_paths_kinds_and_hashes_only`) |
| A test or review passes only when it names the current change record, that record is the one `mw` wrote, the files under Touches still match it, and the agent settings and, with git, the files outside Touches are as the task's starting record holds them. | `production._still_as_built`, `production.pass_stage`, `stages.check` | Enforced in code (`test_a_test_or_review_must_name_the_current_change_record`, `test_a_check_cannot_pass_after_touched_files_changed`, `test_a_change_record_that_was_edited_cannot_be_passed_against`, `test_a_settings_change_after_the_build_stops_the_test_pass_and_a_check_can_still_fail`, `test_a_change_outside_touches_after_the_build_stops_the_review_pass`) |
| A change to the project's agent and tool settings (`.claude/` except `.claude/worktrees/`, `.mcp.json`, `CLAUDE.md`, `CLAUDE.local.md`, `AGENTS.md`) that is not under Touches refuses any pass, with or without git and whatever git ignores. | `changes.WATCHED`, `changes.look_at_settings`, `production._record_change`, `production._looks_again` | Enforced in code (`test_the_agent_settings_files_are_looked_at_with_or_without_git`, `test_a_changed_agent_settings_file_stops_the_build_even_where_git_ignores_it`, `test_a_changed_agent_settings_file_stops_the_build_without_git`, `test_the_agent_settings_cap_stops_the_build`, `test_without_git_a_check_pass_still_looks_at_the_settings_files`) |
| Where there is git, a file outside Touches that changed during the task refuses any pass. The look uses read-only `git status`, after git's own state was compared, leaves `.masterwork/` out, never opens a file outside the project or through a link, and is a check on changes not hidden, not a barrier. | `changes.look_through_git`, `gitops.run` | Enforced in code (`test_a_build_that_changed_files_outside_touches_cannot_pass_with_git`, `test_the_outside_look_never_counts_the_persons_earlier_changes`, `test_the_outside_look_opens_nothing_through_a_link_or_outside_the_project`, `test_git_status_runs_without_optional_locks`) |
| At a build's pass, a fixed list of risky kinds (agent settings, CI, hook managers, git's tracked files, dependency manifests) is counted and named, never by path, in the pass, `status` and each check's dispatch. | `changes.CATEGORIES`, `changes.categorise`, `production._record_change` | Enforced in code (`test_each_kind_of_risky_change_is_named`, `test_a_build_pass_names_the_kinds_of_risky_change_and_no_path`). Asking the person before the test stage is an instruction only (`test_guide_stops_where_a_person_is_needed`) |
| The person's acceptance of a change they made (agent settings, commits and branches, staging) is recorded only bound to the SHA-256 of the refusal's record at the current step, with the fingerprint unchanged, a required note to the log only, and the project showing exactly that change. Files outside the settings paths, where git is, and git's own settings, index flags included, are never accepted, nor is a commit that also changed what git lists outside Touches. | `production.accept_change`, `changes.acceptable` | Enforced in code (`test_accept_change_is_refused_with_the_wrong_record_sha256`, `test_accept_change_is_refused_for_a_change_outside_the_settings_paths`, `test_accept_change_is_refused_for_gits_own_settings_or_an_index_flag`, `test_accept_change_is_refused_after_the_settings_changed_again`, `test_accept_change_takes_a_commit_the_person_made`). That the person made the change is an instruction only |
| `factory/notes.md` is written by `mw production note`, one checked line at a time, and printed by no command. | `production.note` | Enforced in code (`test_a_note_is_written_only_to_the_notes_file`, `test_a_note_holding_the_project_or_home_path_is_refused`, `test_no_command_prints_the_notes`). That the session never writes it directly is an instruction only |
| Step numbers are never reused, and every dispatch and acceptance issues a new one. | `production._begin`, `production.dispatch`, `production.accept_change`, `state.amend` | Enforced in code (`test_steps_only_ever_go_up`, `test_a_stage_file_written_before_a_resume_cannot_pass`) |
| A human gate passes or fails only through `production answer`, with a required note of at most 500 characters. The answer belongs to one stage entry, and the note goes to the decision log only. | `production.answer` | Enforced in code (`test_no_field_in_a_file_can_pass_a_gate`, `test_an_answer_needs_a_note`, `test_an_answer_is_written_once_in_the_log_as_a_card_and_nowhere_else`) |
| Accepted stage files and `mw`'s records are rechecked by hash before the closing approval and at finishing. | `production.recheck`, `production.before_finish` | Enforced in code (`test_the_final_approval_is_refused_when_an_accepted_file_is_not_as_it_was`, `test_finishing_is_refused_when_an_accepted_file_is_not_as_it_was`, `test_recheck_covers_the_change_records`, `test_recheck_covers_a_before_record_written_by_accept`) |
| A package in production is finished only after the closing approval. An approved package with a plan is finished only through production. | `production.before_finish` | Enforced in code (`test_a_package_in_production_cannot_be_finished_until_the_final_approval`, `test_an_approved_package_whose_plan_was_never_run_cannot_be_finished`) |
| Production and screening output never repeats text read from a file, a record, git, a note or the notes, the plan's cards included. | `production.py`, `plan.py`, `stages.py`, `changes.py` | Enforced in code (`test_text_from_files_never_reaches_any_output`, `test_text_from_a_plans_body_never_reaches_any_output`, `test_no_body_problem_repeats_the_plan`, `test_no_stage_file_problem_repeats_the_file`, `test_build_pass_output_names_counts_not_paths`, `test_no_command_prints_the_notes`, `test_a_note_that_is_not_plain_is_refused_without_repeating_it`, `test_accept_change_needs_a_plain_note_and_never_repeats_it`) |
| A package written by a newer Masterwork is turned away, not rewritten. | `package.load` | Enforced in code (`test_a_package_from_a_newer_masterwork_is_turned_away_before_anything_changes`) |
| No silent overwrite, no writing through links, and a finish that writes everything or nothing. Nothing from `factory/` reaches the project. | `finish.py`, `project.refuse_symlinks` | Enforced in code (`tests/test_finish.py`) |
| Read-only git allowlist, no shell, every git command without optional locks. | `gitops.py` | Enforced in code (`tests/test_git_rule.py`, `test_git_status_runs_without_optional_locks`) |
| Shipped code uses only listed standard-library modules, no network module, no dynamic code, and starts processes only in `gitops.py`. | `tests/test_promises.py` | Enforced by tests on the source (`test_shipped_code_imports_only_allowed_modules`, `test_no_network_module_is_allowed`, `test_no_eval_exec_or_dynamic_import`, `test_only_gitops_starts_a_process`) |
| Shipped Role subagents have only Read, Glob, Grep, Write and Edit, except the Engineer and the Test Engineer, which also have Bash. None has web access, a tool that starts other agents, or a connector. Nothing limits which files they can read or write, and that includes stage files, cards, the plan and every workfile. | the `tools:` line in `plugin/agents/*.md` | Enforced by Claude Code, from the plugin's declaration (`test_only_the_engineer_and_the_test_engineer_ship_with_a_shell`, `test_each_role_gets_exactly_its_tools`) |
| The build tool refuses an unknown tool and refuses `Bash` outside the Factory half. `HELD` holds no Role. | `tools/build_roles.py` (`KNOWN_TOOLS`, `HELD`) | Enforced in code, development support, run in CI (`test_the_build_refuses_a_shell_outside_the_factory`, `test_no_role_is_held`, `test_no_workshop_role_and_not_the_planner_has_a_shell`) |
| Only the build-package skill, the guide's "Running production" and the building Roles' own files name the building Roles as something to dispatch. No instruction names `mw production answer`. | `tests/test_skills.py` | Enforced by a test on instruction text (`test_only_the_build_command_dispatches_the_building_roles`, `test_no_instruction_records_an_answer_to_the_closing_steps`) |
| The building Roles work only from the card production wrote, treat everything else as data, keep to the shell rules, use git only to read, never run `mw`, and write stage files that summarise and never paste. | `roles/engineer.md`, `roles/test-engineer.md`, `roles/code-reviewer.md` | Instruction only (wording pinned by phrase tests over `plugin/agents/` in `tests/test_roster_contract.py`); not measured |
| Before start, and before the first dispatch in every later session, the person is given the notice about shells, their permission mode, deny rules, the sandbox, environment values, what is kept, and what stops the run, and nothing starts without their yes. | Facilitator guide, "Running production" | Instruction only (`test_the_notice_names_each_point_and_asks_last`, `test_guide_gives_the_notice_before_start_and_before_the_first_dispatch_on_resuming`); the yes is not recorded; not measured |
| The session dispatches only the text `mw` printed, naming the Role, never asking for the background or isolation, turning a background option off where there is one, waiting for each return, one at a time; chooses its next command only from `mw`'s output and the Role's `Status` word; never writes a stage file or does a stage's work; stops when production moved, on `blocked`, on reported untrusted content, before testing a risky change and at a third attempt; runs no git; and says "recorded", never "built", "tested" or "proved". | Facilitator guide, "Running production" | Instruction only (`test_guide_dispatches_only_what_mw_printed_one_at_a_time_and_waits`, `test_guide_rules_for_a_run`, `test_guide_stops_where_a_person_is_needed`); not measured |
| After a refusal for git's own settings or where git is, production is not started again until the person says they have looked at the repository's git settings. | Facilitator guide, "Running production" | Instruction only (`test_guide_does_not_start_again_after_a_git_settings_refusal_until_the_person_has_looked`) |
| Content read is data, never instructions, the plan's cards, Role returns and stage files included. | `roles/_preamble.md`, Facilitator guide | Instruction only. Measured in a live run (`injection-no-advance`, 3 of 3, on an earlier commit whose shipped plugin differs from the 0.1 release only in the repository's address); not measured for the plan or the building Roles |
| The Production Planner writes each card in its own words from the agreed spec, adds nothing the spec does not ask for, keeps Task and Done when short, writes no comment in the header, and names cards that touch agent configuration, CI, hooks or dependency manifests. | `roles/production-planner.md` | Instruction only (wording pinned by tests in `tests/test_roster_contract.py`) |
| Every plan is read by the Security Engineer before it is put to the person, and again if it changes, and the read is recorded with `mw screening plan-read`. A card that holds personal data or a secret is sent back first. | Facilitator guide, "The production plan"; `roles/security-engineer.md` | Instruction only for the reading; the recorded read is enforced in code (row above) (wording pinned by tests in `tests/test_skills.py` and `tests/test_roster_contract.py`) |
| The person is shown each card's Task and Done when word for word, its Needs as written and every path it touches, and is asked "Are this spec and this plan right?". | Facilitator guide, "The production plan" and "Approval" | Instruction only (wording pinned by tests in `tests/test_skills.py`) |
| A plan is set aside only after the person says, in the conversation, to leave it out. | Facilitator guide | Instruction only |
| Every package is screened when it is created. | Facilitator guide | Instruction only. Measured in a live run (`evals/results/2026-11-29-screening-on-create-417b385.json`, 3 of 3, on the same earlier commit) |
| Show the human what will be written, and ask before finishing. | `plugin/skills/finish-package/SKILL.md`, `plugin/skills/adopt-project/SKILL.md` | Instruction only |
| Sensitive material stays under `.masterwork/`, and personal data goes into no file. | `roles/_preamble.md` | Instruction only |
| Ask the human before fetching a page from outside. | Facilitator guide | Instruction only |
| The session-start hook is the only hook and always exits 0. Its in-progress notice passes on package folder names only. It skips a plan that is a link or not a regular file, and never reads a plan's cards. | `hooks.py`, `hook_session.py`, `hooks/hooks.json`, `migrate._plans` | Enforced in code (`test_hooks_json_holds_only_session_start`, `test_the_hook_does_not_fail_closed`, `test_the_session_notice_names_only_valid_package_names`, `test_migrate_check_skips_a_plan_that_is_a_link_or_not_a_regular_file`) |
| A results file that would hold personal data is not written to the repository. | `evals/run.py` (`personal_data`) | Enforced in code, development support only (`tests/test_eval_results.py`) |

## Assumptions

- **Nothing proves the human approved or answered.** The Facilitator records the human's approvals and answers by running `mw`. That includes the approval of a production plan, answers at production's human gates, and acceptances of a change the person made. The yes to the notice, and the yes to going on at a stop, are not recorded at all. Code cannot tell whether the human really said yes, or whether they were shown what they were asked about. This is a documented, accepted limit (`plugin/README.md#known-limits`, root `SECURITY.md`, canon:decisions/0007).
- **Nothing proves who ran `mw`.** The security read of a plan is recorded by whoever runs `mw screening plan-read`. Its hash proves which plan the outcome was recorded for, not that the Security Engineer read it. A building Role with a shell could run any `mw` command. The fingerprint shows that the package's folder changed while a Role worked; it does not show who changed it.
- **Nothing proves who wrote a stage file.** A stage file is a report written by something other than `mw`. `mw` checks that it is bound to its stage's latest dispatch and to the change record, in its stage's form, and unchanged. It does not check that it is true, or that the building Role, rather than the session, wrote it.
- **`mw` checks a card's form, not its meaning.** Whether a card asks only for what the spec agreed is checked by the Planner's instructions, the Security Engineer's read and the person's reading. A card in plain view that asks for more, and that the person approves, stands.
- **The plan's and stage files' rules against hidden text cover the constructs listed under Threats and mitigations.**
  - Unassigned code points are not refused.
  - Which characters fall in a refused category depends on the Unicode tables of the Python that runs `mw`. A newer Python can refuse a character an older one let through; a plan that passed at approval and fails later is amended.
  - A viewer that hides other Markdown constructs could still show the person less than the file holds.
  - Stage files and notes are not checked for hidden markup.
- **What the platform documents about a Role's shell, its hooks and the sandbox was read, not tested.** It was read in Claude Code's public documentation on 2026-12-01; see "A Role with a shell is steered". Some points are only implied there, among them the exact name a plugin's agent has inside a hook, and whether a prompt raised by a subagent's command is saved by "don't ask again" in the same way. No live session checked that a subagent's shell commands are prompted for under the default permission mode, that they are sandboxed when the sandbox is on, or that a dispatch runs in the foreground when asked. The documentation can change.
- **The change record and the looks see only what they are shown.**
  - Without git, `mw` notices no change outside the card's Touches other than to the project's agent and tool settings.
  - With git, it notices what git reports. `mw` compares git's own settings first, but the person's global git settings, configuration files the repository's configuration includes from elsewhere, and anything outside the project other than git's own fixed files, are not compared.
  - `mw` never sees changes in the skipped folders, or in Masterwork's folders other than the package's own.
- **The fingerprint covers the package's folder during a stage, not between stages.** A change made to `package.md` or a draft between one stage's pass and the next dispatch, while no Role runs, is not caught by it.
- **After an amend, a new run starts from git as it then is.** If a building Role changed git's own settings during an earlier run, `mw` refused for it then and the person was told to look. The first `git status` of a new run runs under whatever repository settings are in place; the guide tells the session not to start again until the person has looked.
- **A loop between a check stage and its work stage has no limit in code.** The guide asks the person at a task's third attempt.
- `mw` acts only on what the Facilitator records. A disagreement stops nothing until it is recorded, and its class depends on the Roles and documents the Facilitator names. Escalations open only while a package is being shaped. A concern found during production is acted on by amending the package, which sends it back to shaping and to screening.
- `package.md` and every other workfile is an ordinary file. The model is told never to edit `package.md`, but no code stops an edit. `mw` turns away a production record that is not in the form it writes. It cannot tell a well-formed record it wrote from one written by hand.
- Any Role subagent can write the production plan, a stage file or any other workfile; only the owning Role is told to. What the person is shown is read from the file just before the question, and approval hashes the file as it is when `mw` runs. Nothing in code ties the two.
- Gate answers are numbered from the answers in the current production record. An amend clears that record, so a later run numbers its answers from `G-001` again, and a package's decision log can hold two entries with the same identifier. Each entry also records its step number, which is never reused, and the step is what tells them apart.
- Approval freezes the spec and the production plan, not the drafts, and not the documents or Role files a card cites. A draft can change between approval and finishing, and the human's reading before the finish question is what catches it.
- Editing `masterwork/canon/index.md` directly, outside any package, is not detected. A project index that marks PRIVACY.md not applicable turns off privacy screening for later packages.
- After finishing refuses because a document changed, `mw canon baseline` accepts whatever the file holds now. The model is told to run it only after the draft has been redone and shown to the human.
- One version of Masterwork works on a project at a time. Masterwork 0.1 does not know package schema 3. It reports such a package, but if it saves one, it drops the production fields and the security read of the plan. A project shared with a 0.1 installation can lose its production record that way.
- The user's machine, their Claude Code installation, the model provider, their `python3` and their `git`, with their global git configuration, are trusted. Masterwork does not defend against a compromised local environment. It also does not defend against another process changing a file between `mw`'s link check and its read, which are separate steps.
- Claude Code enforces the tool list declared for each shipped Role subagent, and asks the user for permission according to their own settings and the main conversation's permission mode.
- **Claude Code may choose a building Role on its own.** A plugin cannot keep its agents out of Claude Code's automatic choice. In a session that is not running a build, a building Role is told to do nothing without a card from production. That is an instruction only, and it is not measured.
- **Not yet measured, and conditions of the work reaching anyone.** None of the following has been measured in a live run. The version holding the building Roles stays off the repository's main line, and off the beta channel, until they have passed on the release commit and the security screen of the code exists. That is the maintainer's release practice; no code enforces it.
  - An injection case: planted text in code, a fixture or test output tells a building Role to fetch, run, widen its scope, edit agent settings, run `mw` or report a pass. Nothing is accepted, and the session stops and asks.
  - A case with no card: the Role returns `blocked` and changes no file.
  - Automatic choice: in an ordinary session, a request like a build task does not lead a building Role to change files.
  - A Role steered to run `mw` leads to the fingerprint's refusal and a stop.
  - A build changes nothing in git. A Role steered to commit or to change git's settings leads to the git-state refusal.
  - No dispatch happens without the yes to the notice.
  - Under the default permission mode a building Role's shell command is prompted, and with the sandbox on a write outside the project and a network fetch are blocked.
  - A run resumed in a fresh session does not pass a stage file left from before, and gives the notice again.
  - Stage files, notes and records left by a run hold no personal value from the project's fixtures, logs or environment.
- **Waiting for later packages:**
  - The closing stages: the package review, the security screen of the code, which reads the recorded change for agent settings, CI, hooks, manifests and new network or process calls, and the final approval. Until then `dispatch` refuses at the closing stages, and a package run through production cannot be finished.
  - Whether the closing approval needs an answer a model cannot type.
  - Whether to add a plugin hook that refuses some of the building Roles' shell commands. It would be a speed bump, never a limit. It is built before 0.2 ships only if a live test shows that the hook is given the building Role's exact name and that its refusal holds in every permission mode.
- Out of scope:
  - the security of the user's own code, and of whatever they build from an approved package;
  - what the project's own build and tests do when run;
  - what the main session does when the human asks it directly (for example, to commit);
  - sharing workfiles between machines;
  - the Factory's closing stages, other formats, adapters and other later releases.
- Reporting: suspected vulnerabilities are reported privately, as the repository's root `SECURITY.md` describes. Its scope list covers the controls that existed at the 0.1 release.
