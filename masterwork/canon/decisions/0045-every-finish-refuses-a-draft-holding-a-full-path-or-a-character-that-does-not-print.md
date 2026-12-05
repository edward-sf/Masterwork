---
schema_version: 1
title: Every finish refuses a draft holding a full path or a character that does not print
status: superseded by 0046
supersedes: []
---
# 0045. Every finish refuses a draft holding a full path or a character that does not print

<!-- Decision records name Roles, never people. -->

## Context

Finishing copies the package's drafts into the project, where they may be kept and shared for good. No code looked at what a draft held, and finishing read each draft without a size limit.

## Decision

`drafts.py` reads each draft once, through the project's bounded reader with a 1 MiB limit, and refuses one that holds the project folder's or the home folder's full path, or a character that does not print, naming the file, the line and the kind, never the text, at most 50 problems and then a count. A draft is named only when its name is a project document's or a plain lowercase name. Finishing writes exactly the text it checked. The checks run at every finish, by hand and adoption included, and at the Integrator's dispatch and pass, the summary and the approval of a run. From brief B-0006 only the full-path check is taken (D-008); checks for email addresses and the local git identity stay in the brief.

## Rationale

A full path can carry an account name and is a sign that raw output was pasted in. Refusing before the approval means a finish refused after the yes can only come from a change made after it.

## Consequences

- Everything else about a draft (personal data, secrets, claims) is still an instruction to the Roles and the human's own reading; the plugin README says so.
- The existing finishing refusals keep their own wording and run after these checks.

Decided by: human (D-008), with privacy-engineer (CP-13) for the requirement.
