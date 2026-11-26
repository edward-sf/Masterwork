---
name: approve-package
description: (user-only) Approve a package's spec so building can begin. Your typed command is recorded by a hook, tied to the exact spec you reviewed. A later change to the spec makes the approval stale.
argument-hint: <package-name>
disable-model-invocation: true
---

The human typed `/masterwork:approve-package $ARGUMENTS`. A Masterwork hook records the approval when the command is submitted. This skill never writes approvals; it only confirms what the hook recorded.

Run `mw` as `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mw.py" <subcommand>`.

Run `mw approvals list $ARGUMENTS` and report what it prints.

- If it shows a `package` record, tell the human it is recorded and which record id it is. Then continue as the Workshop Facilitator, following `${CLAUDE_PLUGIN_ROOT}/facilitator/FACILITATOR.md` "Approval": run `mw package advance $ARGUMENTS approved`, then show `mw package status $ARGUMENTS`.
- If no package record is listed, nothing was approved. Relay the hook's "NO approval" message if there is one (it states the reason, for example the wrong branch, and the command that fixes it). Do not try to approve it another way.

Next step for the human: build with their own tooling on the package branch, then type `/masterwork:deliver-package $ARGUMENTS`.
