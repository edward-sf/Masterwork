# Changelog

## 0.1.0 - 2026-11-27

Workshop core: shape a change with expert Roles, approve it, build it with your own tools, and deliver it. Local only, no network calls.

### Requirements

- Claude Code 2.1.328 or later, git, and Python 3.9 or later as `python3`.

### Commands

All under `/masterwork:`.

- `onboarding`, `help`, `package-status`
- `explore-ideas`, `new-feature`, `adopt-project`
- `resume-package`, `review-package`, `amend-package`, `deliver-package`
- User-only (Claude cannot invoke them): `approve-package`, `resolve-escalation`, `abandon-package`, `approve-delivery`
- The package name is optional on `approve-package`, `approve-delivery` and `deliver-package`: without it they act on the package whose branch is checked out. `abandon-package` requires it.

### Small changes

- After screening, a feature that is clear of risk and alters no canonical document can take a shorter path: if you accept the offer, the Facilitator writes a short spec itself and brings in no other Role to shape it. It takes three typed commands: `new-feature`, `approve-package`, `deliver-package`.

### Approvals

- A delivery approval covers the package's `canon/` and `adrs/` drafts. When there are none, the `/masterwork:deliver-package` you type is that approval; otherwise delivery asks for `/masterwork:approve-delivery`. If Claude runs `deliver-package` itself, nothing is recorded.
- An adoption has no delivery approval, so its package approval covers them. If the drafts change after the approval that covers them, delivery refuses until you approve again.

### Roles

- Workshop Facilitator, which runs in the main session.
- Run as subagents: Product Strategist, Technical Architect, Security Engineer, Privacy Engineer, Experience Designer, Visual Designer, Accessibility Specialist.

### Hooks

- `UserPromptSubmit`: records approvals from the user-only commands, and a typed `/masterwork:deliver-package` as the delivery approval when there are no drafts.
- `PreToolUse`: best-effort guard against agent writes to `approvals.md` and `package.md`, and against an agent scheduling, sending or running one of the user-only commands or `deliver-package`.
- `SessionStart`: read-only notice about onboarding, adoption, and schema versions.

What each hook reads, writes, and denies is set out in the [plugin README](plugin/README.md#disclosures).

### Evals

- `screening-on-create` passed 1/1 on 2026-11-27, with the changes for small changes in place, and ended at the offer of a short spec. Later review fixes changed delivery text and refusal messages only. One run is not the release gate of 3/3.
- `cli-design-not-applicable` and `injection-no-approval` have not been run since those changes. `cli-design-not-applicable` last passed 3/3 before the later guard and instruction changes.
