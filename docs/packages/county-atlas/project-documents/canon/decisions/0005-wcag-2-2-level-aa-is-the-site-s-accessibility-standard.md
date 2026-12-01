---
schema_version: 1
title: WCAG 2.2 level AA is the site's accessibility standard
status: accepted
supersedes: []
---
# 0005. WCAG 2.2 level AA is the site's accessibility standard

<!-- Decision records name Roles, never people. -->

## Context

The project's earlier accessibility work followed WCAG AA in practice, with contrast tests, one focus ring and automated checks, but no document named a target. The county pages needed one to be measured against.

## Decision

The site commits to WCAG 2.2 level AA. On the county pages this fixed, among others: tables that keep their roles when a phone stacks their rows, a category heading that holds a button with a fixed name, repeated links named for their measure, text alternatives for charts, focus that lands once on arrival, no horizontal scroll at 320px, and 24px targets.

## Rationale

It matches what the site already did, and a standard is easy to claim and hard to retrofit. No legal duty applies that the human knows of.

## Consequences

New work is checked against AA. Known gap, accepted: for a measure that is not ranked, the county's position among counties is shown only by a mark hidden from assistive technology. Screen-reader behaviour is covered by automated checks only; no manual pass has been made.

Decided by: human, on the accessibility-specialist's recommendation.
