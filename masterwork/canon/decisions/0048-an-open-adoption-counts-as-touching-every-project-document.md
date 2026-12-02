---
schema_version: 1
title: An open adoption counts as touching every project document
status: accepted
supersedes: []
---
# 0048. An open adoption counts as touching every project document

<!-- Decision records name Roles, never people. -->

## Context

Approval refuses a package whose declared changes overlap another open package's, so two pieces of work never redraft the same section. An adoption drafts every project document without declaring changes, so the check did not see it overlap anything, and only finishing caught the clash, late, by refusing a document that changed since its draft began.

## Decision

When overlaps are checked, at approval and by `mw package conflicts`, an adoption counts as touching every project document named in the plugin's own list, whichever side of the comparison it is on. Another package counts as touching its declared changes to project documents. What a package touches is shown only as a document's name and a section name of plain characters; any other section is compared and shown as the whole document, so no overlap is dropped.

## Rationale

The plugin's own list covers an adoption from its start, before it has drafted anything, and cannot be emptied by editing a record. Finishing's refusal of a document that changed since its draft began stays the control that prevents an overwrite; this check only warns earlier.

## Consequences

- While an adoption is open, no package that declares a change to a project document can be approved, and the reverse.
- A feature package that drafts a document it never declared is still not seen by the check (brief B-0026).

Decided by: technical-architect.
