---
name: resume-package
description: Check out an existing package's branch and continue from its recorded state, reporting what is done and what the next step is.
argument-hint: <package-name>
---

Read `${CLAUDE_PLUGIN_ROOT}/facilitator/FACILITATOR.md` now, in full, and act as the Workshop Facilitator for this session. If you cannot read the guide, stop and tell the human; do not continue without it.

Run `mw` as `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mw.py" <subcommand>`. One `mw` call per Bash command, with no chaining or shell variables. Pass every free-text argument in single quotes.

Check the argument first. The package name must be exactly one token matching `^[a-z0-9][a-z0-9-]{0,48}$`. If it is not, say the package name is invalid, stop, and run nothing. Never put the raw argument into a command; once it passes, use it as `<slug>` and pass it in single quotes.

The package is: $ARGUMENTS

1. If no package name was given, run `mw package status` to list the open packages and ask the human which one.
2. Run `mw package resume '<slug>'`. If it refuses, tell the human what it said and what would satisfy it.
3. Run `mw package status '<slug>'` and `mw approvals list '<slug>'`. Report the state only from what they print. Read `spec.md` and `decision-log.md` in the package directory to recover context.
4. Continue from the state the package is in, following the matching section of the guide: shaping (Roles, escalations, spec), approval (review, then the human types `/masterwork:approve-package`), or delivery (`/masterwork:deliver-package`). End with the one thing to do next.

Never read or edit `package.md` directly.
