---
schema_version: 1
title: Personal data is described, never copied, in working files as well
status: accepted
supersedes: []
---
# 0009. Personal data is described, never copied, in working files as well

<!-- Decision records name Roles, never people. -->

## Context

Roles read a user's codebase, which may hold personal data, and write notes and documents about it. This record describes a choice that existed before the project documents were adopted.

## Decision

A Role says what kind of personal data exists and where it is, and never writes the data itself into any file, its own working folder included. This is stricter than the rule for secrets and other sensitive material, which may be described in working files. Decision records and project documents never name people: they name Roles and "the human". This is an instruction, in the shared Role conventions (`roles/_preamble.md`) and the Privacy Engineer's Role file. No code checks it.

## Rationale

The Privacy Engineer's reading at adoption: working files stay on the machine but outlive the session, and copying personal data in order to document it is itself the harm.

## Consequences

- A report can point to personal data but never shows it, so the human must look at the source to see the values.
- Keeping personal data out of the documents that finishing writes rests on the Roles following the instruction and on the human reading what will be written.

Decided by: privacy-engineer (recorded at adoption).
