---
schema_version: 1
title: Each county has an HTML file generated from the built home page
status: accepted
supersedes: []
---
# 0002. Each county has an HTML file generated from the built home page

<!-- Decision records name Roles, never people. -->

## Context

The site is a single-page app on GitHub Pages, which answers an unknown address with a 404 and a redirect into the app. A shared county link then previews as the generic site card and is unlikely to be indexed. The human decided that proper previews are worth a build step, and that the site stays on GitHub Pages.

## Decision

A Vite plugin runs after each build and writes `counties/<st>/<county-name>.html` for every county, as a copy of the built `index.html` with the title, description, social title, social description and address replaced, and a canonical link added. Each replaced tag must appear exactly once in `index.html`, or the build fails. A missing data file warns and writes nothing. A duplicate address or malformed data fails the build.

## Rationale

Generating from the built home page keeps one source for the page head, so the files cannot drift. A plugin, not a post-build script, covers every way the build is run. Missing data is a normal local build, and the 404 redirect still serves every county. The landing page has no file, because a `counties.html` beside a `counties/` folder is untested on GitHub Pages.

## Consequences

Every build with data writes 149 small files. Whether GitHub Pages serves `/counties/wa/king-county` from `king-county.html` with a 200 was not verified before release; if it does not, links still work through the redirect but lose their previews, and the output layout changes in one place. Moving to another static host would still need these files for previews.

Decided by: human (previews and hosting) and technical-architect (mechanism).
