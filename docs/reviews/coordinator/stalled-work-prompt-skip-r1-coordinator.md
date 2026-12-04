# Round 1 — `stalled-work-prompt-skip` — coordinator — a brief needs NO verdict line; only regular files are opened

Subject: backlog #614 first half (`scripts/check-stalled-work.py` skips a reviewer's PROMPT file in the scratchpad),
PR #678, branch `stalled-work-prompt-skip`. Reviewed head 71a24298.

- Codex: `docs/reviews/codex/stalled-work-prompt-skip-r1-codex.md`. 1 High, 1 Medium, 1 Low, one prose note. NOT CONVERGED.
- Claude: `docs/reviews/claude/stalled-work-prompt-skip-r1-claude.md`. 1 Medium, 3 Low (M1, L1–L3). NOT CONVERGED.

The halves agree on two defects (Codex M2 = Claude L1, the FIFO; Codex L3 = Claude L3, the BOM); each pair is one row
below, at the higher severity of the two.

```yaml
round: 1
fixes_nontrivial: true
subject: stalled-work-prompt-skip
halves:
  codex: ran
  claude: ran
findings:
  - {id: X1, severity: High, aim: deliverable, fix_induced: false, component: brief-classifier, disposition: fixed}
  - {id: X2+L1, severity: Medium, aim: deliverable, fix_induced: false, component: brief-classifier-open, disposition: fixed}
  - {id: X3+L3, severity: Low, aim: deliverable, fix_induced: false, component: brief-classifier, disposition: fixed}
  - {id: Xn, severity: Low, aim: deliverable, fix_induced: false, component: backlog-row-614, disposition: fixed}
  - {id: M1, severity: Medium, aim: instrument, fix_induced: false, component: brief-classifier-mutations, disposition: fixed}
  - {id: L2, severity: Low, aim: deliverable, fix_induced: false, component: brief-skip-visibility, disposition: filed}
```

## Findings

| # | Finding | Disposition | What changed | Evidence |
|---|---|---|---|---|
| Codex High (X1) | The opener alone decides: a real half that echoes its brief's first line is silently skipped | **FIXED** | `is_brief` (`scripts/check-stalled-work.py`): a file is a brief only if its first non-blank line matches `BRIEF_RE` **and no line is a verdict line** — after removing `*`, `_` and outer whitespace it matches `VERDICT_LINE_RE` (`^VERDICT:\s*(?:NOT\s*)?CONVERGED\b`). ⚠ **The brief's "strip backticks too" was refuted by the measurement it asked for:** two live prompts (`w2spec-r1-claude.md`, `w2spec-r3-claude.md`) wrap so a backticked verdict OPENS a line; stripping backticks would have reported both. A backtick is a quotation and is kept; no filed half (0 of 1,469) opens its verdict line with one. `NOT\s*` (not `\s+`) because `_` is removed: `NOT_CONVERGED` stays a verdict — the safe side | Cases: echoed opener + findings + verdict → reported; bold `**VERDICT: NOT CONVERGED**` → reported; mid-line backticked mention → skipped; a wrapped line OPENING with a backticked verdict → skipped. Red at HEAD: the echo and bold cases |
| Codex Medium (X2) + Claude L1 | A FIFO named like a half blocks `open` forever, outside the deadline | **FIXED** | `is_brief` opens only a regular file (`stat.S_ISREG(os.stat(path).st_mode)`); anything else is not a brief, so it stays reported | Case with a real `os.mkfifo` and no writer, run in a thread joined at 3 s (the blocked reader is released by a non-blocking writer so the thread ends): at HEAD `BLOCKED opening a FIFO`, now reported |
| Codex Low (X3) + Claude L3 | A UTF-8 BOM before the opener: the brief is reported | **FIXED** | decode `utf-8-sig` (errors `replace`) | Case: BOM + opener → skipped; red at HEAD |
| Codex note (Xn) | The row's "an unreadable file stays reported" is too broad: a dangling symlink is dropped by the pre-existing `stat` filter | **FIXED (prose)** | `docs/backlog.md` row 614: "an unreadable REGULAR file stays reported …, and a dangling symlink is dropped by the pre-existing `stat` filter before it is classified". The bound: the 256 KB read; a longer file is NOT a brief (its verdict could lie past the bound) | Case: opener + `BRIEF_READ_BYTES` of padding + a verdict line past the bound → reported; red at HEAD. Case: a `chmod 0` regular file whose text is a brief → reported (it refuses to run as a pass under root) |
| Claude M1 | `match` → `search` on the first line survives; the manifest comment claims "match-not-search" is witnessed | **FIXED** | Case: a real half whose first line is `# Adversarial review — round 6 — Claude half`, no verdict line → reported (green at HEAD — a witness, not a defect). New mutation `BRIEF_RE.match(first)` → `search(first)` names it; the old entry is renamed in `scripts/mutations/expected_mutations.py` as first-line-not-head (`search(head)`), which it is | Mutation run below |
| Claude L2 | A skip leaves no trace in the output | **FILED** — backlog #614, an open ⚠ note with a FAILS IF | none | — |

## Mechanical consequences

- **Self-test:** 262 → 271 (docstring updated). Nine new cases; five were red against HEAD (echo, bold, bound, BOM, FIFO),
  four are witnesses green at HEAD by design (mid-line mention, line-opening backtick, heading opener, unreadable file).
- **Manifest:** `scripts/mutations/check-stalled-work.json` 159 → 167. Two re-anchored: first-line-not-head (the line it
  edited was rewritten) and the unreadable file (now a `chmod 0` regular file; a directory is refused by `S_ISREG` first,
  so the directory case no longer reaches the `OSError` branch). Eight new: the verdict-line requirement, emphasis
  removed, a backtick NOT removed, the verdict at a line's start, the bound's safe side, `S_ISREG`, `utf-8-sig`, the
  opener at the first line's start. All-manifest anchor resolve: 7,221 anchors, 0 bad.
- **Mutation run** (`check-plan-code.py --mutate . --only scripts/check-stalled-work.py --allow-long-local`, run once
  in the background): 167 mutations, 166 killed and attributed, **1 survivor** — "the verdict is searched for anywhere
  in a line". That mutant was EQUIVALENT: `VERDICT_LINE_RE` is anchored with `^`, so `match` → `search` changes
  nothing. The entry now also drops the `^` (two edits). It was re-checked by hand, not by a second full sweep. In a
  copy of the tree, `--self-test` gave rc 1, 269/271, and the case it names went red ("a brief that MENTIONS the
  verdict mid-line …"), along with the line-opening-backtick case. ⚠ The full 167-mutation sweep was NOT re-run after
  that edit; CI's selected-manifest run covers it.
- **Real data** (the live scratchpad, read-only): 10 half-named files, all 10 prompts, all 10 classified brief; 0
  UNPROCESSED from them. The 2 `prompt-*.txt` files carry no verdict line. Filed halves: 1,469 under
  `docs/reviews/{codex,claude}/`; 0 open with a `BRIEF_RE` first line, so the "has a verdict line" check had 0 to test.
- **Sweep growth:** one `scripts/sweep-growth.jsonl` row, 92 s for 8 mutations at 11.45 s.
