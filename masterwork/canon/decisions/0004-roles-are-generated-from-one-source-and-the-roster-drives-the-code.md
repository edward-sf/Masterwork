---
schema_version: 1
title: Roles are generated from one source, and the roster drives the code
status: accepted
supersedes: []
---
# 0004. Roles are generated from one source, and the roster drives the code

<!-- Decision records name Roles, never people. -->

## Context

Seven Roles that run as subagents, and the Facilitator, share a set of conventions. `mw` needs to know which Role owns which document and which Roles carry dangerous-class weight. This record describes a choice that existed before the project documents were adopted.

## Decision

The sources are in `roles/`: one file per Role, a shared preamble and a tiers file. `tools/build_roles.py` generates the plugin's Role files, the Facilitator guide and `roster.json`, which the code reads. CI fails when a generated file is out of date. A Role is dangerous when one of its disciplines contains security, privacy, compliance or legal. Evidence: `build_roles.py`, and `tests/test_roster_contract.py`.

## Rationale

The guidance for agents says the preamble keeps one copy of the shared conventions. The reason for deciding danger from the wording of a discipline is not stated in the repository.

## Consequences

- The generated files are never edited by hand.
- The test fixture copy of the roster is copied across by hand after a rebuild.
- A Role's danger class follows the words in its disciplines.

Decided by: technical-architect (recorded at adoption).
