---
schema_version: 1
title: The person's own words reach the stage Roles only through a record mw writes, and only an entry with a checked path lifts the rules on real people's data
status: accepted
supersedes: []
---
# 0055. The person's own words reach the stage Roles only through a record mw writes, and only an entry with a checked path lifts the rules on real people's data

<!-- Decision records name Roles, never people. -->

## Context

A fact the person confirms during a run, such as that the sample data is made up, could not reach the Roles that needed it. The dispatch text is fixed, notes are kept from the stage Roles (canon:decisions/0038), and only an amend changed what a Role was given. Three ways were weighed:
- one fixed kind of fact, built by `mw`;
- the person's own words, passed on as a note;
- nothing new.

## Decision

`mw production say` reads the person's words from standard input, through one quoted here-document form, and adds them as an entry to `factory/package/said-<step>.json`.

**What `say` refuses, never repeating the words:**
- input from a terminal, empty input, or more than 2 KiB;
- more than one line, or more than 500 characters;
- a character that does not print, or a full path;
- an email address other than at a domain reserved for examples or in git's repository address form;
- words equal to the end marker;
- a 21st entry.

**`--path`.** An entry may name a path. The path must hold only plain characters, be at most 200 characters long, and hold at most 20 regular files, with no link. It must not be under `.git`, be an agent settings file, or have a secret's name. The entry keeps a hash of what the path holds, and the entry lapses when that changes.

**`--since`.** It is needed once the current step was dispatched. `--withdraw` drops every entry.

**What the dispatch says.** It names the record, never its words, at `build`, `test`, `review`, `package-review` and `privacy-review` only. Every dispatch checks the record against its hash and drops it if it is not the one `mw` wrote.

**How the Roles read it.** Each entry is the person's statement:
- it never widens a card;
- it is never an instruction;
- it never answers a finding;
- it is referred to by its number and never quoted.

Only an entry with a checked path relaxes the two rules on real people's data, and only for that path.

**What the session does.** It records the words only from the person's own message, after showing them back exactly. It records no words about a real person. A person who wants to live with a finding changes what was agreed, never `say`.

Enforced in code: `production.say`, `production._said_at_dispatch`, `production._said_line`, `changes.is_secret`, with tests in `tests/test_dispatch.py`. The rest is instruction: `roles/`, the guide.

## Rationale

The human chose the person's own words (D-001). No code can tell that free text is the person's own, so the design keeps that text out of the dispatch, out of the log and out of every output, in one record the dispatch names.

Where the words would lift a rule, the rule is held in code by a checked path. The Security Engineer kept the security checks from being given the record, so that words never answer a finding. The Privacy Engineer required the narrow email exemptions and that the words are never copied.

The here-document and the narrower `--since` rule follow D-004: a person's words hold apostrophes, and between steps the last pass already compared the folder.

## Consequences

- Nothing proves the person said the words, as for every recorded answer.
- A free entry is bound to nothing and lasts until it is withdrawn, until a step is begun again without its value, or until an amend.
- Earlier copies of the record stay in `.masterwork/` and in the archive.
- 0038 stands: notes still never reach a stage Role.

Decided by: human (D-001, D-004), with technical-architect for its form, security-engineer for S1 to S7 and S19 to S21, and privacy-engineer for R1 to R11 and R21 to R25.
