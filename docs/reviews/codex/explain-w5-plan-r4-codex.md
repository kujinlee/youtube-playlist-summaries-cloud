<!-- codex-review: model=gpt-6.1-terra effort=high -->

### CX4-1 — MAJOR — Task 3, newest pull request commit

**Claim:** The new `%ct` field lets `thread_prs` retain the newest commit for each pull request number across a pair’s documents.

**True instead:** `%ct` has one-second resolution. The correction at [plan line 367](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/superpowers/plans/2027-01-01-explain-plugin-wave-5.md:367) makes *fixture* commits at least one second apart, but real commits can have the same timestamp. In a scratch Git repository I committed a spec and plan as `old (#7)`, then changed the plan as `new (#7)`, with both commits assigned the same committer second. Comparing the records by `%ct`, with the spec read first, produced:

```text
per-document records: [['1767225600', 'old (#7)'], ['1767225600', 'new (#7)'], ['1767225600', 'old (#7)']]
max by %ct, spec first: ['1767225600', 'old (#7)']
git newest: new (#7)
```

The named W7 case uses the separated fixture times, so it does not expose this input. Section 9 requires the newest commit for each number.

**Correction attribution:** The `%ct` approach predates the newest correction. The correction at line 367 masks this case in the fixtures; it does not cause the underlying ambiguity.

**Smallest fix:** Define and implement an ordering that resolves commits sharing a timestamp using Git history, and add a case with equal committer seconds and the newer commit on only the second-read document.

## Held

- **A.** The helper-level topic-link and status trials below support parts of the repairs; they do not establish that all nine repairs hold.
- **B.** In a scratch helper trial, `subject_pages` called before `only_pages` found `a.html` with no note. With the page absent, `key_link` returned `None`; with it present in the page root, it returned `/a.html`.
- **C.** A scratch extraction of `status_line` using the existing `STATUS_LINE` search, with `parse_status` consuming it, passed `page_markup.py`’s suite, **340/340**, and `check-goal-status.py`’s suite, **35/35**.
- **D.** No conclusion beyond the plan’s recorded M29 trial.
- **E.** No conclusion from a built pair of used worlds.
- **F.** No conclusion from executed wrong builds against the proposed targets.
- **G.** In the scratch archive, `check-plan-task-order.py` reported **7 tasks produce, 7 consume — no forward references**. This checks declared names, not every sentence an implementer must interpret.
- **H.** The rows sum to **104 entries, 1919 seconds, and 996 minutes**. A scratch fit with 104 synthetic entries reported **4054/4080** and **8047/8280** seconds. Both fit; the plan expressly says shard placement changes the result.
- **I.** The helper trial supports the link behavior in M26, and the status suites support part of M28.
- **J.** No additional conflicting values were established by the trials.

## Not checked

- **A.** The round 3 repairs were not all implemented and run together. CX4-1 identifies a remaining consequence of the newest-commit approach.
- **B.** I did not build the complete Task 5 generator change or run its full suite, W8, and W11 against it.
- **C.** I did not run every status-line reader or verify every moved mutation anchor.
- **D.** I did not run the old-page comparison with a script or document added or removed after the baseline.
- **E.** I did not construct both worlds from the proposed example format or exercise every value in the goals column.
- **F.** I did not run the requested five weakest wrong builds against implemented targets; those targets do not yet exist.
- **G.** I did not build the tasks in order or establish every sentence requiring an implementation guess.
- **H.** I did not reproduce the plan’s exact 4059/8059 shard placement; the synthetic entries gave the different fit shown above.
- **I.** M20, M22’s exact task-by-task simulation, M23, M25, M27, M29 and M30 were not rerun. M28’s mutation anchors were not checked.
- **J.** The plan was not exhaustively tested for every duplicated fact or choice affecting the spec.

The scratch directory was deleted. No repository file was changed.

## Loosening answers
LOOSENING-CHECK 9b94b56218ba: not a loosening
LOOSENING-CHECK dca0a54f2ef5: not a loosening
LOOSENING-CHECK 4cfcb83265e5: not a loosening
LOOSENING-CHECK 803d567fca3c: not a loosening
LOOSENING-CHECK b36a1f0a1355: not a loosening
LOOSENING-CHECK e5ecf4e76db5: not a loosening
LOOSENING-CHECK eede1648282d: not a loosening
LOOSENING-CHECK 398b0b471546: not a loosening
LOOSENING-CHECK 42bf7238ec44: not a loosening
LOOSENING-CHECK ac8f2fd732db: not a loosening
LOOSENING-CHECK 38f18a1ca658: not a loosening
LOOSENING-CHECK a8c57e4037ec: not a loosening
LOOSENING-CHECK 5d0b8067a3b0: not a loosening
LOOSENING-CHECK e8ded4f0afe2: not a loosening
LOOSENING-CHECK aa174ebfd141: not a loosening
LOOSENING-CHECK f147366b062d: not a loosening
LOOSENING-CHECK 9fa50bc4c0f4: not a loosening
LOOSENING-CHECK 5a626b4f26a2: not a loosening
LOOSENING-CHECK d319fb1371c8: not a loosening
LOOSENING-CHECK 97e88d3aecb0: not a loosening
LOOSENING-CHECK 90dff0d38df7: not a loosening
LOOSENING-CHECK e4b4084cbf17: not a loosening
LOOSENING-CHECK ce250dbea0a4: not a loosening
LOOSENING-CHECK 76be1df6416f: not a loosening
LOOSENING-CHECK 2576240752c7: not a loosening
LOOSENING-CHECK 5af7fe68d334: not a loosening
LOOSENING-CHECK 4ed918f278c8: not a loosening
LOOSENING-CHECK 72971964cc68: not a loosening
LOOSENING-CHECK a526bae962be: not a loosening
LOOSENING-CHECK 130a81534a83: not a loosening
LOOSENING-CHECK 172e61c2d356: not a loosening
LOOSENING-CHECK d09c57408835: not a loosening
LOOSENING-CHECK 85ea836f693e: not a loosening
LOOSENING-CHECK 02e2b0e25f77: not a loosening
LOOSENING-CHECK b23c130806ca: not a loosening
LOOSENING-CHECK a948ddf68e3f: not a loosening
LOOSENING-CHECK 87a9bdbf8201: not a loosening
LOOSENING-CHECK e1de25cc33d8: not a loosening
LOOSENING-CHECK df718fc310c1: not a loosening
LOOSENING-CHECK 81c5ecd32323: not a loosening
VERDICT: NOT CONVERGED
