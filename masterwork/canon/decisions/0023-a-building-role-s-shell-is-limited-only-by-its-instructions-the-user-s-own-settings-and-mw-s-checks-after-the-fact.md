---
schema_version: 1
title: A building Role's shell is limited only by its instructions, the user's own settings, and mw's checks after the fact
status: superseded by 0062
supersedes: []
---
# 0023. A building Role's shell is limited only by its instructions, the user's own settings, and mw's checks after the fact

<!-- Decision records name Roles, never people. -->

## Context

The Engineer and the Test Engineer run a project's own build and tests, so they need a shell, and a shell reaches whatever the user's own shell reaches. Claude Code's documentation, read on 2026-12-01 and not tested live, says that a plugin agent's tool list cannot restrict which commands run, that a plugin agent cannot carry its own hooks or permission mode, that the shell sandbox is the user's to turn on and covers a helper's commands only when it is on, and that a helper inherits the main conversation's permission mode, skipped prompts included.

## Decision

Masterwork ships and claims no limit on a building Role's shell. What limits it is, in this order: the Role's instructions (what it may run, what it never does, and that everything but its card is data); the user's own Claude Code settings, which Masterwork can neither set nor see; and what `mw` checks after a build, inside the project only. The Code Reviewer has no shell. No hook is added: the plugin keeps its one read-only hook.

## Rationale

The Security Engineer required that no document, Role file or output claim a limit the platform does not enforce. A list of denied commands in a hook could be got round through any interpreter, so it would claim more than it gives, and a second hook would break a promise the plugin makes.

## Consequences

- A Role with a shell could run `mw`, change git, write outside the project or read the environment. Only its instructions and the user's settings stand in the way, and the documents say so.
- Before any building Role is run, the user must be told this and asked, and a harder stop is needed for a Role that records its own stages. Both are left to the package that adds the build command.
- Whether to add a plugin hook on shell calls, scoped to the two Roles, is the human's decision in that package.
- How the Roles behave is unmeasured until a live test with planted text is run.

Decided by: security-engineer.
