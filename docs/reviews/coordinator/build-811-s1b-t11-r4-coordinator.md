# Round 4 — `build-811-s1b-t11` — coordinator — FAILS-IF 2 fired by its letter; the stop condition holds the PR

REVIEW GAP: codex — alternation; one reviewer per round in rounds 2+, the owner's 2026-10-28 answer to backlog #339.

```yaml
round: 4
fixes_nontrivial: false
subject: build-811-s1b-t11
halves:
  claude: ran
  codex: "GAP: alternation, one reviewer per round in rounds 2+ (backlog #339)"
findings:
  - {id: R4-L1, severity: LOW, aim: deliverable, fix_induced: false, component: post-hook, disposition: filed}
  - {id: R4-L2, severity: LOW, aim: instrument, fix_induced: true, component: tests, disposition: filed}
  - {id: R4-L3, severity: LOW, aim: instrument, fix_induced: true, component: tests, disposition: filed}
```

Subject `b95fb798..432098c1` (the build of the Phase 6 decision in
`docs/reviews/architecture-review-2026-12-06-ci-capacity-post-hook.md`). Half:
`docs/reviews/claude/build-811-s1b-t11-r4-claude.md`, verdict CONVERGED: no BLOCKER, HIGH or MEDIUM. Both
self-tests pass (772/772, 193/193). Eleven deliberate breaks in a scratch copy went red for the reason their case
names claim; the one that stayed green is R4-L2.

Round 4 is under the round cap (`docs/review-method.md` §0 Q4c): no BLOCKER, so nothing is folded.

- **R4-L1** (backlog #857): the wrapper's fast path starts `dirname` (line 13, older than the build). It reads the
  script's own location only; no `git`, `gh` or `python3` runs on the fast path.
- **R4-L2** (backlog #858): putting the post hook back on its own `common_dir` git call is killed by no case.
- **R4-L3** (backlog #859): row 19 counts launcher alarm sites only in the spelling `git_clean -C`.

**The review's FAILS-IF 2 reads "any `git`, `gh` or other child process started by `ci-capacity-post.sh` itself,
other than `python3`".** R4-L1 is such a child, so it fires by its letter, although the line predates the build
and derives nothing about the repository. A gate that fired is not mine to argue away, so the stop condition
applies: no further fold, the PR stays a draft, and the owner chooses — accept the stated bound (merge as built,
R4-L1 filed), or remove the fast path (candidate B, ~0.38 s per Bash call). The coordinator recommends accepting
the bound: the bet the condition protects ("no finding caused by this build's own change") held — the three
findings are LOW, and the two fix-induced ones are test gaps, not behaviour.
