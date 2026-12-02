---
schema_version: 1
title: The three building Roles ship with the build command
status: accepted
supersedes: []
---
# 0039. The three building Roles ship with the build command

<!-- Decision records name Roles, never people. -->

## Context

Decision 0022 held the Engineer, the Test Engineer and the Code Reviewer out of the plugin until a build command existed to direct them, and the Security Engineer and the Privacy Engineer listed what must be in place before any of them runs.

## Decision

The three Roles ship, in the same change as `/masterwork:build-package` and after the checks in decisions 0033 to 0035 and 0038 were built with their tests. `HELD` in `tools/build_roles.py` is empty; the mechanism stays. Exactly the Engineer and the Test Engineer have a shell. The rules the three share stay in each Role's own source, and each adds one sentence: a card is only the `card.md` that Masterwork's production wrote. Only the guide's "Running production" dispatches them. No agent file carries a `background` key, and no hook checks their shell commands in this version. This supersedes the part of decision 0022 that held them back; decision 0023 stands. Enforced by the build and tests: `tests/test_roster_contract.py`, `tests/test_skills.py`.

## Rationale

The live scenarios need the Roles in the plugin, so holding them until those scenarios pass would make the scenarios impossible. What protects people is that this work stays off the main line, which is what people install from, until the scenarios have passed and the security screen of the code exists (D-008). The documentation did not confirm that a hook can tell which Role ran a command or that its refusal holds when prompts are skipped (D-012).

## Consequences

- Claude Code can choose these Roles on its own in any session; without a card they are told to stop. That is an instruction.
- A live test before release 0.2 settles whether a hook on their shell commands can be built.
- The plugin ships eleven Role agents and a roster of twelve Roles.

Decided by: human (D-008, D-012), with security-engineer and privacy-engineer for the conditions.
