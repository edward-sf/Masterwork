---
schema_version: 1
title: The three building Roles are written and held out of the plugin by the build tool
status: accepted
supersedes: []
---
# 0022. The three building Roles are written and held out of the plugin by the build tool

<!-- Decision records name Roles, never people. -->

## Context

The Factory needs three Roles that work one task: the Engineer builds it, the Test Engineer tests it and the Code Reviewer reviews it. Two of them need a shell to run a project's tests. A plugin's agents load with the plugin, and Claude Code chooses a helper on its own from each agent's description. Its documentation, read on 2026-12-01 and not tested in a live session, gives a plugin no way to keep an agent out of that choice while leaving it usable by name. Nothing in Masterwork runs a building Role yet: there is no build command.

## Decision

The three Roles are complete sources in `roles/`. One set in `tools/build_roles.py`, `HELD`, names them. The build validates and renders a held Role like any other, and writes no agent file and no roster entry for it. Tests read the rendered text, so the Roles' tools and wording are pinned now: exactly the Engineer and the Test Engineer list `Bash`, the build refuses `Bash` for any Role outside the Factory half and refuses a tool name it does not know, and no shipped agent has a shell. Releasing the Roles is one change: empty `HELD`, rebuild, and bring the tests that pin the shipped state up to date. Enforced in code: `tools/build_roles.py`, with `tests/test_build_roles.py` and `tests/test_roster_contract.py`.

## Rationale

The human decided that the Roles go into the plugin only if they can be kept out of automatic choice, and otherwise wait for the build command. No user should have a Role that can run commands with nothing to direct it. The Technical Architect put the mark in the build tool, not in each Role's source, because shipping is a release decision and not part of what a Role is, and one set makes the release a single obvious edit.

## Consequences

- The plugin ships eight agents and a roster of nine Roles, as before. A stage file has no owner in the shipped roster until the Roles are released.
- The rules every building Role shares are written in each of the three sources, and a test keeps them identical. The shared conventions ship in every agent, so they do not describe Roles a user does not have.
- The package that adds the build command releases the Roles, and takes on what the Security Engineer and the Privacy Engineer listed as needed before any building Role is run.
- How Claude Code treats a plugin's agents was read in its documentation and not measured.

Decided by: human, with technical-architect for the mechanism.
