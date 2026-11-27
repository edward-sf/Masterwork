---
name: approve-delivery
description: (user-only) Approve delivery of a built package. Your typed command is recorded by a hook; the Facilitator then prepares the branch for merge.
argument-hint: "[package-name]"
disable-model-invocation: true
---

The human typed `/masterwork:approve-delivery`. The package name is optional; what followed the command, if anything: $ARGUMENTS

A Masterwork hook records the decision when the command is submitted. This skill never writes approvals; it only confirms what the hook recorded for this very prompt.

Run `mw` as `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mw.py" <subcommand>`. One `mw` call per Bash command, with no chaining or shell variables.

1. Find the hook's line in your context for this prompt.
   - If it says `Masterwork recorded NO approval: ...`, report that reason, say no approval was recorded, and stop. Run nothing further.
   - If it says `Masterwork recorded approval A-00N (delivery) for <slug>.`, go on. Take `<slug>` from that line, never from what was typed: use it only if it matches `^[a-z0-9][a-z0-9-]{0,48}$`, and pass it in single quotes.
   - If there is no such line, it names a different gate or a package other than the one the human typed, or the name does not match that pattern, say no approval was recorded for this command, stop, and run nothing.
2. Run `mw approvals list '<slug>'` and check that it shows that same id A-00N with gate delivery. If it does not, say so and stop. Never rely on an older record.
3. Continue per `${CLAUDE_PLUGIN_ROOT}/facilitator/FACILITATOR.md` "Delivery (0.1)": run `mw package deliver '<slug>'` and relay the next steps it prints. The approval covers the drafts in `canon/` and `adrs/` exactly as they are, so do not redraft or change them now. If you cannot read the guide, stop and tell the human; do not continue without it.
4. If `mw` refuses (output starting `refused:`), relay what it said and what would satisfy it. Do not work around it.

Never merge into the base branch yourself.
