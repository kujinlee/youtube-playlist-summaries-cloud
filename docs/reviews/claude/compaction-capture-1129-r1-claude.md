Reviewed head: 28be7870f5a9fc185304062cbc057f02f98ab947

Round 1, Claude half. Subject: `git diff 49d96eba9..HEAD` (backlog #1129, backlog #1130). Trials used the real `--capture` child
through `run_child`, a scratch project, stub `gh` and `git`, and made-up transcripts.

## Findings

### CL-1 — MAJOR — the owner's words are picked out AFTER the shared wait, so a slow transcript still costs the whole snapshot (claims A, C)

Place: `scripts/compaction-state.py`, `snapshot()`: `prompts, answers, text_turns = owner_items(records or [], session_id)`, below `gather(...)`.

Claim: one source past its limit is named NOT CAPTURED in its section and every other section is there.
What is true: `gather` bounds only `read_transcript`. `owner_items` grows with the transcript too, runs on the main thread after the
wait, and has only WRITE_MARGIN (1.0 s). When it takes longer, the parent kills the child and nothing is written: defect #1129 again.

Time of the two parts (in process):

    tool results 3 kB  190MB records=50000   read=1.83s owner_items=0.92s
    tiny tool results  175MB records=900000  read=6.73s owner_items=2.10s
    tiny human         125MB records=900000  read=4.57s owner_items=9.83s
    one 200 kB message, '<command-name>'*14000   read=0.00s owner_items=20.29s

The real child, at the real limit of 11 s:

    200 kB prompt of command openers: 11.01s why='capture timed out after 11 s and was killed' prs=False ledger=False wts=False asks=False words=False
    125MB tiny human: 11.09s why='capture timed out after 11 s and was killed' prs=False ledger=False wts=False asks=False words=False

The window, with 175 MB of tiny results: 7.5 s left gives a snapshot without the words, 8.0, 8.5 and 9.0 s left give NOTHING, 9.5 s gives all.
These shapes are synthetic. On 190 MB of ordinary tool results the step took 0.92 s on this machine, almost the whole margin, so a machine
a few times slower (the condition of the defect) can reach the window; that last step is inferred, and I did not reproduce it.
The 200 kB case is the old quadratic regular expression in `_prompt_text`; it is not new, but it is the same loss.
The docstring's bound ("If making the text itself takes longer than WRITE_MARGIN") does not say that this step depends on the transcript.

Smallest fix: call `owner_items` inside the `transcript` source, so that the wait covers it and a late one is NOT CAPTURED. Add a case
whose `owner_items` is held. After the fix the 200 kB shape needs a re-run: one long `re` call holds the interpreter lock (see CL-3).

### CL-2 — MAJOR — the loss of the typed prompts is now silent as soon as one queued message is read (claims F, J)

Place: `owner_section`, `if text_turns and not prompts:`, with `owner_items` counting both forms together.

Five typed turns whose `origin` is not recognised, and one good queued message:

    base (49d96eba9): ### Prompts: NOT CAPTURED — NOT EXTRACTED, 5 user turns carry text and none is `origin.kind == "human"`; the transcript format may have changed
    head:             ### Prompts (last 1 of 1 in the window read, newest last)
                      - [10-28 05:01] queued one

Yes, it is a defect of this change: before it, the loss of the `user` form was reported, and now it is not named while a queued message
exists. "last 1 of 1" reads as all there is. The reverse (queued form lost, typed form read) is silent too, as it was before.
The docstring does state the joint rule, but the stated rule is weaker than the one it replaced.

Smallest fix: count text turns and prompts for each form, and add the NOT EXTRACTED line for a form that has text turns and no prompt,
beside the prompts that were read. A window that holds only teammates' `user` turns plus queued prompts would then warn as well, so the
line should say "may".

### CL-3 — MINOR — one very large record defeats the wait, and the bound is not stated (claims C, G)

Place: the docstring, "ONE LATE SOURCE DOES NOT COST THE OTHERS"; `read_transcript`'s `json.loads(line)`.

`json.loads` of one line holds the interpreter lock, so the main thread cannot wake. With one record of 229 MB, limits of 1.8, 2.2, 2.6, 3, 4
and 5 s all ended in `capture timed out ... and was killed`, with every section lost. At 11 s it finished (8.37 s). Records of normal size do
not do this: on 165 MB and 250 MB of small records the child always ended before its limit. The docstring says that what bounds
such a read "is that nothing waits for it", which is not so here.

Smallest fix: state the bound, or skip a line over some size and name the skip.

### CL-4 — MINOR — the order is that of the time stamps' TEXT, not of time (claim E)

Place: `prompts.sort(key=lambda p: p[0])`.

    junk stamp "zzz":           [('10-28 06:00', 'new'), ('??-?? ??:??', 'old junk')]           the unreadable one is shown as the newest
    empty stamp, last in file:  [('??-?? ??:??', 'newest'), ('10-28 06:00', '1')]               the newest is shown as the oldest
    offset +02:00:              [('10-28 06:30', 'later'), ('10-28 06:00', 'earlier')]          wrong order
    .500Z beside no fraction:   [('10-28 06:00', 'b .500'), ('10-28 06:00', 'a .000 no ms')]    wrong order

A missing (non-text) stamp keeps its place, as the comment says. A string that is no time does not, and can push a prompt out of the
last N. No effect while every stamp has one format.

Smallest fix: sort by the parsed time, and treat a stamp that does not parse like a missing one.

## Held

- A. With the real child at 11 s: gh hung, 9.19 s, only the pull requests missing and the ledger there; `git status` hung, 10.05 s, only the
  worktrees missing; both hung, 10.02 s, the ledger, asks and words there. gh hung with 5 s left: 3.58 s, the ledger there. A late transcript
  read of ordinary shape costs only the words. A late ask source holds in process (the suite's `with_held` case). The parent hands over
  the main checkout, so git is not asked for it before the wait. Broken only by CL-1 and CL-3.
- B. The child ended inside its limit, or was killed within about 0.2 s of it. `--until` is `time.monotonic()` of the same machine in both processes.
  From the code: missing or zero falls back to 11 s from the child's start; one in the past gives a wait of 0, so sources are named late and nothing hangs.
- C. `gather` takes results from a queue only during the wait, so a late thread cannot change the text. The output is written and closed before
  `os._exit`. No stub `gh` or `git` was left after any trial (`pgrep`); the kill in `run_capture`'s `finally` covers the early exit.
- D. Not admitted: an `origin` that is missing, a string or a list, or only on the outer record; a `kind` that is a list; `isMeta` true, 0 or null; an outer
  `isMeta` or `isCompactSummary`; `commandMode` or `type` as lists; a prompt that is a dict, a number or null; a tool result in the prompt.
  Pasted text is withheld, also when unclosed or split over two blocks. Image blocks are dropped and their text neighbours kept.
  `isSidechain` or `isCompactSummary` INSIDE the attachment is not looked at; I know of no record that carries one there.
- E. One id in both forms counts once in either order; no id, or a non-text id, never merges two. A record that is not the owner's does not use up the id.
- G. The other changed sentences, CLAUDE.md's section and the hook's bounds agree with the code. docs/process-checklists.md says nothing about this capture.
- H. Self-test 231/231 in the worktree (50.5 s, load about 5) and 229/229 with the mutation marker set. The held-source cases use events, not a clock.
- I. `check-plan-code.py --anchors .` is clean: 126 manifests, every count equal to its pin. In a copy outside the repository I applied the ten new
  entries, the two re-bound ones and entry 30 by hand: each is killed by the case it names. `check-sweep-growth.py`: growth 65.4 s, allowance 66 s, OK.
- J. A LOOSENING, in one place: the NOT EXTRACTED warning for the `user` form (CL-2). No other gate or check is loosened.

## Not checked

- A real transcript (not opened, by the brief): whether `source_uuid` really equals the `uuid` of the `user` record, and how often both forms occur.
- A real compaction, and the hook modes `--snapshot`, `--print` and `--warn` outside the self-test.
- `--until` values were judged from the code; only a very short limit (0.1 s: killed, as expected) was tried.
- The cases on a machine under heavy load. The event-ordered case stops at 8 s, so it can go red if the child cannot start and finish in that time.
- The other mutation entries of this manifest beyond the thirteen named above, and the mutation sweep (not allowed here).
- `works_in`'s git calls in the parent, before the child starts: this change does not touch them.

VERDICT: NOT CONVERGED
