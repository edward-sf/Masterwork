# Claude Code and plugin mechanisms for 1.0.0

Written on 2026-12-22, in part 1a of the 1.0.0 work. It answers the items the design lists under "To verify before building", in section 12 of `docs/superpowers/specs/2026-12-22-masterwork-v1-design.md`, with the design's numbers.

Installed when this was written: Claude Code 2.1.336 on the command line (`claude --version`) and 2.1.354 inside the desktop app, which wrote the transcripts read for item 3; Superpowers 7.1.0 in the desktop app and 7.0.2 on the command line; Ponytail 5.3.3; Impeccable 4.13.2.

Everything here was seen on one macOS machine, in a desktop app session. Nothing was checked on another system, in a cloud session or in a terminal session.

Each section says what was checked, the command and what it printed, the answer, and what is still not known. Where a section draws a conclusion for Masterwork, it says so; a conclusion is a reading, not a check.

## 1. Is a session pulled towards Superpowers' own execution?

Checked in part 1b's first run.

One observation from carrying out part 1a, which is not that check. No Masterwork build skill exists yet. The session that carried out the plan loaded `superpowers:executing-plans`, sent there by two things together: the plan header's "REQUIRED SUB-SKILL" line and Superpowers' session-start instruction. That skill reviews the whole branch once, at the end. The design reviews each unit. The session followed the plan's own "How it is carried out" paragraph and logged the difference as a ruling.

So the pull is real where nothing stands against it. Whether a Masterwork build skill stands against it is still to check.

## 2. The manifest and its dependencies

### The skeleton validates

| Command | Exit code | What it printed |
|---|---|---|
| `claude plugin validate .` | 0 | "Validation passed with warnings". One warning: the marketplace has no description. |
| `claude plugin validate ./plugin` | 0 | "Validation passed". One plugin-directory warning, `ICON_MISSING`. One piece of advice: the README has no line that installs the plugin from a marketplace. |

The version `1.0.0-dev` is accepted. The plugin reference says of the field: "A version string, not checked against semver."

### What the documentation says about a dependency

Read on 2026-12-22, through an agent that fetched the pages and reported back:

- `code.claude.com/docs/en/plugins-reference.md`
- `code.claude.com/docs/en/plugins/dependencies.md`
- `code.claude.com/docs/en/plugins/marketplace-reference.md`, the relevant parts
- `code.claude.com/docs/en/plugins/cli-reference.md`, the relevant parts
- `code.claude.com/docs/en/plugins/install.md`
- `code.claude.com/docs/en/plugins/troubleshooting.md`

| Question | Answer |
|---|---|
| What may an entry hold? | A name, `name@marketplace`, or an object with `name` and, optionally, `marketplace` and `version`. |
| Can a dependency be optional? | No way to say so is documented. |
| Can a version be pinned? | Yes. `version` holds a semantic-version range, such as `~2.1.0`, `^2.0`, `>=1.4` or `=2.1.0`. A range does not match a pre-release version unless the range opts in. For a dependency kept in git, the range is resolved against tags named `<plugin>--v<version>`. The tags are looked for in the plugin's own repository where the marketplace points to one, and in the marketplace's repository where it lists the plugin by a relative path. Where no such tag is in the range: for a plugin with its own repository, the install fails with `has no git tag satisfying`; for a plugin listed by a relative path, the install uses the marketplace's current copy, the range is checked when the plugin loads, and a copy outside it leaves the dependent plugin disabled. |
| What happens when a dependency updates? | With a range, it stays inside the range and newer versions outside it are skipped. Without one, it follows its marketplace. |
| Is a dependency installed with the plugin? | Yes, automatically, when the plugin is installed or updated and when plugins are reloaded. |
| What if a dependency is disabled? | Disabling it is refused while an enabled plugin depends on it. |
| What if a dependency is uninstalled? | Not documented. |
| What does a person see when a dependency is missing? | The plugin's error names it: `Dependency "<name>" is not installed`, or `is disabled`, or `Requires "<name>" <range>, installed <version>`. A dependency whose range is not met leaves the dependent plugin disabled. |
| What does `allowCrossMarketplaceDependenciesOn` do? | It is a list of marketplace names whose plugins may be installed as dependencies. It does not add a marketplace. |
| What if the dependency's marketplace was never added? | The documentation has the person add it and reload. It does not say Claude Code adds it. |
| What if the dependency is loaded from a claude.ai account? | Such a plugin is shown as `<name>@synced`. It meets a dependency that names a marketplace only when the plugin that depends on it is also loaded from claude.ai. Otherwise the person sees the `is not installed` message, with a line that names `<name>@synced`. The remedy given is to install the dependency from its marketplace, and that copy then loads instead. |
| What if the dependency is loaded for one session only? | A copy loaded with `--plugin-dir` meets the dependency, and is shown as `<name>@inline`. From Claude Code 2.1.242 it also meets an entry that names a marketplace. A version range is not checked against it. |
| Does a personal skill of the same name satisfy a dependency? | Not documented. A dependency is described only as a plugin that must be enabled. |
| Does `claude plugin validate` check dependency entries? | Not documented. |

### The three names

- **Superpowers** is listed in `claude-plugins-official`, in the copy of that marketplace on this machine.
- **Ponytail** is published in a marketplace named `ponytail`, as the plugin `ponytail`. Version 5.3.3 is installed from it here.
- **Impeccable** is published in a marketplace named `impeccable`, as the plugin `impeccable`. Its manifest on GitHub gave version 4.13.20 on this date.

Neither Ponytail nor Impeccable is listed in `claude-plugins-official`.

So the three entries of the manifest name real plugins in real marketplaces.

### How this machine differs from a clean install

- Impeccable is installed here as a personal skill, version 4.13.2, not as a plugin. No marketplace named `impeccable` is known to Claude Code here.
- Superpowers is here twice, and neither copy was installed from a marketplace. The desktop app loads 7.1.0 from a folder it manages. `claude plugin list` shows `superpowers@synced` at 7.0.2, under "Synced from claude.ai", and says sync is off in that shell.
- As documented, the `superpowers@synced` copy does not meet Masterwork's dependency in a command-line session, unless Masterwork is loaded from claude.ai as well. Superpowers would be reported as not installed. Installing it from `claude-plugins-official` is one remedy, and the copy that then loads may be another version. Loading a copy for the session with `--plugin-dir` is another. This was read, not tried.
- How the desktop app loads its 7.1.0 copy, and whether that copy meets the dependency, was not checked.

### What this means for Masterwork

These are readings.

- **Impeccable cannot be an optional dependency.** The manifest either names it, and everyone who installs Masterwork installs Impeccable, or leaves it out, and Masterwork looks for it when an interface task comes. The design's stops already include "a skill the step needs is missing". Which of the two is a question for the maintainer.
- **A person adds two marketplaces before installing Masterwork,** `ponytail` and `impeccable`, unless Claude Code turns out to add them. The install instructions have to say so.
- **No version range is set, and one on Superpowers would not work today.** Masterwork leans on the form of a Superpowers plan and on Superpowers' own tools (item 7), so a range would be worth having. But the official marketplace points to Superpowers' own repository, which tags its releases in the form `v7.1.0`, not in the form `superpowers--v7.1.0` that the documentation resolves a range against. As documented, a range on Superpowers would stop Masterwork from installing. The `ponytail` marketplace lists its plugin by a relative path, so a range on Ponytail would not stop the install: it would be checked when Masterwork loads. This was read, not tried.
- **The icon and the directory check disagree.** The validator asks for a square PNG in the plugin. `tools/check_compliance.py` refuses any file in `plugin/` that is not UTF-8 text, and a PNG is not. Part 8, the brand, has to settle that.

### Not verified

- No install was tried. Nobody has watched Claude Code resolve this manifest's three dependencies.
- Whether a pass from `claude plugin validate` says anything about the dependency entries.
- Whether Claude Code adds a missing marketplace by itself, asks, or fails.
- Whether a personal skill named `impeccable` and the plugin `impeccable` can be installed together, and which one a session then loads.
- The documentation was read by an agent. Its quotations were not compared with the pages by a person.

## 3. Where token counts are kept

### What was looked at

One desktop app session that had started two agents. Only field names were printed, never a value of a text field.

### Where the files are

| File | Path |
|---|---|
| The session's transcript | `~/.claude/projects/<project-folder>/<session-id>.jsonl` |
| One agent's transcript | `~/.claude/projects/<project-folder>/<session-id>/subagents/agent-<agent-id>.jsonl` |
| Facts about that agent | `~/.claude/projects/<project-folder>/<session-id>/subagents/agent-<agent-id>.meta.json` |

`<project-folder>` is named after the folder the session started in: that folder's path with each separator turned into a dash. A dot was seen turned into a dash as well, so `/.claude/` became `--claude-`.

The session looked at started in the repository's folder and then worked in a worktree. Its transcript stayed under the first folder, and no folder was made for the worktree. Each line's `cwd` says where the work was done.

### The fields

A transcript is one JSON object on each line. The lines whose `type` is `assistant` carry the counts.

| What | Field |
|---|---|
| The request's identifier | `requestId` |
| Its time | `timestamp` |
| Its model | `message.model` |
| Input tokens | `message.usage.input_tokens` |
| Tokens written to the cache | `message.usage.cache_creation_input_tokens` |
| Tokens read from the cache | `message.usage.cache_read_input_tokens` |
| Output tokens | `message.usage.output_tokens` |

An agent's lines carry the same fields, and `agentId` as well. The agent's `meta.json` holds `agentType`, `description`, `model` and `toolUseId`, among others.

Every `assistant` line also carries `sessionId`, `cwd`, `gitBranch` and `version`. Some lines also carry `attributionSkill` and `attributionPlugin`: 126 of the session's 291 lines when this was last looked at. The values of those two fields were not read.

### One request is written on several lines

| Transcript | `assistant` lines | Different `requestId` values |
|---|---|---|
| The session | 239 | 90 |
| The first agent | 9 | 4 |
| The second agent | 14 | 5 |

In all 99 requests, every line of a request carried the same four counts. A script that adds up every line counts a request two or three times. It must count each `requestId` once.

One agent ran on a different model from the session. A cost in money needs `message.model` for each request.

### What this means for Masterwork

A reading: `timestamp` and the agent's `toolUseId` are two ways to tie a request to a unit. The cost script's plan chooses between them.

`gitBranch` is not a third. In the session looked at, the worktree's branch changed three times: to the release branch, then to each unit's branch. The field never followed. Every line written afterwards still carried the branch the worktree was on before. Over the whole session the field held two values: the branch of the folder the session started in, and the worktree's first branch.

### Not known

- This is not a documented format. It was read from files written by Claude Code 2.1.354 and may change.
- Whether a session that continues from an earlier one keeps the earlier requests in the same file. The transcript holds lines of type `derived-from`, which were not followed.
- What the `attributionSkill` and `attributionPlugin` fields hold, and whether they could tie a request to a Masterwork skill.
- The transcripts of a terminal session, a cloud session and a workflow's agents were not looked at.
- The `subagents` folder also held one folder and a `prefix.json` file for each agent. They were not opened.

## 4. Can a builder agent that has returned be sent a further message?

Checked in part 1b's first run, with a builder agent.

An early look, in this desktop app session: an agent of the documentation-lookup type returned its report, and was then sent a second message with the session's `SendMessage` tool, addressed by the identifier its start returned. The tool answered that it was resuming the agent. The agent's reply began, as asked, with the number of pages its first report had listed, which was right, and it had been told not to re-read anything to find it.

So a returned agent took a further message with its earlier context, once, for one agent type. Not checked: a builder agent that has edited files; an agent returned long before; a terminal session; a cloud session.

## 5. Does `gh` report a valid sign-in?

| Command | State | Exit code |
|---|---|---|
| `gh auth status` | Signed in | 0 |

`gh` was version 2.103.3.

Not checked: the exit code when signed out; a sign-in whose token has expired or lacks a scope Masterwork needs; a cloud session, which is what the design's item asks about. The design's question is still open.

## 6. What Impeccable needs before an interface task can start

### What was read

The installed skill, version 4.13.2: its main file, and the parts of four of the 45 files in its reference folder that concern setup and asking the person (`init.md`, `new-work.md`, `new-work-world.md`, `shape.md`). Impeccable was not run. The plugin form, 4.13.20, was not read.

### What it needs

- **Its own launcher, once in a session.** The skill's first step runs `impeccable context` from its `scripts` folder. The launcher runs a binary that ships beside it or is downloaded on first use.
- **Two files in the project: `PRODUCT.md` and `DESIGN.md`.** The launcher loads them, with a brief for the surface being worked on. A new `PRODUCT.md` is written at the project's root. An existing one is used at the path the launcher resolves, which a child app may share with the root.

### What it does when they are missing

- **The launcher fails or is refused:** the skill says so once and reads `PRODUCT.md` and `DESIGN.md` directly. It does not stop.
- **No `PRODUCT.md`, for a new surface or a new look:** the work goes through Impeccable's `init` first, which asks the person and writes the file.
- **No `PRODUCT.md`, for a narrow change to existing code:** the work goes ahead, and `init` is offered afterwards.
- **No `DESIGN.md`:** that alone does not make the project a new one. Impeccable's new-work step decides whether to keep, extend or replace the look that is there.

### Where it asks the person

- `init` asks and waits: at most three questions in a round, and one real answer or approval before it writes a new `PRODUCT.md`.
- New work asks two or three questions before any implementation. A precise request needs only a short confirmation.
- A new or replacement look is chosen by the person from options Impeccable presents.
- `shape` ends by presenting a brief for the person to confirm, and writes no code.
- Called with no argument, it shows a menu and runs nothing.
- It asks before replacing factual copy or adding a claim.

### What this means for Masterwork

Readings.

- An interface unit should not run unattended, and Impeccable will not prevent it. Where nobody can answer, `init` tries its first round of questions once and then works from the request, labelling each fact it inferred. `shape` marks its assumptions, returns its brief and stops. So an unattended run goes ahead on guesses. The stop for the owner has to be Masterwork's own. The design already builds an interface task in the session so the owner can steer it.
- The first interface unit in a project without `PRODUCT.md` begins with Impeccable's questions. Shaping should say so, as the design already has it say where no visual direction is agreed.
- Impeccable keeps files of its own in the project: `PRODUCT.md`, `DESIGN.md` and a `.impeccable/` folder, which holds a config file, the surface briefs and other files it tells the person to commit. Masterwork does not require them, and adoption should not report their absence as a gap. An interface unit's diff will hold them, and its reviewer needs to know they are Impeccable's.
- Impeccable's launcher may download a binary. Masterwork's own code makes no network call; a dependency's does.

### Not known

- Where `DESIGN.md` must be, and how the launcher finds the project's root. The launcher was not run.
- `init.md` has a line for when the launcher reports that the person is not signed in to an account. What that account is, and whether it is needed, was not looked into.
- Impeccable has a hook that checks interface files after an edit. Whether it is on by default was not looked into.
- The other 41 reference files, and the one folder beside them.

## 7. Can a Superpowers plan carry Masterwork's marks?

### The mark

One line directly under a task's heading. Its value is `small`, `large` or `interface`.

```markdown
### Task 2: Read the receipt

**Masterwork:** large
```

### What was checked

A scratch plan of three tasks, one with each mark and with the header the plan-writing skill requires, was given to Superpowers' own `task-brief` tool, from the 7.1.0 copy. The review of this note ran the 7.0.2 copy's tool on a marked plan as well, with the same result.

| Command | Exit code | Result |
|---|---|---|
| `task-brief <plan> 1 <outfile>` | 0 | The brief holds task 1 with `**Masterwork:** small`. |
| `task-brief <plan> 2 <outfile>` | 0 | The brief holds task 2 with `**Masterwork:** large`, and no other task. |
| `task-brief <plan> 3 <outfile>` | 0 | The brief holds task 3 with `**Masterwork:** interface`. |
| `task-brief <plan> 2`, outside a git repository | 2 | Refused: the tool must run inside a git working tree that has a commit. |

Each brief held exactly one mark line and exactly one task heading. The tool wrote nothing to its error output for any of the three.

Part 1a's own plan, which has no marks, went through the same tool and through Superpowers' `task-start` and `task-done` tools without trouble.

So the form above works, and the other form the plan allowed for was not needed.

### Not checked

- Whether Superpowers' plan-writing skill writes the mark when asked, or whether its self-review removes it.
- Whether a model that reads a marked brief is confused by the line.
- Superpowers' `review-package` tool on a marked plan. It was not run.
