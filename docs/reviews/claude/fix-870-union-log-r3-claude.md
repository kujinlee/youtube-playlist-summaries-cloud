Reviewed head: a0f1046b2cbf650cccdc7226614544a8bc9a5fe2

# Round 3 — `fix-870-union-log` — Claude half (adversarial)

Subject: `scripts/check-review-recorded.py`: `APPEND_ONLY_LOGS`, `log_lines_explained`, `_blob_lines`, `_log_side`.
I tried to refute the round 2 fold (a0f1046b). I found no fail-open in the subject. There are two LOW notes on
bounds the fold leaves unstated, and one pre-existing MEDIUM outside the fold. The MEDIUM should be filed, not fixed here.

## What was run

- `python3 scripts/check-review-recorded.py --self-test`: **320/320 passed** (about 24 s).
- **Mutations, hand-applied in copies of `scripts/` under the scratchpad, outside the worktree.** Control: the copy runs
  outside a git repository, so three cases fail for that reason alone, on the unmutated copy too: the gate-dir
  derivation and the two `merge-delta r4 BLOCKER` CLI cases. They are 317/320 on the control and are left out below.

| Mutant | Edit | Named case red? | Other kills |
|---|---|---|---|
| r2 new #1 (manifest) | `added_seen = not (now - onto) - seen` | **yes**: `#870 r2 CX-B1` (pure) | the real-git `#870 r2 CX-B1` too |
| r2 new #2 (manifest) | `splitlines(keepends=True)` → `splitlines()` | **yes**: `#870 r2 CX-L1 … LF -> CRLF` | the dropped-final-newline case too |
| r1, re-anchored | `return added_seen and not onto - now` → `return not onto - now` | **yes**: `#870 r1 B1 …` | 13 more |
| r1, re-anchored | `Counter(set(...keepends=True))` | **yes**: `#870 r1 B1 F1, real git` | F2 and r2 CX-B1, real git |
| extra (mine) | `seen[x] >= n - onto[x]`, a per-line form of the old rule | yes, both CX-B1 cases | — |
| extra (mine) | guard `n > onto[x]` → `n >= onto[x]` | yes, 4 cases, including the reorder bound and the FAILS IF case | — |
| extra (mine) | `seen[x] + 1 >= n` | yes, 12 cases | — |

All four manifest mutations die on their named case. Neither new mutation survives.

## The four probes from round 2, run end to end through the CLI

For these probes I built a harness in the scratchpad. It makes a fresh repository from `git archive HEAD`, keeping
`scripts/` and `.github/`. It writes a schema-3 verdict whose `head` is the round's commit, plus a review document, and
runs `check-review-recorded.py --base <ref>` from inside that repository. Control (PR #714's shape):
1. Branch row `B`, then the round.
2. Master appends `C`.
3. A union-resolved merge.

Result: rc 0, `ok — the final tree was in the tree handed to probe-r1-codex.verdict.json`. A row appended after the
round gives rc 1, and the output names `scripts/sweep-growth.jsonl`.

1. **Shallow clone.** `git clone --depth 1` of the branch, plus `master` fetched at depth 1: **rc 2**, `CANNOT RUN —
   shallow clone; the diff would be confidently short.` (`changed_paths`). **Unrelated history**: `--base` pointed at
   an orphan branch, **rc 2**, `CANNOT RUN — cannot resolve a merge base with 'other'`. Both refuse before
   `_log_side` runs. If that refusal were removed, `merge_onto` → `None` → `mb = None` → `log_lines_explained` returns
   False, so the log stays charged. This is a second lock, and it fails closed.
2. **Stale `--base`.** `--base master~1`, which is older than master's merged row `C`:
   - The union-merge-only control is now **rc 1**, with the log charged. Master's `C` is absent from the stale `onto`,
     so it counts as branch-added and unseen.
   - A dup-`A` after the round is **rc 1** under both the stale and the real base.

   A stale base only shrinks `onto`. That makes clause 1 stricter. Clause 2 gets weaker only for rows the stale base
   never held. **Fail-closed**: a stale base produces a spurious charge, never a clear.
3. **An added log with no merge-base copy.**
   - The branch creates `scripts/sweep-growth.jsonl`, and the round sees it: rc 0. The log is unchanged since the
     round, so it is never a candidate, which is correct.
   - The same after merging master, which touched another file: rc 0.
   - The branch appends a row after the round: **rc 1**, log charged (`{onto}:{p}` unreadable → `None` → charged).
     This matches the stated rule: "A log the merge base lacks therefore charges."
4. **Byte identity outside `APPEND_ONLY_LOGS` is still enforced.**
   - `scripts/rows.jsonl`, with the same history as the log, is charged in every real-git `#870` case of the self-test.
   - End to end: a `scripts/rows.jsonl` added after the round gives **rc 1**.
   - `other/sweep-growth.jsonl` and `scripts/sub/sweep-growth.jsonl` added after the round give **rc 1**, and both are
     named. Membership is the exact path tuple; `_log_side` skips everything else (`if p not in APPEND_ONLY_LOGS:
     continue`), and `round_tail`'s `same()` short-circuits only for `p in logs`.

## The consumer: `A\n` vs `A\r\n`

`check-sweep-growth.py` charges at a COARSER grain than this gate: `parse_ledger` (`splitlines()`, blank lines
skipped) then `_key` (`json.dumps(row, sort_keys=True)`), so line endings, whitespace, key order and blank lines all
fall away. The question is whether a row can clear this gate while the consumer charges it as a row the round did
not see.

- **Argument.** Suppose the gate clears. Clause 1 together with clause 3 (`seen ⊆ now`) gives `now[x] == seen[x]` for
  every raw line that grew. Clause 2 gives `now[x] == onto[x]` for every raw line that did not grow. So HEAD's log,
  line by line, is made only of the merge base's copies and the round's copies. Any projection to a coarser key
  keeps that. The consumer's `h - b` per key is therefore at most what the round saw of that key.
- **Fuzzed, against the real `log_lines_explained`.** 200,000 random triples over an alphabet with LF, CRLF and
  no-EOL variants, a whitespace variant and a blank line, projected by a model of `_key`. The gate cleared 6,198 of
  them; in **0** did the consumer charge a key more often than the round saw it, or report a base row missing.
- **Every disagreement runs the other way.** A CRLF flip, a dropped final newline, a whitespace or key-order edit, or
  an inserted blank line is charged here and invisible to the consumer. The cost is a spurious charge, never a pass.

## Findings

### MEDIUM M1: a branch that merges master and then reverts master's change back to the reviewed bytes clears this gate. Not caused by the r2 fix (pre-existing, general).

- **Where.** `scripts/check-review-recorded.py:852` `tail_candidates`, the intersection with `changed_since(head)`.
  It makes the docstring claim at `:974`, "2. `onto` is within `now` — no master row was deleted (r1 Claude M1)",
  unenforced in one shape.
- **Fixture A (log, end to end, `p2d`).**
  1. The round sees `A,B`.
  2. Master appends `C`.
  3. The branch merges (`A,B,C`).
  4. The branch then deletes `C` (`A,B`).

  CLI **rc 0**, `ok — the final tree was in the tree handed to probe-r1-codex.verdict.json`, under the real base and
  the stale base alike. HEAD's log is byte-identical to the round's, so `changed_since` drops it and clause 2 is never
  asked. (The self-test's F3 deletes only `C` of `C,D`, so the file differs from the round's view and the clause does
  fire. This shape is the one where the deletion lands exactly on the reviewed bytes.)
- **Fixture B (code, end to end, `p5`).** Master changes `scripts/foo.py` (`a=1` → `a=2`). The branch merges, then
  restores `a=1`, the bytes the round saw. CLI **rc 0**, while `git diff master HEAD -- scripts/foo.py` shows the
  revert.
- **Why MEDIUM and not higher.** For the log, the consumer catches it independently: `check-sweep-growth.py:280`
  `missing = b - h` refuses a base row missing at HEAD. For code, the round did read those exact bytes. What nobody
  reviewed is the revert of master's change, which is the composition gap `master_explains` already states as a
  bound for files both sides touched.
- **Disposition.** FILE as its own backlog row, about the gate as a whole rather than #870. Optionally, narrow the
  `:974` wording to "no master row was deleted *among the lines a candidate log holds*". Do not fix it in this branch.

### LOW L1: an identical row appended by BOTH master and the branch is now charged. Caused by the r2 fix (`+    added_seen = all(seen[x] >= n for x, n in now.items() if n > onto[x])`, `:987`).

- **Fixture (pure).** `log_lines_explained(L("A\n"), L("A\nA\n"), L("A\n"))` returns False. The round saw the
  branch's own `A`; master independently appended a byte-identical `A`; the merge holds both. Under 1cb408a2 this
  cleared.
- **Why this is not a defect.** The three multisets are identical to R2-CX-B1's fixture, where the round's `A` was
  master's. No rule over `(seen, now, onto)` can tell the two apart, so failing closed is the only safe answer. The
  extra information would be the round's own fork point, `merge-base(head, base)`. Real rows carry a date, a subject
  and a reason, so a byte-identical pair is unlikely.
- **Disposition.** Accept as a bound. Optionally add one sentence to the `log_lines_explained` STATED BOUND naming it.

### LOW L2: a round that saw a log with no final newline is charged by any later merge that appends. Caused by the r2 fix (`+    return collections.Counter(blob.stdout.splitlines(keepends=True))`, `:1328`).

- **Fixture (pure).** `log_lines_explained(L("A\nB"), L("A\nB\nC\n"), L("A\nC\n"))` returns False. Resolving the
  merge has to turn the round's `B` into `B\n`, so clause 3 (`seen - now`) fires. Under 1cb408a2 this cleared.
- **Why this is not a defect.** It follows directly from the binding R2-CX-L1 decision ("`A\n`, `A\r\n` and `A` are
  three different rows"). It fails closed, and it needs a ledger written without a trailing newline.
- **Disposition.** Accept. Optionally mention it beside the keepends note in `_blob_lines`.

## Thrashing check

- **M1** is not caused by a0f1046b. It reproduces for a non-log file, which `APPEND_ONLY_LOGS` never touches, so it
  belongs to `tail_candidates`, which predates #870.
- **L1 and L2** are literally downstream of a0f1046b's two lines, quoted above. Neither is a defect: both are
  fail-closed consequences that the round 2 decision itself mandated. L1's input is the R2-CX-B1 fixture byte for
  byte, and L2 is the R2-CX-L1 rule as written. Neither asks for a code change. I do not count them as "findings
  caused by the previous round's fix" in the thrashing sense, because nothing in the fold needs undoing or repairing.
- **Phase 6 is not armed by this half.**
- **The round 2 fold holds:**
  - Both mutations die.
  - All four probes fail closed or behave as stated.
  - There is no fail-open between the gate and its consumer.

VERDICT: CONVERGED
