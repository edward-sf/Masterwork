# Contributing

Thank you for helping with Masterwork.

## Developer Certificate of Origin

Contributions use the [Developer Certificate of Origin](https://developercertificate.org/) (DCO) instead of a contributor license agreement. By signing off, you certify that you wrote the change or have the right to submit it under the project's Apache-2.0 license.

Sign off every commit with `-s`:

```bash
git commit -s -m "feat: describe your change"
```

This adds a `Signed-off-by: Your Name <you@example.com>` line using your git `user.name` and `user.email`. If you forgot, amend with `git commit --amend -s`, or for several commits use `git rebase --signoff`.

## Ground rules

- Everything shipped lives under `plugin/` and uses only the Python 3.9 standard library.
- Write the failing test first, then the code.
- Run `pytest` and `python3 tools/check_compliance.py plugin` before opening a pull request. CI runs both on Python 3.9 through the current release.
