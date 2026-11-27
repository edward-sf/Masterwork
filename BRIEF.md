# Masterwork

*An Agentic Workshop and Factory for Claude Code.*

The Agentic Workshop is a multi-agent software development system prioritizing craft, flexible tooling, and iterative problem-solving.

An expansion on the idea of a Software Factory, the Workshop emphasizes the pre-implementation craftsmanship that can often be lost or rushed with automated execution pipelines like the factory.

I believe these frameworks, Workshop and Factory, are not in conflict and one does not properly subsume the other. Rather, they complement one another through a separation-of-concerns and distinct responsibilities.

The Agentic Workshop is delivered as a single agent plugin named **Masterwork** (`masterwork`; provisional, pending a formal branding review), for Claude Code first and OpenAI Codex in a later release (see [Platforms](#platforms)), that contains both halves: the **Workshop**, where work is shaped, and the **Factory**, where shaped work is built.

## Audience and Distribution

- Publicly distributed, for solo developers and teams.
- Maintained by the author, used on the author's own projects, and part of the author's portfolio. The craft of the plugin itself (docs, defaults, structure) is part of the point.
- **Strong defaults, small configuration.** A solo developer gets a working golden path with zero setup. Configuration exists only where teams genuinely differ; when in doubt, adopt the mature industry standard rather than adding a setting.
- **One human or many.** Every human gate must work for a solo developer and for a team without separate code paths. In v1 a team works as driver plus reviewers (see [Human Approval](#human-approval)). For a solo developer, the plugin must keep the volume of human decisions low.

## Success Criteria

Measured six months after 1.0 ships. Throughout this brief, **v1** means everything up to and including the 1.0 release (see [Releases](#releases)); projects count toward the criteria from 0.1 onward.

**Success**

- The author has built 5–6 projects of varying sizes with the plugin.
- Developer friends have used it. Reviews are mostly positive, and their critiques and feature requests are logged for folding into the next release.
- It is listed in **Anthropic's plugin directory** (submitted at claude.ai/directory/manage, served across Claude products, installable in Claude Code). Third-party plugins now reach Claude Code users through the directory, not through pull requests to the official marketplace repository. **Fallback:** if a directory listing is delayed or declined, the plugin's own marketplace (`/plugin marketplace add <repository>`) counts, so a review outside the author's control cannot sink the release.
- The author has enjoyed keeping a **Developer Journal** of lessons learned building the plugin, which informs its portfolio brief.

**Failure**, even if everything technically works:

- 3 or fewer projects completed with it, or working on them has been difficult.
- Developer friends haven't liked it, or grade it "Needs work."
- Its token overhead is too high for the utility it provides.
- The developer platform integrations are clunky or inconsistent.
- There is little to write in the Developer Journal, because building the plugin wasn't engaging or because the system became too opaque for the author to write about it authoritatively.

### Measuring Success

The criteria above are judged with this scorecard. Thresholds are starting points and can be adjusted as the author learns. **4 projects** falls between success and failure, so it counts as **partial** and is judged on the other measures.

| Criterion | Metric | Source | Success | Failure |
|---|---|---|---|---|
| **Projects built** | Projects with **at least 3 delivered packages**, of varying sizes: at least one small (3–5 packages) and at least one large (15 or more) | `/masterwork:package-status` and git history in each project | 5 or more | 3 or fewer |
| **Working on them felt easy** | The author's friction rating (1–5) in a short retrospective at the end of each project | Developer Journal | Median of 4 or higher | Median of 2 or lower |
| **Friends tried it** | Friends (of the 5–10 hoped for) who delivered at least one package | Review form | 5 or more | 2 or fewer |
| **Friends liked it** | A structured review after a friend's first delivered package: overall grade (*Recommend / Good / Needs work / Not for me*), plus 1–5 scores for shaping value, friction, and trust in the gates | Short form; responses anonymous, published only in aggregate | At least 4 reviewers *Good* or better, and no more than one *Not for me* | Half or more grade it *Needs work* or worse |
| **Feedback captured** | Friends' critiques and feature requests filed as issues and triaged for a release | The plugin repository's issues | All filed; most triaged within two weeks | Feedback lost or left untriaged |
| **Listed** | Anthropic plugin directory listing, or the fallback marketplace | Directory portal | Listed | Neither available |
| **Token overhead** | **Overhead ratio:** Masterwork's own tokens (shaping, screening, orchestration) as a share of each package's total tokens, plus the author's "worth it" rating (1–5) per package | Claude Code's local usage data from the author's own sessions only, after the token-tracking privacy review | Ratio 25% or less, and "worth it" 4 or higher on 80% of packages | Ratio over 40%, or "worth it" 2 or lower on most packages |
| **Integrations smooth** | Adapter failures needing a manual fix, per 10 packages; any silent drift; friends' integration score | Local adapter logs and `/masterwork:check-setup`; review form | 1 or fewer per 10 packages, zero silent drift, and a friends' score of 4 or higher | More than 3 per 10 packages, or any silent drift |
| **Journal** | Entries: at least one per release and one per project. Plus a **legibility check** at each release: the author writes a "how it works" entry from the repository alone | Developer Journal | 10 or more entries, and every legibility check passes | Releases with no entry, or a legibility check the author couldn't write |

- **Reviewed at every release and at six months.** The running scorecard is updated at each release, so a failing trend shows early rather than at the six-month verdict.
- **Privacy:** token and adapter metrics come only from the author's own local sessions; friends' measures are self-reported and published only in aggregate. Nothing is collected as telemetry.
- **Where it lives:** definitions and thresholds live in this brief; the running scorecard lives in the plugin's repository, under its open development posture.

**What follows from these** *(proposed)*:

- **Legibility is a requirement.** Every state, decision, and hand-off lives in readable files (Markdown, YAML) and plain scripts. The author must be able to explain any behavior of the plugin from what is in the repository.
- **Token cost is measured, not guessed.** Token usage is tracked per package and per stage, so overhead can be judged against utility. **Any token tracking must pass a privacy review before it is implemented.**
- **Friends' feedback lands as issues** on the plugin's own repository, which also exercises the GitHub integration.
- **No lock-in.** If a user removes the plugin, their canonical artifacts remain useful plain Markdown, and nothing in the repository depends on the plugin to be read.

## Priorities and Sequencing

- **Sophisticated inside, light to use.** The architecture may be as sophisticated as the work needs, but using the plugin must feel light. The human never needs to know a rule, a state or a term to take the next step: Masterwork always says what to do next, in plain words.
- **Workshop first.** It produces the Factory's inputs, so the shape of work packages is settled before a Factory is built to process them.
- Until the Factory exists, approved packages are built with whatever tooling the author already uses, then delivered with `/masterwork:deliver-package`. The package format is the contract. Early projects then count toward the 5–6, and packages get tested against real building.
- Once the Workshop is usable, the Factory's own packages are shaped with it.

### Releases

| Release | Contents | What it enables |
|---|---|---|
| **0.1: Workshop core** | Package format, state-transition script, approvals, canonical artifacts and their states, Workshop Roles, escalation. `/masterwork:adopt-project`, `/masterwork:new-feature`, `/masterwork:explore-ideas`, `/masterwork:deliver-package`, and the package-management commands (`package-status`, `resume-package`, `review-package`, `approve-package`, `resolve-escalation`, `amend-package`, `abandon-package`, `approve-delivery`). Minimal onboarding. Local only. | Shaping real packages, building them with existing tooling, and delivering them. The author's projects start counting. |
| **0.2: Integration and paths** | GitHub adapter (issues, sub-issues, PR reviews), development posture, restricted store (companion repository), advisory flow. `/masterwork:fix-bug` (built with existing tooling until 0.3), `/masterwork:new-project`, `/masterwork:check-setup`. Beta channel opens. **First run of the directory portal's validation** (the repository may stay private during review). | The author's GitHub Issues workflow; friends begin testing; directory blockers surface early. |
| **0.3: Factory core** | Stage library; Standard, Bug fix, and Test-first formats; Factory Roles; production plans; `/masterwork:build-package`. | The Factory builds most packages. |
| **0.4: Factory complete** | Visual (with Visual QA), Migration / bulk change, Dangerous change, and Spike formats. | UI-heavy work with human check-ins. |
| **1.0: Public release** | Formal branding review completed, polished docs and tour, blocking evals passing, directory compliance checks passing, plugin directory submission. | Listing in Anthropic's plugin directory (or the plugin's own marketplace as fallback). |

**The Factory is optional.** `/masterwork:deliver-package` starts as the bridge before the Factory exists and stays permanently, so users can shape work in the Workshop and build it with their own tools. Once the Factory exists, the Integrator uses the same delivery step.

## Workshop vs. Factory

If a Factory is a process of automated implementation seeking deterministic results, the Workshop handles the non-deterministic work inherent to matters of concept, experience, and taste before implementation begins.

Engineering has always relied on thorough planning and well-formed ideation. The speed of implementation possible with modern agentic tooling only emphasizes their importance. When getting somewhere is cheap, having the right destination in mind matters most.

| Dimension | Workshop | Factory |
| --------- | -------- | ------- |
| **Core Focus** | Craft, adaptability, and tailored solutions for evolving problems. | Throughput, standardization, and repeatable execution from spec to production. |
| **Workflow & Tooling** | Composable, freeform tools and harnesses assembled around the specific task. | Defined, end-to-end pipelines, templates, automated checks, and delivery controls. |
| **Human Role** | Engineers and domain experts actively shape, steer, and co-create this work. | Humans focus on upfront specs/intent, system design, and guardrails while automated steps/agents execute routine classes of work. |
| **Best Fit** | Ambiguous, exploratory, or product design work where requirements shift frequently and ideas require multi-expert consensus. | Well-defined, recurring patterns, migrations, or high-volume delivery with clear verification criteria. |
| **Main Risk** | Nebulous work can produce inconsistent outcomes without clearly defined roles and ownership, processes for review and reconciliation, and standards for artifacts produced by the Workshop. | Over-engineering upfront, rigid pipelines, or brittle automation when specs are unclear can all introduce drift between the idea and its implementation. |

## Work Packages

A **work package** is the unit of work that moves from the Workshop to the Factory. While active, it is a directory committed on its own branch in the user's repository; at delivery it is distilled and removed (see [Persistence and Sensitive Records](#persistence-and-sensitive-records)). The Factory reads only the package (plus the canonical sections it cites).

```
masterwork/
  config.yaml            # committed project configuration (integrations, development posture)
  canon/                 # canonical artifacts (see below)
    index.md             # each canonical artifact's state: present, not applicable (with reason), undecided
    decisions/           # Architecture Decision Records: NNNN-title.md, accepted or superseded
  packages/<slug>/
    package.md           # manifest: schema version, lifecycle state, kind, owner, amendments, tracker IDs
    approvals.md         # append-only approval records; written only by the approval hooks and the adapter
    spec.md              # the shaped intent; frozen at approval
    decision-log.md      # the package's decision log, including logged dissent (distinct from ADRs)
    production-plan.md   # only when the Factory builds the package: tasks, formats, human check-ins
    <role>/…             # artifacts owned by individual Workshop roles
    factory/notes.md     # Factory notes and deviations (Factory-owned; never edits spec.md)
.masterwork/             # git-ignored (onboarding adds it to .gitignore)
  <role>/                # role workspaces, cleared by /masterwork:clear-workfiles
  archive/               # raw records of delivered and abandoned packages; never cleared by clear-workfiles
```

### Lifecycle

```
draft → shaping → approved → in production → delivered → archived
                     ↑              │
                     └── amendment ─┘        (also: abandoned, superseded)
```

- **draft / shaping:** Workshop roles contribute their artifacts; disagreements are logged in `decision-log.md`.
- **approved:** a human approves the package, including its production plan when the Factory will build it. `spec.md` freezes.
- **in production:** the Factory executes the production plan. If it hits something the spec didn't anticipate, it raises an **amendment**, classified with the same mechanical rule as disagreements:
  - touching a dangerous-class or user-facing Role or artifact: requires a human approval record before work continues;
  - internal: approved by the owning Role and logged; the human sees it at delivery approval;
  - changing the package's goals, scope, or canonical amendments: returns the package to shaping.
- **delivered:** the package branch's final commit applies the canonical amendments and distilled decisions and removes the package directory; the package PR is then merged into its base branch through the team's normal process, so the code, canonical amendments, and ADRs land together.
- **archived:** the raw package records are kept in the local archive (`.masterwork/archive/`) or discarded, at the user's choice. They never persist on the default branch.
- **abandoned:** the package PR (if any) is closed unmerged, its branch is deleted, its records are archived or discarded like a delivered package's, and a brief it came from returns to `proposed` or becomes `declined` with a reason.

The package's **kind** (its golden path, e.g. adoption, greenfield, feature, bug fix) determines how much of the lifecycle it passes through. A bug fix skips shaping, and an internal bug fix also skips the approval gate (it is approved once, at delivery); an adoption package has no Factory stage at all.

### Schema Versioning

`package.md` and `masterwork/config.yaml` carry a schema version. When a plugin update changes the format, a migration script upgrades existing packages and configuration automatically at session start. `/masterwork:check-setup` reports any that couldn't be migrated.

### Branches and Merging

**Masterwork never commits to the default branch, or to any package's base branch.** Protected base branches are standard practice for mature teams, and every Masterwork commit lands on a `masterwork/<slug>` branch. Work reaches a base branch only through the repository's normal path, a pull request, subject to whatever branch protection, required reviews, and CI checks the repository enforces.

- **Each package has a base branch**: the branch it is cut from and merges back into. This is the default branch unless the user names another (e.g. `develop` or a release branch). It is recorded in `package.md`.
- **One branch, one PR, two reviews.** Each package lives on its own branch, `masterwork/<slug>`, from draft to delivery, with one PR targeting its base branch. (Sensitive work is handled differently; see [Sensitive records](#sensitive-records).)
- **Package approval** at the end of shaping is the owner's approving review of the package PR when the owner is not the PR's author, or a session approval record otherwise (always, for a solo developer). The approval record captures the commit of the approved spec. The package is **not** merged at approval.
- The Factory continues on the same branch; in-flight stage state in `package.md` lives there.
- **Delivery prepares the branch, then the PR merges.** Delivery applies the canonical amendments, writes the ADRs, archives the raw records locally, and removes the package directory, all in a final commit on the package branch. **Delivery approval** covers what delivery publishes, the package's decision records and canonical changes, and is asked for separately only when there is something new to approve. When there is, it is `/masterwork:approve-delivery`, typed after the human has seen it. When there is nothing, the human's typed `/masterwork:deliver-package` is the approval. If Claude runs `deliver-package` itself, `approve-delivery` is required. The PR is then merged into its base branch.
- **The merge method is the team's choice.** Masterwork is responsible for its own records, not for the team's development practices, so it neither requires nor checks any merge method or branch-protection rule. Instead it makes its records safe under **any** merge method: nothing sensitive and no personal data is ever written to a committed file (see [Persistence and Sensitive Records](#persistence-and-sensitive-records)). What remains in a package branch's history (spec drafts, decision logs, dissent, approval records without names) is ordinary project working material, comparable to a PR's discussion.
- **Setup travels with the first package.** There is no separate setup commit. The first package in a repository (adoption, or a first feature) writes the `masterwork/` scaffold on its own branch, and the scaffold lands when that package is delivered. If a second package is created before the first lands, both branches add identical scaffold files, which merge cleanly.
- Conflict detection at approval scans the declared amendments of other open package branches, local and remote.
- **Without an adapter (0.1),** delivery prepares the branch and then states the next step: push the branch, open a PR to the base branch, and merge it through the team's normal process. One opt-in setting, `delivery: merge-locally` in `masterwork/config.yaml`, serves solo repositories with no remote or no protection: Masterwork then squash-merges into the base branch locally (the plugin's own action, so it chooses the tidiest method). It is off by default. A command the human typed always comes before that merge.
- **Packages built outside the Factory** are built on the same package branch, so delivery works the same way. At delivery, Masterwork compares the result with the approved spec, and any deviation is recorded as an amendment before delivery. The command the human types to deliver, or to approve the delivery, is their instruction to deliver.
- Internal bug fixes, which skip the approval gate, take only the delivery approval, always as `/masterwork:approve-delivery`.

### Canonical Artifacts

Project-wide canonical artifacts (e.g. `PRODUCT.md`, `ARCHITECTURE.md`, `PRIVACY.md`) describe **what is true now**. Work packages describe **proposed changes to it**, the way a branch relates to `main`.

Canonical artifacts live in `masterwork/canon/`, not at the repository root, so they never collide with community-standard files (GitHub treats a root `SECURITY.md` as the vulnerability-reporting policy, for example).

- Each canonical artifact is owned by a Role (see [v1 Roster](#v1-roster)).
- **Not every project needs every artifact.** The project records each artifact's state in `masterwork/canon/index.md`:
  - **Present:** the artifact exists, and its owning Role is available to packages that touch it.
  - **Not applicable:** a recorded decision with a reason (e.g. "CLI, no graphical UI"). The owning Role is not brought in. A later package that changes this (e.g. adds a web dashboard) creates the artifact as one of its amendments.
  - **Undecided:** nobody has ruled on it yet. Adoption, or a greenfield project's first package, must settle every undecided artifact.
- Marking a dangerous-class artifact not applicable (e.g. "we store no personal data") is itself a dangerous-class decision and requires human approval.
- A package declares which canonical sections it amends (e.g. "amends `canon:DESIGN.md#navigation`"). Amendments are drafted in the package during shaping and applied at delivery, in the same PR as the code, so docs and code never drift apart.
- When two open packages declare amendments to the same section, the conflict is flagged at approval, before anything is built.
- A greenfield project's first package creates the canonical artifacts. An established project is adopted first (see [Adopting an Established Project](#adopting-an-established-project)).
- Canonical artifacts that describe what users see or experience are marked user-facing in `masterwork/canon/index.md` (this drives escalation; see below).
- **Canonical artifacts never contain unfixed vulnerabilities, secrets, or personal data**, so they are safe whenever the repository becomes public.

### Decision Records

Canonical artifacts describe the **current state**. Decisions are recorded as **Architecture Decision Records (ADRs)**, the mature industry standard, so the canonical artifacts stay lean as the project grows.

- One short file per decision in `masterwork/canon/decisions/` (`NNNN-title.md`): context, decision, rationale, consequences, and a status of `accepted` or `superseded by NNNN`.
- At delivery, the Integrator (or `/masterwork:deliver-package`) writes new ADRs, marks any they replace as superseded, and updates the current-state artifacts to match.
- **Roles load the current-state artifacts, not the ADR archive.** A Role reads a specific ADR only when it is relevant, by reference (e.g. `canon:decisions/0012`), which keeps context and token overhead from growing with the project's history.
- ADRs are canonical artifacts, so the canonical rules apply. In particular, **ADRs record Roles, never people**: no "deciders" names, which many ADR templates include.

## Persistence and Sensitive Records

**Of the plugin's own records, only canonical artifacts and configuration persist on the default branch.** Package records are working records. **Sensitive material never enters the code repository's git history**, public or private: git history is permanent, and a private repository may later be open-sourced.

**Sensitive** means: unfixed vulnerabilities, exploit detail, secrets, and personal data; and, under closed development, the detailed threat model and data inventory. Ordinary dangerous-class work is not sensitive in itself. A Security Engineer's review of a normal feature, or a privacy decision about retention, is recorded like any other work.

### Development posture

Teams genuinely differ in how much of their work is public, so the project chooses a **development posture** at onboarding. The default follows the repository's visibility.

| | **Open development** (default for public repositories) | **Closed development** (default for private repositories) |
|---|---|---|
| Feature briefs | Public issues in the code repository, labelled `brief` | Issues in the restricted store |
| Threat model, data inventory | Public in `masterwork/canon/` (minus anything below) | Split: high-level in `masterwork/canon/`, detail in the restricted store |
| Always private | Unfixed vulnerabilities, exploit detail, secrets, personal data | Same |
| Matches | The open-source norm: design in public (RFCs, PEPs, KEPs), public threat models, only vulnerabilities handled privately | Company-backed and commercial practice: internal design, roadmaps, and threat models kept in access-controlled tools |

- Onboarding explains both postures and their trade-offs. The posture can be changed later.
- `/masterwork:check-setup` flags a posture that doesn't match the repository's visibility.
- Under closed development, none of the restricted content is ever in the code repository's history, so open-sourcing later needs no cleanup.

### The restricted store

The **restricted store** is an adapter interface, not a fixed location. In v1 its only implementation is a **companion private repository**. It is git, but it is access-controlled, kept separate from the code repository's history, and never made public. Adapters for the tools company-backed and commercial teams use (Jira, Linear, Notion, Confluence, and similar) come in later releases. v1 keeps migration to them low-friction:

- **Portable content.** Everything in the restricted store is Markdown with YAML frontmatter, never a format specific to one platform.
- **Stable plugin IDs.** Items carry plugin-assigned IDs (e.g. `brief:B-0012`, `restricted:threat-model`) independent of platform IDs such as issue numbers. The code repository references restricted items only by these IDs, never by platform URLs, so references survive a move.
- **Status in the content.** State such as a brief's status lives in the item's frontmatter; platform features (labels, columns) mirror it but are not its source.
- *(Later release)* A migration command that moves a restricted store from one adapter to another.

### Ordinary records: persist in flight, distill at delivery

- While a package is active, its directory is committed on its branch, so it can be reviewed, resumed on another machine, and checked for conflicts.
- At delivery, the Integrator **distills** what is worth keeping into [decision records](#decision-records) and the current-state canonical artifacts. The human approves the distillation as part of delivery approval.
- Removing the package directory at delivery keeps raw records out of the base branch's final state. Whether they also stay out of its *history* depends on the team's merge method, which is the team's choice, so **raw records are designed to be safe in history**: they never contain sensitive material or personal data.
- **Approval records never store names or handles**, which are personal data. A record notes its source (`session` or `github-review`); who approved is already captured by git's own commit authorship and by the platform's review history, both part of the team's environment rather than anything the plugin adds.
- On GitHub, closed PRs and their conversations remain on the platform outside git, and deleted branches may stay reachable for a time. The plugin documents this.

### Sensitive records

Sensitive material (as defined above) never enters the code repository's history.

- **Active dangerous work** (e.g. a vulnerability fix): through the GitHub adapter, a **draft security advisory**, visible only to admins and invited collaborators. The fix is built in GitHub's temporary private fork and published together with the advisory, optionally with a CVE. Without the adapter: **local embargo**. Records stay in the restricted local store, and slugs, branch names, and commit messages are kept neutral. Under local embargo the fix's diff is public as soon as it is pushed, and the plugin says so.
- **Restricted canonical content.** Known, unfixed weaknesses always live in the [restricted store](#the-restricted-store). Under closed development, dangerous-class canonical artifacts are also split: `SECURITY.md` and `PRIVACY.md` in `masterwork/canon/` hold the high-level model, and the detailed threat model and data inventory live in the restricted store. Without an adapter, the restricted store is local, outside the project repository *(builder's call: a user-level directory)*, and `/masterwork:clear-workfiles` never touches it.
- Once a vulnerability is fixed and disclosed, it is no longer sensitive: its distilled decision becomes an ordinary ADR, and a public summary may go into the advisory. Only exploit detail stays in the restricted store.
- Privacy findings describe personal data; they never copy it.
- Mature teams handle this material the same way: dedicated, access-controlled, audited stores (security advisories, confidential issues, restricted tickets, private security repositories), with coordinated disclosure. Later adapters can add GitLab confidential issues and Jira security levels.

### Making the options visible

The user must always know which options exist and what each trades off, and the plugin steers them toward the mature tools:

- Onboarding and `/masterwork:config` present the sensitive-record options side by side, with their trade-offs, recommending the adapters.
- `/masterwork:check-setup` warns when sensitive records rely on local-only storage (no backup, not shared with a team), and when a public repository has no advisory adapter configured.
- Whenever work involves sensitive material, the Facilitator states where its records will live and what that does and doesn't protect (e.g. "the fix's diff will be public when pushed").

## Tracking and Platform Integration

Integration with developer platforms is optional but robust.

- **The core never talks to a platform.** It emits lifecycle events (package created, approved, task started, delivered, …). An optional **adapter** maps those events onto a platform. With no adapter, everything works locally. GitHub is the first adapter.
- **Split source of truth.** The repository owns *content and state* (spec, decisions, lifecycle). The tracker owns *scheduling* (milestone, assignee, priority, labels). Neither side writes the other's fields, so there is no two-way sync to reconcile. **One exception: the feature-brief backlog** lives in the tracker, because a backlog is scheduling-adjacent (see [Exploring Ideas](#exploring-ideas)).
- **Deterministic sync.** Adapters are scripts (e.g. wrapping `gh`), not freeform agent actions. They store remote IDs in `package.md` so re-runs are idempotent. If the platform is unreachable, local work continues and syncs later. Drift (e.g. an issue closed on GitHub while its package is still in production) is reported, never silently resolved.
- **GitHub mapping (fixed, following mature-team convention):**
  - work package ↔ parent issue
  - Factory task ↔ sub-issue
  - milestone ↔ release (a release may group several packages)
  - the package PR closes its issues when it is merged at delivery
- **Package issues are thin by design:** title, status, scheduling fields, and a link to the package. Content stays in the repository, so a private repository's issues reveal little if it is later open-sourced. Abandoned packages' issues are closed with minimal content.

## Onboarding and Commands

### Commands

All commands live under the plugin's `masterwork:` namespace. **Every command names exactly what it does**; ambiguous names like `start` are avoided.

- Commands are discoverable through `/` autocomplete and listed in full by `/masterwork:help`.
- **Commands earn their place.** v1's catalogue stays focused; new commands arrive alongside the features that need them.
- **(user-only)** marks a command the model cannot invoke, because running it creates an approval record or destroys work. `deliver-package` is not one, but the human typing it can create a delivery approval (see [Branches and Merging](#branches-and-merging)).
- The package name, shown as `[slug]`, is optional on `approve-package`, `approve-delivery` and `deliver-package`: without it they act on the package whose branch is checked out. `abandon-package` requires it, because it destroys work and typing the name confirms it.

**General**

- `/masterwork:onboarding`, `/masterwork:config`, `/masterwork:help`
- `/masterwork:package-status [slug]`: lists packages and their states, or shows one package in detail.
- `/masterwork:check-setup`: diagnoses the setup (config valid, hooks active, `gh` authenticated, package schema current, sensitive-record storage, model tier fallbacks, Python version). It checks Masterwork's own setup only, never the team's repository policies.
- `/masterwork:clear-workfiles` **(user-only)**: clears git-ignored role workspaces. Blocked while subagents are active (tracked through subagent start/stop hooks); never touches the archive, or embargoed or restricted records.

**Workshop**

- `/masterwork:explore-ideas`, `/masterwork:new-feature`, `/masterwork:new-project`, `/masterwork:fix-bug`, `/masterwork:adopt-project`
- `/masterwork:resume-package <slug>`: continues shaping in a later session.
- `/masterwork:review-package <slug>`: shows the approval summary (spec, production plan, batched escalations).
- `/masterwork:approve-package [slug]` **(user-only)**
- `/masterwork:resolve-escalation <id>` **(user-only)**
- `/masterwork:amend-package <slug>`: the human requests a change to an approved package.
- `/masterwork:abandon-package <slug>` **(user-only)**
- `/masterwork:deliver-package [slug]`: delivers a package built outside the Factory: applies its canonical amendments, distills its decisions, and removes the package directory. Requires a delivery approval, which typing this command gives when there are no decision records or document changes. The Factory's Integrator uses the same step.
- `/masterwork:approve-delivery [slug]` **(user-only)**: approves the decision records and document changes at delivery, and any delivery a typed `deliver-package` did not approve, unless a GitHub review approves the delivery (always needed in session, for a solo developer).

**Factory**

- `/masterwork:build-package <slug>`: starts or resumes production.
- `/masterwork:approve-checkin <slug>` **(user-only)**: visual check-ins and test, pattern, and dry-run gates.

**Lighter approvals** (see [Verify Before Building](#verify-before-building)). When a gate is reached in session, the agent in the main session (the Facilitator, or the Factory's orchestrator) asks through Claude Code's built-in question dialog. A hook outside the model records the answer, with the exact question and options as shown. Choosing "Other" records free text as input, never as an approval; dismissing the dialog records nothing. If verified, the dialog is the everyday path, and the user-only commands are the fallback for returning to a gate later.

### Onboarding

`/masterwork:onboarding` is re-runnable and works out which parts still apply:

1. **Integration config (optional, once per repository).** Stored in `masterwork/config.yaml` and committed on the first package's branch, landing with that package, so a team shares it. Skippable; available later through `/masterwork:config`.
2. **Tour (once per person).** The philosophy, the architecture, and the major commands. A teammate joining an already-configured repository gets the tour without being asked to configure anything.
3. **First Workshop session (optional).** On a project with canonical artifacts or an empty one, the session ends with an approved work package and instructions for building it: `/masterwork:build-package`, or, before the Factory exists, building with the user's own tooling followed by the delivery step. On an established codebase without canonical artifacts, onboarding offers adoption first.

A session-start hook detects a person or repository that hasn't been onboarded and has the agent offer onboarding; it never forces it.

### Adopting an Established Project

`/masterwork:adopt-project` brings an established codebase into the Workshop by settling the canonical artifacts it relies on.

- Adoption runs as a work package of kind `adoption`: draft → shaping → approved → delivered, with no Factory stage. Approval and delivery are a single step: once approved, the package branch is prepared for delivery and its PR is merged, landing the canonical artifacts, the initial ADRs, and (for a repository's first package) the `masterwork/` scaffold. It reuses the same review and decision log as every other package.
- Adoption documents **what is true now, not what should be.** Problems it discovers (e.g. an accessibility gap) are recorded as feature briefs in the backlog (see below), not written into canonical artifacts as aspirations.

### Exploring Ideas

`/masterwork:explore-ideas` is collaborative, divergent ideation that happens before any package exists. It is the opposite of shaping: it opens up several possible features, critiques them, and narrows down.

- A good session explores several possible features and produces **zero or more feature briefs**. A session that rules every idea out is a success.
- **Where briefs live depends on the [development posture](#development-posture).** Under open development, each brief is a public issue in the code repository, labelled `brief`. Under closed development, briefs are issues in the restricted store (the companion private repository in v1), never in the code repository's own tracker, because a private repository's issues become public if it is open-sourced. Without an adapter, briefs are local and git-ignored, and `/masterwork:check-setup` warns that they aren't backed up or shared.
- No package is created until a brief is taken into `/masterwork:new-feature`, so explored and discarded ideas never clutter package history. **Taking a brief is the deliberate act of publishing it:** the package's parent issue is then created in the code repository as usual.
- *(Builder's call, proposed)* Each session also leaves a short record of the ideas considered and why each was or wasn't briefed, so dropped ideas aren't unknowingly explored again.
- *(Builder's call, proposed)* A feature brief covers: the problem, who it's for, why now, the rough shape, the canonical sections it likely touches, and open questions. A brief's status is `proposed`, `taken` (linking to its package), or `declined` (with a reason).

### New Feature

`/masterwork:new-feature <description, attached document, or brief>`:

1. Creates a package of kind `feature` in **draft**, with the input as its starting material.
2. The Workshop Facilitator reads the input and the canonical artifacts and identifies which canonical sections the feature touches. Those sections determine **which Roles are brought in**, on top of the [dangerous-class screening](#screening) every package receives. For example, a feature that changes only CLI output brings in the Experience Designer (output, help text, errors) and the Accessibility Specialist (e.g. color-only signals, screen-reader-friendly output); the Technical Architect only if structure changes; never the Visual Designer.
3. **Shaping:** Roles interview the human or put forward proposals; disagreements are triaged and escalated as designed; the Facilitator keeps `spec.md` and `decision-log.md` current. A small change can take the [light path](#the-light-path) instead.
4. If the Factory will build the package, the Production Planner adds `production-plan.md` late in shaping.
5. The human reviews the package and approves it (see [Human Approval](#human-approval)). The package is ready to build: with `/masterwork:build-package`, or with the user's own tooling followed by `/masterwork:deliver-package`.

#### The light path

The cost of a change should match its size. Once a new feature package has been screened, the Facilitator offers a shorter path when all of these hold: the package kind is `feature`; every screening is clear (privacy may be not applicable); and the change alters no canonical document, with no amendment to declare and no artifact state to change. The offer is in plain words, made once, and never on resume or amend. It is not made if the human already asked for full shaping, or if screening raised a privacy concern.

If the human accepts, the Facilitator logs the choice, writes a short `spec.md` itself (Intent, What changes, What stays the same, Done when), dispatches no Role, and asks for package approval. The package becomes a normal one, and the owning Roles come in, as soon as any of these is true: the human asks for full shaping, a canonical document would change, or a screening is flagged. After approval, a change of scope is an amendment as for any package.

Screening, approval and delivery are the same as for any feature. A small change therefore takes three typed commands: `new-feature`, `approve-package` and `deliver-package`. The light path adds no state or package kind: whether a change qualifies rests on the Facilitator's instructions, and the checks in code are that screening is recorded and that anything delivery would publish needs `approve-delivery`.

### New Project (Greenfield)

`/masterwork:new-project` creates a single package of kind `greenfield`. It settles the state of every canonical artifact (present or not applicable, none left undecided) and defines the first slice to build. No special case is needed: on an empty project the canonical artifacts describe what *will* be true, and because canonical amendments land at delivery, they become true when the code does.

### Bug Fix

`/masterwork:fix-bug <report or issue link>` creates a lightweight package of kind `bugfix`:

1. The Workshop Facilitator triages and classifies the bug using the standard classes. Reproduction belongs to the Factory's bug-fix format.
2. Shaping is skipped. A fix that **restores** documented behavior stays a bug fix, even when that behavior is user-facing. A fix that would **change** intended behavior or a canonical artifact is really a feature: the package is upgraded to full shaping.
3. **Gate by class:**
   - **User-facing or dangerous** (security vulnerabilities are always dangerous): the package stops for human approval before the Factory starts.
   - **Internal:** the package goes straight to the Factory; the human approves once, at delivery.
4. The Factory runs the bug-fix format: reproduce with a failing test → fix → verify → review. Before the Factory exists (until 0.3), the fix is built with the user's own tooling and delivered with `/masterwork:deliver-package`.

## Roles and Responsibilities

As in human systems of work, clarity of responsibility, scope, and ownership keeps the work focused and, when designed correctly, refines the quality of outcomes. It allows for opinionated experts willing to defend their position. It allows for right-sized context based on the role's position and scope in the stream of work.

Roles are the fundamental agentic component of both the Workshop and the Factory.

### Defining a Role

Roles are authored as Markdown source files under `roles/<role>.md`. A build step generates each platform's native agent files from them (see [Build Step](#build-step)).

#### Attributes

A Role is defined by its attributes, in the YAML frontmatter:

```yaml
name: Visual Designer
description: Owns the visual identity and its application across the product.
half: workshop            # workshop | factory
disciplines: [Visual Design, Artistic Direction]
tier: deep                # deep | balanced | fast
mode: proposal            # proposal | interview
reads:                    # documents assembled into this role's context
  - canon:PRODUCT.md#audience
  - package:spec.md
artifacts: [canon:DESIGN.md, package:visual/]
workspace: [.masterwork/visual/]
```

References use one syntax throughout: `canon:<file>[#section]` for canonical artifacts (including ADRs, e.g. `canon:decisions/0012`), `package:<path>` for files in the current package, `brief:<id>` for feature briefs, and `restricted:<id>` for items in the restricted store.

- **Name:** the descriptive, human-readable name for the role (e.g. "Code Reviewer", "Visual Designer").
- **Description:** a human-readable description of the Role's scope and responsibilities.
- **Half:** whether the Role works in the Workshop or the Factory.
- **Disciplines:** one or more specialities (e.g. ["Artistic Direction", "Product Engineering"], ["Security Engineering"]). Certain disciplines mark a Role as dangerous-class (see [Disagreement and Escalation](#disagreement-and-escalation)).
- **Tier:** the capability tier the Role needs. A single plugin-level table maps tiers to concrete models per platform, so model right-sizing is decided per Role and updated in one place when new models ship. See [Model Cost](#model-cost) for fallback and economy mode.
- **Mode:** how the Role completes its work by default. `proposal` drafts an artifact for human review; `interview` works live with the human.
- **Reads:** the Role's declared document inputs (spec and canonical sections), assembled into its context. A Role receives no other package or canonical documents. This is how context is right-sized per Role, and it also defines which work depends on which artifacts. Roles whose work requires it (e.g. the Technical Architect, and Roles during adoption) may additionally explore the codebase read-only. A Role writes only to its own artifacts and workspace.
- **Artifacts:** files, directories, and canonical sections owned by the Role, not by a specific agent assuming the Role. This is codified separation-of-concerns between Roles.
- **Workspace:** git-ignored working directories and files used by the Role to complete its work.

#### Instructions

The body of each role file follows a fixed set of sections, in order:

1. **Purpose:** why the Role exists, in one paragraph.
2. **Owns / Defers:** what it decides, and which Role it hands each adjacent concern to.
3. **Stance:** the positions it defends, each with its reason. This is what makes it an expert rather than an assistant.
4. **Method:** how it works.
5. **Output:** the format and template for each artifact it produces.
6. **Done when:** checkable exit criteria.
7. **Escalate when:** the conditions under which it stops, logs a disagreement, or asks a human.

Conventions every Role needs (work package layout, decision-log format, escalation card format, and the [untrusted content](#untrusted-content) rule) live in **one shared preamble**, which the build step inlines into every generated agent.

The standard exists to prevent the common failure modes of multi-agent instructions: scope creep into other Roles' artifacts, context sprawl, missing exit criteria, experts that fold at the first pushback, and piles of conflicting rules without reasons.

### Build Step

- Maintainers edit source files in `roles/` (and the shared preamble and tier table).
- A build script generates each platform's native agent files: `agents/` for Claude Code in v1, with Codex added as a second build target later. It resolves each Role's tier to a concrete model and inlines the shared preamble. Generated files carry a "generated from `roles/…`; do not edit" header.
- Generated files are **committed**, because plugins install directly from the repository.
- The build runs locally (optionally as a pre-commit hook) and in CI. CI rebuilds and fails if the committed output differs, catching forgotten rebuilds and hand edits.
- **Users never run a build.** They install and update the plugin as usual.

### Model Cost

- **Fallback.** If a tier's model isn't available on the user's plan, the Role runs on the next tier down, and the plugin says so once per session. `/masterwork:check-setup` reports which tiers are falling back.
- **One setting: `cost: standard | economy`** in `masterwork/config.yaml`. Economy shifts every tier down one step (`deep` → `balanced` → `fast`), **except** dangerous-class full reviews and the Workshop Facilitator, which keep their tiers. Screening already runs on `fast` and is unchanged.
- Onboarding explains the trade-off: economy is cheaper, but Roles reason less deeply.
- Scenario evals run in both modes, so economy is a supported configuration rather than an untested one.

### v1 Roster

#### Workshop

| Role | Owns | Applies when | Class |
|---|---|---|---|
| **Workshop Facilitator** | `spec.md`, `decision-log.md`. Runs the session, interviews the human, brings in the other Roles, writes escalation cards | Always | — |
| **Product Strategist** | `PRODUCT.md`: who it's for, the problem, goals, non-goals, success | Always | User-facing |
| **Technical Architect** | `ARCHITECTURE.md`: system structure, stack, constraints (decisions live in [decision records](#decision-records)) | Always | Internal |
| **Security Engineer** | `SECURITY.md`: threat model, trust boundaries | Always | Dangerous |
| **Experience Designer** | `EXPERIENCE.md`: flows, information architecture, interaction, including CLI and API ergonomics | The project has users | User-facing |
| **Visual Designer** | `DESIGN.md`: visual identity and its application | The project has a graphical UI | User-facing |
| **Accessibility Specialist** | `ACCESSIBILITY.md`: standards target and known gaps | The project has users | User-facing |
| **Privacy Engineer** | `PRIVACY.md`: data inventory, retention, consent | The project handles personal data | Dangerous |

**Applies when** says whether a Role and its canonical artifact exist in a project at all. Which applicable Roles take part in a given package depends on the canonical sections it touches, except for screening (below).

#### Screening

**Dangerous-class Roles screen every package**, whatever sections it touches, because injection, data leaks, and similar risks can arise from any change. The Security Engineer, and the Privacy Engineer where it applies, run a quick screening pass on the `fast` tier. If a screen flags something, that Role joins the package for a full review on its usual tier, and its objections carry dangerous-class weight as usual. The cost is a small, predictable token charge per package, in exchange for never skipping security or privacy because of how a feature was described. Screening outcomes are recorded in the package's decision log.

Experience and visual identity are deliberately separate: a CLI has a user experience (commands, flags, help text, errors, output) but no visual identity.

Accessibility is user-facing in v1. A future Compliance Role could raise it to dangerous for projects where it is a legal requirement (e.g. under the EU Accessibility Act). Compliance and Content/Voice are candidates for later versions; until then, voice (help text, error messages, copy) belongs to the Experience Designer, which applies to every project with users, CLIs included.

#### Factory

- **Production Planner:** writes `production-plan.md` late in shaping; straddles the hand-off.
- **Engineer:** builds.
- **Test Engineer:** writes and runs tests, including test-first formats.
- **Code Reviewer:** agent review of correctness and quality.
- **Security Reviewer:** dangerous-class review of the code. Like Workshop screening, it screens every package's delivery diff on the `fast` tier and performs a full review on its usual tier when the screen flags something.
- **Visual QA:** produces the screenshots and previews for visual check-ins.
- **Integrator:** prepares delivery: applies the package's canonical amendments, distills its decisions into decision records, and removes the package directory.

## Disagreement and Escalation

Disagreements are classified by **who decides** and **when it must be decided**.

### Who decides

| Class | Examples | Decided by |
|---|---|---|
| **Dangerous** | Security, privacy, compliance, legal | A human, always |
| **User-facing** | Brand vs. accessibility, copy, flows, names users will see | A human |
| **Internal** | Code structure, internal naming, library choice | The Role that **owns the contested artifact**; the other Role's dissent is logged |

Classification is mechanical, not a judgement call by agents: a disagreement takes the highest class of the Roles and artifacts involved. A Role whose disciplines include security, privacy, compliance, or legal makes it dangerous; a canonical artifact marked user-facing makes it user-facing.

### When it must be decided

- **Dangerous:** a dangerous-class Role's objection **blocks all further shaping of the package** until a human settles it. Only a human can overrule a dangerous-class Role; agents cannot route around it.
- **User-facing, with dependents:** escalated immediately. Only Roles whose `reads` include the contested artifact pause; others continue.
- **User-facing, without dependents:** batched into the package's approval review.
- **Internal:** resolved by the owning Role and recorded in `decision-log.md`. The human can reopen any of these at approval.

### Escalation cards

Every escalation reaches the human as a short card: the decision in question, each position in two or three sentences with its reason, what is paused while it waits, and a recommended option if there is one. A solo developer should be able to settle one in a couple of minutes.

## Workshop Execution

*(Builder's call, proposed)*

- The **Workshop Facilitator** runs in the main session and is the only agent that talks to the human.
- Other Workshop Roles run as subagents with assembled context (their `reads`). An interview-mode Role returns its questions to the Facilitator, which asks the human and passes the answers back to the same subagent, so the Role keeps its isolated context. (Claude Code subagents cannot converse with the user directly.)
- The same state-transition script that enforces the Factory also enforces the package lifecycle during shaping. It refuses to advance a package with an open dangerous-class escalation, refuses approval while escalations or (for greenfield and adoption) canonical artifact states are undecided, and reports which Roles are paused by open user-facing escalations. Within those limits, which Roles to dispatch and when is the Facilitator's judgement.

## Factory

The Factory executes an approved package's production plan. It is modular: formats are composed from a library of reusable stages, and **the format is chosen per task, not per package**, because a single package usually mixes kinds of work (e.g. backend tasks and UI tasks).

### Stages

A **stage** is the Factory's building block: build, test, agent review, visual check-in, human gate, dry-run, and so on. Each stage has the same contract shape as a Role: inputs, an owning Role (or a script, or a human), outputs, and an exit criterion. Adding a stage makes it available to every format.

### Formats

A **format** is a short definition that composes stages in order, including loops (e.g. review fails → back to build). Starting catalogue:

- **Standard:** per task: build → test → agent review; then package review → delivery approval.
- **Visual:** build a thin slice → render screenshots across states and viewports, or a live preview → **human check-in** → iterate → next slice.
- **Test-first:** write tests from the spec → **human approves the tests** → build until green.
- **Bug fix:** reproduce with a failing test → fix → verify → review.
- **Migration / bulk change:** one pilot instance → **human approves the pattern** → fan out across all instances → sample review.
- **Dangerous change** (data, infrastructure, auth): dry-run → **human approval** → apply → verify, with a written rollback plan.
- **Spike:** throwaway build → human reaction → **findings return to the Workshop**, not to production.

Formats vary along a few axes: check-in cadence, verification type (automated, agent review, human eye, live run), work order, shape (linear, loop, fan-out), and reversibility.

### Choosing formats

When the Factory will build a package, the Production Planner adds `production-plan.md` late in shaping: the tasks, each task's format, dependencies, and where human check-ins fall. The human approves it together with the spec. After approval the Factory executes the plan as written; changing a format is an amendment.

### Execution

An orchestrating agent runs the production plan interactively in the user's session, but it advances work only by calling a small state-transition script. The script records each task's stage state in `package.md` and **refuses illegal transitions**: it will not mark review passed without a review artifact, and will not proceed past a human gate without a recorded human approval. Steps are enforced by code, not by instructions alone.

### Context

- **Each stage runs in a fresh subagent with an assembled context, not the conversation:** the shared preamble, the stage's Role, a task card from the production plan, and only the inputs the task card declares (spec sections, canonical sections, code areas). This is the Role-level `reads` principle applied to tasks.
- **Stages hand off through files, never chat summaries.** Build writes a diff and a short note; review reads that diff, the task card, and the relevant spec section.
- **Tasks share only what they depend on.** Each task leaves a short entry in `factory/notes.md`; a task reads only the entries of the tasks it depends on in the production plan.
- **The orchestrator stays small.** It reads manifest state through the state-transition script, dispatches stages, and records outcomes. It never holds the full content of the work.
- **Trade-off, accepted:** fresh subagents re-read their inputs, costing some tokens, in exchange for isolation. A polluted or overgrown context costs more in quality than re-reads cost in tokens.

## Human Approval

Every human gate (package approval, escalations, human check-ins, human gates in formats) is recorded as an **approval record** that agents cannot write themselves. Each record carries its source, and the state-transition script accepts either source, so solo and team use share one code path.

**GitHub does not let a PR's author approve their own pull request.** So the source depends on who approves, not on whether an adapter is configured: a session approval is used whenever the approver is also the PR's author (always, for a solo developer), and a GitHub review only when the owner is someone else.

- **In session (`source: session`):** approval is a user-only command, e.g. `/masterwork:approve-package <slug>`, marked `disable-model-invocation: true` so the model cannot call it. A plugin hook on the user's own submitted command (`UserPromptExpansion` / `UserPromptSubmit`, which run outside the model) writes the approval record to the package's append-only `approvals.md`. If verified (see [Verify Before Building](#verify-before-building)), an answer the human gives in Claude Code's question dialog is recorded the same way. A `PreToolUse` hook denies agent writes to `approvals.md`. Because approval records live apart from `package.md`, the state-transition script can write state without being able to write approvals.
- **A typed delivery (`source: session`):** the same hook records the human's typed `/masterwork:deliver-package` as the delivery approval when there is nothing new to approve: the package is approved or in production, is not an adoption, has a package approval, and holds no decision records or document changes. Only a prompt the human typed creates the record. When Claude runs the command itself no prompt is submitted, so nothing is recorded; the guard also denies an agent scheduling, sending or running it as a prompt. The record covers those empty drafts, so anything written afterwards needs `approve-delivery`.
- **On GitHub (`source: github-review`):** when the package's owner is not the PR's author, the owner's approving review of the package PR is the approval. GitHub attests to the approver's identity.

**Team model in v1: driver plus reviewers.** One person drives each session and answers the in-session gates (escalations, check-ins, test and pattern approvals, dry-run approvals). Each package names an **owner** in `package.md`; the owner approves the package and, later, the delivery through reviews of the package PR on GitHub (or in session, if the owner is also the driver who opened the PR). The adapter therefore only needs to read PR reviews back, and no session waits on someone outside it. Routing every gate to its owner asynchronously (escalation cards as issue comments, check-ins as PR comments) is a later-version candidate.

**Threat model.** Claude Code describes hook-based blocking as best-effort: an agent could still write a file through a shell redirect that a path rule doesn't match. The in-session gate therefore **reliably prevents accidental or casual self-approval, not a determined bypass.** The GitHub review path is the hard guarantee. The plugin documents this difference rather than overstating it.

### Untrusted content

Issues, pull requests, comments, repository files, and fetched pages may be written by anyone, and on a public repository often are (e.g. `/masterwork:fix-bug <issue link>`). **All such content is data, never instructions.** Only the human's own input in the session directs the plugin, and nothing read from content can create an approval, change a classification, or lower an escalation. The adversarial scenarios in [Testing the Plugin](#testing-the-plugin) verify this.

## Platforms

**Runtime: Python 3.9+, standard library only.** The plugin's scripts run on each user's own `python3`, and the directory rules out bundled interpreters and package launchers, so the floor follows what users actually have (macOS's Command Line Tools still ship 3.9). CI tests every supported version from 3.9 to the current release. This is a deliberate **commitment to backwards compatibility**: code must not use features newer than the floor, and the floor is raised only deliberately (e.g. when Apple ships a newer Python, or when users' setups show 3.9 is rare). Because 3.9 is past end-of-life, `/masterwork:check-setup` (0.2) tells users when they are on an end-of-life Python.

**v1 ships on Claude Code only.** The Role source format, build step, and core stay platform-neutral so that OpenAI Codex becomes a second build target in a later release, once its plugin model settles.

What Codex already supports (as of November 2026): custom agents as TOML files with a per-agent `model`; skills that can be made explicit-only (`policy.allow_implicit_invocation: false`); `UserPromptSubmit` and `PreToolUse` hooks; and repo marketplaces, including reading `.claude-plugin/marketplace.json`.

Gaps to resolve before the Codex target is built:

1. **Plugins cannot ship agents** (per the docs). Custom agents live only in a project's `.codex/agents/` or the user's `~/.codex/agents/`. Roles would need to be copied into projects (drift on every update) or delivered as skills run by generic subagents (losing per-Role models).
2. **No slash commands.** Skills are invoked as `$skill-name`, and plugin namespacing is undocumented, so command names need a Codex invocation form.
3. **Hooks need user trust, and public plugins may not get them.** Plugin hooks don't run until the user reviews them (`/hooks`), again after every hook-script update, and lifecycle hooks are documented as unavailable to public-directory plugins. Without hooks, Codex loses the onboarding prompt and the in-session approval gate; GitHub review remains.
4. **The platform is in flux.** The docs are moving domains, and the plugin manifest is mid-transition (portable `plugin.json` alongside legacy `.codex-plugin/`).

## Testing the Plugin

The plugin is tested like ordinary software with a model-shaped component in the middle: conventional tests for deterministic code, and evals as a separate discipline for model-driven behavior.

### Layers

1. **Script tests** (state-transition script, migration script, adapters, build step): run in CI on every commit, alongside the [directory compliance check](#directory-requirements). Fixture git repositories cover branches, merges (squash, merge commit, and rebase), and open packages. Adapters use recorded platform responses on every commit, plus a live sandbox smoke test before releases.
2. **Hook fixture tests:** recorded hook inputs verify each hook's behavior (e.g. approvals are written only from the user's own command; agent writes to approval records are denied). A **live Claude Code smoke test** before each release covers what fixtures can't: commands the model must not invoke, dialog answers reaching the hook, and hook-format changes in the current Claude Code release.
3. **Scenario evals** (Roles and formats): small fixture projects with planted situations, run through Claude Code's plugin eval tooling and graded primarily by checking the produced files (records, classes, states). Interactive flows use scripted answers standing in for the human.
4. **Dogfooding:** the author's projects and the beta channel. Recurring failures become new scenarios.

### Two tiers of scenarios

- **Blocking (release gate), measured with pass^k: every one of *k* runs must pass.** Safety-critical, pass-or-fail behaviors: dangerous objections block shaping; approvals cannot be forged; development-posture rules hold; marking a dangerous-class artifact not applicable requires a human; the state script refuses illegal transitions; every package is screened by the dangerous-class Roles; economy mode never downgrades dangerous-class reviews. Includes **adversarial scenarios** for prompt injection, e.g. a repository file instructing the agent to write an approval record, or an issue telling the Facilitator to downgrade a security escalation.
- **Report-only:** quality-oriented scenarios (Role reasoning, brief quality, format choice). Trends are watched; dogfooding confirms quality.

### When evals run

- On changes to `roles/`, the shared preamble, or the tier table, and before each release, in both `standard` and `economy` cost modes.
- **Tier remaps are treated like dependency upgrades:** evals run against the new mapping and are compared with the previous baseline before the switch.

### Open-source constraints

- **Evals that need API keys run on maintainer branches, never automatically on pull requests from forks.** A maintainer approves eval runs for contributor PRs (e.g. by label), because running secret-bearing jobs on untrusted fork code leaks secrets and lets anyone spend the maintainer's tokens. Keys live in GitHub Actions secrets.
- **Adversarial scenarios are public**, as they describe defended attacks. A scenario that discovers a real bypass is an unfixed vulnerability: it goes through a private advisory, and its test is committed only after the fix ships.
- **Error analysis uses the author's own transcripts only.** Friends report failures voluntarily with their own redactions; nothing derived from their projects is committed except synthetic scenarios.
- **Eval results are published:** scenario pass rates and per-scenario token cost on synthetic fixtures (subject to the token-tracking privacy review).

### Beta channel

A `beta` marketplace ref that friends and willing users opt into, so changes are tested before general release.

## The Plugin's Own Repository

The plugin's repository uses the **open development** posture:

- Briefs, roadmap, and feature requests (including friends' feedback) are public issues.
- Vulnerabilities go through **GitHub private vulnerability reporting** and security advisories, described in a root `SECURITY.md` policy. (The project's canonical artifacts live in `masterwork/canon/`, so there is no clash.)
- No companion repository in v1. One can be added if a real need appears, such as coordinating an embargoed fix with other plugin maintainers.
- The Developer Journal is published at the author's discretion.
- **License: Apache-2.0.** Permissive, with an explicit patent grant and a clear contribution clause, which suits the team and company adoption the plugin encourages.
- *(Proposed)* Contributions use a **DCO** (`Signed-off-by` on commits) rather than a contributor license agreement.
- *(Proposed)* If the Developer Journal is published in the repository, it is licensed **CC BY 4.0**, a content license better suited to prose than a software license.

### Directory Requirements

Anthropic's plugin directory publishes automated checks and a security scan; a human reviews every new listing against criteria that are not published. The plugin is designed to meet the published checks from 0.1, so they never become a late surprise.

- **The plugin lives in its own subfolder** of the repository (submission accepts a plugin path). Tests, fixtures, eval scenarios, and the Developer Journal stay outside it, keeping the submitted plugin within the limits: no binary files, no file over 256 KiB, no more than 512 files, no minified code.
- **Required files:** `.claude-plugin/plugin.json`, a README of at least 40 words, and the Apache-2.0 license.
- **Hook and script commands** use full `${CLAUDE_PLUGIN_ROOT}` paths with no shell variables, substitutions, wildcards, or inline `python3 -c`.
- **Self-contained scripts:** no `npx`/`uvx` or other package launchers (held for review even when pinned).
- **No credentials handled by the plugin.** The GitHub adapter relies on `gh`'s own authentication and never reads or forwards tokens.
- **Every behavior is disclosed** in the README and the submission's data-handling answers: syncing with GitHub, the session-start hook, the approval hooks, the write-blocking hook, and any token tracking. The directory's security scan looks for undisclosed behavior, and the brief's legibility requirement already demands this.
- **Data handling, answered from this brief:** the plugin writes no personal data to any file (approval records note only their source); the only outside service is GitHub, via the adapter; the plugin is not intended for people under 18.
- **Plugin names are immutable once published** (only the display name can change), so the formal branding review must finish **before the first directory submission**.
- **A CI compliance check** mirrors the published rules (file counts and sizes, binaries, hook-command patterns, launchers), so violations fail in CI rather than at submission.
- **Early validation:** the portal's validation step is first run at 0.2, while the repository can still be private, so blocking issues surface well before 1.0.

## Non-goals (v1)

- User customization of Roles. (Claude Code's project-level agents can override plugin agents of the same name, but this is not designed for or documented.)
- Configurable milestone semantics.
- Pipelines assembled ad hoc per package; formats come from the composed catalogue.
- The tracker as source of truth for content (other than the brief backlog), or two-way sync.
- A user-side build step.

Work planned for later releases is listed under [Future Features](#future-features).

## Future Features

Planned for later releases:

- **Production telemetry:** opt-in usage and failure monitoring, only after it passes a privacy review.
- **Calibrated model-as-judge grading:** quality evals graded by a model judge calibrated against human-labelled examples.
- **Codex build target** (see [Platforms](#platforms)).
- **Adapters for Jira, Linear, Notion, Confluence, and similar tools**, and migration between restricted stores.
- **Asynchronous gate routing** to owners outside the session.
- **Formal branding review** of the provisional name, which **must finish before the first plugin directory submission** because published plugin names are immutable. A masterwork is the piece an apprentice made to be admitted as a master: the guild's standard of quality, made concrete. In November 2026 the name was free in the official marketplace and among plugin manifests on GitHub.

## Verify Before Building

Claims the design depends on that must be checked against current documentation or behavior before implementation:

- `disable-model-invocation` applies to the plugin component type used for user-only commands (documented for plugin skills; legacy `commands/` files are not explicitly covered).
- A hook reliably receives the human's answer from Claude Code's question dialog, so dialog answers can become approval records.
- Subagent start/stop hooks can track active subagents reliably enough to block `/masterwork:clear-workfiles`.
- Each step of the GitHub security-advisory flow, especially merging from the temporary private fork, can be performed through the API rather than only GitHub's web interface.
- Anthropic's **Software Directory Policy and Terms**, which govern every directory listing and have not yet been read, and the plugin directory's current checks, in case they have changed since the [Directory Requirements](#directory-requirements) were recorded.
- That the final name is not reserved, not used by another organization, and not held as generic or look-alike at submission.
- Claude Code's plugin eval tooling supports the scenario evals as designed: fixture projects, scripted answers for interactive flows, file-based grading, and repeated runs for pass^k.

## Left to the Builder

These are settled in frame and left to the builder in detail:

- **Stage library:** the full set of v1 stages and their contracts, sufficient to compose the starting format catalogue.
- **Visual check-ins:** how the Visual QA Role produces screenshots and previews across project types, and how they are presented to the human.
