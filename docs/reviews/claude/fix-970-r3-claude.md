Reviewed head: 667110877e4e2acdc3f65974549a59894f0c2a77

# Round 3 — `fix-970` (backlog #970, goal-tree agenda step states) — Claude half

Scope: the whole branch (`git diff origin/master...HEAD`), with the round-2 fold (`git diff d243e5d52..HEAD`) read
hardest. Acceptance criteria: row 970's Fix and FAILS IF clauses.

## What was run

- `python3 scripts/goal-tree.py --self-test` at HEAD: **843/843 passed** (32 s).
- One mutation on a COPY of the tree (`git archive HEAD` into the scratchpad, NOT a git repository):
  "970 r2 (1): the waits lookup keys on the step's mentions, not its declared source". Result **842/843**, the one
  red being the case it names ("⭐ backlog #970 r2 (Codex High): a step takes the waits of its DECLARED source…",
  got `['next','next','blocked','next']`, want `['blocked','next','next','next']`). Since the copy has no `.git`,
  the other 842 green there also shows no 970 case passes by reading this machine's git.
- `git cat-file -e` measured here: an absent full oid exits 1; `<commit>:<absent path>` exits 128; a present path
  exits 0. These match the fold's `_head_unread_why` arms.
- A probe script (scratchpad `rev-970/probe_r3.py`) driving `derive_thread` / `derive_agenda` on hand-built sources.

## Did each round-2 fold close its finding?

- **R2-CX-H1 (waits keyed on mentions) — closed.** `derive_agenda` (`scripts/goal-tree.py:3384`) now looks up
  `waits.get(_refset(source))`, the same key set `derive_thread` gets as `refs`. Measured: a thread
  `{backlog #12}` waiting makes `backlog #12 · watch PR #30` ❌ blocked; a thread `{PR #30}` alone does not.
- **R2-CX-M1 (timeout called "not fetched") — closed.** `given = min(30, left)` is fractional (`:2475`); a runner
  exit 124 is named a timeout with the `given` seconds; `git cat-file -e` decides "not fetched" (exit 1) and "no
  backlog file" (exit 0 then 128); anything else falls back to git show's own exit and message. Each probe is
  bounded by `min(30, deadline - clock())` and skipped at `left <= 0`. Worst-case overrun of the shared deadline is
  `_SS._run`'s DRAIN (1 s) per call that is killed — at most one per PR, since a probe only runs with time left and a
  timed-out probe leaves `left <= 0` for the next. The 10 s budget stays far inside the Refresh's 60 s.
- **R2-CX-L1 (missing row hides fates) — closed.** The `gone` arm (`:1360`) composes CANNOT RUN's reason with every
  filed clause and every fate (deduplicated by text, as the non-gone arm does). Neither list can be dropped: both are
  built before the branch on `gone`. CANNOT RUN keeps precedence. The added `fated and` guard on the glyph rule
  (`:1368`) is inert for a filed-only step (a filed row is live, so `not live_rows` was already false).

## Findings

No BLOCKER, High or Medium.

### Info 1 — the waits join is exact-SET, so a thread naming the source PLUS its PR lends nothing

`scripts/goal-tree.py:3384` (fold-caused only in that the case now PINS this side of it; the exact-set join itself is
older, r2 Codex H1/H2 of an earlier round). A waiting thread whose refs are a strict superset of the declared source
(`fix · backlog #12, PR #30 · … · waits on …`, the common two-key shape in `docs/goal-threads.md`) does not lend its
wait to `backlog #12 · watch PR #30`; nor does a thread `{backlog #12}` lend to a step declaring
`backlog #12, backlog #13`. I tried to turn the first into a visible disagreement and could not: such a two-key leaf
derives ⏳ open, merged or not-found from its PR, never ⬜ next, so `derive_thread` never shows it ❌ (measured:
`{backlog #12, PR #30}` with PR #30 open → leaf `open`; with PR #40 unlisted → `notfound`). Applying that wait to the
step would instead create the false ❌ Codex's converse warned of. So the fold's choice is the right one; the
docstring sentence "a row the tree shows ❌ waiting is not ⬜ here" holds for every leaf that can actually show ❌.
**Suggested:** none required; if wanted, state the bound on `derive_agenda` ("a thread lends its wait only when its
ref SET equals the step's declared source").

### Info 2 — a missing row's CANNOT RUN still drops the step's open-PR detail

`scripts/goal-tree.py:1360-1364` (not fold-caused: master's `elif gone` replaced the detail too; the fold
deliberately appends only filed and fated clauses, as R2-CX-L1 asked). A step `backlog #777, PR #30 · …` with row 777
absent everywhere reads `CANNOT RUN — backlog #777 is not a row …` and does not say PR #30 is open. Rule 1 outranks
rule 2's glyph, but rule 2 also says an open PR is "kept"; on the agenda the PR's state is no longer named.
**Suggested:** append the prior detail when it names an open PR, or file it; Low value.

### Info 3 — "no backlog file" can be said of a commit whose TREE is absent (partial or shallow clone)

`scripts/goal-tree.py:2443` (fold-caused, new code). `git cat-file -e <oid>` exits 0 for a commit object that is
present, and `<oid>:docs/backlog.md` then exits 128 for ANY failure to resolve the path — including a tree object a
partial clone never fetched. That case would read "its head X has no docs/backlog.md". Not measured (this clone is
full); this project's clones are full, so it is theoretical. **Suggested:** none, or state it as a bound in the
docstring.

### Info 4 — a runner 124 for "exited, but a child held the pipe" is named a timeout

`scripts/goal-tree.py:2432` (fold-caused, new code). `_SS._run` returns 124 both for a real timeout and for "exited N,
but a process it started kept the pipe open past T s". `git show` starts no such child, and the call WAS killed at its
timeout, so "timed out after T s" is true of the call. No action.

## Cases and mutations

- Each of the six new mutations reads as dying for the reason its name claims: `int(left)` changes the ticking case's
  `3.5` to `3`; `if False` on rc 124, `if True` on `has == 1`, `False` for the path probe and `has = None` each change
  exactly the world(s) of the six-world `_hwhy` case they name; dropping `+ said` changes the new CANNOT RUN case.
  The re-anchored "waits keys on mentions" mutation was run (above) and killed by its named case.
- The `_hwhy` case's six worlds use a fake runner and a fake clock; the "no time left to probe" world advances the
  clock to the deadline, and asserts the probe was never asked. No case depends on this machine's git (shown by the
  copy without `.git`).
- Gap, not a defect: the clock in `_hwhy` is constant, so `given` and the probe's own `left` are equal; a mutation
  that passed `given` to the probe instead of `min(30, left)` would survive. Both bound the probe within the
  deadline in every real ordering except a slow git show, where `given` would overrun by up to the show's duration.

VERDICT: CONVERGED
