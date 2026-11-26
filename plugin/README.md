# Masterwork

Masterwork is a Claude Code plugin that works as an Agentic Workshop and Factory. In the Workshop you shape work with expert Roles. Approvals are enforced in code rather than by prompt. Delivery keeps canonical documents current as the work lands.

Version 0.1 provides the Workshop core: the plugin manifest, the Workshop Roles, the `mw` state and approval scripts, the commands below, and the hooks described below.

## Commands

All commands live under `masterwork:`. Commands marked (user-only) can be typed only by you. Claude cannot invoke them.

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
| `/masterwork:deliver-package <package-name>` | Distills decisions into ADRs and canon, then prepares the branch for merge. |
| `/masterwork:approve-package <package-name>` (user-only) | Approves the spec so building can begin. |
| `/masterwork:resolve-escalation <E-id> <decision>` (user-only) | Settles an open escalation card. |
| `/masterwork:abandon-package <package-name>` (user-only) | Abandons a package and archives it. |
| `/masterwork:approve-delivery <package-name>` (user-only) | Approves delivery of a built package. |

There is no init command. Masterwork's files are created by your first package and reach your default branch when you merge it. Masterwork never commits to your default branch.

The `mw` command-line tool (`scripts/mw.py`) is run by the commands above. `mw onboarding mark-toured` creates `~/.masterwork/onboarded`, the only file Masterwork writes outside your repository.

## Disclosures

Masterwork makes no network calls in 0.1. It handles no credentials. It declares three hooks, and each one is listed here with what it reads and writes.

1. **Prompt approval recorder** (runs on `UserPromptSubmit`). It reads the prompt you submit, the working directory, and the current git branch. It acts only when the prompt starts with one of the user-only approval commands (`/masterwork:approve-package`, `approve-delivery`, `abandon-package`, `resolve-escalation`). It then reads the package's `spec.md` (to store its SHA-256 for the package gate) and appends a record to that package's `approvals.md` and commits that one file on the package branch (a path-limited commit, so your other staged or unstaged changes are not included). It writes nothing else. Approval records note only the gate, the decision, a timestamp, their source and the command line you typed. They hold no names or handles.
2. **Approval-write guard** (runs on `PreToolUse` for `Write`, `Edit`, `MultiEdit`, `NotebookEdit` and `Bash`). It reads the tool name and the target path or command of a pending tool call. It denies agent writes to a package's `approvals.md`, and any shell command that mentions `approvals.md`. This protection is best-effort. It writes nothing. The guard fails closed: it has a 10-second timeout and `onFailure: "block"`, so if it cannot start, times out or returns invalid output, Claude Code blocks that tool call instead of letting it through. If `python3` is missing, every `Write`, `Edit`, `MultiEdit`, `NotebookEdit` and `Bash` call is therefore blocked until it is installed. The other two hooks fail open, so a Masterwork failure never blocks your own prompt or session start.
3. **Session-start notice** (runs on `SessionStart`). It is read-only. It reads the working directory, the list of tracked file names and branch names, the repository's Masterwork configuration, and whether `~/.masterwork/onboarded` exists. It adds a short notice offering `/masterwork:onboarding` (and `/masterwork:adopt-project` for a repository with more than 5 tracked files) and reports any schema-version problems. It writes nothing and commits nothing, and it is silent once the repository is set up and you have taken the tour.

No hook sends data anywhere. All hook commands have the form `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/<file>.py`, and the scripts use only the Python standard library.

## License

Apache-2.0. See `LICENSE`.
