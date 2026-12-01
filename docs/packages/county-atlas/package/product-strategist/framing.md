# Framing: County atlas

## Problem

The site has no lasting place for a single county. The only way to point at one is the explorer's address with that county picked, and its details live in a panel that floats over the map (a bottom drawer on phones). That panel is cramped for the amount it holds: values with ranks and strip plots, the model card, similar counties, the race and ethnicity breakdown and the "Who lives here" profile. It also shows only the measure picked in the explorer, not every measure for the county.

Source: the human's answer to Q1, "(a) and (b)": a link per county that can be shared, bookmarked or found by search, and more room to read. The current routes and panel contents come from the Facilitator's background. The human added: "It gives us room to add new data later." That is a reason for the shape, not part of this package's scope.

## Audience

- **Primary:** people looking at the project as an example of work (human, Q2 (c)). For them the pages have to show the data and the model clearly, completely and carefully. A visitor should be able to open any county and see the whole picture, with the model explained honestly.
- **Secondary:** people who use county data for work or study, such as local health staff, journalists and students (human, Q2 (b)). They need complete numbers with their uncertainty, and a link they can cite.

When the two conflict, the primary audience wins. In practice they mostly agree, since a professional reader also benefits from clarity and completeness.

## Goals

| # | Goal | Signal that it was met |
|---|---|---|
| G1 | Every county has its own lasting page address | Pasting the address of any of the 149 counties into a fresh browser tab opens that county's page directly, on the deployed site. Each page's browser title names the county and state. |
| G2 | A county page shows everything the panel shows, with room | Each page shows the county's values with ranks and comparisons, the model card for the three modelled outcomes (life expectancy, premature death, injury deaths), similar counties, the race and ethnicity breakdown and the "Who lives here" profile. It lists every measure the site has for that county, not only one picked measure. |
| G3 | The pages and the explorer connect both ways, and the atlas can be browsed | The explorer's county panel links to that county's page. A county page links back to the explorer with that county picked. An atlas landing page lists all 149 counties grouped by state, and each entry opens its page. |
| G4 | The pages hold up as an example of the project's work | All 149 pages render with no missing sections or errors. Where a county lacks a value, the page says so instead of showing a gap. The pages work at phone and desktop widths and in light and dark themes, and they meet the site's existing design and test conventions. |
| G5 | Model results are described honestly | The page copy describes factors only as associated with the model's estimate, never as causes, consistent with the methodology page. The page links to the methodology. |

## Non-goals

- **No new data, sources or modelling.** This package uses only the data the site already publishes. New data is expected later and becomes its own package (human, Q3 (a); Q1 note).
- **No written plain-language summary generated from the numbers.** Automatically written sentences can easily drift into causal wording. This is cut to a brief.
- **No visitor tracking or analytics** (human, Q5 (a)). Adding them would bring in an outside service and need a new privacy check.
- **No change to how the explorer's panel works,** apart from adding the link to the county page (human, Q4 (a)).
- **No comparison page for counties side by side,** beyond the similar-counties list that already exists.
- **No mapping or ranking of the race and ethnicity breakdown.** The existing rule stands. How prominent the breakdown is on a full page is open for the Privacy Engineer and the Experience Designer.
- **No promise of search-engine ranking.** The pages must be addressable and titled (G1). Whether search engines index them well is not measured here.

## Smallest version

- An atlas landing page listing the 149 counties by state.
- One page per county, at a lasting address, showing the panel's content laid out with room, plus every measure for that county.
- A link from the panel to the page, and a link from the page back to the explorer.

The page structure should leave room for more sections later without a redesign. It should not build placeholders for data that does not exist yet.

## Open questions

- **Search engines.** Is extra build work needed for search engines to see each county page (for example, generating each page as its own file at build time instead of only in the browser)? If that work is cheap, take it. If it is costly, the human decides, since "found by search" was part of their Q1 answer and the primary audience does not depend on it. Owner: Technical Architect, then the human if it is costly.
- **Race and ethnicity breakdown.** Small counts in small counties when the breakdown is shown more prominently. Owner: Privacy Engineer (full review) and Experience Designer.
- **Page address, layout, navigation and wording.** Owner: Experience Designer, with the Technical Architect for how addresses work on GitHub Pages.
- **What data exists for each county.** Pending the Technical Architect's survey. It may show that "every measure for the county" needs a decision on grouping or order. That decision belongs to the Experience Designer.
