---
schema_version: 1
title: Rules that must hold live in code, not in instruction prose
status: accepted
supersedes: []
---
# 0001. Rules that must hold live in code, not in instruction prose

<!-- Decision records name Roles, never people. -->

## Context

Most of the plugin is prose that a model follows: skills, the Facilitator guide and the Role files. A model can skip a step or be talked out of one. This record describes a choice that existed before the project documents were adopted.

## Decision

Every change to a work package's state goes through `mw`. The rules that must hold are checked there, in code: the state transitions (`state.py`), screening before approval (`screening.py`), the class of a disagreement (`escalation.py`), the spec's hash recorded at approval, and the checks at finishing (`finish.py`). Tests cover each: `tests/test_state.py`, `tests/test_screening.py`, `tests/test_escalation.py` and `tests/test_finish.py`.

## Rationale

The project's guidance for agents states the principle ("A rule that must hold goes in code, never only in prose"), and the module docstrings repeat it. No longer argument was found in the repository at adoption.

## Consequences

- The rules hold only for changes made through `mw`. A package's state file is an ordinary file, and no code catches a direct edit. The plugin README says so under its known limits.
- Whatever is only an instruction (what the human is asked, what a draft may contain) is not guaranteed by this decision.
- A drafted document may still change after approval. Only the spec is frozen by its hash.

Decided by: technical-architect (recorded at adoption).
