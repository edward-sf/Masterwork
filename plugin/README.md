# Masterwork

Masterwork is a Claude Code plugin that works as an Agentic Workshop and Factory. In the Workshop you shape work with expert Roles. Approvals are enforced in code rather than by prompt. Delivery keeps canonical documents current as the work lands.

Version 0.1 provides the Workshop core: the plugin manifest, the state and approval scripts, and the hooks described below.

## Disclosures

Masterwork makes no network calls in 0.1. It handles no credentials. It declares three hooks, and each one is listed here with what it reads and writes.

1. **Prompt approval recorder** (runs on `UserPromptSubmit`). It reads the prompt you submit and checks whether it is one of the user-only approval commands. If it is, it appends an approval record to that package's `approvals.md`. It reads the package's state files to find the package. It writes nothing else. Approval records note only their source, never personal data.
2. **Approval-write guard** (runs on `PreToolUse`). It reads the tool name and the target path of a pending file write. It denies agent writes to `approvals.md`. It writes nothing.
3. **Session-start onboarding notice** (runs on `SessionStart`). It reads the repository's Masterwork configuration to see whether the person and repository have been onboarded. If not, it adds a short notice offering onboarding. It writes nothing.

No hook sends data anywhere. All hook commands have the form `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/<file>.py`, and the scripts use only the Python standard library.

## License

Apache-2.0. See `LICENSE`.
