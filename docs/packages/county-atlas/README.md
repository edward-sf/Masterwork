# County atlas pages: the real work package for 0.1

Release 0.1 closes when one real work package can be followed from the request to its decision record. This is that package.

It was shaped, built and finished on 2026-11-30 in PNW Health Atlas, one of the author's portfolio projects: a public, static site of county health statistics. The plugin was loaded from a checkout of the release commit, `417b385`.

## What is here

| Folder or file | What it is |
| --- | --- |
| `package/` | The finished package, as Masterwork left it in the project's `.masterwork/archive/county-atlas/`. |
| `project-documents/` | What finishing wrote into the project's `masterwork/` folder: five decision records, the documents index and the configuration file. |
| `session-summary.md` | The session's own account, written at the author's request: the request, the 15 questions, the time taken, and what each Role could not reach. |

The files are copies, made by hand. Nothing in them was edited. The code that was built is in the project's own repository and is not copied here.

## Following it from request to record

1. **The request.** `package/spec.md` quotes it under Intent, as it was typed.
2. **Screening.** The last two entries of `package/decision-log.md` are the security and privacy screens. Both were clear.
3. **Questions and answers.** `session-summary.md` lists the questions. `package/decision-log.md` records each answer, D-001 to D-021, with who decided and why.
4. **The Roles' work.** `package/` has one folder for each Role that wrote something.
5. **The spec.** `package/spec.md`. `package/package.md` holds the hash recorded when it was approved.
6. **The decisions worth keeping.** Five drafts in `package/adrs/`.
7. **The decision records.** `project-documents/canon/decisions/`, 0001 to 0005, written when the package was finished.

One decision, start to end: the request asked for a page for each county. Question 7 in the summary asked whether those pages should preview properly when shared. The answer is D-013 in the decision log. The draft is `package/adrs/02-county-html-files-are-generated-at-build-time.md`. The record is `project-documents/canon/decisions/0002-each-county-has-an-html-file-generated-from-the-built-home-page.md`.

## What was checked

- The copy of the package matches the original: a file-by-file comparison found no difference.
- The SHA-256 of `package/spec.md` equals `approved_spec_sha256` in `package/package.md`, so the spec is the one that was approved.
- The session ran `mw` for this package from the checkout of `417b385`. This was read from the session's local log.
- Every file was searched for the author's name, email addresses and home folder paths. None was found. Six files were then read in full: the package manifest, the spec, the decision log, the security review, the privacy review and the product interview notes. The others were searched and not read in full.

## What was not checked

- The build. Whether the code meets the spec was judged in the session, not here.
- The session summary's figures for time. The summary says there is no total.
- Four points the summary lists as still open: how the host serves the county files after release, two points from the privacy review, one from the security review, and all screen-reader behaviour.
