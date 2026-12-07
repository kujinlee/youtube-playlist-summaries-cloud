# Round 5 — `build-811-s1b-t11` — coordinator — CONVERGED, no findings

REVIEW GAP: claude — alternation; one reviewer per round in rounds 2+, the owner's 2026-10-28 answer to backlog #339.

```yaml
round: 5
fixes_nontrivial: false
subject: build-811-s1b-t11
halves:
  claude: "GAP: alternation, one reviewer per round in rounds 2+ (backlog #339)"
  codex: ran
findings: []
```

Subject `432098c1..4da3365b`: the commit that came after the round-4 reviewed head, which kills the wrapper
`ci-capacity-post.sh`'s three mutants inside T11 row 31 of `scripts/ci-capacity.py`'s self-test (the
coordinator's answer B; backlog #856 records why no manifest row can target a shell file). Half:
`docs/reviews/codex/build-811-s1b-t11-r5-codex.md`, CONVERGED with no findings. The self-test passes, 775/775.
Each mutant went red in its named leg against a mutated copy and stayed green against the real wrapper; the
anchor, the `hook` argument and the ambient leg's GIT_DIR were each checked for a vacuous pass.

PR #714 stays a draft: round 4's FAILS-IF 2 decision is still the owner's
(`docs/asks/2026-12-06-ci-post-hook-fast-path-bound.md`).
