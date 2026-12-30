Reviewed head: 699692981f79dc70ef1bd4052d175bb63cce4c04

Round 3, Claude alone. Base 024d25dbc; new since round 2: `52459b4e8..HEAD`. The suite in the worktree: 224/224, 69 s. `check-plan-code.py --anchors .`: every anchor resolves once, 126 manifests, 11,421 entries. Experiments ran in a scratch folder with a scratch HOME, on macOS with git 2.49.0.

## Findings

### CL3-1 (MINOR) One stall of 4 s in git turns the suite red, so the cases do depend on the load
- Place: `scripts/compaction-state.py`, `_self_test_body`, `def aged(written, now_, bound=4.0, cwd=hm)`.
- Claim attacked: F, "no case depends on this machine, the clock or the load".
- What is true instead: the cases that call `aged` run the real git under the production bound of 4 s. I ran a copy of the suite with a `git` on PATH that sleeps 4.5 s once, in the first `log --first-parent`, and is the real git otherwise: 222/224. Red were "the line gives the handoff's age, how many merges ..." and "a session in a linked worktree is told about the MAIN checkout's handoff". Round 1 noted this under Held without a run. A stall of a second or more has turned another suite red here (backlog #1117), though this one needs about 4 s over the calls of one line.
- Smallest fix: `bound=60.0` as the default of `aged`. The cases of the shared bound pass `bound=4.0` themselves. With that one edit and the same stall: 224/224. The direct calls of `handoff_line` in the suite keep the 4 s unless they pass a bound too.

### CL3-2 (MINOR) "Only a shallow repository is a part" is stated without its exceptions
- Place: the docstring section THE START-UP LINE, and backlog row 1120 ("only a shallow repository is; the log is read whole").
- Claim attacked: A, "the line never says of a part that it is the whole".
- What is true instead, in two shapes:
  1. An `info/grafts` file that ends the chain at the tip still cuts the history under `--no-replace-objects`. With a newer commit hidden behind it the line said "None of the 1 commits read on origin/master is newer", with no warning. Round 2's ruling chose not to handle this file, and I do not reopen that; but the ruling is the only place that says so.
  2. A `git log` whose output ends early with exit 0 is read as whole. A stand-in that printed one record and half of the next, then exited 0, gave "None of the 2 commits read on origin/master is newer". I found no way to make the real git do this: a missing parent, a missing parent with a commit-graph, and a corrupt commit all exit 128 and give NOT READ.
- Not a Blocker: neither shape was seen here, and nothing in this repository writes a grafts file.
- Smallest fix: one clause in the BOUNDS of the docstring and of the row: "a history cut by git's old `info/grafts` file, or by a git that ends early with exit 0, is read as whole".

## Held

- **A, the rest.** Each was run:
  - A replaced tip and a replaced commit in the middle of the chain: the newer commit is counted.
  - A git that does not answer the shallow question: "or more".
  - A git cut off by the bound in the middle of its output: NOT READ, exit 124, at 4.01 s. One killed in the middle of its output: NOT READ, exit -9.
  - Long histories: 20,000 commits took 0.27 s and 300,000 took 3.58 s, both with the right line. The same 300,000 with a bound of 0.3 s gave NOT READ, not a number.
  - `log.follow`, `log.graph`, `log.date`, `log.decorate`, `color.ui`, `format.pretty`, `notes.displayRef`, `log.diffMerges` and `i18n.logOutputEncoding=latin1`, set together, with a note on the tip: the right line.
  - A NUL in a commit message: counted. A commit with no readable date: NOT READ.
- **B.** No trace of the limit is left: a search for the constant, the parameter, `read == commits` and the old words "older ones" finds nothing of it in the scripts, the hooks or the backlog row. Two mutation names went, "a full read is said as a count" and "the number of commits read is fixed". Both were about the limit alone. The words "or more" and the count without them are still held by the shallow case and the first case.
- **C.** The count and the subject come from one list, and "or more", "read" and "may be more" from one flag. Out-of-order times, equal times, an empty subject and a commit in the file's own second agree with the words.
- **D.** With a stand-in git, found and named checkout alike: a pipe held in the log or in every call ends at 5.01 s; a stall of 1.1 s in each call ends at 4.01 s, with "last moved: NOT READ". The drain comes once only, because the call that needs it has used up the bound and no call follows. The hook ends in `exit 0`, and starts the mode only with 6 s or more left of its 55 s.
- **E.** The real `precompact-snapshot.sh` with a stdout whose reader is closed: exit 0, receipt and a whole snapshot. With an open one, the text comes first and the path line after it. The text asks for what the conversation shows, so it gives no reason to invent an absence; I found no wording that asks to drop something.
- **F, the rest.** I applied each of the five new or changed mutations to a scratch copy and ran the whole suite. The control passed 224/224, and every mutation was red through the case it names (219, 222, 223, 223 and 223 of 224). The suite puts back `time`, `_run` and the environment variable in a `finally` (read).
- **G. Not a loosening.** No gate, threshold or registration changes. The mutation pin rises from 147 to 193 and matches the manifest; `sweep-growth.jsonl` gains its row, and `check-sweep-growth.py` finds 301 s of growth covered by 301 s.

## Not checked

- A. A slow disk was stood in for by a slow git. The reading of the handoff file itself is outside the 4 s bound, and I did not test it on a disk that hangs.
- B. A limit far above the length of the test histories (say 5,000) would pass every case. The new mutation uses 2.
- D. The whole session-start hook under a git that hangs; its parts were run or read separately.
- E. With stdout closed as a descriptor (`>&-`), the hook fails at its line 14 before the script starts, and nothing is captured. This change edits only comments in that hook, so it is not a finding here; I have not seen the harness start a hook like that. What a real summary does with the text was not observed.
- F. The other 41 mutations of this change were not run. No Linux, no other version of Python or git.
- The `PR #TBD` in rows 1119 and 1120 is still to be filled in.

VERDICT: CONVERGED
