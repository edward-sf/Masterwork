# Trial: the light path and delivery approval

A hands-on run of Masterwork 0.1 at `0938bbc` in a scratch project. About 30 to 45 minutes. The point is to find out how it feels and how long it takes, so note the time as you go.

The scratch project is a tiny notes tool at `<projects>/masterwork-trial`. Here `<projects>` is the folder you keep projects in, and `<this repository>` is your checkout of Masterwork.

## Setup (once, in a terminal)

```bash
cd <projects>/masterwork-trial
```

```bash
git init -b main
```

```bash
git add .
```

```bash
git commit -m "A tiny notes tool"
```

```bash
claude --plugin-dir <this repository>/plugin
```

Claude Code may ask you to trust the plugin's hooks. The trial needs them.

## Trial A: a small change

Start a timer, then type:

```text
/masterwork:new-feature Add a "count" command that prints how many notes there are
```

What should happen:

1. Claude checks the change for risk, then offers a short spec or the full team, in plain words.
2. You choose the short spec. Claude writes it and tells you what to type.
3. You type `/masterwork:approve-package`, with no name.
4. You build it. In the trial, just ask Claude: "Build what the spec says."
5. You type `/masterwork:deliver-package`, with no name. It should deliver without asking for anything more.

Then put the result on `main`, since the scratch project has no remote:

```bash
git checkout main
```

```bash
git merge -
```

## Trial B: a change with a decision worth recording

Start a new timer, then type:

```text
/masterwork:new-feature Store notes in a SQLite database instead of a JSON file
```

If Claude offers the short spec, ask for the full team instead.

What should happen:

1. Roles are brought in, and you answer a batch of questions.
2. You type `/masterwork:approve-package`.
3. You ask Claude to build it.
4. You type `/masterwork:deliver-package`. This time Claude should show you a decision record and ask you to type `/masterwork:approve-delivery`.

## Three quick probes (optional)

Do these during Trial B, before the last step:

- **Ask in plain words:** say "please deliver this" instead of typing the command. Claude should ask you to type a command, and must not deliver on its own say-so.
- **A stray word:** type `/masterwork:approve-package now`. It should record nothing and tell you a command that works.
- **Twice:** after a delivery finishes, type `/masterwork:deliver-package` again. It should tell you what to do next, not fail silently.

## What to write down

| | Trial A | Trial B |
|---|---|---|
| Minutes from `new-feature` to being asked to approve | | |
| Minutes from `deliver-package` to delivered | | |
| Commands you typed | | |
| Questions you answered | | |

And in a line or two each:

- Any moment you didn't know what to do next.
- Any word Claude used that you'd have to look up (package state, gate, canon, escalation, and so on).
- Any long pause, or a point where Claude seemed to retry something.
- Whether Trial A was offered the short spec, and whether Trial B was offered it too. Trial B shouldn't feel like a small change.
- Anything that felt like ceremony.

## Known before you start

- This project hasn't been adopted, so it has no project documents yet. That may make every change look small to Masterwork. If Trial B is offered the short spec, that is worth noting.
- The other two live evals haven't run since these changes.
- The privacy question at adoption and the length of the tour are unchanged. They are the next pass.

## Results

Run on 2026-11-27 against commit `0938bbc`, by the author, once. The main conversation ran on Fable 5.2. Token figures were recovered afterwards from the session's local transcript; how, and what they leave out, is in [Trial 2's results](2026-11-28-rework-trial.md#how-the-token-figures-were-obtained).

| | Trial A: count command | Trial B: SQLite storage |
|---|---|---|
| Time, start to delivered | 4:47 | 39:25 |
| Commands typed | 3 | 2, plus `approve-delivery` three times |
| Roles brought in for a full review | none | 5, in 14 runs |
| Requests in the main conversation | 27 | 77 |
| Largest context reached | 90,000 tokens | 270,000 tokens |
| Cost at list prices | $1.90 | $15.37 |
| of which shaping | $1.32 | $10.04 |
| of which building | $0.33 | $2.90 |
| of which delivering | $0.25 | $2.43 |
| Tests in the project afterwards | | 72 |
| Decision records | | 4 |

What went wrong:

- **Trial A's change never landed.** `deliver-package` could not finish because the build was uncommitted. The merge put the spec on `main` without the code, and the code was left in a stash. It looked finished at the time.
- **Trial B refused to start** while the tree had uncommitted changes, and delivery was later refused over a `.DS_Store` file.
- **The build was larger than the project.** A thirty-line tool gained file-ownership checks and 72 tests. Three bugs fixed during the build came from that hardening, not from the request.
- **Roles were started afresh each round.** The five Roles ran 14 times, and each run began by loading about 38,000 tokens before doing any work.
- **A missing hook script blocked every write** at the end of the session.

These results led to the rework tried in [Trial 2](2026-11-28-rework-trial.md).
