---
name: deliver-package
description: Deliver an approved package. Checks the build against the approved spec, distills decisions into ADR drafts and canon changes, then prepares the branch for merge. Your typed command approves the delivery when there is nothing new to approve; otherwise it asks for approve-delivery.
argument-hint: "[package-name]"
---

Read `${CLAUDE_PLUGIN_ROOT}/facilitator/FACILITATOR.md` now and act as the Workshop Facilitator. Follow its "Delivery (0.1)" section, with "Dispatching a Role" and the ADR format under "Output". If you cannot read the guide, stop and tell the human; do not continue without it.

Run `mw` as `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mw.py" <subcommand>`. One `mw` call per Bash command, with no chaining or shell variables. Pass every free-text argument in single quotes.

The package name is optional; what was typed after the command, if anything: $ARGUMENTS. Never put it in a command.

First, find the hook's line in your context for this command:

- `Masterwork recorded approval A-00N (delivery) for <slug>.` The human's typed command is the delivery approval, as long as there is nothing new to approve. Take `<slug>` from that line.
- `Masterwork recorded no delivery approval from this command: <reason>.` Carry on only if the reason says there is something to review, that there is no package approval, that this is an adoption, or that the package is not approved: step 1 or their `/masterwork:approve-delivery` takes it from there (an adoption instead rests on its package approval). For any other reason, such as words or another name typed after the command, the wrong branch, or a package already delivered, tell the human the reason in plain words with the next step it gives, stop, and run nothing.
- `Masterwork recorded NO approval: ...` Report that reason, say nothing was recorded, and stop. Run nothing further.
- No line, for example because you started this skill yourself: nothing was recorded, so delivery needs their `/masterwork:approve-delivery`.

Without a recorded line, `<slug>` is the package on the current branch: run `git branch --show-current` and take what follows `masterwork/`. If the current branch does not start with that, tell the human to type `/masterwork:package-status` to find their package, stop, and run nothing else. Either way, use a name only if it matches `^[a-z0-9][a-z0-9-]{0,48}$`; if it does not, say the package name is invalid, stop, and run nothing. Pass it in single quotes.

1. Run `mw package status '<slug>'`. Make sure the package branch is checked out and its state is approved or in_production. If not, stop and tell the human what is missing and the one thing to do next. If it shows `kind: adoption`, skip steps 2 to 5: its package approval already covers the drafts, so draft nothing, and in step 6 rely on the package record instead of a delivery record.
2. Compare what was built on the branch with the approved spec. If it differs, do not deliver around it: tell the human how, and ask them to type `/masterwork:amend-package <slug> <why>` so it is recorded as an amendment first.
3. Draft the decision records worth keeping into `package/adrs/` as `NN-<title>.md`, and current-state canon changes into `package/canon/`. Dispatch the Roles that own each canonical artifact to update their drafts. Never rewrite another Role's draft yourself. Commit the package files. If there is nothing to keep, write nothing.
4. If this command's line recorded the delivery approval, run `mw approvals list '<slug>'` and check that it shows that same id A-00N with gate delivery. If it does, and nothing is in `package/canon/` or `package/adrs/`, go to step 6.
5. Otherwise show the human what was written, if anything: each decision record, and each document change in brief. Tell them: "To approve it, type `/masterwork:approve-delivery`." Then stop; that command finishes the delivery. The approval covers the drafts in `canon/` and `adrs/` exactly as they are, so do not change them after it. If one must change, commit it and ask for the approval again.
6. Only after `mw approvals list '<slug>'` shows the record that covers this delivery, run `mw package deliver '<slug>'`. Never deliver on an older record: it must be the one this command recorded, or one the human typed after seeing the drafts. A record is also old once you have stopped before delivering and the branch has changed since: ask the human to type `/masterwork:deliver-package` again. If `mw` refuses, relay why and the one thing to do next.
7. Relay the next steps it prints: push the branch, open a pull request into the base branch, and merge it through the team's normal process. Never merge into the base branch yourself, unless the repository's config sets `delivery: merge-locally`.

Never read or edit `package.md` directly.
