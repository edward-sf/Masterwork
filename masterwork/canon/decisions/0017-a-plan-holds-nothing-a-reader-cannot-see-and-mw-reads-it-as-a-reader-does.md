---
schema_version: 1
title: A plan holds nothing a reader cannot see, and mw reads it as a reader does
status: accepted
supersedes: []
---
# 0017. A plan holds nothing a reader cannot see, and mw reads it as a reader does

<!-- Decision records name Roles, never people. -->

## Context

The human agrees a plan by reading it, and a building agent is later given the file itself. Markdown can hold text that a viewer does not show, and structure that a viewer shows differently from how a line-by-line reader counts it. Either would let a card say one thing to the person and another to the agent.

## Decision

`mw` refuses a plan that holds a character that does not print, anywhere in the file. Outside fenced blocks it refuses HTML tags and comments, links, images, link definitions and character references, inline code included. It reads headings and fences as a Markdown reader sees them, and refuses the cases where the two would disagree: a heading underline, a block quote, a link definition or a `#` straight after a list marker, a heading indented by a tab or by more than three spaces, three or more backticks or tildes where no fence starts, and a fence's opening line with more than one word after its marker. In a plan a fence opens only at the very start of a line, and a `#` heading is allowed only before the first card. Only blank lines may stand between a card's heading and its first part, so every line of a card is in a part the human is shown. No problem that `mw` prints repeats text from the plan: it names a task, a part, an item, a line or a code point. Enforced in code: `plan.py`, with `tests/test_plan.py` and `tests/test_production.py::test_text_from_a_plans_body_never_reaches_any_output`.

## Rationale

The Security Engineer required it. The rule applies inside inline code too, on the Technical Architect's proposal: a line-by-line reader cannot tell where a code span that runs over several lines ends, and an exemption would fail in the unsafe direction. Each refusal may turn away a line a viewer would show plainly, never the reverse. The Security Engineer checked the build four times and each gap it found was closed in code before finishing.

## Consequences

- Such text can be shown in a plan only inside a fenced block.
- Which characters count as not printing depends on the Unicode tables of the Python that runs `mw`. A newer Python can refuse more, never less, for characters already assigned.
- Unassigned characters are not refused.
- Comments in the plan's header are not refused. The package that first hands a card to an agent must refuse them, or give the agent only its card's section.

Decided by: security-engineer.
