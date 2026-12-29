Reviewed head: 7f4e867a76054d7e31a06eb96f7a81afb154e2da

Subject: `git diff 38f822ee5..HEAD`, backlog #1100, backlog #1101 and backlog #1102. Round 1, Claude half.
Suites and mutations ran in staged copies with a scratch `HOME`. The Codex half was not read.

## Findings

### CL-1 (MINOR): `counts` still passes a line that shows both texts, when the second is not a plain `gaps` span
- **Where:** `scripts/gen-features-page.py`, `_real_tree_cases`, `counts`, the lambda `said`.
- **Claim:** the comment says "and no other gap text, in the index line and in the heading". The closing sentence of
  backlog #1100 says "the one right text and no other". Its "Fails if" is "a line or a heading with both texts … passes
  the self-test".
- **True instead:** `said` sees only `<span class="gaps…">` with `class` as the first attribute and no markup inside.
  With `gaps_html` changed to add the no-area sentence after the count of `summarise-a-playlist`, in the index line and
  in the heading, the whole suite stayed green, 132/132 and rc 0, in each of these four forms:
  1. `<span class="note">claims no area — gaps not counted</span>`
  2. the bare sentence, after the closed span
  3. `<span class="gaps none"><b>claims no area — gaps not counted</b></span>`
  4. `<span title="x" class="gaps none">claims no area — gaps not counted</span>`
- **Why only MINOR:** the page does none of this today. The fault the row was filed for, a second plain `gaps` span,
  does turn the case red.
- **Fix:** keep `said`, and also compare the visible text of the line and of the heading: take the tags out with
  `re.sub(r"<[^>]*>", "", html)`, then
  `re.findall(r"\d+ gaps?\b(?: \([^)]*\))?|claims no area — gaps not counted", text)` must equal the same one-item list.
  Tried with that comparison in place of `said`: 132/132 on the right page, and all four forms red, by `counts` alone.
  Or narrow the comment and the closing sentence to "no other `gaps` span".

## Held

- **A.** Outside self-test code the diff changes only two docstring counts, in `check-explain-waves.py` and
  `check-features.py`. `W3_SUITE_LISTS` is data that the wave-3 targets and acceptance read; its change follows the
  suite (see G).
- **B, the rest.** `not a == b == c` negates the whole chain. Two empty lists do not equal the one-item list, so a
  node missing from the page, or a pattern that finds nothing, is red. A plain second span in the no-area nodes
  (`0 gaps` after the sentence) is red. The new condition implies the old containment, so nothing is lost.
- **C.** With ` and not band` out of `claims_no_area`, "index: a node claiming and inheriting no area says so" is red.
  The item uses a closed row in the node's band, so the wanted text is `0 gaps`, as the comment says.
- **D.** With `branch = []` out, the new case is red. Read from the code: `### d` pops `b` and stops at the level-2
  `a`, so its parent is `a`, of another trunk. That is the reason in the case's name.
- **E.** With the bound out, the case ends by itself: `('RAISED LookupError: asked more than 100 times', 101, False)`.
  `case` calls its function at once, and the thread pool has been left by then, so no neighbour runs during
  `repeated`: neither `handed` nor `handing.locked()` can be changed by another run, and nothing is added for one.
  `free` came from `unshared()`, so it is in `handed`. The `with` frees the lock before `NotRun` is raised.
- **F.** All four new entries: `old` text present once, red name equal to `expect` under the harness's cut, control green.
  The entry for the port finder turns that one case red and no other (408/409).
- **G.** Manifests and pins agree: 139, 112, 348. Suites: 132/132, 157/157, 409/409. The names that
  `check-features.py --self-test` prints are the 157 names of its `W3_SUITE_LISTS` entry, with no difference either way.
  `check-sweep-growth.py --base 38f822ee5`: growth 59.1 s, allowance 60 s, OK. `check-plan-code.py --anchors .`,
  `check-docs.py` and `gen-backlog-page.py --self-test` pass. The closing sentences of backlog #1101 and backlog #1102
  are right; that of backlog #1100 is too wide (CL-1). All three still say `PR #NNN`, to be filled in when the PR exists.
- **H.** Choices the rows did not settle, each sound:
  - `unshared` takes a `source` parameter, so its case drives the real function and not a copy.
  - The case's source gives up after 100 repeats, which is what lets the mutation be judged and not time out.
  - The case for backlog #1101 compares every node's slug, trunk and parent, and the problems: wider than the row asks.
  - One mutation covers the index line and the heading together. A fault in the heading alone has no entry of its own;
    the architecture review measured it red with this comparison.

## Not checked

- The full mutation sweep, the other entries of the three manifests, and CI.
- A heading-only fault, run again: taken from the code and from the architecture review's table.
- The real `--acceptance` and `--wave 3 --run`.
- The new cases under heavy load or on Linux. The reading under E does not depend on timing.

VERDICT: CONVERGED
