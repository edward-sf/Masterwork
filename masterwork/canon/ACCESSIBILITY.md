# Accessibility

The accessibility standard the product targets, how it meets it, and where it falls short today. Owned by the Accessibility Specialist.

This describes release 0.1, the Workshop core, as it stands. Nothing here was run: no terminal, screen reader, braille display or magnifier was used. Each claim says what kind of evidence stands behind it. "Read in code" means the code was read. "Instruction only" means a prose file asks a model to behave that way, and nothing checks it. "Unchecked" means it depends on how a terminal or assistive technology behaves, and was not tested. No claim here was measured in a live run, and none rests on git history, contributors or issues, which were not read.

## Target

Before adoption, no accessibility target was stated anywhere in the project: the code, the plugin's files and its public documents named no standard, level or policy.

At adoption the human chose one: the principles of WCAG 2.2 level AA (perceivable, operable, understandable, robust), applied to text output, since Masterwork has no graphical interface and no formal standard covers command-line text. In practice that means:

- no colour-only signals: meaning is also carried by words;
- plain, line-oriented output;
- no meaning carried by layout alone (such as box drawing or table position);
- nothing claimed about how a terminal renders text, which belongs to Claude Code.

This is a target, not a conformance claim. Conformance has not been measured. What the code does today is under Practices, and where it falls short is under Known gaps.

Whether any accessibility duty is a legal requirement for this project is unknown. The human did not say they know of one.

## Scope

Masterwork 0.1 has no graphical interface. What its users meet is text:

- The slash commands (`plugin/skills/`) and what the main conversation says through them, including the Facilitator's questions (guide: `plugin/facilitator/FACILITATOR.md`). The wording is produced by a model following those files. It is not fixed text.
- The one-line notice at session start (`plugin/scripts/masterwork/hooks.py`), passed to Claude Code as context for the model, not printed to the person directly by Masterwork.
- The `mw` command-line tool's output and refusals (`plugin/scripts/masterwork/cli.py`, `package.py`, `escalation.py`). The Facilitator runs it. A person sees its output only if the conversation shows it.
- Markdown files written into the person's project (`.masterwork/` workfiles and, on finishing, `masterwork/` documents), built from `plugin/templates/`.

How Claude Code itself displays any of this (colour, rendering, prompts, keyboard handling, screen-reader support) is outside Masterwork's control and out of scope.

## Practices

Read in code (`plugin/scripts/masterwork/`):

- `mw` writes plain, line-oriented text with `print`. No ANSI escape sequences, colour, spinner, progress redraw or box-drawing characters appear in the code (`cli.py`, `package.py`, `escalation.py`, `hooks.py`). Status and results are words, for example `package <name> is now <state>`, `refused: <reason>`, `error: <type>: <message>`, `no open packages`. The only non-ASCII characters in the code are em dashes in a few log lines (`canonedit.py`, `screening.py`, `state.py`), written to the decision log. No test pins this plain output.
- Because there is no colour, no signal in `mw` output depends on colour alone. `NO_COLOR` and whether output is a terminal are neither read nor needed: the code has no such branch.
- Errors are text on standard output, and the exit code differs by kind: 2 for a refusal, 1 for another error. Usage errors also go to standard output (a comment in `cli.py` calls this the contract). A refusal is one line starting `refused:`. Whether each message reads sensibly with no surrounding context was not reviewed message by message.
- `mw` never prompts. It takes every answer as a command-line argument, so it needs no arrow keys or pointing device (no `input()` call).
- Listings mark the current package with a leading `* ` as well as position (`package.py`, `listing`). The marker is text, not colour.

Instruction only:

- The Facilitator guide tells the Facilitator to ask the human questions in everyday words, one decision at a time, with options and a recommendation, and to end each message with the next step (`plugin/facilitator/FACILITATOR.md`). The Roles' shared conventions say the same (`roles/_preamble.md`, generated into each file in `plugin/agents/`). Nothing checks that a live conversation follows this.
- The Roles' own accessibility Stance (no colour-only signals, plain line-oriented output, keyboard first) is written for the projects they review. No file tells the Facilitator or the Roles to apply it to Masterwork's own conversation text.
- `plugin/skills/review/SKILL.md` contains a Markdown table mapping Role names to ids. It is an instruction for the model. The reports the Roles write are free text, and no file read constrains tables, emoji or other decoration in them.

Unchecked: how the session text and Markdown the model produces read through a screen reader, braille display or magnifier, and how Claude Code renders them.

## Testing

No accessibility testing is recorded or was found. The test suite (`tests/`) has no accessibility check, no test of output plainness, and no check for colour, `NO_COLOR` or non-terminal behaviour. The live-run checks in `evals/` were not read for accessibility content and no results file records any. No use of assistive technology on the product is recorded in any file read. Whether it happened outside the repository is unchecked.

## Known gaps

Facts about today, found by reading, measured against the target above. None is tracked by a feature brief yet.

- No test or check pins the plain, colour-free form of `mw` output. A later change could add colour or redrawn lines without any check failing.
- Nothing constrains the text the model writes to the person (Facilitator messages, Role reports, review reports, cards) against the target: for example tables, emoji, box drawing or long unbroken output. Affects screen reader and braille users.
- No testing with a screen reader, braille display or magnifier has been recorded.
- Keyboard and prompt behaviour of the conversation belongs to Claude Code and was not examined.
- Whether each `mw` error message is understandable on its own has not been reviewed.
