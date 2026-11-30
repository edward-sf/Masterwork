# Accessibility review: County pages (county-atlas)

## Target
No named target exists in a project document (D-002). The project's own practice points at WCAG 2.2 level AA: M7 treats 1.4.11 as binding, there is one global `:focus-visible` ring checked at 3:1, `tokens.test.ts` checks contrast, and axe runs in e2e. I applied WCAG 2.2 AA and recorded it as an assumption for the human to confirm (Question 1). Not checked from here: any browser or screen-reader behaviour. Every claim about assistive-technology output below is from knowledge, marked "unchecked", and each has a test requirement so the build proves it.

Stakes assumed: public static site, solo author, aggregate data. Requirements are limited to what is cheap in design and costly to retrofit.

## Surfaces
- `package:experience-designer/flows.md` F1-F8, `copy.md`, `package:visual-designer/visual.md`.
- Landing `/counties`, county page, not-found, explorer panel link, "On this page" rail and phone disclosure, measure groups and table, model cards, race and ethnicity, similar counties.

## Answers to the Visual Designer
1. **Stacked-table `display` override.** Yes, it can lose table semantics. Setting `display:block` (or flex or grid) on `table`, `tr`, `td` and `th` makes some browser and screen-reader pairs drop the table, row and cell roles. Behaviour differs by browser and version (unchecked here). Required: put explicit `role` attributes (`table`, `rowgroup`, `row`, `columnheader`, `rowheader`, `cell`) on the elements, hide the header row with the site's `.visually-hidden` clip pattern and never `display:none`, and prove it with an ARIA snapshot test in every e2e browser project. The `::before` labels are fine as a visual aid. Two more points are in Issues 2 and 3.
2. **44px on landing name links.** Confirmed as good practice, and it is above the AA floor. WCAG 2.2 SC 2.5.8 (AA) needs 24 by 24 CSS px, or 24px of spacing. 44px is the AAA level (2.5.5). `2.75rem` is 44px at the default root size. Keep it on phones. On desktop, the links need at least 24px of block size (line height plus padding), because link-only lists are not "inline in a sentence".
3. **Dashed `--line-strong` on `--wash`.** I compute 3.03:1 in light (#7c8a8d on #e9edec), so it passes 1.4.11 with no margin. Dark is about 3.3. It is also not information-bearing: the words and icon identify the excluded card. So it is not required to change. Advice: use `--ink-muted` (about 5.4:1 on `--wash`) for the dashed border, which costs nothing, and add the pair to `tokens.test.ts` either way.

## Issues
Each is marked MUST (becomes a requirement) or ADVICE.

1. **Measure-group disclosure: heading inside `<summary>`, and a name that changes (MUST).** SC 4.1.2, 2.5.3, 1.3.1.
   - `summary` has the button role, and a button's children are presentational. An `h4` inside it is flattened in some browser and screen-reader pairs, so heading navigation may skip all categories (unchecked).
   - The proposed accessible name "Hide Outcomes" / "Show Outcomes", changing with state, breaks Label in Name. The visible text is "Outcomes, 6 measures" plus "Hide". A speech-input user who says "click Outcomes, 6 measures" fails, because the name does not contain the visible label. It also double-announces: the name says "Hide" while the state says "expanded".
   - Fix: a real `h4` that contains a `<button aria-expanded aria-controls>`. The button's name is the visible text ("Outcomes, 6 measures") and never changes. "Hide" and "Show" are visual only (`aria-hidden`), and `aria-expanded` carries the state. The panel uses `hidden="until-found"` so find-in-page still works. Alternative: keep `details` and place the `h4` outside it, above a `summary` that reads "Show or hide these measures" with the same fixed name. Either removes the problem.
2. **Stacked table: semantics, the omitted Range cell, row headers (MUST).** SC 1.3.1.
   - Restore roles as in answer 1.
   - Measure name must be a `th scope="row"` (role `rowheader`), so screen-reader users get the row context for the value, range and rank.
   - "Range left out of the row" must not remove the `td`. Keep an empty `td` so every row has the same column count. On phones, hide the generated label for an empty cell.
   - The same applies to the Similar counties table and its phone stack: one set of markup, never two rendered copies.
3. **Repeated link text (MUST, cheap).** SC 2.4.4. "Why?", "Methodology" (flag link) and "See this measure on the map" repeat dozens of times. Each needs a visually hidden suffix naming the measure ("Why? Median income is not available"). The ⓘ button needs a unique name ("About {measure}"), not "More info". If the ⓘ popover contains a link, it must be reachable by keyboard, dismissible with Esc, and keep showing while hovered or focused (SC 1.4.13). If the existing InfoTip is a tooltip that cannot hold a link, the "See this measure on the map" link has to move out of it, or into the row (unchecked: I cannot read InfoTip).
4. **Model-card charts (MUST).** SC 1.1.1, 1.4.1. I could not read the components, so the build must verify each chart against this rule. A chart is either `role="img"` with an `aria-label` that states what it shows, or `aria-hidden` because the same facts are already in adjacent text.
   - Strip plot: the county's value, and the lowest and highest across the 149 counties, in text. The label includes the outcome name, since three cards repeat.
   - Factor bars: a text list of each factor with its direction, in "associated with" wording. Bar colour must not be the only carrier of direction.
   - Residual range: the actual value, the estimate and the interval, in text. This is likely already in the card's figures.
   - Nothing may be available only on hover. The tier is already a word badge, which is good.
5. **Mark is `aria-hidden` (ADVICE, with one MUST).** Fine for ranked measures, where the rank text says the same thing in words. For "Not ranked" measures the dot is the only place the county's position among the 149 appears. That is a real, accepted gap at these stakes. Record it. It does not need a fix now. MUST: the mark explanation the Visual Designer asked for ("position, not a judgement") is visible text above the table, and it does not call the mark hidden or optional. The dot is a filled background with a ring `box-shadow`, and both vanish in Windows forced-colours mode. Advice: give the dot a transparent 2px border and, under `@media (forced-colors: active)`, system colours (`CanvasText`, `Canvas`), so it stays visible and the hollow/filled difference survives. The word "Unreliable estimate" already carries that flag.
6. **Rank text (MUST).** The "visually hidden full label" must be visually hidden text, with the visible short form `aria-hidden`. Do not put `aria-label` on a plain `span`, which many screen readers ignore.
7. **Heading structure (MUST, small).** The outline h2 page, h3 sections, h4 outcomes and categories, h5 factor heading is sound if the site header holds the h1 (unchecked). Requirements:
   - "On this page" and "Jump to" are not headings; use `nav` with `aria-label`.
   - The model card's heading level is a prop (the Visual Designer already says so), and every other heading inside the card (for example any "Why this estimate" block) must also shift one level, so none sits at a level that skips or repeats the page's.
   - The repeated h5 "Factors associated with this estimate" is acceptable because each sits under a distinct h4.
   - Landing: h2, then h3 per state.
8. **Landing filter announcements (MUST).** SC 4.1.3.
   - The live region (`role="status"`) is always in the DOM and empty until the box has text, so nothing is announced on load. The count ("3 counties match") and the no-match sentence both live in it. Do not mount the region conditionally, or the first message is lost.
   - Announcing on every keystroke is chatty. Advice: debounce about 400 ms.
   - Clear is shown only when there is text, so activating it removes the focused element. Focus must go back to the input (SC 2.4.3). Escape does the same.
   - Heading counts: "Washington, 39 counties" while the filtered list shows 3 is confusing. Advice: show "Washington, 3 of 39 counties" while filtering.
   - Hidden state sections and Jump chips use `display:none` (or `hidden`), never opacity or off-screen positioning.
   - The label is a real visible `<label>` bound to the input. Wrap the filter in `role="search"` or label it.
9. **Lists with `list-style:none` (MUST, one line).** VoiceOver in Safari drops list semantics (unchecked), so the 149 names read as loose links. Add `role="list"` on the landing lists, breadcrumb and rail lists. Breadcrumb separator: write `content:"/"` first, then the alt-text form `content:"/" / ""`, so older browsers show the slash and newer ones do not read it.
10. **Focus on arrival (MUST, with a copy correction).** `useRouteFocus` does nothing on first render and nothing when the URL has a hash. It moves focus only when the pathname changes, to `[data-page-heading]`, waiting for it if it is not rendered yet.
    - **Direct load** of a county page: focus stays where the browser puts it, at the top of the document. That is correct and needs no code. F1 step 4 and experience acceptance 10 wrongly say focus moves to the heading on a direct load. Correct the wording. Do not add code to force it.
    - **Redirect from a numeric code:** this is a pathname change, so the hook focuses the heading once data and the canonical page render. Required: the redirect replaces history, keeps the hash and search, and shows no intermediate heading, so focus lands once, on the final page. If a hash is kept, the hook stands aside and `useHashFocus` must handle it (next point).
    - **Cold load with a hash** (`#all-measures`, a category id): the target does not exist until data loads. `useHashFocus` must wait for it, open a collapsed group, then focus and scroll it. Test it at cold load, not only after in-app navigation.
    - **Similar-county link:** the route component is reused, so the `h2` node persists and only its text changes. Required: the page key is the county code, so collapsed groups, scroll-spy and the filter state reset; focus lands on the new heading; the window is scrolled so the heading and its breadcrumb are on screen.
    - **Not found:** the heading carries `data-page-heading`. Same cold-load rule: no move on first render, and a move on in-app navigation.
    - Headings that are focus targets have `tabindex="-1"`. With Issue 1's fix the category heading is a plain heading, so the deep-link focus target for a category is its toggle button.
11. **"On this page" (MUST, small).**
    - One `nav` landmark exposed at a time. If the desktop rail and the phone `details` are both in the DOM, the hidden one is `display:none`. Landmark names are distinct: "On this page" and "Breadcrumb".
    - On phones, choosing a link closes the `details` while focus is on that link, which would drop focus to the body (SC 2.4.3). The hash handler must then move focus to the target heading or toggle.
    - Exactly one `aria-current="location"` on desktop, as the Visual Designer has it. Nothing is announced as the current item changes on scroll, which is acceptable.
    - The sticky rail has `overflow-y:auto`, which is fine because it holds focusable links.
12. **Flags (no change).** Unreliable is word, icon and hollow dot. Legacy, missing and not-reported are words. The icons are decorative and `aria-hidden`. `--alert` is not used. This is well done.
13. **Reflow and zoom (MUST, test).** SC 1.4.10, 1.4.4, 1.4.12. At 320 CSS px (which is also 400% zoom at 1280), the page has no horizontal scroll and no clipped content, and the 721px breakpoint means 200% zoom at 1280 already gets the phone layout.
    - The three-up model figures inside a card of about 280px content width must wrap.
    - The Plot charts must size to their container, not a fixed width.
    - Long names ("Prince of Wales-Hyder Census Area") wrap in headings, breadcrumb and links (`overflow-wrap:anywhere` on those).
    - The group summary row wraps at 320.
    - No fixed heights on rows or summaries, only `min-height` (text-spacing override).
    - The multi-column landing list becomes one column.
14. **Target size (MUST, check).** SC 2.5.8, 24px minimum. Check the ⓘ button, breadcrumb links, rail links (0.25rem padding on `--text-sm` reaches about 28px, which is fine), Jump chips, Clear, and the panel's "Open county page" link. Phones keep 44px as designed.
15. **Reduced motion (no change).** The design adds no transition, no smooth scroll and no animation. `useRouteFocus` and anchor jumps use the default instant scroll. Keep it that way. The existing drawer already has its own reduced-motion rule.
16. **Race and ethnicity (no change).** Value, range and flag are text; bars are decoration (`aria-hidden`); source order; no colour carrying meaning. Keep the first-row emphasis scoped to the panel as the Visual Designer says.

## Requirements
Testable. Acceptance criteria are in the Return.
1. Measure and Similar-counties tables expose table, row, columnheader, rowheader and cell roles at 375px and at 1280px in every e2e browser project, checked by an ARIA snapshot. The header row is clip-hidden, not `display:none`. Every row has the same cell count.
2. Each category group is an `h4` containing a button with `aria-expanded`. Its name equals its visible text and does not change with state. Heading navigation lists all categories. Enter and Space toggle it. A hash link to a collapsed group opens it and focuses its toggle, on a cold load as well as in-app.
3. Every repeated link ("Why?", flag "Methodology", "See this measure on the map") and every ⓘ button has a name that includes the measure. Any popover that holds a link opens by keyboard, closes on Esc, and stays while hovered or focused.
4. Each model-card chart (strip plot, factor bars, residual range) has a text alternative, or is `aria-hidden` with its facts in adjacent text. The label includes the outcome name. No fact is available only on hover.
5. The rank cell has visually hidden full text and a hidden visible short form, not `aria-label` on a plain span. The mark is `aria-hidden`. The mark-explanation line is visible text.
6. Headings: h2, h3, h4, h5 with no level skipped, including inside the model card. "On this page", "Jump to" and "Breadcrumb" are labelled `nav` landmarks, not headings.
7. Landing: the status region is always mounted and empty until text is typed. Count and no-match text are announced through it. Clear and Escape return focus to the input. Hidden sections use `display:none`. Lists carry `role="list"`.
8. Focus: no forced move on a cold load. A pathname change moves focus to the page heading. The numeric-code redirect keeps hash and search and moves focus once. A similar-county link resets page state, focuses the new heading and leaves it on screen. Not-found has `data-page-heading`. Phone "On this page" link choice ends with focus on the target.
9. 320px and 400% zoom: no horizontal scroll on landing, county page and not-found, with the longest county name, in light and dark. No fixed heights.
10. Every interactive target is at least 24 by 24 CSS px. Landing name links and the panel link are 44px on phones.
11. No status relies on colour alone, in grayscale and in forced-colours (dot has a border or system colour).
12. Contrast pairs the Visual Designer marked "add" go into `tokens.test.ts`, plus `--line-strong` on `--wash` in both themes.

## Only at higher stakes
- Manual screen-reader passes (NVDA, VoiceOver, TalkBack) on the three page types; an automated pass is enough here.
- A text alternative that gives position among the 149 for "Not ranked" measures (for example a visually hidden "near the middle of all 149 counties" derived from the value). Needs a rule for wording, and a derived figure.
- A skip link from the top of the county page to "All measures".
- Per-measure data table fallback for the strip plots.

## Gaps
- **Position of "Not ranked" measures is visible only in the mark** (Issue 5). Recommended brief: "Give not-ranked measures a text position among the 149 counties". Accept for this package.
- **Windows forced-colours support for the dot**, if the one-line border fix is not made. Same brief.
