<!-- codex-review: model=gpt-6.1-terra effort=high -->

CX1-1 — **Major**, [session-state.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-tools-joint/scripts/session-state.py:3084). Claim C says no thread the page leaves off is stored. A current feature node can be absent from `goal-threads.md`; `--add` accepts it, but the page cannot hang its thread. In a scratch project with feature nodes `g` and `h` and only `g` declared in the threads file, the trial ran `ss.main(... --goal h --thread 'side · PR #2 · y' ...)` followed by `goal-tree.py`’s `ledger_threads`:

```text
ledger: added try
exit: 0 stored: [('h', 'side · PR #2 · y')]
page threads: [('g', ['fix · PR #1'])]
page problems: ["entry try: goal 'h' is not declared in docs/goal-threads.md"]
```

The page reports the omission, but the thread is left off. The smallest fix for the stated claim is to check that the goal is declared in the tracked threads file before storing the entry.

CX1-2 — **Major**, [check-features.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-tools-joint/scripts/check-features.py:644). Claim B says every bad line is named. A reference with 4,301 digits reaches Python’s integer conversion limit and aborts the entire check without its threads-file line number. I appended `- fix · PR #` followed by 4,301 nines and ` · x` to the scratch copy, then ran `HOME=<scratch>/home python3 <scratch>/head/scripts/check-features.py --goal-tree`:

```text
exit: 1
  File ".../scripts/check-features.py", line 690, in parse_goals
    t, bad = parse_thread_line(line)
  File ".../scripts/check-features.py", line 644, in parse_thread_line
    "refs": [[k, int(n)] for k, n in ...],
ValueError: Exceeds the limit (4300 digits) for integer string conversion: value has 4301 digits
```

Subsequent bad lines are not examined. Catch the conversion failure in the parser and return a problem that `parse_goals` can attach to the line.

CX1-3 — **Major**, [session-state.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-tools-joint/scripts/session-state.py:400). Claim C asks for the documented exit code on refusal and for the behavior when the parser script cannot load. In the scratch project I replaced `scripts/check-features.py` with `raise SystemExit(0)`, then ran:

```text
HOME=<scratch>/home python3 scripts/session-state.py --add bad work done \
  --goal g --thread 'fix · PR #7 · x' --after none --done-when none
exit: 0
ids: ['try']
```

Nothing was added, but the command says nothing and exits successfully. Catch `SystemExit` from the loader and turn it into a named `CANNOT RUN` with exit 2.

## Held

- **A:** With the same live threads file in each scratch copy, the base and HEAD readers produced identical results for it and 6,000 generated damaged texts: `live plus 6000 damaged: identical`. This sample did not prove equivalence for every possible text.
- **B:** The shared parser and the quick check’s call to it were inspected. A no-goal file is expressly allowed by the `parse_goals` docstring; the command’s top-level docstring and normal success output do not call out that exception. The large-number counterexample above limits the “every bad line” claim.
- **C:** The scratch ledger trial and loader-failure trial are above. The prior ruling’s declined duplicate-claim case is not repeated.
- **D:** `gh run view 53080945393 --job 164370460736 --log` showed `python3 scripts/mkt_isolate.py --self-test` and `112/112 self-test cases passed`. The job metadata identifies the successful step as `mkt_isolate self-test`.
- **E:** The changed `refs_problem` implementation and its stated bounds were inspected. The prior ruling’s declined symbolic-ref finding is not repeated.
- **F:** The changed manifests, count pins, growth rows and goal-thread additions were inspected in the diff; this was not a complete mutation-by-mutation run.
- **G:** The relevant row and changed parser and loader docstrings were read. CX1-1 through CX1-3 qualify the requested behavior.
- **H:** The answers below compare the flagged paths with master. Two base-branch changes intentionally admit cases master refused: a port released during a timed-out connection attempt, and a malformed record naming another existing plan with the same basename. Scratch comparisons returned `master True / head False` for the former and a master refusal / `head []` for the latter.

## Not checked

- **A:** Exhaustive equivalence over all threads files.
- **B:** A complete CLI trial of every malformed form and a fresh installation containing only explain wave 3. The scratch self-test reported `160/160` with six repository-specific cases NOT RUN because that copy lacked the marketplace marker.
- **C:** Every possible parser-load exception and every caller’s runtime behavior.
- **D:** The two container runs and their control mutation; I did not independently run Linux Python 3.12 and 3.14 here.
- **E:** A real old-git page build in this round, and an exhaustive search for further old-git blind spots.
- **F:** Whether every moved mutation occurs exactly once and dies through its named case, and whether every new case goes red for its stated reason.
- **G:** Every changed comment and docstring, and a complete loss-or-duplication audit of every join artifact.
- **H:** Exhaustive execution of every flagged failure path. The base branch’s changes are outside this review’s subject; the explicit master comparisons above are included to answer the flagged lines.

## Loosening answers
LOOSENING-CHECK 7e2a18af52ac: finding: a port released while the preceding connection attempt timed out now passes teardown
LOOSENING-CHECK c103a75293a5: finding: a port released while the preceding connection attempt timed out now passes teardown
LOOSENING-CHECK f147366b062d: not a loosening
LOOSENING-CHECK 9fa50bc4c0f4: not a loosening
LOOSENING-CHECK 5a626b4f26a2: not a loosening
LOOSENING-CHECK d319fb1371c8: not a loosening
LOOSENING-CHECK 4783d88fb981: finding: a malformed record naming another existing plan with the same basename no longer blocks the recorded plan
LOOSENING-CHECK e06ddb29387d: finding: a malformed record naming another existing plan with the same basename no longer blocks the recorded plan
LOOSENING-CHECK 2d23b98a388e: finding: a malformed record naming another existing plan with the same basename no longer blocks the recorded plan
LOOSENING-CHECK 63894ade3bc9: finding: a malformed record naming another existing plan with the same basename no longer blocks the recorded plan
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
LOOSENING-CHECK 2b2328349bd1: not a loosening
LOOSENING-CHECK b5b7eec2b60d: not a loosening
LOOSENING-CHECK 3e5a30bba213: not a loosening
LOOSENING-CHECK f87c6e435367: not a loosening
LOOSENING-CHECK e559b3f3448c: not a loosening
LOOSENING-CHECK 998d005f01fb: not a loosening
LOOSENING-CHECK 2e09a20ae366: not a loosening
LOOSENING-CHECK 580e3de4af87: not a loosening
LOOSENING-CHECK 14d44e4c6dfc: not a loosening
LOOSENING-CHECK ce250dbea0a4: not a loosening
LOOSENING-CHECK 76be1df6416f: not a loosening
LOOSENING-CHECK 2576240752c7: not a loosening
LOOSENING-CHECK 5af7fe68d334: not a loosening
LOOSENING-CHECK 4ed918f278c8: not a loosening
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
VERDICT: NOT CONVERGED
