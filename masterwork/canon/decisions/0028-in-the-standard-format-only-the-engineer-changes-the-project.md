---
schema_version: 1
title: In the Standard format only the Engineer changes the project
status: accepted
supersedes: []
---
# 0028. In the Standard format only the Engineer changes the project

<!-- Decision records name Roles, never people. -->

## Context

The Test Engineer may find that something a task should do has no test. It could write the test into the project itself, or send the task back.

## Decision

In the Standard format the Test Engineer runs and reports, and changes no project file. A Done when item that no test covers is a failure, and the task goes back to the Engineer. The Code Reviewer changes no project file either. This is an instruction to the Roles, pinned by a test on their wording, and backed by one check in code: a test or review cannot pass once the files under the card's Touches differ from what the build left.

## Rationale

The human chose this over letting the Test Engineer add tests in the files a task lists. One writer of the project per task keeps the record of what changed exact, and a check that edited code would no longer be a check.

## Consequences

- A missing test costs one more round through the build.
- A later format that writes tests first can have a stage of its own for writing them.

Decided by: human.
