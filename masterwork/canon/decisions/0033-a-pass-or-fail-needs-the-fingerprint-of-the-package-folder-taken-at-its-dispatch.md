---
schema_version: 1
title: A pass or fail needs the fingerprint of the package folder taken at its dispatch
status: superseded by 0056
supersedes: []
---
# 0033. A pass or fail needs the fingerprint of the package folder taken at its dispatch

<!-- Decision records name Roles, never people. -->

## Context

While a Role works, it could run `mw` itself or write into Masterwork's own files: `package.md`, the decision log, another stage file, or a draft that finishing copies into the project. No look covered the package folder.

## Decision

`mw production dispatch` prints one value, `since`, a SHA-256 over every file in the package folder by path, kind and hash. Left out, by exact path: the current stage's own file, the dispatched Role's scratch folder for the task, and the two records `mw` itself writes on a refusal at the current step. `pass` and `fail` of a stage a Role works need `--since`, and refuse, changing nothing, when the folder no longer gives that value. The look has its own caps (10,000 entries, 256 MiB) and fails closed. The value is printed only and written to no file. Enforced in code: `production._fingerprint`, `_require_since`, with `tests/test_dispatch.py`.

## Rationale

A required argument cannot be skipped in a long run the way an instruction to compare two outputs can. Leaving out `mw`'s own refusal records keeps a refused pass from turning every later pass into a "moved" refusal; a false record there gains a Role nothing.

## Consequences

- Anything that writes into the package folder during a stage, an editor's swap file included, stops the pass. Such files would be left out by name if live runs show them.
- `fail` is checked the same way; git and the looks are not compared at a fail, so a check can always fail.

Decided by: technical-architect, for the security-engineer's S3 and S4 (C2).
