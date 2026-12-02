---
schema_version: 1
title: Until a build step exists, a plan is written only when the human asks
status: superseded by 0030
supersedes: []
---
# 0021. Until a build step exists, a plan is written only when the human asks

<!-- Decision records name Roles, never people. -->

## Context

This version adds the Production Planner and the plan, and nothing that carries a plan out. A package agreed with a plan cannot be finished the usual way (decision 0015). Offering a plan to everyone would leave people with work they could not close.

## Decision

The Facilitator brings the Production Planner in only when the human asks, in their own words in the conversation, for Masterwork to build the work, for a plan, or for the work to be split into tasks. It tells them what a plan cannot do yet, advises leaving it out, and asks once whether they want it anyway. There is no plan on a short spec and none for an adoption, and the Planner cannot be asked for a one-Role review. After a yes to a spec with a plan, the human is told that it waits for a build step and that the work can be reopened without the plan. No instruction names a build command. This is an instruction to the Facilitator, with its wording pinned by tests in `tests/test_skills.py`.

## Rationale

The human chose this over offering a plan on every full shaping, on the Experience Designer's recommendation.

## Consequences

- The package that adds the build command will replace this decision: a plan then has a use, and offering one can be reconsidered.
- Until then a plan is useful mainly to the people building the Factory.

Decided by: human.
