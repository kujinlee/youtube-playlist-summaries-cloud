# Round 1 — `sweep-ratchet-755` (backlog #755) — coordinator — both halves NOT CONVERGED; ten findings, all fixed in 31c27861

Subject: `814881d4` adds `scripts/check-sweep-growth.py`, a brake on mutation-sweep growth. A PR may not raise the
sweep's PREDICTED cost past the seconds it records in `scripts/sweep-growth.jsonl`. Before building, the prune half of
the owner's choice was measured on master fe274cf0: only 137 of 6,851 mutations (2.0%) share file + resolved line +
expected case, and sampled groups guard different clauses, so only the ratchet was built.

Both halves found the same hole: both sides were priced with the BRANCH's cost table, so a PR could cut a price and add
mutations for almost no recorded growth.

| id | half | severity | finding | disposition |
|---|---|---|---|---|
| X1 | codex | MAJOR | a re-price to zero plus 1,000 new mutations reports 1 s of growth | fixed: growth is priced PER TARGET with both tables, additions at the higher price, removals at the lower; a pure re-price still gives 0 |
| C1 | claude | MAJOR | same hole (add mutations + cut their price; a near-zero row for a new target) | fixed with X1 |
| C2 | claude | MINOR | renaming a 55 s target with no cost-row rename yields a -3,998 s credit | fixed: credits are also capped at the defaults price (deviation from the brief, which alone still left -4,500 s); a rename now reports +52 s |
| X2 | codex | MAJOR | `[null]` manifest or a non-UTF-8 blob crashes with exit 1, not CANNOT RUN | fixed: every unexpected input or exception is exit 2 CANNOT RUN; cases added |
| C6 | claude | NIT | same as X2 (fails closed, wrong exit) | fixed with X2 |
| X3 | codex | MINOR | base is `origin/master`, not the merge base | fixed: `git merge-base HEAD <base>`; cases for a branch behind master, and for no merge base (CANNOT RUN) |
| C3 | claude | MINOR | same as X3, with a false refusal and a false pass | fixed with X3 |
| C4 | claude | MINOR | `sweep-growth.jsonl` is not in `batch-ci.py` UNION_FILES | fixed, with its self-test case |
| X4 | codex | MINOR | the reorder mutation does not isolate order; no `<=` boundary mutation | fixed: reorder mutant checked to fail only its own case; manifest 19 → 40 mutations |
| C5 | claude | MINOR | missing mutations (boundary, ms→s, CANNOT RUN branches); no key-set or empty-subject case | fixed: those mutations and cases added; self-test 28 → 46 |
| C7 | claude | NIT | backlog row 755 mis-describes the seed figure | fixed: 798 s = 40 × 19 s + 38 s control/re-control |

The branch's own growth after the fold is 798 s (the hand price rose 13 → 19 s for a 46-case self-test), and its
ledger row records exactly that; with the old row the check refused the branch, rc 1, 525 s over.

Round 2 goes to the Codex half.

```yaml
round: 1
fixes_nontrivial: true
subject: sweep-ratchet-755
halves:
  codex: ran
  claude: ran
findings:
  - {id: X1, severity: MAJOR, aim: deliverable, fix_induced: false, component: sweep-growth, disposition: fixed}
  - {id: C1, severity: MAJOR, aim: deliverable, fix_induced: false, component: sweep-growth, disposition: fixed}
  - {id: C2, severity: MINOR, aim: deliverable, fix_induced: false, component: sweep-growth, disposition: fixed}
  - {id: X2, severity: MAJOR, aim: deliverable, fix_induced: false, component: sweep-growth, disposition: fixed}
  - {id: C6, severity: NIT, aim: deliverable, fix_induced: false, component: sweep-growth, disposition: fixed}
  - {id: X3, severity: MINOR, aim: deliverable, fix_induced: false, component: sweep-growth, disposition: fixed}
  - {id: C3, severity: MINOR, aim: deliverable, fix_induced: false, component: sweep-growth, disposition: fixed}
  - {id: C4, severity: MINOR, aim: deliverable, fix_induced: false, component: batch-ci, disposition: fixed}
  - {id: X4, severity: MINOR, aim: deliverable, fix_induced: false, component: sweep-growth-mutations, disposition: fixed}
  - {id: C5, severity: MINOR, aim: deliverable, fix_induced: false, component: sweep-growth-mutations, disposition: fixed}
  - {id: C7, severity: NIT, aim: deliverable, fix_induced: false, component: backlog, disposition: fixed}
```

Reviews: `docs/reviews/codex/sweep-ratchet-755-r1-codex.md`, `docs/reviews/claude/sweep-ratchet-755-r1-claude.md`.
