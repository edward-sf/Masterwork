---
name: help
description: List every Masterwork command with a one-line description. Read-only.
---

Show the human this list, exactly as written.

- `/masterwork:onboarding` - what Masterwork is and how to start.
- `/masterwork:help` - this list.
- `/masterwork:review <role> [what]` - one expert review: product, architecture, security, privacy, experience, design or accessibility. With nothing named, it reviews your uncommitted changes. One pass, one report, nothing written.
- `/masterwork:new-feature <description, document path, or brief id>` - shape a feature before you build it.
- `/masterwork:adopt-project` - write the project documents for code you already have, without changing it.
- `/masterwork:explore-ideas [theme]` - think through possible features and keep the good ones.
- `/masterwork:package-status [package-name]` - see where your work stands.
- `/masterwork:resume-package [package-name]` - pick up where you left off.
- `/masterwork:build-package [package-name]` - have Masterwork build an agreed plan, task by task, check the whole change, and, once you approve, write what is worth keeping into your project. It tells you first what it will run, changes files in your project and leaves them uncommitted.
- `/masterwork:finish-package [package-name]` - once you have built it yourself, write what is worth keeping into your project.

You can also say what you want in plain words, such as "ask security to review this" or "the spec is right". Masterwork always says what to do next.

Masterwork never changes git. It writes `.masterwork/` while you work, and your project documents in `masterwork/` when you finish.

New here? Start with `/masterwork:onboarding`.
