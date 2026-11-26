# Changelog

## 0.1.0 - 2026-11-26

Workshop core: shape a change with expert Roles, approve it, build it with your own tools, and deliver it. Local only, no network calls.

### Commands

All under `/masterwork:`.

- `onboarding`, `help`, `package-status`
- `explore-ideas`, `new-feature`, `adopt-project`
- `resume-package`, `review-package`, `amend-package`, `deliver-package`
- User-only (Claude cannot invoke them): `approve-package`, `resolve-escalation`, `abandon-package`, `approve-delivery`

### Roles

- Workshop Facilitator, which runs in the main session.
- Run as subagents: Product Strategist, Technical Architect, Security Engineer, Privacy Engineer, Experience Designer, Visual Designer, Accessibility Specialist.

### Hooks

- `UserPromptSubmit`: records approvals from the user-only commands.
- `PreToolUse`: best-effort guard against agent writes to `approvals.md` and `package.md`.
- `SessionStart`: read-only notice about onboarding, adoption, and schema versions.

What each hook reads, writes, and denies is set out in the [plugin README](plugin/README.md#disclosures).

### Known issues

- If the plugin's install path contains a space, the hooks cannot run, and Claude Code blocks every `Write`, `Edit`, `MultiEdit`, `NotebookEdit` and `Bash` call while the plugin is enabled.
- Until the first package is merged, local files under `.masterwork/` (briefs, archived packages) show as uncommitted on the default branch and stop the next package from being created, unless `.masterwork/` is added to `.gitignore` and committed.
