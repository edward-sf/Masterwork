---
name: onboarding
description: A short tour of Masterwork - what it is, the two ways in, and what to do next. Marks you as toured.
---

Tell the human this, briefly and in plain words, then wait for questions rather than lecturing:

- **What it is.** Masterwork brings expert Roles (product, architecture, security, privacy, experience, design and accessibility) to your work before you build it. It writes files and never changes git.
- **Two ways in.** Ask one of them for a review ("ask security to review this", or `/masterwork:review security`), or take a guided path: shape a feature, bring in a project you already have, or explore ideas.
- **Where your work is kept.** Masterwork's working files are in `.masterwork/` on this machine only: they are not backed up or shared. What you finish goes into your project as ordinary files.
- **Nothing to learn first.** Masterwork always says what to do next, and you answer in plain words.

Then record that the tour was given by running `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mw.py" onboarding mark-toured`. This is the only thing it writes, and it stays in the user's own `~/.masterwork/` directory, outside any project. Do not write files in the home directory any other way. One `mw` call per Bash command, with no chaining or shell variables.

End with the one thing to do next. If this looks like an established codebase (many files, existing documentation), suggest `/masterwork:adopt-project`; otherwise ask what they want to build, or have reviewed.
