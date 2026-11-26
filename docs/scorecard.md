# Scorecard

The running scorecard for the success criteria, updated at each release and at six months. Definitions and thresholds are copied from [Measuring Success](../BRIEF.md#measuring-success) in the brief, which stays the authority: change them there first. An empty cell means not yet measured.

The thresholds are starting points. **4 projects** falls between success and failure, so it counts as **partial** and is judged on the other measures. Token and adapter metrics come only from the author's own local sessions. Friends' measures are self-reported and published only in aggregate. Nothing is collected as telemetry.

| Criterion | Metric | Source | Success | Failure | 0.1 |
|---|---|---|---|---|---|
| **Date** | | | | | 2026-11-26 |
| **Projects built** | Projects with **at least 3 delivered packages**, of varying sizes: at least one small (3–5 packages) and at least one large (15 or more) | `/masterwork:package-status` and git history in each project | 5 or more | 3 or fewer | |
| **Working on them felt easy** | The author's friction rating (1–5) in a short retrospective at the end of each project | Developer Journal | Median of 4 or higher | Median of 2 or lower | |
| **Friends tried it** | Friends (of the 5–10 hoped for) who delivered at least one package | Review form | 5 or more | 2 or fewer | |
| **Friends liked it** | A structured review after a friend's first delivered package: overall grade (*Recommend / Good / Needs work / Not for me*), plus 1–5 scores for shaping value, friction, and trust in the gates | Short form; responses anonymous, published only in aggregate | At least 4 reviewers *Good* or better, and no more than one *Not for me* | Half or more grade it *Needs work* or worse | |
| **Feedback captured** | Friends' critiques and feature requests filed as issues and triaged for a release | The plugin repository's issues | All filed; most triaged within two weeks | Feedback lost or left untriaged | |
| **Listed** | Anthropic plugin directory listing, or the fallback marketplace | Directory portal | Listed | Neither available | |
| **Token overhead** | **Overhead ratio:** Masterwork's own tokens (shaping, screening, orchestration) as a share of each package's total tokens, plus the author's "worth it" rating (1–5) per package | Claude Code's local usage data from the author's own sessions only, after the token-tracking privacy review | Ratio 25% or less, and "worth it" 4 or higher on 80% of packages | Ratio over 40%, or "worth it" 2 or lower on most packages | |
| **Integrations smooth** | Adapter failures needing a manual fix, per 10 packages; any silent drift; friends' integration score | Local adapter logs and `/masterwork:check-setup`; review form | 1 or fewer per 10 packages, zero silent drift, and a friends' score of 4 or higher | More than 3 per 10 packages, or any silent drift | |
| **Journal** | Entries: at least one per release and one per project. Plus a **legibility check** at each release: the author writes a "how it works" entry from the repository alone | Developer Journal | 10 or more entries, and every legibility check passes | Releases with no entry, or a legibility check the author couldn't write | |
