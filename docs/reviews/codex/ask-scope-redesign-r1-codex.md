<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

**CX-1 — MAJOR — The copied ledger can come through a linked parent.**  
[scripts/ask_answerer.py:656](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ask-scope/scripts/ask_answerer.py:656)

Input: `<repo>/.claude` is a symlink to an outside directory containing a made-up `inflight.jsonl`. `O_NOFOLLOW` protects only the final component; `_write_inflight` follows the parent link and copies the outside file. I reproduced this in a temporary directory: the copy contained `MADE-UP OUTSIDE CONTENT`.

The design calls for the repository’s ledger, without following links. Open `.claude` itself as a directory with `O_NOFOLLOW`, then open `inflight.jsonl` relative to that directory descriptor with `O_NOFOLLOW`; verify both types. An ordinary checkout with a real `.claude` directory does not reach this case.

**CX-2 — MAJOR — The whole-copy deadline does not bound the ledger read or disk operations.**  
[scripts/ask_answerer.py:664](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ask-scope/scripts/ask_answerer.py:664) and [line 683](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ask-scope/scripts/ask_answerer.py:683)

Input: a ledger read or write that blocks longer than the deadline. The deadline is checked only after it returns. In a temporary probe, a simulated 0.35-second ledger operation with a 0.05-second limit returned after 0.36 seconds. A very large ledger also gets read into memory in one operation. The existing slow-disk test checks for a late failure after the operation returns; it does not establish a deadline on a stalled operation.

Put the complete copy operation behind an enforceable deadline, including ledger I/O and cleanup of its worker, and test an operation that does not return on its own. Normal local disk operations generally do return quickly; a stalled filesystem or unusually large ledger reaches this case.

**CX-3 — MAJOR — A Git descendant can keep the copy blocked after the timer kills Git.**  
[scripts/ask_answerer.py:631](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ask-scope/scripts/ask_answerer.py:631)

Input: a stand-in `git cat-file` starts a child that inherits stdout, then waits. The timer kills only the direct process. The child keeps the pipe open, so `readline()` remains blocked. I ran this with a 0.2-second deadline; it was still blocked after two seconds. I killed the process group I had started.

Start the Git operation in its own process group, kill and reap the group on timeout or stop, and ensure pipe reads and process cleanup are bounded. Ordinary Git normally does not create this particular descendant, but the stated limit and child-cleanup guarantee do not hold for the requested adversarial Git.

**CX-4 — MAJOR — Cleanup identifies ownership by PID and name, not by the copy actually created.**  
[scripts/ask_answerer.py:700](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ask-scope/scripts/ask_answerer.py:700)

Input: a same-user directory named `ask-copy-<current-pid>-unrelated`, containing a made-up file. Calling `remove_copies()` deleted it in my temporary probe. PID reuse creates the same ambiguity for a leftover bearing the new answerer’s PID. The function also suppresses removal errors, so it can report completion with a copy still present.

Track and remove the exact directory created for the current question. For abandoned copies, use an ownership and liveness mechanism that distinguishes an actual abandoned copy from another directory and from PID reuse; surface cleanup failures. The normal generated copy is reached on every question; the wrong-folder case needs a matching name or PID reuse. This makes the builder’s PID-based departure consequential and leaves K11 weaker than written.

**CX-5 — MAJOR — Path stripping changes unrelated answer text.**  
[scripts/ask_answerer.py:711](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ask-scope/scripts/ask_answerer.py:711)

Input: copy `/tmp/ask-copy-123-abc`; answer `See /tmp/ask-copy-123-abc-other/file`. The observed result was `See the repository-other/file`. The second unconditional replacement matches a prefix of a different path.

Match the copy path only at path boundaries, while retaining the required spellings and removal of the path followed by `/`. Add a negative test for a longer, merely similar name. A model can produce such text during an ordinary run, although the collision is unusual.

**CX-6 — MAJOR — The stamp and prompt overstate what was refused.**  
[scripts/ask_answerer.py:530](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ask-scope/scripts/ask_answerer.py:530) and [line 1053](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ask-scope/scripts/ask_answerer.py:1053)

Input: an edited page or another uncommitted file in the served folder. The run may read it, but the stamp says “uncommitted changes were not read.” Similarly, the prompt says all of `.claude` except the ledger is “refused”; the deny rules do not refuse an ordinary `.claude` directory inside the served folder. The code and coordinator’s recorded CLI observation establish the served-folder exception; I did not run the real CLI.

Say that uncommitted repository changes are absent **from the copy**, and distinguish what is absent from the copy from what is refused in the served folder. An edited served page is an ordinary state. The same qualification should be applied wherever the changed documentation makes an absolute claim.

**CX-7 — MAJOR — K8’s case does not check the non-UTF-8 file it names.**  
[scripts/ask_answerer.py:2513](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ask-scope/scripts/ask_answerer.py:2513)

Input: the `caf` plus non-UTF-8-byte filename in the handmade tree. `letter_case()` checks the duplicate file, total written plus skipped, and the case variants; it never checks the non-UTF-8 name or its bytes. Dropping that file while incrementing the skipped count leaves those assertions unchanged. The named case therefore cannot detect that loss on a filesystem capable of holding the name.

Assert the filename and its exact blob bytes when the filesystem supports it, and explicitly report the unsupported case otherwise. This concerns an unusual tracked filename, but it is a required K8 observation.

**CX-8 — MINOR — The recorded growth is a table-price allowance, not the observed growth.**  
[scripts/sweep-growth.jsonl:466](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ask-scope/scripts/sweep-growth.jsonl:466)

The row’s 476 seconds is the gate’s calculation: 49 additional mutations at the unchanged table price of 9.71 seconds. [check-sweep-growth.py:38](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ask-scope/scripts/check-sweep-growth.py:38) explicitly says a slowdown without repricing is invisible until a later refresh. It does not require the row to measure the actual slowdown.

Using the supplied approximate timings, a rough serial-growth estimate including the retained mutations is `122 × 25 − 73 × 16.5`, about **1,845 seconds**, with substantial measurement uncertainty. Reprice from comparable measured runs and record the resulting gate growth; meanwhile identify 476 seconds as the table-priced allowance. This applies to this branch’s ordinary sweep.

## Held

The required `python3 scripts/ask_answerer.py --self-test` ran and passed **181/181**. The checkout had no reported tracked changes after the review.

The raw-blob route, `--no-replace-objects`, clearing inherited `GIT_*` variables, filtering path components and modes, exclusive file creation, and the one-copy allow rule are present. The suite exercises K1–K7, K9, K13 and K14, subject to its stated CLI limitation. K8, K10, K11 and K12 have the gaps above. The added count of names the disk cannot hold is useful; excluding `O_NOFOLLOW` as a separate mutation because `O_EXCL` also rejects a final-component symlink is reasonable. Losing a copy path from a failure reason is consistent with keeping that ephemeral path out of user-visible output.

The served directory remains readable as the CLI working directory: this includes its pages, untracked and edited ordinary files, question log, `.ask/` state, and ordinary-named secrets there, subject to the configured deny patterns and the CLI’s actual enforcement. The backlog row acknowledges this broad bound. The prompt and stamp need the qualifications in CX-6.

I manually applied the case-folding mutation to a script copy outside the repository. Its named secret-name case went red. That standalone copy also had unrelated fixture failures and one fixture not run because it was outside the repository, so this does not establish that every mutation has exactly its named failure. The fixture-variation change replaces the old parameter inventory with a larger re-derived inventory; I found no removed parameter that still exists under its old name.

For simplicity, retaining both the exact current copy path and a separately authenticated abandoned-copy mechanism would remove the need to find the current copy by scanning all matching PID names. The current broad scan is the source of CX-4.

## Not checked

I did not run the real Claude CLI, connect to port 7391, inspect real secrets, run a whole mutation manifest, or use the live watcher. The coordinator’s recorded real-CLI results are evidence of that run, not a result I independently reproduced.

I did not establish every new mutation’s exact failure set, every stop interleaving, actual full-disk behavior, alternates or partial-clone behavior, or CLI matching for every case and Unicode spelling. The copy deadline also cannot be considered verified for unlimited Git output or all filesystem stalls from the passing suite alone. A full disk can prevent writing the terminal ledger record itself; the claim that every failure produces one durable outcome needs an explicit bound or a tested recovery mechanism.

## Loosening answers
LOOSENING-CHECK 8adb31a1da91: not a loosening
LOOSENING-CHECK bb38527b09a1: not a loosening
LOOSENING-CHECK be2fb7a704a7: not a loosening
LOOSENING-CHECK 83bd1b5524da: not a loosening
LOOSENING-CHECK 2346b507529b: not a loosening
LOOSENING-CHECK f343f2ab15e7: not a loosening
LOOSENING-CHECK 5aa7143e0c76: not a loosening
LOOSENING-CHECK b7459e2a4dd0: not a loosening
LOOSENING-CHECK 22d66b7ca2dc: not a loosening
LOOSENING-CHECK 1efb122a59e7: not a loosening
LOOSENING-CHECK b97b8ed86a7c: not a loosening
LOOSENING-CHECK 333f918bbaac: not a loosening

VERDICT: NOT CONVERGED
