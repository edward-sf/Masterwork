---
schema_version: 1
title: The race and ethnicity breakdown shows only what the source reports, and previews carry no figures
status: accepted
supersedes: []
---
# 0004. The race and ethnicity breakdown shows only what the source reports, and previews carry no figures

<!-- Decision records name Roles, never people. -->

## Context

County pages are the first place the site shows County Health Rankings outcomes by race and ethnicity. The figures are published rates with the source's small-number suppression already applied, so they say nothing about any person. The risk is to groups: a small group's figure in a named county read out of context, or combined with the population profile on the same page to estimate a count.

## Decision

The section shows only the data file's values for the county: each group's value, range and flag, and the county overall row, in the source's order, behind a framing note. A group the source flags as unreliable keeps its value and range and is marked "Unreliable estimate". "Not reported" appears only for a group with no value. Nothing is derived (counts, differences, ratios, gaps), and nothing is combined with "Who lives here". The breakdown is never mapped, ranked, sorted or compared across counties. A county's title, description and link-preview text carry its name and fixed wording only.

## Rationale

The source's unreliable flag is about precision, not disclosure, and hiding a published value would protect no one and make the page untrue. Derived figures from small groups are the only way the page could say more than the source. Preview text travels without the framing note.

## Consequences

Any future summary, comparison or chart built on these figures needs a privacy review first. The human chose to show the section on county pages.

Decided by: privacy-engineer; shown on county pages by the human.
