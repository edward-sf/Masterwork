---
schema_version: 1
title: mw prints plain text through one gate, and its exit codes stay 0, 2 and 1
status: accepted
supersedes: []
---
# 0049. mw prints plain text through one gate, and its exit codes stay 0, 2 and 1

<!-- Decision records name Roles, never people. -->

## Context

`mw`'s output is read by the session's model and sometimes by the person, with or without assistive technology. Before this decision nothing kept it plain: a file's text, an exception's message or git's error text could reach it, a hand-edited record could add a line that looked like `mw`'s own, and exit code 1 covered several unrelated cases that no document described (briefs B-0009 and B-0011).

## Decision

Every character `mw` prints passes one gate in `cli.main`, which shows any character that does not print, other than the line feed, as its code point in square brackets, such as `[U+001B]`. Free text from a record is printed on one line, a word typed on the command line that a refusal repeats is quoted, and fields of `package.md` that are not in the form `mw` writes make the file damaged. No output holds an exception's text, git's own error text or argparse's echo of the words typed. Everything goes to standard output. The exit codes stay as they were and are written down in the plugin README: 0 when done, 2 when a rule refused (the message starts `refused:` and names the way on), and 1 when it could not go on (the message starts `error:` or `usage:`, except `mw migrate check`'s own lines). There is no machine-readable mode.

## Rationale

A rule that must hold goes in code, and one gate covers every command, including ones added later; the sweep test in `tests/test_output.py` runs every command against hostile records and checks it. Splitting exit code 1 would publish numbers that can never be taken back, and nothing reads more than zero or not. Square brackets keep a code point apart from the text beside it for a screen reader.

## Consequences

- A record a person edits by hand into a form `mw` does not write is refused as damaged, with fixed wording.
- The words of a message may change between releases; only the exit code is meant for a script.
- A trial with a screen reader and a magnifier is still not recorded (brief B-0011).

Decided by: human (D-003) for the exit codes; technical-architect for the gate, with experience-designer and accessibility-specialist (R1 to R5) for its form and security-engineer (S10 to S13) for its requirements.
