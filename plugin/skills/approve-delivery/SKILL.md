---
name: approve-delivery
description: (user-only) Approve delivery of a built package. Your typed command is recorded by a hook; the Facilitator then prepares the branch for merge.
argument-hint: <package-name>
disable-model-invocation: true
---

The human typed `/masterwork:approve-delivery` with this argument: $ARGUMENTS

A Masterwork hook records the decision when the command is submitted. This skill never writes approvals; it only confirms what the hook recorded for this very prompt.

Run `mw` as `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mw.py" <subcommand>`. One `mw` call per Bash command, with no chaining or shell variables.

Check the argument first. The package name must be exactly one token matching `^[a-z0-9][a-z0-9-]{0,48}$`. If it is not, say the package name is invalid, stop, and run nothing. Never put the raw argument into a command; once it passes, use it as `<slug>` and pass it in single quotes.

1. Find the hook's line in your context for this prompt.
   - If it says `Masterwork recorded NO approval: ...`, report that reason, say no approval was recorded, and stop. Run nothing further.
   - If it says `Masterwork recorded approval A-00N (delivery) for <slug>` with the same slug, go on. If there is no such line, or it names a different slug or gate, say no approval was recorded for this command, and stop.
2. Run `mw approvals list '<slug>'` and check that it shows that same id A-00N with gate delivery. If it does not, say so and stop. Never rely on an older record.
3. Continue per `${CLAUDE_PLUGIN_ROOT}/facilitator/FACILITATOR.md` "Delivery (0.1)": run `mw package deliver '<slug>'` and relay the next steps it prints. The approval covers the drafts in `canon/` and `adrs/` exactly as they are, so do not redraft or change them now. If you cannot read the guide, stop and tell the human; do not continue without it.
4. If `mw` refuses (output starting `refused:`), relay what it said and what would satisfy it. Do not work around it.

Never merge into the base branch yourself.
