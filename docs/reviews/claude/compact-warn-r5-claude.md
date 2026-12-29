Reviewed head: f89c24a9768675db4afb939d5553bf33b3af58b1

# Adversarial review, round 5: the moved pin, the round 4 ruling, and the backlog and decision-log rows (backlog #1105, backlog #1106)

Under review: `git diff 7dbe58e1a..HEAD`. Everything marked "run" was run in a clone, on macOS with Python 3.14.4.

## Findings

### CL5-1 — MINOR — backlog #1114's clean-up deletes the file that the restore has just told the agent to read

`docs/backlog.md`, row 1114: "Clean-up: the restore removes the files it read". The restore prints a digest, not the capture. Its line
is `full: <path> (every section, whole)` (`digest`, `scripts/compaction-state.py:1024`), and when the print is cut it says the
missing owner decisions are "whole in the snapshot file above" (line 1080). `CLAUDE.md` tells the agent to read that file first.
Built as the row says, each ordinary restore would delete the only whole copy before the agent can open it. Today the file is
still there after a restore (run). No code does this yet, so it is Minor; built, it would lose a good capture in ordinary use.
Section 3 (c) of the architecture review has the same rule and lists only a double print as its edge.

**Exact fix**, in row 1114: replace "Clean-up: the restore removes the files it read, a capture removes its own agent's files
30 minutes old or more, and the listing has a count limit." by "Clean-up: only a capture removes files, its own agent's that are
30 minutes old or more; the restore removes none, because its print names the file for the agent to read; the listing has a count
limit." Add to its "Fails if": "or the file that a restore's `full:` line names is gone after it."

### CL5-2 — MINOR — backlog #1113's fix does not stop the receipt failure that the row names

The row names three functions that catch only `ValueError`, and its fix is to catch `RecursionError` and `OverflowError` "as
`live_since` does". The huge `epoch` does not raise in `parse_receipt`: that returns the receipt, and the error comes later, in
`render_print`. Run, calling the two in order:

| `epoch` in the receipt | `parse_receipt` | then `render_print` |
|---|---|---|
| 1 and 400 zeros | accepted | `OverflowError` at `age = now - r["epoch"]` |
| `1e999` | accepted | `OverflowError` at `time.localtime` |
| `NaN` | accepted | `ValueError` at `time.localtime` |
| `-1e18` | accepted | `OSError` at `time.localtime` |

For the first three the whole restore was run too: it says "NOT CAPTURED: the print exited 1". So the row's "probably raises" is
true, and two more exceptions than the row names occur. A builder who adds the two exceptions to the three named functions leaves
this half open, and the row's "Fails if" tests only the other half.

**Exact fix**, in row 1113: replace "a receipt whose `epoch` is a huge number probably raises in the restore. READ in the code,
not run." by "a receipt whose `epoch` is a huge number or NaN passes `parse_receipt` and raises in `render_print`, so the restore
prints only that it exited 1 (run in round 5)." Replace the fix by "catch `RecursionError` in the three readers, and let
`parse_receipt` refuse an `epoch` that `time.localtime` cannot take (`OverflowError`, `ValueError`, `OSError`), with a case for
each." Add to "Fails if": "or a receipt with `epoch` 1e999 makes the print child exit 1."

### CL5-3 — MINOR — the round 4 ruling says that this branch's architecture review did not read `put_snapshot`; one now has

`docs/reviews/coordinator/compact-warn-r4-coordinator.md`, under CX4-2: "The architecture review in this branch read the marks, not
this function." That was true at `ed3415bb5`. Since `c08c4934e` the branch also holds
`architecture-review-2026-12-28-compaction-capture.md`, which is about this function and decided KEEP. A reader who checks whether
the two fix-caused findings in a row got their review is told that they did not.

**Exact fix:** replace the sentence by "The review of the marks (`architecture-review-2026-12-28-compaction-mark.md`) did not read
this function; the one convened after this ruling did (`architecture-review-2026-12-28-compaction-capture.md`): KEEP."

## Held

**1. The pin**
- Run with the checker's own `edge_pairs` and `edges_at`: this head gives (490, `8de2f7fbbb4bfd54`). `waves-speed` (`cc280470e`)
  gives (489, `8ce6910bfeea4b7a`). Gained over it: only `compaction-state.py` -> `check-compaction-boundary.py`. Lost: none.
- `origin/master` (`192d39283`) gives 488. Gained over it: that edge and the one of `waves-speed`. Lost: none.
- The edge is real: `works_in` calls `_boundary().session_checkout`, and `_boundary` loads the file by path. The comment is true.
- No shipping set must change. `components.json` excludes both scripts as governance, and neither is among the installed files of
  `shipping-sets.json`; only their mutation manifests are listed there, and both are. `--closure` on the real declaration: 0 gaps, no
  `optional:` line.

**2. The ruling**
- Dead marks: a mark dated 1970 of a session that is gone was removed when another session took its own (run).
- A folder in the place of `whole.md`, with a whole capture already there (run): the hook says NOT CAPTURED, CANNOT RUN. The restore
  says NOT CAPTURED twice, with both reasons, and shows none of the old text. With no earlier capture, the capture is written and
  shown as usual.
- `748fc131db87` is the removed line `accept = functools.partial(accept_wave3, src=_commit(_map_files(d / "src")), ...)`. It builds
  the self-test's world and does not precompile. `precompiled` has two call sites, both in self-test fixtures. The other three ids
  are the lines that the ruling describes.

**3. The rows**
- Backlog #1114: the note is lost in all three orders and the later capture is shown (run through `put_snapshot` and a real restore).
  Control: with one capture alone the note is shown. "Two repairs in place each left a hole" matches rounds 1 and 3.
- Backlog #1113: a keys line of 200,000 `[` stops the capture, the next capture and the restore of that session (run). The hook says
  so each time.
- Backlog #1105 and #1106: the described faults agree with the page and the code's text. Their "Fix" sentences are the proposals as
  filed; "says once" became "at least once" for overlapping calls, which the script's docstring states.
- Both decision-log rows agree with the rulings of rounds 1 to 4 and with the two architecture reviews.
- `check-docs.py`, `check-decision-scheme.py`, `check-review-rounds.py`, `check-reference-namespace.py`, `check-arch-findings.py` and
  `gen-backlog-page.py --self-test`: all exit 0.

## Not checked

- `check-shipping-sets.py --self-test` was not run again; 241/241 is the brief's figure. The pinned values were computed directly.
- The observations of 12-28 in backlog #1105 and #1106 (10:41, 10:42, 8,343 s, 1 to 17 minutes) were not measured again.
- That PR #820 is the number. The 2,000-mark timing of round 4. Linux, CI, a real compaction, and any mutation.
- The design of backlog #1114 was read, not built.

VERDICT: CONVERGED
