# Round 2 — `stalled-work-prompt-skip` — coordinator — REDESIGN: the content classifier is withdrawn; a half-named prompt is refused at its source

Subject: backlog #614 first half, PR #678, branch `stalled-work-prompt-skip`. Reviewed head c2e20d02 (the r1 fold).

- Codex: `docs/reviews/codex/stalled-work-prompt-skip-r2-codex.md`. 1 High, 1 Medium, one prose note. NOT CONVERGED.
- Claude: `REVIEW GAP: claude — alternation` (round 2 is one half, `docs/review-method.md` → *Round topology*).

**Route: redesign.** Both r2 findings are in the component the r1 fold patched (the `is_brief` classifier), and both say
the same thing: a scratch file's CONTENT cannot separate a reviewer's prompt from a real half. A truncated or crashed
half (echoed opener, findings, no verdict yet) reads exactly like a prompt, and verdict lines are written in at least
81 forms the corpus shows. A false SKIP hides stalled work, which is the failure the scanner exists to prevent; a false
REPORT is only noise. So the scanner goes back to reporting every half-named file, and the noise is stopped where it
is made: the prompt's NAME.

```yaml
round: 2
fixes_nontrivial: true
subject: stalled-work-prompt-skip
halves:
  codex: ran
  claude: gap
findings:
  - {id: X1, severity: High, aim: deliverable, fix_induced: true, component: brief-classifier, disposition: fixed}
  - {id: X2, severity: Medium, aim: deliverable, fix_induced: true, component: brief-classifier, disposition: fixed}
  - {id: Xn, severity: Low, aim: instrument, fix_induced: true, component: brief-classifier-tests, disposition: fixed}
```

`disposition: fixed` is the mechanical answer for each: the code that carried the defect no longer exists. In words,
each is **MOOT by redesign**.

## Findings

| # | Finding | Disposition | What changed | Evidence |
|---|---|---|---|---|
| Codex High (X1) | A half truncated before its verdict line (echoed opener + findings) is still skipped | **MOOT by redesign** | `scripts/check-stalled-work.py` is byte-identical to origin/master: `BRIEF_RE`, `VERDICT_LINE_RE`, `EMPHASIS_RE`, `BRIEF_READ_BYTES`, `is_brief` and its use in `scratch_halves` are gone, with their 19 self-test cases and 16 mutation entries (manifest 167 → 151, `expected_mutations.py` back to 151, both `sweep-growth.jsonl` rows removed) | `git diff origin/master -- scripts/check-stalled-work.py scripts/mutations/check-stalled-work.json` is empty |
| Codex Medium (X2) | Verdict lines in other formats (`**Verdict:**`, headings, `VERDICT -`) leave an echoed-opener half invisible | **MOOT by redesign** | as X1: no verdict-line test remains | as X1 |
| Codex note (Xn) | The "cannot be read" case builds a directory, which now reaches the non-regular branch, not the open failure | **MOOT** | the case, the `S_ISREG` guard and the open are all removed. The guard is NOT kept: origin/master's scratch scan never opens a file — `half_mtimes` only `stat`s it, which does not block on a FIFO | Measured: origin/master's `scratch_halves` over a directory holding a FIFO `ff-r1-claude.md` with no writer returned at once, rc 0, `[('ff-r1-claude.md', …, 'scratch')]` — reported, not blocked |

## The redesign

- `scripts/codex-review.py`: `prompt_name_refusal(path)` — a `--prompt-file` whose BASENAME matches
  `check-stalled-work.HALF_RE` (IMPORTED as `HALF_NAME_RE`, not copied) is refused with exit 2, CANNOT RUN, before
  every other check, so no dispatch can follow it. The message names the rule (`name prompts prompt-*.txt`), the
  example rename and backlog #614.
- `scripts/record-review-verdict.py`: the same rule (imported from codex-review) on `--prompt`; refused through its own
  `refuse` (exit 1, nothing written).
- Cases: a half-named prompt refused with the rule; `prompt-x-r1-codex.txt` and no prompt accepted; ⭐ identity over an
  INDEPENDENT name list — refused exactly when `check-stalled-work.unfolded(name, {})` would report it, with a
  both-answers guard (3 refused, 6 accepted); the real CLI refuses with rc 2 (no `--out`/`--review-id`, so no
  dispatch is reachable even with the refusal removed); record-review-verdict end to end, refused and nothing written.
- The rule is documented once, in `docs/plugins.md`'s codex-review usage block. Backlog #614 rewritten; its second
  fix (real halves under an abbreviated subject, match by content) stays OPEN.
- ⚠ BOUND: a prompt handed to an Agent without either tool is not refused.

Decision log: the r1 `accrete` row is scored `continued` (bet lost: r2 found a High); a new `redesign` row bets that
r3 (Claude half) finds no High.
