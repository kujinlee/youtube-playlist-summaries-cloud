<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX1-1 — BLOCKER — [check-explain-waves.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1112/scripts/check-explain-waves.py:382)**

Claim A and the loosening check require the branch to refuse everything master refused. A connection can succeed just before the deadline, cross it, and then be refused on the new probe after the listener closes. Master reports the port held; the branch reports it free. That change is consistent with the stated goal of removing a stale report, but it does let the acceptance proceed where master refused.

I ran a scratch harness with a stand-in clock and connector: the first connection succeeds while held and finishes after the deadline; the second is refused.

```text
$ HOME=/tmp/cxreview.VARAhIWV/home python3 /tmp/cxreview.VARAhIWV/trials.py
master-waves held: True attempts: 1
check-explain-waves held: False attempts: 2
```

Smallest fix if preserving master’s refusal is mandatory: retain the successful pre-deadline observation when that attempt crosses the deadline. That reintroduces the stale-report behavior #1112 was intended to remove, so the two requirements need reconciliation.

**CX1-2 — BLOCKER — [check-explain-waves.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1112/scripts/check-explain-waves.py:13381)**

Claim B says the helper thread always ends. If teardown raises before five connections and subsequent connection attempts fail—for example under persistent file-descriptor exhaustion—the cleanup loop has no bound, while the non-daemon helper remains blocked in `accept()`. The suite can hang rather than report the failure.

I ran the changed case in a scratch process with `end_claimed` raising `OSError` and cleanup connections returning false:

```text
$ HOME=/tmp/cxreview.VARAhIWV/home python3 /tmp/cxreview.VARAhIWV/hang.py
child did not exit in 3 s after teardown raised and cleanup connections failed
```

Smallest fix: make the listener independently interruptible, close or signal it in cleanup, and bound the join; report failure if the helper cannot be stopped.

**CX1-3 — MAJOR — [compaction-state.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1112/scripts/compaction-state.py:544)**

Claim E says the new `RecursionError` catch hides nothing. A deeply nested transcript record is discarded with no error or omission notice. The owner section can then say there were no prompts in the window even though a user record was present.

The scratch transcript contained one valid JSON user record with a deeply nested extra value:

```text
$ HOME=/tmp/cxreview.VARAhIWV/home python3 /tmp/cxreview.VARAhIWV/trials.py
deep transcript: records= 0 error= None bytes= 400025
owner text: - none in the window read
```

Smallest fix: carry a count or warning for records skipped because decoding exceeded the recursion limit into the capture’s owner section.

**CX1-4 — MINOR — [compaction-state.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1112/scripts/compaction-state.py:1024)**

Claim D says a refused time is reported with its reason. A receipt with a nonce and an unrepresentable time instead says it has no nonce and time:

```text
$ HOME=/tmp/cxreview.VARAhIWV/home python3 /tmp/cxreview.VARAhIWV/trials.py
receipt 1e999 accepted= False reason= 'receipt.json has no nonce and time'
receipt NaN accepted= False reason= 'receipt.json has no nonce and time'
```

Smallest fix: distinguish a missing or wrongly typed field from a numeric time that cannot be displayed.

## Held

- **A:** The stand-in-clock trial establishes CX1-1; it does not establish that a port still held during the final attempt is reported free.
- **B:** The named case passed at five seconds and failed with the intended port-held result at 0.05 seconds on this Mac. Its cleanup does not always terminate, as in CX1-2.
- **C:** The tested deep transcript no longer raised. A separate scratch test found that a lone surrogate in a snapshot nonce causes `UnicodeEncodeError` when the restore output is UTF-8 encoded, on both origin/master and this branch; that is pre-existing.
- **D:** The tested `1e999`, `NaN`, `null`, and string times were refused; `true` was accepted, as it was under the previous numeric type check. The reason is inaccurate for the first two, as in CX1-4.
- **E:** Refuted by CX1-3.
- **F:** In a scratch archive without `.git`, the suite with a 185-character TMPDIR printed `518/518 self-test cases passed`. With a space in TMPDIR it printed `510/518 self-test cases passed`. The argument-splitting case also failed on the branch base, so at least that failure predates this diff.
- **G:** The shortened-wait mutation produced the named case’s expected failure; the unmodified case passed. `python3 scripts/check-plan-code.py --anchors .` printed: `anchors: every mutation anchor resolves exactly once, no home path is hardcoded, and every manifest's count equals its pin — 126 manifests, 11690 entries read under .`
- **H:** The anchor check verified manifest counts against pins. The 185-character suite result supports that part of row 1018.
- **I:** The two IDs belonging to this diff are answered below.

## Not checked

- **A:** Full listener-queue, reset, resource-exhaustion, stationary-clock, and exact-limit matrix.
- **B:** Linux and an independently controlled heavily loaded machine.
- **C–E:** The complete damaged-content matrix across every field and file, all capture and warning paths, and all real capture timestamps. During concurrent scratch runs the compaction suite reported `251/252`; the failing existing case concerned cleanup of a background sleep. I did not establish its cause.
- **F:** Whether every space-path failure also occurs on the base; only the argument-splitting failure was compared directly.
- **G:** Every changed mutation against every full expected case name, and all requested Linux and root configurations.
- **H:** Independent timing of the growth row and a complete audit of every statement in all three backlog rows.

The scratch directory was deleted. No repository file was changed.

## Loosening answers
LOOSENING-CHECK 7e2a18af52ac: finding: a port whose successful pre-deadline connection crosses the deadline and which is released before the new probe is reported free where master reported held
LOOSENING-CHECK c103a75293a5: finding: a port whose successful pre-deadline connection crosses the deadline and which is released before the new probe is reported free where master reported held
VERDICT: NOT CONVERGED
