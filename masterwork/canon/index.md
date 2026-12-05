---
schema_version: 1
artifacts:
  - file: PRODUCT.md
    owner: product-strategist
    state: present
    reason: null
    user_facing: true
    dangerous: false
  - file: ARCHITECTURE.md
    owner: technical-architect
    state: present
    reason: null
    user_facing: false
    dangerous: false
  - file: SECURITY.md
    owner: security-engineer
    state: present
    reason: null
    user_facing: false
    dangerous: true
  - file: EXPERIENCE.md
    owner: experience-designer
    state: present
    reason: null
    user_facing: true
    dangerous: false
  - file: DESIGN.md
    owner: visual-designer
    state: not-applicable
    reason: The project is a plugin that runs in a terminal session and a command-line tool. It has no graphical interface, so there is no visual identity to describe.
    user_facing: true
    dangerous: false
  - file: ACCESSIBILITY.md
    owner: accessibility-specialist
    state: present
    reason: null
    user_facing: true
    dangerous: false
  - file: PRIVACY.md
    owner: privacy-engineer
    state: present
    reason: null
    user_facing: false
    dangerous: true
---
# Canonical artifacts

This index records the state of each canonical artifact in `masterwork/canon/`.

- `present`: the file exists, and its owning role is available to packages that touch it.
- `not-applicable`: a recorded decision, with a reason, that this project does not need the file.
- `undecided`: nobody has ruled on it yet.

What each file holds:

- `PRODUCT.md`: who it is for, the problem, goals, non-goals, success.
- `ARCHITECTURE.md`: system structure, stack, and constraints.
- `SECURITY.md`: threat model and trust boundaries.
- `EXPERIENCE.md`: flows, information architecture, and interaction.
- `DESIGN.md`: visual identity and how it is applied.
- `ACCESSIBILITY.md`: standards target and known gaps.
- `PRIVACY.md`: data inventory, retention, and consent.

Marking a dangerous artifact (`dangerous: true`) not applicable needs the human's answer.
