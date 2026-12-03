---
schema_version: 1
title: A closer security review, once required and not passed, stays required for the rest of the run and across an amend
status: accepted
supersedes: []
---
# 0060. A closer security review, once required and not passed, stays required for the rest of the run and across an amend

<!-- Decision records name Roles, never people. -->

## Context

Which security check runs at the end of a run is decided in code, from reasons kept in the production record (canon:decisions/0041). Every reopen cleared those reasons, and an amend cleared the record. So after a closer review found a problem, the next round of final checks could be the quick screen alone, on the same code. That held whether the work came back through a send-back, a step begun again, or an amend.

## Decision

`production["closer_due"]` is set when `security-review` is dispatched, which happens only when the closer review is required, and when a flagged quick screen is begun again. It is cleared only when a closer review passes. A reopen and an amend keep it.

While it is set, it adds one more reason for the closer review, `unfinished`, from the fixed list: "a closer security review was required earlier in this run and has not passed". The reason is added at the Integrator's pass and at the quick screen's pass, so a screen begun again and then clear still leads to the closer review.

Given that reason, the Security Reviewer reads its own earlier findings and says of each, by kind and place, whether it is fixed or still stands. One that still stands fails the review.

Enforced in code: `production.dispatch`, `production._take_drafts`, `production.pass_stage`, `state.KEPT_BY_AMEND`, with `tests/test_closing.py`, among them `test_the_unfinished_reason_says_only_what_is_known`. What the Security Reviewer reads and says is an instruction.

## Rationale

No command accepts a security finding inside a run (canon:decisions/0044), and a second, lighter reading of the same code must not do so by accident. The mark is set conservatively, also when the closer review was only required, because a missed check costs more than an extra one.

## Consequences

- A run whose closer review was required and did not pass, for any reason, has a closer review in every later round, until one passes.
- The reason's words say only what is known: that a closer review was required and has not passed, never that a problem was found.

Decided by: technical-architect, for security-engineer's S9, S17 and S23.
