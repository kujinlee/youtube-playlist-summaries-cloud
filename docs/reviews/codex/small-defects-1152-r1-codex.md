<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX1-1 — MAJOR — [check-plan-gate-marker.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1152/scripts/check-plan-gate-marker.py:871), [check-explain-waves.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1152/scripts/check-explain-waves.py:10889)**  
Claims C and F: two self-test stand-ins still put `sys.executable` inside shell double quotes. A shell expands `$` and backticks inside those quotes. With a venv under a directory literally named `$MISSING` and `MISSING` empty, `check-plan-gate-marker.py --self-test` failed the case “the stand-in tools are enough for the hook when its python3 works”: 128/129 passed. A direct execution of the same wrapper shape attempted the expanded, nonexistent path and exited 126. The other cited site has the same quoting problem. Use `shlex.quote(sys.executable)` at both sites and add coverage for shell metacharacters.

## Held

- **A:** The stalled-work suite passed 394/394. The three repaired negative searches remove the suite temp folder, and the changed builder checks use phrases containing spaces that a random folder name cannot supply.
- **B:** The session-state suite passed 242/242, including its new `SystemExit(0)` cases. The wrapper catches `SystemExit` independently of its code, and the checked calls occur before the ledger write.
- **C:** The shared stub uses shell quoting and forwards `"$@"`; the space-path suites for ask-answerer, build-shipped-corpus, handoff, selection-card, ci-capacity, compaction-state and transcript-browser passed. CX1-1 refutes the broader claim.
- **D:** The moved stub’s space-and-quote case and its mutation are present in `fixture_git.py`; the codex-review suite passed 255/255.
- **E:** Both new `fixture_git.py` mutations, applied separately in a scratch copy, failed only their named cases. `check-plan-code.py --anchors .` and `check-sweep-growth.py` exited 0; the former reported 82 case names not fully checked.
- **F:** The statement that all relevant stand-ins handle these interpreter paths is refuted by CX1-1.

## Not checked

- **A:** I did not run every defect mutation against the repaired report searches.
- **B:** I did not independently exercise every exit code and every possible `--add` path.
- **C:** I did not execute every stand-in with a quote and a backtick in its interpreter path, or independently verify stdin and exit-code forwarding at every site.
- **D:** The shipping-set self-test was stopped after more than four minutes; I did not complete a shipped-scripts-only project trial or prove every import context.
- **E:** The other new mutations were not individually run. Python 3.12 and Linux were not available for verification. The compaction suite initially failed one timing case during concurrent testing, then passed 257/257 on a separate rerun.
- **F:** I did not verify every added sentence or commit message.
- The additional flagged IDs in the second list were not individually reviewed against master, so they have no loosening answers below and remain on HOLD. The two answers below concern the flagged lines changed within the requested three-commit scope.

The scratch folder was removed. An untracked review file appeared in the worktree during the review; I left it untouched.

## Loosening answers
LOOSENING-CHECK 9b94b56218ba: not a loosening
LOOSENING-CHECK 90dff0d38df7: not a loosening
VERDICT: NOT CONVERGED
