Reviewed head: 8a937c7da307a6b8122e42501a442fcc4ee76e7b

# Round 3 — `fix-493-regen-hook-failure` — Claude half (adversarial)

**Subject:** `git diff origin/master...HEAD`. The focus is the round-2 fold, `git diff c5d621e8a..HEAD`: commits
074595840 (code + cases), 67f307346 (sweep-growth row) and 99c67daf3 (pins and counts).
**Mandate:** refute (1) the keep-newer rule in `mark_failed`, (2) the resolve()-based refusal of the real
`~/explainers`, (3) whether the new cases and mutations really detect the fix being reverted, and whether the pins and
counts are accurate, (4) the exit codes of the four hooks and of the server's Refresh. The declined bounds CX2-M1 and
CX2-M2 (coordinator r2) were not re-raised. Nothing found shows either stated bound to be false.

## Gates run (on this head, in this worktree)

| Command | rc | Last line |
|---|---|---|
| `python3 scripts/regen-pages.py --self-test` | 0 | `149/149 self-test cases passed` |
| `python3 scripts/check-regen-features-hook.py --self-test` | 0 | `4/4 self-test cases passed` |
| `python3 scripts/check-plan-code.py --anchors .` | 0 | `anchors: every mutation anchor resolves exactly once — 116 manifests, 8852 entries read under .` |
| `python3 scripts/explainer-serve.py --self-test` | 0 | `self-test: 540/540 passed` |
| `python3 scripts/check-sweep-growth.py --base origin/master` | 0 | `OK — covered by the allowance.` (growth 792.7 s, allowance 793 s = 190 + 425 + 178) |

## (1) The keep-newer rule in `mark_failed` (scripts/explainer-serve.py:543-566)

**Removal sites, enumerated.** In production the marker is removed in exactly one place:
`scripts/regen-pages.py:600-601`, `mark.unlink` when `r["rc"] == 0`. There are three `mark_pages` call sites:
- `:696`, inside `with tree_for()`, so the tree lock is held, and it carries the build results.
- `:705` (CannotRun) always passes `rc: 2`.
- `:729` (crash) always passes `rc: 1`.

So a removal only ever happens under the lock, after a result of rc 0. The server's other `unlink` calls
(explainer-serve.py:4452, 7886, 8572) are inside the suite. No hook touches `*.regen-failed`; grep over
`.claude/hooks` finds only comments.

**Probe.** A scratch harness loaded the module, then loaded a copy with the keep-newer block removed. Each run used a
page dated 20 s and called `since_ns` = 10 s:

| existing marker | fixed: (failed?, note, mtime s) | reverted |
|---|---|---|
| 30 s (later failure) | (True, `later`, 30) | (False, `A`, 10) ← the CX2-H1 defect |
| 5 s (older) | (False, `A`, 10) | (False, `A`, 10) |
| 10 s (equal to `since_ns`) | (False, `later`, 10) | (False, `A`, 10) |

- **Equal timestamp.** The existing marker is kept. Its date is identical to the one A would write, so what
  `rebuild_failed` returns is the same either way. Only the note differs, and the kept note describes a real failure.
- **Future-dated marker (clock skew).** It is kept on every back-dated write and lights the banner. It is never kept
  *forever*, though, because the next rc-0 run under the lock unlinks it whatever its date (`:600-601` does not look
  at the date). The rule only skips a *write*. It adds no path that preserves a marker against a successful rebuild,
  so it cannot create a stale-forever state that did not already exist.
- **Different clocks for the file system and the host.** A marker can carry a file-system date that is not before
  `since_ns` even though its real write came first. The rule then keeps a marker that already shows FAILED, which is
  the conservative result. The page's date and the marker's date both come from that one file-system clock, so
  `rebuild_failed` stays consistent.
- **A locked failure from the timed-out Refresh's own runner** (it marks under the lock, then is SIGKILLed). The
  server's timeout write keeps that runner's more specific `exit N:` note. This is an improvement.
- **CannotRun raised by `tree_for().__exit__` after a successful `mark_pages`.** The pages that failed under the lock
  keep their marker, because it is newer than `began_ns`. The rebuilt pages get a back-dated marker that their newer
  page outranks. Correct.
- `mark.stat()` raising an OSError other than FileNotFoundError propagates as OSError. Both callers catch OSError
  (`regen-pages.py:606`, explainer-serve.py Refresh `except OSError`).

The stat-then-write window is stated in the docstring as a BOUND, and the r2 coordinator accepted it. **Not refuted.**

## (2) The resolve()-based refusal of the real `~/explainers`

Both guards short-circuit on the suite flag before `resolve()` is evaluated:
- `if _IN_SUITE and page.parent.resolve() == _HOME_GENERATED.resolve():` (explainer-serve.py:554)
- `if _IN_SUITE and page.parent.resolve() == srv._HOME_GENERATED.resolve():` (regen-pages.py:595)

Where each flag is set:
- `explainer-serve.py` `_IN_SUITE = False` at :3288. It is set True only in `_self_test_body` (:6512).
- `regen-pages.py` `_IN_SUITE = False` at :136. It is set True only in `_self_test` (:775).
- regen-pages does **not** set the server module's `_IN_SUITE` (it sets only `_COPY_IN_SUITE`, :776).

Production writes come from the hooks, the `--page`/`--all` runs and the Refresh timeout. All of them run with both
flags False, so a real HOME is never refused. **Not a blocker; not refuted.**

## (3) Do the new cases detect the fix being reverted? Are the pins and counts accurate?

- **regen-pages symlink mutation.** Run by hand on a scratch `git archive` copy:
  `page.parent == srv._HOME_GENERATED` gave `148/149`, and the one `[FAIL]` was exactly
  `fix-493 r2: inside the self-test, mark_pages refuses a SYMLINK to the real generated directory too`. That is the
  case the manifest names. Killed.
- **CX2-H1 mutation.** The probe above shows the reverted code returns `(False, 'A', 10)` where the case expects
  `(True, 'exit 1: the later run', 30_000_000_000)`. So the case `⛔ fix-493 r2 (Codex H1): …` goes red. Killed.
- **explainer-serve lexical-guard mutation.** Not re-run by me (the full sharded suite takes about 4 minutes per
  mutant). By reading: with the lexical compare, `link/goals.html`'s parent is not `real`, so the write lands in
  `real` and `_link_to_home_refused()` returns `(False, ['goals.html.regen-failed'])`, not `(True, [])`. Red. The
  coordinator recorded it as killed.
- **Pins.** `expected_mutations.py` gives 300 / 81. `len()` of `explainer-serve.json` / `regen-pages.json` is 300 / 81.
  They match.
- **Usage-line counts.** 540 and 149 match the observed `540/540` and `149/149`.
- **Anchors.** `--anchors .` passes. The re-anchored Claude-L4 row resolves on the resolved guard line.
- **Sweep growth.** The 178 s row closes the allowance exactly (`check-sweep-growth.py` OK).

## (4) Exit codes

The r2 fold touches no hook (`git diff c5d621e8a..HEAD -- .claude/hooks` is empty). In regen-pages it touches only
the guard expression inside `mark_pages`. In the server it touches only `mark_failed`'s body. `mark_failed`'s new
early return raises nothing. The Refresh's 504/500/200 paths and its OSError handling are unchanged. The 0/1/2/75
mapping in `main` (`regen-pages.py:650, 720, 737`) is byte-identical to round 2's subject. The
`check-regen-features-hook.py` self-test passes 4/4. **No regression found.**

## Findings

None at any severity. Every refutation attempt above came back with the code behaving as documented.

VERDICT: CONVERGED
