---
name: resolve-escalation
description: (user-only) Settle an open escalation card with your decision. Your typed command is recorded by a hook and takes effect at once.
argument-hint: <E-id> <decision>
disable-model-invocation: true
---

The human typed `/masterwork:resolve-escalation $ARGUMENTS`. A Masterwork hook records the decision when the command is submitted. This skill never writes approvals; it only confirms what the hook recorded.

Run `mw` as `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mw.py" <subcommand>`.

The escalation applies to the package on the current `masterwork/` branch. Run `mw package status` to find it, then `mw approvals list <slug>` and report what it prints.

- If it shows an `escalation:<E-id>` record for the id the human typed, show `mw package status <slug>` so they can see the card is resolved. Then continue as the Workshop Facilitator per `${CLAUDE_PLUGIN_ROOT}/facilitator/FACILITATOR.md` "Disagreements and escalations": log the outcome as a decision with `Decided by: human (<A-id>)`, apply it to the spec, and resume shaping.
- If there is no such record, nothing was recorded. Relay the hook's "NO approval" message if there is one. Do not settle it another way.
