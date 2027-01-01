Reviewed head: 39e7fad0dfd10907768e603e24e8ac0c393d4960

Claude half, round 1. Range `8b6aba644...HEAD`. All runs were in private clones of this head and of the base, with a scratch HOME. The Codex half was not read.

## Findings

**CL1-1 · MINOR · `scripts/explainer-serve.py`, `_self_test_spaced` (claim B)**
- Claim: the nested `isolated()` keeps everything that the outer one promised.
- What is true: one promise is weaker in the server's suite. `fixture_git.ended_early` says where a raise outside any case happened. It picks the deepest function named `_self_test*`. The new wrapper has such a name and `_run_shards` does not, so a raise in `_run_shards` is now placed at the wrapper's call.
- Evidence: a probe made `_run_partition_cases` raise `OSError` and called `_self_test()` in both trees.
  - base: `[FAIL] the suite ended early: … RAISED OSError: cannot start a shard at explainer-serve.py:6919 in _run_shards`
  - head: `[FAIL] the suite ended early: … RAISED OSError: cannot start a shard at explainer-serve.py:6767 in _self_test_spaced`
- The suite still fails, with the same case name and exit code; only the line number is less useful. `ended_early`'s docstring states this bound for such wrappers. The other two suites are not affected, because their bodies are named `_self_test_body` and `_self_test_cases`.
- Smallest fix, NOT tried: give `_run_shards` a name that starts with `_self_test`. Tried and no good: joining the three blocks in one `with` restores the line, but `check-fixture-git-isolation.py` refuses it.

**CL1-2 · MINOR · `scripts/gen-backlog-page.py`, the `wrote` regex in `_root_run` (claim A)**
- Claim: the path a run says it wrote is read whole.
- What is true: it is cut at the first two spaces followed by a bracket. With TMPDIR set to a folder named `x  (y`, the suite says `345/357 passed`: the same family of twelve reds as the row describes, with another trigger. The old regex was cut there too, so nothing is worse than before, and hardly anyone has such a folder.
- Smallest fix: `r"^wrote (.+?)(?:  \(\d+ rows, .*)?$"`. Run on three sample lines only: it reads `/a/x  (y/b.html` whole, and a path with one space with and without the tail.

## Held

- **A.** Every changed hunk of the three scripts is in a self-test function, or is the count in the docstring.
  - Regex: a line with nothing after `wrote ` gives no match, as before. `wrote   (3 rows…` (an empty path) now matches where it did not; the generator always prints a path, and all but one of the cases compare it exactly.
  - Stand-in `git`: `_git` starts it with `cwd=` the folder that the case reads, so the bare names land there. Making each name a whole path again turns its case red (claim E).
  - `n.isdigit()` in the page runner's suite: a missing pid file gives an empty tuple, which is not `(False, True)`, so the case is red and the suite goes on.
- **B.** Apart from CL1-1.
  - `tempfile.tempdir` and `os.environ` were exactly restored after an `OSError` and, at the end of the probe, after a `SystemExit(0)` (still turned into exit 1) and a `KeyboardInterrupt`. Nothing was left in TMPDIR.
  - Passing and failing runs of the suites left TMPDIR and HOME empty.
  - Server suite, signal after 12 s: SIGINT leaves nothing, at base and head. SIGTERM leaves one `fixture-tmp-*` folder, at base and head alike, so this is not new.
  - The inner block is the same `isolated()`, so the git settings are built by the same code.
- **C.** With no space in the folder's name the new case is red in all three suites (mutations below). With `fixture_git` changed to hand children another TMPDIR, the page runner's case is red: got `(True, False)`. The case compares the environment; it starts no child.
- **D.** With a stand-in that never says it is ready, both cases of the page runner's suite are red and show `('the fake git never said it was ready', 30)`; the suite ends with `175/177`. A stand-in that takes over 30 s to start gives the same red, and by reading, such a run was already red at the base: the mark or the pid file was missing.
- **E.** All ten mutations die through the case they name: `selected 10, measured 10, not ok 0` (`mutrun.py`, private clones). `check-plan-code.py --anchors .`: exit 0, every count equals its pin. Growth row: 4×83 + 4×11.7 + 2×62 = 503 s, stated 504; `check-sweep-growth.py` says OK, 4,443 s against 4,606 s allowed.
- **F.** Each suite run alone, in turn:

| Suite | head, space in TMPDIR | head, no space | base, space |
|---|---|---|---|
| gen-backlog-page | 357/357 | 357/357 | 344/356 |
| explainer-serve | 578/578 | 578/578 | 575/577 |
| regen-pages | 177/177 | 177/177 | one red case, then the crash |

  The base run also left the stray file that the row describes, beside the TMPDIR folder and named up to its first space.
- **G.** No line near a failure path loosens a gate.
  - `explainer-serve.py` and `regen-pages.py`, the added `waits.append(...)`: adds a reason to be red.
  - `regen-pages.py`, `_told` / `_alive`: a crash becomes a named red, never a pass.
  - `gen-backlog-page.py`, the regex: the compared value is longer, and the comparison is unchanged.
  - The three wrappers return the body's own exit code.
  - Also exit 0 at this head: `check-fixture-variation.py`, `check-ratchet-contract.py`; `check-fixture-git-isolation.py` and `check-docs.py` print OK.

## Not checked

- B: SIGINT and SIGTERM on the other two suites, and a signal to one shard alone.
- C: the other-folder trial on the server's and the page's suites.
- D: the never-ready trial on the server's suite beyond its mutation, which names one of the two cases.
- F: that `w2-suites-fresh`, `server-suite-wave1-only`, `w3-suites-fresh` and `w3-mutations-grew` are MET with a space in TMPDIR (`check-explain-waves.py` was not run), and the "about 0.001 s" for making the folder.
- `check-selftest-counts.py` was started and stopped by me, because it runs every suite: NOT RUN. The three declared counts do equal the counts above.

VERDICT: CONVERGED
