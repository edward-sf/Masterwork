---
schema_version: 1
title: Each stage's file has a contract in code, with one optional Notes part, and the next Role is told what was wrong with the last file's form
status: accepted
supersedes: ["0025"]
---
# 0058. Each stage's file has a contract in code, with one optional Notes part, and the next Role is told what was wrong with the last file's form

<!-- Decision records name Roles, never people. -->

## Context

`stages.py` holds one contract per stage: the header keys a stage's file may hold, and the parts of its body, in order (canon:decisions/0025). In the first live runs, a Test Engineer twice added a part the contract did not allow, because what it had to say had no place. `mw` refused the file, and only the session saw why. The session may not edit the file or pass the message on, so a fresh Role started again with no idea what was wrong.

## Decision

The contracts stay in code, keyed by stage. Every stage file is refused if it:
- holds a header key its stage does not define;
- holds a character that does not print, or a `#` in its header;
- holds the full path of the project or the home folder;
- lacks a part, or holds them out of order.

Two things are added:
- a build's header may hold `built: nothing`;
- any stage file may hold one `## Notes` part, anywhere among the others, under the same rules. It does not count for the order.

Every problem is listed in one refusal, at most 50, and none repeats text from the file. The refusal ends by naming `mw production dispatch`.

When a dispatch begins a step again and the ending step's file had problems with its form, the dispatch text gives the new Role up to five of those problem lines, then a count. The lines are built by `stages.check` from fixed text, line numbers, part labels and header keys. A header that cannot be read gives one fixed line.

Whether a file reported untrusted content is read by the same pass over headings and fences as the form check.

Enforced in code: `stages.py`, `production._check_artifact`, `production._ending`, with `tests/test_stages.py` and `tests/test_dispatch.py`.

## Rationale

The Technical Architect put the contracts in code so that a stage's file means the same in every format. A Notes part gives an honest Role a place to write, and is cheaper than an instruction it failed twice to follow.

Telling the next Role what was wrong, in lines `mw` builds, closes the loop without any text from the file reaching it. The Security Engineer required that untrusted content be read the way the form is read, so a fenced excerpt cannot hide what a Role reported.

## Consequences

- `mw` checks form only, not that a command was run or a review was sound.
- Text that tried to give instructions belongs under "Untrusted content noticed", never under Notes. That is an instruction.
- The Roles' instructions show one example of each file, and a test passes each example through the same check.

Decided by: technical-architect, with security-engineer for S16 and privacy-engineer for R18 and R19.
