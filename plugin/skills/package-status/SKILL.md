---
name: package-status
description: Show where Masterwork work stands and what to do next, for one piece of work or for everything in progress. Read-only.
argument-hint: "[package-name]"
---

The name, if one was given: $ARGUMENTS

Run `mw` as `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mw.py" <subcommand>`. One `mw` call per Bash command, with no chaining or shell variables. Send `mw` calls that do not depend on each other, for output or for order, together in one message.

- If a name was given, check it first: a name must be exactly one token matching `^[a-z0-9][a-z0-9-]{0,48}$`. If it does not, run nothing with it: never put the raw argument into a command. Say you don't know any work by that name, and ask which they mean. Once it passes, use it as `<name>`, in single quotes. Then run `mw package status '<name>'`.
- If none was given, run `mw package list`. It prints one line for each open piece of work and marks the latest with `* `. When a line is marked, also run `mw package status` for its detail.

Report only what these print, in plain words: what the work is, where it stands (still being shaped, spec agreed and waiting to be built, or a question waiting for an answer), and anything still unchecked. Never read `package.md` directly. This command changes nothing.

End with the one thing to do next, in plain words: answer the waiting question (ask it), tell me when it's built, or ask me to carry on with it. With nothing in progress, say so and offer to start something.
