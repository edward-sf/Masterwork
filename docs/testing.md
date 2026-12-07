# Testing Masterwork

Thank you for trying Masterwork before 1.0. Every release until then is a pre-release: it has passed its own tests and live scenarios on small fixture projects, but has hardly been used on real projects yet. Yours may be one of the first.

## Install

You need Claude Code, and Python 3.9 or later on your path as `python3`. Git is optional. Inside Claude Code:

```
/plugin marketplace add edward-sf/Masterwork
/plugin install masterwork@masterwork
```

Then restart Claude Code, or run `/reload-plugins`.

## What to try

Pick one small, real change in a project of yours: something you would make anyway.

1. Type `/masterwork:onboarding` for a short tour.
2. Type `/masterwork:new-feature <the change>`, and answer the Roles' questions until the spec is approved.
3. Build it. `/masterwork:build-package` lets Masterwork build it in your working tree, task by task, and asks you once to approve the whole change. Or build it yourself, then type `/masterwork:finish-package`.
4. Look at what it wrote, and keep what you want. Masterwork commits nothing.

The build command runs your project's own build and test commands with your own access to your machine. Try it on a project whose work is committed or backed up, and read the [known limits](../plugin/README.md#known-limits) first.

A review by one Role, such as `/masterwork:review security`, is a quicker first try. It does not finish a package, so the review form waits until you have finished one.

## What Masterwork keeps

- `.masterwork/` in your project: each package, the Roles' notes and what you typed in answer. Masterwork never deletes them, and the folder keeps itself out of git.
- `masterwork/` in your project, when you finish a package: the project documents and decision records, as uncommitted files.
- `~/.masterwork/onboarded`, a marker that you have taken the tour.

Masterwork's own code makes no network calls. The full list is under [Disclosures](../plugin/README.md#disclosures) in the plugin README.

## Tell us how it went

- After your first finished package, fill in the [review form](https://docs.google.com/forms/d/e/1FAIpQLSeWmRvH6jTqRNViWRXMreVdux89yoS83GnJETziaM1eFwIsOA/viewform) once. It takes about two minutes and is anonymous. Results are published only in aggregate, once 5 or more responses are in.
- For a problem or an idea, open a [feedback issue](https://github.com/edward-sf/Masterwork/issues/new?template=feedback.yml). Issues are public, so describe what happened in general terms and leave out your project's code, data and names.
- For a security problem, report it privately, as [SECURITY.md](../SECURITY.md) explains.
