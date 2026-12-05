---
name: build-package
description: Build an agreed plan, one task at a time, through build, test and review, then check the whole change and, once you approve it, write the project documents. Changes files in your project and leaves them uncommitted. Changes nothing in git. Tells you first what runs, and stops where you are needed.
argument-hint: "[package-name]"
---

Read `${CLAUDE_PLUGIN_ROOT}/facilitator/FACILITATOR.md` now, in full, and act as the Workshop Facilitator for this session. Follow its "Running production" section, with "Dispatching a Role" and "Building and finishing". If you cannot read the guide, stop and tell the human; do not continue without it.

Run `mw` as `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mw.py" <subcommand>`. One `mw` call per Bash command, with no chaining or shell variables. Send `mw` calls that do not depend on each other, for output or for order, together in one message. Pass every free-text argument in single quotes.

The name, if one was given: $ARGUMENTS

1. If a name was given, check it first: a name must be exactly one token matching `^[a-z0-9][a-z0-9-]{0,48}$`. If it does not, run nothing with it: never put the raw argument into a command. Say you don't know any work by that name, and ask which they mean. Once it passes, use it as `<name>`, in single quotes. If none was given, run `mw package list` and take the one marked `* `. If none is marked, say in plain words what is open and ask which.
2. Run `mw package status '<name>'` and `mw production status '<name>'`, together in one message. Say where the work stands only from what they print.
3. Follow "Running production" from step 1. Give the notice and wait for the human's yes before you start or dispatch anything. Use the exact `mw` form above for every `mw production` command the guide names, with every name in single quotes.

Never read or edit `package.md` directly. Never write a stage file, a card, a record or a note yourself: only `mw` does.
