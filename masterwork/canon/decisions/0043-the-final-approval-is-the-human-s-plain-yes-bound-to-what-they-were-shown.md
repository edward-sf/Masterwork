---
schema_version: 1
title: The final approval is the human's plain yes, bound to what they were shown
status: accepted
supersedes: []
---
# 0043. The final approval is the human's plain yes, bound to what they were shown

<!-- Decision records name Roles, never people. -->

## Context

The Security Engineer left open whether the human's final approval needs something an agent cannot produce. On one machine and one account, anything Masterwork could check, an agent with a shell could also produce. The approval releases nothing: Masterwork leaves its changes uncommitted, and the human reviews and keeps them with their own tools.

## Decision

The final approval is the human's plain yes in the conversation (D-001), given to one question that both approves and writes (D-002). `mw production summary` prints what the approval covers, by counts, kinds and outcomes, and a value. `mw production answer ... approve` needs that value, and refuses if the package folder, the built code, git, the settings files or the drafts changed since; it also refuses what finishing would refuse for the drafts. The decision-log entry records the package record's hash it covered and no identity. An approval can be withdrawn before finishing, by a rejection that sends work back. Answer ids come from a counter an amend keeps, so no id repeats.

## Rationale

A typed code or an approval run outside Claude Code would add a step every time and prove no more on one account. Binding the yes to exactly what was shown is what code can do: it refuses an approval of different work.

## Consequences

- Nothing proves who gave the yes; the documents and the plugin README say so.
- A typed approval, or one an agent on the same account cannot produce, is listed for higher stakes.
- Adds to decision 0015: finishing a package built from a plan also needs the drafts to be the ones the approval covered.

Decided by: human (D-001, D-002), with security-engineer and technical-architect for the mechanism.
