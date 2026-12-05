---
schema_version: 1
title: The build command is a thin skill and a guide section run by the main session, one Role at a time
status: accepted
supersedes: []
---
# 0031. The build command is a thin skill and a guide section run by the main session, one Role at a time

<!-- Decision records name Roles, never people. -->

## Context

The build command needs a loop: start or resume a run, dispatch each stage to its Role, read the return, record the stage, and stop where a person is needed. Only the Facilitator runs `mw` in a package. Claude Code's documentation, read on 2026-12-01 and not tested, says subagents started from the main conversation run in the background by default.

## Decision

`plugin/skills/build-package/SKILL.md` tells the main session to act as the Facilitator and follow the guide's new section "Running production", between "Approval" and "Building and finishing". The session gives a nine-point notice and waits for a yes before it starts a run or, in a later session, before the first dispatch. It dispatches one Role at a time with the text `mw` printed and nothing else, never asks for the background or for isolation, turns a background option off where the Agent tool has one, and in every case waits for the Role's return before any `mw` command or other dispatch. It takes its next move only from `mw`'s output and the Role's `Status` word, never writes a stage file or does a stage's work, and runs no git command. The yes to the notice is not recorded through `mw`. All of this is instruction, pinned by phrase and order tests in `tests/test_skills.py`.

## Rationale

Keeping the loop in the guide keeps one copy of the rules for running `mw`, which the guide already holds, and lets `resume-package` and `finish-package` name the same section. `mw` cannot tell one session from another, so a recorded yes could not be required per session; the Security Engineer accepted that at these stakes.

## Consequences

- What the session says and does is instruction only. Whether a model follows it is measured only by the live scenarios, which have not run.
- A Role started in the background is caught after the fact by `mw`'s checks: an early pass finds no stage file or a moved fingerprint.

Decided by: technical-architect; the notice's points from the security-engineer and the privacy-engineer.
