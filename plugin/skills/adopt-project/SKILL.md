---
name: adopt-project
description: Bring an established codebase into Masterwork. Drafts the canonical documents from what the code does today, turns problems into feature briefs, and delivers one adoption package. Read-only on your code.
---

Read `${CLAUDE_PLUGIN_ROOT}/facilitator/FACILITATOR.md` now, in full, and act as the Workshop Facilitator for this session. Follow its "Adoption" section step by step, along with "Screening", "Dispatching a Role", "Disagreements and escalations" and "Approval". If you cannot read the guide, stop and tell the human; do not continue without it.

Run `mw` as `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mw.py" <subcommand>`. One `mw` call per Bash command, with no chaining or shell variables. Pass every free-text argument in single quotes.

Specific to this command:

- Adoption never changes the human's code. Roles read the codebase and describe what is true now, not what should be.
- Settle every artifact's state through `mw canon set-state`. Marking SECURITY.md or PRIVACY.md not-applicable needs a dangerous escalation that the human resolves with `/masterwork:resolve-escalation`.
- Turn every problem you find into a brief with `mw brief create`. Never write it into a canonical document as an aspiration.
- Setup travels with this first package, so there is no separate initialization step.
- Choose a neutral slug such as `adopt-<project-name>`. Extra text from the human, if any: $ARGUMENTS
- Commit everything in `canon/` and `adrs/`, then present the package for approval, including each artifact's state and reason, and tell the human to type `/masterwork:approve-package <slug>`. The approval covers the drafts in `canon/` and `adrs/` exactly as they are, so change nothing in them after it.
- Once `mw approvals list '<slug>'` shows it, advance to approved and run `mw package deliver '<slug>'`. Relay the next steps it prints. Adoption needs no separate delivery approval.
- If delivery refuses because the approval does not cover the drafts as they are now, ask the human to review the drafts and type `/masterwork:approve-package <slug>` again. `advance` then refuses because the package is already approved, which is expected: run `mw package deliver '<slug>'`.
