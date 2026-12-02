---
schema_version: 1
title: Every write under the working folder goes through helpers that refuse a link
status: accepted
supersedes: []
---
# 0051. Every write under the working folder goes through helpers that refuse a link

<!-- Decision records name Roles, never people. -->

## Context

`.masterwork/` normally ignores itself, but a repository can still carry one, links included. Some of `mw`'s writes there followed a symbolic link, so a project someone else prepared could make an ordinary command write outside the project (brief B-0025; found in the `hardening` package's security review).

## Decision

Every write `mw` makes under `.masterwork/` goes through helpers in `project.py` that refuse a link anywhere on the path and stay inside the project: replace a file whole, create a new file exclusively, make a folder part by part, and remove a regular file. A refusal names the link by its place in the project, never where it leads. `package.md` is read through the bounded read. A source test fails on any write outside those helpers, except a few checked moves and removals listed with their reasons.

## Rationale

One place to check is easier to keep right than many, and a source test catches a new write that forgets the rule. Naming the link by its place in the project tells the person what to fix without showing where it leads.

## Consequences

- A project whose `.masterwork/` holds a link is refused until the link is replaced with a real file or folder.
- The check of a link and the write that follows are still two steps; a change made between them is outside these stakes.

Decided by: technical-architect (T-5), with security-engineer (S1 to S7) for the requirements.
