Reviewed head: 25630090b7147b438ea109b7678cf094de50568b
REVIEW GAP: codex — alternation (round 3 is one half, docs/review-method.md → *Round topology*)

# PR #678 r3 — Claude half (backlog #614 first half, the prompt-name redesign)

Range: `git diff origin/master...HEAD`. The round-3 delta is 25630090. `scripts/check-stalled-work.py` and
`scripts/mutations/check-stalled-work.json` are byte-identical to origin/master (`git diff --quiet` on each), so
the content classifier is gone. Experiments ran in a `git archive HEAD` copy under a fresh mktemp dir.

## Findings

### M1 (Medium): the documented rc contract says rc 2 means "fall back", and the new refusal returns rc 2

- `docs/plugins.md:127` reads `2 = CANNOT RUN → fall back (but --verdict is RETIRED and rc=2: fix the invocation, do not fall back)`.
  `docs/review-method.md:1016` has the same table with no exception at all.
- `scripts/codex-review.py:1459-1462` (main) returns 2 on a half-named `--prompt-file`, and the message ends
  "Treat this as NOT RUN." A coordinator following the documented contract therefore falls back to a Claude
  adversarial review and loses the Codex half over a filename. The fix is to rename the file and re-run.
- The `--verdict` precedent earned an explicit "fix the invocation, do not fall back" carve-out on that line. The
  new bullet at `docs/plugins.md:132` says the prompt "is refused" but does not say "rename and re-run; do not fall
  back", and the rc line itself is unchanged.
- Fix (docs only): extend the rc-2 exception at `docs/plugins.md:127` (and at `docs/review-method.md:1016`, or point
  it at plugins.md) to name the prompt-name refusal. Optionally have the message say "rename and re-run, do not
  fall back" in place of the bare NOT RUN.

### L1 (Low): record-review-verdict refuses with rc 1 (REFUSED) but the message opens with "CANNOT RUN"

- `scripts/record-review-verdict.py:226-228` reuses codex-review's sentence and strips its tail with
  `.replace("Nothing was dispatched. Treat this as NOT RUN.", "")`. Its own contract is
  `RC_WRITTEN, RC_REFUSED, RC_CANNOT_RUN = 0, 1, 2` (`:98`), so the text says CANNOT RUN while the exit code says
  REFUSED. rc 1 is the right code here, because every other input refusal in `main` is `refuse()` → 1, so the code
  fits the contract and only the wording is off.
- The `.replace` couples the two files through literal text. If codex-review rewords the tail, the stale
  "Nothing was dispatched" sentence appears after a review that was in fact dispatched, and nothing goes red. The
  fix is to have `prompt_name_refusal` return the reason alone and let each caller add its own prefix and tail.

### L2 (Low, design note): the record-time refusal costs a verdict and does not remove the noise

- By the time `record-review-verdict.py` runs, the half-named brief already exists in scratch, so `--scratch` is
  already reporting it. Refusing the record does not stop that report. It leaves the round with no verdict ("TREAT
  THIS ROUND AS HAVING NO VERDICT") until the coordinator re-runs, and that re-run can simply omit `--prompt`
  (optional, "recorded, not read"). This works as a nudge, not as a source fix. I accept it as written, because the
  recovery is one command and the message names the rule. I am recording it so nobody counts it as coverage.

### L3 (Low, cosmetic): the suggested name can double the prefix

- `prompt-x-r1-codex.md` is refused (correctly: the reporter's `HALF_RE` matches it), and the message suggests
  `prompt-prompt-x-r1-codex.txt`. This was measured in the archive copy.

## Refutation attempts that held

1. **A legitimate run blocked?** Only the BASENAME is read (`os.path.basename`). A directory named like a half
   (`d/x-r1-codex.md/prompt.txt`) is not refused: the run fell through to argparse's missing-`--out` error. The
   `--review-id` and `--out` values are never passed to the rule: the mutation that asks it of `review_id` is killed
   by the r-r-v case. A relative path (`x-r1-codex.md`, `./x-r1-codex.md`) is refused, the same as an absolute
   one. `X-R1-CODEX.md` is accepted, and the reporter is case-sensitive too (`HALF_RE` has no IGNORECASE), so the
   two agree. The refusal is over-broad in one direction: a half-named prompt OUTSIDE the scratchpad is refused even
   though `--scratch` would never see it. The cost is a rename, so I accept it.
2. **Fires before any side effect?** Yes. It sits after `--self-test` and `--verdict` and before the `--out`
   check, the id check and every testimony write. A full invocation with `--review-id x-r1-codex --out ...` exited 2
   and left no `x-r1*` file in `docs/reviews/verdicts/`. No testimony is written, which matches the `--verdict`
   precedent (both run before the id is processed).
3. **Import safety.** `check-stalled-work.py` has only stdlib imports at module level. `_goal_tree()` is lazy, and
   the file does not import codex-review, so there is no cycle. Both sandbox copies in codex-review's self-test now
   copy `check-stalled-work.py` (`:2472`, `:2897`). The importers of codex-review are record-review-verdict
   (`import_module` after putting `scripts/` on the path) and check-merge-ready `_load(...)` (`:2863`). Both run in
   the real `scripts/` dir and both suites pass. In the marketplace map (`docs/marketplace/components.json`), both
   files are excluded governance components, so no shipped package gains an edge.
4. **Existing callers broken?** grep across scripts, docs, `.agents`, `.claude` found no `--prompt`/`--prompt-file`
   that uses a half-shaped name. The documented invocations use `<path>`. The current scratchpad holds no
   half-named file.
5. **Cases fail for their named reason.** I applied each of the 6 new mutations by hand in the archive copy. All 6
   turned the case named in `expect` red (codex-review: 3, 4, 4 and 6 FAIL lines, each including the named case;
   record-review-verdict: 2 each). The identity case compares the refusal with `check-stalled-work.unfolded(n, {})`
   over a literal list: 3 names that match HALF_RE, 6 that do not (coordinator, `-codex-r1` order, `.txt`, `.md.bak`
   suffix, `prompt-…txt`, `notes.md`). The companion "3 refused, 6 accepted" case pins the list independently, so
   narrowing HALF_RE in the reporter itself (both sides move together) still goes red there.
6. **Withdrawal complete.** The classifier names (`is_brief`, `VERDICT_LINE_RE`, `BRIEF_OPEN`) are absent from
   scripts, docs and `.agents` outside `docs/reviews/`. (`scratch_halves` is master's own function.) The
   `check-stalled-work` manifest and its `expected_mutations` entry are unchanged from master. `sweep-growth.jsonl`
   carries one branch row (10 s ≈ 4×1.85 + 2×0.52). Backlog row 614 describes the classifier only as "TRIED AND
   WITHDRAWN" and keeps the real-halves second fix OPEN. The self-test counts in both docstrings (237, 101) equal
   the runs.

## rc table

| Command | rc | Result |
|---|---|---|
| `python3 scripts/codex-review.py --self-test` | 0 | 237/237 |
| `python3 scripts/record-review-verdict.py --self-test` | 0 | 101/101 |
| `python3 scripts/check-stalled-work.py --self-test` | 0 | 252/252 |
| `python3 scripts/check-review-rounds.py` | 0 | 1308 parsed, 0 silent gaps |
| `python3 scripts/check-decision-scheme.py` | 0 | warnings only (triggers 10/11/12, pre-existing units) |
| 6 new #614 mutations, applied by hand in an archive copy | 1 each | each killed by its named case |
| CLI probes (dir-shaped, relative, upper-case, `prompt-*.md`, full invocation) | 2 / argparse 2 | as described above |

## NOT RUN

- `scripts/check-plan-code.py --mutate` (the harness itself): I applied the mutations by hand instead.
- `scripts/check-selftest-counts.py`: it exited 1 (it was run in the background because of the 270 s bound), and
  this PR did not cause it. It refuses `check-plan-code.py` and `check-shipping-sets.py`, whose own suites are red
  in this worktree. Neither file is in the diff. `check-shipping-sets --self-test` is 170/213, and every failure is
  `markdown-it ... is absent (run npm ci)`: this worktree has no `node_modules`. Treat the count check as NOT RUN
  for this PR. `scripts/check-docs.py` exited 0 ("Documentation integrity OK").
- `scripts/check-sweep-growth.py`, integration and e2e suites.

VERDICT: NOT CONVERGED
