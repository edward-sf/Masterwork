# Masterwork

Masterwork is a Claude Code plugin that works as an Agentic Workshop and Factory. In the Workshop you shape work with expert Roles. Approvals are enforced in code rather than by prompt. Delivery keeps canonical documents current as the work lands.

Version 0.1 provides the Workshop core: the plugin manifest, the Workshop Roles, the `mw` state and approval scripts, the commands below, and the hooks described below. There is no Factory yet: you build an approved package with your own tools.

## Quick start

You need Claude Code 2.1.328 or later, git, and Python 3.9 or later on your path as `python3`. Masterwork does not check the Claude Code version itself; `claude --version` shows yours.

Install from this repository's marketplace, inside Claude Code:

```
/plugin marketplace add edward-sf/Workshop
/plugin install masterwork@masterwork
```

Then restart Claude Code, or run `/reload-plugins`.

Open a git repository that has at least one commit and no uncommitted changes, then:

1. Type `/masterwork:onboarding` for a short tour.
2. For an established codebase, run `/masterwork:adopt-project`. Otherwise run `/masterwork:new-feature <what you want to build>`.
3. Answer the Roles' questions. For a small feature, where nothing risky turns up and your project documents stay as they are, Masterwork offers to write a short spec itself instead of bringing in the full team. When the review is ready, read it and type `/masterwork:approve-package`.
4. For a feature, build it with your own tools on the `masterwork/<package-name>` branch and commit. Then type `/masterwork:deliver-package`. If there is nothing new to approve, that command is your delivery approval. If decision records or document changes are waiting or get written, Masterwork shows them and asks you to type `/masterwork:approve-delivery`. An adoption package needs no build or delivery approval: your package approval also covers the drafts in its `canon/` and `adrs/` folders as they are then, and delivery follows it. If they change before delivery, delivery refuses until you approve again.
5. Push the branch, open a pull request, and merge it as you normally would.

The first command that uses the Facilitator guide, such as `new-feature` or `adopt-project`, asks your permission to read it, unless your permission settings already allow that. The guide is the plugin's own file, `facilitator/FACILITATOR.md`, in the plugin's folder and so outside your project. If it cannot be read, Claude is told to stop rather than carry on without it.

## Commands

All commands live under `masterwork:`. Commands marked (user-only) are for you to type. Claude cannot invoke them.

The package name is optional on `approve-package`, `approve-delivery` and `deliver-package`: without it they act on the package whose branch is checked out. A name you do type must be that package's.

| Command | What it does |
| --- | --- |
| `/masterwork:onboarding` | A short tour of Masterwork, then an offer to adopt an established codebase or start a first session. |
| `/masterwork:help` | Lists these commands. |
| `/masterwork:package-status [package-name]` | Shows where packages stand. |
| `/masterwork:explore-ideas [theme]` | Explores possible features with the Roles and writes briefs for the survivors. |
| `/masterwork:new-feature <description, document path, or brief id>` | Starts a feature package, screens it, and shapes it. |
| `/masterwork:adopt-project` | Brings an established codebase into Masterwork. Read-only on your code. |
| `/masterwork:resume-package <package-name>` | Checks out a package's branch and continues from its recorded state. |
| `/masterwork:review-package <package-name>` | Presents the approval review for a package. |
| `/masterwork:amend-package <package-name> <reason>` | Returns an approved package to shaping. |
| `/masterwork:deliver-package [package-name]` | Distills decisions into ADRs and canon, then prepares the branch for merge. Typed by you, it approves the delivery when there is nothing new to approve. |
| `/masterwork:approve-package [package-name]` (user-only) | Approves the spec so building can begin. For an adoption, it also covers the `canon/` and `adrs/` drafts. |
| `/masterwork:resolve-escalation <E-id> <decision>` (user-only) | Settles an open escalation card. |
| `/masterwork:abandon-package <package-name>` (user-only) | Abandons a package and archives it. |
| `/masterwork:approve-delivery [package-name]` (user-only) | Approves delivery of a built package, including its decision records and document changes. |

There is no init command. Masterwork's project files are created by your first package and reach your default branch when you merge it. Masterwork does not commit to your default branch, unless you opt in with `delivery: merge-locally` in `masterwork/config.yaml`: delivery then squash-merges the package into its base branch, commits there, and deletes the package branch.

Local files live in `.masterwork/`: briefs from `/masterwork:explore-ideas`, Role workspaces, and copies of abandoned or delivered packages. Until your first package is merged, your default branch does not tell git to ignore that folder, so `git status` lists it there. Masterwork disregards it when it checks for uncommitted changes. Do not commit it.

The `mw` command-line tool (`scripts/mw.py`) is run by the commands above. `mw onboarding mark-toured` creates `~/.masterwork/onboarded`, the only file Masterwork's own code writes outside your repository. Python may also save its usual bytecode cache of the plugin's scripts.

## Disclosures

Masterwork makes no network calls in 0.1. It handles no credentials. The commands and Roles run inside your Claude Code session, so what they read is handled like anything else in that session.

### What Masterwork writes

- `masterwork/` in your repository (configuration, canonical documents, decision records, packages), committed on `masterwork/<package-name>` branches.
- A `.masterwork/` line in `.gitignore`, added with the first package.
- `.masterwork/` in your repository, for local files: briefs, exploration records, Role workspaces, and copies of delivered or abandoned packages (turn those copies off with `archive_delivered: false`).
- `~/.masterwork/onboarded`, the tour marker.
- Git changes through `mw`: it creates and switches branches and commits. Delivery removes the package's directory from the branch, and abandoning deletes the package branch.

### When a command fails

- If creating a package fails partway, `mw` undoes what it can: it unstages changes, restores tracked files to their last commit, deletes the untracked files that appeared during the attempt and the folders under `masterwork/` left empty, and, if you were on a branch, switches back to it and deletes the new branch if nothing was committed on it. It deletes no file under `.masterwork/`.
- If delivery fails while preparing the branch, `mw` runs `git reset --hard` on the package branch, which returns every tracked file to its last commit, and removes the files delivery wrote and its archive copy. With `merge-locally`, if committing to the base branch fails, `mw` runs `git reset --hard` there too and returns you to the package branch, which keeps its delivery commit.
- Masterwork's commit messages start with `masterwork:`. A commit-message rule or hook in your repository may reject them. The command that was committing then fails and can leave its changes uncommitted.

### What an approval covers

- A package approval records a SHA-256 of `spec.md`. A changed spec needs a new approval.
- A delivery approval comes from `/masterwork:approve-delivery`, or from a `/masterwork:deliver-package` you typed while the package's `canon/` and `adrs/` folders held nothing. It records a SHA-256 of those drafts, which for a typed `deliver-package` is the empty state. If they change afterwards, delivery refuses until you run `/masterwork:approve-delivery`. It does not cover your code or anything else on the branch, including edits made directly under `masterwork/canon/`, so re-read the diff before merging. With `merge-locally`, delivery merges at once, so read the diff before you type `deliver-package` or `approve-delivery`.
- A typed `deliver-package` approves delivery before Claude has compared what you built with the spec. Claude is told to stop and ask for an amendment if they differ, but no code enforces that.
- A delivery approval does not expire when you commit more code on the branch. It stays valid until the package is approved again or its drafts change, so a later `mw package deliver` would deliver the newer code too and, with `merge-locally`, merge it. Claude is told to ask you again if it stopped before delivering and the branch has changed since, but no code enforces that.
- An adoption package has no delivery approval. Instead, its package approval also records a SHA-256 of the package's `canon/` and `adrs/` drafts. If they change afterwards, delivery refuses until you run `/masterwork:approve-package` again. Apart from `spec.md` and those drafts, it covers nothing on the branch: not your code, and not edits made directly under `masterwork/canon/`, so re-read the diff before merging. With `merge-locally`, delivery follows your approval and merges at once, so read the diff before you approve.
- Newly marking SECURITY.md or PRIVACY.md not applicable, compared with the base branch, also needs an escalation card on that file that you have settled. `mw` checks this again when the package is approved and when it is delivered. It checks that you settled the card, not what you decided.

### Hooks

Masterwork declares three hooks, and each one is listed here with what it reads and writes. No hook makes a network call. All hook commands have the form `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/<file>.py"`. The scripts use only the Python standard library and run your local `git`.

1. **Prompt approval recorder** (runs on `UserPromptSubmit`). It receives each prompt submitted to the session, with the working directory. It acts only when the prompt starts with one of the user-only commands (`/masterwork:approve-package`, `/masterwork:approve-delivery`, `/masterwork:abandon-package`, `/masterwork:resolve-escalation`) or with `/masterwork:deliver-package`, inside a git repository; otherwise it writes nothing. `approve-package`, `approve-delivery` and `deliver-package` without a package name mean the package whose branch is checked out. For `deliver-package` it records a delivery approval only when the current branch is the package's, the package is `approved` or `in_production`, it is not an adoption, it has a package approval, nothing at all is in its `canon/` or `adrs/` folders (a hidden file, a link or an empty sub-folder counts), and `approvals.md` has no uncommitted changes; otherwise it writes nothing and says why. For that it reads the package's `package.md` and lists those two folders. To word a refusal usefully, it also checks whether a package branch of that name exists when the typed name is not the current one, and reads the subject of the latest commit when the package's folder is missing (to say it is already delivered). When it acts, it reads the current git branch, the package's `approvals.md` and that file's git status and, for `approve-package`, the package's `package.md` (to tell whether it is an adoption). To store a SHA-256 of what you are approving, it reads the package's `spec.md` (for `approve-package`) and the files in its `canon/` and `adrs/` folders (for `approve-delivery`, for a `deliver-package` it records, and for `approve-package` on an adoption). It records only on the package's own branch: it appends a record to that package's `approvals.md` and commits that one file (a path-limited commit, so your other staged or unstaged changes are not included). If the commit fails, the record stays uncommitted and Claude is told to ask you to commit it. It then tells Claude which record it wrote (and whether the commit failed), or why it recorded none. The script records nothing when it is started without the environment Claude Code gives plugin hooks.

   Like any commit, this one uses your git identity and runs your repository's git hooks, here inside the prompt hook, which Claude Code stops after 30 seconds by default. A slow commit hook can get it stopped after the record is written, and Claude may then say nothing was recorded, so check the package's `approvals.md`.

   The recorder cannot check who or what submitted a prompt. According to Anthropic's hooks reference, Claude Code also runs this event for some turns it starts itself, including scheduled tasks and `/loop` iterations, background subagents reporting back, and messages from other sessions, and nothing in the event names the source. An approval command, or `deliver-package`, that arrived by one of those routes, or from your own automation, would count as yours.

   Masterwork requires Claude Code 2.1.328 or later because of this event. According to the same reference, before 2.1.328 it could also run on the output of code that Claude runs in a Code Mode session, which the model controls.

   Each record holds an ID, the gate, the decision, the source, a timestamp, the first line of the command as submitted and, for the package gate, the spec's SHA-256. A delivery record, and an adoption's package record, also hold one SHA-256 over the drafts. Masterwork adds no names or handles. Your `resolve-escalation` decision text is stored word for word and committed, so leave names, secrets, and other sensitive detail out of it.

2. **Approval-write guard** (runs on `PreToolUse` for `Write`, `Edit`, `MultiEdit`, `NotebookEdit`, `Bash`, `CronCreate`, `ScheduleWakeup` and `SendMessage`). It runs for those tool calls in every repository where the plugin is enabled. It reads the tool name, the pending call's target path, command, prompt or message, and the plugin's own location. It writes nothing. The rules below ignore letter case. It denies:
   - a file-tool write to `masterwork/packages/<package-name>/approvals.md` or `masterwork/packages/<package-name>/package.md`;
   - a `CronCreate`, `ScheduleWakeup` or `SendMessage` call whose prompt or message begins with one of the four user-only commands or with `/masterwork:deliver-package` (other uses of those tools pass);
   - a `Bash` command that mentions `approvals.md` anywhere, even only to read it (a commit message counts);
   - a `Bash` command that mentions `hook_prompt`, the name of the approval recorder's script;
   - a `Bash` command that mentions both `claude` and the name of a user-only command, such as `masterwork:approve-package`, or `masterwork:deliver-package`;
   - a `Bash` command that mentions `package.md` and also contains `>`, one of the words `tee`, `mv`, `cp` or `rm`, or `sed -i` or `sed --in-place`.

   The `Bash` rules match text, so they also apply to your own files and commands that contain those words (a path under `.claude/` contains `claude`). One kind of command is exempt from all of them: a single call to this plugin's own `mw.py`, written as `python3`, the script's absolute path (bare or in double quotes), then arguments, separated by spaces, with nothing before or after. Arguments may be single-quoted strings, the escaped quote `\'`, or unquoted words made of letters, digits and `_ . / @ % + , : = # -` (a word cannot start with `#` or `=`). Anything else removes the exemption, for example a double-quoted argument, a `$`, backtick, operator or redirection outside single quotes, or a line break anywhere.

   This protection is best-effort, not a security boundary. It checks only the tools listed, by path or text, so it does not catch every way of changing these files or of submitting an approval command. Of the tools that can run commands, it covers Claude Code's `Bash` tool only.

   The guard has a 10-second timeout. If `python3` is missing, or the guard hits an error or times out, the tool call continues through Claude Code's normal permission flow.

3. **Session-start notice** (runs on `SessionStart`). It is read-only and commits nothing. In a git repository it reads the working directory, the names of `masterwork/` branches, whether `masterwork/config.yaml` and `~/.masterwork/onboarded` exist and, when there is no Masterwork setup, the list of tracked files (to count them). When `masterwork/config.yaml` exists, it also reads that file, `masterwork/canon/index.md`, and each package's `package.md` to check their schema versions. It adds a short notice to the session:
   - with no setup (no configuration file and no `masterwork/` branch), it suggests `/masterwork:onboarding`, and also `/masterwork:adopt-project` if more than 5 files are tracked;
   - with a setup but no tour taken, it suggests `/masterwork:onboarding`;
   - if a schema version is missing or newer than the plugin supports, or the check fails, it reports that.

   Otherwise it is silent.

## License

Apache-2.0. See `LICENSE`.
