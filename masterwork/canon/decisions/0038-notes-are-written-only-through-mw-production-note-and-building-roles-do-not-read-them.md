---
schema_version: 1
title: Notes are written only through mw production note, and building Roles do not read them
status: accepted
supersedes: []
---
# 0038. Notes are written only through mw production note, and building Roles do not read them

<!-- Decision records name Roles, never people. -->

## Context

The run keeps its notes and deviations in `factory/notes.md`. A free-text file written during a run is where pasted output or a full path could persist, and notes handed from task to task would be a channel no check covers.

## Decision

`mw production note <task> --note '<...>'` is the only writer of `factory/notes.md`. It appends one line, `- <task>, step <n>: <note>`, and refuses a note that is empty, longer than 500 characters, holds a character that does not print, or holds the project's or the home folder's full path, without repeating it. No command prints the notes. Building Roles are not given the notes and do not read them; what a task needs from an earlier one reaches it through its card and the change record. Enforced in code: `production.note`, with `tests/test_dispatch.py`. `BRIEF.md` "Context" now says the same.

## Rationale

A check at writing stops the text before it is written, not after. The Security Engineer and the Privacy Engineer both preferred that notes stay with the session and the person.

## Consequences

- A note written between a dispatch and its pass changes the fingerprint and refuses the pass.
- The notes stay with the package, are archived, and are copied into nothing under `masterwork/`.

Decided by: technical-architect, for the privacy-engineer's P-7 and the security-engineer's S29 and S31.
