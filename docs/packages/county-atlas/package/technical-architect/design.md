# Design: County pages (package county-atlas)

Status: second pass. This version covers the settled scope: D-003 to D-013, the Experience Designer's flows and copy, the visual treatment, and the privacy and accessibility reviews.

Stakes (from the spec): a public, read-only static site on GitHub Pages, showing aggregate county statistics and model output. There is no server and no personal data, and rigour is scaled to that.

## Summary

The change is a new route family and a new folder of page components in `web/`, plus one build step. The pipeline, `schema/` and the five exported files are unchanged (D-007).

The structure has four parts:

1. **In-app routes.** `/counties` is the landing page. `/counties/:st/:name` is a county page. `/counties/:code` redirects to the full address. All of them are rendered by the existing React app from the data it already loads at startup.
2. **A new folder, `web/src/atlas/`.** It composes the existing panel components (model card, factor bars, residual range, strip plot, Who lives here, race breakdown) with new page-only parts: the measure table, the peer table, the rail and the landing list.
3. **A Vite plugin that writes one HTML file per county at build time (D-013).** Each file is a copy of the built `index.html` with that county's title, description, link-preview tags and canonical link. A shared link therefore gets HTTP 200 and its own preview. If the step can't run, the existing 404 redirect still serves every address.
4. **Small refactors to shared components,** so they can be reused at a different heading level and outside the panel. The explorer panel gains one link.

Nothing fetches by a path built from the address. A county is found by matching the address against the county list built from the loaded `counties.topojson`.

## (a) Categories: what the manifest holds, and how it relates to the explorer switch

Verified in `pipeline/src/pnw_health/indicators.yaml`, `schema/manifest.schema.json` and `web/src/explorer/categories.ts`.

- **`Indicator.category`** is an enum with five values: `Outcomes`, `Behaviors`, `Access`, `Social & Economic` and `Demographics`.
  - The exported manifest has no order of its own. It lists the indicators in catalog order, which interleaves the categories by source.
  - In order of first appearance, the categories run Social & Economic, Access, Outcomes, Behaviors, Demographics.
  - So "the manifest's category order" does **not** put Outcomes first. It is not a meaningful order for readers.
- **The explorer's Indicators / Demographics / Outcomes switch** is a grouping made only in the web app (`GROUPS` and `groupOf()` in `explorer/categories.ts`):
  - Outcomes is `Outcomes`.
  - Demographics is `Demographics`.
  - Indicators is everything else: `Behaviors`, `Access` and `Social & Economic`.
  - Inside the dropdown, each switch group is split again by the real category, in manifest order.
  - `categoryLabel()` shows `Behaviors` as "Health behaviors".
  - The Facilitator's three names are therefore the switch's groups, not the category field. My first-pass list (the five enum values) is the field itself.
- **The demographic flag is `Indicator.profile`.** Its values are `population`, `age_sex`, `race`, `other` or null. Who lives here selects by `profile`, not by category (`panel/WhoLivesHere.tsx`).
  - Profile is set on all 14 `Demographics` indicators **and** on `age_65_plus`, whose category is `Social & Economic`.
  - So excluding by category would show "65 and older" twice: once in Who lives here and once under Social & Economic.

**Does the design work?** Yes, with two precise rules, which I set as build constraints:

1. All measures shows every indicator with `profile == null`. That is 29 of the 44. Today the counts are Outcomes 10, Behaviors 4, Access 8 and Social & Economic 7. (Counts are from the catalog. The rendered count comes from the data, never typed in.)
2. The groups follow a fixed web constant, `ATLAS_CATEGORY_ORDER = ["Outcomes", "Behaviors", "Access", "Social & Economic", "Demographics"]`. This is the schema's enum order, and it puts Outcomes first as the Experience Designer wants.
   - Labels come from the existing `categoryLabel()`, so it reads "Health behaviors".
   - `Demographics` comes last, only as a fallback, in case a future demographic indicator has no profile.
   - Within a group, measures keep manifest order.
   - A unit test fails if the manifest ever holds a category that is not in the constant.

Two facts the copy has to respect (for the Experience Designer):

- **Interval levels differ within a group.** `ci_level` is a fraction, and it varies by source: ACS 0.9, PLACES 0.95, and most CHR measures 0.95 or null. Access mixes all three. A single line under the table, "Ranges are {ci_level}% confidence intervals", cannot be true for that group. It needs to state the level for each row (for example in the range cell's hidden text, or a per-level note), formatted from the fraction (0.95 becomes "95%").
- **Source and year are shared only within Behaviors** (all PLACES). Every other group mixes sources, so the "once per group when the same" rule will put source and year in each row's ⓘ in three of the four groups.

Also for the Experience Designer:

- **Ranks are among counties with data,** and the panel already prints the real count ("10/139 counties"). So "Ranks compare all 149 counties" in the All measures intro is not true for most measures.
- **The mark's range is likewise the lowest and highest value among counties with data.**

## (b) Things other Roles could not check

| Question | Finding (from the code) |
|---|---|
| Which model-card parts use Observable Plot? | **None.** `ModelCard` renders `ShapBars` (factor bars) and `ResidualRange` (range chart). Both are hand-written inline SVGs. The only Plot chart in the app is `panel/StripPlot.tsx`. In the panel it belongs to the **measure** section, not the model card. So "a strip plot inside each model card" means the page places one `StripPlot` per outcome, using `values[<target id>]`, next to that outcome's `ModelCard`. That is three Plot charts per page, as D-009 says. |
| Do they size to their container? | They shrink, but they never grow. All three draw at a fixed 320 user units: Plot uses `width: 320`, and the SVGs use `viewBox` with `width=320`. `styles.css` sets `max-width: 100%; height: auto` on `.strip-plot-chart svg`, `.residual-range svg` and `.shap-bars-chart`, so they scale down in a narrow card and reflow at 320px. The text inside them scales down too, to about 9.6px at a 280px content width. In a 40rem card they stay 320px wide. That is fine at these stakes and matches the visual design's "near the size they are drawn for". |
| Text alternatives today? | **All three have one.** `ShapBars`: the SVG is `aria-hidden`, with a visually hidden `<ul>` that gives each factor's label and signed contribution. `ResidualRange`: the SVG is `aria-hidden`, with a visually hidden sentence from `rangeMeaning()`. `StripPlot`: the chart is `aria-hidden`, inside a `<section aria-label="Distribution across counties">`, with a visually hidden sentence: "{county}: {value}. Higher than N of M counties with data." **Gaps for the page:** the strip plot's region name and sentence don't name the measure, so the three would read alike, and it doesn't give the lowest and highest values. The fix is optional props (see Refactors). The tier is a word badge. Factor direction is carried by the +/− in the text list, not by colour alone. |
| Can the info tip hold a keyboard-reachable link? | **Yes.** `components/ui/info-tip.tsx` is a Radix **Popover**: a click or keypress opens it, Esc closes it, and it is not a hover tooltip. It already holds a link in production: Similar counties' ⓘ contains `<Link to="/methodology#similar-counties">`. The `label` prop sets each button's accessible name, so "About {measure}" works. Radix moves focus into the popover when it opens. *Unchecked:* exact screen-reader announcements. |
| Which icons exist? | The icon set is `lucide-react`, already a dependency, and each icon is imported individually. Already in use: `Info`, `ChevronDownIcon` (in `select.tsx`), `ChevronsUpDown`, `X`, `Search`, `RotateCw`, `Check` and others. The caution triangle (`TriangleAlert`) and `ChevronDown` or `ChevronRight` come from the same package. That is **no new dependency**, and adds only a few hundred bytes each. |
| `useRouteFocus` on first render and with a hash | `hooks/useRouteFocus.ts` does **nothing on first render**, because it compares against the initial pathname. It also does **nothing when the new location has a hash**. Otherwise, on a pathname change it focuses `[data-page-heading]`, now or as soon as it renders (a MutationObserver). It does that only if focus hasn't moved meanwhile. Search-only changes are ignored. The Accessibility Specialist's reading is correct. |
| `useHashFocus` | `pages/methodology/useHashFocus.ts` runs once `ready` is true and on every navigation (`location.key`). It finds `document.getElementById(decoded hash)` and **opens every ancestor `<details>`**. It then scrolls the element into view and focuses it with `preventScroll`. The target must be focusable (`tabIndex={-1}` on headings). It only knows about `<details>`. A collapsed region built with `hidden` would not be opened by it (see (c)). Because it waits for `ready`, it already works on a cold load once data has rendered. |

Two more findings that change the copy (for the Experience Designer):

- **Factor heading.** `ModelCard`'s factor heading reads "Associated factors". copy.md says "Factors associated with this estimate". The card is shared with the panel, which is out of scope. Either keep "Associated factors" on the page, or I add a `factorsHeading` prop so only the page changes. The prop is cheap and I'll do it if copy.md keeps the new wording.
- **Excluded outcomes.** A county with no model result is not usually in `model_card.excluded_counties`. That list covers only counties whose outcome is reported but whose features are missing. Its reason is one pipeline-written sentence (`DROPPED_REASON` in `pipeline/src/pnw_health/model/run.py`), and it **mentions Connecticut**, because the list is national. The common PNW case is an outcome that isn't reported. `ModelCard` already handles that with "The model has no result for this county because its {outcome} figure isn't reported" and a Methodology link. Showing "{reason from the model data}" verbatim would put a sentence about Connecticut on an Alaska page.
  - **Recommendation:** map the two cases to fixed page copy: not reported, or reported but its features missing. Never echo the reason string.
  - *Unchecked:* I can't open the data, so I can't confirm whether any of the 149 counties is in the list today.

Also for the Experience Designer and Visual Designer:

- **The page title separator.** The site's `pageTitle()` (`brand/brand.ts`) writes "King County, WA · PNW Health Atlas" with a middle dot. copy.md writes an en dash. The shell and the client must use the one function, so either copy.md moves to "·", or `pageTitle()` changes for every page. Changing it everywhere is out of scope as written. **Recommendation:** "·".
- **`.race-breakdown-row:first-child`** bolds the **"County overall"** row, not a group. `RaceBreakdown` puts the overall row first whenever any group is reported. Scoping the rule to the panel, as the Visual Designer asks, costs nothing and I've included it. Note, though, that it never highlighted a group.
- **`RaceBreakdown`'s heading** reads "By race and ethnicity (CHR {year})" and does **not name the measure**. In the panel there was one, under its measure. The page shows up to five, so each needs the measure in its heading (see Refactors).

## (c) The measure-group toggle: structural cost of each build (not deciding it)

Neither build has a structural cost: no new dependency, no change to data flow, and no change outside `web/src/atlas/` apart from the `useHashFocus` note below. The differences are small.

| | Heading containing a button (`h4 > button[aria-expanded]`, panel `hidden` or `hidden="until-found"`) | Native `<details>` (with an `h4` inside or above the `summary`) |
|---|---|---|
| State | React state per group, controlled. It resets for free because the page is keyed by county code | Uncontrolled, in the DOM. Resetting it relies on the same remount. The changing Hide/Show text needs a `toggle` listener |
| Hash to a collapsed group | `useHashFocus` won't open it (it only walks `<details>`). Cost: the group reads the hash itself and opens on a match, about 5 lines. Children's effects run before the page's, so it is open by the time focus moves | With the `h4` **inside** the summary, `useHashFocus` already opens it, at no cost. With the `h4` **above** the `details`, the target is outside it, so the same 5-line hash check is needed |
| Find-in-page in a collapsed group | Plain `hidden`: not found. `hidden="until-found"`: found and revealed where supported, but React state has to be synced from the `beforematch` event, through `addEventListener` in an effect (about 10 lines) | Closed `<details>` contents are found and auto-expanded in Chromium. *Unchecked* for Firefox and WebKit |
| Test cost | The same either way: Vitest for toggling and the hash, Playwright for keyboard and a cold-load hash | Same |

**`hidden="until-found"` support** in the browsers the e2e suite covers:

- **Chromium, which runs every default project** (`chromium`, `mobile` as a Pixel 7, and `pages`): supported since Chromium 102.
- **Firefox and WebKit, in the opt-in `E2E_ALL_BROWSERS` projects:** *unchecked*. My recollection is that Firefox added it in 2025 and Safari support is recent or partial. In a browser without support, the attribute behaves as plain `hidden`: the content stays hidden and isn't found, but nothing breaks.
- **React:** *unchecked* whether React 19's `hidden` prop passes the string `"until-found"` through without a warning. Setting the attribute in an effect avoids the question.
- **jsdom** (Vitest) has no `beforematch` event, so find-in-page behaviour can only be tested in Playwright, on Chromium.

Groups are open by default (flows), so all of this affects only a reader who has collapsed a group and then searches the page. At these stakes, either build is fine structurally.

## Touched components

| Component | Change |
|---|---|
| `web/src/App.tsx` | New routes and a "Counties" `NavLink` (not `end`, so it stays current on every `/counties/...` address, including not-found). The `*` route is unchanged |
| `web/src/atlas/` (new) | Pages, routing helpers, page-only components (see Module layout) |
| `web/vite.config.ts` | Registers the county-shell plugin |
| `web/src/panel/CountyPanel.tsx` | Adds the "Open county page" link under the heading. Nothing else |
| `web/src/panel/ModelCard.tsx`, `RaceBreakdown.tsx`, `StripPlot.tsx`, `SimilarCounties.tsx` | Optional props or an export only. Panel output stays byte-identical by default |
| `web/src/pages/methodology/useHashFocus.ts`, `useScrollSpy.ts` | Moved to `web/src/hooks/`, with an `endSentinelId` parameter on `useScrollSpy` |
| `web/src/hooks/usePageTitle.ts` | Accepts `null`, meaning "leave the title alone" |
| `web/src/data/` | New `counties.ts`: `countiesFromTopology()`, shared by the explorer, the atlas and the build |
| `web/src/pages/methodology/RaceBreakdownSection.tsx` | One-sentence copy change (D-012), plus the Who lives here sentence |
| `web/src/styles.css` | Page rules under `.county-page` and `.counties-landing`. Panel-scoped heading rules made class-based. `.race-breakdown-row:first-child` scoped to `.panel-body` |
| `web/src/cssProperties.d.ts` | Declares `--pos`, the mark's position |
| `web/e2e/pages-server.mjs` | Resolves `/x` to `x.html`, as Pages does |
| Pipeline, `schema/`, exported data | **No change** |

## Module layout

```
web/src/atlas/
  countyRoute.ts        pure: slugFor(name), countyPath(county), resolveCountyParams(...),
                        findSlugCollisions(counties). No DOM, no "@/" alias imports
                        (the Vite config imports it).
  shells.ts             pure: buildCountyShells(templateHtml, counties, {origin, base}) ->
                        [{ file, html }]; escapeHtml(); shell description template. No fs.
  shellsPlugin.ts       the Vite plugin: fs glue around shells.ts (closeBundle hook).
  categories.ts         ATLAS_CATEGORY_ORDER, groupMeasures(indicators) -> groups of
                        profile-null indicators.
  filterCounties.ts     pure landing filter (name contains text, case-insensitive).
  CountiesRoutes.tsx    the route element(s): data state, lookup, redirects, not-found,
                        <CountyPage key={fips}>.
  CountiesLanding.tsx   /counties: intro, filter (role="search"), live count, jump nav,
                        state sections.
  CountyPage.tsx        the page: header, breadcrumb, actions, OnThisPage, sections.
  CountyNotFound.tsx
  OnThisPage.tsx        rail (desktop) / <details> (phone); uses hooks/useScrollSpy.
  ModelSection.tsx      intro + three (StripPlot + ModelCard) pairs, or the excluded card.
  MeasureGroup.tsx      one category: toggle (build per (c)), source line, MeasureTable.
  MeasureTable.tsx      explicit-role table; Measure (row header), Value + mark, Range, Rank.
  MeasureMark.tsx       the inline mark (aria-hidden, --pos).
  RankText.tsx          rankSummary() rendered as hidden full text + aria-hidden short text
                        (the panel's existing markup, extracted).
  PeerTable.tsx         Similar counties with three outcome columns, peer links.
  RaceSection.tsx       note + one RaceBreakdown per strata indicator (source order).
  SourcesSection.tsx
  *.test.ts(x)          beside each.
```

The order of the five page sections is the Experience Designer's (flows F3).

- **Who lives here** is the existing `WhoLivesHere`, rendered **as** the section, with the `id` on its own `section`. It is not wrapped in a second region with the same name, which would duplicate the `region "Who lives here"` that e2e and assistive tech find.
- **`useHashFocus`** is called by `CountyPage` with `ready` set once the county is resolved and rendered.
- **`useScrollSpy`** gets the section ids and a page-specific end sentinel.

## Routes and redirects

Routes, added to `App.tsx`: `/counties`, `/counties/:a` and `/counties/:st/:name`, each rendering inside `CountiesRoutes` with the app's `DataState`.

1. **While data is loading,** the page shows the existing "Loading data…" status. It renders no heading and does **not** set the title (`usePageTitle(null)`), so the shell's title stays (flows F1.3). The landing page sets "Counties · PNW Health Atlas" at once, because it needs no data. On an error, the existing `ErrorPage` with retry.
2. **Resolution happens once data is ready,** against `countiesFromTopology(data.topology)`:
   - **`/counties/:a`**, where `a` is five digits and in the county set: replace with `countyPath(county)`, **keeping `search` and `hash`**.
   - **`/counties/:a`** where `a` is a state code (`wa`): treat it as not found with the state link. Redirecting it to `/counties#wa` instead is the Experience Designer's call.
   - **Anything else under `/counties/:a`:** not found.
   - **`/counties/:st/:name`**: lowercase both and look them up in a `Map("st/slug" -> county)`. If found, and the address differs from the canonical one in case or by a trailing slash, replace with the canonical path, keeping search and hash. If found and canonical, render `<CountyPage key={county.fips}>`. If not found, render not-found.
   - **Trailing slash:** React Router matches `/counties/wa/king-county/` to the same route, so the trailing slash is detected from `location.pathname.endsWith("/")`, and `/counties/` the same way.
   - Every redirect is `<Navigate replace>` or `navigate(..., { replace: true })`, so Back never returns to the redirecting address.
3. **Focus behaviour.** A redirect changes the pathname, so `useRouteFocus` focuses the final heading once, as the Accessibility Specialist requires. If a hash is kept, `useRouteFocus` stands aside and `useHashFocus` handles it. No intermediate heading is rendered.
4. **Moving between counties.** Following a peer link changes `fips`, and the `key` remounts the page. That resets collapsed groups, the scroll-spy and focus state. With no hash, the page calls `window.scrollTo(0, 0)` on mount. The app uses `BrowserRouter`, which has no scroll restoration, so without this a peer link would open the new page scrolled to the old position.
5. **Not found** echoes the unmatched address as React text, truncated to 60 characters. It never uses `dangerouslySetInnerHTML`, and the not-found heading carries `data-page-heading`.

**Explorer links.**

- The panel's "Open county page" is a `<Link to={countyPath(county)}>`.
- "Show in the explorer" is `<Link to={{ pathname: "/", search: "?c=" + fips }}>`. `parseParams` validates `c` against the county set already.
- The menu's "Explorer" link keeps its last-search behaviour (`useLastExplorerSearch`).

### Slug rule (`slugFor`)

The rule follows flows decision 1, applied to the topology's `name`, the Census NAMELSAD:

1. NFKD-normalise and strip diacritics.
2. Lowercase.
3. Turn every run of anything other than `[a-z0-9]` into one hyphen.
4. Trim hyphens.

Examples: "Prince of Wales-Hyder Census Area" becomes `prince-of-wales-hyder-census-area`, and "Juneau City and Borough" becomes `juneau-city-and-borough`. The state segment is the topology's `state` postal code, lowercased. A slug always matches `^[a-z0-9]+(-[a-z0-9]+)*$`, which is asserted, so it is safe in a URL and in HTML without escaping. Escaping is still applied.

## The build step (county shells)

**Where.** `atlas/shellsPlugin.ts` is registered in `vite.config.ts`. It is a plugin rather than an npm `postbuild` script, because `npm run screenshot` calls `vite build` directly. It runs in `closeBundle`, after Vite has written `dist/`. It does nothing under `vite dev` and Vitest.

**Inputs.**

- `dist/index.html`, the **built** file. It already carries the hashed `/pnw-health-dashboard/assets/...` tags, the resolved `%BASE_URL%` and `%VITE_SITE_ORIGIN%`, the theme script and the `spa-redirect` decode script. The decode script does nothing without `?p=`.
- `public/data/counties.topojson`, read with `fs` and parsed as JSON. The county list comes from `countiesFromTopology()`, the same function the app uses.

**Output.** One file per county, at `dist/counties/<st>/<slug>.html`. That is 149 files of about 3 KB each.

- **Why `.html` files rather than `<slug>/index.html` directories.** GitHub Pages serves a directory's index only at the trailing-slash URL: it answers `/x` with a 301 to `/x/`. The flows make the no-slash address canonical, and the trailing-slash form redirect to it. With directories, every canonical link would 301 first, and the canonical tag would point at a URL that redirects. With `<slug>.html`, Pages serves `/counties/wa/king-county` directly. *Unchecked:* I have no web access to confirm either Pages behaviour.
- **Verifying it.** The human checks once after the first deploy to `main`, since `build-deploy.yml` deploys only from `main`. `curl -sI https://<origin>/pnw-health-dashboard/counties/wa/king-county` should return `200`.
  - If it returns 404, links still work through the 404 redirect. Only previews and indexing are lost, and the fix is switching the output layout in `shells.ts` (one line, with its test).
  - The trailing-slash form hits no file, so it takes the existing 404 path, and the client then replaces it with the canonical address.

**No landing shell.** `/counties` has no shell. It goes through the 404 redirect like `/methodology` does today, and the client sets its title at once. This avoids having a `counties.html` file next to the `counties/` directory, whose Pages behaviour is *unchecked*.

**What each shell changes** in the template:

- `<title>` becomes `pageTitle("{Name}, {ST}")`, the same function the client uses, so the title never flickers.
- `meta name="description"`, `og:description` and `twitter:description` become one **fixed template** with only the name and state filled in. For example: "Health measures, model estimates and similar counties for {Name}, {State full name}." The Experience Designer owns the wording. There are no figures in it (Privacy R3).
- `og:title` and `twitter:title` become "{Name}, {ST}".
- `og:url` becomes `{origin}{base}counties/{st}/{slug}`.
- A new `<link rel="canonical" href="{same}">` is inserted before `</head>`.
- `og:image` is unchanged (the site-wide image).

**How the substitution works.** Each tag is replaced by matching its exact `property=` or `name=` attribute. The step **asserts each target tag occurs exactly once** in the template. If `index.html` is restructured so a tag disappears or is duplicated, the build fails with a message naming it. That stops the shells drifting from `index.html` unnoticed.

**Escaping.** Every value inserted into an attribute or into `<title>` goes through `escapeHtml`, which replaces `&`, `<`, `>`, `"` and `'` with entities. Census names are upstream text, so this is the build step's equivalent of the Security Engineer's "plain text, never raw HTML". The slug and state are also checked against their regexes before use.

**Base path and origin** come from Vite's resolved config: `config.base` is `/pnw-health-dashboard/`, and the origin is `process.env.VITE_SITE_ORIGIN`, which `vite.config.ts` already defaults. They are not literals. `brand.test.tsx` is extended so a generated shell's head matches `index.html` apart from the replaced tags.

**When the data is missing at build time** (a local build without a pipeline run):

- The step logs one warning ("county pages: no data at public/data/counties.topojson; built without per-county HTML; deep links will use the 404 redirect") and writes no shells. The build succeeds.
- This is safe because every county address still works through `404.html`.
- In CI the data is always present, since both `ci.yml` and `build-deploy.yml` run the pipeline before `npm run build`. The e2e `pages` check that a county URL returns 200 would fail if shells were silently missing from a CI build.

**Duplicate slugs.** Before writing anything, `findSlugCollisions` runs over all counties.

- Any two counties with the same `<st>/<slug>` **fail the build**, with an error naming both FIPS codes and both names.
- A malformed topology also fails the build: no counties, or a county without a name or state. A file that is present but wrong is an error, not a skip.
- Nothing is half-written. Shells are generated in memory, and files are written only after every check passes.

## Refactors to shared components

Each one is cheap, and each keeps the panel's output unchanged by default. The existing panel tests prove that.

1. **`ModelCard`**
   - Add `headingLevel?: 3 | 4`, default 3. The title renders as `h{n}` and the factor heading as `h{n+1}`.
   - Add `factorsHeading?: string`, only if copy.md keeps the new wording.
   - Replace the selectors `.panel-body .model-card-heading h3` and `.panel-body .model-factors-heading h4` with class selectors (`.model-card-title-text`, `.model-factors-title`) under both `.panel-body` and `.county-page`, so the level no longer decides the style.
   - `targets` and `onTargetChange` are already optional, so leaving them out removes the switcher.
2. **`RaceBreakdown`**: add `headingLevel?: 3 | 4` and `title?: string`, defaulting to today's h3 "By race and ethnicity (CHR {year})". The page passes h4 and "{Measure label} (CHR {year})". Scope `.race-breakdown-row:first-child` to `.panel-body`. Its output already meets R1 and R2: only the file's values, the overall row, "Not reported" for null groups, and unreliable values shown with their flag. Tests make that explicit.
3. **`StripPlot`**:
   - Add `regionLabel?: string`, defaulting to "Distribution across counties". The page passes "{Outcome} across counties".
   - Add `describeExtent?: boolean`, default false. When true, the hidden sentence adds "Lowest {min}, highest {max}." for the Accessibility Specialist. `buildStripData` already has the points.
4. **`SimilarCounties`**: no change to its rendering. **Export `matchedOn()`** so `PeerTable` uses the same "Matched on …" basis text. `PeerTable` is new, because the page wants three outcome columns. It calls the existing `buildPeerRows` once per outcome with a `values` source, joins the rows by FIPS, and renders peer names as `<Link>`s. (This replaces my first-pass idea of an `hrefFor` prop on `SimilarCounties`.)
5. **`CountyPanel`**: add the "Open county page" link. Extract the rank markup into `atlas/RankText.tsx`, or keep the panel's inline copy and reuse the pattern. It is cheap either way. I prefer extracting it, so the two can't drift.
6. **`countiesFromTopology(topology)`** goes in `data/counties.ts` and returns `County[]` (fips, name, state), sorted by FIPS. The Explorer's `fipsSet` uses it. The Explorer keeps `buildMapPaths` for the map itself.
7. **`useHashFocus` and `useScrollSpy` move to `web/src/hooks/`.** `useScrollSpy` takes `endSentinelId`, defaulting to `"methodology-end"`, so Methodology needs only an import change. Their tests move with them.
8. **`usePageTitle(title: string | null)`**: `null` leaves the title as it is.
9. **CSS**
   - Page equivalents of the `.panel-body h3/h4` rules and `.panel-body .who-group-heading`, under `.county-page`.
   - The new atlas rules use tokens only (`tokenUsage.test.ts`).
   - The `--pos` custom property is declared in `cssProperties.d.ts`.

## Interfaces

These are internal to `web/`. No public data interface changes.

- `countyPath(c: County): string` returns `/counties/<st>/<slug>`. It is the only place a county address is built: the panel link, the landing list, peer links, the shells and the redirects all use it.
- `resolveCountyParams(params, pathname, index)` returns `{ kind: "county", county, canonical: boolean } | { kind: "redirect", to } | { kind: "notFound", text, state? }`. It is pure and unit-tested. `CountiesRoutes` turns the result into elements.
- `buildCountyShells(template, counties, { origin, base, siteName })` returns `{ file, html }[]`, or throws on collisions or template drift.
- The public URLs under `/counties/...` are a lasting interface from the first deploy, since that was the point of D-003. Changing the slug rule later breaks shared links, so it is fixed here and covered by tests.

## Decisions

1. **Shell layout: `counties/<st>/<slug>.html`, with no directory per county and no landing shell.** Expensive to reverse: it sets the status and the redirect behaviour of the canonical URLs.
   - Options: (a) a directory per county with `index.html`; (b) a flat `<slug>.html` file; (c) both.
   - (a) makes every canonical, no-slash URL 301 to the trailing-slash form, which contradicts the canonical address the Experience Designer chose.
   - (c) doubles the files for no gain.
   - Decision: (b), because it serves the canonical address directly. The trailing-slash form falls back to the existing redirect and is normalised by the client.
   - Both Pages behaviours are *unchecked*, so there is a one-time verification after deploy, with a one-line fallback.
2. **The shells are generated from the built `dist/index.html` by a Vite plugin, not from a separate template.** One source for the head means nothing can drift, and the build fails when a replaced tag goes missing. A plugin rather than `postbuild`, so every `vite build` path includes it.
3. **Missing data at build means warn and skip; a duplicate slug or malformed data means fail.** Missing data is a normal local state, and the 404 redirect covers it. Collisions or bad data in a real build would publish wrong or clashing addresses.
4. **The slug and the address rule live in one pure module (`countyRoute.ts`), shared by the client and the build.** Two implementations would let the shells and the app disagree about an address.
5. **"All measures" selects `profile == null` and orders by a fixed web constant in schema enum order.** Excluding by category would show `age_65_plus` twice, and manifest order would not put Outcomes first. Cheap to change.
6. **Three Plot charts per page, as `StripPlot` instances beside the three `ModelCard`s.** Every other chart is an existing inline SVG or a CSS mark. This holds the page within the throttled e2e budget (D-009).
7. **No new dependency.** Routing, icons, popovers and charts are all already installed.

## Constraints

- The pipeline, `schema/` and the exported files do not change. `SUPPORTED_SCHEMA_MAJOR` does not change.
- No fetch or file path is built from the address. Lookup is against the loaded county list only. The build step reads one fixed path.
- No `dangerouslySetInnerHTML` anywhere. There is none in `web/src` today, and a lint rule or a test enforces it. The not-found echo and every data string are React text. The shell step escapes everything it inserts.
- Shell and preview text contains no figures (Privacy R3). The race section shows only the file's values (R1), unreliable values are shown (R2), and the landing filter doesn't touch the URL, storage or the network (R4).
- `countyRoute.ts` and `shells.ts` must be importable by `vite.config.ts`. That means relative imports only, no `@/` alias, no DOM and no React.
- Tokens only. No new token. The data colours never move.
- Model copy says "associated with", never "causes". The atlas copy is scanned in a test (flows acceptance 12).
- E2E specs import `test` and `expect` from `./fixtures`, wait on observable conditions, and stay well under timeouts at 4x throttle.
- The base path and origin stay single-sourced: `vite.config.ts` and `brand.ts`. `404.html` keeps its literals. The shells take them from the resolved config.

## Test plan

### Vitest (jsdom, fixtures in `web/src/test/fixtures/`)

Extend the fixtures where needed: a legacy county, an unreliable value, a county with no model result, a county with fewer than five peers, a county with strata including a null group and an unreliable group, and a profile measure in Social & Economic.

- **`countyRoute.test.ts`**
  - slugs for awkward names (hyphens, "City and Borough", diacritics);
  - the slug regex;
  - case-insensitive resolution;
  - a five-digit code leads to a redirect, keeping search and hash;
  - a trailing slash or upper case leads to a redirect;
  - unknown state or name, or a state-only address, leads to not-found;
  - a script-like name such as `<script>` is not-found, with its text preserved and truncated to 60 characters;
  - `findSlugCollisions` catches a constructed clash.
- **`shells.test.ts`**
  - one shell per county, at `counties/<st>/<slug>.html`;
  - title equals `pageTitle("{Name}, {ST}")`;
  - `og:url` and canonical are `{origin}{base}counties/...`;
  - a name containing `& < > " '` comes out escaped, and the parsed head round-trips to the original name;
  - the description equals the fixed template, and the head's text has no digits beyond those in origin or base (R3);
  - a template missing or duplicating a replaced tag throws;
  - a collision throws;
  - the plugin glue warns and writes nothing when the data file is absent (using a temporary directory).
- **`brand.test.tsx`:** a generated shell's head equals `index.html`'s apart from the replaced tags.
- **`categories.test.ts`:** profile measures are excluded and every other one appears exactly once; the order is the constant's; an unknown category fails.
- **`CountyPage.test.tsx`**
  - the six section headings in order;
  - h2, then h3, h4 and h5 with no skipped level, including inside the cards;
  - three model cards with no switcher, and an excluded card for a county with no result;
  - exactly three strip-plot regions, each named by its outcome;
  - every All measures row has a value or "Not available", and no "null", "NaN" or "undefined";
  - legacy, unreliable and missing copy;
  - table roles are present, with the row header as a `th`;
  - every repeated link and ⓘ name includes its measure;
  - rank text is hidden full text plus an `aria-hidden` short form;
  - the mark is `aria-hidden`, and absent for missing and legacy values.
- **`RaceSection` and `RaceBreakdown`:** R1, where every number in the section equals a fixture strata value or range, or the overall value; R2; the "no breakdown" line; source order; the heading names the measure.
- **`PeerTable`:** three columns, peer links built with `countyPath`, and the "Not enough data" line.
- **`CountiesLanding`**
  - four states in alphabetical order, with counts from the data;
  - the filter narrows the lists;
  - the status region is always mounted, empty at first, and gives the count and no-match message;
  - Clear and Escape return focus to the input;
  - R4: the URL is unchanged and storage is untouched.
- **Shared components**
  - `ModelCard` `headingLevel` and `factorsHeading`, with the defaults unchanged;
  - `StripPlot` `regionLabel` and `describeExtent`;
  - `usePageTitle(null)`;
  - `useScrollSpy` `endSentinelId`;
  - moved `useHashFocus` tests, plus one for a collapsed measure group;
  - the existing `CountyPanel` tests pass unchanged, plus one test for the new link.
- **Copy scan:** atlas source strings and rendered text contain no "cause", "causes", "drives", "due to" or "because of" in factor wording.
- **`tokens.test.ts`:** the contrast pairs the Visual Designer marked "add", plus `--line-strong` or `--ink-muted` on `--wash`.
- **`RaceBreakdownSection.test.tsx`:** the new sentence (see the next section).

### Playwright

E2E runs against real pipeline data, built with `CI=1`. PR CI re-runs changed specs 3 times at a 4x CPU throttle.

- **New `e2e/atlas.spec.ts`,** on the `chromium` project, and on `mobile` for the phone checks. Each test loads one or two pages at most.
  1. A cold load of `/counties/wa/king-county` shows the heading. `document.title` is "King County, WA · PNW Health Atlas". The page has exactly 3 `.strip-plot-chart svg` elements. Wait on the heading, never on time.
  2. Edge-case counties are **picked at run time from `dist/data/*.json`, read with `node:fs` in the spec** (legacy, unreliable, no model result, fewer peers), so a data refresh doesn't break hard-coded choices. Each shows its copy and no error.
  3. **Redirects.**
     - `/counties/53033`, `/counties/WA/King-County` and `/counties/wa/king-county/` each end at the canonical URL.
     - `history.length` is unchanged, so Back goes to the page before.
     - A kept hash (`/counties/53033#all-measures`) lands focus on that section.
  4. **Not-found:** an unknown name shows "County not found" with the three links, and the "Counties" nav item is current. A `<script>`-like address is shown as text, with no dialog and no script run.
  5. **Panel to page and back:** the explorer panel's "Open county page" leads to the page, and Back returns to the explorer with `?c=` and the panel open. "Show in the explorer" opens the map with the county picked.
  6. **Moving between counties:** following a peer link focuses the new `h2`, changes the title, and leaves `window.scrollY` near 0.
  7. **Cold load with a hash:** `#all-measures` and a category id, including a group collapsed by the user, then reload. The section or toggle is focused and in view.
  8. **Landing page:** 149 links, and the first link of each state opens the right page. Typing "king" updates the count line. A no-match string shows Clear, and Clear returns focus to the input. R4: the URL is unchanged, no new storage keys, and no requests after typing (`page.on("request")`).
  9. **Layout:** at 320, 375 and 1280px, `scrollWidth <= clientWidth` on the landing page, the county page with the longest name, and not-found. This folds in the M14 retro's proposed `layout.spec.ts` if that has landed. Phone "On this page" is a closed `<details>`, and the desktop rail is sticky with one `aria-current`.
  10. **Table semantics:** an ARIA snapshot of one measure table and the peer table at 375 and 1280px shows table, row, columnheader, rowheader and cell roles. This runs in Chromium by default, and in Firefox and WebKit when `E2E_ALL_BROWSERS=1`. The default projects are Chromium only, so "every browser" is opt-in today.
- **`a11y.spec.ts`:** add the landing page, a county page and not-found, in both themes. It already runs on `chromium` and `mobile`.
- **`pages404.spec.ts`** (the `pages` project, against `pages-server.mjs`):
  - `GET ./counties/wa/king-county` returns **200**, with `og:title` "King County, WA", the fixed-template description and a canonical link (R3).
  - An HTTP-only loop over all 149 county URLs built from `dist/data/counties.topojson` all return 200. That is 149 `page.request.get` calls, cheap even when throttled, and no page renders.
  - `./counties/wa/king-county/` returns 404 and then restores to the canonical URL.
  - `./counties/53033` returns 404 and then reaches the canonical URL.
  - `./counties` returns 404 and then shows the landing heading.
- **`pages-server.mjs`:** when `<path>.html` exists, serve it for `<path>`. That mimics Pages' extensionless resolution (*unchecked* on Pages itself; see Decision 1). Its existing traversal and 400/500 tests stay green.
- **Throttle budget.** No spec renders all 149 pages. Every wait is on a role or text. Atlas tests are independent, so `--repeat-each=3` at 4x stays parallel. The three Plot charts and about 30 CSS marks are the page's whole drawing cost.

## What the PR must say against the project's own specs and docs

The project rule is that specs are the authority, and a spec is updated in the same PR when the build differs from it.

- **New spec:** add `docs/superpowers/specs/<date>-m<N>-county-pages-design.md`, drawn from `package:spec.md`, the flows, the copy, the visual treatment, the two reviews and this design. If it runs through `wf`, add a plan with its `toml workflow-tasks` block (`wf check-plan`).
- **`2026-11-10-pnw-health-dashboard-design.md` (routes, about lines 140 to 143):** add `/counties` and `/counties/<st>/<county-name>`, and note that each county has a build-time HTML file. The 404 redirect remains the fallback.
- **`2026-11-10-m2-map-live-site-design.md` (about line 61, routes and the 404 mechanism):** the same addition, as an "As amended by" note.
- **`2026-11-11-m6-methodology-polish-design.md` (about line 161, page titles):** add the county, landing and not-found titles. Note that the separator is `pageTitle()`'s "·".
- **`2026-11-14-m13-branding-design.md` (lines 48 and 117):** `index.html` and `404.html` are no longer the only HTML heads. County shells derive from the built `index.html`, and the brand test covers them.
- **`2026-11-15-m13-explorer-content-design.md` (Intent, Anti-goals, §3 and "As built"):** these say "Atlas page". Add an as-built note that it shipped as the county page under "Counties", and that `RaceBreakdown` is rendered there.
- **`2026-11-12-m10-race-outcomes-who-lives-here-design.md` (§5.2 placement):** this was already superseded by M13. Add a pointer to the county page.
- **`README.md`**
  - Line 26 ("Race breakdown … the county panel shows …") is stale since M13. It becomes "each county page shows …".
  - Line 27 ("The county panel also profiles who lives…") becomes "The county panel and county pages profile…".
  - Add a "County pages" bullet.
  - Optionally refresh the screenshots.
- **Methodology copy (D-012),** in `pages/methodology/RaceBreakdownSection.tsx`. The Experience Designer owns the wording:
  - "The Explorer's county panel does not show these breakdowns." becomes, for example, "Each county's page shows them; the Explorer's county panel does not."
  - "The "Who lives here" section of the county panel …" gains "and of each county page".
  - Update `RaceBreakdownSection.test.tsx` to match, and check `methodology.spec.ts` for the old sentence.
- **`docs/design-system.md`:** add the measure mark, the flag badge, the rail's phone form and the stacked table. These are the Visual Designer's items; the builder records them, as M13 did.
- **The PR description** states these differences from the package's own documents:
  - the title separator ("·");
  - the excluded-outcome copy is mapped, not echoed;
  - the strip plots sit beside the model cards, not inside them;
  - the shell layout, and the one-time check after deploy;
  - `hidden="until-found"` support where relevant.

## Risks

| Risk | How it shows | Mitigation |
|---|---|---|
| Pages doesn't resolve `/x` to `x.html`, or 301s it | The `curl` check after the first deploy shows 404 or 301. Previews fall back to the site card | Deep links still work through the 404 redirect. Switch the layout in `shells.ts` (one line, plus its test) |
| A data refresh renames a county or adds a clashing slug | The build fails on a collision. A rename makes old links not-found | `/counties/<code>` always resolves, and the not-found page links to the list. Renames are rare and visible in the pipeline diff |
| The shells drift from `index.html` | The build fails on a tag-shape assertion. `brand.test` fails | Shells are generated from the built file |
| Shells silently missing from a deploy | The `pages404` 200 checks fail in CI | Warn-and-skip happens only when data is absent, which CI never has |
| Page mount cost under the 4x throttle | Slow or flaky `atlas.spec` in the throttled repeat | 3 Plot charts and CSS marks only. Measure the first CI run |
| Heading-level or CSS regressions in the panel from the shared-component props | Existing `CountyPanel`, `ModelCard` and `RaceBreakdown` tests, and the panel e2e | Defaults reproduce today's markup, and the CSS moves to class selectors |
| A collapsed group isn't opened by a hash, or focus is lost on the phone rail | `atlas.spec` cold-load hash test | The group reads the hash itself (button build), or `useHashFocus` opens `details` |
| The race note is read as a ranking | Not a build risk | Owned by the Experience and Privacy designs |

Unchecked items, listed in one place: GitHub Pages' handling of `x.html` and directory slashes; `hidden="until-found"` in Firefox, WebKit and React 19; whether any PNW county is in `model_card.excluded_counties` today; the current bundle size and data-file sizes (I cannot run a build). None of them changes the structure.

## (e) Does anything widen what security screening covered?

**Yes, narrowly.** There is no new dependency, and no fetch whose path comes from the address. Two things are new, though, and are worth a short look by the Security Engineer rather than a full re-screen:

1. **The build step writes upstream text into HTML outside React.** It inserts Census county names into `<title>` and `content="…"` attributes by string templating, which React's automatic escaping doesn't cover. The screening condition ("source text as plain text, never raw HTML") still holds only if `escapeHtml` is applied and tested. It is, by design (see The build step).
2. **The address is now shown on screen.** The not-found page displays text from the address. The address was already parsed by the router and the explorer's `?c=`, but it wasn't displayed. It is rendered as React text and truncated, never as HTML.

The landing filter is not a new trust boundary. It is in-memory text in the visitor's own tab, matched against 149 names, with nothing stored, sent or put in the URL (Privacy R4).

The redirects read only the address and the loaded county list, and navigate only within the app's own base path. There are no open-redirect targets: every destination is built by `countyPath()` or is a fixed in-app path.
