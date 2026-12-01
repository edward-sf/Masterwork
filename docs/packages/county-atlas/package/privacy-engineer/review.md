# Privacy review: County pages (county-atlas)

## Scope

A full review on one point, as the screening note asked: the race and ethnicity breakdown now gets its own section on a per-county page at a lasting, shareable address that search engines can index. I also checked the rest of the settled design for anything that changes the privacy picture.

Read: `package:spec.md`, `package:decision-log.md`, `package:experience-designer/flows.md` (Race and ethnicity, F2 filter, F7 not-found, F8 missing-value rules), `package:experience-designer/copy.md`, `package:technical-architect/design.md`.

Codebase, read-only and structure only (no data files opened): `schema/strata.schema.json`, `web/src/panel/RaceBreakdown.tsx`, `web/src/pages/methodology/RaceBreakdownSection.tsx`, `pipeline/src/pnw_health/strata.py`, `pipeline/src/pnw_health/sources/chr.py` (strata parse and flag handling), and `docs/superpowers/specs/2026-11-12-m10-race-outcomes-who-lives-here-design.md`.

Stakes, from the spec, which I accept: a public, read-only static site that shows only published aggregate county statistics and model output. It has no accounts, stores no user input and holds no personal data.

## Correction to the premise

The task asks whether the page discloses anything "beyond what the panel already shows". The panel shows no race breakdown today. M13 removed it (`RaceBreakdown.tsx` is not used anywhere), and the Methodology page says so in as many words. The county page will therefore be the first place the site shows these figures. They are already public in two places, though: every visitor downloads `strata.json` with the other data files, and County Health Rankings (CHR) publishes the same figures nationally. The page shows them to more people and makes them easier to find. It does not make them more public.

## Data touched

| Category | Source | Purpose | Storage | Access | Third parties | Retention | User control |
|---|---|---|---|---|---|---|---|
| County outcome rates by race and ethnicity group (5 CHR measures, up to 7 groups, with value, range and unreliable flag) | CHR's published county file, current year only | To show how a measure differs between groups within one county | `strata.json`, built by the pipeline and served statically | Public | None new. The page makes no outside requests | Replaced at each data build. No history is kept | Not applicable: these are aggregate statistics, not data about a person |
| County population profile (Who lives here: population, age and sex, race shares and others) | Census ACS | Context for the other numbers | `values.json` | Public | None | Replaced at each data build | Not applicable: aggregate |
| County name, state and code in the address, the title and link-preview tags | Census geography | Lasting, citeable link | Build-time HTML shells, `counties.topojson` | Public | Whoever a visitor shares the link with sees the preview. That is the visitor's own choice | Replaced at each build | Not applicable: public geography |
| Filter text typed on the landing page | The visitor | To narrow the list of 149 names | Component state in memory only. Not in the address, not stored, not sent (flows F2.7) | That visitor's own tab | None | Gone when the page closes | Clear button, Escape |
| Address text echoed on the not-found page | The visitor | To say what was looked for | In memory only, shown as plain text and cut to 60 characters | That visitor's own tab | None | Gone when the page closes | Not needed |
| Visitor requests (IP address, user agent) | The visitor's browser | Serving the site | GitHub Pages' own logs | GitHub | GitHub, as host. This already applies today and is unchanged | Set by GitHub | Not changed by this package |

No category is about an identified or identifiable person. The site collects nothing, so the visitor rows only confirm that the new interactions create no data.

## Findings

1. **Showing the figures on a lasting, indexed page reveals nothing about any person.** The figures are rates such as life expectancy, years of life lost, percent of low birth weight and deaths per 100,000, never counts of events or people. The source has already applied its own small-number rule: CHR leaves a group blank when there are too few cases. The pipeline turns a blank into null, and the page shows null as "Not reported". So a rate in the smallest counties still rests on at least as many events as CHR's threshold. It does not say whether any one person died or had a low-birth-weight baby. Indexing changes who can find the figures, not what can be learned from them. The real risk at this scale concerns groups, not individuals: a figure for a small group in a named county, quoted out of context. The design already handles that the right way. The note comes before any figure, groups stay in source order with none highlighted, and nothing is ranked, mapped, compared or added to similar counties. *Unchecked:* I could not read CHR's documentation, so I have not confirmed its exact suppression threshold for each measure. The conclusion does not depend on the exact number, only on CHR blanking small cells, which `chr.py` and the M10 spec both record.

2. **One new way to infer something would be for the page to combine figures.** The same page shows Who lives here, with total population and race shares, next to the breakdown. Multiplying a group's population share by the county population and by a group's rate gives a rough count of events within the group. That count would always be at or above CHR's threshold, so it identifies no one, and the design does not compute it. But derived counts, differences or ratios between groups are the one step that would make the page say more than the source does, and in the smallest Alaska areas they would be the least stable numbers on the page. Requirement R1 rules them out. Today this costs nothing, because the design shows only what `strata.json` holds.

3. **Ruling on the Experience Designer's question: show unreliable values, don't hide them as "Not reported".** CHR's unreliable flag (value 1, carried only for premature death) is about precision: the range is wide because the figure rests on few events. It is not a disclosure flag. Suppression, CHR's value 2 or a blank, is the disclosure rule, and it is already applied before the data reaches the site. Hiding a value the source publishes would protect no one: the value stays in `strata.json`, which every visitor downloads, and in CHR's own file. It would also make the page untrue, because "Not reported" would claim the source didn't report something it did, and that contradicts Methodology ("These estimates keep their value"). The honest treatment is the one the design already has: value, range and the word "Unreliable estimate", under the framing note that small groups rest on few people. See R2.

4. **Previews and search snippets show text without the framing note.** Chat apps, social sites and search results show the title and description away from the page. If a shell's meta description or `og:description` ever included a figure, especially a race-group figure, it would travel without the note and the range. The design doesn't propose this, but nothing rules it out yet. See R3.

5. **Methodology will become untrue.** `RaceBreakdownSection.tsx` says "The Explorer's county panel does not show these breakdowns." That stays true, but a reader who finds the figures on a county page should find Methodology describing where they appear. This is about being honest about what is shown, so I recommend a one-sentence change rather than requiring it. The Experience Designer owns the wording.

6. **The landing-page filter, no tracking, no outside requests, and the HTML shells change nothing.** The filter text stays in the tab. The not-found echo is the visitor's own text, shown as plain text and never stored. The shells carry public county and state names. The existing check that no request leaves the site's own origin covers the new pages (experience acceptance 13). Collapsed sections aren't remembered, and no new storage is added. GitHub Pages' own request logs already exist and are unchanged. An optional sitemap would list public county addresses only, which is fine.

7. **Existing pipeline gap, outside this package, unchecked.** `chr.py` marks a race value unreliable only when CHR's flag is 1. If CHR ever published a value with flag 2 (suppressed), the pipeline would export it as an ordinary value. I could not check whether the current CHR file ever does this, since I have no shell and did not open the data. CHR normally leaves suppressed cells blank, and the file is public anyway, so this is not a privacy risk at these stakes. It is a correctness gap that would show a figure the source meant to hold back. See the recommended brief below.

## Requirements

Each is testable and scaled to the stakes. Proposed as spec acceptance criteria.

- **R1. The race section shows only what the data file holds for that county.** It shows, for each group, the value, the range, the unreliable word, or "Not reported", and the county overall row. It never computes or shows counts, differences, ratios or gaps between groups, or any figure that combines the breakdown with Who lives here. *Test:* a component test on a fixture county checks that every number in the section equals a value or range in the fixture's strata entry or the county's overall value. *Why:* figures derived from small groups are the only way the page could reveal more than the source does. *Cost:* none. The design already works this way, and this makes it a test.
- **R2. Unreliable group values are shown, not hidden.** A group with a value shows its value, its range and "Unreliable estimate" when flagged. "Not reported" appears only for a group whose entry is null. *Test:* a fixture county with an unreliable group and a null group renders the value, the flag and "Not reported" for the null group only. *Why:* finding 3. *Cost:* none. This is the design's current rule.
- **R3. Shell and preview text carry no health figures.** In each county shell, the `<title>`, meta description, `og:`/`twitter:` tags (and the sitemap, if one is added) contain the county name, the state and fixed wording only. They never contain a measure value, a model figure or anything from the race breakdown. *Test:* the shell-generator unit test checks that the generated head contains no digits other than those in the site name or the address. Or, more simply, it checks that the description is the fixed template with the name filled in. *Why:* finding 4. *Cost:* none, beyond one assertion in a test that is already planned.
- **R4. The filter text stays in the tab.** After typing in "Find a county", the address is unchanged, nothing new is written to local or session storage, and no request is made. *Test:* an e2e or component check after typing. *Why:* confirms flows F2.7 and keeps the "stores nothing" claim true. *Cost:* a few lines in a test that is already planned.

## Only at higher stakes

None of this is required here.

- The site's own minimum-population or minimum-events rule on top of CHR's suppression, for example hiding a group's figure when the group's population in the county is below some number.
- A `noindex` on the race section or the county pages. Not needed: the figures are public from the source, and indexing reveals nothing new.
- A short privacy notice saying the site collects nothing and naming the host's request logs.

**Recommended brief, not required:** the pipeline should treat a CHR flag of 2 (suppressed) as no value, so it becomes null and shows as "Not reported", with a test. It needs a pipeline change, so it falls outside this package. First check, from the raw CHR file, whether any race column for premature death has flag 2 next to a value.

## Outcome

Met by requirements (R1 to R4). No objection. Showing the race and ethnicity breakdown as its own section on lasting, indexable county pages raises no disclosure concern at these stakes, because the figures are published rates with the source's suppression already applied. The design's framing (note first, source order, nothing ranked or mapped) is sound. Unreliable values should stay visible with their flag. No PRIVACY.md draft, per D-002.
