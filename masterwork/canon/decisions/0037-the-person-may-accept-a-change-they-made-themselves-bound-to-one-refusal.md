---
schema_version: 1
title: The person may accept a change they made themselves, bound to one refusal
status: accepted
supersedes: []
---
# 0037. The person may accept a change they made themselves, bound to one refusal

<!-- Decision records name Roles, never people. -->

## Context

Answering a permission prompt with "don't ask again" writes a settings file in the project during a build, and a person may make a commit or a new branch mid-task. `mw` cannot tell their change from a Role's, and refuses the pass.

## Decision

`mw production accept-change <task> <stage> <record-sha256> --since <value> --note '<...>'` records that the person made the change. It is bound to the record of the refusal at the current step by its SHA-256, needs the fingerprint, and needs a note, which is written to the decision log only. It accepts only agent settings files, commits and branches, and staging. It never accepts a change to git's own settings, its per-file flags, or where git is, and never a change to the files `git status` lists outside Touches, so a commit that also commits other uncommitted work cannot be accepted. It refuses when anything changed again since the refusal. It writes a new before record under a new step; the files the card lists keep their starting point. Enforced in code: `production.accept_change`, with `tests/test_dispatch.py`. Running it only on the person's own words, and showing a settings file by path and never its contents, are instructions.

## Rationale

Without it, the most common prompt answer would stop builds until the package was amended. Binding it to one refusal and recomputing the world before accepting means nothing beyond what the person was shown can be accepted.

## Consequences

- Nothing proves the person said it, as for every answer the Facilitator records.
- A person who commits their own other work during a run must undo that commit or start the run again.

Decided by: human (D-006), with security-engineer and technical-architect for its limits.
