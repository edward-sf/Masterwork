---
schema_version: 1
title: mw computes what a build changed, down to the line, with keyed line fingerprints and no copy of any file, and stops a build that changed what its card does not list
status: accepted
supersedes: ["0024"]
---
# 0057. mw computes what a build changed, down to the line, with keyed line fingerprints and no copy of any file, and stops a build that changed what its card does not list

<!-- Decision records name Roles, never people. -->

## Context

A review has to read exactly what a build changed, in a project with or without git, and Masterwork never changes git. Canon:decisions/0024 recorded which files changed, with no copy of any file and no stored difference. So a reviewer could not tell a problem already in a touched file from one the change made, and the first live runs failed changes for lines that were there before. The options weighed were:
- a read-only git diff, which counts from the last commit rather than where the work began, obeys the repository's own settings and would bring removed text out;
- kept copies of files, which the human ruled out;
- keyed hashes of each line.

## Decision

`mw` looks at the files under a card's Touches when a task begins and again when its build is passed. It records what was added, changed or removed, as paths, kinds and hashes. A build that changed nothing under Touches cannot pass, unless it says `built: nothing` after a send-back or a carry (see the decision on nothing to change).

To stop a build that changed something its card does not list, `mw` also looks at a fixed list of agent settings files, and, where the project uses git, at what `git status` lists. Any such change stops the build.

**Line fingerprints.**
- The start record and each task's before record also hold, for each file, the first 16 hex characters of SHA-256(key + line) for every line.
- The key is 32 random bytes kept only in `package.md`. Finishing and abandoning remove it from the archived copy.
- No line fingerprints are taken for a file with a NUL byte, over 1 MiB or 5,000 lines, past 200,000 lines in a record, or named as a data, secret or key file.

**The comparison.** It trims equal ends, anchors on lines unique to both sides, and extends equal lines into each gap. It needs no import, runs in O(n log n), and never lists too little.

**What a change record holds.** Each changed file has its `lines`, or `null` where `mw` cannot tell, and the record says whether it counts from the task or the run. No record holds file contents. No dispatch names a record with fingerprints.

Enforced in code: `changes.py` and `production.py`, with `tests/test_changes.py`, `tests/test_production.py` and `tests/test_finish.py`.

## Rationale

The Technical Architect chose two looks by `mw` because they work with and without git, leave the person's own uncommitted work out of the build's change, and need no report from the Role most likely to be misled.

The human decided that no copy of a file is kept and that a change outside the card's list stops the build. The human later agreed to line fingerprints (D-002), on being told what they can reveal while the key exists. The Security Engineer asked for the watch on agent settings files, for line ranges that never list too little, and for bounded time. The Privacy Engineer asked that data and secret files get none.

## Consequences

- Without git, `mw` sees nothing outside a card's Touches except the agent settings files.
- While a run is open, someone with the project's files and `package.md` could use a line fingerprint to check a guess at a short line. After finishing or abandoning, the key is gone. Whole-file hashes have no key.
- Reviewers see where lines were taken out but not what they said.
- A look past its caps is not complete, and the build cannot pass.

Decided by: technical-architect, with the human (E-001, D-002), security-engineer for the settings files and S12 to S14, and privacy-engineer for R13 to R15.
