# Round 4 — `explain-w2-t8` — coordinator — CONVERGED (Codex half; Claude sits out by alternation; the round cap)

Subject: explain-plugin wave 2, Task 8 "The data file and its one loader". Codex
(`docs/reviews/codex/explain-w2-t8-r4-codex.md`) reviewed head `470353dcb`: the round-3 fold, which fixed the five
round-3 LOWs. The fold narrowed the RecursionError catch to `json.loads` only, with a fixed-depth shape walk. It added
one quoting helper, `_shown`, held group members to the canonical row rule with no repeats, and refused non-UTF-8 strings
at every depth. It also had behaviour 1's reversed control reverse group members.

The review opens with the required `## Checked` section:
- the head and a clean tree;
- self-tests 304/304 and 244/244, and the wave-2 run at 7 MET, 6 NOT MET, 0 NOT RUN;
- an independent comparison of the loaded fields against the five literals, including order and members;
- probes for every malformed shape, invalid UTF-8 and repeated keys;
- every anchor resolving;
- sweep growth 310.8 s against 312 s versus explain-w2-t7;
- all 14 Task 8 mutations killed by their named cases, including the two round-1 mutations re-bound to the split loader.

No findings, CONVERGED. The decision-log bet written at round 3's fold held: no BLOCKER, and no finding caused by that
fold.

REVIEW GAP: claude — alternation (round 1 ran both halves; rounds 2+ alternate)

```yaml
round: 4
fixes_nontrivial: false
subject: explain-w2-t8
halves:
  codex: ran
  claude: gap
findings: []
```

## The loosening answers

The flagged lines are Task 7's Cut E lines (the generator's `parent_errors` with no anchors), inherited because this
branch is stacked on `explain-w2-t7` (PR #783). The round-2 coordinator doc of `explain-w2-t7` rules on them. Codex
confirms that `check-features.py` still refuses an unknown epic on its own. Task 8 adds no gate loosening.

VERDICT: CONVERGED
