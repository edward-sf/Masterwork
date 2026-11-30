# Security review: County pages (county-atlas)

Stakes, from the spec: a public, read-only static site on GitHub Pages; aggregate published statistics and model output; no accounts, no server, no stored input, no personal data. The realistic harms are limited to script running on the site's origin (which could read the theme choice in local storage and deface the page, nothing more), a link on the site's own domain sending a visitor elsewhere, and misleading text shown under the site's name. Rigour is scaled to that.

## Scope

A short look at the two things shaping added after a clear screen, as asked:

1. The build-time Vite plugin that writes 149 county HTML files from the built `index.html` (design: "The build step (county shells)", "Slug rule").
2. The not-found page's echo of the address, and the new redirects (design: "Routes and redirects"; flows F7 and decision 1).

Read, read-only: `package:spec.md`, `package:decision-log.md`, `package:technical-architect/design.md`, `package:experience-designer/flows.md`, and in the codebase `web/vite.config.ts`, `web/index.html`, `web/public/404.html`, `web/public/spa-redirect.js`, `web/src/pages/spaRedirect.test.ts`, `web/src/App.tsx`, `web/e2e/pages-server.mjs`, `.github/workflows/build-deploy.yml`. A search of `web/src` found no `dangerouslySetInnerHTML` or `innerHTML` today.

Not reviewed: the pipeline's fetch code (whether every upstream fetch uses HTTPS is unchecked), and the code still to be written.

## Boundaries

| Boundary | What crosses | New? |
|---|---|---|
| Upstream public sources -> pipeline -> `counties.topojson` -> build plugin -> HTML files | County names (Census NAMELSAD) and state codes, written into HTML by string templating, and into output file paths | New: this is the first place upstream text reaches HTML outside React's escaping, and the first file path built from data |
| Visitor's address bar or a shared link -> router -> page | Path segments, search and hash | Existing (router, `?c=`, the 404 redirect); new in that path text is now shown on screen and drives redirects |
| 404.html -> `?p=` -> `spa-redirect.js` decode -> `history.replaceState` | The original path | Existing, unchanged, now also carries `/counties/...` |
| Landing filter text | Typed text, in memory only | Not a boundary: nothing stored, sent or put in the address |

## Threats

1. **Markup injection into a county HTML file (tampering, then script on the site's origin).** A county name containing markup or a quote would, without escaping, break out of `content="..."` or `<title>`.
   - Impact: moderate at these stakes (script on the origin; no accounts or data to steal). Likelihood: very low. Names come from Census, through the project's own pipeline in CI, and are a fixed, well-known set.
   - Mitigation: the design's `escapeHtml` of `& < > " '` is sufficient for text inside `<title>` (only `<` matters there) and for double-quoted attribute values, provided every inserted value goes only into those two places. Required: R1.
   - One gap the design does not mention: if the substitution uses JavaScript's `String.replace` with a replacement **string**, the sequences `$&`, `` $` ``, `$'` and `$1` in a name are interpreted, and escaping does not remove them (escaping turns `'` into `&#39;`, which leaves `$&` in place). The result splices parts of the template, such as the existing head scripts, into the tag. That is template text, not attacker markup, so it is a correctness and integrity fault rather than a script injection, but it is a way for upstream text to reshape the head. Required: R1 (use a replacer function or split and join).
2. **Path traversal in the build's file writes (tampering).** The output path is `counties/<st>/<slug>.html`, built from data.
   - Impact: overwriting files in `dist/` or beyond during the build. Likelihood: very low, and the slug rule already reduces every name to `[a-z0-9-]`.
   - Mitigation: the design asserts the slug regex; the state code needs the same, and the resolved path should be checked to sit inside `dist/counties/`. Required: R2.
3. **Script injection through the not-found echo (tampering).** The address text, decoded by the router, is shown on the page.
   - Impact: moderate if it happened. Likelihood: negligible as designed, because React renders strings as text.
   - Mitigation: React text only, never in an attribute, `href`, or `dangerouslySetInnerHTML`; the "Counties in Washington" link built from the matched known state, not the raw segment. Required: R3.
4. **Misleading text under the site's name (spoofing, content injection).** Someone shares `/counties/wa/<a sentence of their choosing>`, and the page shows it.
   - Impact: low (a crafted message appears inside a "County not found" sentence). Likelihood: low.
   - Mitigation: the 60-character cap and the fixed sentence around it already limit this enough at these stakes. Cut by characters, not UTF-16 units, so a cut never leaves a broken character. Included in R3. Stripping invisible direction-control characters is listed under higher stakes.
5. **Open redirect through the new redirects or the existing 404 redirect.**
   - The existing `spa-redirect.js` decode accepts only a `p` that starts with one `/` (it refuses `//` and `/\`), and always prefixes the base path, so its result is a path on this site. `history.replaceState` cannot change the origin in any case, so the 404 redirect cannot send a visitor elsewhere. The new routes do not change this.
   - The new redirects take their path only from `countyPath()` and carry the current search and hash. Search and hash cannot change the destination's origin when they are passed as their own fields. The risk would appear only if a build concatenated a string from raw address text into `to`. Required: R4.
   - The existing `*` route sends to `/`. Unchanged.
   - Impact if broken: low to moderate (phishing via the site's domain). Likelihood as designed: negligible.
6. **Trust in the exported data files at build time.** The build reads one fixed file that the project's own pipeline produced in the same CI job from public sources.
   - Treating it as trusted for structure but untrusted for text is the right level: names are escaped and constrained (R1, R2), malformed data fails the build, missing data skips safely to the 404 path, and duplicate addresses fail. JSON is parsed with `JSON.parse`, which runs nothing. The lookups use a `Map`, so an address segment such as `constructor` or `__proto__` cannot hit an inherited property.
   - A compromised upstream source could at worst publish wrong names, which would show visibly and still be escaped. That is acceptable at these stakes.
7. **Test server (`web/e2e/pages-server.mjs`) gains a `<path>.html` fallback.** It runs only locally and in CI, never on the deployed site. The containment check should still apply to the `.html` candidate. This is a correctness note, not a requirement.

No denial-of-service, repudiation or privilege concern applies: there is no server, no account and nothing to write to.

## Requirements

Each is a testable condition for the build. Costs are small: a few lines and one or two tests each.

- **R1. Shell values are escaped and inserted literally.** Every value written into a county HTML file goes through `escapeHtml` (`& < > " '`) and lands only in `<title>` text or a double-quoted attribute value. Substitution uses a replacer function or split and join, never a replacement string. Test (`shells.test.ts`): a fixture county named with `& < > " '` and with `$&`, `` $` ``, `$'` and `$1` produces a shell whose head, parsed with `DOMParser`, gives back the exact name in the title and each preview tag, has the same number of `<script>` and `<meta>` elements as `index.html`, and otherwise equals `index.html` (the design's brand test). Reason: this is the one place upstream text reaches HTML outside React. Cost: one test case and a function replacer.
- **R2. Output paths come only from validated parts.** The state code matches `^[a-z]{2}$` and the slug matches `^[a-z0-9]+(-[a-z0-9]+)*$` before use, and each resolved output path is checked to be inside `dist/counties/`; otherwise the build fails. Test: a fixture name containing `../` and `/` yields a file inside `counties/<st>/`. Reason: this is the first file write whose path is built from data. Cost: two lines and one test.
- **R3. The not-found echo is text only.** The address text is rendered as a React text child only, never placed in an attribute, a link target, the page title or `dangerouslySetInnerHTML`, and is cut to 60 characters with `Array.from` (by character). The state link on the not-found page is built from the matched state in the known county list, never from the raw segment. A lint rule (`react/no-danger`) or a source-scan test keeps `dangerouslySetInnerHTML` out of `web/src`. Tests: Vitest renders not-found for an address whose name segment is an encoded `<img>` tag with an error handler and for an encoded `<script>` tag, and asserts the text appears and no `img` or `script` element is created; the planned e2e test listens for `page.on("dialog")` and fails if one opens. Reason: the address is attacker-chosen and is now shown. Cost: one unit test, one lint rule.
- **R4. Redirect destinations are built, never copied.** Every redirect's path comes from `countyPath()` (or a fixed in-app path), and the current search and hash are passed as separate `search` and `hash` fields of the `to` object, never concatenated with address text into a string. Test (`countyRoute.test.ts`): `/counties/53033` with search `?p=//example.com` and hash `#//example.com` resolves to `{ pathname: "/counties/wa/king-county", ... }` with the path unchanged by them; in e2e the final URL's origin equals the site's. Keep `spaRedirect.test.ts`'s protocol-relative test as is. Reason: it keeps the redirects from ever becoming an open redirect. Cost: one test case.

## Only at higher stakes

None of this is required for this package.

- A Content Security Policy (as a `<meta>` tag, since Pages sets no headers). It would need hashes for the existing inline scripts in `index.html` and `404.html`, and would be the strongest single defence against any future injection.
- Strip invisible and direction-control characters (for example right-to-left overrides) from the not-found echo, so a crafted address cannot reorder the surrounding sentence.
- An allowlist of the 149 expected county codes and a check that names change only with a reviewed diff, or a pinned hash of the upstream source files, so a tampered upstream source fails the build instead of publishing.
- Confirm every pipeline fetch uses HTTPS (unchecked here).
- Subresource integrity on built assets (same-origin today, so of little value).

## Outcome

Met by requirements. Both new things are sound as designed: escaping `& < > " '` is sufficient for title text and double-quoted attributes, and React text with a 60-character cap is sufficient for the echo. Neither the new redirects nor the existing 404 redirect can send a visitor off the site. Trusting the pipeline's own data file for structure, while treating its text as untrusted, is reasonable for a build over public sources. R1 to R4 make each of those claims testable. R1 also closes one gap the design did not mention: replacement-string patterns in `String.replace`.
