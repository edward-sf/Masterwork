---
schema_version: 1
title: The human is shown each card as written before agreeing a plan
status: accepted
supersedes: []
---
# 0020. The human is shown each card as written before agreeing a plan

<!-- Decision records name Roles, never people. -->

## Context

The human's yes to a plan is the only check on what a card says: `mw` checks a card's form, never its meaning. The Experience Designer proposed showing one summary line for each task. The Security Engineer required that the human see the words a building agent will be given.

## Decision

When a plan is put to the human with the spec, each task is shown with its Task and Done when parts quoted exactly as written, its Needs items as written with their notes, and every path under Touches. Cards that a Role called out, because they touch agent settings, the build pipeline, hooks or the project's dependencies, are named before the list. The question then names the plan: "Are this spec and this plan right?", with the sentence "Saying yes agrees the plan as well as the spec." directly before it. Without a plan the question stays "Is this spec right?". If the plan changes after it was shown, all of it is shown again. Before the human sees a plan, the Facilitator checks it with `mw production status`, sends back any card that holds personal data or a secret, and has the Security Engineer read it. All of this is an instruction to the Facilitator: tests pin the wording in the guide, and nothing in code can see what the human was shown.

## Rationale

The human settled the disagreement (E-001) in favour of the Security Engineer's requirement. The Experience Designer's shorter layout is recorded as dissent. Naming the plan in the question was the Accessibility Specialist's requirement, which the Experience Designer accepted: a long message should end by saying what a yes agrees.

## Consequences

- A plan with many tasks makes a long message. No limit is set on the number of tasks.
- The Planner is told to keep Task and Done when to a few sentences each, so they can be shown whole. Nothing in code holds it to that.
- Nothing binds what was shown to what is approved.

Decided by: human (E-001), with the question's wording by experience-designer on the review by accessibility-specialist.
