---
schema_version: 1
title: County page addresses are a lasting interface, built in one place
status: accepted
supersedes: []
---
# 0001. County page addresses are a lasting interface, built in one place

<!-- Decision records name Roles, never people. -->

## Context

The county pages exist so a county can be shared, bookmarked and cited. Once an address has been shared, changing its shape breaks links the project cannot find or fix. Several county names repeat across the four states, and Alaska's area names are irregular.

## Decision

A county's address is `/counties/<st>/<county-name>`: the lowercase postal code, then the full Census name lowercased with every run of other characters turned into one hyphen. `/counties/<5-digit-code>`, upper-case addresses and a trailing slash redirect to it, and `/counties/<st>` redirects to that state's list. One module, `web/src/atlas/countyRoute.ts`, builds and reads every county address, for the browser and the build alike.

## Rationale

The state is in the address because names repeat. The suffix stays in the name so no rule has to guess which words to drop. The numeric code keeps working if a county is renamed. One module means the pages, the links and the generated files cannot disagree about an address.

## Consequences

The slug rule cannot change without breaking shared links. A data refresh that renames a county makes its old address read "County not found", though its code address still resolves. Two counties that would share an address fail the build.

Decided by: experience-designer and technical-architect.
