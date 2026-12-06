---
schema_version: 1
title: The session-start notice passes on only fixed text, package names and numbers
status: accepted
supersedes: []
---
# 0047. The session-start notice passes on only fixed text, package names and numbers

<!-- Decision records name Roles, never people. -->

## Context

The session-start hook is the one place text from a project reaches a session without anyone asking for it, and a project's working files may have been written by someone else. Its schema report could pass on a parser's message, which quotes a line of a file, an exception's message, which can hold a full path, and the names of package folders that do not match the package-name pattern. The schema check ran only when the project had a configuration, so an open package written by another Masterwork went unreported until the first finish.

## Decision

The session-start notice and `mw migrate check` print only fixed wording, the fixed labels of Masterwork's own files, package names that pass the package-name test, schema versions, line numbers and counts. A failed check is one fixed sentence. Every file they open (the configuration, the documents index, each package's `package.md` and plan, and `.masterwork/current`) is read through the project's bounded reader, so none is read through a link, from a file that is not an ordinary file, or past a size limit. A folder whose name is not a package name is counted, never opened. The schema check runs whenever the project has working files, configured or not. The notice names at most ten packages, then how many more, and asks the model to pass a schema problem on in one sentence. The hook stays read-only and always exits 0.

## Rationale

Fixed text cannot carry an instruction or a person's data into the session, whatever a file holds. Reading through the bounded reader keeps a planted link or a named pipe from reading outside the project or stalling session start.

## Consequences

- A schema problem says which file and, for a header that cannot be read, which line, but not what is wrong with it; `mw migrate check` lists every problem the same way.
- A valid package name is still words someone chose.
- The pointer to the current package is read the same way for every `mw` command, so a pointer that is a link names no current package.

Decided by: security-engineer (S1 to S6), with privacy-engineer (R7, R8) and experience-designer for the wording.
