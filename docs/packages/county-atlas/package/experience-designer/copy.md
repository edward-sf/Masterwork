# Copy: County pages

Voice: plain, short, no jargon, matches the existing panel and Methodology. Factors are "associated with" the model's estimate, never causes. `{…}` marks values filled in from data and always inserted as plain text.

## Menu
| Where | String |
|---|---|
| Primary menu | Counties |

## Explorer panel
| Where | String |
|---|---|
| Link under county name | Open county page |

## Landing page (`/counties`)
| Where | String |
|---|---|
| Page title | Counties · PNW Health Atlas |
| Heading | Counties |
| Intro | Every county in Washington, Oregon, Idaho and Alaska has its own page, with its health measures, model results and similar counties. Choose a county to open it. |
| Jump row label | Jump to |
| Jump items | Alaska ({n}) · Idaho ({n}) · Oregon ({n}) · Washington ({n}); counts are computed from the loaded data, never typed in |
| Filter label (visible, bound to the box) | Find a county |
| State heading while filtering | {State}, {m} of {n} counties |
| Status region | always present, empty until typing; carries the match count and the no-match sentence |
| Filter placeholder | Start typing a name |
| Match count (many) | {n} counties match |
| Match count (one) | 1 county matches |
| Clear button | Clear |
| State heading | {State}, {n} counties |
| No match | No county matches "{text}". Check the spelling, or clear the box to see all 149. |
| Loading | Loading data… |

## County page
| Where | String |
|---|---|
| Page title (the site's pageTitle(), middle dot) | {Name}, {ST} · PNW Health Atlas |
| Heading | {Name}, {ST} |
| Line under heading | {State full name} |
| Breadcrumb | Counties / {State} / {Name} |
| Action | Show in the explorer |
| Action | Methodology |
| In-page nav label | On this page |
| In-page nav items | Who lives here · What the model expects · All measures · Similar counties · Race and ethnicity · Sources and method |

### Who lives here
Existing component and copy, unchanged. Heading: Who lives here.

### What the model expects
| Where | String |
|---|---|
| Heading | What the model expects |
| Intro | For three outcomes, a model estimates what each county's value would be, given its other measures. The factors shown are associated with the model's estimate. They do not show what causes an outcome. {Methodology link: How the model works} |
| Card subheadings | Life expectancy · Premature death · Injury deaths |
| Factor heading in card (page only, through a prop; the panel keeps "Associated factors") | Factors associated with this estimate |
| Strip plot region name / text | {Outcome} across counties / {County}: {value}. Higher than N of M counties with data. Lowest {low}, highest {high}. |
| No result, figure not reported | The model has no result for this county because its {outcome} figure isn't reported. {Methodology link} (the card's existing wording) |
| No result, needed measures missing | The model has no result for this county because some of the measures it uses are not available here. {Methodology link} |

The model data's own reason text is never shown. The card's other wording is the existing ModelCard copy; it already uses "associated with".

### All measures
| Where | String |
|---|---|
| Heading | All measures |
| Intro | The other measures the site has for this county. A rank compares it with the counties that have data for that measure. Ranges are confidence intervals, with the level shown on each row; some measures have none. |
| Group names (fixed order) | Outcomes · Health behaviors · Access · Social & Economic |
| Mark explanation (visible, above first category) | The dot shows where this county falls between the lowest and highest values among counties with data for that measure. It is position, not a judgement. |
| Category heading (an h4 containing a button; the button's name is this text and never changes) | {Category}, {n} measures |
| Visual-only toggle word beside it (hidden from assistive technology) | Hide / Show |
| ⓘ button name | About {measure} |
| Table headers | Measure · Value · Range · Rank |
| Range cell | {lo} to {hi} ({level}% interval), level from the measure's own data |
| Group source line (only when every measure in the group shares it) | Source: {source}, {year} |
| Rank cell, not ranked | Not ranked |
| Rank, not ranked, ⓘ | For this measure neither a higher nor a lower value is better, so counties are not ranked. |
| Missing value | Not available |
| Missing, link (visible / full name) | Why? / Why? {measure} is not available |
| Unreliable flag | Unreliable estimate |
| Unreliable, link (visible / full name) | Methodology / Methodology: {measure} is an unreliable estimate |
| Legacy value | Former Valdez-Cordova area only: {value} ({year}) |
| Link in a measure's ⓘ (visible / full name), only if the ⓘ can hold a link | See this measure on the map / See {measure} on the map |
| Mark | Hidden from assistive technology; the rank text carries the meaning |
| Rank, short form (hidden from assistive technology) / full text (visually hidden) | the panel's existing form, such as "10/139" / the panel's existing full label (counts only counties with data) |
| Empty Range cell on phones | no label shown |

### Similar counties
| Where | String |
|---|---|
| Heading | Similar counties |
| Basis | Chosen for similar {features}. (existing basis wording, reused) |
| Columns | County · Life expectancy · Premature death · Injury deaths |
| Too few | Not enough data to find similar counties. |

### Race and ethnicity
| Where | String |
|---|---|
| Heading | Race and ethnicity |
| Heading of each breakdown (h4, names its measure) | {Measure}, by race and ethnicity (CHR {year}) |
| First row of each breakdown | County overall |
| Note | These figures show how a measure differs between groups of people in this county, as reported by the data source. Groups are small in some counties, so a figure can rest on few people and change a lot from year to year. Groups are listed in the source's order, and are not ranked or compared with other counties here. |
| Unreliable (value and range are kept) | Unreliable estimate |
| Group with an empty value | Not reported |
| No data | The data source reports no breakdown by race and ethnicity for this county. |

### Sources and method
| Where | String |
|---|---|
| Heading | Sources and method |
| Body | Data from CDC PLACES, County Health Rankings and the Census Bureau's American Community Survey, built on {date}. Years and definitions are on the Methodology page. |
| Link | Methodology |
| Repeat link, end of page | Show in the explorer |

## Preview text (HTML file for each county; the same for every county, name filled in, no figures)
| Where | String |
|---|---|
| Title and og:title | {Name}, {ST} · PNW Health Atlas |
| Description, og:description, twitter:description | Health measures, model results and similar counties for {Name}, {State}, in the PNW Health Atlas. |
| Landing page description | Browse the 149 counties of Washington, Oregon, Idaho and Alaska in the PNW Health Atlas. |

## Methodology page (one sentence changed)
| Where | String |
|---|---|
| Race breakdown section | The Explorer's county panel does not show these breakdowns; they appear in their own section on each county page. |
| "Who lives here" sentence | add "and on each county page" after "the county panel" |

## Landmark names
Breadcrumb · On this page · Jump to (labelled navigation, not headings)

## Not found
| Where | String |
|---|---|
| Title | County not found · PNW Health Atlas |
| Heading | County not found |
| Body | No county page matches "{text}". The address may have a typo, or the county name may have changed. |
| Next step | Browse the full list of counties to find the one you want. |
| Links | Browse all counties · Counties in {State} (only if the state is valid) · Open the explorer |

## Errors
| Where | String |
|---|---|
| Data failed | Existing error page and Try again button. |
| Page failed | Existing route error boundary. |
