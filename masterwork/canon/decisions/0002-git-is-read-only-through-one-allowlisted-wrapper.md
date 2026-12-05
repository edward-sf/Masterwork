---
schema_version: 1
title: Git is read-only, through one allowlisted wrapper
status: accepted
supersedes: []
---
# 0002. Git is read-only, through one allowlisted wrapper

<!-- Decision records name Roles, never people. -->

## Context

Masterwork writes files into the user's repository. This record describes a choice that existed before the project documents were adopted.

## Decision

Only `gitops.py` starts a process. It allows the git commands `rev-parse`, `status`, `diff`, `log` and `ls-files`, and turns away anything else before git starts, with no shell. Finishing leaves its files uncommitted. Instruction files may not use words that tell a model to change git. Evidence: `gitops.READ_ONLY` and `gitops.run`, and `tests/test_git_rule.py`.

## Rationale

It backs the product's promise that Masterwork never changes git. The repository states that promise as a principle (the guidance for agents, the plugin description, the `finish.py` docstring). Why the product leaves git to the person is not written in the code, and the design brief was not read for a reason at adoption.

## Consequences

- Users keep and share the files themselves.
- Finding the project root uses git when it is present and falls back when it is not.
- The word test limits the wording of instruction files.
- A git command outside the allowlist is reported as an error with exit code 1, not as a refusal with exit code 2.

Decided by: technical-architect (recorded at adoption).
