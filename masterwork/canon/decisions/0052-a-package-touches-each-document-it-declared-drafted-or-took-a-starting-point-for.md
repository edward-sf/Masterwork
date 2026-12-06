---
schema_version: 1
title: A package touches each document it declared, drafted or took a starting point for
status: accepted
supersedes: []
---
# 0052. A package touches each document it declared, drafted or took a starting point for

<!-- Decision records name Roles, never people. -->

## Context

The overlap check saw a feature package only through its declared changes. One that drafted a document it never declared, or changed the documents index through a document's state, was invisible until finishing refused the overwrite (brief B-0026). A file under a package's `canon/` whose name was not a project document could also be written into the project's documents folder at finishing.

## Decision

At approval and in `mw package conflicts`, a feature package counts as touching each section it declared and each whole document it drafted or recorded a starting point for, the documents index included. Drafted documents are found by testing the names on the plugin's own list of documents, never by listing the folder, and nothing is opened. A drafted but undeclared document counts; approval does not refuse it for that. A file under `canon/` whose name is not a project document is turned away at approval, at the final checks and at every finish, counted and never named. Approval also refuses a package whose `canon/` or `adrs/` folder is a link.

## Rationale

The overlap check is an early warning; counting drafts shows the overlap without an extra stop. Turning away a stray file at every finish closes the way a draft added after approval would still reach the project, and counting it rather than naming it keeps text someone else chose out of the output.

## Consequences

- Two packages that both draft the same document now stop each other at approval, even if neither declared it.
- An open adoption still counts as touching every project document (decision 0048).

Decided by: human (D-005, D-006), with technical-architect (T-7, T-10) and security-engineer (S8, S9).
