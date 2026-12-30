<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX-1 — BLOCKER — false “No merge” after an incomplete history read**  
Place: [compaction-state.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/handoff-age-1120/scripts/compaction-state.py:674). Claims A and H say a newer commit on `origin/master` changes the line and unreadable history is not reported as no merge.

I built a scratch history with a newer commit behind 300 older-dated first-parent commits, then repeated the lookup with the tip marked shallow:

```text
$ python3 /tmp/handoff-review.UyfiwOF1/repro.py
beyond 300: === HANDOFF AGE: .remember/remember.md was last written 5 min ago. No merge on origin/master is newer. origin/master here last moved 15 d 20 h ago; a merge after the last fetch is not counted ===
shallow: === HANDOFF AGE: .remember/remember.md was last written 5 min ago. No merge on origin/master is newer. origin/master here last moved 15 d 20 h ago; a merge after the last fetch is not counted ===
```

The first output can cause a session to trust a stale handoff. The cap only says “or more” when *all* 300 entries are newer; it does not account for a newer commit beyond the cap. A shallow boundary is also treated as a complete history. Smallest fix: detect both incomplete reads and report the count as incomplete, never “No merge”; scan complete history when an exact answer is required.

**CX-2 — MAJOR — “newest” subject can name the older commit**  
Place: [compaction-state.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/handoff-age-1120/scripts/compaction-state.py:636). Claim A says the line gives the newest commit’s subject.

The same scratch command created a parent dated `1800000200` and a tip dated `1800000100`, both newer than the file:

```text
$ python3 /tmp/handoff-review.UyfiwOF1/repro.py
out of order: === HANDOFF AGE: .remember/remember.md was last written 5 min ago. MERGED SINCE: 2 on origin/master, the newest "tip older by time". origin/master here last moved 15 d 20 h ago; a merge after the last fetch is not counted ===
```

`newer[0]` chooses first-parent traversal order, not the greatest committer time. Smallest fix: select the maximum timestamp among the newer records, with a defined tie rule.

**CX-3 — MAJOR — the four-second bound is not shared by main-checkout lookup**  
Place: [compaction-state.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/handoff-age-1120/scripts/compaction-state.py:615) and [session-state.sh](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/handoff-age-1120/.claude/hooks/session-state.sh:17). Claims C and H state one four-second bound.

With `REGEN_MAIN_CHECKOUT` set, `main_checkout` makes two git calls. `find_main` gives each the original timeout instead of the time remaining. A scratch git wrapper delayed each `rev-parse` by 3.2 seconds:

```text
$ HOME=/tmp/handoff-review.UyfiwOF1/home REGEN_MAIN_CHECKOUT=/tmp/handoff-review.UyfiwOF1/repo PATH=/tmp/handoff-review.UyfiwOF1/bin:/usr/bin:/bin /usr/bin/time -p python3 /tmp/handoff-review.UyfiwOF1/repo/scripts/compaction-state.py --handoff-age
=== HANDOFF AGE: NOT READ — .remember/remember.md is dated in the FUTURE ===
real 7.52
user 0.41
sys 0.14
```

The hook’s six-second admission check assumes the mode fits within its stated bound; the earlier `session-state.py` consumes the same hook budget. The reproduction establishes the bound violation, not an observed session-start failure. Smallest fix: pass the absolute deadline through checkout discovery and compute the remaining time before **each** call, including drain and process-start overhead.

**CX-4 — MAJOR — same-second ambiguity is reported as certainty**  
Place: [compaction-state.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/handoff-age-1120/scripts/compaction-state.py:644). Claims A and H describe commits newer than the handoff.

A scratch file was written at fractional time `1800000200.9`; git reported the commit at whole second `1800000200`:

```text
file mtime: 1800000200.9
commit time: 1800000200
=== HANDOFF AGE: .remember/remember.md was last written 1 min ago. MERGED SINCE: 1 on origin/master, the newest "hidden newer". origin/master here last moved 15 d 20 h ago; a merge after the last fetch is not counted ===
```

Command: a scratch Python invocation set `os.utime` to `1800000200.9`, printed `git show -s --format=%ct`, then called `handoff_line`. Git’s timestamp cannot establish ordering within that second, yet the line asserts the commit is newer. Smallest fix: label same-second commits as possibly newer and document the uncertainty.

**CX-5 — MINOR — the timeout case does not exercise a timeout**  
Place: [compaction-state.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/handoff-age-1120/scripts/compaction-state.py:3249). Claim G asks whether cases pass for their stated reason.

```text
$ sed -n '3150,3360p' scripts/compaction-state.py | rg -n 'hang_at|sleep|case\('
102:            time.sleep(0.05)
103:            return (124, f"timed out after {timeout:g} s") if len(waits) == hang_at else run_was(cmd, cwd, timeout)
113:        case("⭐ #1120: the git calls share ONE bound, none is made after one that ran out, and the line says NOT READ for what is missing",
```

The stub returns a timeout status after 50 ms; it does not consume the supplied timeout or exercise the two-call `REGEN_MAIN_CHECKOUT` path. CX-3 therefore passes this case. Smallest fix: add a scratch delayed-git case with that environment variable and assert elapsed time as well as output.

## Held

The requested suite ran once:

```text
$ python3 scripts/compaction-state.py --self-test
216/216 self-test cases passed
```

- **B:** The tested hostile subject was reduced to a bounded printable line without an extra `===`. This does not establish the property for every possible input.
- **D:** The inspected hook chain passes snapshot stdout through on allow and emits decision JSON on block; the suite’s manual, allowed-auto, subagent, and blocked cases passed.
- **E:** The code prints `SUMMARY_KEEPS` before payload reading for `--snapshot`; child and print modes branch before that print. The suite passed its malformed-payload and restore checks.
- **G:** All 32 new mutation anchors occurred exactly once, and their expected case names resolved when checked using Python’s AST. CX-1 provides a wrong implementation that passes the suite.
- **I: not a loosening** — [expected_mutations.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/handoff-age-1120/scripts/mutations/expected_mutations.py:2357) raises the expected count from 147 to 179; I found no removed gate or check in the change.

## Not checked

- **A:** I did not independently reproduce every requested git configuration, warning, unusual subject, detached or missing ref, and symlink case.
- **B:** I did not exhaustively test all Unicode and git-output inputs.
- **C:** I did not reproduce a session failing to start or test every hanging descendant and filesystem condition.
- **D:** I did not run a real Claude Code compaction or verify the harness’s interpretation of stdout. The hook also prints snapshot status after the instructions; its effect on an actual summary remains unmeasured.
- **E:** I did not independently exercise every payload and child-mode combination outside the suite.
- **F:** I did not observe a real summary, so whether the instruction causes omission or invention remains open.
- **G:** I did not execute the mutation runner, as requested. I did not establish whether other cases depend on machine load or clock timing.
- **H:** I did not audit every existing comment and docstring; the incomplete-history, same-second, and timing claims above are disproved.
- **I:** The conclusion covers the reviewed diff, not unrelated gates elsewhere.

The scratch folder was deleted; the worktree remained unchanged.

VERDICT: NOT CONVERGED
