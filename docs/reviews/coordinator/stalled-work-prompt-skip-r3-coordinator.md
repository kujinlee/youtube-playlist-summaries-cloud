# Round 3 — `stalled-work-prompt-skip` — coordinator — the redesign holds; the rc-2 contract and the refusal wording are folded

Subject: backlog #614 first half, PR #678, branch `stalled-work-prompt-skip`. Reviewed head 25630090 (the r2 redesign).

- Claude: `docs/reviews/claude/stalled-work-prompt-skip-r3-claude.md`. 1 Medium, 3 Low. NOT CONVERGED.
- Codex: `REVIEW GAP: codex — alternation` (round 3 is one half, `docs/review-method.md` → *Round topology*).

**Route: fold.** No High, and nothing in the refusal's shape or its import: all six #614 mutations were killed by
their named case, and the identity case held. Every finding is about what surrounds the refusal (the documented
exit-code contract, the second caller's wording, the suggested name). Round 3 is the last full round (round cap,
`docs/review-method.md` §0 Q4c), so the fold is kept minimal.

```yaml
round: 3
fixes_nontrivial: false
subject: stalled-work-prompt-skip
halves:
  claude: ran
  codex: gap
findings:
  - {id: M1, severity: Medium, aim: deliverable, fix_induced: true, component: rc-contract-docs, disposition: fixed}
  - {id: L1, severity: Low, aim: deliverable, fix_induced: true, component: prompt-name-refusal-wording, disposition: fixed}
  - {id: L2, severity: Low, aim: deliverable, fix_induced: true, component: record-time-refusal, disposition: filed}
  - {id: L3, severity: Low, aim: deliverable, fix_induced: true, component: prompt-name-refusal-wording, disposition: fixed}
```

`fix_induced: true` on all four: each is in code or prose the r2 redesign added. The component differs from r2's
(`brief-classifier`, now deleted), so this is not THRASHING.

## Findings

| # | Finding | Disposition | What changed |
|---|---|---|---|
| M1 | rc 2 is documented as "fall back", and the new refusal returns rc 2: a coordinator would drop the Codex half over a filename | **FIXED** | `docs/plugins.md` rc line: the do-not-fall-back carve-out beside `--verdict` names the half-named `--prompt-file` (rename `prompt-*.txt`, re-run). `docs/review-method.md`'s copy of the table points at that line rather than restating it (one source). `codex-review.py`'s message now ends "Nothing was dispatched. Rename it and re-run; do not fall back." The CLI case asserts `CANNOT RUN` and `do not fall back` in the message, alongside rc 2 and the rule |
| L1 | record-review-verdict refused with rc 1 but said "CANNOT RUN", and stripped codex-review's tail with a `.replace` on its literal text | **FIXED** | `prompt_name_refusal` returns the REASON only. codex-review adds `CANNOT RUN — … Rename it and re-run; do not fall back.`; record-review-verdict adds `REFUSED — …` and its own `refuse()` tail. The `.replace` is gone. Its case now asserts `REFUSED —` present, `CANNOT RUN` and `Nothing was dispatched` absent |
| L2 | The record-time refusal does not stop the `--scratch` report (the brief is already in scratch); it is a nudge, not coverage | **FILED** | a note on backlog row 614 (⚠ the record-time refusal is a NUDGE, not coverage) |
| L3 | `prompt-x-r1-codex.md` is told to rename to `prompt-prompt-x-r1-codex.txt` | **FIXED** (trivial) | the suggestion keeps an existing `prompt-` prefix. New case `#614 r3 L3` (codex-review self-test 237 → 238) |

## Mutation anchors

No anchor text moved: the six #614 entries anchor on `if _prompt_refusal:`, `HALF_NAME_RE = _stalled.HALF_RE`, the
`Rule: {PROMPT_NAME_RULE} — e.g. ` line, `if not HALF_NAME_RE.match(base):`, `if prompt_problem:` and
`_cx.prompt_name_refusal(args.prompt)`, all unchanged. The case names their `expect` fields cite are unchanged.

## Decision log

The r2 `redesign` row is scored: bet "r3 finds no High" **HELD** (M1 is the top finding), `outcome: stopped`,
`rounds_at_termination: 3`.
