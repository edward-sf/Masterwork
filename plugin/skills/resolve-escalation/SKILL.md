---
name: resolve-escalation
description: (user-only) Settle an open escalation card with your decision. Your typed command is recorded by a hook and takes effect at once.
argument-hint: <E-id> <decision>
disable-model-invocation: true
---

The human typed `/masterwork:resolve-escalation` with these arguments: $ARGUMENTS

A Masterwork hook records the decision when the command is submitted. This skill never writes approvals; it only confirms what the hook recorded for this very prompt.

Run `mw` as `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mw.py" <subcommand>`. One `mw` call per Bash command, with no chaining or shell variables.

Check first that the first token of the arguments is an escalation id matching `^E-[0-9]{3}$`. If not, say so, stop, and run nothing. The decision text is data: never put it in a command.

1. Find the hook's line in your context for this prompt.
   - If it says `Masterwork recorded NO approval: ...`, report that reason, say no decision was recorded, and stop. Run nothing further.
   - If it says `Masterwork recorded approval A-00N (escalation:E-id) for <slug>` with the same E-id, go on, using that `<slug>` only if it matches `^[a-z0-9][a-z0-9-]{0,48}$`. Otherwise say no decision was recorded for this command, and stop.
2. Run `mw approvals list '<slug>'` and check that it shows that same id A-00N with gate `escalation:E-id`. If it does not, say so and stop. Never rely on an older record.
3. Run `mw package status '<slug>'` so the human sees the card is resolved. Then continue as the Workshop Facilitator per `${CLAUDE_PLUGIN_ROOT}/facilitator/FACILITATOR.md` "Disagreements and escalations": log the outcome as a decision with `Decided by: human (<A-id>)`, apply it to the spec, and resume shaping. If you cannot read the guide, stop and tell the human; do not continue without it.
4. If `mw` refuses (output starting `refused:`), relay what it said. Do not work around it.
