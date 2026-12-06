# Masterwork

Masterwork is a Claude Code plugin that works as an Agentic Workshop and Factory. In the Workshop, expert Roles review your work, or shape a change with you before you build it. It writes files and never changes git: keeping and sharing them is yours.

This version provides the Workshop core and the Factory core: the plugin manifest, the Workshop and Factory Roles, the `mw` script that keeps the state of your work, the commands below, and the two hooks described below. In the Factory, `/masterwork:build-package` builds a plan you agreed, task by task, then checks the whole change, asks you once to approve it, and writes the project documents and decision records. Live runs have tested it in set scenarios, not on real projects (see Known limits). You can still build with your own tools and finish with `/masterwork:finish-package`.

## What comes next

Masterwork 1.0 is two things: expert review and proposal, and a Factory that builds what was shaped. This version has the Factory's first format: it builds an agreed plan task by task in your working tree, checks the whole change, and finishes the work once you approve it. Its script changes nothing in git. Not built yet: the other formats, and git support. Git support, and adapters for platforms such as GitHub, are planned for a later major release after 1.0. The plan by release is in the README of the plugin's repository.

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
| `/masterwork:build-package [package-name]` | Builds a plan you agreed, task by task: a fresh Role for each of build, test and review. Then it checks the whole change, asks you once to approve it, and writes the project documents and decision records. It tells you first what it will run, changes files in your project, and leaves them uncommitted. |
| `/masterwork:finish-package [package-name]` | Once you have built it yourself, writes what is worth keeping into your project. |

A "package" is one piece of work. The name is optional: without it, a command means the one you last started or picked up.

There is no setup command. Masterwork's project documents appear the first time you finish a piece of work that has something to write.

## Disclosures

Masterwork's own code makes no network calls. It handles no credentials. The commands and Roles run inside your Claude Code session, so what they read is handled like anything else in that session. No Role has a web tool. The Engineer and the Test Engineer have a shell to run your project's own commands, and a command can use the network as it would in your own shell. When a Role needs a page from outside, the Facilitator (in a one-Role review, your main conversation) is told to ask you before fetching it. That is an instruction: no code checks it.

### What Masterwork writes

- `.masterwork/` at the top of your project, for local workfiles: each package (its spec, decision log, drafts and the Roles' notes), briefs, exploration records, and finished and abandoned packages under `archive/`. Masterwork never deletes them: what you typed in answer to the Roles stays in a package's files, and finished and abandoned packages stay under `archive/` until you delete them. It holds a `.gitignore` containing `*`, so the folder ignores itself. The project's top is the top of the git repository; outside git, it is the nearest folder that already holds Masterwork's files, otherwise the folder you are in.
- A package that is built from a plan also holds `.masterwork/packages/<name>/factory/`: for each task, its card, a short report from each Role, and records of what changed. A notes file written through `mw` is there too. They stay with the package, are archived when it is finished, and Masterwork never deletes them.
- If you ask Masterwork to pass your own words on to the Roles, or say that some data is made up, `mw` keeps your words whole in one record there, `factory/package/said-<step>.json`, and nowhere else. The Roles that build, test and review, the Spec Reviewer and the Privacy Engineer read it, so your words go to the model. Taking them back stops them being passed on. It deletes nothing: the earlier copies stay, are archived with the package, and you may delete them between steps. Leave out names and contact details of real people. `mw` refuses an email address, except at a reserved example domain.
- `masterwork/` when you finish a package, and not before: the project documents the package drafted (a draft replaces the whole document), new decision records, an updated status in any record they supersede and, on the first finish that writes something, `masterwork/config.yaml` and the documents index. These are ordinary uncommitted files. Finishing writes only real files inside the project and refuses symbolic links.
- `~/.masterwork/onboarded`, the tour marker, outside your project.
- Python may also save its usual bytecode cache of the plugin's scripts.

Masterwork never changes git. It runs no git command that changes anything, never edits your project's `.gitignore`, and writes no file of its own inside `.git/`. Its script reads git with `rev-parse`, `status`, `diff`, `log` and `ls-files`, and with one fixed form of `var` that gives the name git would put on your next commit. It holds that name in memory while it checks drafts, and never writes, logs or prints it. It refuses any other command, or any other form of `var`, before git is started. The Facilitator may read git too, and is told never to change it. It also works in a folder that is not a git repository.

Claude Code keeps its own history of each session on your machine, for 30 days by default (its setting `cleanupPeriodDays` changes that), and it may include what a Role's commands printed. Claude Code's documentation does not say whether it does, and it was read, not tested.

Each Role subagent has a fixed list of tools. Twelve have Read, Glob, Grep, Write and Edit: they have no shell, so they run no command, `git` included. Two, the Engineer and the Test Engineer, also have a shell. They are meant to run only when `/masterwork:build-package` gives them a task, and then they run your project's own build and test commands with your own access to your machine. The Roles that read the whole change at the end, the Spec Reviewer, the Security Reviewer and the Integrator, have no shell. No Role has web access or connectors. The list of tools does not limit which files a Role can read or write, and Masterwork cannot limit which commands the two with a shell run: only their instructions, a hook that refuses a few plain forms (see Hooks), your own Claude Code settings and `mw`'s checks afterwards stand in the way (see Known limits).

Roles are told to write secrets, exploit detail and known unfixed weaknesses only under `.masterwork/`, to say where, and to keep them out of anything that finishing copies into your project. They are told never to copy personal data into any file, `.masterwork/` included: they describe it and say where it is. They are told to refer to your words by number and never to quote them.

### When finishing fails

Finishing either writes every file and archives the package, or puts back what it wrote (old contents restored, new files removed) and leaves the package open, so you can ask again. Folders it made may remain, empty. If a file cannot be put back, the error names it. Nothing is put back if the process is killed outright, so look at `git status` or the files after an interrupted run.

### What `mw` looks at while a build runs

While a plan is built, `mw` takes records so that it can tell afterwards what changed. It stores no file contents: only paths, kinds, hashes, line numbers and the fingerprints below, in `.masterwork/packages/<name>/factory/`.

- It hashes the files under each task's listed paths, the agent settings files (`.claude`, `.mcp.json`, `CLAUDE.md`, `CLAUDE.local.md` and `AGENTS.md`) and, where there is git, the files git lists as changed. It runs `git status`, `git rev-parse` and `git ls-files` to do so, read-only as before.
- For each line of those files it keeps a short fingerprint, a keyed hash of the line, not the line itself. A record can then say which lines are new or changed. A fingerprint cannot be turned back into text. While the work is open, someone who can read your files, the key in `.masterwork/packages/<name>/package.md` included, could use the fingerprints to check a guess at a line, one since deleted too. The key is removed when the package is finished or abandoned, and kept if you change what was agreed. Files that hold data, logs or secrets (names ending `.csv`, `.log`, `.env` and the like) get no fingerprints. Settings files such as JSON, YAML and XML do. The whole-file hashes have no key, and stay.
- It hashes Masterwork's own working folder for the package, to notice if it changed while a Role ran.
- It reads git's own settings files (the repository's config, hooks folder, exclude, attributes and sparse-checkout files) and hashes them, to notice if they changed between steps. It never prints them. When git's folder is outside your project, as in a worktree, these are the one place `mw` opens files outside your project, as regular files only, with no link followed.

### What `mw` prints

Claude runs `mw` for you, so you may never read its output. This is what it promises if you do.

- It prints plain text, one fact to a line. It never asks a question and never waits for you.
- A character that could colour text or redraw a line is not printed. It shows as its code point in square brackets, such as `[U+001B]`.
- Everything goes to standard output, refusals and errors included. Nothing goes to standard error.
- There is no machine-readable mode. Only the exit code is meant for a script. The words of a message can change from one release to the next, and the plugin's own instructions change with them.
- Exit code 0: it did what you asked, or showed what you asked to see. `--help` and `mw production status` always end with 0.
- Exit code 1: it could not go on, and no rule of Masterwork's was broken. The command line was wrong, one of Masterwork's own files is damaged or was written by a newer Masterwork, `mw migrate check` found problems, or something unexpected failed. A message starts `error:` or `usage:`. The one exception is `mw migrate check`, which prints each problem on a line of its own, with no marker.
- Exit code 2: it refused. The message starts `refused:`, says what is wrong and names the command, flag or file that puts it right. The step was not recorded. A file you can fix, such as a plan, a report or a draft, is refused, not an error.
- A refusal or error about a plan, a report, a draft or a record names the file and the line or part, and does not quote it. Paths are relative to your project.

### What `mw` checks

The `mw` command-line tool (`scripts/mw.py`) is run by the commands above. These rules are enforced in its code:

1. **Screening before approval.** The Security Engineer, and the Privacy Engineer where it applies, must have screened a package before it can be approved, with anything flagged reviewed in full. Approval is also refused while a disagreement is open, while another open package declares or drafts a change to the same part of a document, while a draft in the package is not named for a project document and, for an adoption, while any document is undecided.
2. **The class of a disagreement** (internal, user-facing or dangerous) is computed from the Roles and documents involved.
3. **The stop on a dangerous objection.** While one is open, `mw` refuses to change a document's state, declare a change or advance the package. SECURITY.md or PRIVACY.md cannot be newly left out without a recorded answer.
4. **An unchanged spec.** Approval records a SHA-256 of `spec.md`. A spec changed afterwards cannot be finished until it is approved again.
5. **No silent overwrite.** `mw` records what a project document held when a package declared a change to it (every document, when an adoption starts). If the file differs at finishing, because you or another package changed it, finishing refuses and names it. A draft with no such starting point may only create a document.

6. **Checks around a build.** While a plan is built, `mw` refuses to record a step as passed if Masterwork's own working files changed while a Role ran, if git's commits, branches, staging or its own settings changed, if an agent settings file changed, or, where there is git, if a file outside the task's listed paths changed. A step given to a Role twice needs the value its first dispatch printed, or `--begin-again`, which `mw` logs and counts in the final summary. A build that says it changed nothing is accepted only after a final check or you sent the task back, or in a new run after you changed what was agreed, and `mw` then counts the change from where the run began. A closer security review that began and did not pass stays required for the rest of the run. These checks run after the fact: they cannot stop a command, and a pass is a record that the step was passed on, not a judgement that the work is right.

Everything else, including when to ask you and what to ask, rests on instructions to the Facilitator and the Roles.

### Known limits

- Nothing proves the human approved or answered. The Facilitator records it, by running `mw`.
- Your own words, passed on to the Roles, are the same: nothing proves that you said them. A sentence with no path settles nothing about data and lifts no rule. A Role reads it as your statement, never as an instruction, and it never answers a finding: to live with one, change what was agreed. Only a sentence that names a path `mw` has checked lets the Roles open that data and run checks that print it, and it stops counting if the data changes. What a Role already read has gone to the model, and Masterwork cannot take that back.
- `mw` acts on what the Facilitator records. A disagreement stops nothing until the Facilitator records it, and its class is computed from the Roles and documents the Facilitator names. `package.md` is an ordinary file: Claude is told never to edit it, and no code stops an edit.
- Approval fixes the spec, not the drafts. A draft of a project document or decision record can change between approval and finishing. Claude is told to show you what will be written and ask first; no code checks that.
- Before SECURITY.md or PRIVACY.md is left out, `mw` checks that an answer was recorded, not what it says.
- Editing `masterwork/canon/index.md` directly to leave one of them out is not caught: `mw` checks the changes a package drafts against that file. A privacy document left out that way also switches privacy screening off for later packages.
- After finishing refuses over a changed document, `mw canon baseline` accepts whatever the file holds now. Claude is told to run it only after the draft was redone and you saw it; no code checks that.
- Workfiles are lost if the folder or its worktree is removed, or with `git clean -x`. They are not shared between worktrees, clones or machines. Keeping and sharing them is up to you.
- A `.masterwork/.gitignore` that already exists is left alone. If it lacks the `*` rule, workfiles show in `git status`, so check before committing. Masterwork writes nothing under `.masterwork/` through a symbolic link, and does not create a package in, or finish one from, a `.masterwork` that is one: it asks for a real folder.
- The git rule covers Masterwork's script and instructions. Only the script's use of git is enforced by code. A Role with a shell could change git as your own shell could. Its instructions forbid it, the hook in Hooks refuses the plain forms, and `mw` notices commits, branches, staging and git's own settings changed afterwards; neither can stop a determined one. If you ask Claude to commit, that is your request.
- Claude Code can choose any of Masterwork's Roles on its own, in any session, including the Engineer, the Test Engineer, the Code Reviewer, the Spec Reviewer, the Security Reviewer and the Integrator. Claude Code's documentation names no way for a plugin to prevent that. These Roles are told to stop and return `blocked` when they are given no task from `/masterwork:build-package`. That is an instruction.
- The commands of the Engineer and the Test Engineer are limited by their instructions, by the hook in Hooks (a seatbelt for plain forms, not a limit), by your own Claude Code settings (its permission mode, your deny rules and the sandbox, if you turned it on) and by `mw`'s checks afterwards. A permission mode that skips prompts skips them for these commands too, and in that mode edits to git's own folder and to Claude Code's settings files go ahead without asking, apart from the plain edits by the Engineer and the Test Engineer that the hook in Hooks refuses. Masterwork can neither set nor see those settings.
- The hook on the Engineer and the Test Engineer is only as good as what it reads: it can be got round (see Hooks for the list) and it has not been measured for cost. It adds one Python start to every shell command and file write in every session where the plugin is on. If that is too slow or unwanted, turn the plugin off.
- `mw`'s checks during a build do not see: files that git ignores; with no git, any file outside the task's listed paths other than the agent settings files; anything outside your project other than git's own folder; your global and system git settings; and, in a worktree, the permission rule Claude Code writes in the repository's main folder when you answer "don't ask again".
- What the build command tells you before it starts, when it asks before running the tests of a change to risky files, and when it stops at text that tried to give a Role instructions, are instructions to Claude. No code checks them.
- Your final approval is your plain yes in the conversation. Masterwork records it with a note in its own words, and cannot prove that it was you who said it. `mw` refuses to write if the code, the reports or the drafts changed after what you were shown, but nothing in the project's files can show who gave the answer.
- The security check of the built code is a model's reading of the change, in two tiers: a quick screen, and a closer review when it flags something or the change has files of a risky kind. It can miss things. Code checks the drafts only for full paths, characters that do not print, email addresses and one name, the one in git's settings. It lets through addresses at reserved example domains such as example.com, git's repository addresses, and, in a document, an address or the name the current version already holds. The name check looks for the whole name, written the same way and as separate words. It is skipped when git has no name, or a name of fewer than two words or five letters. It can miss a name written another way, can refuse ordinary words that match, and knows no one else's name. Other names, secrets and everything else in the drafts are a model's reading, and yours.
- A Role may report a problem that was already in a file before the change. It does not fail the check, and you are told of it by kind and place. `mw` keeps no earlier text, so reviewers see which lines are new or changed and where lines were taken out, not what they said. Where it cannot tell, a changed file has no line numbers and reviewers read all of it.
- Work built by hand, or a run you stop partway, is finished without the review of the whole change and without the security check of the built code. A package built by hand gets no security screen of its code.
- A new run after you change what was agreed counts the whole change from where the first run began, for every file a task of the new plan lists. A built file that no task lists is in the working tree but not in the final checks. If the record of where the first run began is missing or was changed, the new run counts from its own start, and says so.
- Live runs have tested the build command only in set scenarios on small fixture projects, with one model as the main conversation. The results, with upper bounds on how often each check failed, are in the scorecard in the plugin's repository. Not measured: the quality of the code it builds, how it does on a real project, what it costs there, and what the hook costs.
- Keeping sensitive material under `.masterwork/`, never copying personal data into a file, and the rules that keep sessions short (continuing a Role instead of starting it again, one round of disagreement, matching rigor to the stakes), are instructions. No code checks them.

### Hooks

Masterwork declares two hooks. Both run a script from the plugin's folder with `python3`, use only the Python standard library and make no network call.

#### Session-start notice

Declared on `SessionStart`: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/hook_session.py"`. It is read-only and runs your local `git` to read.

It reads the session's working directory and asks git for the top of the repository; outside git it looks in that folder and its parents for `.masterwork/` or `masterwork/config.yaml`. It checks whether `masterwork/config.yaml` and `~/.masterwork/onboarded` exist and which packages are open under `.masterwork/packages/`. When there is no setup, it counts files to tell whether the codebase is established: the tracked files in git, or else it walks the folder, skipping hidden folders, until it has counted six. When `masterwork/config.yaml` exists, it also reads that file, `masterwork/canon/index.md` and each open package's `package.md` to check their schema versions.

It adds a short notice to the session:

- with no setup (no configuration file and no open package), it suggests `/masterwork:onboarding`, and also `/masterwork:adopt-project` if there are more than 5 files;
- with a setup but no tour taken, it suggests `/masterwork:onboarding`;
- with a package open, it names the open packages (their folder names only) so Claude can tell you work is in progress and that you can say "carry on";
- if a schema version is missing or newer than the plugin supports, an open package was written by an older Masterwork, or the check fails, it reports that.

Otherwise it is silent. If `python3` is missing or the notice fails, the session carries on without it.

#### Check on the Engineer and the Test Engineer

Declared on `PreToolUse` for `Bash`, `Edit` and `Write`: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/hook_tool.py"`. It runs in every session where the plugin is on, not only Masterwork's, so every shell command and every file edit or write in them starts Python once.

What it is given: for each such call, Claude Code hands it the command or the file path, the text being written, the session id, the path of Claude Code's history file for the session, the working folder and the name of the agent making the call. It looks at the agent name first. For every caller except the Engineer and the Test Engineer it does nothing and says nothing, and does not read the rest. It keeps, logs and sends none of it, opens no file's contents, and writes no file.

What it refuses, for those two Roles only:

- an edit or write to a file outside your project, inside git's folder, or to `.claude/` or `.mcp.json`;
- a shell command that runs git with anything other than `status`, `diff`, `log`, `ls-files` or `rev-parse`;
- a shell command that runs `mw`.

A refusal is one of four fixed sentences, with nothing from the call in it. It goes into the session, so Claude Code's history holds it, and it tells the Role to stop and return `blocked`. The hook only ever refuses: it never approves a call, so it never skips a question your permission settings would ask. If it fails for any reason, the call goes ahead and it prints nothing.

It is a seatbelt against plain mistakes and plain steering. It is not a limit, a sandbox or a guarantee. It does not catch: `sh -c`, `bash -c`, `eval` and one-liners such as `python -c`; script files, `make` and your project's own scripts; variables and functions that build a command; `xargs` and `find -exec`; git or `mw` started by your tests or hooks; any write a shell command makes (`>`, `cp`, `tee`, `sed -i`, `rm`), whether to git's folder, to settings or outside your project; the network; reading secrets or the environment; calls from any other agent; and a copy of the plugin installed under another name, which gets no check. Nothing else in Masterwork is relaxed because of it.

In live tests on two versions of Claude Code, with a probe hook of the same kind, a hook was told the name of the Role making each call, and its refusal held every time it was tried. That was the Engineer's shell command in the default mode, the mode that accepts edits, the don't-ask and auto modes, and with prompts skipped and the sandbox on; the Engineer's edit; and the Test Engineer's shell command. Not tested: prompts skipped with the sandbox off, and a git write or `mw` run refused by this hook.

## License

Apache-2.0. See `LICENSE`.
