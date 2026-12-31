<!-- codex-review: model=gpt-6.1-terra effort=high -->

### CX4-1 — MINOR: a converted main-agent capture loses a process-argument check

**Place:** [scripts/compaction-state.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/selftest-speed-1134/scripts/compaction-state.py:2985), the main-agent capture in the `#1105` case.

**Claim B:** No production mutant killed by the suite at `8c47ba9b2` passes the suite at HEAD.

**Instead:** A capture-specific `sys.argv` mutant is killed by the base suite and passes at HEAD. The mutant is deliberately scoped to the main agent’s `S-two` capture so the trial isolates this converted call. In a real child, `sys.argv` contains `--capture`; in the converted call it contains the suite’s arguments. This is a child-body mutation, rather than the entry-point issue declined in round 1.

I archived each revision into a scratch project, applied this same insertion immediately after `_child` reads `sid`, and ran the suites with a scratch HOME and `PLAN_CODE_MUTATION_RUN=1`:

```python
if sid == "S-two" and not (payload or {}).get("agent_id") and "--capture" in sys.argv:
    return 1
```

The command ran `python3 scripts/compaction-state.py --self-test` in each copy. Its results were:

```text
old rc=1
[FAIL] ⭐ #1105: a subagent's capture goes to a folder of its own ...
237/238 self-test cases passed

new rc=0
240/240 self-test cases passed
```

**Smallest fix:** Run this case’s main-agent capture as a real child too, restoring `in_process` afterward. The trial establishes the loss; it does not establish that this is the only affected converted call.

## Held

- **A:** An instrumented scratch copy recorded the `S-two` calls. The subagent capture and print had distinct child PIDs, and the next main-agent print used `in_process` again. The suite passed:

  ```text
  hook pid=26904 mode=--snapshot agent=False runner=in_process
  child pid=26904 capture=True agent=False
  hook pid=26904 mode=--snapshot agent=True runner=run_capture
  child pid=27346 capture=True agent=True
  hook pid=26904 mode=--print agent=True runner=run_capture
  child pid=27371 capture=False agent=True
  hook pid=26904 mode=--print agent=False runner=in_process
  child pid=26904 capture=False agent=False
  240/240 self-test cases passed
  ```

  The ending test in the suite covers `None` for both modes; I did not independently run `end` for those values.

- **B:** CX4-1 refutes the universal claim. The trial used the mutation-run setting, so its counts exclude the real-time cases.
- **C:** The mutation-run counts were consistent with two additional cases: 238 at the base and 240 at HEAD.
- **D:** **A loosening** of the self-test’s check at the `#1105` main-agent capture, demonstrated by CX4-1. I did not establish a newly passing production stop or gate.

## Not checked

- **A:** I did not trace every later call or independently compare every exit-status mapping with a real process.
- **B:** I tried the one process-argument mutant reported above, not the full mutation set. I did not independently test environment, working-folder, limit, file-output, or exit-status mutants in this round.
- **C:** I did not independently measure every write to the light scripts folder, rerun all 203 mutations, or measure the CI runner time stated as pending in row 1134.
- **D:** I read the flagged changes against master in context. I did not exercise every possible input to the earlier, separately reviewed production changes.

The scratch folder was removed. `git status --short` produced no output.

## Loosening answers
LOOSENING-CHECK 0d64286ecb18: not a loosening
LOOSENING-CHECK 0b4ac06911d5: not a loosening
LOOSENING-CHECK ec7a3ce54b17: not a loosening
LOOSENING-CHECK 95854d3e9c5e: not a loosening
LOOSENING-CHECK 038f1d0549a3: not a loosening
LOOSENING-CHECK efd402e621ef: not a loosening
LOOSENING-CHECK 3f8bc8969376: not a loosening
LOOSENING-CHECK 12c47a19a0d1: not a loosening
LOOSENING-CHECK 58bf24e8d2ed: not a loosening
LOOSENING-CHECK 9e0e8b2207ac: not a loosening
VERDICT: CONVERGED
