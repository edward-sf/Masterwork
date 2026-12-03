---
schema_version: 1
title: mw computes what a build changed itself, with no git, and stops a build that changed what its card does not list
status: superseded by 0057
supersedes: []
---
# 0024. mw computes what a build changed itself, with no git, and stops a build that changed what its card does not list

<!-- Decision records name Roles, never people. -->

## Context

A review has to read exactly what a build changed, in a project with or without git, and Masterwork never changes git. The files a task may change are the ones its card lists under Touches, which the human agreed. The record could have been git's own, a list the Engineer writes, a hash of the whole project, or copies of files from before the task.

## Decision

`mw` looks at the files under a card's Touches when a task begins and again when its build is passed, and records what was added, changed or removed, as paths, kinds and hashes. It keeps no copy of any file and no file's contents, and the build's own report carries no list of changes. A build that changed nothing under Touches cannot pass. A test or review names the change record by its hash, and cannot pass once the files under Touches differ from what the build left. To stop a build that changed something its card does not list, `mw` takes two more looks at the same two moments: at a fixed list of agent settings files (`.claude/` without its worktrees folder, `.mcp.json`, `CLAUDE.md`, `CLAUDE.local.md`, `AGENTS.md`), with or without git; and, where the project uses git, at the files `git status` lists, read-only. Any such change stops the build. The record of the files when a task began is kept across a failed check and taken anew when a task is reopened. Enforced in code: `changes.py` and `production.py`, with `tests/test_changes.py` and `tests/test_production.py`.

## Rationale

The Technical Architect chose two looks by `mw` because it works with and without git, leaves the person's own uncommitted work out of the build's change, and needs no report from the Role most likely to be misled. The human decided that the build report carries no list of its own, that no copy of a file is kept, and that a change outside the card's list stops the build. The Security Engineer asked for the watch on agent settings files, because a project's own local settings file is commonly one git ignores, and a change there reaches furthest.

## Consequences

- Without git, `mw` sees nothing outside a card's Touches except the agent settings files, and its output says so.
- With git, files git ignores, the skipped cache and dependency folders, `.claude/worktrees/` and anything outside the repository stay unseen. The look relies on what git reports: it is a check on changes nobody hid, not a barrier.
- A permission rule the user saves from a prompt during a build changes a settings file and stops that build. A way to accept such a change is left to the package that adds the build command.
- A look past its caps (1,000 entries, 256 MiB under Touches; 64 MiB of settings; 10,000 paths from git) is not complete, and the build cannot pass.
- A reviewer reads each changed file in full, since there is no stored difference.

Decided by: technical-architect, with the human (E-001) on the written list, and security-engineer on the settings files.
