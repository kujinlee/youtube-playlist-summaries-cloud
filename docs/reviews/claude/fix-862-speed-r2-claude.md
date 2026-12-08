Reviewed head: 80ee715ae7539f9d004f58f388d1685b95e51861

# Round 2 — `fix-862-speed` — Claude half (adversarial, run inline by the coordinator)

Run inline, not by a subagent: the usage hook refuses new agent spawns above 84.6% weekly usage (it read 86%).
So this half is NOT independent of the coordinator. Weigh it accordingly.

## Findings

### LOW — case 721's 0.4 s deadline leaves 0.12–0.25 s of margin before the delayed listing is reached
`scripts/goal-tree.py:6285-6307`. The case needs the `--no-merged` listing to START before the 0.4 s ask deadline.
Measured on a copy, with a probe printing the time since the case's `read` began. Three runs under load (a 21-mutant
run in parallel): the listing started at 0.283, 0.180 and 0.146 s.
- Slowing the four git calls before it by 0.1 s each (on the copy): the listing started at 0.508 s on the probe clock,
  and the case still PASSED (735/735). The pass clock starts after the fetch, so it is later than the probe's.
- Slowing them by 0.3 s each: the listing was never reached. `[FAIL] ... got (0, 0, True), want (1, 0, True)`,
  734/735.

It fails LOUD, never vacuously: round 1's `listed` assertion turns a missed listing red. So it is a flake risk on a
runner about 5× slower on git, not a hole. The old 1.0 s deadline left about 0.7 s of margin. LOW: file it, no fix
needed in this PR.

## Attempts that did not break it
- **Early stop.** `suite_stop.State.record` drops a name from `_stop_left` only on a FAILED record of that EXACT name,
  and rc 5 (`STOPPED_RC`) needs `_stop_left` empty. So the stop cannot fire on a case that raises before it records,
  on a prefix collision (it is a set of exact names), or on a name recorded differently. A raise out of the body is
  caught by `_collect` as `suite body ended early` (a failure, so the full-run rc is non-zero). A stop the body
  swallows is rc 2. Names `record` would refuse (leading or trailing space, newline, `: got `, a duplicate) would show
  as failures in a full run: 735/735 passes, twice, so there are none today.
- **Case 720's budgets** (0.5/0.25 s, bound 2.0 s): every hang is 3 s, so a pass that waited on any hang takes at
  least 3 s, past the bound. The margin between the bound and the case's real time is 1.5 s, the same as before the
  change (1.0 + 1.5). It passed under load, twice.
- **Case 719's fast-import fixture vs the old per-branch commits.** `put` writes `opened.format(q=name)` to
  `ASKS_REL/<name>`, which is byte for byte what the stream inlines. Each branch is `master` plus one commit adding that
  file, and the new assertion checks this for b0 and b19. Old and new both leave the working tree on `master` with a
  clean index. The author defaults to the committer (`t <t@t>`), as before. The commit timestamps differ, but no
  assertion in the case reads them: it reads only the `cat-file` count, the asks shown and `err`.
- **The edge pin (393 / dea317dc9f22be59).** `check-shipping-sets.py --self-test` on the head passes 214/214 when
  `node_modules` is present (control: `git archive 80ee715a` plus a `node_modules` link, run outside the worktree). In
  this worktree, which has no `node_modules`, it is 174/214: every failure is the missing CommonMark renderer
  (CANNOT RUN), and none is the pin case.

## Commands run
- `python3 scripts/goal-tree.py --self-test` ×2, under load: rc 0, 735/735 (30 s and 33 s)
- `python3 scripts/suite_stop.py --self-test`: 31/31
- `python3 scripts/check-shipping-sets.py --self-test`: 174/214 here (no `node_modules`); 214/214 on an archive with
  `node_modules` linked
- Probe and sleep insertions in case 721, on a copy under `$TMPDIR` only. This worktree was not modified except for
  this file.

VERDICT: CONVERGED
