# Round 4 — `build-811-t3` — coordinator

REVIEW GAP: claude — alternation

```yaml
round: 4
fixes_nontrivial: true
subject: build-811-t3
halves:
  claude: gap
  codex: ran
findings:
  - {id: R4-CX-B1, severity: BLOCKER, aim: deliverable, fix_induced: false, component: push-resolution, disposition: fix}
```

**Subject:** `git diff a67db317 6ef67b3f` (the round-3 fold), reviewed at 6ef67b3f.

**Round cap (review-method §0 Q4c):** this is round 4, so only a BLOCKER is fixed. R4-CX-B1 meets the BLOCKER test
(a run is replaced that should count), so it is fixed. The review reported no other finding. Codex also broke three
of the fold's new lines by hand and applied the 15 new mutations one at a time; each went red.

- **R4-CX-B1 — fix.** `_repo_key` calls `url.strip()`, so an absolute local push URL `/tmp/home.git ` (trailing space)
  keys equal to `/tmp/home.git`. `classify` replaced run 101, while a real `git push` updated the separate repository
  at the space-suffixed path. Not fix-induced: the strip predates the round-3 fold. **Fix:** drop only the one
  record-terminating newline `git remote get-url` prints, keep every other character, refuse more than one record,
  and add a case with two real bare repositories whose paths differ only by trailing whitespace.

**Thrashing check (dev-process Phase 6):** r4's only finding is not fix-induced, so r3→r4 is not two consecutive
fix-induced rounds in one component. Phase 6 does not arm.

**After the fold:** no round 5 is opened under the cap unless the fold itself is BLOCKER-sized; the fold is checked by
its own gates and the PR's CI, and its diff is read by the coordinator.
