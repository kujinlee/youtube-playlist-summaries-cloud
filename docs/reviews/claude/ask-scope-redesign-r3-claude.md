Reviewed head: 266d5b4a053188fe146531c114e4133f77c0523b

## Findings

### CL-1 — MAJOR — two cases of the time limit can be green without reaching the step in their name

**Where:** `scripts/ask_answerer.py`, the K10 loop: the rows "git slow to hand over the files" and "a disk slow to take the files", both with a limit of 1 s. Mutations: "git's silence while it hands over the files has no limit" and "the time the disk takes is not in the limit" in `scripts/mutations/ask_answerer.json`.

**Answer to the question about the survivor:** it is the CASE. It is not the mutation, and it is not a race in `_write_commit`. The 1 s covers everything from the start of the copy, so it also covers `git ls-tree`. On a loaded machine `ls-tree` alone can use it up. `subprocess.run` then ends with a timeout, and the page's reason is the same text, "it took more than 1 s". No `cat-file` was started, `slow.pid` still holds 0, and every value the case compares is as wanted. The code under the mutation never ran.

**Exact input:** the suite with `limit.start()` replaced by `limit.cancel()`, on a machine with load, or with a git that takes 1.2 s for `ls-tree`.

**What I ran, on scratch copies:**

| Run | Result |
|---|---|
| Mutation, five suites in parallel, load average about 6, a print of `slow.pid` added | survived in 3 of 5. In those 3 `slow.pid` was 0 and `ls-tree` never finished; in the 2 that died, 0.42 s and 0.34 s were left after `ls-tree` |
| Mutation, one suite alone | died; 0.48 s were left after `ls-tree`, so the margin is small there too |
| Mutation and a git that sleeps 1.2 s in `ls-tree` | suite green, 194 of 194 |
| "the time the disk takes is not in the limit", four suites in parallel | died |
| The same and a git that sleeps 1.2 s in `ls-tree` | suite green, 194 of 194 |

**What should happen:** each of the two cases fails when its limit is taken out, whatever the machine's load.

**Ordinary state of this repo:** yes for the first row: the coordinator saw it once and I saw it 3 times in 5 (and once more in a run with four suites in parallel). A mutation sweep on a slow or busy machine can then report a survivor on a correct tree; I did not look at a CI run. For the second row I have only the forced run. The answerer itself is right: it stops at its limit in both cases.

**Exact fix** (the limit becomes 60 s, so `ls-tree` cannot use it up; the timer runs 60 times as fast and the clock is moved, so the case takes about 1 s):

```diff
--- a/scripts/ask_answerer.py
+++ b/scripts/ask_answerer.py
@@ -2584,7 +2584,11 @@ sys.exit(mode.get("rc", 0))
 
         empty = world(td / "empty", {})
         lost = handmade(strange, [("100644", "gone.txt", "gone\n")], drop=True)
-        real_open = os.open
+        real_open, real_timer, real_clock, gone_by = os.open, threading.Timer, time.monotonic, []
+
+        def soon(wait: float, act: Callable[[], None]) -> threading.Timer:
+            """The limit's timer, 60 times as fast; the clock says that the whole wait has gone by."""
+            return real_timer(wait / 60, lambda: (gone_by.append(wait), act()))
 
         def opens(act: Callable[[], None]) -> Callable[..., int]:
             """`os.open` that does `act` first for a file of the copy, and for no other."""
@@ -2604,9 +2608,9 @@ sys.exit(mode.get("rc", 0))
                 ("git gone after the commit was named", "No such file", 60, DEPS, str(td / "no-such-path"), real_open),
                 ("git slow to list the files", "more than 0.3 s", 0.3, DEPS,
                  git_that("slow-list", f"case \"$*\" in *ls-tree*) {slow} ;; esac"), real_open),
-                ("git slow to hand over the files", "more than 1 s", 1, DEPS,
+                ("git slow to hand over the files", "more than 60 s", 60, DEPS,
                  git_that("slow-files", f"case \"$*\" in *cat-file*) {slow} ;; esac"), real_open),
-                ("a disk slow to take the files", "more than 1 s", 1, DEPS, None, opens(lambda: time.sleep(1.1))),
+                ("a disk slow to take the files", "more than 60 s", 60, DEPS, None, opens(lambda: gone_by.append(60))),
                 ("a git that ends with an error after the last file", "ended with code 3", 60, DEPS,
                  git_that("ends-badly", f"case \"$*\" in *cat-file*) {REAL_GIT} \"$@\"; exit 3 ;; esac"), real_open),
                 ("a git that stops in the middle of a file", "all of docs/a.md", 60, DEPS,
@@ -2621,7 +2625,10 @@ sys.exit(mode.get("rc", 0))
             q = ask(r, label)
             n0, t0 = len(calls()), time.monotonic()
             slow_pid.write_text("0")
-            with mock.patch.dict(os.environ, {"PATH": on_path or os.environ["PATH"]}), mock.patch.object(os, "open", opener):
+            gone_by.clear()
+            with mock.patch.dict(os.environ, {"PATH": on_path or os.environ["PATH"]}), \
+                    mock.patch.object(os, "open", opener), mock.patch.object(threading, "Timer", soon), \
+                    mock.patch.object(time, "monotonic", lambda: real_clock() + sum(gone_by)):
                 status = answer_one(r, q, CAPS, deps._replace(copy_limit_s=limit))
             said = str(state(r, q.id).get("reason"))
             check(f"backlog #1116 K10: {label}: the question fails with the reason, and no run is started or counted",
```

**The fix was tried:** green in 3 of 3 with six suites in parallel, and green with the slow `ls-tree` in both rows. Each of the two mutations died in 3 of 3 with six suites in parallel, and again with the slow `ls-tree`. The 14 mutations whose expected case is in the K10 group, or that touch the copy's removal, still die by every case they name. `check-fixture-variation.py` and `check-plan-code.py --anchors .` pass with it, and the case count stays 194.

## Held

- **The suite ran:** `python3 scripts/ask_answerer.py --self-test` in the worktree, 194 of 194. Also 194 of 194 on a case-sensitive APFS disk image, and on Linux (Python 3.12.14, git 2.47.3, not root, no network).
- **CX-1, CX-2, CX-3:** the manifest's mutations of the path cleaning (removed, before the parse, after a cut, one spelling only, wrong boundary: nine with CX-4 and CX-5) died by every case they name. My own variant, cleaning before the parse on the killed path and the normal one, turned the "is no result and is unmeasured" case and the "escaped digit" case red.
- **CX-4:** without `O_NONBLOCK` the FIFO case is red, also with a writer thread that notes its descriptor 1 s late, and on Linux. The writer ends the wait after 10 s, so it cannot hang.
- **Descriptors and threads:** after the suite only the main thread is alive, and the process has one descriptor more than before; on `master` it is one more too.
- **CX-5:** red when both names that differ in letter case are lost, red when the files are written in the reverse order, red on Linux when a name is written over.
- **Cleaned text:** the answer, a failed run's text, and stdout or stderr of a run without a result are cleaned before the cut. The reason of a killed run is fixed text. The stderr next to a parsed result is not used. `subtype` and the model names are not cleaned; with a made-up result object they carry the path through. The CLI fills them with its own fixed words, so no ordinary run reaches that, and I do not count it as a finding.
- **A path with JSON escapes in output that is not a result** stays as printed, because nothing decodes it. The CLI does not escape `/`, so no ordinary run reaches it.
- **Tokens, `unmeasured`, budget:** tried with a missing, null, negative and boolean usage, two result objects, a line before the object, an empty answer, and exit code -9. Each gave the tokens it reported, or `unmeasured`. A number of more than 4,300 digits, or JSON nested 200,000 deep, raises out of `parse_result`; `master` has the same handler, and no ordinary run prints that.
- **Sentences:** the docstrings of `parse_result` and `without_copy` match what I ran, `~`, `:` and the full stop included. The growth row is right: 58 x 9.71 s = 563.2 s, under 564 s. "About 1.7 times slower" fits: 28.6 s against 15.4 s on `master`, or 1.76 in user time. Row 1116 names no behaviour the fold changed.
- **Gates run:** `check-fixture-variation.py`, `check-plan-code.py --anchors .` and `check-sweep-growth.py` pass on this head.

## Not checked

- The real `claude` was not run; no finding depends on it.
- The whole mutation manifest was not run. I ran the entries named above.
- The statements of row 1116 about earlier runs of the real CLI are taken as recorded.

## Loosening answers

LOOSENING-CHECK 8adb31a1da91: not a loosening
LOOSENING-CHECK bb38527b09a1: not a loosening
LOOSENING-CHECK 6e53692c3a47: not a loosening
LOOSENING-CHECK a519da72b41b: not a loosening
LOOSENING-CHECK 74fb99d99ff1: not a loosening
LOOSENING-CHECK be2fb7a704a7: not a loosening
LOOSENING-CHECK f343f2ab15e7: not a loosening
LOOSENING-CHECK 5aa7143e0c76: not a loosening
LOOSENING-CHECK b7459e2a4dd0: not a loosening
LOOSENING-CHECK 22d66b7ca2dc: not a loosening
LOOSENING-CHECK 1efb122a59e7: not a loosening
LOOSENING-CHECK b97b8ed86a7c: not a loosening
LOOSENING-CHECK 333f918bbaac: not a loosening

VERDICT: NOT CONVERGED
