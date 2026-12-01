# Visual treatment: Counties section (county-atlas)

Stakes: public static site, solo author, aggregate data only. No new identity, no new colour, no new token. The section applies "Evergreen field guide" (docs/design-system.md) as it is. Everything below uses tokens from `web/src/styles.css`; no raw colour, font size or radius.

Hierarchy rule for the section: the county's numbers and the model are the most prominent things. Navigation and flags are quiet (ink, muted ink, hairlines). The only saturated colours on the page are the existing data colours inside the model cards. Evergreen means "this county" (the dot) or "this is a link".

## Screens

### Landing (`/counties`)
- Primary information: the 149 names, grouped by state. Primary action: the filter box ("Find a county"), then any name link.
- Order and treatment: page heading (`h2`, `--text-fluid-page`, same as Methodology), intro (max 65ch, `--text-base`), then filter row, then "Jump to" row, then four state sections.
- State section: `h3` in `--text-xl`, with a `--line` top rule and 1rem padding above (the `.methodology-step-heading` pattern). The count is part of the heading text ("Washington, 39 counties"), in the same weight. Sections are spaced 2rem apart.
- Name list: CSS multi-column (`column-width: 15rem; column-gap: 1.5rem`), so it is one column on phones and 3 on desktop with no breakpoint. No bullets, `break-inside: avoid`. Each link is `--evergreen`, no underline at rest, 2px underline on hover and focus. A list that is only links does not need the underline to be recognised. On phones each link is a block with `min-height: 2.75rem`, vertically centred.
- No values, colours or ranks on this page (Experience Designer's decision, kept).

### County page (`/counties/<st>/<name>`)
- Primary information: the model section and the numbers. Primary action: "Show in the explorer".
- Top block, in order:
  1. Breadcrumb: `ol` in `--text-sm`, `--ink-muted`. Links stay `--evergreen`. The last item is plain `--ink` with `aria-current="page"`. Separator is a `/` from CSS `content: "/" / ""`, so it is not read aloud.
  2. Heading `h2` "King County, WA", `--text-fluid-page`, weight 700.
  3. State line: `--text-lg`, `--ink-muted`, margin 0.25rem above.
  4. Actions: "Show in the explorer" is a Button `secondary` (asChild `<a>`). "Methodology" is a Button `ghost`. No `primary` button on the page, because the page's job is reading, and a filled evergreen button would outweigh the data.
- Layout from 721px: two columns, 11rem rail then `minmax(0, 1fr)`, 2rem gap, the same grid as `.methodology-layout`. Content column max-width 48rem (the Methodology page is 64rem including its rail, so the whole page is a little narrower than that). Below 721px: one column.
- Sections: `h3` in `--text-2xl`, `--line` top rule, 1rem padding above, 2.5rem between sections (the Methodology heading rhythm). Sub-headings are `h4` (`--text-xl` for model outcomes, `--text-lg` for measure categories).
- Every `[id]` in the page gets `scroll-margin-top: 1rem`. The site header is not sticky and nothing on this page is sticky on phones, so no larger offset is needed.

### County not found
- Uses the existing `.error-page` pattern: `h2` `--text-2xl`, paragraph, then actions. No illustration.
- Actions in a wrapping row, gap 0.5rem: "Browse all counties" is Button `primary` (the one main action here), "Counties in {State}" is `secondary`, "Open the explorer" is `secondary`.
- The echoed address text is in quotation marks, `overflow-wrap: anywhere`, never HTML.

## Components

Reused as they are: Button (`primary`, `secondary`, `ghost`, `sm`), Badge, Input, InfoTip, `.county-search-icon`, `.error-page`, `.app-status`, `.model-card` and its figures, strip plot, factor bars, residual range, `.who-lives-here`, `.race-breakdown-*`, `.similar-table`, `.tier-swatch`.

Changed or new (all CSS from existing tokens; each says why no existing one works):

| Component | Why new or changed | Tokens |
|---|---|---|
| **County page shell** (`.county-page`, grid) | Methodology's grid is scoped to `.methodology`. Share the grid rule with `.methodology-layout` by using one class, or copy its three lines. | `--gutter`, `--line` |
| **On this page** (rail on desktop, `<details>` on phones) | `ReadingRail` models numbered steps and its phone form is a sticky bar. The Experience Designer asked for a non-sticky closed disclosure. Reuse its list CSS (`.reading-rail a`, `aria-current="location"`), not the component. | `--ink`, `--ink-muted`, `--line`, `--evergreen`, `--surface`, `--text-sm` |
| **Measure mark** (`.measure-mark`) | A Plot per row (about 40) is what the Experience Designer ruled out. Same family as `.race-breakdown-mark`, so it looks related. | `--line-strong`, `--evergreen`, `--surface` |
| **Measure group** (`h4` with a toggle button, `aria-expanded`) | Fold is a closed native `<details>` and cannot give a heading a stable button name. Open by default. | `--ink`, `--ink-muted`, `--evergreen`, `--line`, `--text-lg`, `--text-sm` |
| **Measure table** (`.measure-table`) | `.county-table` has sorting, a sticky header and a scroll frame, which this table does not want. Style it like `.methodology-table`. | `--line`, `--ink-muted`, `--text-sm`, `--surface` |
| **Flag** (Badge) | One look for "Unreliable estimate". | `--wash`, `--ink`, `--line-strong`, `--radius-full`, `--text-xs` |
| **Jump row** | Button `secondary` `sm` as links. No new CSS beyond a wrapping flex row, gap 0.5rem. | existing |
| **Peer list** (similar counties) | `.similar-table` is sized for a 400px panel. Same markup and tokens, with room. | existing |

### On this page
- Heading "On this page": `--text-sm`, weight 650, `--ink-muted`, margin-bottom 0.5rem.
- Desktop: `position: sticky; top: 1rem; max-height: calc(100dvh - 2rem); overflow-y: auto`. Top-level items are the six sections. The measure categories are a nested list under "All measures", indented 0.625rem, with the same left rule. The current item uses the existing look: 2px `--evergreen` left rule and weight 700. Link text stays `--ink`, no underline.
- Phone: a `<details>`, closed by default, in a `--surface` box with a 1px `--line` border and `--radius-lg`. The summary is "On this page" at `--text-sm`, weight 600, `--ink`, `min-height: 2.75rem`, with a chevron on the right (which turns when open). The list opens in the flow and pushes content down, so it is not a floating popover and covers nothing. Choosing a link closes it. Below it comes the first section.
- The chevron is a small icon from the site's existing icon set, in `--ink-muted`, with no transition (so nothing needs a reduced-motion rule).

## Measure rows: the mark

What it is: a 12px-high strip with a 2px track, a 1px end tick at each end, and one dot. The dot's place is the county's value between the lowest and highest of all 149 counties (raw value, low on the left, high on the right).

- Track: 2px, `--line-strong`. Ticks: 1px by 8px, `--line-strong`, so the extent is visible without colour.
- Dot: 10px circle (`--radius-full`), `--evergreen` fill, with a 2px `--surface` ring (`box-shadow: 0 0 0 2px var(--surface)`). This is the strip plot's existing rule ("your county is an evergreen dot with a surface ring"), so a reader who has seen the explorer already knows what it means.
- Position comes from one CSS custom property set inline (`--pos: 0.42`, a number only, never a colour), used as `left: calc(var(--pos) * 100%)`. The mark has 5px of horizontal padding so the dot never leaves its box at 0 or 1.
- Width: fills its cell, `max-width: 9rem`, `min-width: 5rem`. It is `aria-hidden`; the rank text carries the meaning (Experience Designer's decision).
- No direction colour. Direction colours stay on the map and model cards. The mark does not say "good" or "bad", and the rank text beside it does.
- Forced colours (accepted advice): the dot has a transparent 2px border, and under `@media (forced-colors: active)` the dot uses `CanvasText` for its border and fill (`Canvas` for the hollow dot's fill), and the track and ticks use `CanvasText`, so the dot and the filled/hollow difference stay visible. The ring box-shadow is not relied on.
- Unreliable estimate: the dot is hollow (fill `--surface`, 2px `--evergreen` border), in addition to the word "Unreliable estimate". Shape and word, so it does not rely on colour.
- Missing value: no mark. The cell reads "Not available".
- Legacy Valdez-Cordova value: no mark, because the value belongs to a former area and its place among the current 149 would mislead.
- Theme: all three tokens redefine in `.dark`, so nothing else is needed. Dot against surface is above 6:1 in both themes (see Contrast check).

## Measure table (All measures)

- Each category is a real `h4` (`--text-lg`, 650, margin 0) that contains one full-width `<button aria-expanded aria-controls>`. This follows the Accessibility Specialist's position, which I accept (it replaces my earlier `<details>` with the heading inside the summary). The button looks the same as before: text "Outcomes, 6 measures" (count in `--text-sm` `--ink-muted`), then at the right the word "Hide" or "Show" in `--text-sm`, `--evergreen`, weight 600, plus a chevron. The "Hide"/"Show" word and chevron are visual only (`aria-hidden`); the button's accessible name is the visible label and never changes, and `aria-expanded` carries the state. The button has `min-height: 2.75rem` (never a fixed height), a transparent background, 1px `--line` bottom border, text left-aligned, label wrapping at narrow widths, and `--wash` on hover. Focus is the global ring (drawn inset with `outline-offset: -2px` so the full-width row does not clip it).
- The panel below is the group's content with `hidden="until-found"`, so find-in-page still reaches it. This is a small custom component (the Technical Architect builds it); there is no transition, so it stays motion-free. The chevron changes by `aria-expanded` state, with no animation.
- The heading is not itself folded. A link to a category (the rail sub-links) opens the group and focuses its toggle button (`useHashFocus`), also on a cold load.
- Under each summary: one source and year line (`--text-sm`, `--ink-muted`) when the whole group shares them. Then the table.
- Roles (from the Accessibility Specialist's review, accepted): the table, its rows and cells carry explicit `role` attributes (`table`, `rowgroup`, `row`, `columnheader`, `rowheader`, `cell`) so they survive the phone layout's `display` override. The measure name is a row header (`th scope="row"`). The phone layout hides the header row with the `.visually-hidden` clip pattern, never `display:none`. Every row keeps the same cells: a row with no range keeps an empty Range cell, drawn with no generated label on phones and no dash. The same applies to the Similar counties table and its phone stack, from one markup.
- Desktop table: `.methodology-table` rules (`--text-sm`, `tabular-nums`, `--line` row rules, no outer frame). The header is `--ink-muted`, 600. Columns: Measure (flexible, with ⓘ at the end of the name), Value, Range, Rank. Rank text is visually hidden full text plus an `aria-hidden` short form.
  - Value cell: value in `--ink`, weight 650. The mark sits under the number, with 0.25rem between. Cell width 11rem.
  - Range cell: "3.1 to 4.4" in `--ink-muted`; the cell is left out of the row when the source gives none (an empty cell is not a dash).
  - Rank cell: the existing rank text in `--ink`; "Not ranked" in `--ink-muted`.
  - Row padding 0.5rem 0.75rem, so a row with a mark is about 3rem tall.
- Phone (below 721px): each row stacks and the table's header row is visually hidden. Cells become blocks:
  1. Measure name, `--text-base`, 600, with its ⓘ.
  2. A line with the value (`--text-lg`, 700, `tabular-nums`) and the mark filling the rest of the line (flex, `max-width: 9rem`).
  3. A `--text-sm` `--ink-muted` line: "Range: 3.1 to 4.4 · Rank: 12th of 149". Each piece carries a small text label from `data-label` (`::before`), so meaning does not depend on position (Experience Designer's requirement).
  - Row padding 0.75rem 0, `--line` rule between rows. No horizontal scroll.
- Flags in the value line, in this order: value, then the badge. If the badge does not fit, it wraps below the value, left-aligned.

### Flags

| Case | Treatment | Not colour alone because |
|---|---|---|
| Unreliable estimate | Badge: `--wash` fill, 1px `--line-strong` border, `--ink` text, `--text-xs`, 600, `--radius-full`, with a small caution-triangle icon at the left. Followed by a "Methodology" link in `--text-xs` | words, icon and the hollow dot |
| Legacy (Valdez-Cordova) | Plain text in the value cell: "Former Valdez-Cordova area only:" in `--ink-muted`, then the value and year in `--ink`. No badge, no mark | words |
| Not available | "Not available" in `--ink-muted`, then "Why?" link in `--text-sm`. No mark. The row is not dimmed; reduced opacity would lower contrast | words |
| Not reported (race and ethnicity) | "Not reported" in `--ink-muted` in place of the figure, no dot or interval | words |

`--alert` is not used for any of these. They are limits of the data, not errors, and red would read as a verdict on the county.

## Model cards (stacked)

- The section opens with the intro paragraph (max 65ch, `--text-base`), then three cards stacked with 1rem between.
- Each card is a `--surface` box with a 1px `--line` border, `--radius-lg`, padding 1rem 1.25rem, max-width 40rem. That keeps the Plot charts near the size they are drawn for. The existing `.model-card` (`--text-sm`, three-column figures, tier badge) goes inside unchanged. The tier colours and bar colours are the existing data colours, and they are the same in both themes.
- Card title: the outcome name as `h4`, `--text-xl`, 700. The title row keeps the ⓘ and has no outcome select (the page has no switcher).
- The factor heading "Factors associated with this estimate" is `h5` equivalent, `--text-sm`, 650, as the panel's `h4`.
- Rhythm: cards are separated only by space, with no extra rule between sections inside a card beyond the existing `.model-divider`.
- Heading levels inside a card: page h2, section h3, card title h4, factor heading h5, and any other heading in the card shifts one level with them, so none skips or repeats.
- Excluded outcome: a card of the same size, with `--wash` fill, 1px dashed `--ink-muted` border (changed from `--line-strong`, about 5.4:1 on `--wash` in light) and the title as above. Below the title is one line: an info icon and the copy.md sentence in `--ink`. The dashed border plus the icon and words mark it as different from a real result, with no colour signal.
- Builder note: styles written as `.panel-body h3 / h4` do not apply on the page. The card's heading margins need equivalents under `.county-page`, and the card's heading level must be settable (h4 on the page, h3 in the panel).

## Landing page controls

- Filter row: Input with the existing `.county-search-icon` (left 0.75rem), full width on phones and `max-width: 22rem` from 721px. Label "Find a county" is a visible label above the box, `--text-sm`, 600. Clear is a Button `ghost` `sm`, placed to the right of the box, shown only when there is text. It is at least 44px tall on phones. The Escape-to-clear behaviour is Experience's.
- Match count: `--text-sm`, `--ink-muted`, `aria-live="polite"`, margin 0.5rem above.
- "Jump to" row: label `--text-sm` `--ink-muted`, then four Buttons `secondary` `sm` as links, each with the count in `tabular-nums`. They wrap. Sections that the filter hides are hidden in this row too (so no link goes to nothing).
- No-match state: the sentence in `--ink`, with the Clear button right after it. No icon.
- Phone: the filter, then Jump to, then sections. Nothing is sticky.

## Other sections

- **Who lives here:** existing component in a plain section (no card), same type sizes.
- **Similar counties:** a table from 721px (`.similar-table` tokens, `--text-sm`, columns County, Life expectancy, Premature death, Injury deaths, in a `--surface` frame with `--line` border and `--radius-lg`). Below 721px each peer is a stacked block: the county link on top (`--text-base`, 600, `--evergreen`), then three labelled values in the same three-up grid as `.model-figures` (label over value, `--text-xs` `--ink-muted` over `--text-sm` 600). Peer links keep the underline (they sit in a table, among text).
- **Race and ethnicity:** the three-sentence note in `--ink-muted`, `--text-sm`, max 65ch, above the existing `.race-breakdown-*` rows at their current size. Rows are in source order, one neutral ink (`--chart-ink` dot, `--chart-muted` interval), no group emphasised. The existing "first row bold" rule in `.race-breakdown-row:first-child` must not apply here, because it would highlight the first group; scope it to the panel.
- **Sources and method:** `--text-sm`, `--ink-muted`, a top rule, max 65ch, the repeat "Show in the explorer" Button `secondary` below.
- **Explorer panel link "Open county page":** an ordinary link in `--evergreen`, `--text-sm`, under the county name, underlined at rest, padded to a 44px target on the phone drawer. No icon, no button.

## States

| Component | default | hover | focus | active | disabled | error | empty | loading |
|---|---|---|---|---|---|---|---|---|
| Name link (landing) | `--evergreen`, no underline | 2px underline | global 2px `--focus` outline | same as hover | n/a | n/a | n/a | n/a |
| Filter input | existing Input | existing | global ring | existing | n/a | n/a | placeholder "Start typing a name" | n/a |
| Clear button | ghost `sm` | `--wash` | global ring | existing | hidden when box is empty | n/a | n/a | n/a |
| Jump chip | secondary `sm` | existing | global ring | existing | n/a | n/a | hidden when no matches | n/a |
| Rail link | `--ink`, `--line` left rule | `--wash` background | global ring | n/a | n/a | n/a | n/a | n/a |
| Rail link, current | `--evergreen` left rule, 700 | same | same | n/a | n/a | n/a | n/a | n/a |
| Phone disclosure | closed, chevron right | `--wash` | global ring | n/a | n/a | n/a | n/a | n/a |
| Measure group summary | open, chevron down | `--wash` on the summary | global ring | n/a | n/a | n/a | a group always has at least one measure | n/a |
| Measure row | as above | none (rows are not interactive) | its ⓘ and links only | n/a | n/a | n/a | "Not available" | n/a |
| Mark | evergreen dot | none | not focusable | n/a | none | none | not drawn | n/a |
| Model card | as panel | none | none | n/a | n/a | n/a | excluded card (dashed) | n/a |
| Page | rendered | n/a | focus moves to the `h2`, outline per global rule | n/a | n/a | existing error page | n/a | existing `.app-status` "Loading data…" in `--ink-muted`; no skeletons |
| Not found | as above | existing buttons | global ring | existing | n/a | this is the error | n/a | n/a |

Focus is the site's single global `:focus-visible` rule. No component sets its own ring. The rail and measure-group links draw it with the normal 2px offset; rail links are in a column with 0.25rem padding, so rings do not touch.

Motion: none beyond the existing. No transitions on the chevron, no smooth scrolling, no fade on filter results, so nothing needs a `prefers-reduced-motion` rule.

## Tokens

No new token. No changed token. Considered and rejected:
- A "mark" colour: `--evergreen` already means "your county" on the strip plot; a second colour would add a data colour that must clear the ΔE 15 separation test.
- A "caution" colour for flags: ink on `--wash` plus an icon is enough, and a new warm hue would sit near the data oranges.
- A rail-width or measure-column token: one-off layout values in rem, like the existing `11rem` rail.

New CSS values that are not tokens (layout only, same as existing rules): rail 11rem, content max 48rem, card max 40rem, name column width 15rem, mark 12px high and 10px dot, value column 11rem. They follow the site's habit of rem values in component rules. `tokenUsage.test.ts` should pass, as there are no raw colours, font sizes or radii.

## Contrast check

Computed by hand from the token hex values (WCAG relative luminance); numbers are approximate to one decimal. The build should add the pairs I mark "add" to `tokens.test.ts` if they are not already covered.

| Pair | Light | Dark | Needs | Result |
|---|---|---|---|---|
| `--ink` on `--surface` | about 15 | about 13 | 4.5 | pass |
| `--ink-muted` on `--surface` | 6.3 | 6.6 | 4.5 | pass |
| `--ink-muted` on `--paper` | 5.8 | about 6.1 | 4.5 | pass (add) |
| `--ink-muted` on `--wash` (flag-adjacent text, hover rows) | 5.4 | 5.7 | 4.5 | pass (add) |
| `--ink` on `--wash` (Unreliable badge) | about 12 | about 11 | 4.5 | pass |
| `--evergreen` text on `--surface` | 6.3 | 7.7 | 4.5 | pass |
| `--evergreen` text on `--paper` (landing links) | 5.8 | about 7 | 4.5 | pass |
| `--evergreen` text on `--wash` (hover) | 5.3 | about 6.5 | 4.5 | pass (add) |
| Dot `--evergreen` on `--surface` | 6.3 | 7.7 | 3 | pass |
| Dot `--evergreen` on `--wash` (not used; the dot sits on the surface) | n/a | n/a | n/a | n/a |
| Track and ticks `--line-strong` on `--surface` | about 3.4 | 3.8 | 3 | pass |
| Dashed card border `--ink-muted` on `--wash` (changed) | 5.4 | 5.7 | 3 | pass; `--line-strong` on `--wash` (3.03 light, about 3.3 dark) is also added to `tokens.test.ts` |
| Focus ring `--focus` | per existing test | per existing test | 3 | pass |

Status without colour alone: unreliable = word + icon + hollow dot; not available / not reported / legacy = words; excluded model outcome = words + icon + dashed border; current rail item = bold + left rule, as well as colour; dot position = text rank beside it. No status uses `--alert`.

Data colours (tiers, factor bars) are untouched, so their meaning and the existing dark-theme edge on coloured factor bars carry over.

## Reflow, zoom and target size (from the accessibility review)

- At 320 CSS px and at 400% zoom there is no horizontal scroll and nothing clipped. Rows, summaries and buttons use `min-height` only, never a fixed height. Long names (headings, breadcrumb, links, similar-county links) use `overflow-wrap: anywhere`. The group toggle label wraps. The three-up model figures wrap in a card about 280px wide. Charts size to their container. The landing columns fall to one.
- Every interactive target is at least 24 by 24 CSS px: ⓘ button (existing ghost icon button; check it), breadcrumb links (`padding-block: 0.25rem` on `--text-sm`, about 28px), rail links (about 28px), Jump chips (Button `sm`), Clear (ghost `sm`), landing name links (`padding-block: 0.25rem` on desktop, 44px on phones), and the panel's "Open county page" link. Phones keep 44px for buttons and landing links as before.
- Lists with `list-style: none` (landing lists, breadcrumb, rail) carry `role="list"`. The breadcrumb separator is written `content: "/"` first and then `content: "/" / ""`.
- "On this page", "Jump to" and "Breadcrumb" are labelled `nav`s, not headings. The desktop rail and phone disclosure are not both visible: the hidden one is `display: none`.
- The race and ethnicity section is confirmed on the page. The explorer panel does not show it today, so no existing page instance exists. Only the kept component's styles carry over, and the first-row bold stays scoped to the panel.
- The unreliable rule is confirmed by the Privacy Engineer: unreliable values stay visible with their flag (badge and hollow dot).

## Acceptance (visual, testable)

1. The Counties section's CSS has no hex or `rgb()` colour, no raw `font-size` and no raw `border-radius`; `tokenUsage.test.ts` passes.
2. No new CSS custom property appears in `:root` or `.dark`; `tokens.test.ts` still passes.
3. On each page the h2 is the first heading after the site header, then h3 sections, then h4; no level is skipped (axe heading-order) in both themes.
4. At 375px and at 1280px, in light and dark, the county page and landing page have no horizontal scroll and axe finds no contrast, target-size or scrollable-region violation.
5. A page has no filled evergreen `primary` Button, except "Browse all counties" on the not-found page.
6. From 721px the rail is visible and sticky, and exactly one rail item has `aria-current="location"` at any scroll position. Below 721px it is a `<details>` closed on load, and nothing on the page is `position: sticky`.
7. A measure row's mark is `aria-hidden`, uses only `--line-strong`, `--evergreen` and `--surface`, and its dot is within its track at values 0 and 1. A missing or legacy value has no mark. An unreliable value has a hollow dot and the word "Unreliable estimate".
8. No row's status is shown by colour alone: removing colour (grayscale emulation) leaves every flag, missing value and excluded card still readable and distinct.
9. Each measure group is an `h4` containing a button; its name equals its visible label and does not change with state; Enter and Space toggle it; a link to a collapsed group opens it and focuses its toggle, on a cold load too.
14. At 320px and 400% zoom nothing scrolls horizontally, rows have no fixed heights, and every target is at least 24px (44px for landing name links and buttons on phones).
15. In forced-colours mode the dot is visible and hollow differs from filled.
10. The model cards render the three outcomes in the same colours in both themes; the factor bars keep the dark-theme ink edge.
11. The race-and-ethnicity rows have no emphasised first row on the page.
12. A strip plot is drawn only in the three model cards, and no `@observablehq/plot` call is made per measure row.
13. Stacked rows on phones carry a text label for Range and Rank.

## Asks of other Roles (not decisions of mine)

- **Experience Designer:** add one line of copy that explains the mark, for example under the All measures intro: "The dot shows where this county falls between the lowest and highest values among all 149 counties. It is position, not a judgement." Without it the dot reads as better-to-the-right on measures where that is wrong. The copy is theirs to word.
- **Technical Architect:** the model card's heading level must be a prop, and the panel-scoped `.panel-body h3/h4` rules need page equivalents; the `.race-breakdown-row:first-child` bold must be scoped to the panel; the measure-group heading in a `<summary>` needs `useHashFocus` to open it; the stacked-table CSS (display override on `table`, `tr`, `td`) should be checked by the Accessibility Specialist for lost table semantics in the browsers e2e covers.
- **Accessibility Specialist:** confirm the 44px minimum for plain name links in landing lists (I set it on phones) and the borderline dashed border pair above.

## Return

Status: done
Summary: The Counties section needs no new colour or token. It reuses Evergreen, the strip-plot "your county" dot for the per-row mark, the Methodology rail and Fold patterns, and the existing model card, race-breakdown and similar-counties styles. The proposal is in the visual treatment file; no DESIGN.md draft is made (D-002).
Files written: package:visual-designer/visual.md
Amends: none (no canon:DESIGN.md draft, per D-002)
Decisions: no new tokens (a second data or caution colour would need the ΔE 15 test and sit near the data oranges); no `primary` button on the county page so the data stays the most prominent thing; unreliable flagged by word, icon and hollow dot, never `--alert`; the mark has no direction colour; the rail reuses ReadingRail's CSS, not the component, because its phone form is a sticky bar.
Disagreements: none.
Questions for the human: none.
Untrusted content noticed: none
Sensitive material: none
