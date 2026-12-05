---
schema_version: 1
title: A task's card is a section of the plan's body, and mw checks its form
status: accepted
supersedes: []
---
# 0016. A task's card is a section of the plan's body, and mw checks its form

<!-- Decision records name Roles, never people. -->

## Context

A production plan had a header that `mw` read and a body that it never read. Later Factory work hands each building agent the brief for one task, so that brief needs a fixed place and a fixed shape. It could have gone in the header, in one file for each task, or in the body.

## Decision

A card is a section of `production-plan.md`: a level-2 heading whose text is the task's id, with four parts as level-3 headings, in this order: Task, Needs, Touches, Done when. There is one card for each task, in the order of the tasks, and every level-2 heading in the body is a card. Needs and Touches hold only one-line list items that start with a reference or a path in backticks. Every card cites the agreed spec, and a spec section it cites must exist. Wherever `mw` reads the plan it checks all of this and refuses with every problem in one list, at most 50 and then a count. A section name is made from a heading by the rule in `refs.section_id`, the one common Markdown viewers link by. The plan's schema version stays 1 and no plan template ships: the form is written once, in the Production Planner's instructions, and a test loads that example. Enforced in code: `plan.py` and `refs.py`, with `tests/test_plan.py`.

## Rationale

The Technical Architect chose the body. The header's reader has no multi-line text and its keys were already fixed. One file for each card would fall outside the hash that approval records for the plan, so a card could change after the human agreed it. In the body, the existing hash covers every card and the existing reference form `package:production-plan.md#<task-id>` picks one out. Checking the form in code, and not only asking the Planner for it, means a later stage can rely on it.

## Consequences

- Text that looks innocent can be refused. The Planner's instructions list the cases, and the Facilitator checks a plan with `mw production status` before the human sees it.
- `mw` checks that a cited spec section exists. It does not check that a cited document, document section or Role's file exists: those can still change after approval.
- A change to these rules after plans are in use needs a new schema version.

Decided by: technical-architect.
