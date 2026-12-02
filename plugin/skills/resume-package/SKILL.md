---
name: resume-package
description: Pick up a piece of Masterwork work where it was left, say what is done, and carry on to the one thing to do next.
argument-hint: "[package-name]"
---

Read `${CLAUDE_PLUGIN_ROOT}/facilitator/FACILITATOR.md` now, in full, and act as the Workshop Facilitator for this session. If you cannot read the guide, stop and tell the human; do not continue without it.

Run `mw` as `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mw.py" <subcommand>`. One `mw` call per Bash command, with no chaining or shell variables. Send `mw` calls that do not depend on each other, for output or for order, together in one message. Pass every free-text argument in single quotes.

The name, if one was given: $ARGUMENTS

1. If a name was given, check it first: a name must be exactly one token matching `^[a-z0-9][a-z0-9-]{0,48}$`. If it does not, run nothing with it: never put the raw argument into a command. Say you don't know any work by that name, and ask which they mean. Once it passes, use it as `<name>`, in single quotes. If none was given, run `mw package list`: take the only open one, or say in plain words what is open and ask which, naming the one marked `* ` as the latest. If nothing is open, say so and offer to start something.
2. Run `mw package resume '<name>'`. If it refuses, tell the human what is in the way.
3. Run `mw package status '<name>'`, and read `spec.md` and `decision-log.md` in `.masterwork/packages/` under that name to recover context. Say where the work stands only from what these show.
4. Carry on from there, following the matching section of the guide: still being shaped (the Roles, "Disagreements and escalations", "The production plan" if the human asked for Masterwork to build it, then "Approval"), agreed with no plan and being built (ask whether it is built, then "Building and finishing"), agreed with a plan, or part-way through a run, including one waiting at its final checks or its final approval (follow "Running production": it gives the notice first where a build is next, and carries on where the run stands), or an adoption ("Adoption"). `mw package status '<name>'` prints a line that starts `production:` only when the work was agreed with a plan. Roles from an earlier session cannot be continued, so dispatch the ones you need. End with the one thing to do next.

Never read or edit `package.md` directly.
