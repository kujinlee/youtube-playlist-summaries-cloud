<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX4-1 — Major — [scripts/session-state.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-tools-joint/scripts/session-state.py:3204) — claim B.** A failure during the `--add` note can still end the command silently with exit 0. I injected one `raise SystemExit(0)` at the start of `check-features.py`’s `requests_by_goal` in a scratch project, then ran:

```text
$ python3 scripts/session-state.py --add trial work done --goal product --thread 'fix · PR #9 · x' --after none --done-when none
$ printf 'exit=%s ledger=' "$?"; test -f .claude/inflight.jsonl && echo present || echo absent
exit=0 ledger=absent
```

The note is evaluated before the write, so nothing is stored, but `SystemExit` from the called parser is not caught. The smallest fix is to convert `SystemExit` from the note’s parser calls into a nonzero `CANNOT RUN` result, and add a case that injects this failure.

## Held

- **A:** `--anchors .` exited 0 for 127 manifests and 11,943 entries, with 82 names explicitly **NOT CHECKED** whole. Direct calls using a built name refused my cut, lengthened, missing-middle, and exchanged-fixed-part examples. The code only counts a later placement when it accounts for the whole name.
- **B:** The add note describes the missing placement under the goal; the done warning concerns the thread after the ledger entry is removed. The injected failure stored nothing, although it exposed CX4-1.
- **C:** A line-based comparison of each merge against both parents found zero candidate losses. A backlog row comparison found no row reverted to its common-ancestor text, and a duplicate-ID scan found none.
- **D:** `check-plan-code.py --anchors .` and `check-sweep-growth.py` exited 0. The anchor check also compared every manifest count with its pin. The changed suites passed: check-plan-code 811/811, check-rm-backup 194/194, explainer-serve 578/578, gen-backlog-page 358/358, regen-pages 177/177, session-state 239/239, and transcript_browser 160/160. The wave checker rejected the requested `--self-test=a` and `=b` syntax; its supported `--self-test --part rules` and `--part wave3` passed 144/144 and 177/177.
- **E:** The flagged changes were read against `origin/master`; the specific paths that now accept behavior master’s checks refused are identified in the required answers below.
- **F:** I read all nine requested rows against the relevant changes and the supplied rulings. The tested results above support the current suite and pin figures.

## Not checked

- **A:** I did not execute every suite in the repository or collect every dynamically printed case name. The anchor check’s 82 partially checked names remain a limit.
- **B:** I did not build a goal-tree page in the worktree. The failure trial used one injected failure in a scratch project.
- **C:** The merge audit compared lines and row text mechanically; it is not a semantic proof that every independently changed line was combined correctly.
- **D:** I did not run the mutation sweep or independently execute every mutation. The requested anchor and growth checks passed.
- **E:** I did not prove exhaustively that every gate outside the flagged paths is at least as strict as master.
- **F:** I did not independently reproduce the historical Linux and Git-version measurements in rows 1058 and 1144, or every historical measurement in the other rows.

## Loosening answers
LOOSENING-CHECK 7e2a18af52ac: finding: a connection attempt begun before the deadline may finish after it and be followed by a refused connection that reports the port free
LOOSENING-CHECK c103a75293a5: finding: a connection attempt begun before the deadline may finish after it and be followed by a refused connection that reports the port free
LOOSENING-CHECK 803d567fca3c: not a loosening
LOOSENING-CHECK b36a1f0a1355: not a loosening
LOOSENING-CHECK e5ecf4e76db5: not a loosening
LOOSENING-CHECK eede1648282d: not a loosening
LOOSENING-CHECK 398b0b471546: not a loosening
LOOSENING-CHECK 42bf7238ec44: not a loosening
LOOSENING-CHECK ac8f2fd732db: not a loosening
LOOSENING-CHECK 38f18a1ca658: not a loosening
LOOSENING-CHECK a8c57e4037ec: not a loosening
LOOSENING-CHECK 5d0b8067a3b0: not a loosening
LOOSENING-CHECK e8ded4f0afe2: not a loosening
LOOSENING-CHECK aa174ebfd141: not a loosening
LOOSENING-CHECK f147366b062d: not a loosening
LOOSENING-CHECK 9fa50bc4c0f4: not a loosening
LOOSENING-CHECK 5a626b4f26a2: not a loosening
LOOSENING-CHECK d319fb1371c8: not a loosening
LOOSENING-CHECK 4783d88fb981: finding: a finished plan can pass beside a malformed record that names a different existing plan with the same filename
LOOSENING-CHECK e06ddb29387d: finding: a finished plan can pass beside a malformed record that names a different existing plan with the same filename
LOOSENING-CHECK 2d23b98a388e: finding: a finished plan can pass beside a malformed record that names a different existing plan with the same filename
LOOSENING-CHECK 63894ade3bc9: finding: a finished plan can pass beside a malformed record that names a different existing plan with the same filename
LOOSENING-CHECK 6e6e6be7d0b2: not a loosening
LOOSENING-CHECK 217a44539ad8: not a loosening
LOOSENING-CHECK ffcd4421c7b7: not a loosening
LOOSENING-CHECK 1b3a1c3b0f62: not a loosening
LOOSENING-CHECK 5c8228e8ab34: not a loosening
LOOSENING-CHECK 14643cf163d1: not a loosening
LOOSENING-CHECK 4af73b922b10: not a loosening
LOOSENING-CHECK 18528eee3a6c: not a loosening
LOOSENING-CHECK f0483b0cc088: not a loosening
LOOSENING-CHECK 4cd40a6d1e7f: not a loosening
LOOSENING-CHECK 54285fe31f17: not a loosening
LOOSENING-CHECK 7fc114051fdb: not a loosening
LOOSENING-CHECK 32f7d32bd41f: not a loosening
LOOSENING-CHECK 2282d0a59056: not a loosening
LOOSENING-CHECK a9e48f41e646: not a loosening
LOOSENING-CHECK c3ce8150506a: not a loosening
LOOSENING-CHECK f7ce2083a59f: not a loosening
LOOSENING-CHECK 2b2328349bd1: finding: the self-test accepts no queue advice when an older failed run and a newer successful run of the same head disagree
LOOSENING-CHECK b5b7eec2b60d: finding: the self-test accepts no queue advice when an older failed run and a newer successful run of the same head disagree
LOOSENING-CHECK 3e5a30bba213: finding: the self-test accepts no queue advice when an older failed run and a newer successful run of the same head disagree
LOOSENING-CHECK f87c6e435367: finding: the self-test accepts no queue advice when an older failed run and a newer successful run of the same head disagree
LOOSENING-CHECK e559b3f3448c: finding: the self-test accepts no queue advice when an older failed run and a newer successful run of the same head disagree
LOOSENING-CHECK 998d005f01fb: finding: the self-test accepts no queue advice when an older failed run and a newer successful run of the same head disagree
LOOSENING-CHECK 2e09a20ae366: finding: the self-test accepts no queue advice when an older failed run and a newer successful run of the same head disagree
LOOSENING-CHECK 580e3de4af87: finding: the self-test accepts no queue advice when an older failed run and a newer successful run of the same head disagree
LOOSENING-CHECK 14d44e4c6dfc: finding: the self-test accepts no queue advice when an older failed run and a newer successful run of the same head disagree
LOOSENING-CHECK e4b4084cbf17: finding: the signal case passes in a folder with a space where master’s unquoted stand-in failed
LOOSENING-CHECK ce250dbea0a4: not a loosening
LOOSENING-CHECK 76be1df6416f: not a loosening
LOOSENING-CHECK 2576240752c7: not a loosening
LOOSENING-CHECK 5af7fe68d334: not a loosening
LOOSENING-CHECK 4ed918f278c8: not a loosening
LOOSENING-CHECK 72971964cc68: finding: the signal case passes in a folder with a space where master’s unquoted stand-in failed
LOOSENING-CHECK 85755010fdd8: not a loosening
LOOSENING-CHECK a526bae962be: not a loosening
LOOSENING-CHECK 130a81534a83: not a loosening
LOOSENING-CHECK 172e61c2d356: not a loosening
LOOSENING-CHECK 7fecaf926958: not a loosening
LOOSENING-CHECK 339cff510ed9: not a loosening
LOOSENING-CHECK c9601067c4d3: not a loosening
LOOSENING-CHECK d09c57408835: not a loosening
LOOSENING-CHECK 85ea836f693e: not a loosening
LOOSENING-CHECK 02e2b0e25f77: not a loosening
LOOSENING-CHECK 1c2aa8119a20: not a loosening
LOOSENING-CHECK 1cedf31d87b5: not a loosening
LOOSENING-CHECK 64c448f538ee: not a loosening
LOOSENING-CHECK 4e9c024e07d4: not a loosening
LOOSENING-CHECK b23c130806ca: not a loosening
LOOSENING-CHECK a948ddf68e3f: not a loosening
LOOSENING-CHECK 87a9bdbf8201: not a loosening
LOOSENING-CHECK e1de25cc33d8: not a loosening
LOOSENING-CHECK df718fc310c1: not a loosening
LOOSENING-CHECK 81c5ecd32323: not a loosening
VERDICT: NOT CONVERGED
