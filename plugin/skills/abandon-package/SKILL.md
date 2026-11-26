---
name: abandon-package
description: (user-only) Abandon a package. Your typed command is recorded by a hook, then the package is archived and its branch deleted.
argument-hint: <package-name>
disable-model-invocation: true
---

The human typed `/masterwork:abandon-package` with this argument: $ARGUMENTS

A Masterwork hook records the decision when the command is submitted. This skill never writes approvals; it only confirms what the hook recorded for this very prompt.

Run `mw` as `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mw.py" <subcommand>`. One `mw` call per Bash command, with no chaining or shell variables.

Check the argument first. The package name must be exactly one token matching `^[a-z0-9][a-z0-9-]{0,48}$`. If it is not, say the package name is invalid, stop, and run nothing. Never put the raw argument into a command; once it passes, use it as `<slug>` and pass it in single quotes.

1. Find the hook's line in your context for this prompt.
   - If it says `Masterwork recorded NO approval: ...`, report that reason, say no decision was recorded, and stop. Run nothing further.
   - If it says `Masterwork recorded approval A-00N (abandon) for <slug>` with the same slug, go on. If there is no such line, or it names a different slug or gate, say no decision was recorded for this command, and stop.
2. Run `mw approvals list '<slug>'` and check that it shows that same id A-00N with gate abandon. If it does not, say so and stop. Never rely on an older record.
3. Run `mw package abandon '<slug>'` and relay everything it prints, including any warning.
4. If `mw` refuses (output starting `refused:`), relay what it said and what would satisfy it. Do not work around it.

If nothing was recorded, the package is untouched.
