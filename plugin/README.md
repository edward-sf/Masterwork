# Masterwork

Masterwork is a Claude Code plugin that works as an Agentic Workshop and Factory. In the Workshop you shape work with expert Roles. Approvals are enforced in code rather than by prompt. Delivery keeps canonical documents current as the work lands.

Version 0.1 provides the Workshop core: the plugin manifest, the state and approval scripts, and the hooks described below.

## Disclosures

Masterwork makes no network calls in 0.1. It handles no credentials. It declares three hooks, and each one is listed here with what it reads and writes.

1. **Prompt approval recorder** (runs on `UserPromptSubmit`). It reads the prompt you submit, the working directory, and the current git branch. It acts only when the prompt starts with one of the user-only approval commands (`/masterwork:approve-package`, `approve-delivery`, `abandon-package`, `resolve-escalation`). It then reads the package's `spec.md` (to store its SHA-256 for the package gate) and appends a record to that package's `approvals.md` and commits that one file on the package branch (a path-limited commit, so your other staged or unstaged changes are not included). It writes nothing else. Approval records note only the gate, the decision, a timestamp, their source and the command line you typed. They hold no names or handles.
2. **Approval-write guard** (runs on `PreToolUse` for `Write`, `Edit`, `MultiEdit`, `NotebookEdit` and `Bash`). It reads the tool name and the target path or command of a pending tool call. It denies agent writes to a package's `approvals.md`, and any shell command that mentions `approvals.md`. This protection is best-effort. It writes nothing.
3. **Session-start onboarding notice** (runs on `SessionStart`). It reads the repository's Masterwork configuration to see whether the person and repository have been onboarded. If not, it adds a short notice offering onboarding. It writes nothing.

No hook sends data anywhere. All hook commands have the form `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/<file>.py`, and the scripts use only the Python standard library.

## License

Apache-2.0. See `LICENSE`.
