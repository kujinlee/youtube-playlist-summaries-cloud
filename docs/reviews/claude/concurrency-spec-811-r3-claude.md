Reviewed head: 68c2591d5431fbcf0446a3c86acad588c2110ed4

# Review round 3 — Claude half — `concurrency-spec-811` (backlog #811)

**PROOF OF SUBJECT.** `git rev-parse HEAD` → `68c2591d5431fbcf0446a3c86acad588c2110ed4`;
`git log --oneline -1` → `68c2591d Spec review r2 coordinator doc, backlog #811: 8 findings folded at 87d470ba`.
Subject: `docs/superpowers/specs/2026-12-03-concurrency-control-design.md` (963 lines) and
`docs/explainers/2026-12-03-brief-concurrency-control-spec-walkthrough.html` (870 lines) at that commit. Both read in full
(in ranges). Round documents read: `docs/reviews/coordinator/concurrency-spec-811-r1-coordinator.md`, `-r2-coordinator.md`.

Counts: **1 Blocking, 2 High (neither Blocking), 3 Medium (2 fix-induced), 2 Low.**

## 0. Round-2 fixes — do they hold?

| Fix | Holds? | Evidence |
|---|---|---|
| X2-1 best-effort hook, uncovered routes named, `batch-ci.py` self-calls, §5.5 | yes | spec :436-442, :452, :536-553, :556-584. But see C3-M2 (fix-induced) |
| X2-2 counts RUNS; exact push exception; one limit | yes | spec :472-481. But see C3-B1: the row it sits beside (:455) is wrong |
| X2-3 no clock re-grant; release / proven-gone / revoke | yes | spec :353-376, :418-424. See C3-M1 (fix-induced) |
| X2-4 222 line citations, 163 files | yes, re-run | `git grep -n 'backlog\.md:[0-9]' a26af4c6 -- docs scripts \| wc -l` → 222 |
| X2-5 §2.4 labelled MODELLED | yes | spec :93-116, :791-792 |
| X2-6 post-migration replay is an S2/S3 deliverable | yes | spec :760-769, :311-312, :686-687 |
| X2-7 query stated, 35 lines in 11 files | yes, re-run | the stated query prints 21+3+3+1×8 = 35 lines in 11 files (gen-backlog-page 21, goal-tree 3, check-features 3, eight files 1 each) |
| X2-8 Appendix A writes unreferenced tree objects | yes | spec :860-864 |

## 1. Findings

### C3-B1 — BLOCKING — the capacity gate waves through the push that ends every re-merge, which is the commonest start after a merge

- **Where.** spec :455 (`git push` to a branch with … a conflicting one | none | nothing | **never refused**), :447
  (the gated row says "an open, **mergeable** pull request"); page :328 (the SVG row "git push, no pull request or a
  conflicting one"). The falsifier :545-553 seeds only the "refused at the limit" rows, so it cannot observe this.
- **Evidence.** The spec's own premise (:19, :679-680, Q2 B :729): GitHub runs no CI on a conflicting pull request, so a
  pull request behind the front one must "merge master in and start its CI again". That restart is a `git push` of a
  merge commit to a pull request that is CONFLICTING at the moment the gate looks. The push resolves the conflict, the
  pull request becomes mergeable, and GitHub starts a full `synchronize` run of 39 heavy jobs. The gate keys on the
  pull request's state BEFORE the push and classifies it "nothing, never refused". After a merge, the coordinator or
  an agent re-merging the N-1 other pull requests is exactly the 12-03 shape (seven pushes within minutes), and every
  one of those pushes is on the row the gate never refuses. GitHub's mergeability is also often UNKNOWN right after
  master moves (`batch-ci.py` has a whole path for it, R2-F5 at its line ~1199/2266); the spec gives no rule for
  UNKNOWN.
- **Why Blocking.** It is S1, the recommended first slice, and it fails S1's own stated purpose on the dominant
  route, while the falsifier is built so it cannot see it.
- **Fix.** Classify a push by what it will START, not by the pull request's current state: for a branch with an open
  pull request, compute locally whether the pushed commit merges cleanly with the base (`git merge-tree --write-tree
  <base> <pushed-sha>`, the instrument §2.3 and §6.1 already use). Clean ⇒ it starts a run ⇒ the §5.2 rule applies
  (counted; refused at the limit unless every heavy run in flight is that pull request's own). Conflicting ⇒ no run
  ⇒ never refused. GitHub's mergeable/UNKNOWN state is not read. Add a seeded falsifier row: "a push of a merge
  commit to a CONFLICTING pull request, at the limit, with another pull request's run in flight, is refused."
  Fix :455, :447 and page :328 to match.

### C3-H1 — HIGH (not Blocking) — "a merge has no other heavy run to void, 0 of 41 pairs" is not true: merges are never gated

- **Where.** spec :653 (S1 effect), :674-678 ("0 of 41 pairs for starts the gate sees"); page :477 ("A merge voids the
  runs of the others — **prevented while the limit holds**"); Q1/Q5 recommendations lean on it.
- **Evidence.** The gate refuses STARTS. `gh pr merge` / `batch-ci.py land` are "never refused" (:453). Sequence: A's
  run ends green; the slot is free; the gate admits B's run (correctly, one in flight); A then merges (merge-when-ready
  runs `check-merge-ready.py` and waits on review, so A routinely merges AFTER the next start). If A and B share a
  ledger, B is now CONFLICTING and its in-flight run is voided — the same "void" §2.4 counts. The claim holds only
  under an ordering rule (merge the front pull request before starting the next run) that nothing in the spec states
  or enforces. With limit 1 the void costs at most one run per merge instead of six, which is real, but "0 of 41" is
  not the number.
- **Why not Blocking.** The recommendation (gate first) still stands on the starvation argument (:661-663) alone.
- **Fix.** Replace "0 of 41" with the bounded statement: at limit 1 a merge voids at most the one run in flight,
  and only if the two share a conflicting file; the void is avoided only when the coordinator merges the front pull
  request before admitting the next start. Either state that as the queue rule the gate replaces backlog #811's
  interim rule with, or make it mechanical (the gate prints, beside an admit, any open pull request with a finished
  green run that is not merged and conflicts with the one being admitted, via `merge-tree`). Same change on page :477.

### C3-H2 — HIGH (not Blocking) — "the three ledgers … coordinator-only today" is false: briefs authorise build and fold agents to write them, and a gate requires it

- **Where.** spec :340 (`coordinator-only today` | `nobody: a subagent's write is refused`), :382-384 (hook rule (a)),
  :418-421 (FAILS IF a subagent's ledger write succeeds).
- **Evidence (scratchpad briefs and landing files, this session).** `prompt-481-build-fold-r1.txt:7`: "add ONE row
  to scripts/sweep-growth.jsonl (subject build-481) if check-sweep-growth asks". `prompt-649-fold-r1.txt:8`: "You MAY
  edit those existing lines in place" (its sweep-growth row). Landings that record an agent writing a ledger itself:
  `landing-481-fold-r1.md:22` (sweep-growth row, 73 s), `landing-481-fold-r3.md:6` (commit `90a333d3`, sweep-growth
  row), `landing-481-build-t12.md:11` (sweep-growth row, 494 s), `landing-sweep-partition-p6.md:7` (`docs/backlog.md`
  committed in `9068420a`). `check-sweep-growth.py` (backlog #755) refuses a PR whose OWN diff does not record its
  growth, so an agent that adds a mutation cannot get its PR-only gate green without writing the ledger.
- **Estimate (labelled ESTIMATE, from 29 landing files and 120 briefs):** 4 of 29 landings (~14%) record a subagent
  writing a ledger directly; ~12 more hand ledger text to the lead as a "landing" section (the round trip already
  exists for those, at no restart cost). 51 of 120 briefs mention `docs/backlog.md`, 33 `sweep-growth.jsonl`. Under
  S6 as written, roughly one build/fold agent in seven would be refused mid-task on a write its brief authorised,
  report, and need a coordinator turn — the "refuse and report" cost the brief asked about lands here, not on
  ordinary files (which tickets no longer cover).
- **Why not Blocking.** S6 is last, behind a probe and a re-measurement (:686-687), and after S2 separates
  sweep-growth into per-entry files.
- **Fix.** Correct :340 to what is true ("written by the coordinator and, when a brief allows it, by build and fold
  agents"). Make hook rule (a) refuse an EDIT of an existing entry and allow a subagent to ADD a new entry file once
  that ledger is separated (S2/S3), which is the commutative write layer 1 exists to make safe; before separation,
  allow the write when the brief's grant names the ledger (a ticket on the ledger, bound at first use like
  `main-tree`). State the residual round-trip rate as an estimate.

### C3-M1 — MEDIUM, FIX-INDUCED (X2-3) — `ticket.py revoke` "refused from a subagent" has no seam

- **Where.** spec :363-366.
- **Evidence.** `agent_id` is a field of the PreToolUse hook PAYLOAD (:388-390), not of the process environment a
  `python3 scripts/ticket.py revoke` call runs in. The script cannot tell who called it. Refusing it from a subagent
  needs a `Bash` hook matching the outer command text — the best-effort choke point §5.1 already says misses `python -c`,
  a wrapper, an alias.
- **Fix.** Say the refusal is a `Bash` PreToolUse hook on the outer command, best-effort, with that bound; or drop the
  claim and rely on the audit trail (`revoke` records who/when/why and layer 4 prints revokes). Add it to the FAILS IF.

### C3-M2 — MEDIUM, FIX-INDUCED (X2-1/§5.5) — "the gate cancels the stale run first" loses a run when the push then fails, and the §5.2 exception rests on a group S1b removes

- **Where.** spec :568-571 (cancel, then push); :476-479 (the exception is defined as "the group that push cancels …
  MEASURED by reading `ci.yml`'s `concurrency:` key").
- **Evidence.** A PreToolUse hook runs before the push; if it cancels and the push is then rejected (non-fast-forward,
  network, the default-branch hook, the plan-leak pre-push hook), the pull request has no run and nothing restarts one.
  And after S1b the per-pull-request group no longer cancels anything, so the measured basis of :476-479 is gone; the
  rule must then read "runs the GATE will cancel".
- **Fix.** Push first, cancel after: with `cancel-in-progress` off the new run waits behind the old one, so the gate (or
  a PostToolUse step) cancels the OLD run by run id only after the push succeeded. Restate :476-479 so S1 and S1b each
  name who cancels.

### C3-M3 — MEDIUM — a capacity refusal in the middle of `batch-ci.py land` is unspecified

- **Where.** spec :452 ("calls `ci-capacity.py` itself before each of the two").
- **Evidence.** `land` merges members in order and pushes a landing refresh to a later member after an earlier one
  lands (`batch-ci.py` `_refresh`, its line 1286-1305). A refusal there leaves member 1 merged and member 2 DIRTY with
  no run. The spec says neither what `land` does nor that the outcome is a STOP.
- **Fix.** State it: `land` asks capacity once for the whole sequence (its own refreshes do not count against each
  other: each replaces a run the batch already covered), or a refusal is a STOP with the partial landing reported,
  like `land`'s existing STOP paths. Seed the case.

### C3-L1 — LOW — the approval card says the spec "then goes to review round 3"

- **Where.** page :493. Round 3 is this round. Fix: "then goes to the plan" (or whatever the round count is at
  approval time), and derive nothing round-numbered on the page.

### C3-L2 — LOW — Q3 and Q5 are close to mechanical

- **Where.** spec :731-751; page Q3, Q5 cards.
- **Evidence.** Q5's recommendation follows from Q1 and §8's numbers; its options B/C are argued against on the card
  itself. Q3 A is cheap, reversible and has a backstop (the whole-tree validation). Both could be D3/D4 with "say so on
  the approval card if you disagree", as D1/D2 are. Q1, Q2 and Q4 are genuine owner calls (Q2 defeats a recorded owner
  decision). Every card otherwise states the decision, the options, a recommendation and its consequence; an owner can
  answer each without the spec.

## 2. The mandate's questions, answered

1. **Design soundness / would the backlog slice have prevented 12-03?** The brief calls the backlog split the
   recommended first slice; the spec no longer does (:33, :661 — the gate is S1). The backlog split ALONE would not
   have prevented 12-03: no starvation change (seven runs still start), and 21 of 29 modelled conflicting pairs remain
   (the logs and pins). It would have removed the backlog as a conflict source and made duplicate row numbers loud.
   The gate is aimed at the right waste but, as written, misses the re-merge pushes (C3-B1) and over-claims on merge
   voids (C3-H1).
2. **Tickets as a protocol.** Deadlock: none (all-or-nothing grant, no waiting). Lease expiring while the holder writes:
   removed (no clock re-grant). Two acquirers: one `flock`, raced self-test. Stale after crash: script holders by pid +
   start time; agent holders only by revoke (stated cost). Unforeseen file mid-task: ordinary files are no longer
   ticketed, so the round trip arises only on ledgers and the main tree — and on ledgers it is frequent (C3-H2, ~1 in 7
   build/fold agents, ESTIMATE).
3. **Page readability.** Good; C3-L1, C3-L2 only. The page repeats C3-B1 (:328) and C3-H1 (:477).
4. **Scope / ADRs.** No settled ADR is changed (ADR-0001/0007 are product-side and correctly kept apart; `docs/adr/`
   has none on CI concurrency). Q2 A overrides a recorded owner decision (memory `backlog-md-stays-markdown`), stated
   honestly on the card. The `dev-process.md` "draft PR at slice start" rewording is a spine change; it belongs in the
   S1 plan as the spec says. Nothing needs to move to a separate row.

## 3. rc table

| Command | rc | Output |
|---|---|---|
| `git rev-parse HEAD` | 0 | `68c2591d…` |
| `git grep -n 'backlog\.md:[0-9]' a26af4c6 -- docs scripts \| wc -l` | 0 | 222 |
| `git grep -nE 'read_text\|"show"' a26af4c6 -- 'scripts/*.py' \| grep -i backlog` (per-file counts) | 0 | 35 lines, 11 files |
| `git show <79072072\|21529563>:<spec> \| grep` (origin of :340, :455, :674-678) | 0 | all three present before round 2's fold: not fix-induced |
| `grep` over scratchpad `prompt-*.txt` (120) and `landing-*.md` (29) for the three ledgers | 0 | figures in C3-H2 |

## 4. NOT RUN

- Appendix A's replay was not re-run (the round-2 fold re-ran it; no §2 number is challenged here).
- No GitHub call: GitHub's behaviour on a push that resolves a conflict (C3-B1) is taken from the spec's own premise
  (:19) and backlog #545, not observed this round.
- `batch-ci.py`'s land sequence was read at its `_refresh` site only, not run.

VERDICT: NOT CONVERGED
