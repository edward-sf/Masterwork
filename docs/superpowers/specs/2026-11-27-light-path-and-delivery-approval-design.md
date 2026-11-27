# Light path and delivery approval: design

Status: partly superseded by `docs/superpowers/specs/2026-11-27-writes-files-you-own-git-design.md`. Approved by the human on 2026-11-27, when it amended `BRIEF.md` for release 0.1.
Still in force: the offer and the short spec ("The light path (instructions only)"), except that approval is now a plain answer. Superseded: "Delivery approval", "The package name is optional", and the parts of "What the human sees", "Text and documents" and "Tests" about typed commands and the prompt hook.

## Intent

In 0.1 every change pays the full process: Roles, two typed approvals, distillation. A small change costs as much as a major feature, so people will skip the tool for small work. This change makes the cost match the size of the change, without weakening the rule that only a command the human typed can move work forward.

## Goals

- A small change takes three typed commands: `new-feature`, `approve-package`, `deliver-package`. Only the first needs anything after the command.
- A second approval at delivery is asked for only when there is something new to approve.
- Screening still runs on every package.
- **The human never needs to understand the machinery to take the next step.** The architecture may be sophisticated; using it must feel light. Masterwork always says what to type next, in plain words, and never expects the human to know a rule, a state or a term to get it right.

## Non-goals

- Rewording the privacy question at adoption (next friction pass).
- Shortening the onboarding tour (next friction pass).
- The `fix-bug` command (still 0.2).
- A new live eval scenario. The planned trial in a scratch repository covers this first.

## Anti-goals

- A package that skips screening.
- A change to a canonical document, or a decision record, reaching the base branch without an approval that covers it.
- Any approval record that did not come from a command the human typed.

## Approaches considered

1. **The typed `deliver-package` counts as the delivery approval (chosen).** The hook records it. One rule in both delivery modes, and every delivery keeps a typed command behind it.
2. **The package approval carries over to delivery.** Smallest code change, but with pull requests Claude could prepare a delivery with no typed step, and `merge-locally` would need its own rule.
3. **A separate light package kind.** Enforced in the state script, but the most code, and a package that grows must convert between kinds.

The human chose 1.

## Decisions made with the human

- The human always starts with `/masterwork:new-feature`. Masterwork proposes the light path; the human can ask for full shaping instead.
- Screening runs on every package, light or not.
- A typed step always comes before anything merges into the base branch under `delivery: merge-locally`.
- The typed `/masterwork:deliver-package` is that step when there is nothing new to approve.

## Design

### The light path (instructions only)

After screening, the Facilitator offers the light path when all of these hold:

- the package kind is `feature`;
- every screening is recorded `clear` (privacy may be `n/a`);
- the change alters no canonical document: no amendment to declare and no artifact state to change.

If the human accepts, the Facilitator:

- logs the choice in `decision-log.md`;
- writes a short `spec.md` itself, with four parts: Intent, What changes, What stays the same, Done when;
- dispatches no Role;
- presents the spec and asks for `/masterwork:approve-package <slug>`.

The package becomes a normal one, and the owning Roles come in, as soon as any of these is true: the human asks for full shaping, the change turns out to alter a canonical document, or a screening is flagged. After approval, a change of scope goes through `/masterwork:amend-package` as today.

No state, kind or `mw` subcommand is added. The approval check already requires only screening, no open escalation, no conflict and the human's approval.

### Delivery approval

- When the human types `/masterwork:deliver-package`, the `UserPromptSubmit` hook records a `delivery` approval if all of these hold: the current branch is that package's branch; the package is `approved` or `in_production`; its kind is not `adoption`; its `canon/` and `adrs/` folders hold no files; and `approvals.md` has no uncommitted changes. The name may be left out, in which case the package on the current branch is used.
- When any condition fails, the hook records nothing and says nothing alarming: `deliver-package` is not an approval command, and the flow carries on as it does today.
- The record uses the existing `delivery` gate and pins the drafts hash, so the delivery check in `deliver.py` needs no new rule. If delivery then writes a decision record or a document change, the hash no longer matches and `mw package deliver` refuses until the human types `/masterwork:approve-delivery <slug>`.
- If Claude invokes `deliver-package` itself, no prompt is submitted, so nothing is recorded and `approve-delivery` is required, exactly as now.
- The guard's tripwire (R35) also covers `deliver-package`: an agent may not schedule, send or run it as a prompt.
- Adoptions and internal bug fixes are unchanged.

So: one typed command delivers a package with nothing to distill; a package with records or document changes still takes `approve-delivery`.

### The package name is optional

The human should not need to remember a package's name or which branch it is on.

- `/masterwork:approve-package`, `/masterwork:approve-delivery` and `/masterwork:deliver-package` accept no name. The hook then uses the package on the current branch, and its message names the package it recorded for.
- A name may still be typed. If it does not match the current branch, the hook records nothing and says which command to run, as today.
- With no name and no package branch checked out, the hook records nothing and says so in plain words, with the command that gets the human to a package.
- `/masterwork:abandon-package` keeps the name required. It destroys work, and typing the name is the confirmation.
- `/masterwork:resolve-escalation` already reads the package from the branch.
- Wherever Masterwork tells the human what to type, it shows the command without a name.

### What the human sees

The rules above are for the builder. The human sees only plain prompts, each ending with the one thing to do next.

The offer, after screening:

> This looks like a small change. Nothing risky turned up, and it doesn't alter your project documents. I can write a short spec for you to approve, or bring in the full team. Which would you like?

At delivery, with nothing to distill:

> Delivered. Next, push the branch and open a pull request.

At delivery, with something written:

> I wrote one decision record, shown above. To approve it, type `/masterwork:approve-delivery`.

The words "light path", "screening clear", "canonical", "gate" and "hash" do not appear in what the human is asked.

### Text and documents

- `BRIEF.md`, Priorities: add the principle that the architecture may be sophisticated but using the plugin must feel light, and that the human is always told the next step.

- `roles/workshop-facilitator.md`: the light path, and the delivery flow above. Rebuild the generated files.
- `plugin/skills/new-feature`, `deliver-package`, `help`, `onboarding`: match the new flow.
- `BRIEF.md`: New Feature, Branches and Merging, Commands, Human Approval.
- `plugin/README.md` disclosures and `CHANGELOG.md`: the hook now also records a typed `deliver-package`.

### Tests

- Hook: records for a typed `deliver-package` when every condition holds; records nothing for each failing condition.
- Hook: with no name, each of the three commands records for the package on the current branch; records nothing off a package branch; `abandon-package` with no name records nothing.
- Delivery: succeeds on that record; refuses once a draft appears after it; `merge-locally` merges on that record.
- Guard: the tripwire denies the three routes for `deliver-package`.
- Text: the Facilitator guide and the skills pin the light-path conditions and the upgrade rule.

## Known limits

- Whether a change qualifies as light rests on the Facilitator's instructions. The code backstops are that screening must be recorded, and that anything written into `canon/` or `adrs/` forces `approve-delivery`. Nothing in code forces the Roles to take part.
- The human types `deliver-package` before confirming that the build matches the spec. The typed command is taken as the instruction to deliver.

## Left to the builder

- How the hook detects that the two folders are empty.
- The wording of the hook's message, and of the refusal when drafts appear after the record.
- Where the light-path text sits in the Facilitator guide.
