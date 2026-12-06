---
schema_version: 1
title: Production tasks run in plan order, and a task may depend only on earlier tasks
status: accepted
supersedes: []
---
# 0010. Production tasks run in plan order, and a task may depend only on earlier tasks

<!-- Decision records name Roles, never people. -->

## Context

A production plan lists tasks with the tasks each depends on. `mw` has to decide which task runs next and has to rule out a plan whose dependencies form a cycle. Tasks run one at a time, because running them side by side would need worktrees or branches, which is managing git.

## Decision

A task may depend only on tasks listed before it in the plan, and tasks run in the order the plan lists them. A plan that breaks this is refused at approval, with every problem listed at once. Enforced in code: `plan.py`, with `tests/test_plan.py`.

## Rationale

A cycle cannot be written, so no separate cycle rule is needed. The next task is fixed by the plan the human approved, so an agent has nothing to choose. Two options were rejected: computing an order and detecting cycles, which makes "which task next" a computed answer, and letting the caller pick any ready task, which adds a choice an agent makes.

## Consequences

- Whoever writes a plan must list its tasks in a valid order. The refusal names the task and the dependency.
- Reopening a task reopens every task that depends on it, directly or through others.
- Cheap to relax later to a computed order, because the record in `package.md` would not change.

Decided by: technical-architect.
