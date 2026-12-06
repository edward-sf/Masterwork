---
schema_version: 1
title: The human's approval is a plain answer in the conversation, recorded by the Facilitator
status: accepted
supersedes: []
---
# 0007. The human's approval is a plain answer in the conversation, recorded by the Facilitator

<!-- Decision records name Roles, never people. -->

## Context

A package needs the human's yes at several points: that the spec is right, the answer to a disagreement, and that files may be written into their project. This record describes a choice that existed before the project documents were adopted.

## Decision

The human answers a plain question in the conversation, and the Facilitator records the answer with `mw`. There is no approval command that the human types. This is an instruction, in the Facilitator guide and the skills. No code checks that the human was asked or what they said.

## Rationale

It keeps the Workshop a conversation. The Security Engineer's reading at adoption is that the project accepts the limit knowingly: the plugin README lists it among its known limits.

## Consequences

- Nothing proves the human approved or answered. The security document records this as its first assumption.
- What code guarantees instead is narrower: screening before approval, a computed class, a stop on an open dangerous disagreement, a spec frozen by its hash, and no silent overwrite at finishing.

Decided by: security-engineer (recorded at adoption).
