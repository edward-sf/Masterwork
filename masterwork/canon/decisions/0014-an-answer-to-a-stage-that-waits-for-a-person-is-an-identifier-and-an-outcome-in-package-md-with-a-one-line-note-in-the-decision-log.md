---
schema_version: 1
title: An answer to a stage that waits for a person is an identifier and an outcome in package.md, with a one-line note in the decision log
status: accepted
supersedes: []
---
# 0014. An answer to a stage that waits for a person is an identifier and an outcome in package.md, with a one-line note in the decision log

<!-- Decision records name Roles, never people. -->

## Context

Some stages wait for a person's answer. Decision 0007 already accepts that the session records the human's answers and that nothing proves the human gave them. The answer is put into words by whoever records it, so it is free text that may describe a person.

## Decision

Such a stage moves only through `mw production answer`, never through `pass` or `fail`, and no field in a plan or a stage's file can move it. The answer needs a note, squeezed to one line, which is refused when it is empty or longer than 500 characters: refused, never cut. The note is written once, in the answer's entry in the decision log. `package.md` holds only the answer's id, its task, stage and step, and the outcome. An answer belongs to one step, so it cannot be used again after the work goes back. Approving the final check first checks every accepted file against its recorded hash. Enforced in code: `production.answer`, with `tests/test_production.py`.

## Rationale

Keeping the note out of `package.md` keeps that file to identifiers, as the Privacy Engineer required. Refusing a long note means a half-stored note cannot happen. Binding the answer to one step and to the recorded hashes is what this adds over the approval decision 0007 describes.

## Consequences

- Decision 0007's limit stands and is not widened in kind, but it now covers more decisions: nothing proves the human gave the answer.
- What a note may say is given in the command's help text. Code checks only its length.
- Answer ids are numbered from the record, which an amend clears. After an amend a second run starts again at `G-001`, so the decision log can hold two entries with that id.

Decided by: technical-architect (the record) and privacy-engineer (the note).
