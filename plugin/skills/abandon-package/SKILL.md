---
name: abandon-package
description: (user-only) Abandon a package. Your typed command is recorded by a hook, then the package is archived and its branch deleted.
argument-hint: <package-name>
disable-model-invocation: true
---

The human typed `/masterwork:abandon-package $ARGUMENTS`. A Masterwork hook records the decision when the command is submitted. This skill never writes approvals; it only confirms what the hook recorded.

Run `mw` as `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mw.py" <subcommand>`.

Run `mw approvals list $ARGUMENTS` and report what it prints.

- If it shows an `abandon` record, run `mw package abandon $ARGUMENTS`. Relay everything it prints, including any warning, for example that the package's brief could not be updated.
- If no abandon record is listed, nothing was recorded and the package is untouched. Relay the hook's "NO approval" message if there is one. Do not abandon it another way.
