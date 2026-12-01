---
schema_version: 1
title: A stage passes on a file at a path mw builds, bound to a step number that is never reused and checked by hash
status: accepted
supersedes: []
---
# 0011. A stage passes on a file at a path mw builds, bound to a step number that is never reused and checked by hash

<!-- Decision records name Roles, never people. -->

## Context

A stage must not pass without its file. A path read from the plan, which anyone can edit, would need rules to keep it inside the project. A check that the file merely exists is met by an empty file, or by one left from an earlier attempt.

## Decision

`mw` builds the path itself from ids it has checked: `factory/<task>/<stage>.md` under the package folder. The file is accepted only when it is a regular file inside the project with no symbolic link anywhere on its path, is at most 256 KiB of UTF-8 text, has a header naming this task, this stage and the step number `mw` issued when the stage began, and has a body. Header types are exact: the step is a whole number and never a true-or-false value. `mw` records the file's SHA-256 and checks it again before the final approval is recorded and at finishing. The step counter never goes down, not even when the package is amended. Enforced in code: `project.read_bounded` and `production.py`, with `tests/test_plan.py` and `tests/test_production.py`.

## Rationale

No path is taken from a file anyone edits. A file left from an earlier attempt, or from a run before an amend, carries an older step and is refused. The hash ties the final approval to the files as they were accepted. This was the Technical Architect's design, with the Security Engineer's requirements on links, regular files, bounded reads and exact types.

## Consequences

- The check proves that a file was written for this entry into this stage and has not changed since. It does not prove the work was done or a review was honest: `mw` does not judge content.
- The step is printed by `mw`, so anyone who can write the file can satisfy the check.
- `mw` deletes no file. Files from earlier attempts and earlier runs stay under `factory/`.
- The link check and the read are separate steps, not one.

Decided by: technical-architect, with security-engineer.
