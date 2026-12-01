---
schema_version: 1
title: Formats are data files shipped with the plugin, which a project cannot define, with one closing sequence for the whole package
status: accepted
supersedes: []
---
# 0012. Formats are data files shipped with the plugin, which a project cannot define, with one closing sequence for the whole package

<!-- Decision records name Roles, never people. -->

## Context

A format says which stages a task goes through, and which of them wait for a person. If a project file could define a format, an edit could define one with no human check. This is the same concern as decision 0005, which keeps the class of a disagreement out of the project's hands.

## Decision

Formats are YAML files in `plugin/formats/`, read only from the plugin. A plan names a format by its id and cannot define or change one. There are three kinds of stage, whose meaning is in code: work, check, and a stage that waits for a person's answer. A failed check may only go back to an earlier stage. One closing sequence, `closing.yaml` (package review, then human approval), runs once after the last task, under the reserved task id `package`. Enforced in code: `plan.load_format`, with `tests/test_plan.py`, which also checks every shipped file.

## Rationale

Constants in Python were rejected because Roles read files and cannot read code. A closing sequence declared by each format was rejected because, once formats are mixed, the human check would depend on which task happened to come last.

## Consequences

- Adding a format is a data file and its tests.
- A `formats/` folder placed in a project or a package is ignored.
- A damaged shipped format file is an error, not a refusal.
- The stage names `waiting` and `done` are reserved, because the record uses them for a task's own state.

Decided by: technical-architect.
