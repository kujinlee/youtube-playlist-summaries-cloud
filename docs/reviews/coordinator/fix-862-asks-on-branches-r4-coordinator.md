# Round 4 — `fix-862-asks-on-branches` — coordinator — Codex CONVERGED on the Phase 6 build, no findings

REVIEW GAP: claude — alternation; one reviewer per round in rounds 2+, the owner's 2026-10-28 answer to backlog #339.

```yaml
round: 4
fixes_nontrivial: false
subject: fix-862-asks-on-branches
halves:
  claude: skipped
  codex: ran
findings: []
```

Subject `f390fe78..46833f06`: the build of `docs/reviews/architecture-review-2026-12-07-asks-reader.md` (the Phase 6
review convened by round 3's thrashing). Half: `docs/reviews/codex/fix-862-asks-on-branches-r4-codex.md`, reviewed head
`2a1c7c66` (= `46833f06` plus the decision-log round counter). The brief told the reviewer that reversing round 1's
R1-CX-5 (one deadline over the fetch too) is decided by that architecture review and is not a finding.

## What the half did, and how much it proves

- `python3 scripts/goal-tree.py --self-test`: 735/735. Mutation rows 701 = the pin.
- Six of the new mutations (both R3-1, both R3-2, the fetch timeout, the early clock), each on a full `git archive`
  copy of `46833f06` outside the repository: each went red on the case it names. A first attempt on scripts-only
  copies failed before reaching any case; the half discarded those results itself.
- **Bound:** the half built no repository scenarios of its own beyond the suite's. Its CONVERGED rests on the build's
  cases plus those six mutations. The builder applied all 14 new or moved mutations by hand, red then restored green,
  and each of the eight new or rewritten cases was red at `f390fe78`. That is the evidence the round stands on, and it
  is the builder's, re-checked in part by this half.

## Round 3's findings

R3-1, R3-2 and R3-4 are patched by `46833f06`; R3-3 is removed by its redesign (the fetch keeps its own 60 s). Their
dispositions in the round-3 coordinator doc are now `fixed`.
