Reviewed head: 4201b826732c05c2223f85ac6cbabdcd3d0dffd8

Subject: `git diff 49d96eba9..HEAD`, backlog #1128. Trials ran on `git archive` copies of the base and the head in one temporary folder outside the repository, with a scratch repository, a fake monotonic clock and a held heartbeat lock.

## Findings

### CL-1 — MAJOR (claim E) — with unread heartbeats AND an unread ledger, the refusal tells the reader to end the turn it has just said nothing excuses
- Place: `scripts/check-idle-stop.py`, `watch_message`, the `unread` value of `state` used inside `if problem:`.
- Claim: the advice works in each combination.
- Instead: `watch_message([("W","/w","")], "line 3 is not JSON", <reason>)` prints "An unread line may be a builder nobody watches, and no watchdog excuses it" and then "If a watchdog you armed is still running, say in one line that they were NOT READ, and end the turn; otherwise — arm one by NAME". The second sentence offers a running watchdog as the excuse the first one denies. A reader who follows it can leave the unread line unrepaired.
- Smallest fix: when `problem` is set, leave out the "end the turn" sentence: say the heartbeats were NOT READ, then "if no watchdog of yours is running, arm one by NAME".

### CL-2 — MAJOR (claim E) — the same advice is given for a builder that no watchdog can watch
- Place: `watch_message`, the final return with `unread` set and `blind` not empty.
- Claim: the advice works in each combination.
- Instead: for one builder with no declared worktree it prints "If a watchdog you armed is still running, say in one line that they were NOT READ, and end the turn; otherwise DO ONE: (1) arm ... --from-ledger" and only at the end "NOT WATCHABLE: B ... no watchdog can watch it". So a running watchdog is offered as enough for a builder it cannot cover. By reading `main` of `agent-watchdog.py`, the first remedy cannot work either: `--from-ledger` over a ledger with only that entry is CANNOT RUN ("found no in-flight builder in the ledger"). When the heartbeats are read, the NOT WATCHABLE repair comes before "DO ONE"; on this path it comes after.
- Smallest fix: when `blind` is not empty, put `nowt` before "DO ONE" as on the read path, and limit the "end the turn" sentence to the builders that have a worktree (omit it when none has).

### CL-3 — MAJOR (claims C and E) — a stop that was rightly allowed is now refused when the ledger pass takes 3.5 to 4 s, and the message gives a false reason
- Place: `scripts/check-idle-stop.py`, `main` (`started + LEDGER_BUDGET_S - BEAT_RESERVE_S`); text in `watch_message`.
- Claim: no stop that was rightly allowed is now refused.
- Instead: ledger of `a` and `b` (dirty, both named by a fresh held heartbeat) and `done` (clean, quiet for 3 h). `git status` costs 1.75 s, 1.75 s and 0.05 s on the fake clock. Base: exit 0. Head: exit 2, "the in-flight builder(s) done — uncommitted changes or a recent change in a declared worktree ... have no live watchdog". `done` has neither; it was NOT MEASURED. By reading, the first remedy does not clear it: `--from-ledger` leaves a clean quiet worktree out, so no heartbeat names `done`. The second closes an entry on evidence nobody has.
- What is old and what is new: the base prints the same false sentence once its pass exceeds 4 s (1.8 s + 1.8 s: exit 2 on the base too). The change moves that boundary from 4 s to 3.5 s. It is the ledger-side twin of the defect this row fixes: something not read is reported as something seen.
- Smallest fix: `inflight_builders` already returns the reason as the third item of each tuple. Print it: name the NOT MEASURED / NOT READ builders apart, with that reason, and do not say they have changes. The refusal can stay as a stated cost of the reserve; then say in the docstring that a pass of 3.5 to 4 s now refuses.

### CL-4 — MAJOR (claims D and E, wanted item 2) — heartbeats that cannot be read for any reason other than the deadline are still called "no live watchdog"
- Place: `scripts/agent-watchdog.py`, `fresh_watches`: `except OSError: return set()`; a `None` from `_read_beat`; the `BEAT_MAX_FILES` stop. The promise is in the `check-idle-stop.py` docstring: "Heartbeats that still could not be read BLOCK too, and the refusal says NOT READ with the reason, never that a builder has no watchdog."
- Instead: with a live held heartbeat naming both builders, `chmod 000` on the heartbeat folder, and separately on the heartbeat file, each gives exit 2 with "have no live watchdog (no fresh heartbeat names its worktree)" and no NOT READ. With the modes restored: exit 0. The stop is refused correctly; the reason is false. This is rare on one user's machine, and the behaviour is older than the change, but the sentence promising otherwise is new.
- Smallest fix: `except FileNotFoundError: return set()`, any other `OSError` → `CannotRun` with its text. For a single unreadable file and for the 256-entry cap, either the same, or narrow the docstring to "a read cut off by the deadline" and list the others as bounds.

### CL-5 — MINOR (claim F) — three texts still give the ledger pass the whole 4 s
- `agent-watchdog.py`, `fresh_watches` docstring: "the ONE deadline (on `clock`; the hook passes its ledger pass's)". The hook now passes a deadline 0.5 s later than its ledger pass's.
- `agent-watchdog.py`, comment on `LEDGER_BUDGET_S`: "The whole ledger pass, from the Stop hook's FIRST line". It now covers the pass plus the heartbeat read; the hook's pass has 3.5 s.
- `check-idle-stop.py` docstring: "LEDGER_BUDGET_S (4 s) covers main-checkout discovery ..., every `git status` and every walk ... Past it, discovery is a problem and every builder left is NOT MEASURED". That now happens past 3.5 s.
- Smallest fix: say "3.5 s for the pass, 4 s for the pass and the heartbeats" once in each file and correct these three.

### CL-6 — MINOR (claim E, older than the change) — the repair advice is wrong when the problem is not a bad line
- Place: `watch_message`, `if problem:`. When main-checkout discovery runs out of time, the text still says "repair or remove the unreadable line(s) of the ledger named above". No line was unreadable and no ledger is named.
- Smallest fix: give the line-repair advice only for a problem that names a line; otherwise say the ledger was not reached in time.

## Held

- A: held by reading. Every deadline is absolute from `started`. Discovery gets the time left less DRAIN, each `git status` at most the time left, the walk checks inside itself, and the heartbeat read stops at 4 s. The documented worst case (4 + 1 + 3 = 8 s) is not exceeded.
- B: held by reading for the ordinary case. `git_dirty` is cut at the time left and discovery subtracts DRAIN, so neither runs into the reserve. Exceptions: one very large directory listing, or a process that cannot be killed.
- C, first half: held. No stop that must be refused was found let through: unread heartbeats cover nothing, and a problem is returned whatever the heartbeats say. Second half: refuted, CL-3.
- D: the only production caller is `check-idle-stop.py` `main`, through `_unwatched`, which catches the exception. A partial result at the deadline is discarded, as the text says. Other read failures: CL-4.
- E: the ordinary combination (declared worktrees that were measured, ledger read, heartbeats cut off by the deadline) is true and its advice works. The rest: CL-1, CL-2, CL-3, CL-4, CL-6.
- F: no text found in `docs/` or `.claude/hooks` that states the old behaviour as present. In the two scripts: CL-5.
- G: self-tests pass in the worktree, 116/116 and 170/170. Every case named by a new or changed mutation entry went red under that entry (see H). The two cases that pinned the empty set still guard the deadline check: removing the check, or making it only once before the loop, is caught. The new timing cases use a fake clock; the one real dependency I saw is discovery's real git call, cut at about 2.5 s.
- H: `check-plan-code.py --anchors .` resolves every anchor and the pins agree. I applied each new or changed entry by hand to the copy (7 for the hook, 3 for the watchdog): all 10 went red, each with its `expect` case among the red ones. In the copy the watchdog's unmutated run is 169/170, because one case needs a docs file the copy lacks; the `expect` matches were by case name, so that failure is not counted for them. `check-sweep-growth.py --base origin/master`: growth 8.2 s, allowance 9 s, OK. `check-fixture-variation.py`: OK.
- I: **not a loosening.** The rule in `decide_why` still refuses on any uncovered builder or problem, and an unread heartbeat set covers nothing. The "end the turn" sentence in `watch_message` is advice, not a verdict; its misuse is CL-1 and CL-2.

## Not checked

- A, B: no trial under real machine load, and none with a process that ignores being killed.
- C: only the watch rule was tried by hand; the payload and `gh` rules were covered by the self-test alone.
- D: the 256-entry cap in `fresh_watches` was read, not tried.
- E: the messages were judged by me, not by a reader who does not know the code. `--from-ledger` was not run for CL-2 and CL-3; what it does there is from reading.
- F: searched by the names and phrases involved; a paraphrase elsewhere could be missed.
- G: the self-tests were not repeated under load or in another order. New cases that no mutation entry names were read, not broken by hand.
- H: the mutation harness itself was not run, by the safety rules.
- I: nothing left out.
- The Codex half of this round was not opened.

VERDICT: NOT CONVERGED
