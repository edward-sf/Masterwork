---
schema_version: 1
title: A task sent back may end its build with nothing to change, and after a send-back every build's checks count from where the run began
status: accepted
supersedes: []
---
# 0059. A task sent back may end its build with nothing to change, and after a send-back every build's checks count from where the run began

<!-- Decision records name Roles, never people. -->

## Context

A reopened task takes a fresh record of its files, so its finished work becomes the starting point. An Engineer that found the work already right could not pass its build, because nothing under Touches changed. The run was stuck.

With a fresh record, a reviewer would also take the lines that were sent back as earlier lines. And the Engineer was never told what the final check found.

## Decision

A build's file may say `built: nothing`, and its "Built" part says why. `mw` refuses, at the first that holds:
- a build that changed files under Touches and claims nothing;
- an unchanged build without the claim;
- the claim when no final check or final approval has sent work back and the start record was not carried over an amend;
- the claim when nothing under the card's Touches changed since the run began.

**What the checks count from.** Once work has been sent back (`sent_back`), every build's change record counts from the start record, restricted to the card's Touches, with its lines (`counted_from: run`). The task's fresh record serves only to tell whether this build changed anything, and for the git, settings and outside looks.

**What the Engineer is given.** Only a build's dispatch names the report of the final check that sent the work back, as data, and never at the final approval. A pass of `built: nothing` is counted, logged, and shown in the summary. Every final check runs again after it.

Enforced in code: `production._record_change`, `production._reopen`, `production.dispatch`, `production.summary`, with `tests/test_production.py` and `tests/test_closing.py`.

## Rationale

The claim is a statement `mw` checks against the files, never one it takes on trust. The final checks never see it, and they judge the work again.

Counting from the run's start means the lines that were sent back are always in view. The Security Engineer required the count from the run, the report for the build only, and the summary lines, so that a finding answered by a claim is shown to the person.

## Consequences

- A loop is bounded by the person's choice at each send-back and by the question at a task's third try.
- After a send-back, a change record can include another task's work in the same files. That is not a scope finding for the Code Reviewer.
- A build that leaves files exactly as the run began passes with a change record of 0 files. Its test still judges the card.
- When the person sends work back at the final approval, their reason stays in the decision log, and no Role reads it.

Decided by: technical-architect, with security-engineer for S8, S10 and S11 and privacy-engineer for R20.
