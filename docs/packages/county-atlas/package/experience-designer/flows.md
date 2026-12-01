# Experience: County pages

Stakes: public, read-only static site, aggregate statistics only. Design is scaled to that: no accounts, no stored input, no personal data. Main reader: people looking at the project as an example of work; second: people using county data for work or study (D-004). Where they conflict the first wins: completeness and honesty, then ease of citing.

Accessibility standard: WCAG 2.2 level AA, committed by the human ("Let's go with (a)"). The design is written to it.

Facts from the Technical Architect's code check, which this design now follows: All measures lists the 29 measures whose manifest `profile` is empty, in the fixed group order Outcomes, Health behaviors, Access, Social & Economic (measures keep manifest order within a group). The 15 `profile` measures (14 Demographics plus age 65 and over) live in Who lives here. The page title separator is the site's `pageTitle()` middle dot, used by both the build-time files and the client. Ranks and the mark's range cover only counties that have data for the measure.

## Decisions in this proposal

1. **Section name: "Counties".** Menu item "Counties". Addresses `/counties/<state>/<county-name>`, for example `/counties/wa/king-county`.
   - Why not "Atlas": the site is "PNW Health Atlas" and Methodology says "How the atlas is built", so "Atlas" in the menu would name the whole thing as one part of itself. "Counties" says what a reader will find, matches the word they would search for, and reads well in an address. The human's "atlas section" was a working label, not a name they asked for. I accept the Technical Architect's recommendation.
   - `<state>` is the lowercase postal code (`wa`, `or`, `id`, `ak`). `<county-name>` is the full Census name lowercased, with spaces as hyphens and the suffix kept (`king-county`, `anchorage-municipality`, `kenai-peninsula-borough`, `juneau-city-and-borough`). Keeping the suffix avoids guessing which words to strip and is unambiguous across Alaska's area types. Punctuation is dropped (`Prince of Wales-Hyder Census Area` becomes `prince-of-wales-hyder-census-area`).
   - `/counties/<5-digit-code>` (for example `/counties/53033`) redirects, replacing the history entry, to the full address. So do upper-case states or names, and a trailing slash. The full address is the only one the site writes in links, titles and the landing page, so it is the one people copy.
   - The landing page is `/counties`.
2. **Reader-first order** on the county page (see Flows). Context, then the model, then all measures, then similar counties, then the race and ethnicity breakdown last.
3. **No Plot charts for the full measure list.** Only a lightweight inline mark per row (see section 8 below).
4. **Link wording:** "Open county page" in the explorer panel (the human's own words), and "Show in the explorer" on the county page.

No question for the human is needed. The race and ethnicity treatment is for the Privacy Engineer to confirm; my design takes the cautious end so it holds either way.

## Flows

### F1. Reach a county page directly (shared, bookmarked, cited link)
1. Reader opens `/counties/wa/king-county`.
2. The tab title already reads "King County, WA · PNW Health Atlas" (from the build-time HTML file written for each county, settled as "2a"; the client sets the same title once data loads). Shared links preview with that title and a fixed description (see Previews below).
3. While the five data files load, the page area shows "Loading data…" (the site's existing status line). The title does not change during loading.
4. Success: the page renders. On a direct load nothing moves focus: it stays where the browser puts it, at the top of the document (the existing route-focus behaviour does nothing on first render, and no code is added to force it). If the address has a hash (`#all-measures`), the page waits for that section to exist, opens its group if collapsed, then scrolls to and focuses it.
5. Failure, data does not load: the site's existing error page with its retry button. Title stays the county's. Recovery: "Try again", or the menu.
6. Failure, address matches no county: F7.

### F2. Browse from the landing page
1. Reader chooses "Counties" in the menu. Landing page opens at `/counties`.
2. The page shows a one-sentence intro, then "Find a county" (a text box), then four state sections, in order Alaska, Idaho, Oregon, Washington (alphabetical by full state name, matching the data's four states). Above them is a short "Jump to" row of the four state names, each with its county count.
3. Each state section is a heading ("Washington, 39 counties") and a list of the county names in alphabetical order, full Census name ("King County", "Anchorage Municipality"). Each name is a link to that county's page. The lists wrap into columns at desktop width and a single column on phones.
4. Entries show the name only. No values, ranks, colours or sort controls: ranking 149 counties on the landing page would invite reading it as a league table, and the site's explorer already does comparison.
5. Typing in "Find a county" narrows all four lists live to names containing the typed text (case-insensitive; the suffix words are part of the name and still match). State sections and their Jump chips with no match are hidden with `display:none`. While filtering, a state heading reads "Washington, 3 of 39 counties". The label is a real visible label bound to the input, and the filter sits in a `role="search"` region.
   - **Announcements:** a status region (`role="status"`) is always in the page and empty until the box has text, so nothing is announced on load. The count ("3 counties match") and the no-match sentence are both announced through it, after a pause of about 400 ms from the last keystroke, not on every key.
   - **Clear** is shown only when the box has text. Activating Clear empties the box and returns focus to the input. **Escape** in the box does the same, and with an empty box does nothing.
6. If nothing matches: "No county matches "xyz". Check the spelling, or clear the box to see all 149." No dead end: the Clear button is next to the message.
7. The filter text changes no address, is stored nowhere (no local or session storage) and triggers no request.
8. Choosing a county opens its page (F1, step 4).

Why a filter and not just lists: 149 names is too long to scan on a phone, but small enough that a plain text filter is all that is needed. No search by value, no map on this page.

### F3. Read a county page (structure and order)
Page heading: "King County, WA", with "Washington" in a line beneath (for readers who do not know the postal code), then the actions: "Show in the explorer" and "Methodology". A quiet "All counties" link sits above the heading as a breadcrumb: "Counties / Washington / King County" (Counties links to `/counties`, Washington links to the landing page at that state's section).

The breadcrumb, "On this page" and "Jump to" are labelled navigation landmarks, not headings; the headings run h2 (page), h3 (sections), h4 (outcome cards, measure categories) and h5 (factors), with none skipped, including inside the model cards. Lists that lose their bullets (landing names, breadcrumb, rail) keep list semantics (`role="list"`).

Then "On this page" (in-page navigation, see F6), then the sections in this order:

1. **Who lives here.** The existing profile of demographic measures, as now. First because every other number is easier to read once you know what kind of place it is. It is the home of the demographic measures, so those are not repeated in section 3.
2. **What the model expects.** A short plain-language intro, then three model cards, one for each outcome (life expectancy, premature death, injury deaths), stacked, each with its own subheading and no outcome switcher. Each card is the existing model card: actual value, the model's estimate, the gap, the factors associated with the estimate, and the uncertainty wording. This sits second because the model and its careful wording are what the project is most distinctively about, and the first reader group looks for exactly that. An intro sentence states the "associated with, not causes" rule once at the top and again in each card's factor heading (copy.md). Under each outcome's heading sit its strip plot (where the county falls among counties with data) and then its model card. If a county has no model result for an outcome, the card is replaced by a note in fixed wording for one of two cases: the outcome figure is not reported for this county, or it is reported but some measures the model needs are missing. The reason text in the model data is never shown, because it is a national sentence that mentions another state (copy.md).
3. **All measures.** Every measure the site has for this county that is not in Who lives here, in four groups in this fixed order: Outcomes, Health behaviors, Access, Social & Economic. Each group is a subheading with a count ("Outcomes, 6 measures"). See "How every measure is read" below.
4. **Similar counties.** The five peers and the basis for choosing them, as links to their pages, with their values for the three modelled outcomes in columns (not just one measure). This is the main way to move on to another county.
5. **Race and ethnicity.** Last, with a short framing note before any numbers. See "Race and ethnicity".
6. **Sources and method.** Short: "Data sources and years" pointing to the Methodology sections, and the date the data was built (from the manifest). No new content, just the citeable facts: the page address, data build date.

### How every measure is read (section 3)
- One visible line above the first category explains the mark (see copy.md): the dot is a position between the lowest and highest values among counties with data for that measure, not a judgement. It does not say "all 149", because most measures have fewer counties with data.
- One list per category. Each measure is one row, in a real table (explicit table, row, columnheader, rowheader and cell roles so the phone layout keeps them) with columns on desktop: Measure, Value, Range, Rank. The measure name is the row header. Every row has the same four cells. On phones each row stacks: measure name, then value, then a smaller line with range and rank, each labelled in text. The Similar counties table follows the same rule, as one set of markup.
- **Category heading:** an h4 that contains a button. The button's name is its visible text ("Outcomes, 6 measures") and never changes; "Hide" and "Show" are visual only and `aria-expanded` carries the state. The group's content is hidden in a way find-in-page can still open.
- **Repeated links and ⓘ buttons name their measure** ("Why? Median income is not available", "About Median income"), using visually hidden text where the visible text is short.
- **Measure**: the label, with the existing ⓘ for the description and source. Source and year are shown once under a group's subheading only when every measure in it shares them (in practice, Health behaviors); in the other groups each row's ⓘ carries its own source and year. This keeps every row short and always true.
- **Value**: formatted by the existing formatter, with its unit.
- **Range**: the interval from the data as text, "3.1 to 4.4". Where the data has none, the cell stays in the row, empty (not a dash), so every row has the same cells; on phones its label is hidden when empty. The interval level differs between measures (90%, 95%, or none), so it is shown on each row that has a range, in the cell ("3.1 to 4.4 (90% interval)"), formatted from the measure's own level in the manifest, never typed in. A short note under the intro says ranges are confidence intervals and that some measures have none.
- **Rank**: the existing rank summary exactly as the panel writes it, counting only counties with data (for example "10/139 counties"; never a typed-in 149): the short form is hidden from assistive technology and the full label is visually hidden text (never an aria-label on a plain span). For measures where neither higher nor lower is better the rank cell says "Not ranked" with the reason in the ⓘ, matching the panel, which shows no rank for neutral measures.
- **Mark**: a thin inline bar on the row, a dot at the county's position between the lowest and highest values among counties with data, drawn as a lightweight element, not an Observable Plot. It supports the number and is hidden from assistive technology; for ranked measures the rank text says the same thing in words. For "Not ranked" measures the dot is the only place the county's position appears: a known, accepted gap at these stakes (recommended as a later brief). It is one fixed colour from the tokens (the direction colours stay with the explorer's map).
- **Flags**: "Unreliable" (source's own flag) appears as a word in the row with a link to the methodology section, never colour alone. Valdez-Cordova legacy values read "Former Valdez-Cordova area only" with the existing value and link.
- **Missing**: "Not available" in the Value cell, with the methodology link "Why?" (suppression). Never blank, never "NaN", never an error.
- Rows are not sortable and not rankable across measures, so no controls to design.
- Because 44 measures is long, each category group is open by default (the page is a reference, and "every measure" is the human's request), but each group heading can collapse for readers who want to skip. Collapsed state is not remembered.

### Charts: what the reader needs
The reader needs one chart that shows a number's place in the field, and only for the numbers they are studying. Proposal:
- Three Plot strip plots, one beside each model card under that outcome's heading (the existing strip plot; the page places one per outcome, as the card itself draws no Plot chart). These are the only Plot charts on the page. Each strip plot's text alternative names the measure and gives the lowest and highest values; the factor bars and range chart already have text equivalents.
- Everything in "All measures" uses the inline mark above (a CSS or inline SVG element, as RaceBreakdown and WhoLivesHere already do). That is about 40 cheap elements instead of about 40 Plot calls.
- If a reader wants the full distribution of one measure, the row's ⓘ popover ends with "See this measure on the map" (named with its measure) linking to the explorer with that measure and county picked. That uses the explorer's existing strip plot. The existing ⓘ is a popover opened by click or key and closed with Esc, and already holds a link elsewhere, so the link stays.
- Each model-card chart has a text alternative naming the outcome, or is hidden from assistive technology because the same facts sit in text beside it; nothing is available only on hover.
This is also lighter for theme switching, since the marks are redrawn by CSS.

### Race and ethnicity (section 5)
- Placed last and given a heading and a three-sentence note before the figures (copy.md): what the numbers are, that small groups rest on few people, and that groups are not ranked or compared with other counties here.
- Up to five breakdowns appear, one per measure, in source order. Each has its own h4 that names the measure ("{Measure}, by race and ethnicity (CHR {year})"), so the five are told apart.
- Groups appear in the order the source gives them, never sorted by value, and no group is highlighted. The first, bold row in each breakdown is the "County overall" row, not a group.
- This is the first place the site shows these figures: the explorer panel dropped its breakdown in M13 and does not show one. Nothing on the page refers to the panel as showing it. The human decided ("1a") that county pages show it, as its own section at the end.
- Each figure shows its value and range as text beside the bar, and the source's unreliable flag as the word "Unreliable estimate". Groups flagged unreliable keep their value and range (Privacy Engineer's ruling). "Not reported" appears only for a group whose value is empty.
- The section shows only what the data holds for that county: each group's value, range and flag, and the county overall row. It shows no counts, differences, ratios or gaps, and nothing combined with Who lives here.
- Not mapped, not ranked, not compared to other counties, not in the "All measures" table, and not in similar-counties columns.
- Bars and dots are hidden from assistive technology; value, range and flag are all text.
- If the county has no breakdown at all for any measure, the section shows one line (copy.md) instead of disappearing, so the reader knows it was looked for.

### F4. Explorer to a county page
1. A county is picked in the explorer; the panel shows as now.
2. The panel header gains one text link, "Open county page", placed under the county name, not an icon alone. It opens `/counties/<state>/<name>` in the same tab (a normal link, so middle-click and copy link work).
3. The panel does not change otherwise. On phones the link is in the drawer header and has a target tall enough to tap.
4. Back button returns to the explorer with the county still picked, since the address `?c=` is untouched.

### F5. County page to the explorer, and between counties
1. "Show in the explorer" opens `/?c=<fips>`, the map with this county picked and its panel open. It sits beside the heading and is repeated once at the end of the page.
2. The menu item "Explorer" keeps its existing behaviour (returns to the last explorer search).
3. Similar counties are real links to their pages. The page state is keyed by county, so collapsed groups, the highlighted rail item and the "On this page" disclosure all reset. After activating one, focus moves to the new page heading and the window scrolls so the heading and breadcrumb are on screen.
4. There is no previous/next county and no geographic-neighbour list: the data holds no adjacency and an alphabetical next-county has no meaning to a reader. Moving on is by similar counties, by "All counties" (breadcrumb), or by "Counties in Washington" (breadcrumb state link).

### F6. In-page navigation
- "On this page" is a short list of links to the sections: Who lives here, What the model expects, All measures, Similar counties, Race and ethnicity, Sources and method. Under "All measures" the category names are listed as sub-links.
- Desktop: a list in a left rail that stays visible while scrolling, with the section in view marked as current.
- Phone: the list is a collapsed "On this page" disclosure at the top of the page, closed by default, closing itself after a link is chosen. Closing must not drop focus to the page body: choosing a link ends with focus on the target heading (or on a category's toggle button). No sticky bars covering content.
- Only one "On this page" list is available to assistive technology at a time (the one not in use is `display:none`). Landmarks are named "On this page" and "Breadcrumb".
- A link to a category inside a collapsed group opens the group first, then focuses its toggle button. A cold load with the hash does the same (F1 step 4).
- Each section heading has an id so a link to `/counties/wa/king-county#all-measures` works and can be cited. Anchors scroll with an offset so the site header does not cover the heading.

### F7. An address that matches no county
Covers: unknown state, unknown name, a code that is not one of the 149, a malformed address.

**State only:** `/counties/wa` (a valid state, no county) is not an error. It redirects, replacing history, to the landing page's Washington section (`/counties#washington`), which is what someone trimming a county address back expects. A state that is not one of the four goes to not-found. (The Technical Architect's default was not-found with the state link; I choose the redirect because it costs one rule and avoids an error page for a reasonable guess. If it objects, the fallback is its default.)

1. The page opens inside the section (menu keeps "Counties" current), title "County not found · PNW Health Atlas".
2. Heading "County not found", a sentence saying what was looked for and why it failed, and what to do (copy.md).
3. Actions: the filter box from the landing page is not repeated; instead link "Browse all counties". If the state in the address is valid, also "Counties in Washington" linking to that state's section. A third link, "Open the explorer".
4. The page says nothing about the address beyond echoing the text typed, shown as plain text and never as HTML, truncated to 60 characters.
5. Recoverable cases are not shown this error: a valid county code, wrong capitalisation, or a trailing slash all redirect to the proper address (decision 1). The redirect replaces history, keeps any hash and search, and shows no intermediate page, so focus is set once, on the final page's heading (when the hash is kept, the hash behaviour in F1 step 4 applies instead).
6. The not-found heading is the page heading for focus: on a direct load focus is not moved; when reached by following a link inside the site, focus moves to it.
7. Status code: when an HTML file does not exist for the address, the host answers 404 and the existing redirect brings the reader here. That cannot be changed from the front end and is acceptable.

### Previews (shared links and search results)
Each county has its own build-time HTML file (settled as "2a"), so a shared link previews with the county's title and a fixed description. The title, description and link-preview tags carry only the county name, state name and fixed wording, never a figure of any kind (no measure value, model figure or race figure; a sitemap, if added, lists addresses only). The description is the same sentence for every county with only the name filled in (see copy.md), so the page title in the tab and in the preview match. Names are escaped when written into the HTML.

### F8. Loading, error, missing and edge states
| Situation | What the reader sees |
|---|---|
| Data loading | "Loading data…" (existing), page title the county's from the build-time HTML file, or "Counties · PNW Health Atlas" on the landing page |
| Data failed | The existing error page with retry |
| A measure missing for this county | "Not available" in its row, with "Why?" link |
| Valdez-Cordova legacy value | "Former Valdez-Cordova area only" with value and year, as the panel does |
| No model result for an outcome | A note in place of the card, in fixed wording for "figure not reported" or "needed measures missing" (never the model data's reason text) |
| Fewer than five similar counties | "Not enough data to find similar counties." (the panel's existing sentence) |
| No race and ethnicity data | One line in section 5 |
| Filter finds nothing | "No county matches ..." with Clear |
| Page rendering fails | The existing route error boundary, fresh per address |

### Page titles
- Landing: "Counties · PNW Health Atlas"
- County: "King County, WA · PNW Health Atlas"
- Not found: "County not found · PNW Health Atlas"
All three come from the site's one `pageTitle()` function (middle dot), used by the build-time files and the client alike, so they never differ or flicker.

## Phone and desktop (flow and structure only)
- One column of content on phones, in the order above. On desktop the same order, with the "On this page" rail on the left and the content to its right at a comfortable reading width. The model cards and the measure tables are not placed side by side, so reading order stays the same on both.
- Measure rows stack on phones (name, value, then range and rank on a smaller line). Tables are real tables with headers on desktop; on phones the stacked form keeps header meaning by labelling each piece in text, not only by position.
- Touch targets for links and the disclosure are at least the site's existing minimum.
- Nothing depends on hover: the ⓘ opens on tap.
- Both themes: the marks and flags use tokens only. The Visual Designer decides treatment.

## Surface summary
| Address | Page |
|---|---|
| `/counties` | Landing |
| `/counties/<st>/<county-name>` | County page |
| `/counties/<5-digit-code>` | Redirects to the county page, or the not-found page |
| `/counties/<st>/<county-name>#<section-id>` | A section, ids: `who-lives-here`, `model`, `all-measures`, `similar-counties`, `race-and-ethnicity`, `sources` |
| Menu | Explorer, Counties, Methodology, About |
| Panel | New link "Open county page" |

## Methodology page: one-line update
In `RaceBreakdownSection` replace the sentence "The Explorer's county panel does not show these breakdowns." with: "The Explorer's county panel does not show these breakdowns; they appear in their own section on each county page." The sentence about "Who lives here" in the county panel gains "and on each county page". (The source of the breakdowns, the "keep their value" rule and the "associated with" wording on that page are unchanged.)

## Vocabulary
- **Counties** (menu and section): new. The reader's word. Not "Atlas" (see decision 1).
- **County page** (the link and the thing): used consistently; "atlas page" is never user-facing.
- **Open county page** / **Show in the explorer**: a matched pair, one for each direction. "Explorer" matches the menu.
- **What the model expects**: heading for the model section. Plainer than "model results", says it is an expectation, not a fact.
- **All measures**: the full list. "Measures" matches the explorer's own word.
- **Not available**: the one phrase for a missing value. The panel today says "Suppressed or not available"; the page uses "Not available" in the cell and the "Why?" link carries the suppression explanation. Keeps cells short. (A small inconsistency with the panel; I recommend changing the panel's phrase too only in a later package since the panel is out of scope.)
- **Not reported**: used only in race and ethnicity for a group whose value is empty.
- **Similar counties**: unchanged.

## Acceptance (experience, testable)
1. Opening `/counties/<st>/<name>` for each of the 149 counties in a fresh tab shows that county's heading, and `document.title` is "<Name>, <ST> · PNW Health Atlas". `/counties/wa` lands on the Washington section of the landing page.
2. `/counties/<5-digit-code>`, an upper-case address and a trailing-slash address each end up at the one canonical address, and Back does not return to the redirecting address.
3. Every county page has, in this order, headings: Who lives here, What the model expects, All measures, Similar counties, Race and ethnicity, Sources and method. All three model outcomes appear, with no switcher.
4. Every manifest measure with an empty `profile` (29 today) appears exactly once in All measures, grouped Outcomes, Health behaviors, Access, Social & Economic, in a row with value or "Not available". No cell is empty, and none reads "null", "NaN" or "undefined".
5. A county with a missing measure, a legacy Valdez-Cordova value, an unreliable estimate, an excluded model outcome and fewer than five peers each renders the matching copy from copy.md and no error.
6. The county page makes no more than three Observable Plot charts (one per modelled outcome); the measure rows use no Plot. A full county page loads and is interactive within the existing e2e timeouts at 4x CPU throttle.
7. The landing page shows four state sections with 149 links in total, and each link opens the page for the name it shows. Typing "king" leaves only counties whose names contain "king", shows the count line, and an empty result shows the no-match message with Clear.
8. The panel shows "Open county page" for any picked county; following it, then Back, returns to the explorer with the same county picked. "Show in the explorer" opens the map with that county picked.
9. An address matching no county shows "County not found", the menu keeps "Counties" current, and the three recovery links are present. A script-like address (`/counties/wa/<script>`) is shown as text, not run.
10. Similar counties are links; after following one, the page state resets, focus is on the new heading, the heading is on screen, and `document.title` has changed. On a direct load of a county page focus is not moved. A direct load with `#all-measures` or a category id opens a collapsed group and focuses the target. A numeric-code address redirects keeping hash and search, with focus set once on the final page.
14. Each measure category is an h4 containing a button whose name equals its visible text and does not change when toggled; `aria-expanded` changes; Enter and Space toggle it; heading navigation lists every category.
15. Measure and Similar counties tables keep table, row, columnheader, rowheader and cell roles at 375 px and 1280 px, with the same cells in every row.
16. Every "Why?", flag "Methodology" and ⓘ control has a name that includes its measure.
17. The landing filter's status region is present and empty on load, announces the count and the no-match sentence, Clear and Escape return focus to the input, and typing changes no address, storage or request.
18. In every county page's HTML file the title, description and link-preview tags contain the county and state name and fixed wording only: no measure, model or race figure. Names with `& < > " '` are escaped.
19. The race and ethnicity section shows only values, ranges, flags and the overall row from the data: an unreliable group shows its value, range and "Unreliable estimate", "Not reported" appears only for an empty value, and no figure in the section is derived (counts, differences, ratios).
20. One visible line above All measures explains the dot as position, not a judgement.
11. On a 375 px wide viewport there is no horizontal scroll, "On this page" is a closed disclosure, and rows read in order. At desktop width the "On this page" list stays visible while scrolling.
12. All factor wording across the page contains "associated with" or equivalent, never "cause", "causes", "drives", "due to" or "because of" (a test over the copy in `copy.md` strings and rendered text).
13. No request leaves the site's own origin (existing tracking check), and the page passes the existing axe check in both themes, at phone and desktop widths.
