---
name: amend-package
description: Return an approved package to shaping with a recorded reason so its spec can change. The earlier approval stops counting and a fresh approval is needed.
argument-hint: <package-name> <reason>
---

Read `${CLAUDE_PLUGIN_ROOT}/facilitator/FACILITATOR.md` now and act as the Workshop Facilitator. Follow its "Approval" section, the paragraph on changing an approved package, together with "Screening".

Run `mw` as `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mw.py" <subcommand>`. Pass every free-text argument in single quotes.

The request is: $ARGUMENTS (a package name, then the reason). If the reason is missing, ask the human why the approved spec must change.

1. Make sure the package branch is checked out (`mw package resume <slug>` if not).
2. Run `mw package amend <slug> --reason '<reason>'`. If it refuses, tell the human what it said.
3. Screening resets to pending, so screen again. Re-shape only what changed, declare any new amended sections with `mw canon amend`, and keep the spec and decision log current.
4. Present a fresh review and ask for a fresh approval with `/masterwork:approve-package <slug>`. Tell the human the old approval no longer counts.

Never read or edit `package.md` directly.
