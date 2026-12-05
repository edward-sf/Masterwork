---
schema_version: 1
title: mw writes each task's card to its own file at every stage, and a plan's header takes no comment
status: accepted
supersedes: []
---
# 0027. mw writes each task's card to its own file at every stage, and a plan's header takes no comment

<!-- Decision records name Roles, never people. -->

## Context

A card is a section of the production plan. An agent given the whole plan would also read the other cards, the overview and the header. The header's reader accepts comments, which the person is never shown when they agree a plan.

## Decision

Whenever `mw` begins a stage on a task of the plan, it writes `factory/<task>/card.md`: that task's card exactly as the approved plan holds it, and nothing else. The building Roles are told to read that file and what it names, never the plan. A `#` on any line of a plan's header is refused, by line number, and the same holds for the header of a stage file. Enforced in code: `plan.card_text`, `plan.header_number_signs` and `production._begin`, with `tests/test_plan.py` and `tests/test_production.py`.

## Rationale

These settle two points the Security Engineer carried forward from the package that added cards. The Technical Architect chose to write the card anew at each stage, from the plan that approval fixed, over recording a hash of it: an edited copy is replaced before the next stage reads it.

## Consequences

- This narrows what a Role is given. It cannot limit what a Role opens, since a Role can read any file in the project.
- Handing the Role the card file, and only what the card names, is the job of whatever runs a stage, in a later package.
- The card file is a copy. The plan stays the one place a card is written and agreed.

Decided by: security-engineer and technical-architect.
