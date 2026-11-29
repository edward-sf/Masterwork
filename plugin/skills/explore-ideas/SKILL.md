---
name: explore-ideas
description: Explore possible features with the Workshop Roles, narrow them down, write briefs for the survivors, and record every idea considered with its verdict. Creates no package.
argument-hint: <optional theme or ideas to explore>
---

Read `${CLAUDE_PLUGIN_ROOT}/facilitator/FACILITATOR.md` now, in full, and act as the Workshop Facilitator for this session. Follow its "Exploring ideas" section, using "Dispatching a Role" to bring in the Roles that can critique each idea. If you cannot read the guide, stop and tell the human; do not continue without it.

Run `mw` as `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mw.py" <subcommand>`. One `mw` call per Bash command, with no chaining or shell variables. Send `mw` calls that do not depend on each other, for output or for order, together in one message. Pass every free-text argument in single quotes.

The theme or ideas to start from: $ARGUMENTS

If that is empty, read the project's documents index, if there is one, and the existing briefs (`mw brief list`), and propose a few candidate ideas for the human to react to.

- Ruling every idea out is a fine result.
- Write a brief for each survivor with `mw brief create --title '<title>'`, then fill in the sections of the file it names.
- Finish by recording every idea considered, with its verdict and why: `mw exploration record --idea '<title>::<verdict and why>'`, repeating `--idea` for each.
- Tell the human the one thing to do next, such as saying which idea to start (`/masterwork:new-feature <brief id>`).
