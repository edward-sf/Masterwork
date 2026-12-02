---
schema_version: 1
title: A fixed list of risky kinds of file is named at a build's pass
status: accepted
supersedes: []
---
# 0036. A fixed list of risky kinds of file is named at a build's pass

<!-- Decision records name Roles, never people. -->

## Context

A card may list agent settings, CI, hook or dependency files under its Touches. The test stage then runs the project's commands with that change in place, before the person has seen it.

## Decision

At a build's pass, `mw` sorts the changed paths against a fixed, shipped list of five kinds (agent settings files, CI files, hook files, git setup files, dependency files), stores only the kind and a count in the production record (`flagged`), and prints the kinds and counts, never a path. `status` and the dispatch of the test and review repeat them. The session then asks the person, once before the tests, with the paths read from the change record and shown in the conversation only. Enforced in code: `changes.categorise`, with `tests/test_changes.py` and `tests/test_dispatch.py`. The question is an instruction.

## Rationale

Naming the kinds in code gives the session something fixed to ask about; showing paths only in the conversation keeps them out of every output and file.

## Consequences

- The list is fixed and can miss a file; every output says so.
- The pass always prints the line, so a missing line means `mw` did not look.

Decided by: technical-architect, for the security-engineer's S9 and S10 (C5).
