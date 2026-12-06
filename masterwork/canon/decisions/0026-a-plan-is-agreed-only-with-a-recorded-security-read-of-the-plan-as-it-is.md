---
schema_version: 1
title: A plan is agreed only with a recorded security read of the plan as it is
status: accepted
supersedes: []
---
# 0026. A plan is agreed only with a recorded security read of the plan as it is

<!-- Decision records name Roles, never people. -->

## Context

The Security Engineer reads every production plan before the human sees it, because a card becomes an agent's instructions. Until now that read was an instruction to the Facilitator and its outcome a line in the decision log. A plan could change after the read and still be agreed.

## Decision

`mw screening plan-read` records the outcome of the read (clear, flagged, or reviewed after a full review) together with the SHA-256 of the plan, which `mw` computes itself. A package with a plan cannot be approved unless the recorded read is for the plan as it is now and is clear or reviewed. `reviewed` is accepted only after `flagged` for the same plan. Amending a package removes the read, as it resets screening. Enforced in code: `screening.py`, `state.py` and `package.py`, with `tests/test_screening.py` and `tests/test_state.py`.

## Rationale

The Security Engineer required that the read be bound to the plan's content and that a changed plan need a new one. The Technical Architect first proposed a hash that would survive an amend for an unchanged plan, and took the Security Engineer's form so that the read behaves as screening does.

## Consequences

- It proves that an outcome was recorded while the plan was exactly this one. It does not prove that the Security Engineer read the plan, or read it with care.
- The note given with a read is written only to the decision log.
- The package schema stays at version 3, which has not shipped: a manifest without the field loads with none.

Decided by: security-engineer.
