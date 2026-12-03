Reviewed head: b7220aeb6eaa78b90cb81152c327c1ca6b93d7ac

# half-name-owner — adversarial review, round 1 (Claude half)

Backlog #793 + #794. Range `origin/master..HEAD` (30113ca4..b7220aeb, four commits). Every experiment ran in a
`git archive HEAD` copy under `mktemp -d`; nothing in the worktree was edited except this file and its verdict.

## Findings

### M1 (Medium) — `codex-review.py`'s own docstring still says the fallback rule applies to rc 2

`scripts/codex-review.py:73-76` (the `Exit codes:` block in the module docstring, which `--help` readers and anyone
opening the file see first):

```
2 = CANNOT RUN / REFUSED — nothing was measured, nothing was written
3 = ... ⛔ DO NOT FALL BACK: `docs/plugins.md`'s
    fallback rule applies to 1 and 2, and applied here it would discard a Codex ...
```

After this branch `docs/plugins.md:120` says "its rc 2 and rc 3 are never a fallback" and `:127` says rc 2 → "⛔ NEVER
fall back". The docstring now contradicts the one place the rule is stated, and it is exactly the copy the brief's
question 5 asks about: it still tells a reader to fall back on rc 2. Its first clause is also false for the
rc-2 exit the builder found: `emit` (`:1571`) returns 2 when the verdict cannot be written, which happens after
`promote` (`:1645`) may already have FILED a review (`:1682` `emit(0, …)`), so "nothing was written" is wrong there.
Backlog #794's FAILS IF names only the rc line, so the row's own gate does not see this; the brief's wider question
does. Fix: make the docstring point (`2 = REFUSED / CANNOT RUN — never a fallback, see docs/plugins.md's rc line`) and
change "applies to 1 and 2" to "applies to 1 only".

### L1 (Low) — the newline case's negative token is one the defect cannot produce

`scripts/codex-review.py:137` (comment) and `:2451-2453` (case name and token) say the old slicing gave
`prompt-x-r1-codex.m.txt`. It gave `prompt-x-r1-codex..txt`: `"x-r1-codex.md\n"[:-3]` is `"x-r1-codex."`, then the
message appends `.txt`. Measured, not inferred: with the b7220aeb-era codex-review mutation applied (slice restored),
the sibling case printed `('prompt-a-b-r3-codex..txt', None)`. Backlog row 793 states it correctly (`..txt`).
Consequence: the `"codex.m.txt" absent` half of the case can never go red — the mutation is killed only by the
positive half (`"e.g. prompt-x-r1-codex.txt."` present). The kill is real; the second assertion is decoration and the
comment misdescribes the defect it records. Fix: token `"codex..txt"` and the comment's example.

### L2 (Low) — the rc-2 line's "fix and re-run" is the wrong advice for the one post-run rc-2 exit

`docs/plugins.md:127`: rc 2 → "fix what the message names and re-run". For `emit`'s unwritable-verdict exit on the
success path, the review is already promoted to `docs/reviews/codex/<id>.md`; a re-run is refused by the overwrite
check at `:1600-1611` (rc 2 again, `refused=True`), and `--allow-overwrite` would pay for a second Codex run to
replace a review that exists. The builder deliberately kept "nothing was dispatched" out of the line (correct);
the remedy clause still assumes nothing was produced. Suggest: "…fix and re-run; if the message says a review was
filed, keep it and write the verdict, do not re-run". Pre-existing behaviour, newly stated as a rule, hence Low.

### L3 (Low) — rc 1 is now glossed "(Codex unavailable)", which is narrower than what rc 1 is

`docs/plugins.md:120,127`. The wrapper's own text (`codex-review.py:72`) is "no candidate produced one (the gate did
NOT run)", which includes a candidate that ran and produced a rejected capture (backlog #68 (b): the prompt told it to
write a file). The fallback is still right for that case, so nothing breaks; but "unavailable" invites a reader to
retry-until-available instead of reading the capture. Suggest "(the gate did not run — Codex unavailable, or no
acceptable review)".

### Informational (not findings)

- **Narrowing the owner crashes `check-stalled-work --self-test` before the ⭐ #614 identity case runs**
  (`JSONDecodeError` at `scripts/check-stalled-work.py:2126`, 8 earlier `[FAIL]`s, rc 1). Red either way, and the
  named witness for narrowing is `check-review-rounds`' own new case, so the manifest is right to bind that file.
  Pre-existing fragility of the hook block under a broken HALF_RE; same root as the builder's b7220aeb note.
- **The identity case's equality half is now structurally true** (both sides read one object); what goes red on a
  shape change is its literal expected column `[True]*3 + [False]*6`. Measured: widening the owner to `.(?:md|txt)`
  turns it red (`s6-r1-codex.txt`). That is the intended binding; just note the left-hand comparison now binds
  only `unfolded`'s and `prompt_name_refusal`'s non-shape logic (basename, coordinator map).
- `check-review-rounds.py:74` `SHAPES[0]` is an overlapping literal (`codex|claude|coordinator`, group `round`) in
  the same file. #793's FAILS IF ("more than one script") holds; `grep` for the literal under `scripts/*.py`
  finds only `check-review-rounds.py:157`.

## Verified (REFUTE list)

1. **Pattern identity.** Old twin (`origin/master:scripts/codex-review.py`) and old `HALF_RE` vs new
   `HALF_NAME_RE`: character-identical, `re` flags 0 both sides. No input can differ.
2. **Shipping.** `check-shipping-sets.py --map docs/marketplace/components.json` → rc 0, `0 gaps`. The new edge is
   `check-stalled-work.py` (unshipped) → `check-review-rounds.py`; no shipped file imports `check-stalled-work`.
   Load cost: module has no import-time side effects (`__main__`-guarded); an import failure at load is caught by
   `.claude/hooks/stalled-work.sh:21-24`'s fixed CANNOT RUN block (fails loud, not silent).
3. **Identity case independence + red on drift.** `names614` is a literal tuple, not either side's set. Widen owner
   → check-review-rounds rc 1 (3 FAIL), codex-review rc 1, check-stalled-work rc 1 (identity case FAIL). Narrow owner
   → all three rc 1 (stalled-work via the crash above).
4. **Suggestion built from groups.** Probed `x-r1-codex.md\n`, `prompt-x-r1-codex.md`, `prompt--r1-codex.md`,
   `-r1-codex.md` (not matched: `.+` needs ≥1 char), `a-r0001-claude.md`, `x-r١-codex.md` (Unicode digit: `\d`
   matches on both sides, consistent), `é-r1-codex.md`, `x.md-r1-codex.md`, `x-r1-codex.md\n\n` (not matched). No
   crash; every suggestion ends `.txt`, so none can be half-shaped (and the widened-owner experiment shows the
   "none is refused" case goes red if the owner ever accepts `.txt`).
5. **Wording.** `docs/plugins.md` rc line and Fallback sentence, `docs/review-method.md:1016`: none says fall back on
   rc 2. review-method restates the verdict ("NEVER fall back: fix and re-run") beside its pointer — a short restate,
   acceptable. The remaining copy that does say it is M1. All nine `return 2` / `emit(2…)` sites in `main`
   (`:1463,1470,1483,1493,1507,1587,1609` + two `ap.error`) are this-side faults; only `:1587` can follow a Codex run.
6. **Mutations.** All three new/repointed manifests' anchors resolve exactly once at HEAD; each, hand-applied, goes
   red via its named case: check-stalled-work (b7220aeb, `.txt`-widened private copy) → the ⭐ #614 identity case
   FAILs; codex-review (slice restored) → the #793 newline case FAILs; check-review-rounds (narrowed) → the #793
   eleven-names case FAILs.

## rc table

| Command | rc | Result |
|---|---|---|
| `check-review-rounds.py --self-test` (worktree) | 0 | 92/92 |
| `codex-review.py --self-test` (worktree) | 0 | 239/239 |
| `check-stalled-work.py --self-test` (worktree) | 0 | 254/254 |
| `record-review-verdict.py --self-test` (worktree) | 0 | 101/101 |
| `check-shipping-sets.py --map docs/marketplace/components.json` | 0 | 0 gaps |
| owner widened to `.(?:md|txt)`: rounds / codex-review / stalled-work | 1 / 1 / 1 | red (identity case among stalled-work's) |
| owner narrowed to `codex`: rounds / codex-review / stalled-work | 1 / 1 / 1 | red (stalled-work crashes at :2126) |
| 3 manifest mutations hand-applied, `--self-test` each | 1 ×3 | each named case FAILED |

## NOT RUN

- `check-shipping-sets.py --self-test` and its mutation manifest (per the brief; only the pin changed — the 374 /
  e2f8524d pin itself is unverified by this half).
- The mutation harness (`check-plan-code.py --mutate`); mutations were applied by hand, not through the harness.
- `check-sweep-growth.py`, `check-docs.py`, integration/e2e suites.

VERDICT: NOT CONVERGED
