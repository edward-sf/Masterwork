# County atlas: Masterwork session summary

Date: 2026-11-30 · Project: pnw-health-dashboard

## 1. The request as first typed

> I would like to add an atlas section with dedicated pages for each county, which will display detailed health and model data for that county.

## 2. The questions asked

| # | Question | Answer |
|---|---|---|
| 1 | A short spec, or the full team? | "bring in the full team" |
| 2 | What does a county page give people that the site doesn't today? | A lasting link and more room to read, with room to add data later |
| 3 | Who is the main reader? | People viewing the project as an example of work, then people who use county data |
| 4 | What should a county page show? | The recommendation: the panel's content with room, plus every measure |
| 5 | How should pages connect to the explorer? | The recommendation: keep the panel, add a link, add a landing page |
| 6 | How will you know it worked? | The recommendation: repeatable checks, no visitor tracking |
| 7 | Should county pages preview properly when shared and be findable by search? | Yes, with the per-county build step |
| 8 | Should county pages show the race and ethnicity breakdown? | Yes, as its own section |
| 9 | Should architecture assess hosting? (asked after the question about leaving GitHub Pages) | No |
| 10 | Is WCAG 2.2 AA the accessibility standard? | Yes |
| 11 | Is this spec right? | Yes |
| 12 | How do you want to build it? | As M15, pausing after the plan; later, without the workflow |
| 13 | Does the plan capture what you want? | Yes |
| 14 | Should the spec change to match the build, or the build to match the spec? | Change the build |
| 15 | Shall I write these into your project? | Yes |

Questions 2 to 6 came from product, 7 from architecture and 10 from accessibility. Question 8 was raised after privacy found the panel no longer shows the breakdown. The rest came from the facilitator or the builder.

## 3. How long it took

There is no total, because the session has no timestamp for when it started or for the time spent waiting on answers. What can be measured:

- **Team working time:** about 26 minutes across 14 runs. The longest were architecture's two passes, at about 3.5 and 6.5 minutes. Some runs overlapped, so the wall-clock time was less.
- **The build:** the first task's tests ran at 11:26 and the throttled browser run started at 11:44, so the eight tasks took a little over 20 minutes, plus the later fixes.

## 4. Whether any Role needed something it could not reach

Yes, several did. None asked for anything to be fetched from outside the machine, so no permission was needed for that.

- **Technical Architect:** it couldn't run a build, open the data or reach the web. That left bundle sizes, whether any county is in the model's excluded list, and how GitHub Pages serves the county files all unchecked.
- **Accessibility Specialist:** it couldn't check any browser or screen-reader behaviour, or read the components. It attached a test to each claim.
- **Experience Designer and Visual Designer:** they couldn't read the code, so they assumed the category names, which charts use the charting library, and which icons exist. Architecture's code check answered these and corrected several.
- **Privacy Engineer:** it couldn't confirm the source's small-number threshold, or whether the raw source file ever pairs a "suppressed" flag with a value.
- **Security Engineer:** it couldn't confirm that every pipeline fetch uses HTTPS.
- **Product Strategist:** nothing.

The two screening passes also noted they judged the one-sentence idea only, since they weren't allowed to read the code.

Settled during the build: the bundle sizes (JavaScript 829.57 kB before and 853.69 kB after), and that no county is in the excluded list.

Still open: the GitHub Pages check after release, privacy's two points, security's HTTPS point and all manual screen-reader behaviour.

## 5. The Masterwork package

`county-atlas`, titled "County atlas pages". It is finished and sits in `.masterwork/archive/county-atlas`.
