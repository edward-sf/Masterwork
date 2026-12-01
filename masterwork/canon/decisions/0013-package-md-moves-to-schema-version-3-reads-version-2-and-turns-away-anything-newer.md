---
schema_version: 1
title: package.md moves to schema version 3, reads version 2, and turns away anything newer
status: accepted
supersedes: []
---
# 0013. package.md moves to schema version 3, reads version 2, and turns away anything newer

<!-- Decision records name Roles, never people. -->

## Context

Production state adds fields to `package.md`. An older `mw` that saves a package writes only the keys it knows, so it would drop those fields without notice.

## Decision

`package.md` is schema version 3. A version 2 package is read as version 3 with an empty production record, and is written as version 3 the next time it is saved. `package.load` refuses a package whose version is newer than it supports, before any change. The production plan has its own schema version, 1. Enforced in code: `package.py` and `migrate.py`, with `tests/test_package.py` and `tests/test_migrate.py`.

## Rationale

Staying on version 2 with optional fields would hide the loss. Treating version 2 as "start a new package", which is the rule for version 1, would strand every open package.

## Consequences

- An installation of release 0.1 that saves a version 3 package still drops its production record, the plan's recorded hash included. That cannot be fixed from here: 0.1 has no check for a newer version. Its schema check and session-start notice do report the newer file.
- Later releases are protected, because loading now refuses a newer version.

Decided by: technical-architect.
