# Masterwork

Masterwork is a Claude Code plugin that works as an Agentic Workshop and Factory. In the Workshop, expert Roles review your work, or shape a change with you before you build it. It writes files and never changes git: keeping and sharing them is yours.

Version 0.1 provides the Workshop core: the plugin manifest, the Workshop Roles, the `mw` script that keeps the state of your work, the commands below, and the one hook described below. There is no Factory yet: you build with your own tools.

## What comes next

Masterwork 1.0 is two things: expert review and proposal, which this version provides, and a Factory that builds what was shaped, which starts in 0.2. The Factory will build in your working tree and, like the rest of Masterwork, change nothing in git. Git support, and adapters for platforms such as GitHub, are planned for a later major release after 1.0. The plan by release is in the README of the plugin's repository.

## Quick start

You need Claude Code, and Python 3.9 or later on your path as `python3`. Git is optional: Masterwork reads a repository where there is one.

Install from this repository's marketplace, inside Claude Code:

```
/plugin marketplace add edward-sf/Masterwork
/plugin install masterwork@masterwork
```

Then restart Claude Code, or run `/reload-plugins`.

Open your project, then:

1. Type `/masterwork:onboarding` for a short tour.
2. Pick a way in. Ask one expert for a review ("ask security to review this", or `/masterwork:review security`), which needs no setup. Or take a guided path: `/masterwork:adopt-project` for code you already have, `/masterwork:new-feature <what you want to build>` for something new, or `/masterwork:explore-ideas`.
3. Answer in plain words. Masterwork says what to do next. For a small feature, where nothing risky turns up and your project documents stay as they are, it offers to write a short spec itself instead of bringing in the full team. When the spec is ready it asks whether it is right.
4. For a feature, build it however you like and say when it is done. Masterwork shows what it would write into your project, asks first, and leaves those files uncommitted for you to keep or share. An adoption has nothing to build: it asks once whether the documents are right and should be written.

The first command that uses the Facilitator guide, such as `new-feature` or `adopt-project`, asks your permission to read it, unless your permission settings already allow that. The guide is the plugin's own file, `facilitator/FACILITATOR.md`, in the plugin's folder and so outside your project. If it cannot be read, Claude is told to stop rather than carry on without it.

## Commands

All commands live under `masterwork:`. None is needed to answer a question or to approve something: say it in your own words.

| Command | What it does |
| --- | --- |
| `/masterwork:onboarding` | What Masterwork is and how to start. |
| `/masterwork:help` | Lists these commands. |
| `/masterwork:review <role> [what]` | One expert review: product, architecture, security, privacy, experience, design or accessibility. With nothing named, it reviews your uncommitted changes, or asks what to look at. One pass, one report, nothing written. |
| `/masterwork:new-feature <description, document path, or brief id>` | Shapes a feature before you build it. |
| `/masterwork:adopt-project` | Writes the project documents for code you already have, without changing the code. |
| `/masterwork:explore-ideas [theme]` | Thinks through possible features and keeps the good ones. |
| `/masterwork:package-status [package-name]` | Shows where your work stands. |
| `/masterwork:resume-package [package-name]` | Picks up where you left off. |
| `/masterwork:finish-package [package-name]` | Once it is built, writes what is worth keeping into your project. |

A "package" is one piece of work. The name is optional: without it, a command means the one you last started or picked up.

There is no setup command. Masterwork's project documents appear the first time you finish a piece of work that has something to write.

## Disclosures

Masterwork itself makes no network calls in 0.1. It handles no credentials. The commands and Roles run inside your Claude Code session, so what they read is handled like anything else in that session. Roles have no web access. When one needs a page from outside, the Facilitator (in a one-Role review, your main conversation) is told to ask you before fetching it. That is an instruction: no code checks it.

### What Masterwork writes

- `.masterwork/` at the top of your project, for local workfiles: each package (its spec, decision log, drafts and the Roles' notes), briefs, exploration records, and finished and abandoned packages under `archive/`. It holds a `.gitignore` containing `*`, so the folder ignores itself. The project's top is the top of the git repository; outside git, it is the nearest folder that already holds Masterwork's files, otherwise the folder you are in.
- `masterwork/` when you finish a package, and not before: the project documents the package drafted (a draft replaces the whole document), new decision records, an updated status in any record they supersede and, on the first finish that writes something, `masterwork/config.yaml` and the documents index. These are ordinary uncommitted files. Finishing writes only real files inside the project and refuses symbolic links.
- `~/.masterwork/onboarded`, the tour marker, outside your project.
- Python may also save its usual bytecode cache of the plugin's scripts.

Masterwork never changes git. It runs no git command that changes anything, never edits your project's `.gitignore`, and writes no file of its own inside `.git/`. Its script reads git with `rev-parse`, `status`, `diff`, `log` and `ls-files` only, and refuses any other command before git is started. The Facilitator may read git too, and is told never to change it. It also works in a folder that is not a git repository.

Each Role subagent has a fixed list of tools: Read, Glob, Grep, Write and Edit. It has no shell, so it runs no command, `git` included, and it has no web access or connectors. The list does not limit which files it can read or write.

Roles are told to write secrets, exploit detail and known unfixed weaknesses only under `.masterwork/`, to say where, and to keep them out of anything that finishing copies into your project. They are told never to copy personal data into any file, `.masterwork/` included: they describe it and say where it is.

### When finishing fails

Finishing either writes every file and archives the package, or puts back what it wrote (old contents restored, new files removed) and leaves the package open, so you can ask again. Folders it made may remain, empty. If a file cannot be put back, the error names it. Nothing is put back if the process is killed outright, so look at `git status` or the files after an interrupted run.

### What `mw` checks

The `mw` command-line tool (`scripts/mw.py`) is run by the commands above. These rules are enforced in its code:

1. **Screening before approval.** The Security Engineer, and the Privacy Engineer where it applies, must have screened a package before it can be approved, with anything flagged reviewed in full. Approval is also refused while a disagreement is open, while another open package declares a change to the same part of a document and, for an adoption, while any document is undecided.
2. **The class of a disagreement** (internal, user-facing or dangerous) is computed from the Roles and documents involved.
3. **The stop on a dangerous objection.** While one is open, `mw` refuses to change a document's state, declare a change or advance the package. SECURITY.md or PRIVACY.md cannot be newly left out without a recorded answer.
4. **An unchanged spec.** Approval records a SHA-256 of `spec.md`. A spec changed afterwards cannot be finished until it is approved again.
5. **No silent overwrite.** `mw` records what a project document held when a package declared a change to it (every document, when an adoption starts). If the file differs at finishing, because you or another package changed it, finishing refuses and names it. A draft with no such starting point may only create a document.

Everything else, including when to ask you and what to ask, rests on instructions to the Facilitator and the Roles.

### Known limits

- Nothing proves the human approved or answered. The Facilitator records it, by running `mw`.
- `mw` acts on what the Facilitator records. A disagreement stops nothing until the Facilitator records it, and its class is computed from the Roles and documents the Facilitator names. `package.md` is an ordinary file: Claude is told never to edit it, and no code stops an edit.
- Approval fixes the spec, not the drafts. A draft of a project document or decision record can change between approval and finishing. Claude is told to show you what will be written and ask first; no code checks that.
- Before SECURITY.md or PRIVACY.md is left out, `mw` checks that an answer was recorded, not what it says.
- Editing `masterwork/canon/index.md` directly to leave one of them out is not caught: `mw` checks the changes a package drafts against that file. A privacy document left out that way also switches privacy screening off for later packages.
- After finishing refuses over a changed document, `mw canon baseline` accepts whatever the file holds now. Claude is told to run it only after the draft was redone and you saw it; no code checks that.
- Workfiles are lost if the folder or its worktree is removed, or with `git clean -x`. They are not shared between worktrees, clones or machines. Keeping and sharing them is up to you.
- A `.masterwork/.gitignore` that already exists is left alone. If it lacks the `*` rule, workfiles show in `git status`, so check before committing. Masterwork does not create a package in, or finish one from, a `.masterwork` that is a symbolic link: it asks for a real folder. Briefs and exploration records are still written through such a link.
- The git rule covers Masterwork's script and instructions. Only the script's use of git is enforced by code. If you ask Claude to commit, that is your request.
- Keeping sensitive material under `.masterwork/`, never copying personal data into a file, and the rules that keep sessions short (continuing a Role instead of starting it again, one round of disagreement, matching rigor to the stakes), are instructions. No code checks them.

### Hooks

Masterwork declares one hook, a session-start notice on `SessionStart`: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/hook_session.py"`. It is read-only, makes no network call, uses only the Python standard library and runs your local `git` to read.

It reads the session's working directory and asks git for the top of the repository; outside git it looks in that folder and its parents for `.masterwork/` or `masterwork/config.yaml`. It checks whether `masterwork/config.yaml` and `~/.masterwork/onboarded` exist and which packages are open under `.masterwork/packages/`. When there is no setup, it counts files to tell whether the codebase is established: the tracked files in git, or else it walks the folder, skipping hidden folders, until it has counted six. When `masterwork/config.yaml` exists, it also reads that file, `masterwork/canon/index.md` and each open package's `package.md` to check their schema versions.

It adds a short notice to the session:

- with no setup (no configuration file and no open package), it suggests `/masterwork:onboarding`, and also `/masterwork:adopt-project` if there are more than 5 files;
- with a setup but no tour taken, it suggests `/masterwork:onboarding`;
- with a package open, it names the open packages (their folder names only) so Claude can tell you work is in progress and that you can say "carry on";
- if a schema version is missing or newer than the plugin supports, an open package was written by an older Masterwork, or the check fails, it reports that.

Otherwise it is silent. If `python3` is missing or the notice fails, the session carries on without it.

## License

Apache-2.0. See `LICENSE`.
