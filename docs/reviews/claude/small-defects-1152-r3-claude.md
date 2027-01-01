Reviewed head: 9eb6f84f6948c35fe91e9f13d4d76c89ff0227fe

Round 3, the Claude half. Scope: what came after `da02ddab6`. The ledger commands were run in scratch projects with a
scratch HOME, on a copy of this head's `scripts/`.

## Findings

**CL3-1 · MAJOR · `scripts/session-state.py`, `main`, the list `modes`, and the EXIT CODES part of the module docstring.**
Claim (A, and the added sentence "2 ... for two commands in one call"): no ledger command ends with exit 0 without doing
what was asked or saying that it did not, and two commands in one call are exit 2.
What is true: that holds only for two DIFFERENT commands. The same command given twice reaches `main` as one value, because
argparse keeps the last one, so `modes` counts one. The first is dropped without a word, with exit 0:

    ledger holds a and b
    $ session-state.py --set-after a 'PR #1' --set-after b 'PR #2'
    ledger: b now waits on PR #2
      exit 0; a still waits on nothing
    $ session-state.py --done a --done b
    ledger: removed b
      exit 0; a is still in the ledger

`--set-until a 03-03 --set-until b 04-04` changed only b, and `--add x ... --add y ...` stored only y, both with exit 0.
It is the defect of CL1-3, which the round 1 ruling describes as "Any two ledger commands in one call ... Now refused".
The input is a likely one: `check-stalled-work.py` prints one `--done <id>` for each entry, and a person who joins two of
them closes one. Master does the same, so nothing got looser. It is Major because a stated behaviour does not hold; the
harm is small (an entry that stays open).
Smallest fix: one argparse action for these flags that refuses a second occurrence with exit 2, and a case for
`--done a --done b` and `--set-after a ... --set-after b ...`.

**CL3-2 · MINOR · `scripts/session-state.py`, `main`, the handler around `thread_handoff`.**
Claim (A): what is printed about the entry's fate is true. With goal-tree.py missing, `--done a` prints
`ledger: removed a` and then `CANNOT RUN — ledger .../inflight.jsonl: [Errno 2] No such file ... goal-tree.py`, exit 2. The
entry IS closed, so the second line, which names the ledger as what could not be used, reads as if it were not. The
handler takes only `TreeUnreadable`. Older than this branch.
Smallest fix: catch `OSError` there too, with the same warning.

**CL3-3 · MINOR · `scripts/session-state.py`, `main`, `--self-test` beside a ledger command.**
Claim (A, B). `--done a --self-test` runs the suite, leaves `a` in the ledger and does not say so: `--self-test` returns
before `modes` is looked at. Smallest fix: count `--self-test` in the same refusal. Hardly anyone will type it.

## Held

- **A**, apart from the three findings. Each of `parse_features`, `current_slugs`, `resolve`, `parse_thread_line`,
  `read_threads_text` and `requests_by_goal` of check-features.py was made to end the program with 0. `--add` was exit 2
  every time, named the function and said "nothing was added", and the ledger did not change. `--set-after` was exit 2,
  "nothing was written", for `parse_thread_line`, the one of the six it reaches. `--done` closed the entry, warned
  "thread NOT CHECKED ... the entry is closed", and that is true. The same exits in goal-tree.py gave true messages. An exit or a syntax error while
  goal-tree.py loads is a traceback with exit 1: loud, and nothing was stored.
- **B.** Five pairs of different commands were each exit 2 and left the ledger's bytes as they were. A search of scripts/,
  .claude/, .agents/ and docs/ found no command line that gives two ledger commands in one call.
- **C.** `Malformed` is caught through the guard, patterns and constants pass, and the suite passes: 246/246 on Python 3.14
  and on 3.12. No other script calls this script's `_goal_tree` or `_check_features`.
- **D.** With the interpreter first on PATH as a link in a folder whose name holds a space, both quotes, `$` and a backtick:
  check-plan-gate-marker.py 129/129, mkt_isolate.py 112/112, check-explain-waves.py 521/521.
- **E.** The nine "backlog #1151" mutations: 9 measured, 0 not ok, each red through every case it names.
  `check-plan-code.py --anchors .` exit 0. `check-sweep-growth.py --base small-tools-joint` exit 0 (covered by the
  allowance). On Python 3.12 also check-plan-gate-marker.py 129/129 and mkt_isolate.py 112/112. In the fold itself no gate
  got looser. Two intended changes of the branches below this one let through what master refused; three flagged lines
  carry them, and they are answered as findings below.
- **F.** Every added sentence that I read is true, except the one in CL3-1.

## Not checked

- **E**, Linux: nothing was run on Linux. The changed code uses `shlex.quote`, `/bin/sh` and the standard library, and I
  saw nothing in it that is for macOS only; that is reading, not a run.
- **D**: check-explain-waves.py was not run on Python 3.12.
- **A**: an exit inside goal-tree.py was tried in `parse_threads`, in `parse_thread_line` and at its load, not in each of
  its functions.
- The flagged lines were judged by reading the diff against origin/master, not by a trial for each.

## Loosening answers

LOOSENING-CHECK 9b94b56218ba: not a loosening
LOOSENING-CHECK 7e2a18af52ac: finding: a port let go while the last try before the deadline timed out is now judged free, where master said it is still held (intended, backlog #1112)
LOOSENING-CHECK c103a75293a5: finding: a port let go while the last try before the deadline timed out is now judged free, where master said it is still held (intended, backlog #1112)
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
LOOSENING-CHECK 4783d88fb981: not a loosening
LOOSENING-CHECK e06ddb29387d: not a loosening
LOOSENING-CHECK 2d23b98a388e: not a loosening
LOOSENING-CHECK 63894ade3bc9: finding: a recorded plan is no longer refused for a malformed converged_plan line that holds its file name, when the only path in that line is another regular plan on origin/master (intended, backlog #1056)
LOOSENING-CHECK 97e88d3aecb0: not a loosening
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
LOOSENING-CHECK 90dff0d38df7: not a loosening
LOOSENING-CHECK 2b2328349bd1: not a loosening
LOOSENING-CHECK b5b7eec2b60d: not a loosening
LOOSENING-CHECK 3e5a30bba213: not a loosening
LOOSENING-CHECK f87c6e435367: not a loosening
LOOSENING-CHECK e559b3f3448c: not a loosening
LOOSENING-CHECK 998d005f01fb: not a loosening
LOOSENING-CHECK 2e09a20ae366: not a loosening
LOOSENING-CHECK 580e3de4af87: not a loosening
LOOSENING-CHECK 14d44e4c6dfc: not a loosening
LOOSENING-CHECK e4b4084cbf17: not a loosening
LOOSENING-CHECK ce250dbea0a4: not a loosening
LOOSENING-CHECK 76be1df6416f: not a loosening
LOOSENING-CHECK 2576240752c7: not a loosening
LOOSENING-CHECK 5af7fe68d334: not a loosening
LOOSENING-CHECK 4ed918f278c8: not a loosening
LOOSENING-CHECK 72971964cc68: not a loosening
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
