Reviewed head: 70483e8aa2bf279238c459dcd8fd4ec49e3e1c39

# land-1210b, round 1, Claude half

Base: `f80fc68e23863243087d78c2ad3923ed7cc776fc`. No High or Medium finding; one Low, in a backlog row.

## Findings

### CL1-L1 (Low, not a BLOCKER): row 919's heredoc form, as written, is already counted

- **Where:** `docs/backlog.md`, row 919, the fourth form under "Classified as no start by master's `classify`": "a heredoc
  with no command whose body holds `$(git push …)`".
- **Input:** text passed to `classify(..., resolve=False)` in `scripts/ci-capacity.py` (the file is the same as the base's).
  Nothing was run in a shell.

```
1 ['unread'] '<<EOF\n$(git push origin feat)\nEOF'
1 ['unread'] '<<EOF\nx $(git push origin feat)\nEOF\necho hi'
1 ['unread'] 'git status\n<<EOF\n$(git push origin feat)\nEOF'
0 []         'gh pr view 1\n<<EOF\n$(git push origin feat)\nEOF'
0 []         'gh pr checks 1; <<EOF\n$(git push origin feat)\nEOF'
```

- **What happens:** the heredoc alone is counted as a start (`unread`). In the spellings I tried, it is missed only when a
  `gh` read is in the same command. The round 1 Claude review on `fix-915-capacity-readonly` (its CL1-H2) says the same:
  the base admits it "with `gh pr view 7` as the last line".
- **Why it matters:** the row's FAILS IF is "one of the texts above is classified as no start". For this form the text
  above already passes, so a test written from the row would be green with the hole open.
- **Base:** the row is new here; the code's behaviour is the base's. **Caused by a previous fold:** no, there is none.
- **Fix:** write the form as "a heredoc with no command, beside a `gh` read: `gh pr view 1`, newline, `<<EOF` …".

The row's other six forms are right. All were classified as no start: the parameter default, the brace, `for PATH`, and the
three recorded texts for zsh `$=x`, zsh `always` and `awk -v $x`.

## The five attacks

1. **Lost, duplicated or returned code: none found.** `3a1aac50` and `f80fc68e` have identical trees, so the older start
   point of `fix-802-hung-suite-name` cannot bring old text back. I compared every path's blob in base, head and the three
   branches. Each path that one branch changed equals that branch's blob, except `docs/backlog.md`, which the landing edits.
   Only the two ledgers and `expected_mutations.py` were changed by more than one branch.
2. **Ledgers: right.** Both files start with the base's exact bytes, every row parses, and no row is repeated.
   `sweep-growth.jsonl` gains 6 rows (2 per branch) and `decision-log.jsonl` gains 3 (1 per branch). Nothing is missing, and
   no row came from elsewhere. `check-sweep-growth.py`: growth 266.6 s, allowance 269 s, exit 0.
3. **Pinned numbers: right.** Mutations, manifest = pin: goal-tree 737, brief-compose 183, check-selftest-counts 62,
   regen-pages 70. Cases, declared = run: 777, 313, 87, 133, all exit 0. All 8424 mutations in all manifests resolve: each
   edit's old text occurs exactly once.
4. **Interaction: right.** `--only goal-tree.py regen-pages.py brief-compose.py` exits 0, reports 3 of 104 suites by name,
   and printed `still running: goal-tree.py (30 s)`, which was the one suite left. A name given twice to `--only` runs
   once, exit 0, and does not reach the new `ValueError`.
5. **Backlog rows.** In the nine edited rows only the mark and the last cell changed.
   - 783: F1's bound is in `served_root` and the delivery contract; F2 and F3 are in the code with green cases (read, and the
     suite run).
   - 787, 900, 903, 907: for each I applied one mutation from the manifest, and the case it names went red.
   - 904: `None`, `{}`, `"x"` and `0` each read NOT READ in both groups; `[]` reads nothing.
   - 802: the heartbeat was seen in a real run; the killed-run case is green.
   - 849: the STRANDED check entered `check-stalled-work.py` in `0196e969` (PR #725, 2026-12-09), an ancestor of the head.
   - 901: the bound is in `regen-pages.py`, and the row stays open.
   - 916: reproduced. With the specs directory swapped for a dangling link before `living_documents`, the result is
     `([], [])`; the control returns the needs-you item.
   - 917: the cause is what the code does. The real `kill_group` on one `sleep` child raised `PermissionError(1, ...)`.
   - 918: both halves reproduced. The byte `0xff` in a newest page gives three red cases that name the seed fragment, exit 1.
     Without `components.json`: 308/308 passed and 4 NOT RUN, exit 4.

## What I ran

- The blob, ledger, count, anchor and backlog comparisons above, with `git` and Python.
- The four self-tests, and `check-selftest-counts.py --only` twice.
- Four mutations (one brief-compose, three goal-tree) and both row 918 inputs, in one scratch clone, since deleted.
- Exit 0: `check-docs`, `check-sweep-growth`, `gen-backlog-page --self-test` (254/254), `check-reference-namespace`,
  `check-fixture-variation`, `check-ratchet-contract`, `check-backlog-closure` (warn-only), `check-explainer-delivery`,
  `check-anchors`, `check-goal-status`.
- Exit 1, expected before this round is recorded: `check-review-rounds` (only the missing Claude half of this round) and
  `check-review-decision` (ROUND_OWED).

## Not run

- `check-guard-coverage.py`: no result. It had printed nothing after several minutes and I stopped it. Treat it as NOT RUN.
- The full 104-suite run, the mutation sweep beyond the four named, Linux, and any Python but this machine's `python3`.
- A real CI step-cap kill and a real 600 s suite limit.
- Row 919's forms in a real shell: classification only. Whether each one starts a run is from that branch's reviews.
- `docs/reviews/codex/land-1210b-r1-codex.md` was not opened.

VERDICT: CONVERGED
