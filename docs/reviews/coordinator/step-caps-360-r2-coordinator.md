# Round 2 — `step-caps-360` — coordinator — the caps hold; their "the hung item stays named" claim was too strong, narrowed in prose

REVIEW GAP: claude — alternation (round 1 ran both halves; round 2 runs Codex only).

```yaml
round: 2
fixes_nontrivial: false
subject: step-caps-360
halves:
  codex: ran
  claude: gap
findings:
  - {id: XM1, severity: Medium, aim: deliverable, fix_induced: true, component: prose, disposition: fixed}
  - {id: XM2, severity: Medium, aim: deliverable, fix_induced: true, component: prose, disposition: fixed}
  - {id: XM3, severity: Medium, aim: deliverable, fix_induced: true, component: prose, disposition: fixed}
```

Codex reviewed fold `84367efe`. **Held:** every cap is above its measured max (35 completed `verify` jobs, 12-02..03), and
none is under twice it. The six guards that read `timeout-minutes` in ci.yml pass their self-tests. Rows #800 and #801
match the code.

- **XM1, XM2, XM3** (Medium, fix-induced: the round-1 fold wrote the claim). The basis comments and row 360 said the
  raised caps keep "the hung item named". That holds for ONE hang that starts early. Two hangs, or a late one, can
  still be cut off. `check-selftest-counts` prints its timeout names only in the end-of-run report, and
  `check-explain-wave1` can lose a second child's message. **Fixed in prose:** both comments and the row now state
  that bound, and that the step is named when the cap fires (which is what row 360 asks for). The script-side cure,
  printing each `cannot` verdict as it happens, is **filed as backlog #802**.

No cap value changed after round 2. The fold edits only comments and backlog prose, so no round 3 is owed. The live
falsifier (throwaway draft PR #688, `sleep 3600` in `npm ci`) is still owed before merge, and its result goes into row 360.
