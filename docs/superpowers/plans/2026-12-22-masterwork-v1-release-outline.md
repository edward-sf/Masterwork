# Masterwork v1.0.0: how this repository changes: outline

Status: proposed on 2026-12-22. The decisions marked **(decided)** are the maintainer's. The split into parts and their order are a proposal that awaits the maintainer's agreement. This is an outline, not an implementation plan: each part gets its own detailed plan when it is reached.

Design: [`../specs/2026-12-22-masterwork-v1-design.md`](../specs/2026-12-22-masterwork-v1-design.md), approved on 2026-12-22.

The marks mean what they mean in the design. **(decided)** is the maintainer's own decision. **(shown)** is a proposal the maintainer saw and did not correct. **(call)** is a choice made while writing this outline.

## Decisions

- **One release branch.** `release/v1.0.0` is cut from `main`. `main` keeps serving 0.2.0 until the maintainer merges the one release pull request. **(decided)**
- **The approved design goes to `main` first,** in a small pull request of its own. **(shown)**
- **1.0.0 is built by the design's own rules, by hand,** until the plugin can carry them: units that land on the release branch, a fresh reviewer using Ponytail for each unit, an audit before the release is ready, and the maintainer's merge. **(shown)**
- **The old code is deleted, not archived.** The tags `v0.2.0`, `evidence/0.1.0` and `evidence/0.2.0` keep it. **(shown)**
- **Scaffold's pull request stays open** as the source to lift from, until 1.0.0 has what it needs. What happens to it and to its repository after that is the maintainer's to decide. **(shown)**
- **Issues tied to the old design are closed** with a pointer to the new one. They are listed for the maintainer first, and none is closed without a go-ahead. **(shown)**
- **The 0.3 worktree and its local workfiles stay untouched.** **(shown)**
- **The branding work on `mw-branding-v1` is pulled in as the finishing polish unit of 1.0.0.** **(decided)**

This repository's working rules hold throughout: every commit is signed off; nothing is pushed, merged or tagged, and nothing reaches `main`, without the maintainer's go-ahead; and the wording of `BRIEF.md`, `README.md`, `CHANGELOG.md`, `docs/scorecard.md` and `plugin/README.md` is shown before it is changed.

## What `main` holds, and what happens to it

Counted on `main` at `aadf97d`.

| Path | Files | What happens |
| :--- | ---: | :--- |
| `plugin/` | 74 | Removed in the first unit, then rebuilt as the new plugin |
| `roles/` and `tools/build_roles.py` | 18 | Removed |
| `masterwork/` | 70 | Removed. These are the documents the old tool wrote about this repository |
| `tests/` | 46 | Tests of removed code go with it. The test of the plugin-directory check stays |
| `evals/` | 262 | The old plugin's scenarios, fixtures and results are removed. Part 1 decides whether its runner is reused |
| `docs/` | 38 | The trials, the scorecard, the verification notes and the earlier specs and plans stay as history |
| `BRIEF.md`, `README.md`, `CHANGELOG.md`, `AGENTS.md`, `plugin/README.md` | 5 | Rewritten in part 6, wording shown first |
| `LICENSE`, `CONTRIBUTING.md`, `SECURITY.md`, CI, `tools/check_compliance.py`, the marketplace file | | Kept, and updated where they name the old product |

## The parts, in order

Each part is one or more units on `release/v1.0.0`.

0. **The design on `main`.** Its own pull request: the design, this outline, and one line in `BRIEF.md` saying the design supersedes it.
1. **Clear the ground and measure.** Cut the release branch. Remove the old product. Lay the new plugin's skeleton, with its three dependencies. Check the seven things the design lists under "To verify before building". Build the cost script, the status tool for the documents environment and a thin build loop, and take the first measurement. The design puts this first, so that the design is measured before every skill is written.
2. **The GitHub environment.** The record on GitHub, the status tool and the ready check reading it, and the test doubles for GitHub lifted from Scaffold.
3. **Shaping and the full build loop.** The plan's marks, units, the review seat, the fix loop, rulings and questions, and the stops.
4. **Audit and release.** The audit loop, the private path for a vulnerability, the ready check, and the steps after the maintainer's merge.
5. **Adoption and the two optional skills.**
6. **Documents and housekeeping.** The brief, the READMEs, the changelog, the scorecard and the agent guide; the old issues.
7. **Evidence.** Scenarios for every skill, the three live releases the design asks for, and their cost published.
8. **Finishing polish: the brand.** The work on `mw-branding-v1` (pull request 43: 44 files under `assets/brand/`, cut from the 0.1 commit) is brought onto the release branch and applied.

Then the ready check, the release pull request, and the maintainer's merge.

## Open, for the maintainer

1. **Version numbers between 0.2.0 and 1.0.0,** and whether testers get pre-releases from the release branch.
2. **Scaffold's pull request and repository** once 1.0.0 has lifted what it needs.
3. **The licence of what is lifted from Scaffold.** Its repository states none, and this one is Apache-2.0. Both have the same author, so the call is the author's.
4. **Pull request 43,** when its work lands on the release branch: closed, or pointed at the release branch.

## Seen while preparing this outline

These bear on the design's list "To verify before building". They were looked at, not tested.

- **Item 3, where token counts are kept.** Claude Code keeps one transcript file per session in a folder per project. Each request's line carries its token counts, a request identifier and a time. Each session also has a `subagents` folder, which was not opened.
- **Item 4, a further message to an agent that has returned.** The desktop app's own tool description says it can be done. It was not tried, and the command line was not checked.
