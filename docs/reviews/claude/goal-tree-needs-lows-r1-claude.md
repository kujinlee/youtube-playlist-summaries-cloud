Reviewed head: c6688d35c94d3596c8722d10cd1bf2c7b4fbf0a7

# goal-tree-needs-lows — round 1, Claude half

Subject: `git diff 3a1aac50..c6688d35` (backlog #900, #901, #903, #904, #907: the goal tree's NEEDS YOU).
Result: no HIGH and no MEDIUM finding; one LOW. Experiments ran on scratch clones with `gh` stubbed.

## Findings

### CL1-L1 — the timeline says items were "cleared" when the current `needs` is not a list

- Severity: LOW. BLOCKER: no. No producer in the repository writes such a value, and none of the 566 logged snapshots holds one.
- Caused by this branch: partly. At the base, `None` and an empty dict already read as empty; text, a number or a filled dict now do too.
- Where: `scripts/goal-tree.py`, `changes` (the "needs you, cleared" lines).
- Input run: the newest logged snapshot that has items, followed by the same snapshot with `needs` set to `None`, `"x"`, `{"a": 1}` and `5`.
- Observed, for all four: `needs you, cleared: 2026-12-09-790-hook-work-tree (asks)` and one such line per item. For the same snapshots, `needs_lines` correctly says `NEEDS YOU — NOT KNOWN`. So the timeline reports a decision as settled where the list says it was not read.
- Fix: in `changes`, when `needs_items` is None for either snapshot, emit no new or cleared lines (or one line, "needs you: NOT READ in this snapshot").

## The claims, one by one

(a) HOLDS, run. With the answered read raising, hanging past the budget, or returning None, the open ask is still listed, neither group is NOT READ, and one mark line shows in `needs_lines` and `needs_html`. It also shows once, escaped, in a full `render_page` with the failed run as `live`. With the open read raising, or every ask read hanging, or `docs/asks/` missing, nothing says "nothing waits on you".

(b) HOLDS, run. A malformed ask on another branch, in another worktree, and in this checkout at the same time gives one entry per copy on the asks line, each naming its place, and no mark line. A problem only the answered read saw appears once, on the mark line. When both reads raise or time out, the same cause appears on both lines. I do not count that as a duplicate: they are two failed reads with two different consequences.

(c) HOLDS except CL1-L1, run. `needs` as None, text, a dict or a number gives NOT KNOWN in text and no all-clear on the page. Over all 566 logged snapshots, the base and this head give the same `needs_lines`, `needs_html`, `changes` and `fingerprint`. The search found no reader of `needs` or `needs_not_read` outside `goal-tree.py`; `check-stalled-work.py` reads the agenda of the last logged line (read only).

(d) HOLDS, run. With the marks read, the base and this head derive equal snapshots from the same scratch tree, the fingerprints match, and appending over the base's snapshot adds nothing. With the marks unread, `append_if_changed` refuses and the log stays empty.

(e) HOLDS, run. LF, CRLF and CR end a line. U+2028, U+0085 and form feed do not: the heading is `Real` where the base wrongly gave `Second`. A malformed Status with one of those three before `needs-you` is reported. A needs-you document of 20 MB in 10 million lines took 3.9 s (base 0.7 s); 20 MB in two lines took 0.6 s. No real document is near that.

(f) HOLDS, read only. The served page is built from a fresh `origin/master` clone and `/_stale` compares against the server's own checkout, so updating that checkout after a merge would light the banner over content already on the page.

(g) HOLDS, run. I applied each of the 15 new or changed manifest entries alone to its own clone and ran the full suite. Every anchor matched exactly once, and every run exited 1 with each case it names failing.

## Notes, not findings

- One logged snapshot (2026-10-28 14:26) raises `KeyError: 'text'` in `needs_lines` and `needs_html`, because a merged item has no `text`. The base raises the same. It matters only if that snapshot is the newest, which it is not.
- The comment in `regen-pages.py` names the backlog and the documents. NEEDS YOU also reads the in-flight ledger and the proposed nodes of `docs/features.md`, which are not watched either.

## Commands run

- `python3 scripts/goal-tree.py --self-test`: exit 0, 772/772.
- `python3 scripts/regen-pages.py --self-test`: exit 0, 133/133.
- `python3 scripts/goal-tree.py --page --out <scratch>/preview.html`, from the worktree: exit 0. Its NEEDS YOU section reads "blocking now: 3", three document decisions with their titles, then "waiting until picked: nothing". It replays the newest logged snapshot, so the mark line was checked with `render_page` instead.
- Scratch `exp.py`, failed and hung ask reads: exit 0, results in (a). Its first run was void, because the stubs did not reach the code; I fixed them and ran it again. Its `gh` stub was also wrong, so (d) rests on `cmp.py`, not on it.
- Scratch `cmp.py` and `cmp3.py`, base against head over the log, a live derive, line separators and timing: exit 0, results in (c), (d) and (e). Earlier runs had invalid Status fixtures and are not used. For the (d) comparison I removed the `gh` and `merged` error keys, if set, from both sides.
- Scratch `cmp4.py` and `cmp5.py`, copies in other branches and worktrees, every read hanging, page render: exit 0, results in (a), (b) and (c). The page render at the end of `cmp4.py` failed on a missing argument in my script; `cmp5.py` ran it.
- Scratch `mut.py`, 15 manifest entries: results in (g).

Not covered: the served page in a browser, a live `gh` read, `goal-tree.py --snapshot` (the brief forbids it), and the other 711 manifest entries.

VERDICT: CONVERGED
