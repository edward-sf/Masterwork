---
schema_version: 1
title: Security screening cannot be switched off, and leaving out the security or privacy document needs a recorded human answer
status: accepted
supersedes: []
---
# 0008. Security screening cannot be switched off, and leaving out the security or privacy document needs a recorded human answer

<!-- Decision records name Roles, never people. -->

## Context

Marking the privacy document as not applying switches off privacy screening for every later package. Accepting that risk is not something an agent should do alone. This record describes a choice that existed before the project documents were adopted.

## Decision

Every package is screened by the Security Engineer, and there is no setting that turns this off. Marking SECURITY.md or PRIVACY.md not applicable needs a settled dangerous-class card first, and approval and finishing check for it again. Evidence: `escalation.unapproved_removals`, `screening.py`, `state.py`, and `tests/test_state.py` and `tests/test_escalation.py`.

## Rationale

Accepting a risk belongs to the human. Checking again at approval and at finishing catches a drafted index that was edited by hand and not changed through `mw`. This is the Security and Privacy Engineers' reading of the code at adoption.

## Consequences

- Code checks that an answer was recorded, not what the answer said.
- Editing the project's own index directly, outside a package, to leave out a security or privacy document is not caught. The plugin README lists this among its known limits.

Decided by: security-engineer and privacy-engineer (recorded at adoption).
