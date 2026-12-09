# Round 3 — `fix-849-stalled-dirty` — coordinator — Codex half; NOT CONVERGED (two silent NOT RUN paths)

```yaml
round: 3
fixes_nontrivial: true
subject: fix-849-stalled-dirty
halves:
  claude: gap
  codex: ran
findings:
  - {id: R3-CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: builder-pass, disposition: fixed}
  - {id: R3-CX-M2, severity: Medium, aim: deliverable, fix_induced: false, component: hook-block, disposition: fixed}
  - {id: R3-CX-L1, severity: Low, aim: deliverable, fix_induced: false, component: builder-pass, disposition: fixed}
```

REVIEW GAP: claude — alternation. The Claude half takes round 4, the cap round.

The subject is `23cbf8f8`, and the review is `docs/reviews/codex/fix-849-stalled-dirty-r3-codex.md`. Codex confirmed:
- self-test 301/301;
- the CANNOT RUN cap counts what it cuts: 12 STRANDED gives 8 lines plus "showing 8 of 12";
- no unbounded git or gh error path;
- two hand-applied mutations killed;
- the one flagged line is not a loosening.

## Thrashing — answered: not thrashing

- **R3-CX-M1** is in the builder pass, which round 2's fold did not change.
- **R3-CX-M2** predates this branch.
- **R3-CX-L1** is a gap next to round 2's fix, not caused by it: the r2 aggregation covered malformed ledger LINES, and
  per-builder read failures were never aggregated.

No finding was caused by round 2's fold, so the arming condition is not met.

## Decisions — these bind the fold

- **R3-CX-M1 (MEDIUM): a malformed builder entry must not be skipped in silence.** A ledger entry that
  `session-state.py` accepts, but whose `worktree` is missing or not a string, is a check that did not run.
  - **Decision:** it counts as a not-run builder and goes through the same aggregation as L1 below.
  - **Case:** `[{"id": "builder", "worktree": 42}]` yields a non-empty hook block that names the entry. It must be red on
    `23cbf8f8`.
- **R3-CX-M2 (MEDIUM): every NOTE line reaches the hook.** `note_lines(["no-scratch"], None)` rendered through
  `hook_block` is `None` today. With another note present, the scratchpad note is dropped.
  - **Decision:** `hook_block` emits every NOTE, whatever else is or is not present. Find where the no-scratch note is
    lost, and fix it there.
  - **Cases:** the no-scratch note alone gives a block that contains it, and with a builder note both appear. Both must
    be red on `23cbf8f8`.
- **R3-CX-L1 (LOW): builder read failures become ONE note.** 1,000 unreadable builders give 1,000 notes today. Use the
  shape round 2 gave the ledger read: one note with the count and the first `PROBLEMS_SHOWN` entries, then "N more".
  - **Case:** 1,000 failing builders give exactly one note, which carries the count.
- **Every new case gets a mutation in `scripts/mutations/check-stalled-work.json`, and the pin in
  `expected_mutations.py` is updated.** Keep the declared self-test count true. Do not touch
  `scripts/sweep-growth.jsonl`; I add its row at landing.

## Fold deviation

- **R3-CX-M1, "missing":** the decision says an entry whose `worktree` is "missing or not a string" is a not-run
  builder. The fold applies "not a string" (and an `id` that is not a non-empty string) but NOT "missing". Evidence:
  `session-state.py`'s `--worktree` is optional — `ledger_add` writes `({"worktree": wt} if wt else {})` and
  `--set-worktree ID none` pops the key — and the live ledger in the main checkout held 17 entries on 2026-12-08, 8 with
  no `worktree` key (owner waits, routines). Treating those as not-run builders would put a permanent builder NOTE on
  every prompt. An entry with no `worktree` key declares no builder and is skipped, as the `stranded_facts` docstring
  already said ("an entry that declares a worktree"). An entry that HAS the key with a non-string value (the
  `{"id": "builder", "worktree": 42}` fixture) is the not-run note. The old case for `{"worktree": "/w/x"}` (no id)
  now expects that note.
- **R3-CX-M2, a consequence the owner should know about (no deviation):** the hook now prints the scratchpad note when
  nothing is stalled. This session's scratchpad is `<CLAUDE_CODE_TMPDIR>/claude-501/s/<id>/scratchpad`. `scratch_for`
  derives `<tmp>/claude-<uid>/<project slug>/<session>/scratchpad`, and a project slug is never `s`. So the derived
  path will probably not exist, and every prompt will carry "review halves in the scratchpad NOT CHECKED: ... is not a
  directory" until `scratch_for` matches the harness's current layout. That NOT RUN was already true; until now it was
  silent. This was not verified end to end against a real hook invocation, and it should be its own backlog row.
- **R3-CX-M2, the existing cases:** "r1: nothing stalled and only a scratchpad note — the hook still prints NOTHING"
  encoded the old behaviour and is removed. Its mutation ("ANY note ... makes the hook print") is now the code, so it is
  RETIRED. Five cases that mean "nothing to say" now pass `--scratch` to an empty directory, or render no note.
