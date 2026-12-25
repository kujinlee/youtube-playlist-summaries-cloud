<!-- codex-review: model=gpt-6.1-terra -->

### CX-1 — MAJOR — listener lifetime case can pass an early exit

[scripts/check-explain-waves.py, `unended`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-1023-daemon-leak/scripts/check-explain-waves.py:5722)

**Input:** A listener configured to exit after 0.01 seconds, with a 0.6-second delay before `subprocess.run` starts it.

**What happens:** The case returns `(0, True)` for both Python and Node. Its elapsed-time measurement begins before the subprocess starts, so time spent waiting in the parent counts as listener lifetime.

**What should happen:** The case should reject a listener that exits before its requested limit, even if startup or scheduling is delayed.

**Evidence:** I extracted the unchanged `listener_argv` and `unended` functions into a scratch probe, passed a 0.01-second limit to the listener, and delayed the subprocess call by 0.6 seconds. Both observations were `(0, True)`, the expected passing result.

## Held

- The required full run completed with temporary `HOME`: **315/315 passed**, exit 0. It overlapped the kill trials; no timing case went red.
- I SIGKILLed three runs at 5, 25, and 50 seconds. At least 130 seconds after the last kill, `lsof` found no process with a working directory under their temporary folders, and an environment scan found no matching process.
- A claimer whose daemon was deliberately delayed two seconds was still waiting after one second and exited with rc 5 after the daemon listened.
- On scratch copies, both new manifest mutations turned their named cases red: the Node listener returned `"still up"`, and the claimer returned `"still up"` instead of 5. The manifest has 256 entries, matching its pin.
- The lifeline documentation identifies the two suite-lifeline holders, the claimer’s case-only lifeline, the listeners’ independent limits, and the shipped-server exception consistently with the implementation.

## Not checked

- The kill samples do not establish behavior at every possible instant, and none deliberately targeted `real_server` or `real_claim`.
- I did not prove that the 60-second listener limit always exceeds the duration of every case using it under arbitrary machine load, or that the new cases cannot time out under load.
- I did not independently run every behavior stated in the other changed comments and case names.

## Loosening answers
LOOSENING-CHECK e7bedd3b40e9: not a loosening
LOOSENING-CHECK 9200db5c42d0: not a loosening
LOOSENING-CHECK acc94faed2fb: not a loosening
LOOSENING-CHECK 1fee8bd65d34: not a loosening
LOOSENING-CHECK b4ccdffbcd58: not a loosening
LOOSENING-CHECK 8b7ae6ef3b55: not a loosening
LOOSENING-CHECK b5625f6d6a8f: not a loosening
LOOSENING-CHECK 9d22ff349489: not a loosening
LOOSENING-CHECK d51e44a3b949: not a loosening
LOOSENING-CHECK 7de58335b2b5: not a loosening
LOOSENING-CHECK 5c33609f8ab0: not a loosening
LOOSENING-CHECK c1b73e671309: not a loosening
LOOSENING-CHECK 157366719da6: not a loosening
LOOSENING-CHECK 10591c5e5d89: not a loosening
LOOSENING-CHECK 5b3a385b8621: not a loosening
LOOSENING-CHECK 89b5db0a2827: not a loosening
LOOSENING-CHECK 143410033ada: not a loosening
LOOSENING-CHECK 3f8f2cba3a70: not a loosening
LOOSENING-CHECK b001f9e0a566: not a loosening
LOOSENING-CHECK 1eb4a0d5b358: not a loosening
LOOSENING-CHECK 286927f071e0: not a loosening
LOOSENING-CHECK c288fadbf002: not a loosening
LOOSENING-CHECK 2bfa0140c60a: not a loosening
LOOSENING-CHECK 4140c14830f9: not a loosening
LOOSENING-CHECK 6a9a7b835c10: not a loosening
LOOSENING-CHECK 8c17d8af480c: not a loosening
LOOSENING-CHECK 9f2ab16fe162: not a loosening
LOOSENING-CHECK 4d0e6e6eb5c4: not a loosening
LOOSENING-CHECK 357de6b165b0: not a loosening
VERDICT: NOT CONVERGED
