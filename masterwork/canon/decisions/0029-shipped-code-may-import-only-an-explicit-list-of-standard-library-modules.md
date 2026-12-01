---
schema_version: 1
title: Shipped code may import only an explicit list of standard-library modules
status: accepted
supersedes: []
---
# 0029. Shipped code may import only an explicit list of standard-library modules

<!-- Decision records name Roles, never people. -->

## Context

The plugin promises that its code uses the standard library only, makes no network call, runs no dynamic code and starts no process except git, read-only. These held because someone had read the source. Python 3.9, the oldest version supported, has no list of its own standard-library modules.

## Decision

`tests/test_promises.py` parses every shipped script and holds each import to an explicit list of the standard-library modules the plugin uses. None of them is a network module, and the test names the network modules that may never be added. On Python 3.10 and later the list is checked against the interpreter's own. The same file checks that no script calls `eval`, `exec`, `compile` or `__import__`, that only `gitops.py` imports `subprocess` and no call anywhere passes a shell, and that the session-start notice names only valid package names. The scripts are parsed, never imported.

## Rationale

The Technical Architect chose an explicit list over finding the standard library on disk, which differs between installations, or copying a newer version's list, which goes stale. A list of what is used is also stricter than "is in the standard library": it keeps out standard-library modules the plugin has no business importing. A new import means editing the test, where a reviewer sees it.

## Consequences

- These are tests on the source. They do not watch what the code does when it runs.
- A change that needs a new module adds it to the list in the same change.

Decided by: technical-architect.
