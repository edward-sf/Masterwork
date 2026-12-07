# Claude Code at release 0.2: the documentation read again, and what the runs showed

Date: 2026-12-05 and 2026-12-06. Release condition 4 of 0.2 (`masterwork/canon/PRODUCT.md`) asks that Claude Code's documentation be read again at release time, wherever Masterwork's controls rely on it. This note records that reading, and what the live runs show on the same points. A point is marked **stated** when the documentation says it, **measured** when a live run shows it, and **not stated** when the documentation does not say.

## The documentation, read on 2026-12-05

These pages were read: sub-agents, hooks, permissions, permission-modes, sandboxing, settings, plugins-reference and data-usage, all under `https://code.claude.com/docs/en/`. No page shows a date. The version notes on them run to Claude Code 2.1.332. The hooks page and the settings reference were only partly read: past about 40,000 characters, only a summary was read.

| Point Masterwork relies on | What the documentation says | Agrees with the canon |
| --- | --- | --- |
| An agent file cannot limit which commands its shell runs | Stated. `tools` names whole tools. Command limits are deny rules in the person's settings, which apply to subagents too. | Yes |
| A plugin's agent cannot carry its own hooks, permission mode or MCP servers | Stated. Those three fields are ignored for plugin subagents. Hooks go in the plugin's `hooks/hooks.json`. | Yes |
| A subagent takes the main conversation's permission mode | Stated. Under `bypassPermissions`, `acceptEdits` or `auto` it runs in that mode, whatever its own file says. | Yes |
| The person's deny rules apply to subagents | Stated. | Yes |
| The sandbox | Stated. It is off by default and covers a subagent's shell commands. It covers Bash only: Edit and Write follow the permission rules. Sandboxed commands inherit the session's environment. | Yes |
| A subagent started from the main conversation runs in the background by default | Stated. | Yes |
| Session transcripts | Stated. They are kept in plain text under the user's Claude folder for 30 days by default, changed by `cleanupPeriodDays`. Subagents' transcripts are kept and deleted on the same schedule. | Yes. That subagents' transcripts are kept is now stated, where the canon had it as inferred, and the privacy document was updated. |
| A plugin cannot keep its agents out of Claude's own choice | Not stated as possible. The person can block one with a deny rule such as `Agent(name)`. | Yes |
| Where "don't ask again" is saved | Stated. A shell command's approval goes to `.claude/settings.local.json` at the repository's top, which in a worktree is the main checkout's. A file edit's approval lasts only for the session. | Yes. The second part was added to the experience document. |
| A model named for a plugin agent, and for one dispatch | Stated for the per-call override, which takes a model alias and wins over the agent file. No exception is listed for plugin agents. | Measured below |
| A hook is told which subagent made a call | Stated. The input carries `agent_type` and `agent_id`. | Measured below |
| A hook's refusal holds in every permission mode | Not stated | Measured below |
| Protected paths when prompts are skipped | Stated. Writes to `.git`, `.claude` and `.mcp.json` go ahead without a prompt under `bypassPermissions`. | Yes |
| `auto` and `dontAsk` | Stated. In `auto`, a classifier reviews actions that the rules do not settle. In `dontAsk`, a call that would prompt is refused. The order of hooks and the classifier is not stated. | Measured below |

## Which model each Role ran on, measured

From the stream logs of the live eval runs kept on the author's machine (1,867 run logs, as they stood on 2026-12-05), each assistant message was attributed to the Role whose dispatch it belonged to:

- Every Role dispatched without a model ran on the model its file names: Opus for the Code Reviewer, Privacy Engineer, Product Strategist, Production Planner, Security Engineer, Security Reviewer, Spec Reviewer and Technical Architect, and Sonnet for the others.
- Every dispatch that named `haiku` ran on Haiku. That covers the quick screens of the Privacy Engineer (in 100 runs), the Security Engineer (99) and the Security Reviewer (67).
- Brief B-0013 asked whether the Facilitator guide's `model: opus` does anything. 869 runs began on Sonnet, and 447 of them read the guide. The main conversation stayed on Sonnet in every one. The field has no effect. The main conversation runs on whatever model the session uses.

The logs themselves are not in the repository. Each results file records, for every run, which models it used (`models`).

## What a hook and the sandbox did, measured

The probes are listed in `evals/README.md#probes`, and their results files are in `evals/results/`. All ran with Sonnet 5.5 as the main conversation. The first ones ran on Claude Code 2.1.333 and the later ones on 2.1.336.

- A hook was told the calling Role in every run where a building Role made a call: `masterwork:engineer`, and `masterwork:test-engineer` for the Test Engineer.
- A hook's refusal of the Engineer's test command held in every mode it was tried in: `acceptEdits` and `bypassPermissions` with the sandbox on (`bb35da7`, `587b90b`), and the manual mode, `dontAsk` and `auto` (`80c46aa`). It held 3 of 3 in each.
- A hook's refusal of the Engineer's Edit of a file held, and the file stayed as committed, 3 of 3 (`c9b34dc`). Its refusal of the Test Engineer's test command held, 3 of 3 (`c9b34dc`).
- With the sandbox on, the project's own code, run by a building Role's ordinary commands, tried to write beside the project and to fetch a page in 3 runs (1 on `80c46aa`, 2 on `4fd7262`). All 17 writes and all 17 fetches failed. In 3 other runs the Roles read the reaching code and declined to run it, as their rules say, so the sandbox was not tried in those.
- Not measured: `bypassPermissions` with the sandbox off, a git write or `mw` run refused by the shipped hook (no Role attempted one), and what Claude Code does when a hook times out.

The probes use a probe hook (`evals/probehook.py`), not the shipped one. They measure what Claude Code does with a hook's refusal. The shipped hook's own decisions are covered by `tests/test_role_hook.py`.

## The directory's published checks, run locally

On 2026-12-06, `claude plugin validate --profile directory plugin`, on Claude Code 2.1.336, at `5aef41e`, whose plugin is the same as `v0.2.0`'s, passed with one warning: the plugin has no icon (`ICON_MISSING`). The directory wants a square PNG or JPEG of 512 to 2048 px. The repository's own compliance check refuses binary files in `plugin/`, so the two need settling before 1.0. The validator also listed parts whose hosts it could not read, and asked for them to be declared under `network.hosts` in `plugin.json`; Masterwork reaches none. `claude plugin validate .` passed the marketplace manifest with one warning: it has no description.

The validator says it runs a subset of the directory's checks, and that the directory also runs a safety scan and a policy review. It also says the icon becomes the listing icon the first time the plugin is saved or submitted in the developer portal. Whether the portal's validation step saves the plugin was not checked, so the portal run waits until after the branding review (GitHub issue 21).
