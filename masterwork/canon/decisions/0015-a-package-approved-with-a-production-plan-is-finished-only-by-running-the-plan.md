---
schema_version: 1
title: A package approved with a production plan is finished only by running the plan
status: accepted
supersedes: []
---
# 0015. A package approved with a production plan is finished only by running the plan

<!-- Decision records name Roles, never people. -->

## Context

A production plan sets the stages each task goes through and where a person is asked. If a package with an approved plan could still be finished directly, every one of those checks would be optional. And if "has a plan" were decided by whether the file exists at finishing, deleting the file after approval would remove them all.

## Decision

Approval records whether the package has a plan, and the plan's hash, together with the spec's. From then on `mw production start`, every stage command and finishing refuse when the plan was edited, deleted or added since. A package whose approval recorded a plan can be finished only after its production is complete: the final approval recorded, and every accepted file unchanged. A package approved without a plan finishes as before. Enforced in code: `state.assert_plan_frozen`, `production.before_finish` and `finish.py`, with `tests/test_state.py` and `tests/test_production.py`.

## Rationale

The human was asked whether work with an approved plan may be finished without running it, and chose no, on the Technical Architect's and the Security Engineer's recommendation. Deciding from what approval recorded, not from the file, was the Security Engineer's requirement: it costs one hash comparison.

## Consequences

- To build such a package another way, it is amended, the plan is removed, and the spec is approved again.
- Changing a plan after approval also means amending.
- Clearing the recorded hash by editing `package.md` directly is not caught. That is the limit decision 0001 already records for every field of that file.

Decided by: human, with the plan check by technical-architect and security-engineer.
