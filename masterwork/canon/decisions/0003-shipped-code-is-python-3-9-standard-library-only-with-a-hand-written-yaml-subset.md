---
schema_version: 1
title: Shipped code is Python 3.9, standard library only, with a hand-written YAML subset
status: accepted
supersedes: []
---
# 0003. Shipped code is Python 3.9, standard library only, with a hand-written YAML subset

<!-- Decision records name Roles, never people. -->

## Context

The plugin runs on users' machines through `python3`, with no install step. This record describes a choice that existed before the project documents were adopted.

## Decision

Shipped code uses only the Python standard library and runs on Python 3.9 and later. `yamlsub.py` is a hand-written parser for a subset of YAML, and every frontmatter block and YAML file the plugin reads stays inside that subset. CI runs the suite on Python 3.9 through the current release.

## Rationale

The guidance for agents says the standard-library rule is why `yamlsub.py` exists. Why 3.9 is the floor, and why there are no dependencies at all, is not stated in the repository. The likely reason is that a plugin with no install step cannot install packages. That is an inference, unchecked.

## Consequences

- Every YAML and frontmatter format the plugin reads is limited to the subset.
- No test enforces "standard library only". It was observed by reading the code at adoption.

Decided by: technical-architect (recorded at adoption).
