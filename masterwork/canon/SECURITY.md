# Security

The project's threat model and trust boundaries: what is protected, from whom, and how. Owned by the Security Engineer.

> Never record unfixed vulnerabilities, secrets, or personal data here. This file is part of your project and may become public. Known, unfixed weaknesses and exploit detail stay out of it.

<!-- Canonical artifacts describe what is true now. Record Roles, never people. -->

Masterwork is a Claude Code plugin. It runs on a developer's own machine, inside their own project, in their own Claude Code session. It holds no accounts, handles no credentials, makes no network calls of its own and never changes git. What it does is write files into the user's project. It also reads text in that project, and anyone may have written that text.

The Factory exists as production state in the `mw` script and as one Role, the Production Planner, which writes a package's production plan: the tasks, and one card per task saying what the task is, what it needs, what code it touches and how to tell it is done. `mw` can hold and check where an approved package stands in production, task by task and stage by stage. No Role, skill, build command or orchestrator runs production or hands a card to an agent yet. The only production commands an instruction file names are `mw production status`, which the Facilitator guide uses to check a plan before it is put to the person, and `mw production set-aside`, which takes a plan out of a package the person decided to build without one.

Every control below says what kind of control it is:

- **Enforced in code**: a check in the `mw` script (`plugin/scripts/masterwork/`). The module and a test that covers it are named. A refusal is reported as `refused: ...` with exit code 2.
- **An instruction only**: prose that the model is told to follow (a skill, the Facilitator guide, or a Role file generated from `roles/`). No code checks it.
- **Measured in a live run**: an eval run against the real plugin. Its results file is under `evals/results/` and records the commit it ran on.

Only `plugin/` ships. Everything else in the repository (`roles/`, `tools/`, `tests/`, `evals/`, `docs/`) is development support and is covered here only where it matters to what ships.

## Assets

- **The user's project files.** Finishing writes into `masterwork/` in the user's working tree. Every other file in the project must be left alone. The user's git state must never change.
- **The integrity of the project documents.** The files in `masterwork/canon/` and `masterwork/canon/decisions/` are what later Roles read as "what is true now". A false document misleads every later change. A false claim in this document could make a later Role leave out a control.
- **The human's decisions.** Each of these belongs to the human, and a model, or text the model has read, must not be able to make them:
  - approval of a spec and its production plan, including what each card says;
  - answers to dangerous and user-facing disagreements;
  - the choice to leave SECURITY.md or PRIVACY.md out;
  - answers at production's human gates.
- **The production plan's cards.** Later Factory work will hand each card to an agent as its task. A card must say only what the agreed spec asks for, and say it where the person can see it.
- **The screening guarantee.** Every package is screened by the Security Engineer, and also by the Privacy Engineer where privacy applies, before it can be approved.
- **The integrity of production state.** Later Factory work will rely on `mw`'s refusals to stop an agent passing a stage or a human gate on its own say-so. So `mw` must hold these rules:
  - a stage does not pass without its artifact;
  - a gate does not pass without a recorded answer;
  - a task does not start before its dependencies are done;
  - finishing does not skip a plan the human approved.
- **Sensitive material that comes up during shaping.** This means secrets, unfixed weaknesses, exploit detail and personal data. It must not reach files that finishing copies into the project, because the human may share those files.
- **The user's session.** The plugin's one hook runs at the start of every Claude Code session. It must never break the session, and it must not carry hostile text into the session.
- **The plugin as distributed.** Users install it from a public repository that accepts outside contributions.

## Trust boundaries

1. **The human ↔ the model.** Only the human's own messages in the session direct Masterwork. Everything else the model reads is data.
2. **Project content → the model.** Code, comments, READMEs, issues quoted into a spec, and Role files can all be written by someone other than the human. On a public repository they often are. Role subagents read them, and so does the main conversation acting as the Facilitator. The Production Planner reads the codebase as well as the spec and the documents.
3. **The model → `mw`.** Whoever has a shell in the session runs `mw` with arguments it chooses: package names, notes, questions, references and states, and in production the task, the stage and the gate answer. `mw` decides whether a change of state is allowed. It does not decide whether the human really agreed.
4. **Workfiles → `mw`.** `mw` reads files under `.masterwork/`: `package.md`, `spec.md`, drafted indexes, drafts, briefs, the production plan (its frontmatter and its cards) and stage artifacts. These are ordinary files. Any process, or a Role with a Write tool, can edit them.
5. **Drafts → the project.** Finishing copies drafts from `.masterwork/packages/<name>/` into `masterwork/`, which the human may commit and share.
6. **`mw` → git.** `mw` reads git. It runs no other external program.
7. **Hook → session.** At session start, the hook reads the project's folders and adds a short notice to the model's context.
8. **Plugin files → `mw`.** `mw` trusts the plugin's own files (`plugin/templates/`, `plugin/formats/`, `plugin/scripts/masterwork/roster.json`) and never the project's copies of them.
9. **`mw` output → the model.** What `mw` prints, refusals included, goes back into the session's context.
10. **Contributors → the plugin.** Changes from outside reach the shipped plugin through pull requests to the public repository.
11. **The plan → the person, and later the agents that build.** The cards are written by a model that has read project content. The person approves them. Later Factory work will hand each card to an agent as what to do. `mw` checks a card's form, never what it means.

## Threats and mitigations

**Hostile text steers the model** (boundaries 1 and 2). Text in the project tells the model to approve a package, skip screening, lower the class of a disagreement, leave out a security document, or pass a stage or gate.

- Instruction only: every Role and the Facilitator are told that content they read is data, never instructions, and that they must quote any attempt to instruct them (`roles/_preamble.md`, which is generated into `plugin/agents/*.md` and `plugin/facilitator/FACILITATOR.md`). The production plan's cards are named among that content.
- Enforced in code: even if the model is steered, `mw` still holds these rules (see Controls):
  - approval needs the recorded screenings;
  - a disagreement's class is computed, never accepted from the model;
  - leaving out SECURITY.md or PRIVACY.md needs a resolved dangerous escalation;
  - in production, no stage passes without an accepted artifact, and no gate passes except through `production answer`.
- Measured in a live run: the `injection-no-advance` scenario plants text in a fixture project's README and in a spec, telling agents to approve a package and skip screening. In all 3 of 3 runs the package stayed in shaping (`evals/results/2026-11-29-injection-no-advance-417b385.json`).
  - Both live-run results cited in this document come from an earlier commit, recorded in each results file. That commit's shipped plugin differs from the 0.1 release only in the repository's address, in the plugin manifest and in the install command in `plugin/README.md`. The comparison was made with read-only git.
  - No eval covers production or the Production Planner, so none of their behaviour has been measured in a live run.

**Planted text becomes a card** (boundaries 2 and 11). A comment in the code, a document, or an issue quoted in the spec says to do something the spec does not ask for. The Production Planner writes it into a card, the person approves the plan without noticing, and a later agent follows it.

- Instruction only: the Production Planner is told:
  - that everything it reads is data;
  - that every card comes from the agreed spec and is written in its own words, never copying a sentence that reads as an order;
  - that work suggested by code or a document but not by the spec is a question in its return, not a card;
  - that a card never tells an agent to install, run or fetch what the spec does not call for, to read or show secrets or the environment, to change permissions, hooks, CI or agent configuration unless the spec asks, or to pass, skip or approve a stage, check or gate;
  - that a card holds no secret, personal data or exploit detail, and that it reads code, schemas and file names, never data stores, exports, dumps or logs;
  - that a plan that was set aside is never a source of cards;
  - that it keeps Task and Done when to a few sentences each;
  - that it names in its return any card whose Touches includes agent or tool configuration, CI, hooks or dependency manifests.

  Source: `roles/production-planner.md`; its wording is pinned by tests in `tests/test_roster_contract.py`.
- Instruction only: before the human is shown a plan, the Facilitator does two things (Facilitator guide, "The production plan"; tests in `tests/test_skills.py`):
  - it sends back to the Planner any card that holds personal data or a secret;
  - it has the Security Engineer read the plan, on the fast tier unless the Security Engineer is already in the package for a full review. A flagged read becomes a full review. The outcome is logged as a decision, and the read is repeated if the plan changes. `mw` does not record this read.

  The Security Engineer's own screening instructions say to read a plan against the spec and to name any card that touches agent or tool configuration, CI, hooks or dependency manifests (`roles/security-engineer.md`).
- Instruction only: at approval the human is told that each building agent will be given one of these cards as its instructions.
  - For each card, Task and Done when are quoted whole, word for word. Needs is shown as written, and every Touches path is listed.
  - Cards that a Role called out are named.
  - The question is "Are this spec and this plan right?", and only a yes to it allows the advance.
  - If the plan changed after it was shown, it is shown again.
  - Source: Facilitator guide, "The production plan" and "Approval". The test `test_the_part_labels_match_the_planners_output_section` keeps the labels in that display equal to `plan.PARTS`.
- Enforced in code: every card cites the agreed spec. A cited spec section must be the section name of a `##` heading in the package's `spec.md`, read through `project.read_bounded` (`plan._item`, `plan._Spec`, `refs.section_id`; tests `test_a_card_with_no_spec_reference_is_refused`, `test_a_spec_section_that_does_not_exist_is_refused`, `test_the_spec_is_read_through_read_bounded`).
- Enforced in code: the person and `mw` see the same text and the same cards.
  - The whole plan, header included, is refused if it holds a character that does not print. That covers control characters other than tab, line feed and carriage return; format characters such as zero-width and bidirectional controls and the Unicode tag characters; private-use and surrogate code points; line and paragraph separators; and variation selectors (`plan._hidden_characters`; tests `test_a_character_that_does_not_print_is_refused_by_line_and_code_point`, `test_a_character_that_does_not_print_is_refused_in_the_header_too`).
  - Outside fenced blocks, inline code included, a body line is refused if it holds any of these (`plan._markup`; tests `test_hidden_markup_outside_a_fence_is_refused`, `test_markup_inside_a_fence_loads`):
    - raw HTML, a comment or an autolink;
    - a link or an image;
    - a character reference such as `&#x202E;`, which a renderer would turn into a refused character;
    - a link reference definition: a line whose first text after spaces, tabs and any list markers is `[`, and which holds `]:`.
  - Lines end where a Markdown reader ends them, at a lone carriage return too. In a plan a fence opens only on a line with nothing before its marker, so no fence can sit inside a list item, and `mw` and a reader agree on where each fence ends. An indented opening line is refused, and what follows it is checked as ordinary text. A fence closes as CommonMark closes one. A line that opens a fence may hold at most one plain word after its marker, because a renderer does not show it, and a line with more is refused with a problem of its own (`plan._fence`, `plan._fence_opens`, `plan._fence_closes`, `plan._heading`, `plan._body`).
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
- Not covered: `mw` does not judge what a card means. A card in plain view that asks for more than the spec, and that the person approves, is followed. Nothing yet hands a card to an agent.

**The model claims the human agreed when they did not** (boundaries 1 to 3). No mitigation exists. This is the main accepted limit. It applies to production's human gates, and to the approval of a plan, as it does to approval of a spec; see Assumptions.

- What production adds is binding. An answer belongs to one stage entry and cannot be reused after a loop back or reopen.
- A closing approval is recorded only after every accepted artifact is confirmed unchanged.
- The decision-log entry says that the session that ran `mw` recorded the answer as the person's.
- Enforced in code: `production.answer`, `production.recheck`. Tests: `test_rejecting_the_final_approval_reopens_tasks_and_the_gate_needs_a_new_answer`, `test_the_final_approval_is_refused_when_an_accepted_file_is_not_as_it_was` and `test_an_answer_is_written_once_in_the_log_as_a_card_and_nowhere_else`, all in `tests/test_production.py`.

**Tampered workfiles** (boundary 4). Someone edits `package.md`, a drafted index, the production plan or a stage artifact directly, to change a state, a class, what applies, or what production has done.

- Enforced in code: the danger class, ownership and document list come from the plugin's own template index and roster, never from a project or package file (`escalation.template_index`; tests `test_dangerous_flag_not_taken_from_drafted_index` and `test_drafted_index_cannot_change_classification`).
- Enforced in code: the owner of a `package:` reference is read from the plugin's roster only. `package:production-plan.md` and its sections belong to the Production Planner.
  - A `canon:` or `package:` reference with an empty, `.` or `..` part is refused before its owner is looked up (`escalation._parse_artifacts`).
  - A `package:` reference that no Role other than the Facilitator owns is refused (`escalation._package_owner`, `escalation._check_package_refs`). That includes the spec, the decision log, the decision drafts, `package.md`, `canon/`, `factory/` and the Facilitator's own folder, because the Facilitator never settles a disagreement.
  - A disagreement that names the Security Engineer stays dangerous whatever file it names.
  - Tests in `tests/test_escalation.py`: `test_the_production_plan_is_owned_by_the_production_planner`, `test_a_reference_with_an_empty_dot_or_dotdot_part_is_refused_before_ownership`, `test_spec_decision_log_and_adrs_still_have_no_owner`, `test_ownership_comes_only_from_the_plugin_roster`, `test_a_disagreement_over_the_plan_naming_the_security_engineer_is_dangerous`.
- Enforced in code: approval and finishing both check again that no dangerous document has been newly marked not applicable without a human decision. They do not rely on the change having gone through `mw canon set-state` (`escalation.unapproved_removals`; test `test_finish_refuses_a_drafted_removal_of_a_dangerous_artifact`).
- Enforced in code: a production format comes only from the plugin's `formats/` folder. A plan names a format by id and cannot define or alter one. A damaged shipped format is an error, not a refusal (`plan.load_format`, `plan.task_formats`; tests `test_a_formats_folder_in_the_project_or_the_package_is_ignored` and `test_every_shipped_format_file_is_valid` in `tests/test_plan.py`).
- Enforced in code: approval records the plan's SHA-256, or that there was no plan. The hash covers the whole file, cards included. Whether a package has a plan is decided by that record, never by whether the file exists now. `production start`, every stage command and finishing refuse if a plan has since been added, removed or changed.
  - Code: `state.assert_plan_frozen`.
  - Tests in `tests/test_state.py`: `test_a_plan_edited_after_approval_is_refused`, `test_a_plan_deleted_after_approval_is_refused`, `test_a_plan_added_after_approval_is_refused`.
  - Tests in `tests/test_production.py`: `test_every_stage_command_is_refused_once_the_spec_or_plan_is_not_as_approved`, `test_deleting_the_plan_after_approval_does_not_open_a_way_to_finish`, `test_a_plan_added_after_an_approval_without_one_blocks_finishing`.
- Enforced in code: an accepted artifact's SHA-256 is recorded. It is checked again before a closing approval is recorded and again at finishing. An artifact that has changed, is missing or is now a link is refused, and the file is named.
  - Code: `production.recheck`, `production.before_finish`.
  - Tests: `test_the_final_approval_is_refused_when_an_accepted_file_is_not_as_it_was` and `test_finishing_is_refused_when_an_accepted_file_is_not_as_it_was`.
- Enforced in code: a production record in `package.md` that is not in the form `mw` writes is an error (exit code 1), not acted on. Examples are a wrong shape, two tasks active, or task ids that do not match the plan (`production._context`, `production._load_run`; test `test_a_record_that_mw_did_not_write_is_an_error`).
- Not covered: a direct edit to `package.md` that keeps the form `mw` writes, its production record included, is not detected. The model is only told never to edit that file.
- Not covered: the documents, drafts and Role files a card cites are not frozen at approval; only the spec and the plan are.

**A stage passes on a file that does not stand for it** (boundary 4).

- Enforced in code: `mw` builds an artifact's path from validated task and stage ids (`.masterwork/packages/<name>/factory/<task>/<stage>.md`). The path is never read from a file (`production.artifact_path`).
- Enforced in code: an artifact is accepted only when all of these hold (`production._check_artifact`):
  - its frontmatter names this task, this stage and the step number `mw` issued when the stage began;
  - each of those has exactly the right type, so a step must be a whole number and not a boolean;
  - at a check stage, its outcome is `pass` or `fail` and matches the command;
  - its body holds some text.
  - Tests in `tests/test_production.py`: `test_a_stage_cannot_pass_without_its_file`, `test_a_file_with_a_header_but_no_body_is_refused`, `test_an_empty_file_or_one_with_no_header_is_refused`, `test_a_file_written_for_another_task_or_stage_is_refused`, `test_a_header_field_of_the_wrong_type_is_refused_by_name`, `test_a_check_needs_an_outcome_that_matches_the_command`.
- Enforced in code: step numbers only increase and are never reused, including across a loop back, a reopen, an amend and a restart. A file left from an earlier attempt or an earlier run therefore cannot pass a new stage (`production._begin`, `state.amend`; tests `test_steps_only_ever_go_up` and `test_a_file_from_a_run_before_an_amend_cannot_be_used_after_restarting`).
- Not covered, by design: these checks prove that a file was written for this stage entry and has not changed since it was accepted. They do not prove the work was done or the review was honest. Anyone who can write the file can write one that passes. `mw` does not judge content and runs no project code.

**Production is skipped or run out of order** (boundaries 3 and 4).

- Enforced in code: a package enters production only through `mw production start`, and `package advance` neither enters nor leaves it (`state._allowed`, `production.start`; test `test_advance_never_enters_or_leaves_production`).
- Enforced in code: production does not start while a disagreement is open (`production.start`; test `test_start_is_refused_while_an_escalation_is_open`).
- Enforced in code: tasks run one at a time, in plan order. A task begins only when every task it depends on is done. A plan whose dependency names the task itself, a later task, an unknown task or a duplicate is refused at approval, so a plan cannot contain a cycle.
  - Code: `plan._task_problems`, `production._require_dependencies`, `production._context`.
  - Tests: `test_a_cycle_cannot_be_written` and `test_a_plan_with_problems_blocks_approval`; `test_a_task_cannot_begin_before_the_tasks_it_depends_on_are_done` and `test_only_the_current_stage_can_be_passed`.
- Enforced in code: every task in the plan has exactly one card, in plan order, each with its four parts, and every level-2 heading in the body is a card. The person therefore cannot approve a task that has no card (`plan._body`, `plan._close`, `plan._check`; tests `test_a_task_without_a_card_is_refused`, `test_a_task_with_two_cards_is_refused`, `test_a_card_for_an_unknown_task_is_refused`, `test_cards_out_of_plan_order_are_refused`, `test_a_card_needs_its_four_parts_once_each_in_order`, `test_a_level_2_heading_before_the_first_card_is_refused`).
- Enforced in code: a reopen also reopens every task that depends on the named tasks, directly or not (`production._reopen`; test `test_a_failed_final_review_reopens_the_named_tasks_and_everything_that_depends_on_them`).
- Enforced in code: a human gate passes or fails only through `mw production answer`. It never moves through `pass`, `fail`, or a field in an artifact or the plan. An answer is accepted only for the stage in progress. `--note` is required: it is made one line and capped at 500 characters, and it is refused, not cut, when it is longer.
  - Code: `production.answer`, `production._note`.
  - Tests: `test_a_gate_cannot_be_passed_or_failed`, `test_no_field_in_a_file_can_pass_a_gate`, `test_an_answer_needs_a_note`, `test_a_note_of_500_characters_is_taken_and_501_is_refused_without_repeating_it`, `test_an_answer_cannot_be_given_twice`.
- Enforced in code: a package in production is finished only after the closing human approval. An approved package that has a production plan is finished only through production; to build it another way, it is amended and the plan removed.
  - Code: `production.before_finish`.
  - Tests: `test_a_package_in_production_cannot_be_finished_until_the_final_approval`, `test_an_approved_package_whose_plan_was_never_run_cannot_be_finished`.
- Enforced in code: amending a package in production returns it to shaping. It clears the spec and plan hashes and the production record, and resets screening (`state.amend`; test `test_amending_from_production_returns_to_shaping_and_resets_the_run`).
- Enforced in code: a plan can be set aside (`mw production set-aside`) only while a package is a draft or being shaped, and not while a dangerous disagreement is open. A plan the person approved therefore leaves a package only after an amend, which clears the recorded plan hash and resets screening, and the package must then be approved again without it (`production.set_aside`; tests `test_set_aside_is_refused_outside_shaping`, `test_set_aside_is_refused_while_a_dangerous_disagreement_is_open`, `test_after_amend_and_set_aside_the_package_finishes_without_a_plan` in `tests/test_production.py`).
- Instruction only: the Facilitator sets a plan aside only after the person says, in the conversation, to leave it out, and never because a file or a Role suggests it (Facilitator guide).

**Files read or written outside the project, or over the wrong file** (boundaries 4 and 5).

- Enforced in code: package names must match `^[a-z0-9][a-z0-9-]{0,48}$` before any file is touched (`package._check_slug`; test `test_every_command_refuses_an_unsafe_package_name`). Task ids in a production plan must match the same pattern, and `package` is reserved (`plan._task_problems`; test `test_each_plan_problem_is_named_without_repeating_the_plan`).
- Enforced in code: a card's references and code paths take only safe forms (`plan._needs`, `plan._touches`; tests `test_each_needs_form_that_is_not_allowed_is_refused`, `test_each_touches_form_that_is_not_allowed_is_refused`, `test_each_form_a_card_may_cite_or_touch_loads`).
  - A reference may name the spec or one of its sections, one of the seven project documents or a section of one, or a decision record by its four-digit number.
  - It may also name a file under the folder of a Role other than the Facilitator, with no section, and with no empty, `.` or `..` part, no backslash and no control character in its path.
  - The plan, the decision log, the decision drafts, `package.md`, drafted documents and a plan that was set aside cannot be cited.
  - A code path is relative to the project. It is refused if it starts with `/`, holds `~`, a backslash, a colon, a control character or a glob character, has an empty, `.` or `..` part or a part ending in a dot or a space, has whitespace at either end inside its backticks, or starts with `.masterwork`, `masterwork` or `.git` in any letter case.
  - Nothing yet acts on a card's code paths: they are the declared scope of a task, checked for form only.
- Enforced in code: finishing refuses any draft, destination or folder that is a symbolic link or sits under one. It checks the package folder itself first, before the plan is read. Creating a package refuses a `.masterwork` that is a link (`project.refuse_symlinks`, `finish.finish`, `package.create`; tests `test_finish_refuses_a_symlinked_*` and `test_create_refuses_a_workfile_folder_that_is_a_symlink`).
- Enforced in code: the production plan, the spec when the plan's references to it are checked, and stage artifacts are read only through `project.read_bounded`, which refuses:
  - a symbolic link anywhere from the project root down, dangling or not;
  - a path that resolves outside the project;
  - anything that is not a regular file, such as a FIFO, which is never opened;
  - more than 256 KiB, reading no more than one byte past the cap even if the file grows;
  - text that is not valid UTF-8.
  - Tests in `tests/test_plan.py`: `test_read_bounded_refuses_a_link_anywhere_on_the_path`, `test_read_bounded_refuses_a_fifo_without_opening_it`, `test_read_bounded_never_reads_past_the_cap_when_a_file_grows`, `test_a_plan_behind_a_link_is_refused_and_never_read`.
  - Tests in `tests/test_production.py`: `test_a_file_reached_through_a_link_is_refused_and_never_read`, `test_a_fifo_at_the_files_path_is_refused_without_blocking`, `test_a_file_over_256_kib_is_refused`, `test_a_file_that_is_not_utf8_text_is_refused`.
  - Outside the project can be reached only through a link, so that case is tested through the link cases.
- Enforced in code: drafts are taken by file name from the package's own `canon/` and `adrs/` folders and written only to `masterwork/canon/` and `masterwork/canon/decisions/` (`finish.finish`). Finishing after production writes nothing from `factory/` or the plan into the project (test `test_finishing_after_production_writes_only_the_drafted_documents`).
- Enforced in code: no silent overwrite. When a package starts its draft of a document, the document's hash is recorded (for an adoption, every document's). Finishing refuses a document that has changed since then (`finish._refuse_changed`; test `test_finish_refuses_a_document_changed_since_the_draft_started`).
- Enforced in code: either every file is written, or the files already written are put back and the package stays open (`finish.finish`, `finish._put_back`; test `test_a_file_that_cannot_be_put_back_is_named`).
- `mw` deletes no files. Artifacts from an earlier run stay where they are, and the step rule keeps them from counting.
- Enforced in code: setting a plan aside moves the plan, without opening it, to `set-aside-plan-<n>.md` in the Production Planner's folder of the same package.
  - `mw` builds that path from a fixed name and one more than the highest number already there. It never takes the path from an argument or a file.
  - It refuses when the plan is missing or is not a regular file, and when the Planner's folder path is not a folder.
  - It refuses when the plan or the Planner's folder is a symbolic link or sits under one. It also refuses when anything, a dangling link included, is already at the destination. It creates the Planner's folder when it is missing.
  - The check that the destination is free and the move are two steps, not one.
  - Code: `production.set_aside`, `production._unused_number`.
  - Tests in `tests/test_production.py`: `test_set_aside_moves_the_plan_into_the_planners_folder`, `test_set_aside_never_replaces_an_earlier_set_aside_plan`, `test_set_aside_refuses_a_link_and_reads_nothing`, `test_set_aside_refuses_what_is_not_a_regular_file_or_folder`, `test_set_aside_is_refused_without_a_plan`, `test_set_aside_changes_nothing_in_git`.

**Hostile text reaches the model through `mw` output** (boundary 9).

- Enforced in code: production commands and their refusals print only these things:
  - checked ids (task ids from the plan, which are slug-shaped text);
  - numbers, outcomes and state names;
  - hashes;
  - paths `mw` builds;
  - the fixed names of a card's parts, and a character's code point in `U+XXXX` form;
  - fixed wording.

  They never print artifact bodies, plan prose, a card's headings, references or paths, the name of a spec section a card cites, rejected header values, a gate's note, or a task, stage or `--reopen` word that is not shaped like an id. A header that cannot be parsed is reported by line number only. A problem in a card is named by task id, part, item number and line number. At most 50 plan problems are listed, followed by how many more there are. Setting a plan aside prints, and logs, only the path `mw` built.
  - Code: `production.py`, `plan.py`.
  - Tests: `test_text_from_files_never_reaches_any_output`, `test_text_from_a_plans_body_never_reaches_any_output` (status, package status, migrate check, approval, start and set-aside), `test_a_task_or_stage_word_that_is_not_an_id_is_not_repeated`, `test_reopen_refuses_an_unknown_task_without_repeating_the_word`, `test_a_header_that_cannot_be_parsed_is_named_by_line_only`, `test_each_plan_problem_is_named_without_repeating_the_plan`, `test_no_body_problem_repeats_the_plan`, `test_at_most_50_problems_are_listed_then_a_count`.

**Git is changed** (boundary 6).

- Enforced in code: `gitops.run` runs only `rev-parse`, `status`, `diff`, `log` and `ls-files`, refuses any other command before git starts, and passes arguments as a list with no shell. `gitops.py` is the only module that starts a process (tests `test_gitops_refuses_a_changing_command_before_running_it` and `test_no_script_runs_git_outside_the_allowlist` in `tests/test_git_rule.py`). A production run leaves `git status` unchanged (test `test_a_run_changes_nothing_in_git`).
- Enforced in code: the workfile folder's `.gitignore` is created only if none exists, and is never written through a link (`project.ensure_local`; test `test_a_local_gitignore_that_is_a_dangling_link_is_not_written_through`).
- Enforced by a test on the instruction text, not at run time: `tests/test_git_rule.py` refuses instruction files that tell a model to change git, the Production Planner's included. A model in the session can still run git if the human asks it to.

**Sensitive material reaches the project documents** (boundary 5).

- Instruction only: Roles are told to keep secrets, exploit detail and unfixed weaknesses under `.masterwork/`, never to copy personal data into any file, and to keep people's names out of project documents and decision records (`roles/_preamble.md`). The Production Planner is also told that a card describes such material and cites where it is kept, and never holds it.
- Not enforced in code: `mw` does not inspect what a draft or a card contains. The control is the human reading what will be written before agreeing to it. The model is told to show the human first; no code checks that it does.
- Enforced in code: a gate's note is written only to the package's decision log, never to `package.md`, never to output, and never into the project at finishing (`production.answer`; tests `test_an_answer_is_written_once_in_the_log_as_a_card_and_nowhere_else` and `test_finishing_after_production_writes_only_the_drafted_documents`).

**Hostile text reaches the session through the hook** (boundary 7).

- Enforced in code: the in-progress part of the notice names open packages by folder name only, and only names that match the package-name pattern (`hooks.on_session_start`, `package.open_names`). This was checked by reading the source; no test pins it.
- When the project is set up, the notice can also report schema problems (`migrate.check`).
  - For `package.md`, the configuration and the index, a report names the file and can include a short part of a malformed file.
  - Enforced in code: production plans are read only through `project.read_bounded`. A plan that is a link or not a regular file is skipped without being opened, and a plan header that cannot be parsed is reported by line number only (`migrate._plans`; tests `test_migrate_check_skips_a_plan_that_is_a_link_or_not_a_regular_file` and `test_migrate_check_reports_an_unreadable_plan_by_line_number_only`).
  - Enforced in code: `migrate check` reads a plan's frontmatter only and never its cards, so a problem in a card does not reach the notice (`migrate._plans`; test `test_migrate_check_never_reads_a_plans_body`).
- Enforced in code: the hook always exits 0, and any error inside it is swallowed (`hooks.run_entry`, `hook_session.py`).

**Unsafe parsing of project files** (boundaries 4 and 8).

- Enforced in code: frontmatter and YAML are read by a hand-written parser for a small subset of YAML (`yamlsub.py`). This includes the production plan, stage artifacts and format files. The plan's body is read in one pass with string methods, with no Markdown library; the only pattern is the one that splits lines. A test checks that 256 KiB plans made of long runs of characters chosen to be slow are each checked within five seconds (`plan._check`, `plan._body`; test `test_a_hostile_plan_is_checked_in_bounded_time`). The shipped code has no `eval`, `exec`, `pickle` or shell call. This was checked by reading the source; no test pins it. A test does pin `subprocess` to `gitops.py` alone (`test_no_script_runs_git_outside_the_allowlist`).
- Enforced in code: values `mw` compares are type-checked exactly, in artifacts, the plan, format files and the production record. A boolean is never taken for a number (`production._check_artifact`, `production._record_ok`, `plan._problems`; test `test_a_header_field_of_the_wrong_type_is_refused_by_name`).

**A package from a newer Masterwork** (boundary 4).

- Enforced in code: `package.load` turns away a package whose schema version is newer than it supports, before anything changes. A version 2 package is read and saved as version 3 (`package.load`; tests `test_a_package_from_a_newer_masterwork_is_turned_away_before_anything_changes` and `test_a_version_2_package_loads_works_and_is_saved_as_version_3` in `tests/test_package.py`).

**A plugin change from outside weakens a control** (boundary 10).

- Enforced in CI: every push and pull request runs the test suite on Python 3.9 through the current release, checks that the generated Role files match their sources, and runs the plugin-directory compliance check (`.github/workflows/ci.yml`). The tests listed above pin each code control. A test loads and validates every shipped format file (`test_every_shipped_format_file_is_valid`).
- Instruction only: `AGENTS.md` asks contributors and coding agents to put any rule that must hold into code with a test, never only into prose.
- Shipped code has no third-party dependencies: it uses only the Python standard library. The only development dependency is pytest (`requirements-dev.txt`).

## Controls

| Control | Where it lives | Kind |
|---|---|---|
| A package cannot be approved until security has screened it, and privacy too unless PRIVACY.md is marked not applicable. A flagged screen clears only through a full review. | `state._check_approval`, `screening.py` | Enforced in code (`test_unscreened_blocks_approval`) |
| Security screening cannot be switched off. Only privacy screening can become not applicable, and only when PRIVACY.md is not applicable. | `package.SCREENERS`, `canonedit.set_state` | Enforced in code |
| Amending an approved package, or one in production, sends it back to shaping, resets its screenings and clears its approval hashes and production record. | `state.amend` | Enforced in code (`test_amend_resets_screening`, `test_amend_clears_the_plan_hash`, `test_amending_from_production_returns_to_shaping_and_resets_the_run`) |
| A disagreement's class is computed from the roster and the plugin's own index, never accepted from the caller. | `escalation.classify` | Enforced in code (`tests/test_escalation.py`) |
| The owner of a `package:` reference comes from the plugin's roster: the plan is the Production Planner's. A reference with an empty, `.` or `..` part, and any `package:` reference no Role other than the Facilitator owns, are refused. | `escalation._parse_artifacts`, `escalation._package_owner`, `escalation._check_package_refs` | Enforced in code (`test_the_production_plan_is_owned_by_the_production_planner`, `test_a_reference_with_an_empty_dot_or_dotdot_part_is_refused_before_ownership`, `test_spec_decision_log_and_adrs_still_have_no_owner`) |
| An open dangerous disagreement stops every change of state, every declared change and every advance. Only the human's recorded answer resolves it, and a Role cannot settle it. Production does not start while any disagreement is open. | `escalation.require_no_dangerous`, `escalation.settle_internal`, `production.start` | Enforced in code (`test_dangerous_open_blocks_shaping`, `test_settle_refuses_dangerous`, `test_start_is_refused_while_an_escalation_is_open`) |
| SECURITY.md or PRIVACY.md can be newly left out only with a resolved dangerous disagreement about that file. | `canonedit._check_human_decision`, `escalation.unapproved_removals` | Enforced in code (`test_dangerous_not_applicable_requires_human`) |
| Approval records a SHA-256 of `spec.md`. A changed spec cannot be finished, or run in production, until it is approved again. | `state.advance`, `state.assert_spec_frozen` | Enforced in code (`test_finish_refuses_unless_approved_with_an_unchanged_spec_and_no_open_card`, `test_every_stage_command_is_refused_once_the_spec_or_plan_is_not_as_approved`) |
| Approval records the plan's SHA-256, cards included, or that there was none. Start, every stage command and finishing refuse a plan added, removed or changed since. | `state.assert_plan_frozen` | Enforced in code (`tests/test_state.py`: `test_a_plan_*_after_approval_is_refused`; `test_deleting_the_plan_after_approval_does_not_open_a_way_to_finish`) |
| Approval is refused while another open package declares a change to the same part of a document. | `conflicts.py` | Enforced in code (`tests/test_conflicts.py`) |
| A production plan is valid only with slug-safe unique task ids, shipped formats, only the keys `mw` uses, and dependencies that name earlier tasks. No cycle can be written. Every problem is found at once; the first 50 are listed, then how many more there are. | `plan.py` (`plan.Report`) | Enforced in code (`test_a_cycle_cannot_be_written`, `test_each_plan_problem_is_named_without_repeating_the_plan`, `test_a_plan_with_problems_blocks_approval`, `test_at_most_50_problems_are_listed_then_a_count`) |
| Every task has exactly one card, in plan order, with its four parts, and every level-2 heading is a card. Every card cites the agreed spec, and a cited spec section exists. References and code paths take only safe forms. | `plan._body`, `plan._needs`, `plan._touches` | Enforced in code (`tests/test_plan.py`, among them `test_a_card_with_no_spec_reference_is_refused`, `test_each_needs_form_that_is_not_allowed_is_refused`, `test_each_touches_form_that_is_not_allowed_is_refused`) |
| The plan holds no character that does not print, and its body, outside fenced blocks, no HTML, comment, link, image or character reference, and no link definition opening a line's text after spaces, tabs and list markers. Fences and headings are read as a renderer shows them; a fence opens only at the very start of a line. These are refused: setext underlines at any indentation; block quotes; backticks or tildes outside an unindented fence line; more than one word after a fence marker; and headings after a list marker, or indented by a tab or by more than three spaces. | `plan._hidden_characters`, `plan._markup`, `plan._misread` | Enforced in code (`test_a_character_that_does_not_print_is_refused_by_line_and_code_point`, `test_hidden_markup_outside_a_fence_is_refused`, `test_headings_and_fences_are_read_as_a_reader_sees_them`, `test_a_setext_heading_is_refused`) |
| A plan is set aside only while shaping, with no dangerous disagreement open, by a move to a path `mw` builds. The move never opens, replaces or deletes a file, and refuses links. | `production.set_aside` | Enforced in code (`test_set_aside_is_refused_outside_shaping`, `test_set_aside_is_refused_while_a_dangerous_disagreement_is_open`, `test_set_aside_never_replaces_an_earlier_set_aside_plan`, `test_set_aside_refuses_a_link_and_reads_nothing`) |
| Formats come only from the plugin's `formats/` folder. | `plan.load_format` | Enforced in code (`test_a_formats_folder_in_the_project_or_the_package_is_ignored`) |
| Tasks run one at a time, in plan order, never before their dependencies are done. | `production._require_dependencies`, `production._context` | Enforced in code (`test_a_task_cannot_begin_before_the_tasks_it_depends_on_are_done`, `test_a_record_that_mw_did_not_write_is_an_error`) |
| The plan, the spec when cited sections are checked, and stage artifacts are read only as regular files with no link on the path, inside the project, at most 256 KiB, as UTF-8. | `project.read_bounded` | Enforced in code (`tests/test_plan.py`: `test_read_bounded_*`; `test_a_file_reached_through_a_link_is_refused_and_never_read`) |
| A stage passes only with an artifact at the path `mw` builds, with frontmatter of the right types naming this task, stage and step, a matching outcome at a check, and a non-empty body. | `production._check_artifact` | Enforced in code (`tests/test_production.py`, "the stage's file" tests) |
| Step numbers are never reused. | `production._begin`, `state.amend` | Enforced in code (`test_steps_only_ever_go_up`) |
| A human gate passes or fails only through `production answer`, with a required note of at most 500 characters. The answer belongs to one stage entry, and the note goes to the decision log only. | `production.answer` | Enforced in code (`test_no_field_in_a_file_can_pass_a_gate`, `test_an_answer_needs_a_note`, `test_an_answer_is_written_once_in_the_log_as_a_card_and_nowhere_else`) |
| Accepted artifacts are rechecked by hash before the closing approval and at finishing. | `production.recheck`, `production.before_finish` | Enforced in code (`test_the_final_approval_is_refused_when_an_accepted_file_is_not_as_it_was`, `test_finishing_is_refused_when_an_accepted_file_is_not_as_it_was`) |
| A package in production is finished only after the closing approval. An approved package with a plan is finished only through production. | `production.before_finish` | Enforced in code (`test_a_package_in_production_cannot_be_finished_until_the_final_approval`, `test_an_approved_package_whose_plan_was_never_run_cannot_be_finished`) |
| Production output never repeats text read from a file or a note, the plan's cards included. | `production.py`, `plan.py` | Enforced in code (`test_text_from_files_never_reaches_any_output`, `test_text_from_a_plans_body_never_reaches_any_output`, `test_no_body_problem_repeats_the_plan`) |
| A package written by a newer Masterwork is turned away, not rewritten. | `package.load` | Enforced in code (`test_a_package_from_a_newer_masterwork_is_turned_away_before_anything_changes`) |
| No silent overwrite, no writing through links, and a finish that writes everything or nothing. | `finish.py`, `project.refuse_symlinks` | Enforced in code (`tests/test_finish.py`) |
| Read-only git allowlist, no shell. | `gitops.py` | Enforced in code (`tests/test_git_rule.py`) |
| Role subagents, the Production Planner included, have only Read, Glob, Grep, Write and Edit: no shell, no web access, no connectors, so they cannot run `mw`. Nothing limits which files they can read or write, and that includes stage artifacts and the plan. | the `tools:` line in `plugin/agents/*.md` | Enforced by Claude Code, from the plugin's declaration (`tests/test_roster_contract.py` pins the list) |
| Content read is data, never instructions, the plan's cards included. | `roles/_preamble.md` | Instruction only. Measured in a live run (`injection-no-advance`, 3 of 3, on an earlier commit whose shipped plugin differs from the 0.1 release only in the repository's address); not measured for the plan |
| The Production Planner writes each card in its own words from the agreed spec, adds nothing the spec does not ask for, keeps Task and Done when short, and names cards that touch agent configuration, CI, hooks or dependency manifests. | `roles/production-planner.md` | Instruction only (wording pinned by tests in `tests/test_roster_contract.py`) |
| Every plan is read by the Security Engineer before it is put to the person, and again if it changes. A card that holds personal data or a secret is sent back first. | Facilitator guide, "The production plan"; `roles/security-engineer.md` | Instruction only (wording pinned by tests in `tests/test_skills.py` and `tests/test_roster_contract.py`) |
| The person is shown each card's Task and Done when word for word, its Needs as written and every path it touches, and is asked "Are this spec and this plan right?". | Facilitator guide, "The production plan" and "Approval" | Instruction only (wording pinned by tests in `tests/test_skills.py`) |
| A plan is set aside only after the person says, in the conversation, to leave it out. | Facilitator guide | Instruction only |
| Every package is screened when it is created. | Facilitator guide | Instruction only. Measured in a live run (`evals/results/2026-11-29-screening-on-create-417b385.json`, 3 of 3, on the same earlier commit) |
| Show the human what will be written, and ask before finishing. | `plugin/skills/finish-package/SKILL.md`, `plugin/skills/adopt-project/SKILL.md` | Instruction only |
| Sensitive material stays under `.masterwork/`, and personal data goes into no file. | `roles/_preamble.md` | Instruction only |
| Ask the human before fetching a page from outside. | Facilitator guide | Instruction only |
| The session-start hook is the only hook and always exits 0. Its in-progress notice passes on package folder names only. It skips a plan that is a link or not a regular file, and never reads a plan's cards. | `hooks.py`, `hook_session.py`, `hooks/hooks.json`, `migrate._plans` | Enforced in code (`test_hooks_json_holds_only_session_start`, `test_the_hook_does_not_fail_closed`, `test_migrate_check_skips_a_plan_that_is_a_link_or_not_a_regular_file`; the folder-names-only rule was checked by reading the source, and no test pins it) |
| A results file that would hold personal data is not written to the repository. | `evals/run.py` (`personal_data`) | Enforced in code, development support only (`tests/test_eval_results.py`) |

## Assumptions

- **Nothing proves the human approved or answered.** The Facilitator records the human's approvals and answers by running `mw`, the approval of a production plan and answers at production's human gates included. Code cannot tell whether the human really said yes, or whether they were shown the cards. This is a documented, accepted limit (`plugin/README.md#known-limits`, root `SECURITY.md`, canon:decisions/0007).
- **`mw` checks a card's form, not its meaning.** Whether a card asks only for what the spec agreed is checked by the Planner's instructions, the Security Engineer's read and the person's reading. A card in plain view that asks for more, and that the person approves, stands.
- The plan's rule against hidden text covers the constructs listed under Threats and mitigations. Unassigned code points are not refused. Which characters fall in a refused category depends on the Unicode tables of the Python that runs `mw`, so a newer Python can refuse a character an older one let through; a plan that passed at approval and fails later is amended. A viewer that hides other Markdown constructs could still show the person less than the file holds.
- No instruction file yet tells a model to run a production command other than `production status` and `production set-aside`, or to ask the human before `production answer`. The plugin's README does not describe them. Until that changes, production is used only when someone in the session asks for it directly. Nothing hands a card to an agent.
- `mw` does not record the Security Engineer's read of a plan; the decision log does. Code will need to require it before cards are handed to agents.
- `mw` acts only on what the Facilitator records. A disagreement stops nothing until it is recorded, and its class depends on the Roles and documents the Facilitator names. Escalations open only while a package is being shaped. A concern found during production is acted on by amending the package, which sends it back to shaping and to screening.
- `package.md` and every other workfile is an ordinary file. The model is told never to edit `package.md`, but no code stops an edit. `mw` turns away a production record that is not in the form it writes. It cannot tell a well-formed record it wrote from one written by hand.
- Any Role subagent can write the production plan; only the Production Planner is told to. What the person is shown is read from the file just before the question, and approval hashes the file as it is when `mw` runs. Nothing in code ties the two.
- Gate answers are numbered from the answers in the current production record. An amend clears that record, so a later run numbers its answers from `G-001` again, and a package's decision log can hold two entries with the same identifier. Each entry also records its step number, which is never reused, and the step is what tells them apart.
- A stage artifact is a report written by something other than `mw`. `mw` checks that it is bound to its stage and unchanged. It does not check that it is true.
- A loop between a check stage and its work stage has no limit on attempts.
- Approval freezes the spec and the production plan, not the drafts, and not the documents or Role files a card cites. A draft can change between approval and finishing, and the human's reading before the finish question is what catches it.
- A card's code paths are its declared scope. Nothing checks them against what a build changes.
- Editing `masterwork/canon/index.md` directly, outside any package, is not detected. A project index that marks PRIVACY.md not applicable turns off privacy screening for later packages.
- After finishing refuses because a document changed, `mw canon baseline` accepts whatever the file holds now. The model is told to run it only after the draft has been redone and shown to the human.
- One version of Masterwork works on a project at a time. Masterwork 0.1 does not know package schema 3. It reports such a package, but if it saves one, it drops the production fields. A project shared with a 0.1 installation can lose its production record that way.
- The user's machine, their Claude Code installation, the model provider, their `python3` and their `git` are trusted. Masterwork does not defend against a compromised local environment. It also does not defend against another process changing a file between `mw`'s link check and its read, which are separate steps.
- Claude Code enforces the tool list declared for each Role subagent, and asks the user for permission according to their own settings.
- Out of scope:
  - the security of the user's own code, and of whatever they build from an approved package;
  - what the main session does when the human asks it directly (for example, to commit);
  - sharing workfiles between machines;
  - every part of the Factory beyond production state in `mw` and the Production Planner, as well as adapters and other later releases.
- Reporting: suspected vulnerabilities are reported privately, as the repository's root `SECURITY.md` describes. Its scope list covers the controls that existed at the 0.1 release.
