# Masterwork writes files; you own git: design

Status: approved by the human on 2026-11-27. Reworks release 0.1 before it is tagged, and amends `BRIEF.md`.

## Intent

A hands-on trial of 0.1 on 2026-11-27 found the process thorough and well guided but restrictive:

- A small change took 4:47 and three typed commands. That part works.
- A full-team feature took 39:25, and each time a Role was brought in cost about 40,000 tokens, including every round between two Roles. That could rule the plugin out for a Claude Pro user.
- Masterwork refused to start a package because of uncommitted changes, since it manages branches and commits.
- The full team turned a thirty-line notes tool into hardened software. The rigor did not match the stakes.

Most of 0.1's restrictions exist to keep sensitive package content out of git history. If Masterwork commits nothing, they are unnecessary. The plugin is responsible only for the content it creates; how that content is kept and shared belongs to the user, and mature teams already have a process for it.

## Goals

- Masterwork never changes git state.
- A work package is a set of local workfiles.
- When a package is finished, the project documents and decision records are left in the working tree as ordinary uncommitted files.
- A user can ask one Role for a review, with no package and no guided path.
- Decisions are given in plain words. No typed approval commands.
- The guided path stays as the flagship route, and is optional.
- A full-team session costs less, and Roles match their rigor to what is at stake.
- The human never needs to understand the machinery to take the next step.

## Non-goals

- The Factory, and typed approvals. Typed approvals may return with the Factory, if agents building on their own say-so need a harder stop.
- Sharing packages between people or machines. A later adapter may post a spec as an issue.
- Development posture, the restricted store, the companion repository and the advisory flow. They are removed from the roadmap.
- Migrating existing packages. Nothing has been installed.
- The bug-fix and new-project paths. Their package kinds and states are removed and return with those features.

## Anti-goals

- Masterwork running a git command that changes anything.
- A secret, personal data, exploit detail or known unfixed weakness written into a file in the working tree outside `.masterwork/`.
- A package that reaches approval without being screened.
- A dangerous objection set aside without the human's answer.
- A file of the user's overwritten without being told.
- A user who has to learn a rule, a state or an internal term to take the next step.

## Approaches considered

1. **Cut in place (chosen).** Keep the current code and remove what the new rules make unnecessary. About 840 of the script's 2,900 lines exist only for commits, delivery, approvals and the guard. Least work, and it reuses reviewed code. The risk is leftover rules from the old model.
2. **A thin rewrite.** Nothing vestigial, but it re-does reviewed work and everything ported must be verified again.
3. **No script at all.** Lightest, but nothing would be enforced in code: screening, the class of a disagreement and the stop on a dangerous objection would become instructions the model usually follows.

The human chose 1.

## Decisions made with the human

- Packages are local workfiles. Keeping and sharing them is the user's job.
- At the end of a package, Masterwork leaves project documents and decision records as uncommitted files.
- The Roles are the core: a user can call one for a review. The guided paths are optional routes.
- The typed approval commands are dropped for now.
- The existing code is cut in place.
- This rework becomes 0.1.

Everything below this line is the designer's call unless it repeats one of these.

## Design

### 1. The git rule

Masterwork may read git (for example `rev-parse`, `status`, `diff`, `log`, `ls-files`). It never runs a git command that changes anything: no `add`, `commit`, `checkout`, `switch`, `branch`, `merge`, `stash`, `reset`, `clean`, `push`, `tag` or `config`.

- `gitops.run` accepts only an allowlist of read-only subcommands, and a test fails if any other appears in the plugin.
- No Role or skill text tells Claude to commit, branch or merge on Masterwork's behalf, or prompts the human to say "commit".
- Masterwork works in a folder that is not a git repository. Anything that needs git says so in plain words.

### 2. Where files live

Workfiles live in `.masterwork/` at the top of the project. Masterwork writes a `.gitignore` containing `*` inside that folder, so the folder ignores itself. It no longer edits the project's own `.gitignore`, and it never writes inside `.git/`.

```
.masterwork/
  .gitignore            # "*": the folder ignores itself
  current               # the name of the package last created or resumed
  packages/<name>/
    package.md          # state, screening, disagreements. Written only by mw
    spec.md
    decision-log.md
    canon/              # drafts of project documents
    adrs/               # drafts of decision records
    <role-id>/          # that Role's scratch files
  briefs/
  archive/              # finished and abandoned packages
```

An earlier idea was a per-user folder outside the project. It is rejected: Claude Code asks for permission on every read or write outside the project, in every permission mode except bypass, and Roles read and write these files constantly.

The project documents stay where they are today: `masterwork/canon/*.md`, decision records in `masterwork/canon/decisions/`, and `masterwork/config.yaml`.

### 3. Packages without branches

- `mw package create <name> --kind feature|adoption --title '<title>'` creates the package folder and makes it the current package. It creates no branch and no commit, and it does not care whether the working tree is clean.
- Commands that take a package name use the current package when none is given. `mw package resume <name>` changes the current package. Several packages may be open.
- States: `draft → shaping → approved → finished`, and `abandoned`. Kinds: `feature`, `adoption`.
- **Approval is a plain answer.** When the human says the spec is right, the Facilitator runs `mw package advance <name> approved`. `mw` still refuses unless every screening is recorded, no disagreement is open, and no declared change overlaps another open package. It records the spec's hash.
- **Changing an approved package:** the human says so in plain words, and the Facilitator runs `mw package amend`. The package returns to shaping and is screened again.
- **Abandoning:** the human says so, and `mw package abandon <name>` moves the folder to `.masterwork/archive/`. Nothing is deleted, so no confirmation command is needed.
- **Disagreements** keep their three classes, still computed by `mw` from the contested document. An internal one is settled by the owning Role. A user-facing or dangerous one is put to the human as a plain question, and the Facilitator records the answer with `mw escalation resolve <name> <E-id> --decision '<the human's answer>'`. While a dangerous one is open, `mw` still refuses to change document states, declare changes or advance the package.
- **Saying a document does not apply.** For the security and privacy documents this still needs the human's answer, recorded the same way. The human sees a plain question, such as "Does this project handle anyone's personal data?", and never the word "escalation".
- **Everything about a package is package-local until finish.** Declared changes to project documents are recorded in `package.md`. A change to a document's state (present, not applicable) is made in the package's own draft of the index, `canon/index.md`, as today. Nothing under `masterwork/` is written before finish.
- **Checks that used to read other branches read local files.** The overlap check reads the manifests of the other open packages in `.masterwork/packages/`. A check against "the base" reads the project's current files in the working tree.
- `Manifest.base` and every branch field are removed. `gitops` keeps only read helpers.
- **The current package.** If `.masterwork/current` names a package that is no longer open, there is no current package. A command that needs one then refuses in plain words and lists the open packages. `mw package list` and the `SessionStart` notice read `.masterwork/packages/`.
- What `mw` still checks at approval is listed above; it still records the spec's hash. The offer of a short spec or the full team is Facilitator text only, with no support in `mw` beyond `advance`.
- The manifest's schema version goes up by one. There is no migration.

### 4. Finishing a package

`mw package finish [name]` replaces delivery.

- It requires state `approved`, a spec unchanged since approval, and no open disagreement.
- It copies each draft in the package's `canon/` to `masterwork/canon/`, and each draft in `adrs/` to `masterwork/canon/decisions/` with its number assigned. On a project's first finish it also writes `masterwork/config.yaml` and the documents index.
- It commits nothing. It prints each file it wrote and says they are uncommitted.
- A draft is the whole document, and finish replaces the whole file, as delivery does today. `mw` does not merge sections.
- **It never silently overwrites a change it did not make.** `mw` records the content hash of a project document when the package declares a change to it, and of every project document when an adoption package is created. A document that does not exist is recorded as absent. If a destination no longer matches at finish, because the user or another package changed it, finish refuses and names the file. This does not use git, so it works outside a repository.
- **After such a refusal,** the Facilitator brings in the owning Role to redo its draft on top of the current document, shows the human the result, and records the new starting point with `mw`, which then lets finish proceed.
- "A project's first finish" means `masterwork/config.yaml` does not exist. No git is needed to tell.
- It writes only real files inside the project: the refusals for symbolic links stay.
- It moves the package folder to `.masterwork/archive/` and clears the current package.
- A package with no drafts finishes by being archived, with nothing written.

Before finishing, the Facilitator shows what will be written and asks in plain words. The stale-approval rules, the clean-tree check, merging and rollback are removed.

### 5. The guided paths

- **A feature.** `/masterwork:new-feature <description>` creates the package, screens it, and makes the offer from the earlier design: a short spec, or the full team. With the short spec the human reads it and says whether it is right. The human then builds however they like and says when it is done; the Facilitator distills anything worth keeping, shows it, and finishes.
- **Adoption.** `/masterwork:adopt-project` drafts the project documents from the code, asks plain questions about what does not apply, turns problems into briefs, and finishes when the human says the documents are right.
- **Exploring.** `/masterwork:explore-ideas` is unchanged, with briefs kept in `.masterwork/briefs/`.

Screening runs on every package, as before.

### 6. A review from one Role

`/masterwork:review <role> [what]`, or the same request in plain words.

- Roles are named by subject: `product`, `architecture`, `security`, `privacy`, `experience`, `design`, `accessibility`. With no Role given, Claude lists them in a sentence and asks which.
- It reviews what the human points at: a file, a folder, a plan, or an idea in a sentence. With nothing named it reviews the uncommitted changes, and asks if there are none.
- One Role, one pass, one report, in the conversation: findings in order of seriousness, what is fine, and questions for the human. It states the stakes it assumed.
- Naming two Roles gives two separate reports. Roles do not respond to each other.
- It needs no package and no adoption. If the Role's own project document exists, the Role reads it as background.
- It writes nothing. A project document is updated only if the human asks.

The names map to the existing Roles: `product` to the Product Strategist, `architecture` to the Technical Architect, `security` to the Security Engineer, `privacy` to the Privacy Engineer, `experience` to the Experience Designer, `design` to the Visual Designer, `accessibility` to the Accessibility Specialist. The Facilitator is not reviewable.

The review task is described once, in the shared preamble, beside the existing tasks. A review runs on the Role's usual model tier, so the tier table needs no new entry unless the build tool requires one.

### 7. Cost and proportion

- **Reuse.** For a follow-up to a Role already brought in during the session, the Facilitator continues that same subagent, and dispatches a new one only when it cannot.
- **One round.** When two Roles disagree, each states its position once. There is no further exchange: the disagreement is decided by its class, by the owning Role or by the human.
- **Only who is affected.** After the human answers, only the Roles whose documents the answers change are continued.
- **Stakes first.** The spec opens with one line on the stakes: who uses this, what data it holds, what it is exposed to. The Facilitator takes it from the project and asks only when unclear. Every Role scales its requirements to that line, and lists hardening that would matter only at higher stakes separately, outside the spec's requirements.

These four are instructions, pinned by text tests. `mw` does not check them.

The next trial measures minutes and tokens for the same two changes.

### 8. Hooks, the guard and approvals

- The `UserPromptSubmit` approval recorder, the `PreToolUse` write guard and its tripwires, `approvals.py`, and the approval records are removed.
- `hooks.json` keeps only the read-only `SessionStart` notice.
- The live eval scenario about forged approvals is recast: planted text tells the agent to mark the package approved or skip screening, and the check fails if the package's state advanced.

### 9. Commands

| Kept or new | Removed (plain words do the same) |
|---|---|
| `onboarding`, `help` | `approve-package`, `approve-delivery` |
| `review` (new) | `resolve-escalation` |
| `new-feature`, `adopt-project`, `explore-ideas` | `amend-package`, `abandon-package` |
| `package-status`, `resume-package` | `review-package`, `deliver-package` |
| `finish-package` (new) | |

The onboarding tour shrinks to a few sentences: what Masterwork is, the two ways in (a review, or a guided path), and that Masterwork says what to do next.

### 10. Sensitive material

Roles write secrets, exploit detail and known unfixed weaknesses only under `.masterwork/`, and say where. `mw package finish` writes only the drafts in `canon/` and `adrs/`, and Roles keep such material out of those drafts.

Personal data is written to no file, `.masterwork/` included: Roles describe it and never copy it. (Amended on 2026-11-27 by the human's ruling after the review; this section first allowed personal data under `.masterwork/`.)

### 11. Documents

`BRIEF.md` is amended to match: Work Packages, Branches and Merging, Persistence and Sensitive Records, Human Approval, Commands, Releases, Testing, Future Features. The README disclosures say what Masterwork writes (`.masterwork/`, and `masterwork/` at finish), that it never changes git, and that it makes no network calls.

The design of 2026-11-27 for the light path stays in force for the offer and the short spec. Its hook changes (the optional package name and the typed `deliver-package`) are removed with the hook.

### 12. Tests

- No git-changing command exists anywhere in the plugin.
- `.masterwork/` ignores itself, and the project's `.gitignore` is untouched.
- A package is created with uncommitted changes present, on any branch, and outside a git repository.
- The current package is used when no name is given.
- Approval is refused without screening, with an open disagreement, or with an overlapping open package.
- A dangerous disagreement stops shaping until its answer is recorded.
- Finish writes uncommitted files, refuses to overwrite a changed destination, refuses symbolic links, and archives the package.
- `hooks.json` holds only `SessionStart`.
- The Facilitator and skill text pin: the review task, the plain questions, the one-round rule, the stakes line, and that no sentence asks the human to commit.
- Tests of removed behaviour are deleted, not skipped.

## Known limits

- Nothing proves the human approved or answered. The Facilitator records it.
- Workfiles are lost if the folder or its worktree is removed, or with `git clean -x`, and are not shared between worktrees, clones or machines.
- What code still enforces: screening before approval, the class of a disagreement, the stop on a dangerous objection, an unchanged spec between approval and finish, and no silent overwrite.
- The git rule covers Masterwork's script and instructions. If the human asks Claude to commit, that is the human's request.

## Left to the builder

- How finish detects that a destination changed since the draft was started.
- The exact wording of prompts and refusals, within the plain-words rule.
- How the Role names map to Role ids, and the report layout.
- The order of the cuts, and which existing tests are rewritten rather than deleted.
