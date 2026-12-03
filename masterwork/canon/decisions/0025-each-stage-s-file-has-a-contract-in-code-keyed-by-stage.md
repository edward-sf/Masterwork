---
schema_version: 1
title: Each stage's file has a contract in code, keyed by stage
status: superseded by 0058
supersedes: []
---
# 0025. Each stage's file has a contract in code, keyed by stage

<!-- Decision records name Roles, never people. -->

## Context

`mw` accepted a stage's file with a header naming the task, stage and step, and any body. With Roles writing these files, the next Role and the person need to find the same things in the same places, and a file should hold nothing a reader is not shown.

## Decision

`stages.py` holds one contract for each stage of the Standard format: the header keys its file may hold, and the parts of its body, in order. A build file has Built, Checked, Left open and Untrusted content noticed; a test file has Ran, Results and Untrusted content noticed, and names the change record; a review file has Looked at, Findings and Untrusted content noticed, and names the change record. Any other header key is refused, and so is an outcome in a build file. Every stage file, with a contract or without, is refused if it holds a character that does not print, a `#` in its header, or the full path of the project folder or the home folder. Every problem is listed in one refusal, at most 50 and then a count, and none repeats text from the file. A format composes stages and cannot define a contract, as it cannot define a stage's kind. A stage's file belongs to the Role of that stage through one pattern in the roster, `package:factory/*/<stage>.md`, where the `*` stands for one task: the roster stays the one source of ownership, and the build allows a `*` in no other place. Enforced in code: `stages.py` and `production._check_artifact`, with `tests/test_stages.py`.

## Rationale

The Technical Architect put the contracts in code so that a stage's file means the same in every format. The Security Engineer required known header keys only and no hidden text. The Privacy Engineer required the refusal of a full path, which can carry an account name and is a sign that raw output was pasted in. The Experience Designer named the parts, and changed two of them at the Accessibility Specialist's request so that each reads clearly when heard alone.

## Consequences

- `mw` checks form only. It does not check that a command was run, that a result is true or that a review is sound.
- The Roles' instructions show one example of each file, and a test passes each example through the same check.
- What a stage file may say about data, secrets and command output is an instruction to the Roles, not a check.
- A change to a contract after stage files are in use needs care: files accepted before it would no longer pass.

Decided by: technical-architect.
