---
schema_version: 1
title: The class of a disagreement and document ownership come from shipped files, never from the project
status: accepted
supersedes: []
---
# 0005. The class of a disagreement and document ownership come from shipped files, never from the project

<!-- Decision records name Roles, never people. -->

## Context

A project's own files, its documents index included, are ordinary files that anyone can edit. If their copy of who owns a document, or of which documents are dangerous, were trusted, an edit could lower the class of a disagreement. This record describes a choice that existed before the project documents were adopted.

## Decision

The class of a disagreement and the ownership of a document are computed from the index template and the roster shipped with the plugin. They are never accepted from the caller or read from the project's index. Evidence: `escalation.template_index` and `escalation.classify`, and `tests/test_escalation.py`.

## Rationale

The docstrings in `escalation.py` state it: the class is never accepted from the caller, and flags and ownership come from the index shipped with the plugin, never from a project file.

## Consequences

- A project cannot add a document of its own or change a document's danger flag.
- The list of documents is fixed by the plugin release.

Decided by: technical-architect and security-engineer (recorded at adoption).
