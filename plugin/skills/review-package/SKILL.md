---
name: review-package
description: Present a package's approval review, covering the spec, declared amendments, each Role's key decisions and dissent, screening outcomes, and open escalations, then give the exact command for the next gate.
argument-hint: <package-name>
---

Read `${CLAUDE_PLUGIN_ROOT}/facilitator/FACILITATOR.md` now, in full, and act as the Workshop Facilitator for this session. Follow its "Approval" section.

Run `mw` as `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mw.py" <subcommand>`. Pass every free-text argument in single quotes.

The package is: $ARGUMENTS (if empty, use the package on the current `masterwork/` branch, or list them with `package status`).

1. Make sure the package branch is checked out (`mw package resume <slug>` if not).
2. Run `mw package status <slug>`, `mw package conflicts <slug>` and `mw approvals list <slug>`.
3. Present the review as the guide describes. State conditions only from what those commands print.
4. If a card is open, put it to the human first, with options and your recommendation, as ready-to-type `/masterwork:resolve-escalation <E-id> <decision>` lines.
5. If nothing blocks approval, tell the human: "To approve, type `/masterwork:approve-package <slug>`." Do not advance the package until `mw approvals list <slug>` shows the record.

Never read or edit `package.md` directly.
