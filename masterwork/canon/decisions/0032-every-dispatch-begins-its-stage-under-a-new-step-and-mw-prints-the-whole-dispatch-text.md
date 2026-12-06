---
schema_version: 1
title: Every dispatch begins its stage under a new step, and mw prints the whole dispatch text
status: accepted
supersedes: []
---
# 0032. Every dispatch begins its stage under a new step, and mw prints the whole dispatch text

<!-- Decision records name Roles, never people. -->

## Context

A building Role must be given its card and what it needs, never the plan or another task's files. A stage file written by a Role nobody waited for, or in an earlier session, must never pass.

## Decision

`mw production dispatch` names the Role that works the stage from the plugin's roster (`escalation.stage_owner`), begins the stage again under a new step number, rewrites the task's `card.md`, and prints the whole text the Role is given: the package, task, stage and step, the card's path, the stage file's path, the Role's scratch folder, and at a check the change record's path and SHA-256. The text holds only ids, numbers, paths `mw` built and a hash. A resume is a dispatch. Enforced in code: `production.dispatch`, with `tests/test_dispatch.py`.

## Rationale

Building the dispatch in code means the session has nothing to compose and nothing to add. A new step at every dispatch makes a resume safe without a separate command the session would have to remember.

## Consequences

- Step numbers rise faster; they only have to go up.
- The text a Role is given can be checked in a test, and is: no plan text, and only header keys `stages.py` defines.

Decided by: technical-architect, for the security-engineer's S6 and S27.
