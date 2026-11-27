---
name: help
description: List every Masterwork command in version 0.1 with a one-line description. Read-only.
---

Show the human this list, exactly as written. Commands marked (user-only) can be typed only by the human and are never run by Claude.

- `/masterwork:onboarding` - a short tour of Masterwork and how to start.
- `/masterwork:help` - this list.
- `/masterwork:package-status [package-name]` - show where packages stand; with no name, list open packages.
- `/masterwork:explore-ideas [theme]` - explore possible features with the Roles, write briefs for the survivors.
- `/masterwork:new-feature <description, document path, or brief id>` - start a feature package, screen it, and shape it.
- `/masterwork:adopt-project` - bring an established codebase into Masterwork, read-only on your code.
- `/masterwork:resume-package <package-name>` - check out a package's branch and continue from its recorded state.
- `/masterwork:review-package <package-name>` - present the approval review for a package.
- `/masterwork:amend-package <package-name> <reason>` - return an approved package to shaping.
- `/masterwork:deliver-package` - deliver what you built; it asks for a second approval only if there is something new to approve.
- `/masterwork:approve-package` (user-only) - approve the spec so building can begin.
- `/masterwork:resolve-escalation <E-id> <decision>` (user-only) - settle an open escalation card.
- `/masterwork:abandon-package <package-name>` (user-only) - abandon a package and archive it.
- `/masterwork:approve-delivery` (user-only) - approve the decision records or document changes written at delivery.

A small change takes three commands: new-feature, approve-package and deliver-package. The approve and deliver commands act on the package you are on; you can add its name if you like.

New here? Start with `/masterwork:onboarding`.
