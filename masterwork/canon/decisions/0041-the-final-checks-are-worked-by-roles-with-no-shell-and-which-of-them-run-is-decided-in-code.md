---
schema_version: 1
title: The final checks are worked by Roles with no shell, and which of them run is decided in code
status: accepted
supersedes: []
---
# 0041. The final checks are worked by Roles with no shell, and which of them run is decided in code

<!-- Decision records name Roles, never people. -->

## Context

The whole change a run built has to be reviewed against the spec, screened for security, and turned into decision records before the human is asked to approve it. The Roles that build and test have a shell; the code they wrote is what the final checks read. The Code Reviewer's rules start from a task card, and a review of the whole change has none.

## Decision

The closing format has six stages, in an order the plugin fixes: `package-review`, worked by a new Spec Reviewer; `integration`, where a new Integrator writes decision-record drafts and nothing else; `security-screen` and `security-review`, the quick screen on the fast model and the closer review, worked by a new Security Reviewer (dangerous class); `privacy-review`, worked by the Privacy Engineer; and `human-approval`, the gate. None of these Roles has a shell, and the four share one section of rules for a closing stage. Which stages run is decided in `production.py` by stage id: the closer review is required, and the quick screen passed over, when the change has a risky kind of file, when text that tried to give instructions was reported anywhere in the run (a count `mw` keeps), or when there is a SECURITY.md or PRIVACY.md draft; a clear screen passes the closer review over; the privacy read runs only when the package's privacy screen was flagged. Each check that fails names the tasks to redo, or `package` for the drafts alone.

## Rationale

A Role per reading scope keeps each Role's rules whole: a review with no card would be an exception to the building Roles' shared rules, which a test keeps identical. Readers with no shell cannot change what they read. A fast model reading code a shell Role wrote should not be the only judge where `mw` can see, without judging, that the change is risky. The Privacy Engineer reads the finished change because it set the requirements (D-007).

## Consequences

- The plugin ships fourteen Role agents; the roster names an owner for every stage a Role works.
- The reasons for a closer review are stored when decided, so the dispatch and the summary give the same ones.
- The security check is a model's reading and can miss things; the documents say so.

Decided by: technical-architect, with security-engineer and privacy-engineer for the requirements and the human (D-007) for the privacy read.
