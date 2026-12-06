---
schema_version: 1
title: The agent settings files and the files outside Touches are compared again at every check
status: accepted
supersedes: []
---
# 0035. The agent settings files and the files outside Touches are compared again at every check

<!-- Decision records name Roles, never people. -->

## Context

The build's pass refused a changed agent settings file, or with git any file outside the card's Touches. Between that pass and the review, the Test Engineer runs the project's commands with a shell, and nothing looked again.

## Decision

At every test and review pass, `mw` looks again at the agent settings files and, where there is git, through `git status` outside the card's Touches, and compares both with the task's before record, not with a new after-build record. A difference refuses, with a record of what moved; an incomplete look refuses. `fail` is not compared. Enforced in code: `production._looks_again`, `_refuse_beyond`, with `tests/test_dispatch.py`.

## Rationale

The build's pass already refuses any difference in these two parts, so the before record is the state the build was accepted in, bound by hash. A second record would add a file and a hash and buy nothing.

## Consequences

- Without git, only the agent settings files are seen outside Touches.
- The refusal says what changed "since the build of task <t> was accepted".

Decided by: technical-architect, for the security-engineer's C12.
