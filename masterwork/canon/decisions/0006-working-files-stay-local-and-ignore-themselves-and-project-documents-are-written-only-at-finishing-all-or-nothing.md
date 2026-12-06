---
schema_version: 1
title: Working files stay local and ignore themselves, and project documents are written only at finishing, all or nothing
status: accepted
supersedes: []
---
# 0006. Working files stay local and ignore themselves, and project documents are written only at finishing, all or nothing

<!-- Decision records name Roles, never people. -->

## Context

Shaping produces many drafts, and the person's own typed requests and answers, that should not show in git before they are agreed. Finished documents land in the person's working tree. This record describes a choice that existed before the project documents were adopted.

## Decision

Working files live in `.masterwork/`, which ignores itself through its own ignore file. Masterwork never edits the project's ignore file. Nothing is written under `masterwork/` until a package is finished. Finishing refuses a document that changed since its draft was started, refuses symbolic links, checks every decision record first, and puts every touched file back if writing fails. Evidence: `project.ensure_local`, `finish.py`, `tests/test_project.py` and `tests/test_finish.py`.

## Rationale

The docstrings say what the code does, not why. Two reasons were given at adoption and are recorded as the Roles' reading, not as the original intent. The Security Engineer: a partial or silent write into the working tree would be hard to notice, and a symbolic link could reach a file outside the project. The Privacy Engineer: keeping the person's typed text and the Roles' notes out of git by default is a privacy choice as well as a git rule.

## Consequences

- Working files are not shared through git and are not backed up.
- A second package that touches the same document must redo its draft on the current document.
- Two packages can pick the same decision-record number, and finishing refuses the second.

Decided by: technical-architect, with security-engineer and privacy-engineer (recorded at adoption).
