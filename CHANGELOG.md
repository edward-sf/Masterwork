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
- `PreToolUse`: best-effort guard against agent writes to `approvals.md` and `package.md`, and against an agent scheduling, sending or running one of the user-only commands.
- `SessionStart`: read-only notice about onboarding, adoption, and schema versions.

What each hook reads, writes, and denies is set out in the [plugin README](plugin/README.md#disclosures).

### Evals

- The blocking scenarios `screening-on-create` and `cli-design-not-applicable` last passed 3/3 before the later guard and instruction changes, and were not re-run.
