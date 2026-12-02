Reviewed head: 71a242983ff5110f14f1665486ac782a308dea45

# stalled-work-prompt-skip — adversarial review, round 1 (Claude half)

PR #678, backlog #614 (the prompt half). Range `origin/master...HEAD`, one commit. All experiments ran in a
`git archive HEAD` copy; nothing in the worktree was edited except this file.

## Findings

### M1 (Medium) — the false-SKIP direction (match → search on the first line) has no witness; the expected-mutations comment says it does

`scripts/check-stalled-work.py:858` uses `BRIEF_RE.match(first)`. The property that keeps a REAL half from being
silently skipped is that the opener must sit at the START of the first non-blank line. That property is load-bearing:
over the filed corpus (`docs/reviews/*/*.md` plus top-level, 3,456 files at HEAD), **0** first lines `match`, but
**361** first lines contain the opener mid-line, e.g. `# Adversarial review — round 6 — Claude half — ...`
(`docs/reviews/claude/explainer-src-root-self-configures-r6-claude.md`), `# rm-backup hook — adversarial review,
round 4 (Claude half)`, `# Codex adversarial review — ...`. So `match` → `search` on the first line would silently
skip roughly one real half in ten.

I applied that mutation by hand (`return bool(BRIEF_RE.search(first))`) and ran `--self-test`: **262/262 pass —
it SURVIVES.** The manifest's "match-not-search" mutation is actually `search(head)` (anywhere in 4 KB), killed by
the line-3 case; it binds first-line-vs-anywhere, not anchored-vs-unanchored. No case puts the opener mid-line on
line 1: the identity case's real halves open `Reviewed head:` and `# w2spec r2 review` (`:1698`).

Also survives: widening the first arm to `Adversarial.*review\b` (same class — a `# Codex adversarial review` line
would not match it, but `Adversarial findings from the review` would), and dropping the `\b` after `review`.

`scripts/mutations/expected_mutations.py:2525` lists "match-not-search" among the eight — a claim the suite does
not back for the anchored-vs-unanchored reading. Fix: add a case whose real half's first line is a heading carrying
the opener mid-line (`# Adversarial review, round 2 — Claude half`) and expects it REPORTED, plus a mutation
`match(first)` → `search(first)` naming that case; or reword the comment to "first line, not anywhere in the head".

### L1 (Low) — a FIFO named like a half hangs the check forever, outside the one deadline

`is_brief` (`:853`) does a blocking `open(path, "rb")`. `half_mtimes` only `stat`s, so a FIFO named `x-r1-claude.md`
reaches `is_brief`. Measured: `scratch_halves` on a dir holding a FIFO `ff-r1-claude.md` did not return in 15 s
(killed). Before this change no scratch file was opened, so this is a new hang vector, and it is not under the
`Budget` deadline the docstring promises ("the whole measurement runs against one monotonic deadline", `:72`) —
under `--hook` it blocks every prompt until the harness kills the hook. Contrived (nothing makes FIFOs in the
scratchpad today), hence Low. Fix: open only a regular file (`stat.S_ISREG` on the stat already taken, or
`os.open(..., O_RDONLY | O_NONBLOCK)`), and keep non-regular files reported.

### L2 (Low) — a skipped file leaves no trace in the output

A false SKIP (a real half whose first line opens like a brief) is invisible: no NOTE counts or names the files
skipped as briefs. Today's corpus says such a half is rare (0 of 3,456 by `match`), so the bound is real, but a
one-line `NOTE n scratch file(s) skipped as review prompts` would let a wrong skip be seen. Not a blocker.

### L3 (Low, safe direction) — a BOM-prefixed brief is still reported

`'﻿Adversarial review, round 1'` is reported (measured: `['bom-r1-codex.md']`), since `str.strip()` does not
remove U+FEFF. It is a false REPORT, the old behaviour, not a false skip. CRLF is handled (measured: skipped).

## Verified (REFUTE list)

1. Real halves silently skipped? Under `match`, 0 of 3,456 filed halves; all 10 half-shaped files in the live
   scratchpad that the change skips (`754-r4-codex`, `s6-r1/r2/r3-*`, `w2spec-r1..r4-*`) are prompts (1.5–3.4 KB,
   each ending in run/report instructions). The bound holds only while `match` stays anchored — see M1.
2. Directory named like a half → `IsADirectoryError` → reported (case at `:1710`). Dangling symlink → dropped at
   `stat` before `is_brief` (pre-existing). File > 4 KB with opener on line 1 → read 4096 bytes, matched. Invalid
   UTF-8 → `replace`, no crash. Unreadable (OSError) → `False` → reported, as claimed.
3. All 8 new mutations, applied by hand to an archive copy, each turn the case they name red (table below).
   Each case builds its own world (`rounds={}`, `merged=set()`, fresh tempdir).
4. Docstring count 262 = `--self-test` 262/262. Backlog row: "ten scratch files ... `s6`, `754`, `w2spec`" matches
   the live scratchpad (10); "8 mutations, each killed by the case it names" verified; "Worktree `docs/reviews/`
   halves are not filtered" true (`:993` does not call `is_brief`). Sweep growth 91.6 s ≤ 92 s allowance.

## rc table

| Command | rc | Result |
|---|---|---|
| `python3 scripts/check-stalled-work.py --self-test` (archive copy) | 0 | 262/262 |
| 8 manifest mutations, hand-applied, `--self-test` each | 1 ×8 | each named case FAILED |
| probe X1 `match(first)` → `search(first)` | 0 | SURVIVED (M1) |
| probe X2 drop `\b` after `review` | 0 | SURVIVED |
| probe X3 `BRIEF_READ_BYTES` 4096 → 8 | 1 | killed |
| probe X4 `Adversarial (?:code )?review` → `Adversarial.*review` | 0 | SURVIVED |
| FIFO probe on `scratch_halves` | — | hung > 15 s (L1) |
| `python3 scripts/check-sweep-growth.py --base origin/master` | 0 | 91.6 s covered by 92 s |

## NOT RUN

- `python3 scripts/check-plan-code.py --mutate . --only scripts/check-stalled-work.py --allow-long-local` (the
  harness, ~6 min, over the per-call bound). The 8 new mutations were instead applied by an equivalent hand runner
  (exact-anchor replace, count==1 asserted, `--self-test`, named case looked up); the other 151 were not run.
- The full repo suite, `check-docs.py`, `check-plan-code.py --self-test`, and the `--hook` path end to end
  against a real repo (the archive copy has no `.git`).

VERDICT: NOT CONVERGED
