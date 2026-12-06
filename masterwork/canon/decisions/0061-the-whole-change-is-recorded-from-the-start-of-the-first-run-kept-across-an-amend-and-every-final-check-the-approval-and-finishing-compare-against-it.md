---
schema_version: 1
title: The whole change is recorded from the start of the first run, kept across an amend, and every final check, the approval and finishing compare against it
status: accepted
supersedes: ["0042"]
---
# 0061. The whole change is recorded from the start of the first run, kept across an amend, and every final check, the approval and finishing compare against it

<!-- Decision records name Roles, never people. -->

## Context

`mw production start` records every file under all the plan's cards, and the final checks compare the whole change against that record (canon:decisions/0042). An amend partway through a run cleared the record. So code built before the amend was not in the new run's final checks unless a task changed it again. And a task whose files already matched its card could not pass its build. Changing what was agreed is the usual way out of a stopped run, and it ended in a stuck run or in built code no final check read.

## Decision

`mw production start` records every file under all the plan's cards, with their line fingerprints and the Touches covered. Caps refuse a start whose record cannot be complete.

**What an amend keeps.** It keeps the start record, the key for line fingerprints, the count of reported untrusted text and the closer-review mark. It clears the rest: the tasks, the answers, the checks that sent work back, the person's words and the counts.

**The next start.** It carries the earlier record. A path the earlier record covered keeps its earlier hash and lines, and any other path is taken as it is now. `production["carried"]` records the carry. An earlier record that is not the one `mw` wrote is not used, and `start` says so.

**The final checks.** When they begin, `mw` takes a package record and the whole change, counted from the start record. Every closing dispatch, pass, the summary and the approval compare against them. After a carry, a task's build may say `built: nothing`. Finishing after a run writes only the drafts the record holds.

Enforced in code: `state.amend`, `production.start`, `production._take_package_record`, `production._closing_compare`, with `tests/test_closing.py`.

## Rationale

An approval or a security check that covers different files from those read is worth nothing. What was learned about code that stays should stay with it. The human took both parts of the brief (D-003). The Security Engineer required that the count of reported text and the closer-review mark be kept, and that nothing from an earlier plan reach a new task.

## Consequences

- Built files that no card of the new plan lists are not in the new run's final checks, and the person is told so.
- After two amends in a row, a path the first run covered and the second plan dropped is taken as it then is at a third start.
- The key for line fingerprints is kept across an amend, until finishing or abandoning.
- The person's own edits between two runs count as part of the change.

Decided by: human (D-003), with technical-architect for its form and security-engineer for S17.
