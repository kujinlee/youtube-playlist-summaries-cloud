# Round 2 — `explain-w1-task1` — coordinator — NOT CONVERGED (Codex half); folded

Subject: plan Task 1 of `docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md` (backlog #762), the round-1 fold
of `scripts/check-explain-wave1.py`. The reviewed head is `4a8fa64f` on branch `explain-w1-s1-instruments` (draft
PR #664). The approved spec is `docs/superpowers/specs/2026-11-29-explain-plugin-wave-1-design.md`.

Round 2 alternates: it runs ONE half.
- Codex: `docs/reviews/codex/explain-w1-task1-r2-codex.md`. 0 BLOCKER, 1 MAJOR (C1 below). NOT CONVERGED. Its two
  LOOSENING-CHECK answers: `f9cfd601111a` not a loosening; `38216d77a072` the same 372-edge pin round 1 refuted as
  a loosening (C3 there) — the four added edges are intentional, so nothing new is raised.

REVIEW GAP: claude — alternation

```yaml
round: 2
fixes_nontrivial: true
subject: explain-w1-task1
halves:
  codex: ran
  claude: gap
findings:
  - {id: C1, severity: High, aim: instrument, fix_induced: false, component: server-suite-target, disposition: fixed}
```

**Counts.** 1 finding: **1 MAJOR (C1)**. 1 fixed, 0 refuted, 0 declined, 0 filed. It is not caused by the round-1
fold: the fold narrowed the original C1 hole (rc 0 with no output) and left this one open.

## Findings

| Id | Sev | Finding | Verified at | Disposition |
|---|---|---|---|---|
| C1 | MAJOR | The `N/N passed` tally does not prove every case ran. `SKIPPED: a case` then `1/1 self-test cases passed` read MET, and so did any suite that runs fewer cases than it has and tallies only those | `wave1_suite_rule` at `4a8fa64f` (`check-explain-wave1.py:313`) required only passed == total > 0 on the last line, and refused `NOT RUN:` / `[FAIL]` / `Traceback`. Nothing compared the total with how many cases the suite HAS | **Fixed.** The rule now (1) refuses any `NOT RUN` or `SKIP` text (`SUITE_REFUSED`), and (2) compares the tally's total with the count the script's own docstring declares, through `check-plan-code.count_drift` (borrowed, `_count_drift`), the declaration `check-selftest-counts.py` pins for every script in its `POPULATION`. `fetch_suite` reads that docstring from the tree's own copy of the script with `ast` (`_declared_doc`). A script that declares nothing is NOT MET |

## The expected count, and why the pin applies in a wave-1-only tree

The expected count is **not chosen here**: it is the `--self-test  # N cases` declaration in
`scripts/explainer-serve.py`'s docstring (343 at this head), which `check-selftest-counts.py` proves equals the suite's
real run in this repository (`explainer-serve.py` is in its `POPULATION`; a case asserts that membership from an
independent literal). The pin applies unchanged in a wave-1-only tree, by design: plan Task 9 says "**The server's
suite has NO real half**" — its two archive cases become one fixture case and the real-file reads move to
`regen-pages.py` — and spec §5 says the server's self-test "runs every case in a tree that holds only the wave-1 set
… No case is NOT RUN for an absent generator". So the wave-1 tree runs exactly the cases this repository runs, and its
total must equal the declaration. (rc 4 with named NOT RUN lines is Task 9's rule for `ask_answerer.py` and
`brief-compose.py` only, which this target does not measure.) Today the target is NOT MET for an earlier reason — the
suite tracebacks in a wave-1 tree — which is the red Task 9 turns green.

## Cases added (self-test 70 → 76)

| Case | Break on a copy that turned it red |
|---|---|
| a SKIP line is NOT MET, under a reduced tally `342/342` and under a tally equal to the declared `343/343` | `SKIP` dropped from `SUITE_REFUSED` → the second reads MET |
| a full-looking tally below the pinned count (`342/342` against 343) is NOT MET; the pinned `343/343` is MET | the pin comparison (`and drift is None`) dropped → the first reads MET |
| a nothing-ran suite (no output, `0/0`) against the pinned count is NOT MET | the `> 0` AND the pin comparison both dropped → `0/0` reads MET (either clause alone still refuses it: two independent clauses) |
| a script declaring no count is NOT MET | the pin comparison dropped → MET |
| `explainer-serve.py` is in `check-selftest-counts.py`'s `POPULATION` | (premise case: removing the name from `POPULATION` turns it red) |
| fetch + rule: a stand-in suite that prints `SKIPPED:` then `1/1` is NOT MET; the fetch reads the tree's declaration | the fetch's `"doc"` hard-coded `None` → `_count_drift` returns the CANNOT RUN text |

The stand-in server now declares `# 2 cases` and prints `2/2`; its `standin-skip` variant is Codex's reproduction.

## Mutations

`scripts/mutations/check-explain-wave1.json` 10 → 14, pinned in `expected_mutations.py`: the SKIP refusal, the pin
comparison, the `0/0` + pin pair, the fetch's declaration read. The round-1 entry "r1 Codex C1" is re-bound to the
rule's new return line.
