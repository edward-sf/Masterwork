# Changelog

## 0.1.0 - 2026-11-27

Workshop core: ask an expert Role for a review, or shape a change with the Roles, build it with your own tools, and finish it. Local only, no network calls.

### Requirements

- Claude Code, and Python 3.9 or later as `python3`. Git is optional.

### Files

- Masterwork never changes git. It reads it with `rev-parse`, `status`, `diff`, `log` and `ls-files` only.
- A work package is a set of local workfiles in `.masterwork/`, a folder that ignores itself. The project's own `.gitignore` is not edited.
- Finishing a package writes its project documents and decision records into `masterwork/` as uncommitted files. It refuses to overwrite a document that changed since the draft was started, and puts its files back if writing fails.

### Commands

All under `/masterwork:`.

- `onboarding`, `help`
- `review`: one Role, one pass, one report, with no package
- `new-feature`, `adopt-project`, `explore-ideas`
- `package-status`, `resume-package`, `finish-package`

### Plain answers

- There are no approval commands. You say in your own words that the spec is right, answer a question, ask for a change or drop the work.
- Code still refuses to approve a package that is unscreened, has an open disagreement or overlaps another open package; stops on a dangerous objection until an answer is recorded; and will not finish a spec that changed after approval. Nothing proves the answer was yours: see the [known limits](plugin/README.md#known-limits).

### Small changes

- After screening, a feature that is clear of risk and alters no project document can take a shorter path: if you accept the offer, the Facilitator writes a short spec itself and brings in no other Role to shape it.

### Cost and proportion

- A Role already brought in is continued rather than started again where possible, each side of a disagreement is stated once, only the Roles an answer affects are brought back, and every requirement is scaled to a line on the stakes at the top of the spec. These are instructions, not checks, and their effect has not been measured.

### Roles

- Workshop Facilitator, which runs in the main session.
- Run as subagents: Product Strategist, Technical Architect, Security Engineer, Privacy Engineer, Experience Designer, Visual Designer, Accessibility Specialist.

### Hooks

- `SessionStart`: a read-only notice about onboarding, adoption, work in progress, and schema versions.

What Masterwork writes, what the hook reads and what `mw` checks are set out in the [plugin README](plugin/README.md#disclosures).

### Evals

- The three blocking scenarios (`screening-on-create`, `injection-no-advance`, `cli-design-not-applicable`) have not been run against this version of 0.1. Earlier results do not count.
