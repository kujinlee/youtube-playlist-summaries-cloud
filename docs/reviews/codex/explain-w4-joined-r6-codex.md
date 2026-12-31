<!-- codex-review: model=gpt-6.1-terra effort=high -->

No defect was established in the trials below. **The review is incomplete:** I did not verify every flagged path or every conventions-page statement, so the unanswered loosening checks must remain on HOLD.

## Held

**B, in part.** In a scratch copy, `HOME=<scratch>/home TMPDIR=<scratch> python3 <scratch>/tree/scripts/session-state.py --self-test` reported `221/221 self-test cases passed`. After wrapping one stand-in so it no longer declared its expected default-branch lookup, the same command reported the named lookup case as `FAIL` and `220/221 self-test cases passed`.

A targeted run of `_w4_words_cases` reported `baseline cases 23 failed 0`. Redirecting `w4_paste` to the first project produced exactly one failure, the new “pasted block runs in the project it is given” case: it got `(0, False, True)` instead of `(0, True, False)`.

**D.** The same targeted run with `-ec` changed to `-c` reported one failure: the case named in the mutation manifest. Its failing-first-command observation changed from `(1, ['no'])` to `(0, ['no'])`.

**A, in part.** `git show --format= --remerge-diff bb39f3c74` showed conflict resolutions in the spend log and decision log preserving both sides’ entries. A comparison of mutation names found 410 on the first parent, 409 on the second, and 409 at HEAD; both names absent from the first parent were the retired split-example mutations described in the Task 12 round 2 ruling. HEAD had no duplicate mutation names.

**C, in part.** In a scratch project made from the shipped subset, the conventions target reported `(True, 'a line for each of 13 inputs, and both examples run')`. Its pasted ledger command returned `0` and `ledger: added setup-note`; its snapshot print returned `0` and showed the setup-note thread declared in the ledger.

The scratch directory was deleted. `git status --short` produced no output.

## Not checked

**A.** I did not establish that every case runs exactly once or that every pin and mutation survives the join.

**B.** I did not independently verify the entire suite’s isolation or prove that all renamed functions preserve every case.

**C.** I did not try every command and quoted output in the document in one scratch project.

**D.** The targeted mutation trial ran the named case, but I did not run CI’s full sweep.

**E.** I did not finish reading every flagged path against master. The answers below cover only paths I checked; omitted IDs remain unanswered and must keep the merge on HOLD.

## Loosening answers
LOOSENING-CHECK 0d64286ecb18: not a loosening
LOOSENING-CHECK 0b4ac06911d5: not a loosening
LOOSENING-CHECK 891bfebe92bb: not a loosening
LOOSENING-CHECK ae301f0f8ae3: not a loosening
LOOSENING-CHECK b0d470a586a9: not a loosening
LOOSENING-CHECK bd7167c6099c: not a loosening
LOOSENING-CHECK 32f293323ffb: not a loosening
LOOSENING-CHECK 0555abcd03f0: not a loosening
LOOSENING-CHECK 8e8341dc64b2: not a loosening
LOOSENING-CHECK cf73899a6e33: not a loosening
LOOSENING-CHECK 12c47a19a0d1: not a loosening
LOOSENING-CHECK 08521a3c1a94: not a loosening
LOOSENING-CHECK bbeb6943b6a3: not a loosening
LOOSENING-CHECK 7ab1abd3f468: not a loosening
LOOSENING-CHECK d5cbdfaadbe6: not a loosening
VERDICT: NOT CONVERGED
