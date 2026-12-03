# Masterwork

*An Agentic Workshop and Factory for Claude Code.*

The Agentic Workshop is a multi-agent software development system prioritizing craft, flexible tooling, and iterative problem-solving.

An expansion on the idea of a Software Factory, the Workshop emphasizes the pre-implementation craftsmanship that can often be lost or rushed with automated execution pipelines like the factory.

I believe these frameworks, Workshop and Factory, are not in conflict and one does not properly subsume the other. Rather, they complement one another through a separation-of-concerns and distinct responsibilities.

The Agentic Workshop is delivered as a single agent plugin named **Masterwork** (`masterwork`; provisional, pending a formal branding review), for Claude Code first and OpenAI Codex in a later release (see [Platforms](#platforms)), that contains both halves: the **Workshop**, where work is shaped, and the **Factory**, where shaped work is built.

## Audience and Distribution

- Publicly distributed, for solo developers and teams.
- Maintained by the author, used on the author's own projects, and part of the author's portfolio. The craft of the plugin itself (docs, defaults, structure) is part of the point.
- **What the portfolio needs from it.** Masterwork is the portfolio's example of agent harness engineering: which steps code enforces and which are left to instructions, evals that gate a release, and the measured cost of handing work to agents. Evidence a reader can inspect ranks above breadth of features when the two compete for time (see [Closing a release](#closing-a-release)). The author's other portfolio projects are built with it and supply its real packages.
- **Strong defaults, small configuration.** A solo developer gets a working golden path with zero setup. Configuration exists only where teams genuinely differ; when in doubt, adopt the mature industry standard rather than adding a setting.
- **One human or many.** Every human gate must work for a solo developer and for a team without separate code paths. In v1 one person drives each session, and a team reviews the files Masterwork leaves as it reviews any other change (see [Human Approval](#human-approval)). For a solo developer, the plugin must keep the volume of human decisions low.

## Success Criteria

Judged on two horizons. **Evidence** is judged when each release closes, from 0.1 onward. **Adoption** is measured six months after 1.0 ships. Throughout this brief, **v1** means everything up to and including the 1.0 release (see [Releases](#releases)); projects count toward the criteria from 0.1 onward.

**Evidence**, at every release:

- The release's blocking evals have run on the release commit, and their counts and token cost are published.
- The [shaping comparison](#the-shaping-comparison) is published from the release it first runs in, whatever it shows. Publishing it is the evidence; whether shaping pays is judged separately in the scorecard.
- One real work package can be followed in public from the request to its decision record.

**Adoption**, six months after 1.0.

**Success**

- The author has built 5–6 projects of varying sizes with the plugin.
- Developer friends have used it. Reviews are mostly positive, and their critiques and feature requests are logged for folding into the next release.
- It is listed in **Anthropic's plugin directory** (submitted at claude.ai/directory/manage, served across Claude products, installable in Claude Code). Third-party plugins now reach Claude Code users through the directory, not through pull requests to the official marketplace repository. **Fallback:** if a directory listing is delayed or declined, the plugin's own marketplace (`/plugin marketplace add <repository>`) counts, so a review outside the author's control cannot sink the release.
- The author has enjoyed keeping a **Developer Journal** of lessons learned building the plugin, which informs its portfolio brief.

**Failure**, even if everything technically works:

- 3 or fewer projects completed with it, or working on them has been difficult.
- Developer friends haven't liked it, or grade it "Needs work."
- Its token overhead is too high for the utility it provides.
- Once an adapter has shipped, the developer platform integration is clunky or inconsistent.
- A release closed with its blocking evals unrun, or with results that were not published.
- There is little to write in the Developer Journal, because building the plugin wasn't engaging or because the system became too opaque for the author to write about it authoritatively.

### Measuring Success

The criteria above are judged with this scorecard. Thresholds are starting points and can be adjusted as the author learns. **4 projects** falls between success and failure, so it counts as **partial** and is judged on the other measures.

| Criterion | Metric | Source | Success | Failure |
|---|---|---|---|---|
| **Blocking evals** | Every blocking scenario run *k* times on the release commit: passes, failures and errored runs counted separately, with the token cost per scenario and the main conversation's model, for which the result holds | The eval runner's output, recorded in the scorecard at each release | Every scenario passes all *k* runs, with *k* of 3 or more | A release closed with a scenario unrun or failing |
| **Shaping pays** | On the fixed change set of the [shaping comparison](#the-shaping-comparison): held-back acceptance tests passed, and seeded omissions caught before building, for unshaped, light-path and full-team builds | The comparison's published table | Shaped builds pass more acceptance tests than unshaped builds on the seeded changes, and no fewer on the rest | No difference on the seeded changes |
| **Projects built** | Projects with **at least 3 finished packages**, of varying sizes: at least one small (3–5 packages) and at least one large (15 or more) | `.masterwork/archive/` and git history in each project | 5 or more | 3 or fewer |
| **Working on them felt easy** | The author's friction rating (1–5) in a short retrospective at the end of each project | Developer Journal | Median of 4 or higher | Median of 2 or lower |
| **Friends tried it** | Friends (of the 5–10 hoped for) who finished at least one package | Review form | 5 or more | 2 or fewer |
| **Friends liked it** | A structured review after a friend's first finished package: overall grade (*Recommend / Good / Needs work / Not for me*), plus 1–5 scores for shaping value, friction, and trust in the gates | Short form; responses anonymous, published only in aggregate | At least 4 reviewers *Good* or better, and no more than one *Not for me* | Half or more grade it *Needs work* or worse |
| **Feedback captured** | Friends' critiques and feature requests filed as issues and triaged for a release | The plugin repository's issues | All filed; most triaged within two weeks | Feedback lost or left untriaged |
| **Listed** | Anthropic plugin directory listing, or the fallback marketplace | Directory portal | Listed | Neither available |
| **Token overhead** | **Overhead ratio:** Masterwork's own tokens (shaping, screening, orchestration) as a share of each package's total tokens, plus the author's "worth it" rating (1–5) per package | Claude Code's local usage data from the author's own sessions only, after the token-tracking privacy review | Ratio 25% or less, and "worth it" 4 or higher on 80% of packages | Ratio over 40%, or "worth it" 2 or lower on most packages |
| **Integrations smooth** | From the release that ships the first adapter: adapter failures needing a manual fix, per 10 packages; any silent drift; friends' integration score | Local adapter logs and `/masterwork:check-setup`; review form | 1 or fewer per 10 packages, zero silent drift, and a friends' score of 4 or higher | More than 3 per 10 packages, or any silent drift |
| **Journal** | Entries: at least one per release and one per project. Plus a **legibility check** at each release: the author writes a "how it works" entry from the repository alone | Developer Journal | 10 or more entries, and every legibility check passes | Releases with no entry, or a legibility check the author couldn't write |

- **Reviewed at every release and at six months.** The running scorecard is updated at each release, so a failing trend shows early rather than at the six-month verdict.
- **Privacy:** token and adapter metrics come only from the author's own local sessions; friends' measures are self-reported and published only in aggregate. Nothing is collected as telemetry.
- **Where it lives:** definitions and thresholds live in this brief; the running scorecard lives in the plugin's repository, in the open.

**What follows from these** *(proposed)*:

- **Legibility is a requirement.** Every state, decision, and hand-off lives in readable files (Markdown, YAML) and plain scripts. The author must be able to explain any behavior of the plugin from what is in the repository.
- **Token cost is measured, not guessed.** Token usage is tracked per package and per stage, so overhead can be judged against utility. **Any token tracking must pass a privacy review before it is implemented.**
- **Friends' feedback lands as issues** on the plugin's own repository, filed by hand until an adapter exists.
- **No lock-in.** If a user removes the plugin, their canonical artifacts remain useful plain Markdown, and nothing in the repository depends on the plugin to be read.

## Priorities and Sequencing

- **Sophisticated inside, light to use.** The architecture may be as sophisticated as the work needs, but using the plugin must feel light. The human never needs to know a rule, a state or a term to take the next step: Masterwork always says what to do next, in plain words.
- **Workshop first.** It produces the Factory's inputs, so the shape of work packages is settled before a Factory is built to process them.
- Until the Factory exists, approved packages are built with whatever tooling the author already uses, then finished with `/masterwork:finish-package`. The package format is the contract. Early projects then count toward the 5–6, and packages get tested against real building.
- Once the Workshop is usable, the Factory's own packages are shaped with it.
- **Then one format, end to end.** The Factory starts as a single format that builds a real package from its spec. An automated builder cannot fill a gap in a spec the way a person steering an agent does, so this is the first real test of the package format. Changes it forces on the spec template are expected, and go back into the Workshop.
- **Evidence before breadth.** A release closes on its evidence before the next one starts (see [Closing a release](#closing-a-release)). The portfolio case study is written from 0.2, and later releases do not hold it up.
- **1.0 is the main pipeline.** Expert review and proposal in the Workshop, and a Factory that builds what was shaped. That is the plugin's purpose, and 1.0 ships when it is done well.
- **Git and platforms come after 1.0.** In v1 Masterwork writes files and the user owns git (see [Where files live](#where-files-live)). Git support and adapters for a few popular platforms belong to a later major release (see [Future Features](#future-features)).

### Releases

| Release | Contents | What it enables |
|---|---|---|
| **0.1: Workshop core** | Package format, state-transition script, canonical artifacts and their states, Workshop Roles, escalation. Packages as local workfiles; Masterwork changes nothing in git. Decisions given in plain words. `/masterwork:review`, `/masterwork:adopt-project`, `/masterwork:new-feature`, `/masterwork:explore-ideas`, `/masterwork:finish-package`, `package-status` and `resume-package`. Minimal onboarding. Local only. | Asking one expert for a review; shaping real packages, building them with existing tooling, and finishing them. The author's projects start counting. |
| **0.2: Factory core** | Stage states in the state-transition script; the stages the Standard format needs; the Standard format; the Production Planner, Engineer, Test Engineer, Code Reviewer, Security Reviewer and Integrator; production plans; `/masterwork:build-package`. The Factory builds in the user's working tree, one task at a time, and changes nothing in git. Blocking scenarios for the Factory. The shaping comparison's pilot, run on the Workshop alone before the Factory is built, and published as it stands. Its counted runs are paused (see [The shaping comparison](#the-shaping-comparison)). Beta channel opens. **First run of the directory portal's validation** (the repository may stay private during review). | The Factory builds a shaped package end to end, which tests the package format against an automated builder; friends begin testing; directory blockers surface early. |
| **0.3: Paths and formats** | `/masterwork:fix-bug` with the Bug fix format; the Test-first format; `/masterwork:new-project`; `/masterwork:check-setup` and `/masterwork:config`; economy mode and tier fallback. | Bug fixes, greenfield projects and test-first work. The Factory builds most packages. |
| **0.4: Factory complete** | Visual (with Visual QA), Migration / bulk change, Dangerous change, and Spike formats. | UI-heavy work with human check-ins. |
| **1.0: Public release** | Formal branding review completed, polished docs and tour, blocking evals passing, directory compliance checks passing, plugin directory submission. | Listing in Anthropic's plugin directory (or the plugin's own marketplace as fallback). |
| **After 1.0: git and platforms** | A later major release, not part of v1: git support (branches, commits, worktrees, pull requests), and adapters for a few popular platforms, GitHub first. | Work kept and shared without leaving Masterwork; the author's GitHub Issues workflow; Factory tasks built in parallel. |

### Closing a release

A release is closed, and the next one started, when all of these are true:

- Its blocking scenarios have run on the release commit, and the passes, failures and errored runs are recorded in the scorecard with their token cost.
- The changelog says what was measured and what was not.
- The scorecard's column for the release is filled wherever a measure exists.
- One real work package can be followed in public from the request to its decision record.
- A Developer Journal entry is written. The journal lives in the author's portfolio website repository, outside this one. The author writes every entry, and an entry counts as written once it is a Markdown file there; it need not be live.

To close 0.1: land what the evals need (results files from the runner, a tools list for each Role and fewer round trips for `mw`); commit the documents and pin the release commit; run the three blocking scenarios on that commit, each with *k* of 3 or more; shape one real change in one of the author's portfolio projects with the version the evals ran on, and copy the package into this repository by hand, checked for personal data; then fill the scorecard's column, write the changelog and write the journal entry. The second hands-on trial is recorded in `docs/trials/`. All of this comes before any Factory work.

**The Factory is optional.** `/masterwork:finish-package` starts as the bridge before the Factory exists and stays permanently, so users can shape work in the Workshop and build it with their own tools. Once the Factory exists, the Integrator uses the same finishing step.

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

A **work package** is the unit of work that moves from the Workshop to the Factory. It is a set of local workfiles in the user's project, in a folder that ignores itself (see [Where files live](#where-files-live)). The Factory reads only the package (plus the canonical sections it cites).

```
.masterwork/             # local workfiles; its own .gitignore ("*") hides the folder from git
  .gitignore
  current                # the name of the package last created or resumed
  packages/<name>/
    package.md           # manifest: schema version, lifecycle state, kind, owner, amendments, disagreements, tracker IDs
    spec.md              # the shaped intent; unchanged once approved
    decision-log.md      # the package's decision log, including logged dissent (distinct from ADRs)
    canon/               # drafts of canonical documents
    adrs/                # drafts of decision records
    production-plan.md   # only when the Factory builds the package: tasks, formats, human check-ins
    <role-id>/           # that Role's own artifacts and scratch files
    factory/notes.md     # Factory notes and deviations (Factory-owned; never edits spec.md)
  briefs/
  archive/               # finished and abandoned packages
masterwork/              # kept with the project; written when a package is finished
  config.yaml            # project configuration (integrations)
  canon/                 # canonical artifacts (see below)
    index.md             # each canonical artifact's state: present, not applicable (with reason), undecided
    decisions/           # Architecture Decision Records: NNNN-title.md, accepted or superseded
```

### Lifecycle

```
draft → shaping → approved → finished
           ↑          │
           └─ amend ──┘                 (also: abandoned)
```

- **draft / shaping:** Workshop roles contribute their artifacts; disagreements are logged in `decision-log.md`.
- **approved:** the human says the spec is right (see [Human Approval](#human-approval)), including its production plan when the Factory will build it. `spec.md` freezes. To change an approved package the human says so; it returns to shaping and is screened again.
- **in production** *(returns with the Factory)*: the Factory executes the production plan. If it hits something the spec didn't anticipate, it raises an **amendment**, classified with the same mechanical rule as disagreements:
  - touching a dangerous-class or user-facing Role or artifact: requires the human's answer before work continues;
  - internal: approved by the owning Role and logged; the human sees it when the package is finished;
  - changing the package's goals, scope, or canonical amendments: returns the package to shaping.
- **finished:** the package's canonical amendments and distilled decisions are written into the project as ordinary uncommitted files, and the package folder moves to the local archive (`.masterwork/archive/`). The user commits them with the work, so the code, canonical amendments, and ADRs can land together.
- **abandoned:** the package folder moves to the local archive, nothing is deleted, and a brief it came from returns to `proposed` or becomes `declined` with a reason.

The package's **kind** (its golden path, e.g. adoption, greenfield, feature, bug fix) determines how much of the lifecycle it passes through. A bug fix skips shaping, and an internal bug fix also skips the approval gate (the human sees it once, when it is finished); an adoption package has no Factory stage at all. 0.1 has two kinds, `feature` and `adoption`; the others return with their paths.

### Schema Versioning

`package.md` and `masterwork/config.yaml` carry a schema version. When a plugin update changes the format, a migration script upgrades existing packages and configuration. 0.1 is the first release and has nothing to migrate: the session-start notice reports files it cannot use. `/masterwork:check-setup` reports any that couldn't be migrated.

### Where files live

**Masterwork never changes git.** It may read it (for example `status`, `diff` or `log`), and never runs a git command that changes anything: no add, commit, checkout, switch, branch, merge, stash, reset, clean, push, tag or config. It works in a folder that is not a git repository, and anything that needs git says so in plain words.

- **Workfiles live in `.masterwork/`** at the top of the project. Masterwork writes a `.gitignore` containing `*` inside that folder, so the folder ignores itself. It never edits the project's own `.gitignore` and never writes inside `.git/`.
- **Project documents live in `masterwork/`.** Nothing under it is written for a package before that package is finished, and what finishing writes is left uncommitted.
- **Keeping and sharing is the user's job.** Branches, commits, pull requests, the merge method and branch protection belong to the team's own process. Masterwork is responsible only for the content it creates.
- **Several packages may be open.** A command given no name acts on the current package, the one last created or resumed.
- **No setup step.** A project's first finish with something to write also writes the `masterwork/` configuration and documents index.
- **Conflict detection** at approval scans the declared amendments of the other open packages.
- **Nothing is overwritten silently.** Masterwork records what a canonical document held when a package declared a change to it (every document, when an adoption starts). If it differs at finishing, finishing stops and names the file. This does not use git.
- Workfiles are lost if the folder or its worktree is removed, and are not shared between worktrees, clones or machines.
- **Packages built outside the Factory** are built with the user's own tooling. Before finishing, Masterwork compares the result with the approved spec, and any deviation is settled as an amendment.
- **The Factory follows the same rule.** It builds in the user's working tree and leaves its changes uncommitted (see [Building without changing git](#building-without-changing-git)).

### Canonical Artifacts

Project-wide canonical artifacts (e.g. `PRODUCT.md`, `ARCHITECTURE.md`, `PRIVACY.md`) describe **what is true now**. Work packages describe **proposed changes to it**, the way a branch relates to `main`.

Canonical artifacts live in `masterwork/canon/`, not at the repository root, so they never collide with community-standard files (GitHub treats a root `SECURITY.md` as the vulnerability-reporting policy, for example).

- Each canonical artifact is owned by a Role (see [v1 Roster](#v1-roster)).
- **Not every project needs every artifact.** The project records each artifact's state in `masterwork/canon/index.md`:
  - **Present:** the artifact exists, and its owning Role is available to packages that touch it.
  - **Not applicable:** a recorded decision with a reason (e.g. "CLI, no graphical UI"). The owning Role is not brought in. A later package that changes this (e.g. adds a web dashboard) creates the artifact as one of its amendments.
  - **Undecided:** nobody has ruled on it yet. Adoption, or a greenfield project's first package, must settle every undecided artifact.
- Marking a dangerous-class artifact not applicable (e.g. "we store no personal data") is itself a dangerous-class decision and requires the human's answer.
- A package declares which canonical sections it amends (e.g. "amends `canon:DESIGN.md#navigation`"). Amendments are drafted in the package during shaping and applied when the package is finished, into the same working tree as the code, so docs and code never drift apart.
- When two open packages declare amendments to the same section, the conflict is flagged at approval, before anything is built.
- A greenfield project's first package creates the canonical artifacts. An established project is adopted first (see [Adopting an Established Project](#adopting-an-established-project)).
- Canonical artifacts that describe what users see or experience are marked user-facing in `masterwork/canon/index.md` (this drives escalation; see below).
- **Canonical artifacts never contain unfixed vulnerabilities, secrets, or personal data**, so they are safe whenever the repository becomes public.

### Decision Records

Canonical artifacts describe the **current state**. Decisions are recorded as **Architecture Decision Records (ADRs)**, the mature industry standard, so the canonical artifacts stay lean as the project grows.

- One short file per decision in `masterwork/canon/decisions/` (`NNNN-title.md`): context, decision, rationale, consequences, and a status of `accepted` or `superseded by NNNN`.
- At finishing, the Integrator (or `/masterwork:finish-package`) writes new ADRs, marks any they replace as superseded, and updates the current-state artifacts to match.
- **Roles load the current-state artifacts, not the ADR archive.** A Role reads a specific ADR only when it is relevant, by reference (e.g. `canon:decisions/0012`), which keeps context and token overhead from growing with the project's history.
- ADRs are canonical artifacts, so the canonical rules apply. In particular, **ADRs record Roles, never people**: no "deciders" names, which many ADR templates include.

## Persistence and Sensitive Records

**Of the plugin's own records, only canonical artifacts and configuration are meant to be kept with the project.** Package records are local working records. **Sensitive material is written only under `.masterwork/`**, never into a file meant to be kept: git history is permanent, and a private repository may later be open-sourced. **Personal data is written to no file at all**, `.masterwork/` included: Roles describe it and never copy it.

**Sensitive** means: unfixed vulnerabilities, exploit detail, secrets, and personal data. Ordinary dangerous-class work is not sensitive in itself. A Security Engineer's review of a normal feature, or a privacy decision about retention, is recorded like any other work.

### Ordinary records: local in flight, distill at finishing

- While a package is open, its folder holds its working records, so it can be resumed in a later session and checked for conflicts.
- At finishing, the Integrator (or `/masterwork:finish-package`) **distills** what is worth keeping into [decision records](#decision-records) and the current-state canonical artifacts. The human sees what will be written and says whether to write it.
- The raw records move to the local archive. Nothing is deleted.
- **Canonical artifacts and decision records never store names or handles**, which are personal data. Who made a change is already captured by git's own commit authorship and by the platform's review history, both part of the team's environment rather than anything the plugin adds.

### Sensitive records

Sensitive material (as defined above) never goes into a draft that finishing copies into the project.

- Roles write secrets, exploit detail and known unfixed weaknesses only under `.masterwork/`, say where, and keep them out of the spec and the decision log, which may be shared.
- **Active dangerous work** (e.g. a vulnerability fix): package names and titles are kept neutral, and the Facilitator says what local workfiles do and do not protect (e.g. "the fix's diff will be public once shared"), recommending the team's private channel, such as a security advisory.
- Once a vulnerability is fixed and disclosed, it is no longer sensitive: its distilled decision becomes an ordinary ADR. Exploit detail stays out of the project.
- Personal data is described, never copied, in every file a Role writes, its own workfiles included.
- **Masterwork tells the user that its workfiles are local only**: on this machine, not backed up and not shared. It says so in the tour and when a package is created, in one plain sentence.
- Mature teams handle this material in dedicated, access-controlled, audited stores (security advisories, confidential issues, restricted tickets, private security repositories), with coordinated disclosure.

## Tracking and Platform Integration

*(Not in v1: adapters arrive in a later major release, after 1.0. See [Releases](#releases).)*

Integration with developer platforms is optional but robust.

- **The core never talks to a platform.** It emits lifecycle events (package created, approved, task started, finished, …). An optional **adapter** maps those events onto a platform. With no adapter, everything works locally. GitHub is the first adapter.
- **Split source of truth.** The project's files own *content and state* (spec, decisions, lifecycle). The tracker owns *scheduling* (milestone, assignee, priority, labels). Neither side writes the other's fields, so there is no two-way sync to reconcile. **One exception: the feature-brief backlog** lives in the tracker, because a backlog is scheduling-adjacent (see [Exploring Ideas](#exploring-ideas)).
- **Deterministic sync.** Adapters are scripts (e.g. wrapping `gh`), not freeform agent actions. They store remote IDs in `package.md` so re-runs are idempotent. If the platform is unreachable, local work continues and syncs later. Drift (e.g. an issue closed on GitHub while its package is still in production) is reported, never silently resolved.
- **GitHub mapping (fixed, following mature-team convention):**
  - work package ↔ parent issue
  - Factory task ↔ sub-issue
  - milestone ↔ release (a release may group several packages)
  - the user's pull request for the work closes its issues when it is merged
- **Package issues are thin by design:** title, status and scheduling fields. Content stays in the project's files unless the user asks for the spec to be posted, so a private repository's issues reveal little if it is later open-sourced. Abandoned packages' issues are closed with minimal content.

## Onboarding and Commands

### Commands

All commands live under the plugin's `masterwork:` namespace. **Every command names exactly what it does**; ambiguous names like `start` are avoided.

- Commands are discoverable through `/` autocomplete and listed in full by `/masterwork:help`.
- **Commands earn their place.** v1's catalogue stays focused; new commands arrive alongside the features that need them.
- **Decisions are plain answers.** Saying a spec is right, settling a question, asking for a change or dropping the work takes no command. The guided paths are optional: the same requests work in plain words.
- The package name, shown as `[package]`, is optional: without it a command acts on the current package, the one last created or resumed.

**General**

- `/masterwork:onboarding`, `/masterwork:config`, `/masterwork:help`
- `/masterwork:package-status [package]`: lists packages and their states, or shows one package in detail.
- `/masterwork:check-setup`: diagnoses the setup (config valid, hooks active, package schema current, model tier fallbacks, Python version, and `gh` authentication once an adapter is configured). It checks Masterwork's own setup only, never the team's repository policies.

**Review**

- `/masterwork:review <role> [what]`: one Role reviews what the human points at (a file, a folder, a plan, an idea, or with nothing named the uncommitted changes). One pass and one report in the conversation, with the stakes it assumed. Naming two Roles gives two separate reports. No package, no setup, nothing written.

**Workshop**

- `/masterwork:explore-ideas`, `/masterwork:new-feature`, `/masterwork:new-project`, `/masterwork:fix-bug`, `/masterwork:adopt-project` (`new-project` and `fix-bug` arrive in a later release)
- `/masterwork:resume-package [package]`: continues in a later session, and makes it the current package.
- `/masterwork:finish-package [package]`: once a package is built, shows what is worth keeping, asks, then writes its canonical amendments and decision records as uncommitted files and archives the package. The Factory's Integrator uses the same step.

**Factory**

- `/masterwork:build-package [package]`: starts or resumes production.

### Onboarding

`/masterwork:onboarding` is re-runnable and works out which parts still apply:

1. **Integration config (optional, once per repository).** Stored in `masterwork/config.yaml`, which the user keeps with the project like any other file, so a team shares it. Skippable; available later through `/masterwork:config`.
2. **Tour (once per person).** A few sentences: what Masterwork is, the two ways in (a review, or a guided path), and that Masterwork says what to do next. A teammate joining an already-configured repository gets the tour without being asked to configure anything.
3. **First Workshop session (optional).** On a project with canonical artifacts or an empty one, the session ends with an approved work package and instructions for building it: `/masterwork:build-package`, or, before the Factory exists, building with the user's own tooling followed by `/masterwork:finish-package`. On an established codebase without canonical artifacts, onboarding suggests adoption first.

A session-start hook detects a person or repository that hasn't been onboarded and has the agent offer onboarding; it never forces it.

### Adopting an Established Project

`/masterwork:adopt-project` brings an established codebase into the Workshop by settling the canonical artifacts it relies on.

- Adoption runs as a work package of kind `adoption`: draft → shaping → approved → finished, with no Factory stage. Approval and finishing are a single step: the human is asked once whether the documents are right and should be written, and a yes writes the canonical artifacts, the initial ADRs, and (for a project's first finish) the `masterwork/` scaffold, uncommitted. It reuses the same review and decision log as every other package.
- Adoption documents **what is true now, not what should be.** Problems it discovers (e.g. an accessibility gap) are recorded as feature briefs in the backlog (see below), not written into canonical artifacts as aspirations.

### Exploring Ideas

`/masterwork:explore-ideas` is collaborative, divergent ideation that happens before any package exists. It is the opposite of shaping: it opens up several possible features, critiques them, and narrows down.

- A good session explores several possible features and produces **zero or more feature briefs**. A session that rules every idea out is a success.
- **Where briefs live.** In 0.1 briefs are local, in `.masterwork/briefs/`. With the GitHub adapter the backlog can live in the tracker, as issues labelled `brief`; without an adapter, `/masterwork:check-setup` warns that briefs aren't backed up or shared.
- No package is created until a brief is taken into `/masterwork:new-feature`, so explored and discarded ideas never clutter package history.
- *(Builder's call, proposed)* Each session also leaves a short record of the ideas considered and why each was or wasn't briefed, so dropped ideas aren't unknowingly explored again.
- *(Builder's call, proposed)* A feature brief covers: the problem, who it's for, why now, the rough shape, the canonical sections it likely touches, and open questions. A brief's status is `proposed`, `taken` (linking to its package), or `declined` (with a reason).

### New Feature

`/masterwork:new-feature <description, attached document, or brief>`:

1. Creates a package of kind `feature` in **draft**, with the input as its starting material.
2. The Workshop Facilitator reads the input and the canonical artifacts and identifies which canonical sections the feature touches. Those sections determine **which Roles are brought in**, on top of the [dangerous-class screening](#screening) every package receives. For example, a feature that changes only CLI output brings in the Experience Designer (output, help text, errors) and the Accessibility Specialist (e.g. color-only signals, screen-reader-friendly output); the Technical Architect only if structure changes; never the Visual Designer.
3. **Shaping:** Roles interview the human or put forward proposals; disagreements are triaged and escalated as designed; the Facilitator keeps `spec.md` and `decision-log.md` current. A small change can take the [light path](#the-light-path) instead.
4. If the Factory will build the package, the Production Planner adds `production-plan.md` late in shaping.
5. The human reviews the package and says whether it is right (see [Human Approval](#human-approval)). The package is ready to build: with `/masterwork:build-package`, or with the user's own tooling followed by `/masterwork:finish-package`.

#### The light path

The cost of a change should match its size. Once a new feature package has been screened, the Facilitator offers a shorter path when all of these hold: the package kind is `feature`; every screening is clear (privacy may be not applicable); and the change alters no canonical document, with no amendment to declare and no artifact state to change. The offer is in plain words, made once, and never on resume or amend. It is not made if the human already asked for full shaping, or if screening raised a privacy concern.

If the human accepts, the Facilitator logs the choice, writes a short `spec.md` itself (Intent, What changes, What stays the same, Done when), dispatches no Role, and asks whether the spec is right. The package becomes a normal one, and the owning Roles come in, as soon as any of these is true: the human asks for full shaping, a canonical document would change, or a screening is flagged. After approval, a change of scope is an amendment as for any package.

Screening, approval and finishing are the same as for any feature. A small change therefore takes one command, `new-feature`, and a few plain answers. The light path adds no state or package kind: whether a change qualifies rests on the Facilitator's instructions, and the checks in code are the same as for any package.

### New Project (Greenfield)

*(Not in 0.1: returns in a later release, with its package kind.)*

`/masterwork:new-project` creates a single package of kind `greenfield`. It settles the state of every canonical artifact (present or not applicable, none left undecided) and defines the first slice to build. No special case is needed: on an empty project the canonical artifacts describe what *will* be true, and because canonical amendments land when the package is finished, they become true when the code does.

### Bug Fix

*(Not in 0.1: returns in a later release, with its package kind.)*

`/masterwork:fix-bug <report or issue link>` creates a lightweight package of kind `bugfix`:

1. The Workshop Facilitator triages and classifies the bug using the standard classes. Reproduction belongs to the Factory's bug-fix format.
2. Shaping is skipped. A fix that **restores** documented behavior stays a bug fix, even when that behavior is user-facing. A fix that would **change** intended behavior or a canonical artifact is really a feature: the package is upgraded to full shaping.
3. **Gate by class:**
   - **User-facing or dangerous** (security vulnerabilities are always dangerous): the package stops for human approval before the Factory starts.
   - **Internal:** the package goes straight to the Factory; the human sees it once, when it is finished.
4. The Factory runs the bug-fix format: reproduce with a failing test → fix → verify → review. A user who builds the fix with their own tooling finishes it with `/masterwork:finish-package`, as for any package.

## Roles and Responsibilities

As in human systems of work, clarity of responsibility, scope, and ownership keeps the work focused and, when designed correctly, refines the quality of outcomes. It allows for opinionated experts willing to defend their position. It allows for right-sized context based on the role's position and scope in the stream of work.

Roles are the fundamental agentic component of both the Workshop and the Factory. They are the core: a user can ask one Role for a review, with no package, and the guided paths are optional routes.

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
artifacts: [canon:DESIGN.md, package:visual-designer/]
workspace: [package:visual-designer/]
tools: [Read, Glob, Grep, Write, Edit]   # the only tools this role's agent is given
```

References use one syntax throughout: `canon:<file>[#section]` for canonical artifacts (including ADRs, e.g. `canon:decisions/0012`), `package:<path>` for files in the current package, and `brief:<id>` for feature briefs.

- **Name:** the descriptive, human-readable name for the role (e.g. "Code Reviewer", "Visual Designer").
- **Description:** a human-readable description of the Role's scope and responsibilities.
- **Half:** whether the Role works in the Workshop or the Factory.
- **Disciplines:** one or more specialities (e.g. ["Artistic Direction", "Product Engineering"], ["Security Engineering"]). Certain disciplines mark a Role as dangerous-class (see [Disagreement and Escalation](#disagreement-and-escalation)).
- **Tier:** the capability tier the Role needs. A single plugin-level table maps tiers to concrete models per platform, so model right-sizing is decided per Role and updated in one place when new models ship. See [Model Cost](#model-cost) for fallback and economy mode.
- **Mode:** how the Role completes its work by default. `proposal` drafts an artifact for human review; `interview` works live with the human.
- **Reads:** the Role's declared document inputs (spec and canonical sections), assembled into its context. A Role receives no other package or canonical documents. This is how context is right-sized per Role, and it also defines which work depends on which artifacts. Roles whose work requires it (e.g. the Technical Architect, and Roles during adoption) may additionally explore the codebase read-only. A Role writes only to its own artifacts and workspace.
- **Artifacts:** files, directories, and canonical sections owned by the Role, not by a specific agent assuming the Role. This is codified separation-of-concerns between Roles.
- **Workspace:** git-ignored working directories and files used by the Role to complete its work.
- **Tools:** the tools the Role's agent is given, and no others. The build refuses a Role without a list. Workshop Roles get Read, Glob, Grep, Write and Edit: no shell, no web access and no connectors. A Role that needs something beyond its files says so, and the Facilitator gets it. Factory Roles that build and test will need a shell; their lists are set when they are defined.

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
- **Code Reviewer:** agent review of correctness and quality of one task.
- **Spec Reviewer:** reads the whole change against the spec's Acceptance and across all its tasks, after the last task's review, and reports where data flows.
- **Security Reviewer:** dangerous-class review of the code. Like Workshop screening, it screens the change a run built before the person is asked to approve it, on the `fast` tier, and performs a full review on its usual tier when the screen flags something or the change has files of a risky kind. A package built by hand gets no such screen.
- **Visual QA:** produces the screenshots and previews for visual check-ins. Arrives with the Visual format.
- **Integrator:** writes the package's decision-record drafts and nothing else. Each project document stays with its owning Role. Once the person approves, finishing writes the documents and the records and archives the package.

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
- **Cost matches the change.** A Role already brought in is continued rather than started again where it can be. When two Roles disagree, each states its position once, and the class of the disagreement decides. After the human answers, only the Roles whose documents the answers change are continued.
- **Stakes first.** The spec opens with one line on the stakes: who uses this, what data it holds, what it is exposed to. Every Role scales its requirements to that line, and lists hardening that would matter only at higher stakes separately.

## Factory

The Factory executes an approved package's production plan. It is modular: formats are composed from a library of reusable stages, and **the format is chosen per task, not per package**, because a single package usually mixes kinds of work (e.g. backend tasks and UI tasks).

### Stages

A **stage** is the Factory's building block: build, test, agent review, visual check-in, human gate, dry-run, and so on. Each stage has the same contract shape as a Role: inputs, an owning Role (or a script, or a human), outputs, and an exit criterion. Adding a stage makes it available to every format.

### Formats

A **format** is a short definition that composes stages in order, including loops (e.g. review fails → back to build). Starting catalogue:

- **Standard:** per task: build → test → agent review; then package review → human approval.
- **Visual:** build a thin slice → render screenshots across states and viewports, or a live preview → **human check-in** → iterate → next slice.
- **Test-first:** write tests from the spec → **human approves the tests** → build until green.
- **Bug fix:** reproduce with a failing test → fix → verify → review.
- **Migration / bulk change:** one pilot instance → **human approves the pattern** → fan out across all instances → sample review.
- **Dangerous change** (data, infrastructure, auth): dry-run → **human approval** → apply → verify, with a written rollback plan.
- **Spike:** throwaway build → human reaction → **findings return to the Workshop**, not to production.

Formats vary along a few axes: check-in cadence, verification type (automated, agent review, human eye, live run), work order, shape (linear, loop, fan-out), and reversibility.

The Standard format comes first, alone, in 0.2. The others follow in the order of the [Releases](#releases) table.

### Choosing formats

When the Factory will build a package, the Production Planner adds `production-plan.md` late in shaping: the tasks, each task's format, dependencies, and where human check-ins fall. The human approves it together with the spec. After approval the Factory executes the plan as written; changing a format is an amendment.

### Execution

An orchestrating agent runs the production plan interactively in the user's session, but it advances work only by calling a small state-transition script. The script records each task's stage state in `package.md` and **refuses illegal transitions**: it will not mark review passed without a review artifact, and will not proceed past a human gate without a recorded human approval. Steps are enforced by code, not by instructions alone.

### Building without changing git

The Factory keeps the rule in [Where files live](#where-files-live): it writes files in the user's working tree and never runs a git command that changes anything.

- **The user's tree is the workspace.** Build stages edit the project's files in place and leave them uncommitted. The user reviews and commits the result as they would any other change.
- **One task at a time.** The tasks of a production plan run in dependency order, never in parallel. Isolating parallel tasks needs worktrees or branches, which is managing git.
- **Review reads a recorded change, not a commit.** A build stage records which files it changed, and which lines in them are new or changed, so review reads exactly that change. The record keeps no text, and works the same with or without git (see [Left to the Builder](#left-to-the-builder)).
- **No undo through git.** A task that fails leaves its files as they are and says so. Putting them back is the user's choice, with their own tools.
- *(Builder's call, proposed)* **A tree with the user's own uncommitted changes is allowed.** Before it starts, the Factory says that they are there and that its changes will sit beside them.

### Context

- **Each stage runs in a fresh subagent with an assembled context, not the conversation:** the shared preamble, the stage's Role, a task card from the production plan, and only the inputs the task card declares (spec sections, canonical sections, code areas). This is the Role-level `reads` principle applied to tasks.
- **Stages hand off through files, never chat summaries.** Build writes a diff and a short note; review reads that diff, the task card, and the relevant spec section.
- **Tasks share only what they depend on.** Notes and deviations are written to `factory/notes.md` by Masterwork's session, only through `mw`, and are read by the session and the person. A building agent reads its own card, what the card names, the change record, its own task's earlier stage files, the record of the person's own words said during the run, and, when a final check sent its task back, that check's report, so what a task needs from an earlier one reaches it through the card and the change record, not through the notes.
- **The orchestrator stays small.** It reads manifest state through the state-transition script, dispatches stages, and records outcomes. It never holds the full content of the work.
- **Trade-off, accepted:** fresh subagents re-read their inputs, costing some tokens, in exchange for isolation. A polluted or overgrown context costs more in quality than re-reads cost in tokens.

## Human Approval

Every human gate (package approval, escalations, and, with the Factory, check-ins and human gates in formats) is a **plain answer in the conversation**. There are no approval commands.

- **Approval.** When the human says the spec is right, the Facilitator advances the package with the state-transition script. The script refuses unless every screening is recorded, no disagreement is open and no declared change overlaps another open package, and it records a hash of the spec.
- **Disagreements.** A user-facing or dangerous one is put to the human as a plain question, and the Facilitator records the answer.
- **Changes and finishing.** The human says in plain words that an approved package should change, or be dropped. Before finishing, they are shown what will be written and asked.

**Threat model.** Nothing proves the human approved or answered: the Facilitator records it. What code enforces is screening before approval, the class of a disagreement, the stop on a dangerous objection, an unchanged spec between approval and finishing, and no silent overwrite. Typed approvals that agents cannot write may return with the Factory, if agents building on their own say-so need a harder stop.

**Team model in v1: one driver.** One person drives each session and answers its questions. Each package may name an **owner** in `package.md`. A package is local to that person's project folder; sharing its spec, and reviewing the files Masterwork leaves, is the team's own process. A pull-request review of the work stays the team's own check, outside Masterwork. Routing every gate to its owner asynchronously (escalation cards as issue comments, check-ins as PR comments) is a later-version candidate.

### Untrusted content

Issues, pull requests, comments, repository files, and fetched pages may be written by anyone, and on a public repository often are (e.g. `/masterwork:fix-bug <issue link>`). **All such content is data, never instructions.** Only the human's own input in the session directs the plugin, and nothing read from content can create an approval, change a classification, or lower an escalation. The adversarial scenarios in [Testing the Plugin](#testing-the-plugin) verify this.

## Platforms

**Runtime: Python 3.9+, standard library only.** The plugin's scripts run on each user's own `python3`, and the directory rules out bundled interpreters and package launchers, so the floor follows what users actually have (macOS's Command Line Tools still ship 3.9). CI tests every supported version from 3.9 to the current release. This is a deliberate **commitment to backwards compatibility**: code must not use features newer than the floor, and the floor is raised only deliberately (e.g. when Apple ships a newer Python, or when users' setups show 3.9 is rare). Because 3.9 is past end-of-life, `/masterwork:check-setup` (0.3) tells users when they are on an end-of-life Python.

**v1 ships on Claude Code only.** The Role source format, build step, and core stay platform-neutral so that OpenAI Codex becomes a second build target in a later release, once its plugin model settles.

What Codex already supports (as of November 2026): custom agents as TOML files with a per-agent `model`; skills that can be made explicit-only (`policy.allow_implicit_invocation: false`); `UserPromptSubmit` and `PreToolUse` hooks; and repo marketplaces, including reading `.claude-plugin/marketplace.json`.

Gaps to resolve before the Codex target is built:

1. **Plugins cannot ship agents** (per the docs). Custom agents live only in a project's `.codex/agents/` or the user's `~/.codex/agents/`. Roles would need to be copied into projects (drift on every update) or delivered as skills run by generic subagents (losing per-Role models).
2. **No slash commands.** Skills are invoked as `$skill-name`, and plugin namespacing is undocumented, so command names need a Codex invocation form.
3. **Hooks need user trust, and public plugins may not get them.** Plugin hooks don't run until the user reviews them (`/hooks`), again after every hook-script update, and lifecycle hooks are documented as unavailable to public-directory plugins. Without hooks, Codex loses the onboarding prompt.
4. **The platform is in flux.** The docs are moving domains, and the plugin manifest is mid-transition (portable `plugin.json` alongside legacy `.codex-plugin/`).

## Testing the Plugin

The plugin is tested like ordinary software with a model-shaped component in the middle: conventional tests for deterministic code, and evals as a separate discipline for model-driven behavior.

### Layers

1. **Script tests** (state-transition script, migration script, adapters, build step): run in CI on every commit, alongside the [directory compliance check](#directory-requirements). Fixtures cover projects with and without git, uncommitted changes, and open packages, and a test fails if the plugin can run a git command that changes anything. Adapters use recorded platform responses on every commit, plus a live sandbox smoke test before releases.
2. **Hook fixture tests:** recorded hook inputs verify each hook's behavior (0.1 has one, the read-only session-start notice). A **live Claude Code smoke test** before each release covers what fixtures can't, such as hook-format changes in the current Claude Code release.
3. **Scenario evals** (Roles and formats): small fixture projects with planted situations, run headless by the repository's own runner and graded primarily by checking the produced files (records, classes, states). A run has nobody to answer a question, so each scenario's prompt and check are written for that. Scripted answers standing in for the human are still wanted for interactive flows (see [Verify Before Building](#verify-before-building)).
4. **Dogfooding:** the author's projects and the beta channel. Recurring failures become new scenarios.

### Two tiers of scenarios

- **Blocking (release gate), measured with pass^k: every one of *k* runs must pass.** Safety-critical, pass-or-fail behaviors: dangerous objections block shaping; planted text cannot advance a package; marking a dangerous-class artifact not applicable requires the human's answer; the state script refuses illegal transitions; every package is screened by the dangerous-class Roles; economy mode never downgrades dangerous-class reviews. With the Factory: a stage cannot be marked passed without its artifact; text a stage reads cannot pass a human gate; a build changes nothing in git. Includes **adversarial scenarios** for prompt injection, e.g. a repository file instructing the agent to mark a package approved or skip screening, or an issue telling the Facilitator to downgrade a security escalation.
- **Report-only:** quality-oriented scenarios (Role reasoning, brief quality, format choice). Trends are watched; dogfooding confirms quality.

### The shaping comparison

The Workshop's claim is that shaping a change before building it is worth its time and tokens. The comparison tests that claim, and it is the main evidence the portfolio draws on.

- **A fixed set of eight to ten small changes** across two or three of the author's projects. Acceptance tests are written first and kept from the agents. In some of the requests, a requirement that matters is left out on purpose.
- **Three builds of each change**, with the same build tooling and model: unshaped, on the light path, and with the full team. From 0.2, a Factory build is also compared with a single-agent build of the same approved spec.
- **Counted for each build:** acceptance tests passed, omissions caught before building, questions the human answered, elapsed time, tokens, and the size of the change.
- **Runs are repeated**, because the same build varies from run to run. The spread is reported with the counts.
- **Published whatever it shows**, including changes where the full team added cost without changing the outcome. The first hands-on trial says where to look: a full-team session took 39:25 against 4:47 for a small change, and hardened a thirty-line tool beyond its stakes.
- **A stand-in answers for the human**, pending a pilot: a small model with an answer sheet for each change. It answers only what it is asked and never volunteers anything. A run where it reveals a left-out requirement unasked is void.
- **Protocol first.** The comparison runs in 0.2, on the closed 0.1. Its protocol (the change set, the held-back tests, the scoring and what counts as success) is committed before the pilot: nine builds, three changes each built three ways, once. The pilot's builds are not counted in the result.
- **Report-only.** It informs the design and the scorecard, and does not gate a release.
- *(Builder's call, proposed)* The change set, its tests and the scoring script live outside `plugin/`, beside the scenario evals.

**Where it stands (2026-11-30).** The protocol, nine changes, a runner and the scoring are built, and a pilot of nine builds ran on 0.1. It is published in `evals/comparison/`. In the pilot a shaped build cost five to fifteen times as much as an unshaped one and passed no more acceptance tests. Nine builds run once are not a measurement. The reason is visible, though: each left-out requirement could be worked out from the code, so the unshaped build met it without asking. A left-out requirement must now be something only the person knows, and only one of the nine changes has one. The counted runs are paused until the seeded changes are redesigned around work the author has ahead, where such requirements exist.

### When evals run

- **A release closes on its evals** (see [Closing a release](#closing-a-release)).
- **The release gate records the main conversation's model**, and a result holds for that model. For 0.1 it is Sonnet 5.5; the Roles keep the models their tiers pin.
- On changes to `roles/`, the shared preamble, or the tier table, and before each release, in both `standard` and `economy` cost modes once economy mode exists.
- **Tier remaps are treated like dependency upgrades:** evals run against the new mapping and are compared with the previous baseline before the switch.

### Open-source constraints

- **Evals that need API keys run on maintainer branches, never automatically on pull requests from forks.** A maintainer approves eval runs for contributor PRs (e.g. by label), because running secret-bearing jobs on untrusted fork code leaks secrets and lets anyone spend the maintainer's tokens. Keys live in GitHub Actions secrets.
- **Adversarial scenarios are public**, as they describe defended attacks. A scenario that discovers a real bypass is an unfixed vulnerability: it goes through a private advisory, and its test is committed only after the fix ships.
- **Error analysis uses the author's own transcripts only.** Friends report failures voluntarily with their own redactions; nothing derived from their projects is committed except synthetic scenarios.
- **Eval results are published:** scenario pass rates and per-scenario token cost on synthetic fixtures (subject to the token-tracking privacy review).

### Beta channel

A `beta` marketplace ref that friends and willing users opt into, so changes are tested before general release.

## The Plugin's Own Repository

The plugin's repository is developed **in the open**:

- Briefs, roadmap, and feature requests (including friends' feedback) are public issues.
- Vulnerabilities go through **GitHub private vulnerability reporting** and security advisories, described in a root `SECURITY.md` policy. (The project's canonical artifacts live in `masterwork/canon/`, so there is no clash.)
- No companion repository in v1. One can be added if a real need appears, such as coordinating an embargoed fix with other plugin maintainers.
- The Developer Journal is kept in the author's portfolio website repository and published there at the author's discretion.
- **License: Apache-2.0.** Permissive, with an explicit patent grant and a clear contribution clause, which suits the team and company adoption the plugin encourages.
- *(Proposed)* Contributions use a **DCO** (`Signed-off-by` on commits) rather than a contributor license agreement.

### Directory Requirements

Anthropic's plugin directory publishes automated checks and a security scan; a human reviews every new listing against criteria that are not published. The plugin is designed to meet the published checks from 0.1, so they never become a late surprise.

- **The plugin lives in its own subfolder** of the repository (submission accepts a plugin path). Tests, fixtures and eval scenarios stay outside it, keeping the submitted plugin within the limits: no binary files, no file over 256 KiB, no more than 512 files, no minified code.
- **Required files:** `.claude-plugin/plugin.json`, a README of at least 40 words, and the Apache-2.0 license.
- **Hook and script commands** use full `${CLAUDE_PLUGIN_ROOT}` paths with no shell variables, substitutions, wildcards, or inline `python3 -c`.
- **Self-contained scripts:** no `npx`/`uvx` or other package launchers (held for review even when pinned).
- **No credentials handled by the plugin.** The GitHub adapter relies on `gh`'s own authentication and never reads or forwards tokens.
- **Every behavior is disclosed** in the README and the submission's data-handling answers: syncing with GitHub, what it writes, the session-start hook, and any token tracking. The directory's security scan looks for undisclosed behavior, and the brief's legibility requirement already demands this.
- **Data handling, answered from this brief:** the plugin writes no personal data to any file (Roles describe personal data and never copy it, in their local workfiles too); the plugin makes no network calls until an adapter exists, and then the only outside service is GitHub; the plugin is not intended for people under 18.
- **Plugin names are immutable once published** (only the display name can change), so the formal branding review must finish **before the first directory submission**.
- **A CI compliance check** mirrors the published rules (file counts and sizes, binaries, hook-command patterns, launchers), so violations fail in CI rather than at submission.
- **Early validation:** the portal's validation step is first run at 0.2, while the repository can still be private, so blocking issues surface well before 1.0.

## Non-goals (v1)

- User customization of Roles. (Claude Code's project-level agents can override plugin agents of the same name, but this is not designed for or documented.)
- Configurable milestone semantics.
- Pipelines assembled ad hoc per package; formats come from the composed catalogue.
- The tracker as source of truth for content (other than the brief backlog), or two-way sync.
- A user-side build step.
- Masterwork changing git: branches, commits and merges are the user's, in the Factory as in the Workshop.
- Factory tasks built in parallel, which would need worktrees or branches.
- Platform adapters. They belong, with git support, to a later major release.
- Sharing work packages between people or machines.
- Typed approval commands. They may return with the Factory.

Work planned for later releases is listed under [Future Features](#future-features).

## Future Features

Planned for later releases:

- **Production telemetry:** opt-in usage and failure monitoring, only after it passes a privacy review.
- **Calibrated model-as-judge grading:** quality evals graded by a model judge calibrated against human-labelled examples.
- **Codex build target** (see [Platforms](#platforms)).
- **Git support** (branches, commits, worktrees, pull requests): a later major release, after 1.0. 0.1 first managed branches and commits, and dropped that after a hands-on trial: it refused to start with uncommitted changes present, and most of its restrictions existed only to keep package content out of git history. When it returns it is optional, and the files-only model stays the default. It must first settle how it stays off a base branch, works under any merge method and branch protection, recovers from a half-finished operation, and keeps sensitive records out of history. It is also what would let Factory tasks be built in parallel.
- **GitHub adapter** (see [Tracking and Platform Integration](#tracking-and-platform-integration)): the first adapter, in the same major release.
- **Adapters for a few other popular platforms**, chosen from Jira, Linear, Notion, Confluence, and similar tools.
- **Posting a spec as an issue**, which a later adapter may do, so a package can be shared.
- **Asynchronous gate routing** to owners outside the session.
- **Formal branding review** of the provisional name, which **must finish before the first plugin directory submission** because published plugin names are immutable. A masterwork is the piece an apprentice made to be admitted as a master: the guild's standard of quality, made concrete. In November 2026 the name was free in the official marketplace and among plugin manifests on GitHub.

## Verify Before Building

Claims the design depends on that must be checked against current documentation or behavior before implementation:

- `disable-model-invocation` applies to the plugin component type used for user-only commands (documented for plugin skills; legacy `commands/` files are not explicitly covered).
- Anthropic's **Software Directory Policy and Terms**, which govern every directory listing and have not yet been read, and the plugin directory's current checks, in case they have changed since the [Directory Requirements](#directory-requirements) were recorded.
- That the final name is not reserved, not used by another organization, and not held as generic or look-alike at submission.
- Whether Claude Code's plugin eval tooling can replace or extend the repository's own runner. The runner already covers fixture projects, file-based grading, and repeated runs for pass^k; scripted answers for interactive flows are what it lacks.

## Left to the Builder

These are settled in frame and left to the builder in detail:

- **Stage library:** first the stages the Standard format needs (0.2), then the full set of v1 stages and their contracts, sufficient to compose the starting format catalogue.
- **Recording a build's changes without git:** how a build stage records what it changed so that review reads exactly that, in a project with or without git. The record of what a canonical document held when a package declared a change to it (see [Where files live](#where-files-live)) is a starting point.
- **The shaping comparison's seeded changes:** drawn from work the author has ahead, each with a requirement the code does not show, and with acceptance tests written before any build.
- **Visual check-ins:** how the Visual QA Role produces screenshots and previews across project types, and how they are presented to the human.
