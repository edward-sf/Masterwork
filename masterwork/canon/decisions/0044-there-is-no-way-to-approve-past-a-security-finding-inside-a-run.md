---
schema_version: 1
title: There is no way to approve past a security finding inside a run
status: accepted
supersedes: []
---
# 0044. There is no way to approve past a security finding inside a run

<!-- Decision records name Roles, never people. -->

## Context

A closer security review can fail the change. The human may decide to live with a risk, and a session misled by text in the project could try to record that decision for them.

## Decision

No command accepts a security finding inside production (D-004). The final approval becomes current only after every required check has passed or been passed over by the rules in code. On a finding, the session records nothing and offers three choices: send the named tasks back, change what was agreed, or drop the work. A risk the human decides to live with goes through changing what was agreed, where it is recorded as their decision on a security question. Detail of a weakness is written only in the Security Reviewer's own folder, which finishing never copies; a weakness that existed before the package is reported to the human directly.

## Rationale

An "accept the risk" answer would be one more command a misled session could type to get past the check. Going back to shaping costs a rebuild or a hand finish, and records the decision where security decisions belong.

## Consequences

- Living with a finding costs a rebuild or a finish by hand.
- The Security Reviewer's detail files are kept until the human deletes them, as the other reports are.

Decided by: human (D-004), with security-engineer for the requirement.
