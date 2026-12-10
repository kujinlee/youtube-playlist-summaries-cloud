Reviewed head: 74ecd9c4351c5799a615a21063f567be0afdff04

# fix-816-902-goal-tree, round 1, Claude half

Scope: `git diff 5ff9c7ac398f6f383d461bb8c6ef94c84367e764..74ecd9c43` only. The Codex half was not read.

## Result

No High and no Medium finding. Two Low findings, neither a BLOCKER.

## Findings

### CL1-L1 (Low) — two running PRs that a waiting thread names together are one line, and the second thread's purpose is lost

- BLOCKER: no. Caused by this branch: no; the join rule is older ("r2 Codex M1"). The base shows this input worse: all Owed.
- Where: `scripts/goal-tree.py`, `agenda_now_items` (`label=runs[0]["label"]`, `what=next(...)`).
- Input: one goal, three threads. `PR #901` runs, "speed up the nightly sweep". `PR #902` runs, "repair the login redirect".
  `backlog #11` resolves to both PRs and waits on the owner.
- Seen: one Running line led by `PR #901`, recap "1 running and 0 owed". PR #902 appears only in its CI phrase, and "repair the
  login redirect" is nowhere under Running now. In a snapshot without `open_ci` (an old one), PR #902 is absent from the list.
  Without the `backlog #11` thread, the same page says "2 running" and shows both lines.
- Base: "0 running and 1 owed", PR #902 not shown. With the wait removed from `backlog #11`, base and head agree (one line).
- Expected: a thread that only waits need not join two pieces of work that run separately; or the line names every running thread.
- Fix: name each further running thread of the item on its line, as `_held_html` does for the waiting ones. Optional; it can be filed.
- Population: 26 of the 569 logged snapshots now have a `held` item. In none of them is a PR missing from the lead thread.

### CL1-L2 (Low) — an existing case finds the QUIET node line by the first `<p class="quiet">` of the page, which NEEDS YOU can now emit first

- BLOCKER: no. Caused by this branch: yes. It concerns the test only; the page is right.
- Where: `scripts/goal-tree.py:7401-7410` (`_wq`, `_pq`), against the new `<p class="quiet">` at line 3954.
- Input: the mutation "backlog #902: an empty group NOT READ is said quietly", run three times.
- Seen: it reds its own case for the stated reason, and also "a quiet node is listed by name", because that helper then reads the
  NEEDS YOU line in place of the QUIET line. The case is green today only because its fixture has no list of needs.
- Fix: search for `<p class="quiet">QUIET`, or give the new line a second class.

## What I tried to refute, and could not

- PRs in both lists, doubled, or in the wrong list; waits lost, doubled or not named on the running line; results that depend on
  order. 40,000 random inputs (1-5 threads, up to 4 PRs, rows resolving to 0-3 PRs, repeated labels, several goals): zero of each.
- Old snapshots: 569 logged snapshots through base and head. `agenda_html` succeeds on all. `needs_html` and `needs_lines` fail on
  one very old snapshot (a merged entry with no `text`), with the same KeyError at the base. No PR is in both lists.
- Reasons on a held thread: open, done and abandoned prerequisites, a passed date, an unreadable date and a thread with no purpose
  are all said. A worktree that is gone is not repeated there, but stays in the item's own `builds`.
- Escaping: `<` in the goal, purpose and wait is escaped in `_held_html`, and shows as text on the rendered page.
- NEEDS YOU: `quiet` is true only for an empty group outside `unread`; a missing or non-list `needs` puts both groups in `unread`.
  The text output is the same as the base on the logged snapshots compared.
- The three rewritten cases: the wait is still asserted on the item, the both-wait input is still asserted Owed, and the no-PR case
  (owner 11-05 15:45) is untouched and bound by its own mutation. No protection that the new ruling keeps was dropped.
- Consumers: `check-page-types.py` and `check-stalled-work.py` call these functions but do not unpack the changed tuple. The session
  block goes through `agenda_now_items` and skips a running item, as the new case states.
- Rendered page, light and dark: the empty read group is a small grey line (12.8 px, `--ink-faint`) under the bright heading of the
  other group; the waiting thread is amber text with its links.
- The flagged line in `scripts/goal-tree.py` is not in this commit. It is a test fixture's message that gained `<b>` so the escaping
  case can fail; it still raises.

## What I ran

- `python3 scripts/goal-tree.py --self-test`: 781/781.
- The 11 new mutations and the 3 re-bound ones, each applied to a scratch copy with the full self-test: all red, each through the case it names. The
  unmutated control was green.
- The random test, the replay of the main checkout's log (read only), the CL1-L1 comparison of base and head, the held-reason probe.
- `goal-tree.py --page --out <scratch>` in the scratch copy, over an altered 2026-12-04 08:39 snapshot, viewed in a browser on an
  ephemeral port in both themes.
- `check-sweep-growth.py`, `check-reference-namespace.py`, `check-docs.py`, `check-ratchet-contract.py`,
  `check-fixture-variation.py`: exit 0.
  `check-page-types.py --self-test`: 64/64.

## Not run

- The 734 other mutations of `scripts/goal-tree.py`.
- `check-selftest-counts.py` (stopped, over 4 minutes without a result), and `check-stalled-work.py --self-test`.
- `goal-tree.py --snapshot`, `--record-agenda`, and any live GitHub read.

## Loosening answers

LOOSENING-CHECK 899175edf2d9: not a loosening

VERDICT: CONVERGED
