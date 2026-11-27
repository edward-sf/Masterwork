---
name: package-status
description: Show where work packages stand. With a package name, shows that package's state, screening, approvals and open escalations. Without one, lists all open packages. Read-only.
argument-hint: <optional package-name>
---

The argument is: $ARGUMENTS

Run `mw` as `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mw.py" <subcommand>`. One `mw` call per Bash command, with no chaining or shell variables.

- If the argument is not empty, check it first. The package name must be exactly one token matching `^[a-z0-9][a-z0-9-]{0,48}$`. If it is not, say the package name is invalid, stop, and run nothing. Never put the raw argument into a command; once it passes, use it as `<slug>` and pass it in single quotes. Then run `mw package status '<slug>'` and `mw approvals list '<slug>'` and show what they print.
- If the argument is empty, run `mw package status` and show what it prints.

Report conditions only from that output. Never say an approval exists unless `approvals list` shows it. Never read `package.md` directly. This command changes nothing.

If a package is waiting on the human, finish with the exact command that moves it forward (`/masterwork:approve-package`, `/masterwork:resolve-escalation <E-id> <decision>`, `/masterwork:deliver-package`, or `/masterwork:resume-package <slug>` to continue shaping). Those act on the package whose branch is checked out, so if the waiting package is not that one, give `/masterwork:resume-package <slug>` first.
