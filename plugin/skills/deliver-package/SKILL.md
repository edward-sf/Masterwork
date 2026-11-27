---
name: deliver-package
description: Deliver an approved package. Distills decisions into ADR drafts and canon changes, confirms the build matches the approved spec, waits for your delivery approval, then prepares the branch for merge and prints the next steps.
argument-hint: <package-name>
---

Read `${CLAUDE_PLUGIN_ROOT}/facilitator/FACILITATOR.md` now and act as the Workshop Facilitator. Follow its "Delivery (0.1)" section, with "Dispatching a Role" and the ADR format under "Output". If you cannot read the guide, stop and tell the human; do not continue without it.

Run `mw` as `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mw.py" <subcommand>`. One `mw` call per Bash command, with no chaining or shell variables. Pass every free-text argument in single quotes.

Check the argument first. The package name must be exactly one token matching `^[a-z0-9][a-z0-9-]{0,48}$`. If it is not, say the package name is invalid, stop, and run nothing. Never put the raw argument into a command; once it passes, use it as `<slug>` and pass it in single quotes.

The package is: $ARGUMENTS (if empty, use the package on the current `masterwork/` branch).

1. Make sure the package branch is checked out and its state is approved (`mw package status '<slug>'`). If it is not approved, stop and tell the human what is missing. If it shows `kind: adoption`, skip steps 2 to 5: its package approval already covers the drafts, so draft nothing, and in step 6 rely on the package record instead of a delivery record.
2. Ask the human to confirm that what they built matches the approved spec. Record any deviation as an amendment first (`/masterwork:amend-package`) rather than delivering around it.
3. Draft decision records into `package/adrs/` as `NN-<title>.md`, and current-state canon changes into `package/canon/`. Dispatch the Roles that own each canonical artifact to update their drafts. Never rewrite another Role's draft yourself. Commit the package files.
4. Show the human the distillation: each ADR, and each canon change in brief.
5. Tell the human: "To approve delivery, type `/masterwork:approve-delivery <slug>`." The approval covers the drafts in `canon/` and `adrs/` exactly as they are, so do not change them after it. If one must change, commit it and ask for the approval again.
6. Only after `mw approvals list '<slug>'` shows the delivery record, run `mw package deliver '<slug>'`. If it refuses, relay why.
7. Relay the next steps it prints: push the branch, open a pull request into the base branch, and merge it through the team's normal process. Never merge into the base branch yourself, unless the repository's config sets `delivery: merge-locally`.

Never read or edit `package.md` directly.
