# Masterwork

Masterwork is a Claude Code plugin: an Agentic Workshop and Factory. In the Workshop, ask an expert Role to review your work, or shape a change with the Roles before it is built; finishing the work keeps your project documents current. The Factory builds what was shaped. It writes files and never changes git.

Release 0.1 is the Workshop core. It runs locally, and Masterwork itself makes no network calls. There is no Factory yet: you build with your own tools.

## Quick start

You need Claude Code, and Python 3.9 or later on your path as `python3`. Git is optional.

Inside Claude Code:

```
/plugin marketplace add edward-sf/Masterwork
/plugin install masterwork@masterwork
```

First steps, commands, what Masterwork writes and its two hooks are in the [plugin README](plugin/README.md). Changes by release are in the [CHANGELOG](CHANGELOG.md).

The full design is in [BRIEF.md](BRIEF.md), and progress against its success criteria is in the [scorecard](docs/scorecard.md). The plugin itself lives in [`plugin/`](plugin/); everything outside that folder (tests, tools, evals, docs) is development support and is not shipped.

## Roadmap

Masterwork 1.0 is the main pipeline: expert review and proposal in the Workshop, and a Factory that builds what was shaped.

| Release | What it adds |
| --- | --- |
| **0.1: Workshop core** (this release) | One-Role reviews, shaping a change with the Roles, and finishing it into your project documents. |
| **0.2: Factory core** | One format that builds a shaped package end to end, in your working tree, one task at a time. |
| **0.3: Paths and formats** | Bug fixes, new projects, test-first work, a setup check, and an economy mode. |
| **0.4: Factory complete** | Formats for visual work, bulk changes, dangerous changes, and spikes. |
| **1.0: Public release** | The Workshop and the Factory, with polished docs and a plugin directory listing. |
| **After 1.0** | A later major release: git support, and adapters for a few popular platforms, GitHub first. |

Until that later release, Masterwork changes nothing in git, in the Factory as in the Workshop.

A release closes when its blocking evals have run on the release commit and the results are in the scorecard. 0.1 closed on 2026-11-30: its three blocking scenarios passed on the release commit, and one real work package can be followed from its request to its decision records in `docs/packages/county-atlas/`. The brief also sets out a comparison of unshaped, light-path and full-team builds of the same changes, to measure whether shaping pays. Its pilot of nine builds ran on 2026-11-30 and is published in `evals/comparison/`. The comparison's counted runs are paused until its changes are redesigned.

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
