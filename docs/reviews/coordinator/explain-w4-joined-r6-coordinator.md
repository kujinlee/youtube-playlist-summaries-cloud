# Explain wave 4, Tasks 3 to 12 joined: round 6 ruling (coordinator)

```yaml
round: 6
fixes_nontrivial: false
subject: explain-w4-joined
halves:
  claude: alternation
  codex: ran
findings: []
```

REVIEW GAP: claude — alternation

Codex on 8ca492c8e: no defect found. Its verdict line says NOT CONVERGED because it did not finish: it held part of claims A, B and C, and D, and answered 15 of the flagged lines. So this round is not a full reading, and what it left is answered here by other evidence.

**What was left, and what answers it.**

- **Claim A, that the join lost nothing.** The coordinator compared the merge bb39f3c74 with its base and both its parents, by a script: the names of the cases of check-explain-waves.py, goal-tree.py and session-state.py, and the names of the mutations of their three manifests. No case and no mutation that either side holds is gone without that side's own deletion; none is there twice. The only new case is the one the repair commit bc58679ae adds. The suites ran whole on this head or the one before: check-explain-waves 500/500, session-state 221/221.
- **Claim B, isolation.** check-fixture-git-isolation.py passes on the repaired tree: 132 suites run isolated, none exempt.
- **Claim C, the conventions page.** Task 12's round 3 ran every row of the page on its own; the page has not changed since.
- **Claim E, the flagged lines.** Round 5 answered every one of them, line by line, "not a loosening". The two commits since then change no refusal and no exit.

No finding, so no fix and no further round. CI's sweep runs every mutation, which no reader here did.

**The bet of round 5's bet row is won as far as it was read:** no Blocker, and nothing for the backlog.
