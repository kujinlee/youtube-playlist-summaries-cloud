Reviewed head: c230b2243de37d2e73ad4dd306fc95e9fe4340d9

# fix-871-page-reads — round 1, Claude half (adversarial)

Subject: backlog #871, worktree `fix-871-page-reads` at HEAD `c230b224`; diff `git diff origin/master...HEAD`
(`scripts/goal-tree.py` self-test, `docs/backlog.md` row 871). Mandate: refute (a)–(e).

## Findings

### LOW-1 — the "composer received NO timeline" element of the split-compose case is now vacuously true when `wrap.seen` is missing

`scripts/goal-tree.py:8841-8843` — the element `'<details class="snap">' in _rt(_D / "wrap.seen")` expects `False`.
On origin/master a missing `wrap.seen` raised (a suite abort); now `_rt` gives `""`, so the element is `False` and
matches its expectation without the composer ever having run. `wrap.seen` is not a page `write_page` writes. It is
written by the wrapping composer, so the brief's "'' is never a page any case below wants" (the comment at 8703-8706)
does not hold for this read. The other elements of the tuple read `_split_out`, so they do not cover it.

Constructed and run. I made a mutant in which `write_page` ignores its `composer` argument
(`cmd = ([sys.executable, str(SCRIPTS / "brief-compose.py")]) + ...`) and ran it on a git-archive copy. Result: 731/735,
and the split-compose case ("the split compose writes the SAME page … the composer received NO timeline …") **PASSES**.
The mutant still dies, but only through neighbouring cases ("composer's input does NOT carry the timeline", via
`_seen` = None, and "R1-L3: the served page is never written in place", via `served-during` = ""). The case's own
claim got weaker, so part (d) ("did not weaken any assertion that held before") is refuted for this one element.
It is LOW because the mutant is still killed in the same block and no mutation row is shown to depend on this case
alone. I did not check the expect fields of `scripts/mutations/goal-tree.json`; that is the next step if this matters.
Fix: make the element positive, e.g. `(_D / "wrap.seen").is_file() and '<details class="snap">' not in (...)`
with the expectation `True`.

Other negative-expectation elements were checked for the same shape and are covered within their own case:
- `_wp` (`5004-5006`): `wp-a` expects `False`, so a missing page satisfies it, but `wp-b` in the same tuple
  needs `True` with `<h3>Owed` present. Under the `return ""` mutant it is red: got `(False, False)`.
- `None not in _seen and '<details' in _seen[1]` (`8801-8802`) expects `False`, but the first element of the same
  tuple needs `True` and gets `False` when anything is None. Red: got `(False, False)`, want `(True, False)`.
- `all(_checked) and …` (`8807`): `[len(c) for c in _checked]` must be `[1, 1]`. Red: got `([0, 0], False, False)`.
- `len(rep) > 1 and …` (`8747`): it is `False` when `rep` is short, against an expectation of `True`, so the case is red.
  Under the mutant, `why_no == ""` and `page_report` returns one line.
- `"SELF-LIFT" in _gtp` (`8918`) expects `False`, and `_bc.has_tray(_gtp)` in the same case needs `True`.
- `_wq(None)` (`7118`) expects `None`, and `_wq(_t20n)` in the same case needs the tuple. Red under the mutant.

No BLOCKER, HIGH or MEDIUM found.

## Refutation attempts that failed (claims hold)

- **(a)** Every changed line was driven with its page missing (the `return ""` mutant below), and every case that
  reads a changed site is red: 27 FAIL lines, among them `_wp` (PR #606 fixture variation), `rep[1]` (the no-tray case),
  `_seen`, `_checked`, split, served-during, tray-less, seam and served-root.
- **(b)** On HEAD with `return ""` inserted as the first statement after `write_page`'s docstring (line 4438 of the
  copy): **708/735, RC=1**. The total is the same as a clean run. The same mutant on origin/master gives **366/369, RC=1**,
  which confirms the row's "stopped at 366/369". (The master abort printed no traceback; that is outside this diff.)
- **(c)** Clean run on HEAD: **735/735, RC=0**. Mutation anchors: 8046 `edits[i][0]` across all
  `scripts/mutations/*.json` (113 target files), each occurs exactly once, 0 bad. No manifest is changed by the diff.
- **(d)** The awk enumeration (`NR>=4700`) lists no remaining unguarded read of `write_page`-written output.
  - Remaining unguarded reads are fixtures or non-`write_page` outputs: 5701, 6677, 6867, 8194/8207, 8330, 8699,
    8857, the `_replace_into` symlink case at 8960 (it writes `_tgt` itself first), and the 10064-10185 logs.
  - The rest are already guarded: 4826, 8001, 8766, 8835, 8947, 9167, 9173, 10221, 10265, 10295.
  - Changed assertions compared with origin/master: none is weakened, except the LOW-1 element above.
- **(e)** Row 871's facts match what I measured: 735 cases, 27 red, 366/369. Its area `(tooling/guards)` is declared
  in `docs/features.md:170`. `check-docs.py` and `check-features.py` both pass with rc 0.

## Commands run

| Command | Result |
|---|---|
| `git archive HEAD` into scratch `clean/`; `python3 scripts/goal-tree.py --self-test` (subprocess timeout 900 s) | 735/735, RC=0 |
| same on HEAD copy `mut/` with `return ""` at the top of `write_page`'s body | 708/735, RC=1, 27 FAIL, no abort |
| same on `git archive origin/master` copy `mmut/` with the same mutant | 366/369, RC=1 (suite ended early) |
| HEAD copy `cmut/`: `write_page` ignores `composer` | 731/735; the split-compose case PASSES (LOW-1) |
| python anchor check over `scripts/mutations/*.json` | 8046 edits, 0 not-exactly-once |
| `awk 'NR>=4700 && /read_text\(\|\.stat\(\)\|open\(\|read_bytes\(/' scripts/goal-tree.py` | enumerated, classified above |
| `python3 scripts/check-docs.py` | rc 0, "Documentation integrity OK" |
| `python3 scripts/check-features.py` | rc 0, "31 backlog areas all claimed exactly once" |

VERDICT: CONVERGED
