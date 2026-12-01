---
schema_version: 1
title: Text from the data sources and from the address is only ever rendered as text
status: accepted
supersedes: []
---
# 0003. Text from the data sources and from the address is only ever rendered as text

<!-- Decision records name Roles, never people. -->

## Context

County names come from upstream sources, and the "County not found" page shows part of the address, which is chosen by whoever sends the link. The build step writes county names into HTML outside the framework's automatic escaping.

## Decision

Nothing in `web/src` renders raw HTML; a lint rule forbids it. The not-found page shows the address as a text child only, cut to 60 characters, never in an attribute, a link or the title. The build step escapes every value it writes, puts values only in title text or double-quoted attributes, and substitutes through a function, never a replacement string. Output paths are checked against fixed patterns and must sit inside the built `counties/` folder. Every redirect takes its path from the county list or a fixed in-app path, with search and hash passed as separate fields.

## Rationale

Escaping alone leaves replacement patterns such as `$&` in a name to be interpreted by string replacement, which would splice parts of the template into a tag. The output path is the first file path in the project built from data. Redirects built only from the county list cannot send a visitor to another site.

## Consequences

A county is looked up in the loaded county list and nowhere else; no request or file path is ever built from the address. Any future feature that shows upstream or address text follows the same rule.

Decided by: security-engineer.
