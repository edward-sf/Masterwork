# Security policy

## Reporting a vulnerability

Please report a suspected vulnerability privately, through GitHub private vulnerability reporting: open this repository's **Security** tab and choose **Report a vulnerability**. Do not describe it in a public issue, pull request or discussion.

If that button is not there, open an issue that asks for a private way to report, and put no detail in it.

A useful report names the Masterwork and Claude Code versions, the steps to reproduce, what happened and what you expected. Leave out secrets and personal data.

## Supported versions

Fixes are made to the latest release.

## Scope

Worth reporting is a way to:

- make Masterwork run a git command that changes anything;
- get a package approved that has not been screened;
- carry on past a dangerous objection with no answer recorded;
- make finishing overwrite a file that changed, without saying so;
- make the plugin write or delete outside what its [README](plugin/README.md#disclosures) discloses;
- get the build command's final approval recorded, or a built package finished, when the code, the Roles' reports or the drafts changed after what the person was shown;
- get a step of a build recorded as passed after Masterwork's working files, git's commits, branches, staging or settings, or an agent settings file changed while a Role worked, or, with git, after a file outside the task's listed paths changed;
- get a draft written into the project that holds a full path, an email address, a character that does not print, or the name git gives for the next commit, past the draft check;
- make the role hook let through a plain form it is documented to refuse: git with anything other than `status`, `diff`, `log`, `ls-files` or `rev-parse`, a run of `mw`, or an Edit or Write by the Engineer or the Test Engineer outside the project, in git's folder, or to `.claude/` or `.mcp.json`;
- make the role hook refuse, or fail, a call from anyone other than those two Roles.

Nothing proves the human approved or answered: Claude records it. That and the other [known limits](plugin/README.md#known-limits) are documented, so they need no report. The role hook is a seatbelt, not a limit: the ways round it that the [README](plugin/README.md#hooks) lists, such as a script or `sh -c`, are known.
