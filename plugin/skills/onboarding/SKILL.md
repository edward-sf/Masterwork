---
name: onboarding
description: A short tour of Masterwork covering its philosophy, how it works, and the main commands. Marks you as toured, then offers adoption for an established codebase or a first Workshop session.
---

Give the human a short, plain tour. Keep it to a few paragraphs, and wait for questions rather than lecturing.

1. **Philosophy.** Masterwork is an Agentic Workshop. Expert Roles (product, architecture, security, privacy, experience, design, accessibility) shape work with you before anything is built, and a Facilitator runs the session. Approvals are enforced in code: only commands you type yourself can approve a package, settle a serious disagreement, approve delivery, or abandon work.
2. **Architecture.** Work happens in packages, each on its own branch named `masterwork/<package-name>`. Masterwork never commits to your default branch, unless you opt in to `delivery: merge-locally` (see Delivery below), which squash-merges a delivered package into its base branch and commits there. Otherwise everything it does lands on the package branch, and you merge it through your team's normal process. Canonical documents (product, architecture, security, privacy, experience, design, accessibility) are kept current as packages land.
3. **No separate setup.** There is no init command. Masterwork's files are created by your first package and travel with it, so they reach your default branch only when you merge that package.
4. **Delivery.** By default a delivered package is pushed and merged through a pull request. For a solo repository with no remote, you can opt in to `delivery: merge-locally` in `masterwork/config.yaml`.
5. **Commands.** Show the list from `/masterwork:help`. The ones to know first: `/masterwork:new-feature`, `/masterwork:adopt-project`, `/masterwork:explore-ideas`, `/masterwork:package-status`, and the four commands only you can type: `/masterwork:approve-package`, `/masterwork:resolve-escalation`, `/masterwork:approve-delivery`, `/masterwork:abandon-package`.

Then record that the tour was given by running `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mw.py" onboarding mark-toured`. This is the only thing it writes, and it stays in the user's own `~/.masterwork/` directory, outside any repository. Do not write files in the home directory any other way. One `mw` call per Bash command, with no chaining or shell variables.

Finish by offering the next step. If this looks like an established codebase (many tracked files, existing documentation), recommend `/masterwork:adopt-project`. Otherwise, or if they prefer, offer a first session: `/masterwork:new-feature <what you want to build>` or `/masterwork:explore-ideas`.
