---
schema_version: 1
title: Every plan problem is a refusal, and approval lists every problem at once
status: accepted
supersedes: []
---
# 0050. Every plan problem is a refusal, and approval lists every problem at once

<!-- Decision records name Roles, never people. -->

## Context

A production plan the person can fix got two answers: a plan that was not UTF-8, or whose header could not be parsed, was an error with exit code 1, while one that was a link, not a regular file or too large was a refusal with exit code 2. At approval, a plan's problems came in a second refusal after the other checks passed, so someone with both kinds needed an extra round trip (brief B-0020).

## Decision

Anything wrong with a plan's file is a refusal, exit 2; exit 1 is left for files the person does not write. At approval, one refusal lists every problem found: a first line with the whole count and the command to run again, then one indented line per problem with at most one command on it, at most fifty in all, then a count of the rest. A plan's problems name the plan's path and a line, never its text. The hint after a refused move from approved names the build step only when a plan was approved.

## Rationale

The rule "a refusal is anything the person can fix by following the message" makes the exit codes one contract. One list saves a round trip, and one form for the list is easier to read aloud and to pass on.

## Consequences

- Tests that pinned the old error form were replaced by ones that pin the refusal.
- An open dangerous disagreement still stops approval before the list is built.

Decided by: human (D-003), with technical-architect (T-4) and accessibility-specialist (R8) for the list's form.
