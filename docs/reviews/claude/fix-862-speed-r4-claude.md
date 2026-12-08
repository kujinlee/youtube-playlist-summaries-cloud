Reviewed head: 2ddb07ed747d36af15e96346aac996a84dcac7c2

# fix-862-speed, round 4, Claude half (adversarial): refute (a)-(d)

Subject: commit 2ddb07ed. It changes scripts/goal-tree.py, where two self-test reads of the page `main` writes are now guarded, and scripts/check-explain-wave1.py, where the closure-runner pin goes from 19 to 20 components and adds suite-stop.

Summary: I could not refute any of (a)-(d). There is no BLOCKER, HIGH or MEDIUM finding. There is one LOW, which is outside this diff and is filed rather than fixed, per the round cap.

## Findings

### LOW-1: reads of `write_page` output in the self-test are still unguarded (same class as the fix, outside the diff, not reached by `main`)
scripts/goal-tree.py:5004 (`_wp`, in `_cases_672`), :7116 (`_wq`), :8704 (`built = out.read_text()`), :8713, :8734, :8752, :8766-8767.
Each of these reads a page that a DIRECT `write_page(...)` call wrote, not `main`. Suppose a mutant makes `write_page` return without writing. The FileNotFoundError then ends the suite body at that read, and a row whose `expect` case runs later is reported as matching 0 red cases. That is the shard-63 shape, moved one level down. This is not (b): no `main`-written page read is affected (see (b) below). I did not measure a specific manifest row that hits it, so it is a hypothesis about the class, not an observed red.
Command: `awk 'NR>=4700 && /read_text\(|\.stat\(\)|open\(|read_bytes\(/' scripts/goal-tree.py | grep -v "is_file() else\|is_file() and"`, which lists the lines above.

## (a) Both R2-CX-B2 rows run the suite to the end, and the expect case is red: NOT REFUTED
I ran each row on a git-archive copy of HEAD, applied its manifest edit, ran `goal-tree.py --self-test` under a 900 s subprocess timeout, and parsed the output with check-plan-code's own `parse_fail_names`:
- `R2-CX-B2: a record's lines split at newlines, not at NUL`: rc 1, last line `690/735 self-test cases passed`, 45 fails, expect in fails = True, no "suite body ended early".
- `R2-CX-B2: git asked for the line-based listing (no -z)`: rc 1, `718/735`, 17 fails, expect in fails = True, no early end.
- The same first row under the harness's early stop (`--suite-stop {"at":[expect],...}`): rc 5, last line `suite_stop: exit 5 <nonce>`, expect in fails = True.

These match the commit message's 690/735 and 718/735. The case total is 735, the same as a clean run, so no case is lost.

## (b) No other row whose mutant makes `main` skip writing the page still aborts the suite: NOT REFUTED
- Static check. Every `main([... "--out", X])` call in the self-test writes to `out`, `r/"preview.html"`, `_alias` or `_served` (lines 9152-9153, 10194, 10211, 10241, 10255, 10287, 10311, 10337, 10346). Every read of those pages is guarded:
  - :9160 `out.is_file() and`
  - :10214 `if out.is_file() else ""`
  - :10258 and :10288, the two reads this commit guards
  - :4826 `if out.exists()`
  - the backlog #610 block uses only `.exists()` / `.is_file()`

  `read_log` returns [] for a missing file (:2486). I found no `stat` or `open` on a page `main` writes.
- Strongest mutant for this property, raw edit `    if a.page:\n        if not log:` → `    if False:` (main never writes any page): rc 1, `727/735 self-test cases passed`, no early end. `main wrote the page`, `⛔ main exits 2 …` and `⛔ history: the page draws …` are all red.
- Sampled sweep. 213 goal-tree.json rows have an `expect` case that runs after line 10258 in execution order. I ran the first 42 of them in manifest order before stopping the batch for time. All 42 had the expect case red and none ended early. The other 171 were NOT run. This coverage rests on the static check and the raw mutant above, not on the sweep.

## (c) The two guarded reads cannot turn a red case green: NOT REFUTED
- Clean code: 735/735 (worktree, and the archive copy).
- When the file is missing, the guarded expression gives `False` / `[]`, which can never equal the wanted `True` / `(0, True, False)`. A missing page is therefore always red.
- A stale page from an earlier write takes the same path as before the change. The guard only changes the missing-file branch.
- The rows naming these cases, each measured on a copy:
  - `main exits 0 after a snapshot that could not run`: rc 1, `734/735`, `[FAIL] ⛔ main exits 2 …: got (0, 1, True), want (2, 1, True)`.
  - `node tree T14: the page (--page/--print) reads the log raw…`: rc 1, `734/735`, `[FAIL] ⛔ history: …: got (0, False, True), want (0, True, False)`.

## (d) The closure-runner pin is the real closure, not a loosening: NOT REFUTED
- On origin/master (c2acf8c5, an ancestor of HEAD) goal-tree.py has 0 `suite_stop` references. HEAD has a top-level `import suite_stop` at scripts/goal-tree.py:121. The added edge is real.
- `check-explain-wave1.py --run --require closure-runner --only closure-runner`: rc 0, `MET: closure-runner — rc 0, 0 outside, 0 missing — regen-pages: 20 components, 14.75 h next-project, 74.75 h public`.
- `check-explain-wave1.py --run --require closure-runner` (the form the brief gives): 18 met, 0 not met, 0 not run, rc 1. The rc 1 is the ratchet: the 17 other MET targets are unrequired, so their lines end in `— add it to --require`, which is the behaviour of the case at :1628. CI's form (ci.yml:985) requires all 18.
- Control on a copy with `import suite_stop` deleted from goal-tree.py: `NOT MET: closure-runner — rc 1, 0 outside, 1 missing (suite-stop) — regen-pages: 19 components, 14.25 h`. The new pin goes red when the edge is gone, so it is tight both ways.
- `--self-test`: rc 0, `134/134 self-test cases passed`. The self-test expression `set(...) - {h} | {"suite-stop"}` parses as `(A - {h}) | {s}`, because `-` binds tighter than `|`, so it is correct.

## Commands run (all mutants on copies under scratchpad r4-862/clean, a git-archive of HEAD with `git init` and a commit; each run bounded by a subprocess timeout)
- `python3 scripts/goal-tree.py --self-test` (worktree, clean): rc 0, 27 s, **last line `735/735 self-test cases passed`**
- runmut.py --none (archive copy): rc 0, 735/735
- runmut.py on both R2-CX-B2 rows (full run), and on the first row with --stop: results as in (a)
- runmut.py on `main exits 0 after…` and `node tree T14…`: results as in (c)
- runmut.py --raw `if a.page:` → `if False:`: 727/735, no early end
- batch over the late-expect rows: 42/213 run, 0 bad; the remaining 171 NOT RUN (stopped for time)
- `check-explain-wave1.py --run --require closure-runner [--only closure-runner]`, `--self-test`, and the import-removed control: results as in (d)
- The worktree was not modified (`git status --short` empty, HEAD 2ddb07ed).

VERDICT: CONVERGED
