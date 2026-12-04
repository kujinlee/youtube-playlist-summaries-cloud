# Round 1 — `half-name-owner` — coordinator — the rc rule is stated once; the newline case can fail on both halves

Subject: backlog #793 + #794 (the review-half name shape gets ONE owner in `scripts/check-review-rounds.py`;
`codex-review.py`'s rc 2 stated by class), branch `half-name-owner`. Reviewed head b7220aeb.

- Codex: `docs/reviews/codex/half-name-owner-r1-codex.md`. 1 Medium, 1 Low. NOT CONVERGED.
- Claude: `docs/reviews/claude/half-name-owner-r1-claude.md`. 1 Medium, 3 Low (M1, L1–L3), three informational notes. NOT CONVERGED.

Both halves' Medium is one defect (the wrapper's docstring still says the fallback applies to rc 2); it is one row
below. Codex's Low is Claude's first informational note (the narrowed owner crashes `check-stalled-work`'s suite);
it is routed as a finding because Codex raised it as one.

```yaml
round: 1
fixes_nontrivial: true
subject: half-name-owner
halves:
  codex: ran
  claude: ran
findings:
  - {id: M1, severity: Medium, aim: deliverable, fix_induced: false, component: codex-review-rc-doc, disposition: fixed}
  - {id: L-a, severity: Low, aim: instrument, fix_induced: false, component: codex-review-newline-case, disposition: fixed}
  - {id: L-b, severity: Low, aim: deliverable, fix_induced: false, component: codex-review-rc-doc, disposition: fixed}
  - {id: L-c, severity: Low, aim: deliverable, fix_induced: false, component: codex-review-rc-doc, disposition: fixed}
  - {id: L-d, severity: Low, aim: instrument, fix_induced: false, component: stalled-work-suite, disposition: fixed}
```

## Findings

| # | Finding | Disposition | What changed | Evidence |
|---|---|---|---|---|
| Codex M1 + Claude M1 | `scripts/codex-review.py`'s `Exit codes:` docstring says rc 2 = "nothing was measured, nothing was written" and that the fallback rule "applies to 1 and 2" — contradicting `docs/plugins.md`'s rc line | **FIXED** | ONE statement of the rule: `docs/plugins.md`'s rc line stays the rule (`docs/review-method.md:1016` already points there). The docstring now lists what each code MEANS and says the action is stated once in the plugins.md rc line and not restated. "applies to 1 and 2" is gone; rc 2's meaning names the one post-run exit (an unwritable verdict) | `grep -n "applies to 1" scripts/codex-review.py` → nothing |
| Claude L1 (L-a) | The #793 newline case asserts `codex.m.txt` absent, but the old slicing produced `prompt-x-r1-codex..txt`, so that half could not fail | **FIXED** | Token → `codex..txt`; the comment at `prompt_name_refusal` and the case name (and its manifest `expect`) say `..txt`, with why (`"x-r1-codex.md\n"[:-3]` is `x-r1-codex.`) | Measured: `'x-r1-codex.md\n'[:-3]` + `.txt` → `prompt-x-r1-codex..txt`. With the manifest's slice-restored mutation applied in a copy, the case now gives `got [False, True] want [True, False]` — BOTH halves red (before: only the positive one) |
| Claude L2 (L-b) | "fix and re-run" is wrong for `emit`'s unwritable-verdict rc 2 after a paid run | **FIXED** | New PURE `unwritable_verdict_message(where, err, rc, dest=, out=)`, called by `emit`: after rc 0 it says the review is FILED at `dest`, after rc 3 that it is captured at `--out`, and in both "do NOT re-run Codex and do NOT fall back: keep the review, fix the path, record its verdict"; otherwise "NOT RUN: fix the path and re-run". `docs/plugins.md` rc 2 line: "…and re-run — unless it says a review EXISTS (an unwritable verdict after a paid run): keep it, do not re-run". Every `return 2` in `main` re-read: the `--verdict`, prompt-name, missing-id, id, `--out`-location refusals and the overwrite refusal are all pre-dispatch (re-run is right); `emit`'s is the only one that can follow a run, now covered | New case (three rcs in one case: 0, 3, 1); new mutation drops the rc-0 branch and is killed by it |
| Claude L3 (L-c) | `docs/plugins.md` glosses rc 1 as "(Codex unavailable)"; rc 1 also = ran but no acceptable capture | **FIXED** | rc line: "(Codex unavailable, or no acceptable review)"; the Fallback sentence: "its rc 1 (the gate did not run, or no acceptable review)". The docstring's rc 1 says the same | — |
| Codex L1 + Claude informational (L-d) | Narrowing the owner to `codex` crashes `check-stalled-work --self-test` with `JSONDecodeError` at the CAP end-to-end block before the ⭐ #614 identity case runs | **FIXED** | `MKB` parsed only when the hook printed a block (`… if MK[1] else []`, the pattern `MAB` already uses two blocks later), so an empty block is a reported FAIL, not a crash | Owner narrowed in a copy: suite now completes, rc 1, `241 passed, 13 FAILED`, and the ⭐ #614 identity case is among the FAILs (before: crash, identity case never ran) |

## Mechanical consequences

- **Self-test:** `codex-review.py` 239 → 240 (docstring updated); `check-stalled-work.py` 254 unchanged; `check-review-rounds.py` 92 unchanged.
- **Manifest:** `scripts/mutations/codex-review.json` 95 → 96 (pin and its reason in `expected_mutations.py`); the newline entry's `expect` renamed with the case.
- **Sweep growth:** one `scripts/sweep-growth.jsonl` row, 12 s for the one new mutation.
- **Not taken from the informational notes:** Claude's notes 2 and 3 (the identity case's equality half is structurally true; `SHAPES[0]` is an overlapping literal) are observations, not findings — the first is the intended binding, the second is in the owner's own file and #793's FAILS IF ("more than one script") holds.
