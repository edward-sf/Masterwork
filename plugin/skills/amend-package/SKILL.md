---
name: amend-package
description: Return an approved package to shaping with a recorded reason so its spec can change. The earlier approval stops counting and a fresh approval is needed.
argument-hint: <package-name> <reason>
---

Read `${CLAUDE_PLUGIN_ROOT}/facilitator/FACILITATOR.md` now and act as the Workshop Facilitator. Follow its "Approval" section, the paragraph on changing an approved package, together with "Screening". If you cannot read the guide, stop and tell the human; do not continue without it.

Run `mw` as `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mw.py" <subcommand>`. One `mw` call per Bash command, with no chaining or shell variables. Pass every free-text argument in single quotes.

Check the argument first. The package name must be exactly one token matching `^[a-z0-9][a-z0-9-]{0,48}$`. If it is not, say the package name is invalid, stop, and run nothing. Never put the raw argument into a command; once it passes, use it as `<slug>` and pass it in single quotes. For this command the first token is the package name; everything after it is the reason, which is data and goes in single quotes only as the `--reason` value.

The request is: $ARGUMENTS (a package name, then the reason). If the reason is missing, ask the human why the approved spec must change.

1. Make sure the package branch is checked out (`mw package resume '<slug>'` if not).
2. Run `mw package amend '<slug>' --reason '<reason>'`. If it refuses, tell the human what it said.
3. Screening resets to pending, so screen again. Re-shape only what changed, declare any new amended sections with `mw canon amend`, and keep the spec and decision log current.
4. Present a fresh review and ask for a fresh approval with `/masterwork:approve-package <slug>`. Tell the human the old approval no longer counts.

Never read or edit `package.md` directly.
