Reviewed head: 8adf82cb3e46701c327e6374384b533aea604d75

# fail-shape-655-775 — adversarial review, round 1 (Claude half)

Backlog #775 + #655. Range: the two commits `260aaee2`, `8adf82cb` on merge base `ac66cfa1` (origin/master has
since moved to `f5bee064`; the other files `git diff origin/master..HEAD` lists are master's, not this branch's).
Every experiment ran on copies of `scripts/*.py` under `mktemp -d`; nothing in the worktree was edited except this
file and its verdict.

## Findings

### M1 (Medium) — the case that guards the `": got "` rewrite is itself unattributable when it goes red

`scripts/peer-sites.py:814-815` (the colon case) reports through `case`'s value branch,
`print(f"  [FAIL] {name}: got {got!r} want {want!r}")` (`:604`), which does NOT break up a `": got "` inside
`got!r`. The one way this case goes red is the rewrite being dropped, and then `got` itself carries `": got "`.
Measured on a copy with `.replace(": got ", ":got ")` removed from `_raise_line`: 74/75, rc 1, and the line

```
  [FAIL] …even when the name has a colon and the message carries ': got ': got "a: b: got ValueError: 'x" want 'a: b'
```

which the real `check-plan-code.parse_fail_names` reads as `…carries ': got ': got "a: b` — not the case's name.
So the clause this branch adds to stop runtime text moving the last split is guarded by a case whose own red line
has exactly that defect (backlog #775's disease, one branch over). Consequences: no manifest entry for "drop the
rewrite" could ever be attributed, and none exists — the rewrite is outside the ratchet (only the `except ValueError`
entry was added). Fix: route `case`'s value branch through the same sanitiser (or compare a boolean, e.g.
`_parsed(...) == "a: b"` against `True`, so `got` can never carry runtime text), then add the "drop the replace"
mutation naming this case.

### L1 (Low) — the 200-character cut is claimed and unpinned

`scripts/peer-sites.py:582,584` (docstring "the message is cut to 200 characters"; `str(exc)[:200]`). Measured: with
`[:200]` removed, 75/75 pass. Nothing observes the cut. Either add a case (a 500-character message yields a line under
some bound) or drop the claim. (Order is fine: a `": got "` straddling the cut can only lose characters, and a
replacement cannot create a new `": got "`, since the character before `got ` becomes `:`.)

### L2 (Low) — a live case name now contains `": got "`, which `parse_fail_names`' docstring says is zero

`scripts/peer-sites.py:814` — `"…even when the name has a colon and the message carries ': got '"` contains
`": got "` (the quote follows the space). `scripts/check-plan-code.py:3154-3156` says such a name "IS TRUNCATED, and
its manifest entry becomes unattributable … Zero of the live case names contain it today." Two things follow:
the docstring's count is now false; and its "truncated" is stronger than measured — a name with `": got "` survives
the LAST-split whenever the tail is clean (all 13 adversarial messages below kept `n: got m` intact), and breaks only
when the tail has one (M1). Simplest fix: reword the case name (e.g. "…carries a got-separator") so no live name
needs the caveat.

### L3 (Low) — the dev-process sentence is slightly wider than the marker rule

`docs/dev-process.md` (`check-plan-code.py` row): "flags no GREEN full sweep in 36 h (a red one does not reset it)".
The marker is published only for `schedule` + `refs/heads/master` + `run_attempt == 1` (`.github/workflows/ci.yml:1743,1748`),
and `green_sweep_status` (`scripts/session-state.py:1013-1057`) ignores a non-master marker. So a GREEN full sweep on a
`batch/**` push, or a green re-run attempt, does not reset it either. Measured: a 40 h master marker plus a 1 h
`batch/x` marker → `stale`. The backlog row's own Fix wording, "no green scheduled master sweep", was exact; the
shipped wording dropped "scheduled master". The question (4) claim itself holds: a 40 h green marker and a later red
sweep (no marker) → `('stale', '⚠ STALE — last GREEN full sweep 40 h ago …')`.

### L4 (Low, filed-style; not this branch's to fix) — the class in other suites (question 5)

Raising-case printers that embed raw exception text after `": got "` without breaking up a `": got "` in it — each
misattributes only if the message carries `": got "`; a grep of `scripts/` for an exception raised with `": got "` in
its message found none today, so all are latent:

- `scripts/check-test-counts.py:374` — `got unexpected {type(exc).__name__} ({exc}) want no exception`
- `scripts/recall-llm.py:1337,1366` — `got {f'raised {type(exc).__name__}: {exc}'!r}` (repr does not sanitise)
- `scripts/check-stalled-work.py:1152`, `scripts/check-memory-link.py:99`, `scripts/check-plan-leak.py:643` — same f-string
- `scripts/check-compaction-boundary.py:599` → `:604` — `got = f"raised …: {exc}"`, then the value branch
- every value branch `[FAIL] {name}: got {got!r}` (e.g. `peer-sites.py:604`) — a `got` carrying `": got "` (M1's shape)

Shapes that are safe whatever the message: the two-line `[FAIL] {name}\n …` printers
(`check-rc-contract.py:502,513`, `check-surface-recall.py:483`, `check-ratchet-contract.py:777-1033`,
`check-decision-scheme.py:1594`, `check-goal-status.py:389`, `check-review-decision.py:779`, `check-main-drivable.py:2591`,
`check-memory-index-budget.py:323`, `check-memory-shape.py:547`). No other suite still prints the old
`[FAIL] {name} — {Exc}` shape (`explainer-serve.py:5652` is a history comment). The backlog row's "better, one shared
reporter" remains the class fix.

## Questions answered

1. **Real `parse_fail_names` round-trip.** Driven with the real function over 13 names × 13 exceptions (colons,
   ` — `, `": got "` in the name, messages with `\n`, `\r`, U+2028, quotes, backslashes, `": got : got "`,
   `": got "` at the 200 cut, an injected `\n[FAIL] …: got 1`): every message round-trips for every ordinary name
   (0 message-only breaks; `!r` keeps the line single). Breaks only for names with leading/trailing whitespace
   (stripped), a newline, or ending in `": got "` exactly. Of the 75 literal case names in `peer-sites.py`, none
   has edge whitespace or a newline; one contains `": got "` mid-name and round-trips (L2).
2. **Literal vs the real rule.** `_parsed` (`peer-sites.py:809`) is `line.strip()[7:].rsplit(": got ", 1)[0].strip()`,
   identical to `parse_fail_names`' expression minus the `startswith("[FAIL] ")` filter. Nothing in the suite catches
   drift; the end-to-end witness is the new manifest entry, which only runs when the sweep selects `peer-sites.json`
   (a PR naming it, the ~20% harness sample, or nightly). A change to `parse_fail_names` is a harness change, so the
   nightly full sweep sees a drift within ~38 h. Accepted bound, stated; not a finding.
3. **The new mutation.** Applied by hand to copies: three cases go red — `unparseable source yields no containers`
   (raise), `…and no advice` (raise), `…and it REFUSES rather than raising — the ratchetable form` (False). New
   reporter: parsed names include the expected one exactly once → attributed. OLD reporter (`ac66cfa1`'s
   `peer-sites.py`, same mutation): parsed name `unparseable source yields no containers — SyntaxError: invalid syntax
   (<unknown>, line 1)` → NOT attributed. So the entry is attributed only because of the new shape, as claimed.
4. **dev-process sentence.** True of `session-state.py` for red sweeps (measured above); slightly too wide (L3).
5. **Other suites.** L4.
6. **Do the new cases fail when false.** Old reporter shape restored in `_raise_line`: 73/75, both new cases red and
   both lines parse to their own names. Rewrite dropped: 74/75, colon case red but unattributable (M1). Cut dropped:
   75/75 (L1).

Process note (not a finding): this branch committed edits to three coordinator-landed files (`docs/backlog.md`,
`scripts/sweep-growth.jsonl`, `scripts/mutations/expected_mutations.py`), and no
`landing-fail-shape-655-775.md` exists in the scratchpad listing them.

## Gates

| Gate | rc |
|---|---|
| `python3 scripts/peer-sites.py --self-test` | 0 (75/75) |
| `python3 scripts/check-selftest-counts.py --only scripts/peer-sites.py` | 0 |
| `python3 scripts/check-plan-code.py --mutate . --only scripts/peer-sites.py` | 0 (26 killed, 26 attributed) |
| `python3 scripts/check-docs.py` | 0 |
| `python3 scripts/check-reference-namespace.py` | 0 |

NOT RUN: the full mutation sweep (CI's); `test:integration` / `test:e2e` (no app code changed); the nightly
liveness path end to end (seen only by a scheduled run).

VERDICT: NOT CONVERGED
