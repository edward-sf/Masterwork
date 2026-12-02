---
schema_version: 1
title: Every finish also refuses a draft holding an email address, and no code reads a person's name
status: superseded by 0054
supersedes: ["0045"]
---
# 0046. Every finish also refuses a draft holding an email address, and no code reads a person's name

<!-- Decision records name Roles, never people. -->

## Context

Finishing copies the package's drafts into the project, where they may be kept and shared for good. Decision 0045 made every finish refuse a draft holding a full path or a character that does not print, and left checks for email addresses and the local git identity in brief B-0006. Project documents are meant to describe people and data, never copy them.

## Decision

`drafts.py` reads each draft once, through the project's bounded reader with a 1 MiB limit, and refuses one that holds the project folder's or the home folder's full path, a character that does not print, or an email address. Three kinds of address are let through: one at a domain reserved for examples (example.com, example.net, example.org and names under them, and names ending .example, .invalid, .test or .localhost); git's `git@host:` repository address; and, in a project document's draft only, an address the current document of the same name already holds, compared without regard to case. A refusal names the file, the line and the kind, never the text, and for an address says to describe it instead. There is no override and no setting. The checks run at every finish, by hand and adoption included, and at the Integrator's dispatch and pass, the summary and the approval of a run. No code reads anyone's git name, from git's settings or from commits, and the git commands Masterwork may run are unchanged.

## Rationale

An address in a project document is either a leak or a contact address with a better home, such as the README. The reserved domains let made-up examples through, and keeping an address the current document already holds lets a document the person wrote an address into be redrafted. The address scan is driven by finding each `@` and looks at each character a bounded number of times, so a draft at the size limit costs only its length. A name check was weighed and left out (card E-001): the address check already catches the git address, matching a name refuses ordinary words, and reading the name would widen what Masterwork reads from git.

## Consequences

- Names, secrets and every other kind of personal data in a draft are still an instruction to the Roles and the human's own reading; the guide and the plugin README say so.
- An address that is real but made up for an example, at a domain that is not reserved, is refused; the way on is to describe it or use example.com.
- A name check for higher stakes is brief B-0027.

Decided by: human (E-001), with security-engineer (S8, S9) and privacy-engineer (R1 to R5) for the requirements.
