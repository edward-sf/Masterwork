# Claude Code mechanisms verified for Masterwork 0.1

Date: 2026-11-25. Claude Code CLI 2.1.332. A throwaway plugin named `spike` was loaded with `claude -p "<prompt>" --plugin-dir spikes/mechanisms`. It logged each hook's stdin JSON and its `CLAUDE*` environment to a log file. The spike has since been deleted. All probes were headless (`-p`). Log excerpts below are trimmed.

## (f) `claude -p --plugin-dir <dir>` loads a local plugin and fires its hooks

Confirmed. Skills, the agent and `hooks/hooks.json` all loaded. Every logging hook fired: `SessionStart`, `UserPromptSubmit`, `UserPromptExpansion`, `PreToolUse` and `PostToolUse`. The plugin is namespaced by its `plugin.json` name (`spike:approve-x`, `spike:echo`, `spike:probe`). The prompt must come before `--allowedTools`, which otherwise swallows it.

Consequence: Tasks 7, 14 and 15 can test hooks, skills and agents headlessly with `claude -p --plugin-dir`. Test hooks must not depend on interactive state.

## (a) Which prompt event carries `/masterwork:<cmd> args` verbatim

Probe: `claude -p --plugin-dir spikes/mechanisms "/spike:approve-x demo"`. The skill ran and replied `APPROVE-X-RAN`.

Both events fired, in the order `SessionStart`, `UserPromptSubmit`, `UserPromptExpansion`:

```
UserPromptSubmit     {'prompt': '/spike:approve-x demo'}
UserPromptExpansion  {'command_name': 'spike:approve-x', 'command_args': 'demo', 'prompt': '/spike:approve-x demo'}
```

Conclusion: `UserPromptSubmit` carries the slash command verbatim in `prompt`, so the "only `UserPromptExpansion` carries it" fallback does not apply. `UserPromptExpansion` carries the same `prompt` and also gives parsed `command_name` (plugin-namespaced) and `command_args`.

Decision for Task 7: register `hook_prompt.py` on `UserPromptSubmit`, because that is the event verified to carry the verbatim prompt, and read `prompt`. `UserPromptExpansion` is a possible alternative: it carries the same `prompt` plus parsed `command_name` and `command_args`. This spike did not test blocking from `UserPromptExpansion`, nor matchers on either prompt event (the hooks were registered with no matcher and only logged), so do not depend on those. A model-initiated Skill call does not produce a prompt event (see (b2)).

Correction (2026-11-26): an earlier version of this note concluded from this that these events identify only user-typed commands. The headless probes could not show that. According to Anthropic's hooks reference, `UserPromptSubmit` also fires for session-scoped scheduled tasks and `/loop` iterations, for background-subagent reports and for other sessions' messages, and its input has no field naming the source. This was not probed live. The event shows that a prompt was submitted, not that a human typed it.

## (b) The deny output format that works

Both formats were tested with a `PreToolUse` hook on `Write`, using `--permission-mode acceptEdits`. The target file was not created in either case, and the model reported the denial.

1. JSON on stdout with exit 0:
   `{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":"SPIKE-JSON-DENY"}}`
   The model saw: `PreToolUse:Write hook error: SPIKE-JSON-DENY`
2. Exit code 2 with a message on stderr (`SPIKE-EXIT2-DENY`).
   The model saw: `PreToolUse:Write hook error: [python3 .../log.py]: SPIKE-EXIT2-DENY` followed by `This hook comes from the spike@inline plugin.`

Conclusion: both work and the reason text reaches the model. The JSON form gives a cleaner message with no command prefix or plugin-source line.

Consequence for Tasks 7 and 14: use the JSON `hookSpecificOutput` form with `permissionDecision: "deny"` and a clear reason. Exit 2 with stderr is an acceptable fallback. The reason string is model-visible, so write it as an instruction to the model (for example "ask the human to run /masterwork:approve ...").

## (b2) Model invocation of a `disable-model-invocation: true` skill (extra, relevant to Human Approval)

Probe: `claude -p --plugin-dir spikes/mechanisms "Use the approve-x skill"`. The log shows only `SessionStart` and `UserPromptSubmit`. No `PreToolUse` for `Skill` was recorded. The model replied that no skill called `approve-x` exists in the session.

Conclusion: with `disable-model-invocation: true` the skill is hidden from the model entirely, so it cannot invoke it by name. It runs only when the user types the slash command. Tested in `-p` mode only.

Consequence for Task 14: an approval skill with this flag set cannot be self-invoked by the model. Task 14 can rely on that. The approval signal still has to be recognised by a hook that sees the user prompt (see (a)), not trusted from skill content.

## (c) How a skill's Bash resolves the plugin root

Probe: `claude -p "Use the spike echo skill and follow it." --plugin-dir spikes/mechanisms --allowedTools Bash`. The skill instructed Bash to run `echo "ROOT=[$CLAUDE_PLUGIN_ROOT] DATA=[$CLAUDE_PLUGIN_DATA] SKILLDIR=[${CLAUDE_SKILL_DIR}]"; ls "${CLAUDE_SKILL_DIR}/../../log.py"`. Result:

```
ROOT=[] DATA=[] SKILLDIR=[<worktree>/spikes/mechanisms/skills/echo]
<worktree>/spikes/mechanisms/skills/echo/../../log.py
```

Before the skill text was shown to the model, `${CLAUDE_SKILL_DIR}` was substituted with the absolute skill directory. `$CLAUDE_PLUGIN_ROOT` and `$CLAUDE_PLUGIN_DATA` were empty in the Bash tool's shell.

User-typed path (follow-up probe): `claude -p "/spike:echo" --plugin-dir <spike> --allowedTools Bash` with a skill whose Bash command contained `$CLAUDE_PLUGIN_ROOT`, `${CLAUDE_PLUGIN_ROOT}` and `${CLAUDE_SKILL_DIR}`. The Bash tool_use input (from `--output-format stream-json --verbose`) showed the `${...}` forms already replaced by absolute paths, while the bare `$CLAUDE_PLUGIN_ROOT` and `$CLAUDE_PLUGIN_DATA` stayed as shell variables and expanded to empty. `ls` on both `${CLAUDE_PLUGIN_ROOT}/.claude-plugin/plugin.json` and `${CLAUDE_SKILL_DIR}/../../.claude-plugin/plugin.json` succeeded. So the same behaviour holds for user-typed slash commands and model-invoked skills.

Conclusion: `$CLAUDE_PLUGIN_ROOT` is not exported to a skill's Bash. The substituted `${CLAUDE_SKILL_DIR}` works, and `${CLAUDE_SKILL_DIR}/../../scripts/mw.py` resolved to a real file.

Consequence for Tasks 14 and 15: write the `mw` command in skills with the braced, substituted form. The literal command line to paste is:

`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mw.py" <subcommand> <args>`

This is the plugin root path, resolved by the harness before Bash runs. Never use the unbraced `$CLAUDE_PLUGIN_ROOT` in a skill Bash command, because it expands to empty. `${CLAUDE_SKILL_DIR}/../../scripts/mw.py` also works and is an equivalent fallback for the `skills/<name>/SKILL.md` layout.

User state from a skill: `CLAUDE_PLUGIN_DATA` is empty in skill Bash, and the `${CLAUDE_PLUGIN_DATA}` braced substitution was not probed, so user-level state cannot be assumed to come from it in a skill. Recommendation: user-level state (the `onboarded` marker) lives in `~/.masterwork/`, resolved identically by hooks and by `mw.py`, and does not use `CLAUDE_PLUGIN_DATA` at all. Using `CLAUDE_PLUGIN_DATA` when set would make hooks and skills disagree, since only hooks see it. The `onboarding` skill writes the marker through an `mw` subcommand.

## (d) `CLAUDE_PLUGIN_DATA` for hooks

Every hook invocation had both of these in its environment:

```
CLAUDE_PLUGIN_ROOT = <worktree>/spikes/mechanisms
CLAUDE_PLUGIN_DATA = ~/.claude/plugins/data/spike-inline
```

`CLAUDE_PROJECT_DIR` was also set (the project root). With `--plugin-dir` the data directory name ends in `-inline`. An installed plugin will probably use a different name. That was not tested.

Conclusion: `CLAUDE_PLUGIN_ROOT` and `CLAUDE_PLUGIN_DATA` are set for hook processes, including `SessionStart`. Only Bash tool calls lack them (see (c)). The directory is not created or checked by this spike.

Consequence for Task 7: hooks can rely on `CLAUDE_PLUGIN_ROOT` and `CLAUDE_PLUGIN_DATA`, and `${CLAUDE_PLUGIN_ROOT}` works in `hooks.json` commands. Hooks should still derive paths from `__file__` as a fallback. Workshop (project) state lives under the project. User-level state (the onboarding marker) must not depend on `CLAUDE_PLUGIN_DATA`, because skill Bash cannot see it and the installed-plugin path is unconfirmed. Use `~/.masterwork/` from both hooks and `mw.py` (see (c)).

## (e) `subagent_type` string for plugin agents, and the Agent tool's `model` override

Probe: asked the model to call Agent with the plugin's probe agent and `model` haiku. The `PreToolUse` log recorded:

```
tool_name: Agent
tool_input: {'description': 'Run spike probe agent', 'prompt': 'Reply with your one short line.', 'subagent_type': 'spike:probe', 'model': 'haiku', 'run_in_background': False}
```

`PostToolUse` `tool_response` included `'agentType': 'spike:probe'`, `'resolvedModel': 'claude-haiku-5...'` (truncated in the log) and the content `PROBE-OK`.

Conclusion: the plugin agent's `subagent_type` is `<plugin-name>:<agent-name>`, so `masterwork:<agent>` for this plugin. The `model` override works and resolved to a Haiku model.

Consequence for Tasks 7, 14 and 15: dispatch plugin agents as `masterwork:<name>`, and rely on `model` to pick a model per dispatch. Hooks can see the Agent call's `subagent_type` and `model` in `PreToolUse`, so Task 7 can enforce or log model policy there.

## (g) Whether a `PostToolUse` hook on the question dialog sees the human's answer

Not verified in 0.1: this requires an interactive session, which this spike could not drive. Dialog approvals are deferred to 0.2.

Consequence for Tasks 7, 14 and 15: do not design 0.1 around the question dialog as an approval channel. Approval in 0.1 is the user-typed slash command seen by the prompt events (see (a) and (b2)).

## Other observations

- `PreToolUse` and `PostToolUse` fire for the `Skill` tool and the `Agent` tool as well as file and shell tools. `PostToolUse` for a denied call was not logged.
- In headless mode a Bash command containing `$VAR` expansions needed `--allowedTools Bash`. Under `--permission-mode acceptEdits` the model's Bash calls were not approved. Headless tests that need Bash must allow it explicitly.
