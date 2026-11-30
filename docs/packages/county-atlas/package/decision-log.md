# Decision log

<!-- One entry per decision: the date, what was decided, and why. Never record secrets or personal data. -->

## D-001: Shape with the full team, not a short spec

- Date: 2026-11-30
- Decided by: human
- Affects: package:spec.md
- Why: offered a short spec or the full team after both screens came back clear, the human said "bring in the full team". A section of 149 new pages is a sizeable product and design change.

## D-002: Roles work in their own folders; no project documents are drafted in this package

- Date: 2026-11-30
- Decided by: workshop-facilitator (conduct of the session)
- Affects: package:spec.md
- Why: the project has no Masterwork project documents yet, so there is no section to change, and a whole-file draft would have to describe the entire existing project, which is the job of adopting the project, not of this feature.

## D-003: The pages give each county a lasting link and room to read; new data waits

- Date: 2026-11-30
- Decided by: human
- Affects: package:spec.md, package:product-strategist/framing.md
- Why: asked what a county page gives people that the site does not, the human said "For now (a) and (b). It gives us room to add new data later", where (a) was a lasting, shareable link and (b) more room to read.

## D-004: Main reader is people viewing the project as an example of work, then people who use county data

- Date: 2026-11-30
- Decided by: human
- Affects: package:spec.md, package:product-strategist/framing.md
- Why: the human answered "(c) followed by (b)". This differs from the Product Strategist's recommendation of (b) first.
- Dissent: product-strategist: recommended people who use county data for work or study as the main reader. Logged, not adopted.

## D-005: First version shows the panel's content with room and every measure; panel stays with a link; success is checked by repeatable checks

- Date: 2026-11-30
- Decided by: human
- Affects: package:spec.md
- Why: for the content, the link to the explorer and the measure of success, the human said "take the recommendations for the rest". That rules out new data, an automatic written summary, replacing the panel, and visitor tracking.

## D-006: The interview is closed and three cut ideas are recommended as briefs

- Date: 2026-11-30
- Decided by: product-strategist (owner of package:product-strategist/framing.md)
- Affects: package:product-strategist/framing.md, package:spec.md
- Why: the human's answers settle all five topics, and the non-goals follow from them and from the project's existing "associated with" rule. Cut ideas: a written county summary, new data on county pages, and a side-by-side county comparison.

## D-007: Build from the data already exported, look counties up in loaded data, put new code in web/src/atlas/

- Date: 2026-11-30
- Decided by: technical-architect (owner of package:technical-architect/design.md)
- Affects: package:technical-architect/design.md, package:spec.md
- Why: the five exported files already carry every measure, all three model outcomes, the race breakdowns and similar counties, so no contract change is needed; looking the county up in loaded data meets the Security Engineer's condition. Panel components are reused where they are, with two small refactors.

## D-008: The section is called "Counties", at /counties/<st>/<county-name>, with the numeric county code redirecting

- Date: 2026-11-30
- Decided by: experience-designer (owner of package:experience-designer/flows.md)
- Affects: package:experience-designer/flows.md, package:technical-architect/design.md, package:spec.md
- Why: "Atlas" in the menu would name the whole site as one of its parts, and "Counties" is the word a reader looks for. The state is in the address because several county names repeat across states. This accepts the Technical Architect's recommendation.

## D-009: County page order, a lightweight mark per measure row, and no previous/next navigation

- Date: 2026-11-30
- Decided by: experience-designer (owner of package:experience-designer/flows.md)
- Affects: package:experience-designer/flows.md, package:experience-designer/copy.md, package:spec.md
- Why: the model comes second because the main reader looks for it most; only the three model-card strip plots use the charting library, so the page avoids about 40 heavy charts; the data has no adjacency and an alphabetical neighbour means nothing. The landing page shows names only, so it does not read as a league table. Race and ethnicity goes last, in source order, never sorted, ranked or mapped.

## D-010: Privacy full review of the race and ethnicity section: no objection, four requirements

- Date: 2026-11-30
- Decided by: privacy-engineer (owner of package:privacy-engineer/review.md)
- Affects: package:privacy-engineer/review.md, package:experience-designer/flows.md, package:spec.md
- Why: the figures are published rates with the source's suppression already applied, and are already in the public data file, so a lasting, indexed page reveals nothing about any person. Unreliable values stay visible with their flag, because that flag is about precision, not disclosure. Requirements: no derived figures (R1), unreliable values shown and "Not reported" only for an empty entry (R2), no figures in preview or search text (R3), filter text stays in the tab (R4). The review also found that the explorer panel shows no race breakdown today, so the county page would be the first place the site shows it.

## D-011: Visual treatment uses existing tokens only; data limits never use the alert colour

- Date: 2026-11-30
- Decided by: visual-designer (owner of package:visual-designer/visual.md)
- Affects: package:visual-designer/visual.md, package:spec.md
- Why: a second mark colour or a caution colour would need the palette's separation test and would sit near the data oranges, and red on a data limit would read as a verdict on the county. The "On this page" rail reuses the methodology rail's styles but not its component, because its phone form is a sticky bar and the design calls for a non-sticky disclosure.

## D-012: County pages show the race and ethnicity breakdown as their own section

- Date: 2026-11-30
- Decided by: human
- Affects: package:spec.md, package:experience-designer/flows.md
- Why: told that the panel does not show the breakdown today, so the county page would be the first place the site shows it, the human answered "1a": yes, as its own section at the end of the page, with the Privacy Engineer's checks. The methodology page's sentence about where the breakdowns appear is updated to match.

## D-013: Each county gets a build-time HTML file, so shared links preview properly and can be indexed

- Date: 2026-11-30
- Decided by: human
- Affects: package:spec.md, package:technical-architect/design.md
- Why: the human answered "2a". A lasting, shareable link is the main point of the pages, and the main reader often arrives by a shared link. The site stays on GitHub Pages: asked whether hosting should be assessed, the human said "no need to assess hosting".

## D-014: Each measure group is a heading containing a button with a fixed name

- Date: 2026-11-30
- Decided by: experience-designer and visual-designer (owners of package:experience-designer/copy.md and package:visual-designer/visual.md)
- Affects: package:experience-designer/flows.md, package:experience-designer/copy.md, package:visual-designer/visual.md
- Why: the Accessibility Specialist objected that a heading inside a native disclosure summary may be skipped by heading navigation, and that a name that changes with state cannot be spoken by speech-input users. Both designers accepted its position when asked once, so no question went to the human.
- Dissent: none. The original design (native disclosure with "Hide/Show {Category}" as its name) was withdrawn by its owners.

## D-015: Accessibility review taken on; one known gap accepted

- Date: 2026-11-30
- Decided by: experience-designer and visual-designer, on the accessibility-specialist's review (package:accessibility-specialist/review.md)
- Affects: package:experience-designer/flows.md, package:experience-designer/copy.md, package:visual-designer/visual.md, package:spec.md
- Why: every must-change item was accepted: table roles kept when rows stack, repeated links named with their measure, chart text alternatives, focus and hash behaviour on arrival, reflow, and target sizes. The dashed border moved to a darker token for a contrast margin. Known gap: for measures that are not ranked, the county's position is shown only by the dot; recommended as a brief.

## D-016: The accessibility standard for the site is WCAG 2.2 AA

- Date: 2026-11-30
- Decided by: human
- Affects: package:spec.md, package:accessibility-specialist/review.md
- Why: asked which standard to commit to, the human said "Let's go with (a)", WCAG 2.2 AA. It matches what the project's earlier accessibility work already follows, and it is what this package's checks are measured against.

## D-017: County files are generated by a Vite plugin from the built index.html, one address module shared by browser and build

- Date: 2026-11-30
- Decided by: technical-architect (owner of package:technical-architect/design.md)
- Affects: package:technical-architect/design.md, package:spec.md
- Why: one source for the page head means the files cannot drift, and one pure module for the address rules means the browser and the build cannot disagree. Files are written as counties/<st>/<slug>.html because a folder-style file would make every chosen address redirect first. Missing data warns and skips, since a local build without data is normal; a duplicate address or malformed data fails the build. No new dependency.

## D-018: "All measures" lists the 29 non-demographic measures in a fixed order, Outcomes first; three charting-library charts per page

- Date: 2026-11-30
- Decided by: technical-architect (owner of package:technical-architect/design.md)
- Affects: package:technical-architect/design.md, package:experience-designer/flows.md, package:spec.md
- Why: the data's demographic flag is also set on one measure outside the Demographics category, so filtering by the flag avoids showing "65 and older" twice, and the data's own order does not put Outcomes first. Only the strip plot uses the charting library, so three strip plots beside the model cards keep the page fast in throttled tests.

## D-019: Shaping widened what security screening covered, so the Security Engineer reviews two points

- Date: 2026-11-30
- Decided by: workshop-facilitator (conduct of the session), on the technical-architect's recommendation
- Affects: package:security-engineer/, package:spec.md
- Why: the build step writes county names into HTML outside the framework's automatic escaping, and the not-found page shows text from the address. Neither was in the one-sentence intent that was screened.

## D-020: Copy corrected against the code; a state-only address redirects to that state's section of the landing page

- Date: 2026-11-30
- Decided by: experience-designer (owner of package:experience-designer/flows.md and copy.md)
- Affects: package:experience-designer/flows.md, package:experience-designer/copy.md, package:technical-architect/design.md, package:spec.md
- Why: the Technical Architect's code check showed ranks cover only counties with data, interval levels vary by source, and the model data's exclusion reason is national, so the copy now says only what is true per measure and uses fixed wording for excluded outcomes. The title separator follows the site's one title function. The Technical Architect asked the Experience Designer to decide the state-only address and offered not-found as its default; the Experience Designer chose a redirect because someone trimming a county address expects the state list.
- Dissent: technical-architect: default was not-found with a link to the state. Offered as a default for the owner to accept or overrule, not held as a position. Logged, not adopted.

## D-021: Security full review of the build step, the not-found page and the redirects: no objection, four requirements

- Date: 2026-11-30
- Decided by: security-engineer (owner of package:security-engineer/review.md)
- Affects: package:security-engineer/review.md, package:technical-architect/design.md, package:spec.md
- Why: escaping is enough for title text and quoted attribute values, and plain text cut to 60 characters is enough for the not-found page. Neither the new redirects nor the existing one can send a visitor to another site. Trusting the pipeline's own data file for structure while treating its text as untrusted is reasonable. Requirements: escaped, literal substitution in the build (R1, closing a gap the design missed with replacement-string patterns), validated output paths (R2), text-only display of the address (R3), and redirects built only from the county list (R4).

Screening — privacy-engineer: clear — I read the package spec only. The project has no PRIVACY.md or ARCHITECTURE.md under masterwork/canon/, and the task barred reading the codebase, so the screen rests on the spec's stakes line and Intent plus the background you supplied. The change adds one page per county (149) to a static, read-only site, showing that county's health statistics and model output in more detail than the existing county panel. Each of the six questions was answered no. The data is published aggregate county statistics and model output, not data about a person. Nothing is stored, sent or logged from users, since there is no server and no user input. The spec names no new third party, no analytics, no consent or default change, no retention change, and no new dataset linkage that could identify anyone. Caveat: the Scope, Out of scope and Acceptance sections are empty, so this judges the Intent alone. Re-screen if the scope adds analytics, a map or tile provider, an embedded third-party widget, a feedback or comment form, or a search or sharing feature that records visits. County-level race and ethnicity breakdowns with small counts (for example in the smaller Alaska counties) are a statistical disclosure question rather than a personal-data flow. It is already published as aggregate data, so I note it for the full review only if it is shown more prominently.

Screening — security-engineer: clear — I read only the package spec, since the project has no SECURITY.md or ARCHITECTURE.md yet and the screen's other reads did not exist. The change adds one static page per county (149) to the existing React site, showing more detail on that county's health and model data. It adds no new input source, no user-submitted data, no accounts, no authentication, no server-side code, no commands or queries built from input, and no model-driven actions. Every page would be rendered from the same five published static files the explorer already reads, so nothing crosses a new trust boundary. The one thing to hold to is that the build renders source text as plain text and never as raw HTML, and that it finds each county's page from the already-loaded data rather than building a file path from the URL. The spec's Scope and Acceptance sections are blank, so this screen covers the intent only. Re-screen if the build adds a new dependency (for example a routing or charting library), a free-text field from the upstream sources, or any fetch whose path comes from the URL.
