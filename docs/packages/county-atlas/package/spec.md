# Spec

Stakes: a public, read-only static site on GitHub Pages, used by anyone curious about county health in Washington, Oregon, Idaho and Alaska. It holds only published aggregate county statistics (CDC PLACES, County Health Rankings, Census ACS) and model output, with no accounts, no user input stored and no personal data. It is exposed to the open web, but there is no server and nothing to write to.

## Intent

The request, as written:

> I would like to add an atlas section with dedicated pages for each county, which will display detailed health and model data for that county.

Restated: add an atlas section to the site with one page per county (149), each showing that county's health data and model results in more detail than the explorer's county panel.

Give each of the 149 counties its own page at a lasting address, so a county can be shared, bookmarked and cited, and its full health and model data can be read with room. Today the only per-county address is the explorer's query string, and the detail sits in a panel over the map. The pages are laid out so new data can be added later, but this package adds none. Framing: `package:product-strategist/framing.md`.

## Who it's for

Mainly people looking at the project as an example of work, who need each county shown clearly, completely and honestly. Next, people who use county data for work or study (local health staff, journalists, students), who need complete numbers with their uncertainty and a link they can cite. Where the two conflict, the first group wins.

## Scope

The section is called "Counties" in the menu. The details below are summaries; the cited files are the full design.

- **Addresses** (`package:experience-designer/flows.md`, `package:technical-architect/design.md`):
  - The landing page is `/counties`. A county is `/counties/<st>/<county-name>`, for example `/counties/wa/king-county`: lowercase postal code, then the full Census name, hyphenated, with its suffix.
  - `/counties/<5-digit-code>`, upper-case addresses and trailing slashes redirect to the full address, replacing the history entry and keeping search and hash.
  - A state-only address such as `/counties/wa` redirects to that state's section of the landing page.
  - An address that matches no county shows a "County not found" page inside the section.
- **Landing page:** four state sections with a "Jump to" row, county names in alphabetical order with no values or ranks, and a "Find a county" filter that changes no address, storage or request.
- **County page,** in this order, with an "On this page" list (a side rail on desktop, a closed disclosure on phones):
  1. Who lives here.
  2. What the model expects: the model card for life expectancy, premature death and injury deaths, stacked, each with a strip plot beside it. An outcome the model excludes for the county gets fixed wording, never the stored reason.
  3. All measures: the 29 non-demographic measures in four collapsible groups (Outcomes, Health behaviors, Access, Social & Economic). Each row has value, range with its own interval level, rank among counties with data, and a small position mark.
  4. Similar counties, as links to their pages.
  5. Race and ethnicity: each breakdown the data holds for the county, in source order, behind a framing note. This is the first place the site shows it; the explorer panel does not.
  6. Sources and method, with a link to the methodology.
- **Links both ways:** "Open county page" in the explorer's county panel, and "Show in the explorer" on the page, opening the explorer with that county picked.
- **Shared links:** a build step writes one HTML file per county from the built home page, so each address is a real page with the county's name in its title and preview text. No new dependency.
- **Methodology copy:** the sentences about where the race breakdowns and "Who lives here" appear are updated to mention county pages (`package:experience-designer/copy.md`).
- **Copy and visual treatment:** `package:experience-designer/copy.md` and `package:visual-designer/visual.md`. Existing tokens only, no new colour.
- **Structure:** built entirely in `web/`, in `web/src/atlas/`, from the five data files the site already loads, reusing the panel's components through optional props. No change to the pipeline, the schemas or the data. Build step, module layout, test plan and the project specs and README lines the PR must update: `package:technical-architect/design.md`. That file was finished before the security review and before the state-only redirect was decided; where they differ, this spec's Acceptance and `package:experience-designer/flows.md` win.

## Out of scope

- New data, sources or modelling, including all 9 model factors, similarity scores, national averages and trends over time (each needs an export-contract change).
- An automatically written county summary.
- Visitor tracking, analytics or any outside service.
- Any other change to the explorer's panel, including its wording.
- A side-by-side comparison of chosen counties.
- Mapping, ranking, sorting or comparing the race and ethnicity breakdown, or any figure derived from it.
- Previous and next links between counties.
- A change of hosting. The site stays on GitHub Pages.
- Any promise about search-engine ranking.
- A text position for measures that are not ranked (a known gap, accepted: their position is shown only by the mark).
- Hardening and checks that matter only at higher stakes, listed in `package:security-engineer/review.md` and `package:accessibility-specialist/review.md`.

## Acceptance

The full, testable lists are in `package:experience-designer/flows.md` (experience), `package:visual-designer/visual.md` (visual) and `package:accessibility-specialist/review.md` (accessibility, against WCAG 2.2 AA). The work is done when those hold and:

Product

1. Pasting the address of any of the 149 counties into a fresh tab on the deployed site opens that county's page, and its title names the county and state.
2. Every county page shows every section listed in Scope. A missing value is labelled in words, never shown as a blank or an error.
3. The landing page lists all 149 counties by state, and each entry opens the right page.
4. The county panel links to the county's page, and the page links back to the explorer with the county picked.
5. The pages work at phone and desktop widths and in light and dark themes, and follow the site's design system and test conventions.
6. All model copy describes factors as associated with the model's estimate, never as causes, consistent with the methodology page.
7. The site adds no tracking, no outside requests and no new dependency.
8. Each county page draws at most three charting-library charts, and the e2e tests stay well under their timeouts at the 4× throttle.

Privacy (`package:privacy-engineer/review.md`)

9. The race and ethnicity section shows only what the data file holds for the county: each group's value, range, "Unreliable estimate" or "Not reported", and the county overall row. It shows no derived counts, differences, ratios or gaps, and nothing combined with "Who lives here".
10. Unreliable group values are shown with their range and "Unreliable estimate". "Not reported" appears only for an empty entry.
11. Each county's title, description and link-preview tags carry the county and state name in fixed wording only, never a measure, model or race figure.
12. Typing in "Find a county" leaves the address unchanged, writes nothing to browser storage and makes no request.

Security (`package:security-engineer/review.md`)

13. Every value written into a county HTML file is HTML-escaped, lands only in title text or a double-quoted attribute, and is swapped in with a replacer function or split and join, never a replacement string. A test name containing `& < > " '` and `$&`, `` $` ``, `$'`, `$1` comes back exactly, and the file has the same script and meta elements as the home page.
14. The state and name parts of each output path are checked against fixed patterns and the file is checked to sit inside the built `counties/` folder; otherwise the build fails. Two counties with the same address, or malformed data, also fail the build. Missing data warns and skips.
15. The not-found page shows the address only as plain text, cut to 60 characters, never in an attribute, a link, the title or raw HTML. Its state link is built from the matched known state. A lint rule or source scan keeps raw-HTML rendering out of `web/src`.
16. Every redirect's path comes only from the county list or a fixed in-app path, with search and hash passed as separate fields. A test address carrying another site's address in its search and hash ends on the site's own origin.

After release

17. Once the first release reaches the live site, `curl -I` on a county address returns 200. This could not be checked during shaping. If it returns 404, links still work through the existing redirect but lose their previews, and the fix is a one-line change.

Not checked during shaping, for the build to confirm: bundle and data-file sizes, whether any of the 149 counties is excluded from a model today, find-in-page opening a collapsed group outside Chromium, and every screen-reader and browser behaviour in the accessibility review, each of which has a test there.
