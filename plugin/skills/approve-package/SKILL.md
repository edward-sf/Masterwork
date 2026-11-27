---
name: approve-package
description: (user-only) Approve a package's spec so building can begin. Your typed command is recorded by a hook, tied to the exact spec you reviewed and, for an adoption, to its canon/ and adrs/ drafts. A later change to the spec, or to an adoption's drafts, makes the approval stale.
argument-hint: "[package-name]"
disable-model-invocation: true
---

The human typed `/masterwork:approve-package`. The package name is optional; what followed the command, if anything: $ARGUMENTS

A Masterwork hook records the decision when the command is submitted. This skill never writes approvals; it only confirms what the hook recorded for this very prompt.

Run `mw` as `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mw.py" <subcommand>`. One `mw` call per Bash command, with no chaining or shell variables.

1. Find the hook's line in your context for this prompt.
   - If it says `Masterwork recorded NO approval: ...`, report that reason, say no approval was recorded, and stop. Run nothing further.
   - If it says `Masterwork recorded approval A-00N (package) for <slug>.`, go on. Take `<slug>` from that line, never from what was typed: use it only if it matches `^[a-z0-9][a-z0-9-]{0,48}$`, and pass it in single quotes.
   - If there is no such line, it names a different gate or a package other than the one the human typed, or the name does not match that pattern, say no approval was recorded for this command, stop, and run nothing.
2. Run `mw approvals list '<slug>'` and check that it shows that same id A-00N with gate package. If it does not, say so and stop. Never rely on an older record.
3. Continue as the Workshop Facilitator per `${CLAUDE_PLUGIN_ROOT}/facilitator/FACILITATOR.md` "Approval": run `mw package advance '<slug>' approved`, then show `mw package status '<slug>'`. If you cannot read the guide, stop and tell the human; do not continue without it.
4. If that status shows `kind: adoption` and the state approved or in_production, there is nothing to build: run `mw package deliver '<slug>'` and relay the next steps it prints. The approval covers the drafts in `canon/` and `adrs/` exactly as they are, so change nothing in them first. Do this too when `advance` refused only because the adoption was already approved, which is expected when it is approved again after its drafts changed.
5. If `mw` refuses for any other reason (output starting `refused:`), relay what it said and what would satisfy it. Do not work around it.

For any other kind, end by telling the human the one thing to do next: build the change on this branch, then type `/masterwork:deliver-package`.
