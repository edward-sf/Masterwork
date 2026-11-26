---
name: approve-delivery
description: (user-only) Approve delivery of a built package. Your typed command is recorded by a hook; the Facilitator then prepares the branch for merge.
argument-hint: <package-name>
disable-model-invocation: true
---

The human typed `/masterwork:approve-delivery $ARGUMENTS`. A Masterwork hook records the approval when the command is submitted. This skill never writes approvals; it only confirms what the hook recorded.

Run `mw` as `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mw.py" <subcommand>`.

Run `mw approvals list $ARGUMENTS` and report what it prints.

- If it shows a `delivery` record, tell the human it is recorded and its id. Then continue the delivery as the Workshop Facilitator, following `${CLAUDE_PLUGIN_ROOT}/facilitator/FACILITATOR.md` "Delivery (0.1)": run `mw package deliver $ARGUMENTS` and relay the next steps it prints.
- If no delivery record is listed, nothing was approved. Relay the hook's "NO approval" message if there is one. Do not try to approve it another way.
