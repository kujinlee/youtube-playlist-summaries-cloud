<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX4-1 — Blocker — [scripts/ci-capacity.py:7852](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ci-capacity-948/scripts/ci-capacity.py:7852) — claim B.** The case fails when its temporary directory has a Git repository in an ancestor. Git discovers that ancestor from `no-repository`, so `Home.of` succeeds instead of raising `CannotRun`. This breaks the self-test gate in that environment.

I initialized a scratch project, placed its `tmp` directory under that project, and ran the unmodified copied script with that directory as `TMPDIR`:

```text
$ HOME="$scratch/home" TMPDIR="$scratch/project/tmp" python3.12 \
    "$scratch/scripts/ci-capacity.py" --self-test --part t5a \
    --suite-stop "$row_15e_stop"
  [FAIL] T5 row 15e: ...: got (['none', 'none'], False, True), want (['deny', 'admit'], True, True)

19/20 self-test cases passed
suite_stop: exit 5 review
```

The smallest fix is to make the unreadable-home fixture independent of ancestor repositories, for example by placing a Git discovery boundary above it, and retain the readable-home control.

**CX4-2 — Major — [scripts/ci-capacity.py:7861](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ci-capacity-948/scripts/ci-capacity.py:7861) — claim B.** The readable-home control accepts an empty hook response, so it does not establish that the readable home lets the same start reach the capacity check. On a scratch copy I inserted `return ""` immediately inside `if starts == "some" and place is not None:`. The control still passed:

```text
$ HOME="$scratch/home" TMPDIR="$scratch/clean" python3.12 \
    "$scratch/probe.py" "$scratch/scripts/silent.py"
T5 row 15e: ... got= (['deny', 'admit'], True, True) want= (['deny', 'admit'], True, True)
```

Assert an observable effect of the readable-home capacity check, such as the expected runner calls or reservation, in addition to its answer.

## Held

- **A.** The diff from `8eda2def1` changes the self-test case and count in `ci-capacity.py`; it changes no production line.
- **C.** The old mutation’s anchor occurs once at the original `reserve_command` handler. Applying it to a scratch copy made its named case fail under the suite reporter:

  ```text
  $ HOME="$scratch/home" TMPDIR="$scratch/clean" python3.12 \
      "$scratch/scripts/old.py" --self-test --part t5a --suite-stop "$row_15_stop"
    [FAIL] T5 row 15: ... got [False, False], want [True, True]
  15/17 self-test cases passed
  suite_stop: exit 5 review
  ```

  The new mutation likewise failed row 15e under its named stop.
- **E.** The manifest has 520 entries at HEAD versus 494 at `origin/master`, a net increase of 26; `26 × 115 = 2990`.
- **F.** The reviewed diff from `8eda2def1` makes no production gate or check less strict. The flagged paths are answered individually below.

## Not checked

- **A:** No exhaustive behavioral comparison was needed for the unchanged production lines.
- **B:** The trials used macOS Python 3.12.9 and Git 2.49.0. Linux with Python 3.12 and Git 2.5x was not available for a direct run.
- **C:** I did not run the full mutation sweep.
- **D:** I compared anchor locations for the 493 entries with names common to `origin/master` and HEAD, including the changed anchors. That structural comparison does not establish the semantic fit of every unchanged anchor; this claim remains unverified.
- **E:** I did not verify the 1170-case total. A full run on my incomplete scratch copy could not finish because other hook fixtures were missing.
- **F:** The per-path answers concern the flagged rewrites; I did not exhaustively enumerate all possible inputs.

## Loosening answers
LOOSENING-CHECK 535887668e55: not a loosening
LOOSENING-CHECK 42d78c42a698: not a loosening
LOOSENING-CHECK 46dbe2cc123c: not a loosening
LOOSENING-CHECK dc775836412c: not a loosening
LOOSENING-CHECK e3ee778b206b: not a loosening
LOOSENING-CHECK 0173ad5eb8cf: not a loosening
LOOSENING-CHECK ce3a3674db63: not a loosening
LOOSENING-CHECK 28c10c99c678: not a loosening
LOOSENING-CHECK 33c4bd841418: not a loosening
LOOSENING-CHECK 0b742401bb13: not a loosening
LOOSENING-CHECK 54e18fa63539: not a loosening
LOOSENING-CHECK e4b39f603c51: not a loosening
LOOSENING-CHECK 892d03cc82d0: not a loosening
LOOSENING-CHECK 8bfa26a95b45: not a loosening
LOOSENING-CHECK 857a81ca3c3c: not a loosening
LOOSENING-CHECK 25f6a3b99e17: not a loosening
LOOSENING-CHECK 096ab173916c: not a loosening
LOOSENING-CHECK 20bca5527f13: not a loosening
LOOSENING-CHECK b1cfd10161e2: not a loosening
LOOSENING-CHECK 1502670b3b3b: not a loosening
LOOSENING-CHECK 398509008a10: not a loosening
LOOSENING-CHECK e0549f985c41: not a loosening
LOOSENING-CHECK 83725e2081e9: not a loosening
LOOSENING-CHECK a62bbd84ed3e: not a loosening

VERDICT: NOT CONVERGED
