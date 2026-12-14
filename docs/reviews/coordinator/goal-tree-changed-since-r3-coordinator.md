# Round 3 — `goal-tree-changed-since` (backlog #392) — coordinator

```yaml
round: 3
fixes_nontrivial: false
subject: goal-tree-changed-since
halves:
  claude: ran
  codex: gap
findings:
  - {id: R3-CL-L1, severity: Low, aim: deliverable, fix_induced: true, component: since-route, disposition: declined}
```

REVIEW GAP: codex — alternation (Codex ran round 2).

Claude: CONVERGED, with 1 Low, at head 3ec91f586. Both self-tests pass (goal-tree 825/825, explainer-serve 563/563).

**The round-3 bet held.** It predicted no BLOCKER and no High from the round-2 fold, and there were none.

**What the half tried to refute, and the result:**
- **Cross-site isolation held.** The real handler ran on a random port, with a stub child that counts calls. Each of
  these got a 403 and started no child:
  - a missing, blank or whitespace-only header;
  - an empty header sent before a good one;
  - a foreign or `null` `Origin`;
  - a page on another port;
  - a rebound `Host`;
  - `Sec-Fetch-Site: cross-site`.

  OPTIONS gets 501, and no `Access-Control-*` header is ever sent.
- **The validators agree.** Over 4,508 generated answers, the server and the page agreed on every one.
- **The mutations die.** All six new or re-bound mutants were killed by hand on a `git archive` copy, each by the
  case it names. The local harness refuses the whole file (784 runs, over its 600 s limit), and
  `--allow-long-local` was not used.

**Declined:**
- **R3-CL-L1**: a same-origin request that lacks only the header is refused with the reason "refused: cross-site". A
  page built before the fold and served by the new server would show that wrong reason. The refusal itself is
  correct, and the answer is NOT read; only the wording misleads. Declined: it is a wording-only Low after three rounds.
  Fixing it would leave a tree no round has seen, for no gain in correctness. The page is rebuilt by hooks on the next
  change, so the stale-page window is short.

Round 3 made no code change, so the tree it reviewed is the tree that merges.

**Thrashing answered — a false positive, not thrashing.** After this round, `check-review-decision.py` returned
ARCHITECTURE_REVIEW, because `since-route` carried fix-induced findings in r2 and r3. The narrow review
`architecture-review-2026-12-14-since-route.md` found two unrelated chains that only share the label:
- R2-CX-M2 came from the r1 fold's answer validator.
- R3-CL-L1 came from the r2 fold's request admission.

Neither finding re-opened an earlier fix, no line was written twice, and severity fell every round (High, Medium,
Low). No code change was made in this PR. The two classes are filed: backlog #962 (one hostile-answer corpus for both
validators) and backlog #963 (one ordered refusal table, including this round's declined Low).
