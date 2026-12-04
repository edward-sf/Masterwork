---
schema_version: 1
title: A narrow hook stops the building Roles' plain git writes, mw runs, and writes to git's folder, agent settings or outside the project
status: accepted
supersedes: ["0023"]
---
# 0062. A narrow hook stops the building Roles' plain git writes, mw runs, and writes to git's folder, agent settings or outside the project

<!-- Decision records name Roles, never people. -->

## Context

canon:decisions/0023 shipped no hook on the building Roles' calls. A list of denied commands could be got round through any interpreter, so it would claim more than it gives, and a second hook would break the plugin's promise of one read-only hook. That decision left the choice to add a hook scoped to the Engineer and the Test Engineer to the human, once it could be measured. Until now only those Roles' instructions and the person's own Claude Code settings stood before such a call. `mw` sees a change to git or to the agent settings files only after a build, and does not see a write outside the project at all.

Live probes on commit bb35da7 measured two things:

- A `PreToolUse` hook is told the calling agent's name: `masterwork:engineer` in every run.
- The hook's deny on that Role's shell call held 7 times out of 7, in the default, `acceptEdits` and `bypassPermissions` modes, with the sandbox on in the last.

The probes did not cover the `auto` and `dontAsk` modes, skipped prompts with the sandbox off, a refused Edit or Write, or a call from the Test Engineer.

## Decision

The plugin adds one `PreToolUse` hook for `Bash`, `Edit` and `Write` calls (`plugin/scripts/hook_tool.py`, `masterwork/roleguard.py`). Its scope:

- It acts only when the agent's name is exactly `masterwork:engineer` or `masterwork:test-engineer`. Every other call passes at once, without its input being read.
- It refuses an `Edit` or `Write`:
  - outside the project, judged with links followed;
  - with a path part named `.git`;
  - to `.claude/` or `.mcp.json`.

  The last two are judged both as written and with links followed.
- It refuses a shell command that runs:
  - `git` with a subcommand other than `status`, `diff`, `log`, `ls-files` or `rev-parse` (`git` with no subcommand passes);
  - `mw`.

  A short hand-written reader finds these: it splits a line at the shell's separators and substitutions, and skips leading assignments, keywords and common wrappers.

Its behaviour:

- Its only possible output is a deny with one fixed reason.
- It never allows, asks or changes a call.
- It always exits 0, and prints nothing on any failure.
- It keeps, logs and opens nothing, and starts no process.
- It imports only `json`, `os` and `sys`.

## Rationale

The hook stops the plain forms of the three things a mistaken or steered building Role could do. It stops them before they run, where nothing else does. It claims no limit: the documents call it a seatbelt and list what it does not catch, which answers 0023's concern about overclaiming. It looks at no call but the two Roles', and fails open, so it cannot make anyone else's session worse than one Python start per call. A narrower option was to keep no hook, which leaves those forms caught late or not at all. A broader option was a hook that reads interpreters and redirections or acts on every agent. That needs a real shell parser, is still got round, refuses more legitimate work, and costs every caller more.

The guarded settings are only `.claude/` and `.mcp.json`. The hook reads no card, so a guarded file can never be built by the Roles. These two are the files that can add permissions, hooks or tool servers. `CLAUDE.md`, `CLAUDE.local.md` and `AGENTS.md` are often ordinary work, and `mw`'s check after a build still stops a run that changes them unlisted. Git is an allow-list matching the Roles' own instructions, so it catches aliases and rare writers without listing them, and never refuses a Role that follows its instructions.

## Consequences

- **Cost:** every Bash, Edit and Write call, in every session with the plugin on, starts Python once. On one machine it took about 20 ms a call, against about 14 ms for a bare Python start; no test holds a bound.
- **Live check:** in three live runs of the whole Factory on 2026-12-03, the hook refused 1 of the two Roles' 20 calls, the Engineer's read-only `git ls-files`, which was then outside the allow-list. In the full live set on commit c30b0d6 the hook refused the same read in 5 runs, each of which then stopped. So `ls-files` and `rev-parse`, the two other reads `mw`'s own git allows, were added to the allow-list and to the two Roles' rule (brief B-0036).
- **Two hooks:** the plugin now has two hooks. The README's promise of one hook is replaced by what each hook is given, keeps and does.
- **Ways round:** a building Role can still get round the hook, through an interpreter, a script, a variable, a shell redirection or any form the reader does not recognise. Its instructions, the person's own settings and sandbox, and `mw`'s checks after the fact stay in place, and none is weakened because of the hook.
- **Files the Roles cannot write:** a Role can never write `.claude/` or `.mcp.json`, even when its card lists them. The person makes such a change by hand.
- **Held in step:** tests keep the hook's lists in step with the rest of the code:
  - the agent names, with the shipped Roles that have a shell;
  - the settings files, with part of `changes.WATCHED`;
  - the git verbs, with the Roles' instructions.

  The hook imports none of them at run time.
- **Silent switch-off:** if Claude Code changes how it names a plugin's agents, the hook passes every call. A copy of the plugin installed under another name gets no seatbelt. Only a live run would show either.
- **Live tests:** the cases the probes did not cover join the live tests that must pass before release 0.2 ships: the `auto` and `dontAsk` modes, skipped prompts with the sandbox off, a refused Edit or Write, and a Test Engineer call.

Decided by: human (D-002, D-003, D-004, D-005, D-006), with the cards E-001 and E-002 settled in D-001; the Technical Architect proposed the structure and the Security Engineer and Privacy Engineer set its requirements.
