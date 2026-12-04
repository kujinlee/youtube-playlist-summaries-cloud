Reviewed head: 35c09f05430d668f0d1184f53cf0e2175244fc3b

# review-decision-661, round 5 (delta), Claude half: the r4 BLOCKER fix `eddc01fe`

Scope: `git show eddc01fe` only (scripts/check-review-decision.py `round_owner` + `read_round_files`, two
self-test cases, one mutation, the pin 61 -> 62, one sweep-growth row). Read first:
`docs/reviews/coordinator/review-decision-661-r4-coordinator.md`, `docs/reviews/codex/review-decision-661-r4-codex.md`.

**The property under test:** a coordinator round file that cannot be read is refused (CANNOT RUN, naming the file)
for exactly the subjects its NAME claims; every other subject reads as if it were absent; no file is skipped silently.
**Result: the property holds** on the constructed worlds below. No BLOCKER.

## Refutation attempts

1. **Does `text is None` reach every consumer?** Callers of `read_round_files` output: `rounds_for`
   (scripts/check-review-decision.py:932), `recorded_subjects` (:851 via `round_index`), `main()` (:1833 via
   `recorded_subjects`), and the self-test (:1765, :1776). All of them go through `round_index` -> `round_owner`,
   which checks `text is None` (:784-785) BEFORE `declared_subject` (:786) and `header_body` (:803). The only other
   text consumer is `parse_header(files[name])` in `rounds_for` (:939), and it iterates only `owned` names; a None-text
   file always raises in `round_owner`, so it is never in `owned`. No path lets None reach `parse_header`,
   `declared_subject` or `header_body`. `round_owner(n, "")` calls in the self-test (:1740) pass a string. Not refuted.
2. **Ordering in `round_owner` (`claims is None` -> return None before `text is None`).** Correct: a name that is
   not a round file is outside this tool's concern whatever its contents, and `read_round_files` never yields such a
   name anyway (it filters on `name_claims` first, :839). Checking `text is None` first would only matter to a direct
   caller passing a non-round name with None, and returning None for it is right. Not refuted.
3. **Other OSErrors.** Built by hand in a tempdir: a DIRECTORY named `zz-r1-coordinator.md` and a BROKEN SYMLINK
   `yy-r1-coordinator.md`, beside a clean `a-r1`. Result: `rounds_for('a') == [1]`; `rounds_for('zz')` and
   `rounds_for('yy')` each raise `ValueError` naming the file; `recorded_subjects` lists `['a','yy','zz']`. Before
   `eddc01fe` both raised an uncaught `OSError` (not a `ValueError`) out of `read_round_files`, i.e. a traceback for
   EVERY subject, `main()` catching only `ValueError`. So this is a correct NARROWING of blast radius, not a
   loosening: the file is still refused, by name, for its own candidates. Nothing is swallowed. (See L1 on the message.)
4. **Cases and mutation.** Both new cases build their own `tempfile.TemporaryDirectory` world (no ambient tree).
   Mutation applied by hand on a scratch copy of `scripts/` + `docs/reviews/coordinator/`: `--self-test` -> 196/198,
   with `[FAIL] #661 r4 BLOCKER an unreadable unrelated round file leaves a's read untouched` (the named case) and the
   sibling case red. Control (unmutated file, same scratch world): 198/198. The mutation dies through its named case.

## Findings

- **L1** (Low) scripts/check-review-decision.py:785 — the refusal reason says "it cannot be read as UTF-8 text" for
  every `OSError` too (a directory, a broken symlink, a permission error), so the message names the right file and
  the wrong cause. Evidence: refutation 3 printed `zz-r1-coordinator.md: it cannot be read as UTF-8 text` for a
  directory. Fix: carry the exception's class/str into the reason (e.g. store it beside the None). fix_induced: yes
  (introduced by `eddc01fe`). Not a BLOCKER: the property (refused, named, scoped) holds. FILE.
- **L2** (Low) scripts/check-review-decision.py:814, :847 — `round_index` and `recorded_subjects` still annotate
  `files: list[tuple[str, str]]` while they now receive `str | None` text; `read_round_files` (:831) was updated,
  these two were not. Cosmetic, no runtime effect. fix_induced: yes. FILE.

Observation outside scope (not a finding of this delta): the bare run's first line reads `ROUND_OWED — r3's fixes
were non-trivial ...` although `rounds_for('review-decision-661')` returns rounds 1-4. I did not trace which round
`decide` names; the coordinator should confirm the decision line is the expected one for a 4-round record.

## rc table

| Command | rc | Result |
|---|---|---|
| `python3 scripts/check-review-decision.py --self-test` | 0 | 198/198 |
| `python3 scripts/check-selftest-counts.py --only scripts/check-review-decision.py` | 0 | 1 of 99 pinned suites verified |
| `python3 scripts/check-review-decision.py` | 1 | first line `ROUND_OWED — r3's fixes were non-trivial ...` |
| mutation by hand (scratch copy) `--self-test` | 1 | 196/198, named case red |
| control (scratch copy, unmutated) `--self-test` | 0 | 198/198 |

## NOT RUN

- The full mutation sweep (`check-plan-code.py --mutate`) — only the one new mutation was applied, by hand.
- The rest of the branch's diff (outside `eddc01fe`), by scope.

VERDICT: CONVERGED
