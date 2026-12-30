Reviewed head: 36052ff6e975195ed85a7c01d1e9be4f908e3c0d

Round 1, Claude half. Base 024d25dbc. The suite was run once in the worktree: 216/216, 46 s. `check-plan-code.py --anchors .`: every anchor resolves once. Experiments ran in a scratch folder with a scratch HOME.

## Findings

### CL-1 (MINOR) A stdout that cannot be written now costs the whole capture
- Place: `scripts/compaction-state.py`, `main`, `print(SUMMARY_KEEPS, flush=True)`.
- Claim attacked: the capture of a compaction is as safe as before.
- Evidence: `--snapshot` with a valid payload and a stdout whose reader is closed, in a scratch project of each version. Base: rc 120, `.remember/compaction/SP/` holds `receipt.json` and `snapshot.md`. Head: rc 120, no file at all. The print is now the first statement of the `try`, so a BrokenPipeError goes to the `except` before the receipt and the capture; the base printed last.
- How likely: only when the harness has closed the pipe (a cancelled hook, for example). I did not observe that in Claude Code, so this is not rated as lost work.
- Smallest fix: catch `OSError` around this one print and go on to the capture; one case with a stdout that raises.

### CL-2 (MINOR) A snapshot that runs past the boundary hook's 15 s loses the text, and no document says so
- Place: `scripts/check-compaction-boundary.py`, `hook`, the `TimeoutExpired` branch; the statement in backlog row 1119 that the text is printed "on an automatic one that is allowed", and the docstring section WHAT THE SUMMARY IS TOLD.
- Evidence: `hook()` driven with a stub snapshot that prints the text and then sleeps, and `SNAPSHOT_TIMEOUT` set to 1: the stdout is `'precompact-snapshot: NOT CAPTURED — CANNOT RUN (TimeoutExpired)\n'`. The text that was already printed is dropped, and the summary is given only the failure line. The other failure path, in `compaction-boundary.sh` (the check itself dies), does run the snapshot and so prints the text.
- The snapshot's own 13.5 s deadline makes this rare. It matters to the experiment: such a compaction would be counted among the five as one "with the text".
- Smallest fix: return `exc.stdout` (decoded) before the failure line, or state the bound and have the check of row 1119 confirm that the text was given.

### CL-3 (MINOR) "if there is none of a kind, say so" asks the summary to state an absence it cannot know
- Place: `SUMMARY_KEEPS`, the first line and the fourth item.
- The summary sees only the conversation. After an earlier compaction that lost a pull request, or in a conversation that never named the ones already open, following the sentence literally gives "no open pull requests", and the next context reads that as a fact. This is by reading, not by a run: no summary was made.
- A subagent has a related problem: its conversation holds a brief from another agent, not a request of the owner. "the owner's last request, in the owner's own words" invites it to record the brief as the owner's words. The last sentence asks for the brief too, but does not say that it is not the owner's.
- Smallest fix: "if this conversation shows none of a kind, say that it shows none, not that there is none"; and in the last sentence, "the brief it was given, as its launcher's words, not the owner's".

### CL-4 (MINOR) A commit made before the handoff and landed after it gives "No merge on origin/master is newer"; the bounds do not name this case
- Place: `merges_since`, `handoff_line`; the BOUNDS in the docstring and in backlog row 1120.
- Evidence: a scratch repository, the newest commit on the ref with committer time T+400, the handoff at T+2000: the line says "No merge on origin/master is newer". The code reads only the committer time, which a later push or fast-forward does not change, so the line is the same when that commit lands after T+2000.
- Rare here: a squash merge gets its time at the merge. Over the 446 moves in the reflog of origin/master, the largest gap between a commit and the move of the ref is 3,568 s and the next is 390 s, part of which can be the wait for a fetch. The last 600 first-parent commits hold no inversion.
- The docstring says that times are compared, but the listed bounds name only the touched file, the last fetch and direct commits. The row's own "Fails if" can be met by this case.
- Smallest fix: add the case to both lists of bounds.

### CL-5 (MINOR) "4 s for ALL the git calls" is 5 s when a process that git started keeps its pipe
- Place: the comment on `HANDOFF_BOUND`; "under one 4 s bound" in `.claude/hooks/session-state.sh`.
- Evidence, with a stand-in `git`: a plain hang in the first, second or third call returns in 4.0 s. A git that answers and leaves a `setsid` child holding stdout returns in 5.01 s, because `session-state._run` drains for `DRAIN` (1 s) after its timeout. By reading, three calls that each need the drain come to about 7 s.
- No session start is at risk: the mode starts before second 50 of the hook's 60 s.
- Smallest fix: say "plus up to 1 s of drain for each call" in the comment.

### CL-6 (MINOR) Four wrong implementations pass all 216 cases
- Evidence: a scratch copy with all four edits at once: 216/216.
  1. `--no-show-signature` removed from both `git log` calls. No case sets `log.showSignature`.
  2. The words "; a merge after the last fetch is not counted" removed. They are the line's only statement of its main bound.
  3. `clean(log, 160)` replaced by `log` on a failed `git log`. The untrusted-text case drives only the subject, so nothing holds the git error to one line or a length.
  4. `flush=True` removed. The flush is what puts the text out before the capture if the hook is killed.
- Smallest fix: a case with `log.showSignature=true` over a commit with a signature; the fixed words added to an existing case; a failing git whose error has two lines. The fourth may stay as it is.

## Held

- A. `log.showSignature`, `log.date`, an alias named `log`, `color.ui`, `log.decorate`, `format.pretty`, `log.graph`, `log.follow` and `GIT_TRACE`: the same correct line (over unsigned commits). `i18n.logOutputEncoding=UTF-16`: NOT READ. Committer times out of order: the newer commit under an older one is counted and named. A missing ref, and only a local branch named `origin/master`: NOT READ, exit 128. A symlinked handoff: the target's time. "No merge" was never printed after a read that failed. A shallow clone counts only what it holds: at depth 1 it said 1, without "or more".
- B. One line, 268 characters at most in these runs. Bidirectional marks, tabs and `===` in a subject are neutralised. A subject can hold a `"` and so look like more of the same sentence (`the newest "x". No merge on origin/master is newer ...`), but it cannot end the block or open another, and the count before it stays right.
- C. The mode cannot stop a session: a raise is printed as NOT READ, and the hook always exits 0. After a timeout of the first or second call, no further call is made. `find_main` makes one git call here, and it comes first, so giving it `bound` again does not add a second 4 s. When `session-state.py` uses its full time, the line is NOT READ with the seconds left.
- D. A manual compaction prints the text and then the `snapshot written to` line. A blocked one prints only the JSON decision (the suite's case, read and run). The text starts with a letter and holds no `{`, so it does not look like a decision.
- E. The text is printed once, by `--snapshot` only. The child modes return before it, and their stdout is discarded. `--print` does not give it.
- F. Apart from CL-3, nothing in the text asks for less than a summary holds today: it says "keep", not "only".
- G. All 32 mutations have an anchor that resolves once, and by reading I found none whose `expect` names the wrong case. The 18 cases use fixed times, except the hook case, which allows about a minute of delay before "2 h 5 min" becomes 6. The cases that call the real git under the 4 s bound would fail on a machine that stalls that long.
- H. The rows and docstrings otherwise match the code. `PR #TBD` in both rows is still to be filled in.
- I. Not a loosening. No gate, threshold or registration changes; `sweep-growth.jsonl` gains its entry and the mutation pin rises from 147 to 179.

## Not checked

- Whether Claude Code gives the stdout to the summary, and what it does with the stdout of a hook it killed: taken from the row, not observed.
- The mutations were not run (the brief forbids it); their kills were read, not measured.
- No real compaction, no Linux, no other Python version.
- `.remember` itself as a link, and the hook with a real `session-state.py` that takes over 49 s (the suite stands in for it by changing the budget).

VERDICT: CONVERGED
