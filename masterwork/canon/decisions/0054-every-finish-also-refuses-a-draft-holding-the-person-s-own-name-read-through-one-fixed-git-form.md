---
schema_version: 1
title: Every finish also refuses a draft holding the person's own name, read through one fixed git form
status: accepted
supersedes: ["0046"]
---
# 0054. Every finish also refuses a draft holding the person's own name, read through one fixed git form

<!-- Decision records name Roles, never people. -->

## Context

Decision 0046 made every finish refuse a draft holding an email address, alongside full paths and characters that do not print, and decided that no code read anyone's git name. The name is the personal detail most likely to slip into a document that is kept and shared for good, and a name check was kept as brief B-0027. The human folded it into this package and decided its design in card E-001.

## Decision

`drafts.py` reads each draft once, with a 1 MiB limit, and refuses one that holds the project folder's or the home folder's full path, a character that does not print, an email address, or the person's own name. Email addresses are let through as in decision 0046: at a domain reserved for examples, git's `git@host:` repository address, and, in a project document's draft only, an address the current document already holds. The name is read once per command, only by the draft checks, through one fixed `git var GIT_AUTHOR_IDENT`, the one form of `var` added to the git commands Masterwork may run; any other form is refused before git starts. Only the whole name counts, as git has it, with the same capitals, as separate words. A name of fewer than two words or five letters is not checked. A project document's redraft may keep the name where the current document already holds it; a decision record's draft may not. The name is held in memory for that one command and never written, hashed, logged or shown, and a refusal names only the kind, the draft and the line. With no git, no name, or a git failure, the name check is skipped without a word. The checks run at every finish and at the Integrator's dispatch and pass, the summary and the final approval of a run. There is no override and no setting.

## Rationale

The value comes only from the person, works before the first commit, and costs one pinned read-only git form. The latest commit's author was weighed and not chosen: on a shared project, whoever made the last commit would choose the word that blocks finishing. The narrow match keeps refusals of ordinary words rare; matching a first name alone, or ignoring capitals, would catch more and refuse more ordinary text.

## Consequences

- Other people's names, a first name alone, a name written another way, and secrets are still an instruction to the Roles and the human's own reading; the guide and the plugin README say exactly what code checks.
- On a machine where git has no name set, the name check does nothing.
- The test suite empties git's own settings for every test, so it never reads the real identity of whoever runs it.

Decided by: human (E-001, D-002), with security-engineer (N1 to N6, A1, A2) and privacy-engineer (R10 to R18) for the requirements.
