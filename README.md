# Masterwork

Masterwork is a Claude Code plugin: an Agentic Workshop and Factory. You shape work with expert Roles, approvals are enforced in code, and delivery keeps canonical docs current.

The full design is in [BRIEF.md](BRIEF.md). The plugin itself lives in [`plugin/`](plugin/); everything outside that folder (tests, tools, docs) is development support and is not shipped.

## Layout

- `plugin/`: the shipped plugin (manifest, scripts, hooks, roles, skills). Python 3.9+ standard library only.
- `tools/`: build and check scripts, including the plugin-directory compliance check.
- `tests/`: the test suite.
- `.claude-plugin/marketplace.json`: lists the plugin for installation from this repository.

## Development

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest
python3 tools/check_compliance.py plugin
```

## License

Apache-2.0. See [LICENSE](LICENSE). Contributions use the Developer Certificate of Origin; see [CONTRIBUTING.md](CONTRIBUTING.md).
