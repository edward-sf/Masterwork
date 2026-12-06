---
schema_version: 1
title: Git's own state is recorded when a task begins and compared before any git status
status: accepted
supersedes: []
---
# 0034. Git's own state is recorded when a task begins and compared before any git status

<!-- Decision records name Roles, never people. -->

## Context

Two Roles with a shell can change git: make a commit, switch what is checked out, stage files, set per-file flags, or change git's own settings. Some repository settings make `git status` start a program, and `mw` runs `git status` from the main session at every build pass.

## Decision

When a task begins, `mw` records git's own state as a fourth part of its before record, under fixed labels with hashes and no path: where git is, git's own settings files (including the hooks folder and `info/grafts`), the current commit and its name, local branches, tags and replacement refs, staging, and per-file flags. At every dispatch and pass it compares again, in order: where git is before any file under git's folder is opened, git's own files before any `ls-files`, and the whole comparison before any `git status`. A difference refuses. Git's own files are hashed where they are, also outside the project, as regular files with no link followed. Remote-tracking refs, the stash and global and system configuration are left out. Enforced in code: `changes.look_at_git`, `production._git_unchanged`, with `tests/test_changes.py` and `tests/test_dispatch.py` (a changed setting naming a program is refused and the program never starts).

## Rationale

The order is the control: a setting changed during a stage is found before git can act on it. Hashing git's folder outside the project is needed for worktrees, where every pass would otherwise refuse. Remote refs move with an editor's background fetch, and would stop ordinary runs.

## Consequences

- After an amend and a new start, the first `git status` runs under whatever settings are then in place; the guide tells the session not to start again after a git-settings refusal until the human has looked.
- Files pulled into git's configuration by `include` are not hashed.
- No `gitops` change: only `rev-parse` and `ls-files` are added in use.

Decided by: technical-architect, for the security-engineer's S11 to S13 (C8), R-2 and R-4.
