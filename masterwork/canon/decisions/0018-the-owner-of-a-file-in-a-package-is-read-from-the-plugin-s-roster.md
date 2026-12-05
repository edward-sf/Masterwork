---
schema_version: 1
title: The owner of a file in a package is read from the plugin's roster
status: accepted
supersedes: []
---
# 0018. The owner of a file in a package is read from the plugin's roster

<!-- Decision records name Roles, never people. -->

## Context

A disagreement can be opened only on something a Role can settle. Until now `mw` took the owner of a `package:` reference from the first part of its path, which had to be a Role's id. The production plan sits at the top of the package folder, where `mw` already reads it, so by that rule it had no owner and a disagreement about it could not be opened.

## Decision

The owner of a `package:` reference is the Role, other than the Facilitator, whose `artifacts` in the plugin's own roster list that path or a folder that holds it. So `package:production-plan.md` and each of its cards belong to the Production Planner, and a Role's folder to that Role. The spec, the decision log, the decision drafts, `package.md`, the drafted documents and the stage files have no owner, and `mw escalation open` refuses them. A reference with an empty, `.` or `..` part is refused before any owner is looked up. Enforced in code: `escalation._package_owner`, `escalation._parse_artifacts` and `refs.has_unsafe_part`, with `tests/test_escalation.py`.

## Rationale

The Technical Architect chose it over moving the plan into the Planner's folder, which would have moved a path the previous package fixed, and over leaving the plan without an owner. The Security Engineer required that the roster be the plugin's own file and that a crafted path could not borrow an owner.

## Consequences

- A disagreement over the plan is settled by the Planner, unless a Security or Privacy Role is named, when a human decides.
- A path under the Facilitator's own folder is no longer accepted: the Facilitator settles no disagreement.
- A new Role gains ownership of a package file by listing it in its `artifacts`, with no change to code.

Decided by: technical-architect, with the path check by security-engineer.
