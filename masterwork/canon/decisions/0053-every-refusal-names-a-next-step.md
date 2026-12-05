---
schema_version: 1
title: Every refusal names a next step
status: accepted
supersedes: []
---
# 0053. Every refusal names a next step

<!-- Decision records name Roles, never people. -->

## Context

Some refusals used words the person was never taught ("canonical artifact", "escalation") or stated only the rule, with no way on. The agreed wording for production refusals said each names a command or a path, and three did not; no test held the rule across all refusals (briefs B-0009 and B-0019).

## Decision

Every refusal says what is wrong and names a next step: a `mw` command, a `/masterwork:` command, a flag that supplies a missing value, or a path in the project. Refusals a person reads say "disagreement" and "project document"; command names stay. A static scan of every `GuardError` in the shipped code holds this. Its listed exceptions, each with its reason, are the refusals that ask for a choice among the words they list, the refusal of a git command outside the allowed forms (a fault in the plugin), refusals built from parts that are checked where they are built, and refusals whose command is passed in by the caller.

## Rationale

A refusal is useful only with a way on. A static scan covers every refusal, including ones added later, at no run-time cost, and a stale exception fails the test so the list stays honest.

## Consequences

- A new refusal without a next step fails the suite until it names one or is listed with a reason.
- The scan checks that a next step is named, not that it is the right one; each refusal's own test pins that.

Decided by: human (D-004), with experience-designer for the wording and technical-architect (T-8) for the scan.
