<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

**CX2-1 — MAJOR — [goal-tree.py:694](scripts/goal-tree.py:694), `_subject_rows` and `plan_stale`.** The claim is that a merge named by a backlog row in its subject is not called unnamed. `_subject_rows("backlog #1-#51, #52")` returns `[1, 51, 52]`; a plan step naming backlog #25 therefore makes `plan_stale` report PR #9 as late when its subject is `backlog #1-#51, #52 (#9)`. The result has no NOT READ warning. The docstring promises each row in a range and does not disclose the 50-row limit or the backwards-range behavior. At `0c04217e0` the same subject returned `[1]`, so the input also failed there. **Fix:** read the whole range, or preserve an explicit unknown result and avoid asserting that no step names the merge when the range cannot be resolved; document any bound.

**CX2-2 — MAJOR — [goal-tree.py:4509](scripts/goal-tree.py:4509), `plan_minutes`.** The claim is that age is elapsed time. A plan stamped `2026-01-01 12:00` in Los Angeles and read at `2026-01-02 12:01` UTC is 16 h 01 m old. With the reader’s `TZ=UTC`, `plan_minutes` returns 1,441 minutes and calls it over 24 hours old. The stored stamp has no zone, so the reader interprets the earlier wall time in its own zone. The same input returned 1,441 minutes at `0c04217e0`. **Fix:** store an offset or instant with new stamps, and report uncertainty for legacy stamps when their zone cannot be established.

**CX2-3 — MINOR — [check-stalled-work.py:845](scripts/check-stalled-work.py:845), `agenda_item`.** The requested 300-character limit applies to each input field before the explanation is appended, rather than to the resulting note. A 400-character subject with an age produced an `Item.text` of 384 characters; even eight ordinary PR labels with an age produced 306. The long subject was cut before its merge timestamp, without a truncation marker. The 400-character input also produced 384 characters at `0c04217e0`. **Fix:** budget the complete rendered line, preserve the age and actionable ending, and explicitly count or mark omitted merge names.

**CX2-4 — MINOR — [check-stalled-work.py:827](scripts/check-stalled-work.py:827), `agenda_stale` tests and the removed #647 mutation.** The removed mutation held that the page’s “every step is done” line must not become a late-merge subject. I inserted a scratch-only fault that appends `every step is done` to `got["late"]` for a finished plan. A direct finished-plan probe returned `{'subject': 'every step is done'}`, yet the full hook self-test still passed **383/383**. Thus another remaining hook case does not hold that behavior. The old mutation explicitly targeted this fault, but I did not rerun it at `0c04217e0`. **Fix:** add a finished-plan hook case that asserts no subject, and a mutation that makes that case fail.

**CX2-5 — MINOR — [check-stalled-work.py:2389](scripts/check-stalled-work.py:2389), self-test comment; [check-stalled-work.json](scripts/mutations/check-stalled-work.json), age mutation.** The comment says the note is computed by `agenda_context`, but the code now calls `plan_stale`. The re-anchored mutation named “the plan’s age is not read off the STALE line” replaces the structured age expression with `None`; its run turned three age cases red because the age disappeared, not because rendered text was searched. At `0c04217e0`, the comment and mutation described the text-reading implementation. **Fix:** update the comment and mutation name to describe the structured fact and the fault actually introduced.

## Held

- **A:** The sampled timeline mutation for naming a planned merge reached its expected failure. The sampled missing-PR-number and young-history mutations also reached their expected failures. The accepted clock-change examples produced 1,381 minutes in spring and 1,500 in autumn in Los Angeles.
- **B:** A pre-merge-list snapshot produced NOT READ; a malformed merge list was rejected as a malformed agenda. In a direct probe, a thread name containing markup, quotes, a newline and the old marker phrase did not forge an age; the HTML escaped the markup. Missing and malformed `merged_reach` values were treated conservatively as an unknown history boundary.
- **C:** The short range `#996-#1002` expanded. A backwards range returned its endpoints, and `backlog #1-#51, #52` retained the following list member. `backlog #12, PR #60, #14` returned `[12]`; `issue #13` and `CVE #2024` were not mistaken for backlog rows. The documented bracketed-remark bound still leaves PR #675’s `#785` unread.
- **D:** Exactly 24 hours returned 1,440 minutes; a future plan returned no age. In UTC the corresponding spring and autumn local-date probes returned 1,441 and 1,440 minutes.
- **E:** With a local failing `gh` stub, three `--print` runs took 4.08–5.11 seconds at the base and 4.16–4.59 seconds at HEAD. Hook runs took 2.74–2.82 seconds at the base and 2.60–2.76 seconds at HEAD. These samples show no noticeable regression. Newlines in the tested note fields were flattened.
- **F:** Eight selected goal-tree mutations reached their named failing cases; three selected hook mutation runs also reached theirs. For two hook mutations, an instrumented runner found each named case exactly once. One of those mutations produced three failing cases in total.
- **G:** The #1096 row now distinguishes the page build clock from the `--print` and hook run clocks. The hook module text states the finished/expired exemption and the last-good-snapshot bound. The unmodified hook self-test passed 383/383.

## Not checked

- **A:** I did not independently rerun every accepted round-1 input. In particular, the complete original CL1-1 timeline fixture and every real subject from CL1-2 were not rerun as end-to-end page inputs.
- **B:** I did not exhaust every combination of `merges`, `late`, `age` and `unread`, or run a live page build for each one. The known raw newline in a thread name reaching the page was excluded as requested.
- **C:** I did not classify all real `origin/master` subjects. The reader also stops a row list at an intervening namespace, as in the `PR #60` probe above; whether a subsequent bare number was intended as a row cannot be inferred by this reader.
- **D:** Ambiguous legacy stamps in the repeated autumn hour and every possible time-zone transition were not exhaustively tested.
- **E:** The timings use a failing local `gh` stub, not a live service, and three samples per revision. They do not establish production latency under all repository states.
- **F:** The supplied runner only establishes that an expected failure appears; it does not establish that it is the sole failure. I recorded complete failure counts for the smaller hook sample, not all eight goal-tree mutations. The first mutation runner used the default temporary-directory setting for its self-test fixtures; subsequent runs set `TMPDIR` inside the scratch directory.
- **G:** I did not audit every historical comment and docstring. The incomplete scratch-copy test produced three unrelated fixture failures; the finished-plan mutation was repeated in a full local clone, where all 383 cases passed.

The scratch directory was deleted, and `git status --short` was empty.

## Loosening answers
LOOSENING-CHECK 85e573d6c7bc: not a loosening
LOOSENING-CHECK 916085b1adbb: not a loosening
LOOSENING-CHECK 122bb4997933: not a loosening
LOOSENING-CHECK fcf3ea2b71ce: not a loosening
LOOSENING-CHECK 47fce55ca973: not a loosening
LOOSENING-CHECK 7b6490eac0fa: not a loosening
LOOSENING-CHECK 1a65f5bb6619: not a loosening
LOOSENING-CHECK 4fc77331712a: not a loosening
LOOSENING-CHECK 9b3787aa5bba: not a loosening
LOOSENING-CHECK ec80da220f32: not a loosening
LOOSENING-CHECK b3487060ba5c: not a loosening
LOOSENING-CHECK f99388d04682: not a loosening
LOOSENING-CHECK 783b71b00cdc: not a loosening
LOOSENING-CHECK 72e913360d2f: not a loosening
LOOSENING-CHECK 15e86fdd433e: not a loosening
VERDICT: NOT CONVERGED
