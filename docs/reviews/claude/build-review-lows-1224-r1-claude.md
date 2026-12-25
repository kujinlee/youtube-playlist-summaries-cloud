Reviewed head: c1d021ea7dd82bbde578e0931519955eafacc87f

# Claude half, round 1: six review-tool fixes (backlog #934, #930, #932, #908, #884, #885)

Scope: `git diff 153bf780c HEAD`. No finding is above MINOR.

## Suites

Each run with `--self-test` and HOME set to a temporary folder, from the worktree:

| Suite | Result |
|---|---|
| check-decision-scheme | 284/284, rc 0 |
| check-publishability | 193/193, rc 0 |
| batch-ci | 252/252, rc 0 |
| codex-review | 248/248, rc 0 |
| agent-watchdog | 170/170, rc 0 |
| check-review-recorded | 366/366, rc 0 |

`check-plan-code.py --anchors .`: every anchor resolves exactly once (122 manifests, 10073 entries).

## Findings

### CL-1 (MINOR): the `sweep_beats` docstring now contradicts itself

- File and symbol: `scripts/agent-watchdog.py`, `sweep_beats`.
- Input: a dead pair `77.json`, `.77.json.tmp`, `77.lock` where `os.unlink` fails on `77.json` only.
- What happens: the temp file and the lock go, and `77.json` stays. The next call returns 0 and leaves it. The new
  sentence says so and points to Bounds. Bounds still says a heartbeat with no lock "is not swept (no watchdog leaves
  one: the lock is taken before the first write and unlinked after the json)". A sweep is run by a watchdog, so one does.
- What should happen: the Bounds line names the exception, a sweep whose json unlink failed.
- Evidence: each unlink failed in turn on a scratch folder. json fails: `['77.json']` left, next call sweeps nothing.
  Temp file fails: `['.77.json.tmp']` left, next call sweeps nothing. Lock fails: `['77.lock']` left, next call removes it.
- FIX-INDUCED: no

### CL-2 (MINOR): the refresh advice states something nothing measured

- File and symbol: `scripts/check-publishability.py`, `age_lines`.
- Input: a stale tool list (listed 2.1.323, installed 9.9.9).
- What happens: the warning says "Keep the second block: no session lists those names". The list itself supports only
  one session: "not exposed in the coordinator session on 2026-11-17", with the bound "one session's view of one harness
  version". The advice is for a refresh on a LATER version, where a session may list `TaskCreate`.
- What should happen: say the listed session did not expose them, or give only the reason that holds (this repository's
  instructions name them). The harm is small: a name in both blocks is read once, since `harness_tools` returns a set.
- Evidence: the header and second-block heading of `docs/marketplace/harness-tools.txt`; the printed warning. I did not
  find a session that lists them.
- FIX-INDUCED: no

### CL-3 (MINOR): three other suites fail from the #908 defect, two more share its shape, and no backlog row names them

- Files and symbols: `scripts/transcript_browser.py` `fake_claude`; `scripts/ask_answerer.py` the `claude` fake;
  `scripts/ci-capacity.py` `_FAKE_GH` and `_FAKE_GH5`; `scripts/compaction-state.py` the `escbin/gh` fake. Each writes
  `sys.executable` into a shebang line, unquoted. `scripts/build-shipped-corpus.py` (about lines 913 and 915) has the
  same shape by reading only.
- Input: `--self-test` under a virtual environment whose path holds a space, against one whose path does not.

| Suite | Path without a space | Path with a space |
|---|---|---|
| codex-review (fixed here) | 248/248 | 248/248 |
| transcript_browser | 142/142 | 114/142 |
| ci-capacity | 900/900 | 892/900 |
| ask_answerer | 136/136 | ends early, IndexError |
| compaction-state | 137/140 | 136/140 |

- What happens: the stand-in cannot start (`the claude binary did not start (FileNotFoundError)`) and cases fail on
  correct code. This is shown for transcript_browser,
  ci-capacity and ask_answerer. It is NOT shown for compaction-state: three failures are common to both columns, and the
  extra one ("r4 X4-2 ... a grandchild that calls setpgid") also failed in an earlier run of mine with no space in the
  interpreter path, on a heavily loaded machine (load average above 200). It has the shape by reading only. Each cell is
  one run.
- What should happen: file them, or move `_py_stub` somewhere shared. They are outside this diff's stated scope.
- FIX-INDUCED: no

## Held

- **A, #934.** The docs at `ffeb2a2c` with the current rules give median 4, mean 4.84, 81 subjects with two or more
  rounds, 105 with any, `rounds_total` 392. The other 24 subjects have one round each, so every subject gives 416, as the
  note says. Trigger 6 is quiet on the pinned corpus. It is quiet at 373, 392 and 411, and fires at 372 and 412. It fires
  on today's corpus (1814 rounds, 422 subjects). The only code that reads `rounds_total` is trigger 6 and its cases.
- **B, #930.** I followed the advice word for word on a scratch copy: first block replaced, three headers changed, second
  block kept. The checker read it as current, with the new names and all of TaskList, TaskCreate and TaskUpdate.
- **C, #932.** Text built by `check-plan-leak.py`'s own `report` and `pre_push`, with the real anchors line and git's
  closing error:
  - 1, 2, 5 and 8 hits: every plan named. 20 and 200 hits: 12 plans named, and the cut is stated.
  - The matched words never appear. A path that is itself a hit is not shown.
  - A failing `git fetch` of a loopback address with a token in the URL printed no user name or token (git 2.49.0).
  - No script parses this message. It is printed by `main`; it is not put in a JSON field or a GitHub comment.
- **D, #908.** The stub started under folders holding a space, a single quote, a double quote, `$`, a backtick, a
  backslash, `*` and a non-ASCII letter. Arguments (including an empty one and `$X`), exit code 7 and the output file came
  through. `exec` keeps the pid, and SIGTERM to the process group ended it with -15.
- **E, #885.** 60000 generated inputs through the old and new `round_tails` and `tail_verdict`: 0 differences in tails,
  element types, unusable count, history calls or exit code. The message was identical except for the added lines, one per
  clean round that rests on the bound. 920 inputs passed by the bound, 17343 had a held path in a round with a tail left,
  and 10 had two clean rounds with only one by the bound. `tail_verdict` is the only reader of `held`, and
  `record-review-verdict.py` calls the pair only in its self-test. The new sentence was true wherever it printed.
- **F.** The rest of the `sweep_beats` text held: later unlinks run after a failed one, the count includes the attempt,
  and an `rng` re-seeded alike examines the same names at every poll. The t6 arithmetic is right (83 x 4.78 is about 397).
- **G.** All nine new mutations and the re-anchored #883 entry die by the case they name. Pins equal entry counts:
  135, 147, 105, 181, 256, and agent-watchdog unchanged at 156. I also broke the product at least twice for each new case,
  and each case went red for the reason in its name.
  - One break of mine survived: passing `same` instead of `held` to `Tail`. It changes no output. A round is clean only
    when every path left in its tail was held, so the two lists are equal whenever the sentence prints.

## Not checked

- Whether compaction-state fails because of a spaced path (see CL-3). `scripts/check-run-hook.py` has a perl stand-in of a
  similar shape, which I did not run.
- `check-plan-code.py --mutate` was not run, as the brief requires. I ran the ten entries above by hand. Other mutations
  were checked by anchor and by the green suites only, so "no other mutation lost its case" is not proven.
- For G, batch-ci was stopped after its two #932 cases, and check-publishability ran only its three #930 cases on trees
  with no git repository. Their full suites were run unbroken only.
- `build-shipped-corpus.py` under a spaced path: its suite needs `node_modules`, absent here (21/74 in both runs).
- A real push refused by the real hook. The refusal text was built from the hook's own functions, not from a push.
- An `rng` passed by a caller other than the tests, and git versions other than 2.49.0 for the token question.

VERDICT: CONVERGED
