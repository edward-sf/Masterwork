---
schema_version: 1
title: A plan is set aside by a move, only while the package is being shaped
status: accepted
supersedes: []
---
# 0019. A plan is set aside by a move, only while the package is being shaped

<!-- Decision records name Roles, never people. -->

## Context

A package agreed with a plan can be finished only by running the plan (decision 0015), and this version has nothing that runs one. A person who decides to build by hand, or to leave a plan out before agreeing it, needs a way to take the plan away. The Facilitator has no tool that removes a file, and Masterwork deletes nothing.

## Decision

`mw production set-aside` moves `production-plan.md` to `set-aside-plan-<n>.md` in the Production Planner's folder of the same package, under a number one higher than any already used there. It is allowed only while the package is in draft or shaping, and is refused while a dangerous disagreement is open. It never opens the plan, never replaces a file and never deletes one, and it refuses a symbolic link on any path it uses. It appends one line to the decision log. A card may not cite a plan that was set aside. Enforced in code: `production.set_aside` and `plan.py`, with `tests/test_production.py`. The Facilitator runs it only after the human has said, in the conversation, to leave the plan out: that part is an instruction.

## Rationale

The human was asked whether to add the command and chose to add it, on the Technical Architect's recommendation. A flag on `mw package amend` was rejected because it could not cover a plan dropped before any approval. Keeping it to shaping means a plan the human agreed can leave a package only through an amendment, which clears the recorded hash and resets screening.

## Consequences

- To build an agreed package by hand: amend it, set the plan aside, screen again, and agree the spec again. It then finishes as a package with no plan.
- A plan that was set aside stays in the package and is archived with it.
- The check that the destination is free and the move are two steps, not one.

Decided by: human, on the design by technical-architect and the conditions of security-engineer.
