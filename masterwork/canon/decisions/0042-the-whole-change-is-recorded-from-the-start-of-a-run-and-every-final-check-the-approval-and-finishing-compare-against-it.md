---
schema_version: 1
title: The whole change is recorded from the start of a run, and every final check, the approval and finishing compare against it
status: superseded by 0061
supersedes: []
---
# 0042. The whole change is recorded from the start of a run, and every final check, the approval and finishing compare against it

<!-- Decision records name Roles, never people. -->

## Context

After the last task's review, `mw` checked nothing about the project's files: the built code and the drafts could change before the approval and finishing, and nothing would notice. A reopened task takes a new record of its files, which already holds its earlier build, so a whole change counted from each task's record would miss files built in a first attempt.

## Decision

`mw production start` records every file under all the plan's cards, with caps that refuse the start when the record cannot be complete; the record is kept across a reopen and cleared by an amend. When the final checks begin, `mw` takes a package record (git's state first, the files under all the cards, the agent settings files, what git lists outside them) and the whole change, counted from the start record. Every closing dispatch, pass, the summary and the approval compare against them, in the existing order: the package folder's fingerprint, the stage file, git's own state before any `git status`, the files, the settings and outside look, then the drafts. The drafts join the package record at the Integrator's pass. Finishing after a run writes only the drafts the record holds.

## Rationale

An approval or a security check that covers different files from what was read is worth nothing. Counting from the start record means a reopen never hides a file. Refusing a start whose record cannot be complete fails before hours of building rather than after.

## Consequences

- A file under a later task's card that the person edited before that task began counts as part of the change, so it is reviewed and screened.
- After an amend partway through a run, files built before it are not in the new run's final checks (D-010); the person is told so, and nothing from before is called checked.
- Records hold paths, labels, counts and hashes only.

Decided by: technical-architect, with security-engineer (K5 to K10) for the requirement.
