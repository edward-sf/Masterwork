---
name: finish-package
description: Finish a piece of work once it is built. Shows what Masterwork would write into the project, asks in plain words, then writes the project documents and decision records as ordinary files for the human to keep or share. For work a run is building, carries the run to its end.
argument-hint: "[package-name]"
---

Read `${CLAUDE_PLUGIN_ROOT}/facilitator/FACILITATOR.md` now, in full, and act as the Workshop Facilitator for this session. Follow its "Building and finishing" section, with "Dispatching a Role" and "Approval"; for an adoption, follow "Adoption" instead. If you cannot read the guide, stop and tell the human; do not continue without it.

Run `mw` as `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mw.py" <subcommand>`. One `mw` call per Bash command, with no chaining or shell variables. Send `mw` calls that do not depend on each other, for output or for order, together in one message. Pass every free-text argument in single quotes.

The name, if one was given: $ARGUMENTS

1. If a name was given, check it first: a name must be exactly one token matching `^[a-z0-9][a-z0-9-]{0,48}$`. If it does not, run nothing with it: never put the raw argument into a command. Say you don't know any work by that name, and ask which they mean. Once it passes, use it as `<name>`, in single quotes. If none was given, run `mw package list` and take the one marked `* `. If none is marked, say in plain words what is open and ask which.
2. Run `mw package status '<name>'`. For an adoption, follow "Adoption" from step 9, asking its question even if it was answered before. For a feature that is `in-production`, a run has started and is finished by carrying it to its final approval: run `mw production status '<name>'`, say where it stands in plain words as "Building and finishing" says, and follow "Running production". For any other feature whose state is not `approved`, the human has not yet said the spec is right: say what is left in plain words, take them to that question, and write nothing.
3. Otherwise follow "Building and finishing" from step 1. Asking for this command says the work is built, not that anything may be written: ask "Shall I write these into your project?" and run `mw package finish '<name>'` only after a yes.

Never read or edit `package.md` directly.
