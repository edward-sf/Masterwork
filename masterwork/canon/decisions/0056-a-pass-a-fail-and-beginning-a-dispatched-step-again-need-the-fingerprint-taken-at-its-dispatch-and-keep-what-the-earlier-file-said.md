---
schema_version: 1
title: A pass, a fail and beginning a dispatched step again need the fingerprint taken at its dispatch, and keep what the earlier file said
status: accepted
supersedes: ["0033"]
---
# 0056. A pass, a fail and beginning a dispatched step again need the fingerprint taken at its dispatch, and keep what the earlier file said

<!-- Decision records name Roles, never people. -->

## Context

While a Role works, it could run `mw` or write into Masterwork's own files. Canon:decisions/0033 bound `pass` and `fail` to a fingerprint of the package folder taken at dispatch. A step is also begun again by a new dispatch:
- when a Role was blocked;
- when its file was not in its form;
- when the person confirmed something;
- in a new session.

Nothing compared the folder there, and what the earlier file said was not kept.

## Decision

`mw production dispatch` prints one value, `since`, a SHA-256 over every file in the package folder, leaving out by exact path:
- the current stage's file;
- the dispatched Role's scratch folder for the task;
- `mw`'s own refusal records at the current step;
- at `integration`, the `adrs/` folder.

`pass`, `fail`, `accept-change` and, once the step was dispatched, `say` and `dispatch` itself need that value. They refuse, changing nothing, when the folder no longer gives it. `production["dispatched"]` holds the step of the last dispatch.

`dispatch --begin-again` begins a dispatched step without the value, for a new session or a redo after a document draft changed. It writes a log line, counts in `begun_again`, drops the person's words, and is shown at the final approval. On a step not yet dispatched, either flag is ignored.

When a dispatch begins a step again, it reads the file that names the ending step, well formed or not:
- untrusted text it reported counts in `noticed`;
- a `fail` at a check or a flagged screen counts in `redone` and goes to the log;
- a failed closer review or a flagged screen sets `closer_due`;
- problems with its form reach the next Role as up to five fixed lines from `stages.check`.

Enforced in code: `production.dispatch`, `production._ending`, `production._fingerprint`, `production._require_since`, with `tests/test_dispatch.py`.

## Rationale

A required argument cannot be skipped in a long run. Beginning a step again is an ordinary move once a Role can be blocked or a fact confirmed, so it needs the same check as a pass. A check begun again instead of recorded must not erase that it failed, or a second try could pass the same work unseen.

## Consequences

- Anything that writes into the package folder during a stage stops its pass and its re-dispatch.
- A step begun again with `--begin-again` takes in whatever changed in the folder. The person sees the count in the summary.
- A malformed file with no "Untrusted content noticed" part counts as having reported, so an honest form mistake can bring the closer review.

Decided by: technical-architect, for security-engineer's S5, S6 and S22.
