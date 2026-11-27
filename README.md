# Masterwork

Masterwork is a Claude Code plugin: an Agentic Workshop and Factory. Ask an expert Role to review your work, or shape a change with the Roles before you build it; finishing the work keeps your project documents current. It writes files and never changes git.

Release 0.1 is the Workshop core. It runs locally and makes no network calls.

## Quick start

You need Claude Code, and Python 3.9 or later on your path as `python3`. Git is optional.

Inside Claude Code:

```
/plugin marketplace add edward-sf/Workshop
/plugin install masterwork@masterwork
```

First steps, commands, what Masterwork writes and its one hook are in the [plugin README](plugin/README.md). Changes by release are in the [CHANGELOG](CHANGELOG.md).

The full design is in [BRIEF.md](BRIEF.md), and progress against its success criteria is in the [scorecard](docs/scorecard.md). The plugin itself lives in [`plugin/`](plugin/); everything outside that folder (tests, tools, evals, docs) is development support and is not shipped.

## Layout

- `plugin/`: the shipped plugin (manifest, scripts, hooks, agents, Facilitator guide, skills, templates). Python 3.9+ standard library only.
- `roles/`: the Role sources. `tools/build_roles.py` generates the plugin's agents, Facilitator guide, and roster from them.
- `tools/`: build and check scripts, including the plugin-directory compliance check.
- `tests/`: the test suite.
- `evals/`: blocking scenario evals, which call a model. See [evals/README.md](evals/README.md).
- `docs/`: the scorecard, design verification notes, and plans.
- `.claude-plugin/marketplace.json`: lists the plugin for installation from this repository.

## Development

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest
python3 tools/build_roles.py --check
python3 tools/check_compliance.py plugin
```

## License

Apache-2.0. See [LICENSE](LICENSE). Contributions use the Developer Certificate of Origin; see [CONTRIBUTING.md](CONTRIBUTING.md).
