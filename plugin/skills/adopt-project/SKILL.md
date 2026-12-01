---
name: adopt-project
description: Bring an established codebase into Masterwork. Drafts the project documents from what the code does today, asks plain questions about what does not apply, keeps problems as briefs, and writes the documents into the project once the human says they are right. Never changes the code.
---

Read `${CLAUDE_PLUGIN_ROOT}/facilitator/FACILITATOR.md` now, in full, and act as the Workshop Facilitator for this session. Follow its "Adoption" section step by step, with "Screening", "Dispatching a Role", "Disagreements and escalations" and "Building and finishing". If you cannot read the guide, stop and tell the human; do not continue without it.

Run `mw` as `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mw.py" <subcommand>`. One `mw` call per Bash command, with no chaining or shell variables. Send `mw` calls that do not depend on each other, for output or for order, together in one message. Pass every free-text argument in single quotes.

Specific to this command:

- Adoption never changes the human's code. Roles read the codebase and describe what is true now, not what should be.
- Settle every document with `mw canon set-state`. Leaving out SECURITY.md or PRIVACY.md takes the human's answer to a plain question first, recorded as the guide says.
- Turn every problem you find into a brief with `mw brief create`. Never write it into a project document as an aspiration.
- There is no separate setup step: the first finish creates what it needs.
- Choose a neutral name such as `adopt-<project-name>`. Extra text from the human, if any: $ARGUMENTS
- Show what will be written, then ask "Are these documents right, and shall I write them into your project?" Only after a yes in this conversation, run `mw package advance '<name>' approved`, then `mw package finish '<name>'`, and tell the human which files it wrote.
