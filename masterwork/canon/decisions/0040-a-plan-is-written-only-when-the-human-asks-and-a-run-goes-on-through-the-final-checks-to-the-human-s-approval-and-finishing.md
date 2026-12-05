---
schema_version: 1
title: A plan is written only when the human asks, and a run goes on through the final checks to the human's approval and finishing
status: accepted
supersedes: ["0030"]
---
# 0040. A plan is written only when the human asks, and a run goes on through the final checks to the human's approval and finishing

<!-- Decision records name Roles, never people. -->

## Context

Decision 0030 held that `/masterwork:build-package` stops where the closing stages begin, because nothing in that version could review the whole change, screen the code it built or close the work off. The closing stages now exist.

## Decision

A plan is still written only when the human asks, in their own words in the conversation (D-006). A run now goes on past the last task's review through the final checks, under the task named `package`: the review of the whole change, the decision records, the security check of the code that was built, the privacy read where the privacy screen was flagged, and the human's approval. On the human's yes, the session records the approval and runs `mw package finish`. `mw production dispatch` refuses only at the final approval, which waits for the person. A run stopped partway is finished by hand, without the final checks (D-005), and the human is told what will not run. The plan questions say that a plan can be built and closed off, and, until a real project has tried it, that this is new.

## Rationale

The human chose to keep the plan on request until the live scenarios have run (D-006): nothing about the build command has been measured. Carrying a run to its end inside the run, rather than through a separate finishing step, means the checks that close the work off always run on what was built.

## Consequences

- Decision 0030 is superseded.
- `production.before_finish` refuses a package in production until its run has reached the final approval, and names the by-hand route only for the human's own word.
- A run stopped partway gets no review of the whole change and no security check of its code.

Decided by: human (D-005, D-006), with technical-architect for the mechanism.
