# Round 2 — `half-name-owner` — coordinator — the last restated copies of the rc rule now point

Subject: backlog #793 + #794, branch `half-name-owner`. Reviewed head 6a91cf8a (the round-1 fold).

- Codex: `docs/reviews/codex/half-name-owner-r2-codex.md`. 1 Medium. NOT CONVERGED.
- Claude: `REVIEW GAP: claude — alternation` (round 2 runs one half, `docs/review-method.md` → *Round topology*).

```yaml
round: 2
fixes_nontrivial: false
subject: half-name-owner
halves:
  codex: ran
  claude: gap
findings:
  - {id: M1, severity: Medium, aim: deliverable, fix_induced: true, component: codex-review-rc-doc, disposition: fixed}
```

## Findings

| # | Finding | Disposition | What changed |
|---|---|---|---|
| M1 | `docs/review-method.md`'s command example still said "fix and re-run" for every rc 2, which the round-1 fold's new exception (a review EXISTS after an unwritable verdict) made wrong; the Fallback paragraph in `docs/plugins.md` still restated which rc codes fall back | fixed | Both now only point at the rc line in `docs/plugins.md`, the one statement of the rule. `fix_induced: true`: the round-1 fold added the exception and did not sweep this copy |

The rest of the round confirmed the fold: every direct `return 2` in `main` is pre-dispatch; the new message fires only
on the post-run unwritable-verdict path and names an existing review only for an underlying rc 0 or 3; the newline case
fails on the old slicing on both halves; the empty-hook change records a failure rather than passing.
