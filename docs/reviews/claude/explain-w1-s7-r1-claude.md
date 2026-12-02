Reviewed head: 47703a2064eb65b2d6d4e4648434cd516662d771

# Explain wave 1 S7 — review round 1, Claude half

**Subject:** PR #676, branch `explain-w1-s7-acceptance`, head `47703a20`, range `origin/master...HEAD` (plan Tasks 7,
11, 12; backlog #762). Adversarial: each brief claim was set up to be refuted. Experiments ran in `git archive HEAD`
copies under fresh `mktemp` directories. Nothing in the worktree was edited except this file.

## Findings

### M1 (Medium) — step 4's port half of the survivor check is unwitnessed: a mutant that drops it passes 126/126

`scripts/check-explain-wave1.py:917` — `if _pid_alive(pid) or socket_answers(port):`. The plan's Task 11 FAILS IF
names both halves: "the server's pid is alive **or its port answers** after `drive.py`'s record ends". Mutation in a
copy: `if _pid_alive(pid) or socket_answers(port):` → `if _pid_alive(pid):` → `--self-test` rc 0, **126/126**. The
pid-only half is killed (`if socket_answers(port):` → 125/126, "behaviour 9 (stub)"). So a server whose pid is gone
but whose port still answers (a re-exec, a second listener, or a wrong pid read from `--status`) reads step 4 MET,
and no case or manifest entry notices. The manifest's "outside survivor check dropped" entry removes the whole
condition, so it does not cover this. **Fix:** a stub case where `--status` reports a dead pid while a listener the
case owns holds the port → step 4 NOT MET naming the port; a manifest entry for the port half.

### M2 (Medium) — Task 7's FAILS IF clause "a time is not a clock time taken from `date`" fires, and the branch reinterprets it in prose

`docs/marketplace/spend-log.md` (the `## Wave 1 (explain plugin)` preamble). Every Start/End is reconstructed from
transcript timestamps read back on 12-01, stated openly ("RECONSTRUCTED AFTER THE FACT, NOT TIMED LIVE"). I checked the
reconstruction and it is faithful (below), so the numbers are good — but the plan's gate, as written, is FAILED, and
the branch disposes of that in its own text rather than in the plan. That is a retreat the author wrote for
themselves. **Fix:** amend Task 7's FAILS IF (and Task 12's "a time is not a clock time") to the clause that was
actually met — "each time is the first/last timestamped record of the run's named transcript, re-derivable from it" —
and say in the plan why `date` was not possible, so the gate is a stated observation again.

### L1 (Low) — three run lines have End equal to Start, against behaviour 3's "End after Start"

`docs/marketplace/spend-log.md`: "Task 2 behaviours review, Codex" (11-30 04:31 → 04:31, 0), "Task 3 behaviours review,
Codex" (08:51 → 08:51, 0), "S6 r3 review, Claude (first start, stopped)" (13:19 → 13:19, 0). Truncation to the
minute makes them 0; the plan's behaviour 3 says End after Start. Either state that a sub-minute run rounds to 0 and
is allowed, or record those runs at seconds.

### L2 (Low) — the S7 build line's End is not its transcript's last record, contrary to the stated method

The preamble says "Minutes are End − Start" of the first and last timestamped records. The S7 build transcript
(`agent-aexplain-w1-s7-build-3d7…`) runs **12-01 21:19 → 22:18** (59 min, read here); the line records 21:19 → 22:08
(49). The run's name discloses the cut ("End = the acceptance run passing"), so it is not hidden, but it is a
different rule for one line. Also outside both rows: the two sweep-fix commits `348091c8` (22:57) and `47703a20`
(23:07) are Task 11 work with no subagent transcript after 22:18 — coordinator time, which the preamble says is not
recorded. Say so beside the row, or count the S7 build to 22:18.

### L3 (Low) — step 5 reads MET when the contract names no command at all; the `bool(named)` clause is unwitnessed

`scripts/check-explain-wave1.py:932` — `bool(named) and not missing`. Mutation `bool(named) and not missing,` →
`not missing,` → 126/126. An empty or unreadable contract (the `except` at `:925` sets `text = ""`) would read step 5
MET with "unresolved 0". Add a case: a contract with no backticked command → NOT MET "the contract names no command".

### L4 (Low) — the base-prefix probe's rc check is unwitnessed

`:875` — `if base.rc or not base_prefix:` → `if not base_prefix:` → 126/126. A world python that prints a path then
fails would set `base_prefix` from a failed run, and step 7's exemption would be keyed to it. Add the case or drop the
claim.

### L5 (Low) — an unexpected exception (not `NotRun`/`CannotRun`) ends as a traceback, rc 1, which reads as NOT MET rather than CANNOT RUN

`:957` catches `(NotRun, iso.CannotRun)` only. `_copy`'s `shutil.copy2`/`mkdir` (`:160–169`), the `drive.py`
`write_text` (`:891`), and `repo.rglob`/`read_bytes` (`:948–950`) raise `OSError` uncaught; `accept_main`'s
`import fixture_git` (`:981`) is outside any guard. Python exits 1, the code the command uses for NOT MET. The plan's
FAILS IF: "a run that could not start is recorded as anything but CANNOT RUN". Not reproduced live (it needs an I/O
fault), so Low; a catch-all at `accept_main` mapping an unexpected exception to `CANNOT RUN … rc 2` closes it.

### L6 (Low) — the composed steering page is not byte-identical to a recomposition; it differs in the chrome stamp, which records an uncommitted tree

`docs/explainers/2026-11-23-brief-publishable-components.html:201` holds `generated <time>2026-12-01 22:08 · a0b9c82e ·
uncommitted changes</time>`. Recomposing from the fragment at HEAD (`brief-compose.py --content <fragment> --slug
publishable-components --title "Publishable components" --source <page> --out <tmp>`) differs from the committed page
on **that one line only** (the stamp: time and sha). So the content is composed, not typed (behaviour 3 holds in
substance), but the stamp says the page was generated from a dirty tree at a commit that is not the one that ships it.
The other ~200 added lines are the composer's own newer output (`--mono`, `.ex-pick`, the decision script), not
hand edits. Recompose from a clean tree at the commit that carries it, or accept the stamp as expected noise.

### L7 (Low) — backlog #763 is closed MOOT without its FAILS IF being checked

`docs/backlog.md:708`: closed because "every task of the plan (1–12) is built". The row's FAILS IF is "a task's
red-step commit contains implementation code" — a property of the commits already made, which closure as MOOT does not
examine. Either check the red-step commits of Tasks 1–12 and close FIXED/NOT-OBSERVED, or close MOOT with "FAILS IF
not checked".

### Note (no finding against this branch) — backlog #765's precondition

Backlog #765 says "Do, **before** plan Task 9 adds `server-suite-wave1-only` to CI's `--require`". CI's `--require`
(`.github/workflows/ci.yml:958`) holds it (added by S6) and #765 is still 🟢 open. The roadmap now ticks wave 1 done.
Not this branch's defect; the coordinator may want it on the record.

## Refutation attempts that held (claims verified)

1. **Task 11 one world, library, order.** `acceptance()` (`:832–967`) calls `iso.build_world` once on `wd/"world"`
   after refusing a non-empty `--world` or one inside `REPO`, then `iso.preflight(world, port)` (reasons → `NotRun`
   → rc 2), then `tree(world.root/"repo")`, then only `iso.run_isolated` calls. The library is imported
   (`_mkt_isolate`, `:788`), never its CLI. Port 7391 refused before any world (`:855`). Mutations I ran, each red:
   step-1 NOT RUN line ignored (125/126), step-3 `page_ok` dropped (125), step-4 pid half dropped (125), step-4 GET
   200 dropped (125), step-2 extra NOT RUN ignored (125), step-7 world-env check dropped (125), step-7 copied-file scan
   dropped (125), preflight ignored (124), live port allowed (124). Survivors are M1, L3, L4.
2. **The record is generated, and matches.** `docs/marketplace/wave-1-acceptance.md` names `096eb8ef`. `git diff
   096eb8ef HEAD -- scripts/` touches only the self-test body and the stub (and `sweep-growth.jsonl`), not
   `acceptance()`. I ran `--acceptance --world "$(mktemp -d)"` on a `git archive HEAD` copy (12-01 23:10 → 23:13):
   **rc 0, "acceptance: rc 0 — every step MET"**; every `STEP` line and step 6's six names are identical to the
   record; the only differences are `unobservable` lines (per-run process detail).
3. **Spend-log sums and sources.** Parsing every run line: 66 lines; Tasks 2–5 → 31 runs, **579** min; Tasks 1, 6–12 →
   35 runs, **850** min — both match the rows. Every line's Minutes equals End − Start; every time is `mm-dd hh:mm`;
   none has End before Start (three equal, L1). 850/285 = **2.98**, 850/525 = **1.62**, and each names its price
   (4.75 h = 8 components; 8.75 h = plus Tasks 8–10's 4.0 h). **Sources:** I listed every subagent transcript of the
   coordinating session started on or after 11-29 and every Codex rollout for 11-29..12-01 with its cwd. Every
   wave-1 Task 1–12 run (worktrees `explain-w1-s1`…`s7`, agents `w1-task*`, `w1t*`, `w1-s5/s6`, `*-s6-*`,
   `merge-s5-master`, `review-673-*`, and the unnamed `a47a4a…`, `a276e6…`, `a4df46…`, `a44110…`, `a2f184…`) has a
   line with the times I read. **No run of Tasks 2–5 lacks a line**; the one unnamed transcript in that window
   (`aa57bd3f…`, 11-30 12:51) is a review of PR #669 (goal-tree page), correctly absent. Review-round counts (12, 13)
   re-derive from the lines.
4. **Steering grades.** Tags in the page versus `origin/master`: three added (wave 1's `argued` and `measured` in the
   waves table, and the new "Wave 1's own cost" `measured` row); no other tag changed.
5. **Roadmap/backlog ticks.** S2–S6 ticks name PRs #666, #668, #670, #671, #673, #674 and SHAs that are on
   `origin/master` as stated. The wave box says "DONE when S7 merges", which is what the branch can claim.

## rc table

| Command | Where | rc |
|---|---|---|
| `python3 scripts/check-explain-wave1.py --self-test` | worktree (read-only run) | 0 (126/126) |
| `python3 scripts/check-fixture-variation.py` | worktree | 0 |
| `python3 scripts/check-docs.py` | worktree | 0 |
| `python3 scripts/gen-backlog-page.py --self-test` | worktree | 0 (253/253) |
| `python3 scripts/check-explain-wave1.py --acceptance --world "$(mktemp -d)"` | `git archive HEAD` copy | 0 (every step MET) |
| `python3 scripts/brief-compose.py --content <fragment> … --out <tmp>` | copy | 0 (differs from committed page in the stamp line only) |
| 13 single-clause mutations + `--self-test` | one fresh copy each | 1 for 10 (killed); 0 for 3 (M1, L3, L4 survive) |

## NOT RUN

- The PR body (Task 7/12 "re-derivation script pasted into the pull request"): not read — the brief forbids touching
  GitHub.
- `check-merge-ready.py`, `check-sweep-growth.py`, the full mutation sweep (`check-plan-code.py --mutate . --only
  check-explain-wave1.py`), `check-selftest-counts.py`: not run (time bound; Codex half runs concurrently).
- L5's exception path: argued from the code, not reproduced (needs an I/O fault).
- Spec §6/§7 read only through the plan's restatement.

VERDICT: NOT CONVERGED
