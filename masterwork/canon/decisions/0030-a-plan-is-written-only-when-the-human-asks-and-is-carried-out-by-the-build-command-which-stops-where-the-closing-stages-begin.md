---
schema_version: 1
title: A plan is written only when the human asks, and is carried out by the build command, which stops where the closing stages begin
status: superseded by 0040
supersedes: ["0021"]
---
# 0030. A plan is written only when the human asks, and is carried out by the build command, which stops where the closing stages begin

<!-- Decision records name Roles, never people. -->

## Context

Decision 0021 held that a plan is written only when the human asks, because nothing could carry a plan out. `/masterwork:build-package` now carries a plan out task by task through build, test and review. The closing stages (the review of the whole package, the security screen of the code, the final approval and the Integrator) are a later package, so a run cannot yet be closed off through Masterwork.

## Decision

A plan is still written only when the human asks, in their own words in the conversation. Running `/masterwork:build-package` on work that has no plan counts as that request. The fixed questions say that Masterwork can build from a plan and cannot yet close the work off, so the human would close it off by hand, and they keep a recommendation for those who would rather build it themselves. A run stops where the closing stages begin: `mw production dispatch` refuses a stage the plugin's roster gives no Role, which is every closing stage today. A package in production cannot be finished; the human can reopen it and set the plan aside, keeping what was built. Enforced in code: `production.dispatch` and `production.before_finish`. The questions are instructions, pinned by `tests/test_skills.py`.

## Rationale

The human chose to keep the plan on request (D-001): offering it more widely is worth reconsidering once a plan leads to a closed-off package. Stopping at the closing stages in code, not only in the guide, means a run cannot go past a stage nothing in this version is built to do.

## Consequences

- Decision 0021 is superseded.
- The package that adds the closing stages gives them Roles or answers, and the stop moves with the roster, with no change to `dispatch`.
- Until then, work built from a plan is finished by amending the package and setting the plan aside.

Decided by: human (D-001), with technical-architect for the mechanism.
