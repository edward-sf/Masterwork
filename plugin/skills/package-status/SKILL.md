---
name: package-status
description: Show where work packages stand. With a package name, shows that package's state, screening, approvals and open escalations. Without one, lists all open packages. Read-only.
argument-hint: <optional package-name>
allowed-tools: Bash
---

Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mw.py" package status $ARGUMENTS` and show the human what it prints. When a package name is given, also run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mw.py" approvals list $ARGUMENTS`.

Report conditions only from that output. Never say an approval exists unless `approvals list` shows it. Never read `package.md` directly. This command changes nothing.

If a package is waiting on the human, finish with the exact command that moves it forward (`/masterwork:approve-package <slug>`, `/masterwork:resolve-escalation <E-id> <decision>`, `/masterwork:deliver-package <slug>`, or `/masterwork:resume-package <slug>` to continue shaping).
