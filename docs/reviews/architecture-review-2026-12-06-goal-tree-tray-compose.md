# Architecture review (Phase 6) — the goal-tree page's tray compose (backlog #847)

Convened 2026-12-06 on THRASHING by `docs/reviews/coordinator/fix-847-goal-tree-tray-r3-coordinator.md`. Subject:
branch `fix-847-goal-tree-tray` at `1f555737` (code identical to the round-3 reviewed head `9c468c86`; the two later
commits change review records only). Component: `write_page`, `_replace_into` and the timeline splice in
`scripts/goal-tree.py`, and `find_source` and `main` in `scripts/brief-compose.py`. No code is changed by this
review. `CONTEXT.md` and `docs/adr/` were consulted; no ADR decides how a generated page is composed or written,
and none is reopened.

## Verdict — REDESIGN, and a small one: the tray search goes back into the child process

1. **It is thrashing, and it has one root.** All seven fix-induced findings of rounds 2 and 3 descend from one
   fold: round 1's fix of R1-L3, a LOW. Four are behaviour changes; three are missing cases on code that fold chain
   added.
2. **The root is an unstated meaning of `--out`.** In `brief-compose.py:main`, `--out` is the file to write AND the
   page the tray search must skip (`find_source(a.source, root=root, exclude=out)`). The R1-L3 fold pointed `--out`
   at a private directory to get one atomic rename. That silently turned the exclusion off, so the fold moved the
   search into `write_page`'s own process to get it back.
3. **Recommendation: give `brief-compose.py` an `--exclude PATH` option and delete the in-process search.** The
   search then runs in the child again, under the child's one `subprocess` timeout, and every failure in it is a
   non-zero exit that `write_page` already turns into the tray-less page.
4. **It removes R3-M1, R3-M2, R3-L1 and R3-L3.** R3-M1 was driven on a prototype (below). The other three guard
   code that the redesign deletes.
5. **R3-L2 is not a defect to patch; it is a decision nobody wrote down.** Half of it is not a regression at all
   (measured below). The recommendation is one docstring sentence, no new branch.
6. **Nothing is NEEDS OWNER.** The redesign is owed one review half before the merge.

## The chain, finding by finding

**What each fold changed, quoted from the trees.** Before backlog #847 (`fdcffab1`), `write_page` ran one child:
`brief-compose.py --content <frag> --out <served path>` under `timeout=COMPOSE_TIMEOUT`. The child searched for a
tray, composed and wrote the served file. The backlog #847 fix (`776db6cf`) kept that and added a second in-process
write: the splice, `out.write_text(written.replace(seam, ...))`. Round 1's F5 (R1-L3) said that second write is not
atomic. The fold (`e20f3417`) composed into a temp directory and renamed once.

| Finding | Kind | Caused by | What was lost, and where it had lived |
|---|---|---|---|
| R2-M1 search has no deadline | behaviour | R1-L3 fold | the child's timeout covered the search; in-process it covered nothing |
| R2-L1 symlink replaced | behaviour | R1-L3 fold | `write_text` follows a link; `os.replace` does not |
| R3-M1 a bad candidate kills the build | behaviour | R1-L3 fold (found late) | any error in the child was rc≠0, hence a tray-less page |
| R3-M2 `timeout=left` unguarded | missing case | R2-M1 fold | (new code: the `left` arithmetic) |
| R3-L1 `left <= 0` unguarded | missing case | R2-M1 fold | (new code: the `left` arithmetic) |
| R3-L2 link into a missing or read-only directory raises | behaviour | R2-L1 fold | see *R3-L2* below |
| R3-L3 no manifest row for the deadline clause | missing row | R2-M1 fold | (new code: `find_source`'s `deadline`) |

**Thrashing or test floor?** Thrashing, in the armed sense: rounds 2 and 3 each carry behaviour findings caused by
the previous fold, in one function. The three missing-case findings are a test floor in themselves: any new
branch owes a case. They are counted here because the branches exist only to repair R2-M1, and R2-M1 exists only
because the search moved. Remove the move and the branches go with it.

**The coordinator's hypothesis holds for the search and needs one correction.** "Each move dropped a property the
subprocess gave for free" is true of the time bound and of the fallback on any error. It is not true of the
symlink. Writing through a link was a property of the write primitive (`write_text`), not of the process
boundary: the pre-#847 fallback wrote in-process and followed links too. So there are two roots, not one, and no
choice of boundary removes the second:

- **The boundary.** A child with a timeout is a PREEMPTIVE bound and a total error boundary. An in-process
  deadline is COOPERATIVE: `find_source` checks it between candidate reads, so one slow read is unbounded (the
  round-3 half noted this), and every exception type must be caught by name.
- **The write primitive.** A rename is atomic and needs a writable directory; a write in place follows links and
  can leave a half-written file. The fold chose the rename. That choice is right and its cost was never stated.

## Evidence

All probes ran on copies made with `git archive HEAD`, outside the worktree, in a scratch directory. The probe
script builds a served root in a temp directory, sets `EXPLAINER_SERVE_ROOT` to it and calls `write_page` with a
minimal snapshot; the tray comes from the newest tracked page in `docs/explainers/`. `~/explainers` was not read.

**At HEAD (`1f555737`):**

| Probe | Result |
|---|---|
| A. root with one tray page | `why=''`, page written with the tray |
| B. plus `dead.html -> gone.html` | `write_page` RAISED `FileNotFoundError`; no page (R3-M1 reproduced) |
| C. plus `unreadable.html` (mode 000) | `write_page` RAISED `PermissionError`; no page (R3-M1 reproduced) |
| D. the served page is the only tray candidate | tray-less page, reason "no page in … contains an Ask tray" |
| E. composer sleeps 20 s, `COMPOSE_TIMEOUT` set to 2 | tray-less page after 2.0 s |

**R3-L2, measured against the tree before backlog #847, not against the intermediate fold.** `_replace_into`
and plain `pathlib.Path.write_text` (what `fdcffab1` used), each on two links:

| Input | `write_text` (before backlog #847) | `_replace_into` (HEAD) |
|---|---|---|
| link dangling into a MISSING directory | raises `FileNotFoundError` | raises `FileNotFoundError` |
| link to a writable file in a READ-ONLY directory | writes through, link kept | raises `PermissionError` |

So the missing-directory half of R3-L2 never worked. The round-3 half compared it with the tree after the R1-L3
fold, which replaced the link with a file for one commit. The read-only-directory half is real and is the price of
any rename: the temp file must be created beside the target.

**The recommended redesign, prototyped on a copy (not committed, not in the worktree).** Two edits to
`brief-compose.py:main` (an `--exclude` argument; `find_source(..., exclude=<--exclude, else out>)`) and one to
`write_page` (the block from `why, source = "", tray_source` down to the `subprocess.run` replaced by the
pre-#847 single call with `"--exclude", str(out)` appended and `timeout=COMPOSE_TIMEOUT`).

| Probe on the prototype | Result |
|---|---|
| A. root with one tray page | `why=''`, page written with the tray |
| B. dangling candidate | tray-less page WRITTEN, `#tray-missing` present (R3-M1 gone) |
| C. unreadable candidate | tray-less page WRITTEN, `#tray-missing` present (R3-M1 gone) |
| D. the served page is the only tray candidate | same reason as HEAD: the exclusion holds across the process boundary |
| E. composer sleeps 20 s, `COMPOSE_TIMEOUT` set to 2 | tray-less page after 2.0 s |
| `python3 scripts/goal-tree.py --self-test` | rc=1, 695/696 |
| `python3 scripts/brief-compose.py --self-test` | rc=0, 281/281 |

The one failing goal-tree case is "backlog #847 R2-M1: a tray search that runs past the deadline…", which drives
the fake `clock` seam the redesign deletes. It is replaced, not dropped (see *What the build owes*).

## The candidates

| | (a) brief-compose composes around an excluded region itself | (b) one catch-all boundary inside `write_page` | (c) `--exclude`; the search returns to the child — RECOMMENDED |
|---|---|---|---|
| R3-M1 | removed | removed (catch `Exception`) | removed (driven) |
| R3-M2, R3-L1 | removed | NOT removed: the `left` arithmetic stays and owes two cases | removed: the arithmetic is deleted |
| R3-L3 | removed | NOT removed: owes the row | removed: the clause is deleted |
| R3-L2 | not touched | not touched | not touched (answered below) |
| Bound on the search | preemptive | cooperative; one slow read is unbounded | preemptive |
| Cost | marker semantics, the splice and its byte-identity case move into a composer four other generators call; M | S, and two more cases and a row | one argument and one line in `brief-compose.py`; about 20 lines DELETED from `write_page` and `find_source`; S |
| Newly risks | a regression in every page's composer; the seed-identity check (`seed_is_current`) covers the path | a catch-all hides a real bug in the splice as "no tray" | a failure in the scan reaches the page as a raw traceback (probe B's reason is multi-line) |

**Why not (a).** Its premise is that search, timeout, fallback and write can live in ONE process. They cannot. The
fallback exists for the case where the child is killed or crashes, so the process that writes the fallback page is
always the parent. The parent therefore keeps a write, and the write-primitive root is untouched. (a) also buys
something this component does not need: the size dependence is already solved here by the splice. Its real value
is to backlog #850 (the backlog page) and backlog #851 (the answerer's recompose), which share the cost. It should
be weighed there, with those two rows' measurements, not folded into this branch.

**Why not (b).** It is the fourth patch of the same kind. It keeps the search in a process that cannot be
interrupted and adds an exception rule to keep right by hand.

**The 60 s Refresh bound under (c).** Unchanged from HEAD: one 30 s bound over search and compose, as before
backlog #847. From the branch's recorded measurements (the round-1 fold's commit message: whole `--page` 12.6 s;
the backlog #847 row: compose 1.2 s), the in-process remainder is about 11.4 s. A hung child gives 11.4 + 30 =
41.4 s, leaving 18.6 s for the Refresh's own setup. That setup has never been measured; the `COMPOSE_TIMEOUT`
comment says so. I did not re-measure the real page (it lives in `~/explainers`, outside this review's reach).

## R3-L2 — the answer is a sentence, not a branch

A build that cannot write the served page cannot write the tray-less page either: both go through the same
`_replace_into`. So a write failure is outside what "a missing tray is NOT fatal" can promise, whatever the
design. The recommendation: `_replace_into`'s docstring states that the resolved target's directory must exist and
be writable, and that a failure there is fatal and loud. No fallback that replaces the link (R3 F4's first
option): that is the R2-L1 defect again, chosen on purpose.

## What the build owes (for the coordinator to dispatch)

1. `brief-compose.py`: `--exclude PATH`; `main` passes it to `find_source`. `find_source` loses `deadline` and
   `clock`, and the file loses `import time` if nothing else uses it.
2. `goal-tree.py:write_page`: one child call with `--exclude <out>` and `timeout=COMPOSE_TIMEOUT`; the `clock`
   parameter, `deadline`, `left` and the in-process `find_source` call are deleted.
3. Cases: probe B as a case (a dangling candidate gives a tray-less page that says why). The existing self-lift
   case stays and now proves the exclusion crosses the process boundary. A brief-compose case that `--exclude`
   is honoured when `--out` is elsewhere.
4. Manifest: the R2-M1 row is deleted; the R1-L3 exclusion row is re-anchored to `"--exclude", str(out)`; one row
   in `scripts/mutations/brief-compose.json` for `main` ignoring `--exclude`. Expected counts and
   `scripts/sweep-growth.jsonl` follow.
5. `_replace_into`'s docstring sentence (above), and the `COMPOSE_TIMEOUT` comment restated with this branch's
   numbers (see the next section, item 3).

## What was decided across these rounds and not written down

1. **`--out` meant three things.** Destination, the page the tray search skips, and where the side fragment goes.
   R1-L3 separated the first from the other two without saying so. The redesign names the second (`--exclude`).
2. **The served page is replaced by rename, so its directory must be writable, and a failed write is fatal.**
   Stated nowhere; R3-L2 is that silence.
3. **The 60 s bound is met by arithmetic, not by a mechanism, and the arithmetic in the code is stale.** The
   comment above `COMPOSE_TIMEOUT` still reasons from the 8.2 MB page of 2026-11-11 (compose 18.2 s, "30 is still
   1.6x the measured normal compose"). The compose is now 1.2 s, so 30 is about 25x. Whether to lower it is a
   small decision that should be made from a measured Refresh setup time, not guessed.
4. **"A missing tray is NOT fatal" has an edge nobody drew.** Rendering, the answers file and the chrome check run
   in-process before the lift and are fatal by design. Under the redesign the edge is simple to state: everything
   in the child is the lift and is not fatal; everything in the parent is the page and is.
5. **The whole 26 MB fragment is written beside the page on every build** (R1-M1: "written, not removed"). Its
   only reader is the answerer, which backlog #851 shows cannot recompose it within its own bound and whose answer
   the next Refresh erases. The reason to keep writing it lives in one code comment and depends on how backlog
   #851 is closed. That row should say so.
6. **Round 3 judged R3-L2 against the intermediate fold, not the shipped baseline.** A fix-induced finding should
   be compared with the last tree that shipped; here that changes half the finding.

## The REDESIGN bet, and the stop condition

**The bet:** the one review half owed on the redesign finds no finding in `write_page`, `_replace_into` or
`find_source` that the redesign's own change caused.

**It FAILS if** any of these is observed at the reviewed head:
- `write_page` calls `find_source` in its own process (`grep -n find_source scripts/goal-tree.py` shows a call
  outside the self-test);
- a served root holding a dangling or unreadable `*.html` makes `write_page` raise or write no page;
- with no `--source`, the tray is lifted from the served goal-tree page itself;
- a child that never returns keeps `write_page` past `COMPOSE_TIMEOUT` plus its measured in-process time;
- the review half reports a fix-induced finding in this component.

**Stop condition:** on a failure, no further fold in `write_page`. The finding is filed, and the remaining option
is (a), decided together with backlog #850 and backlog #851, because at that point the splice itself is what does
not fit outside the composer.

## Out of scope

Backlog #850 and backlog #851 themselves; brief-compose's ~29 parses of its input (the cause of the size
dependence for every page, not profiled here); concurrent Refreshes interleaving the page and side-fragment
renames (round 2: noted, no defect shown); the `check-fixture-variation.py` exemptions (accepted in round 2's
coordinator document).
