Reviewed head: 444e974c02e6d3acc49d4002c0061e41d08a740e

Round 1, the Claude half. Every trial ran in a scratch clone with a scratch HOME and scratch remotes.

## Findings

### CL1-1 — MAJOR — the printed push can still change another branch than the one it names

- **Place:** `scripts/goal-tree.py`, `collect`, the message for a branch origin lacks: `git push origin refs/heads/<name>` (backlog #1137).
- **Claim:** obeyed, the command changes that branch only. The row fails if "with the record `--mirror` the printed command, obeyed, changes any branch but that one".
- **What is true:** the command names a source and no destination, so git takes the destination from the reader's configuration. Each trial took the command from `collect` and ran it; origin held `keep` and lacked the named branch:

```
'--mirror' push.default=upstream, tracking origin/keep   changed: refs/heads/keep d5926ca -> b2628e7   (--mirror not created)
'main'     push.default=upstream, tracking origin/keep   changed: refs/heads/keep a6f8cd0 -> 82e1c26   (main not created)
'main'     remote.origin.push=refs/heads/main:refs/heads/keep   changed: refs/heads/keep f3aafdc -> a85b98a
'--mirror' remote.origin.push=refs/heads/*:refs/heads/me/*      created: refs/heads/me/--mirror
```

- **Bound:** it needs one of those two settings, and git refuses the update when it is no fast-forward. With git's default settings the claim holds. The short name printed before this change did the same for `main`, so this is a rest of the defect and not a new one. It is rated Major because the row's own "Fails if" happens; the harm is smaller than the one that was repaired.
- **Smallest fix:** name both sides, `refs/heads/<name>:refs/heads/<name>`, quoted. Tried by hand on the four pairs of `main` and `--mirror` with `push.default=upstream` and with the wildcard mapping: only the named branch was created each time. The #1137 case should set `push.default=upstream` with a tracked `keep`; today its clone has no such setting.

### CL1-2 — MINOR — a builder that was read and cannot be observed is left out without a word

- **Place:** `scripts/agent-watchdog.py`, `main`, the handler of `CannotRun` (backlog #1133).
- **Claim:** nothing in the output can be taken for "all are watched".
- **What is true:** the sentence says "To watch the builders it could read", but one it did read is missing and not named. `ledger_builders` handed over `one` and `broken` (its `.git` is junk):

```
no ledger fault:  CANNOT RUN broken: .../wb/.git does not name a git directory ... Treat it as NOT WATCHED.
ledger fault:     To watch the builders it could read until that is put right: python3 scripts/agent-watchdog.py 30 one=.../wg
```

- "Nothing is being watched" stands above it, so the present state is not misreported; what is missing is that the command will not cover `broken`. When only such builders exist, no command is printed and nothing says why.
- **Smallest fix:** add the names left out: "cannot be observed, NOT WATCHED: broken".

### CL1-3 — MINOR — for some paths and ids the printed command ends at once and watches nobody

- **Place:** the same; `Watch.spec` and `parse_args`.
- **Claim:** the printed command can be pasted and watches the readable builders.
- **What is true:** `parse_args` cuts a pair at the first `=` and then at the first `:`. A worktree path that holds a colon (`w:three`), or a ledger id that holds `=` (`a=b`), gives a pair it reads as something else. Obeyed, the command exits 2 ("the worktree .../w is missing"; "b=.../wfour is missing"), and the good builder beside it is not watched either. The failure is loud. `spec()` had this limit before; this change prints it at one more place.
- **Smallest fix:** leave out, and name, each pair that `parse_args` does not read back as the same name and path.

### CL1-4 — MINOR — a `.git/info/grafts` file that skips commits hides merges without a word

- **Place:** `scripts/compaction-state.py`, `merges_since`.
- **Claim:** no merge is hidden without a word.
- **What is true:** with a grafts line that gives the newest commit the root as its parent, the line said "MERGED SINCE: 2 on origin/master" where 6 are newer, not marked as a part. Git's log follows the graft and still reaches a commit with no parent. The file is deprecated in git. By reading, not by a run, the code before this change had the same gap.
- **Smallest fix:** run the log with `GIT_GRAFT_FILE=/dev/null`. On a graft of this shape git itself then counts 6 and not 2; not tried inside the script. Declining it and stating the bound is enough too.

## Held

- **A.** Right, and marked as a part only where the first-parent history was cut: full clone; shallow 3 and 5; a depth equal to the whole history; a shallow branch beside a whole origin/master; a graft that cuts; a replaced commit; a merge whose second parent is cut; a first parent that is cut; a root whose message says `parent`; a signature with such a line; an empty message; a commit-graph; no origin/master (NOT READ, with the reason). One safe-side oddity: a carriage return in the root's author name makes a whole count a part.
- **A, time.** A git that never answers, ignores signals, answers in pieces, or hangs in `cat-file`: 4.01 s. A child that escapes and keeps the pipe: 5.01 s, as documented. The hook starts this only with 6 s left. 200,000 real commits: 2.47 s, whole. The late 63 MB log handed over after 3.8 s: 4.07 s in the second run; 4.29 s in the first, under heavier load. The row states about 4.04 s and why it passes 4.
- **A, mutations.** The five new #1126 mutations were applied by hand, one at a time: each turns the case it names red.
- **B.** Exit status 2 and the refusal are as before. Paths with a space, `'` and `"` were pasted and obeyed: watching. With only unreadable or unobservable builders no command is printed.
- **C.** With git's default settings, `main`, `master`, `--mirror`, `--all`, `--delete`, `-f`, `+a`, `it's`, `a"b`, `a$(x)`, `keep2;ls` and `refs/heads/x` each create only the branch named, also beside a tag of the same name (`main`). Git refuses `a b` and `a:b` as branch names, so they cannot arise. With `remote.origin.mirror=true` git refuses the command and nothing changes. With `push.followTags=true` an annotated tag goes up too; no other branch does.
- **D.** Each stand-in was made to lack one answer (git for `NO_GIT`, `gh timeout` and the non-object one; `gh api` and `gh issue list` for the shared list): the suite went red all five times, naming the command. The commands left open are "any git" and, in the timeout case, "any gh", by design. No case was removed; 221/221.
- **E.** One deadline before the fetch: both cases red. Clock started after the fetch and before the `gh` calls: the `gh` case red. The fetch capped by the ask budget: the slow-fetch case red. 1 s of real waiting in the reading of the asks: both green. By reading, the other user of the clock in `collect` computes its deadline after the fetch, from the same moved clock. (These runs called two case groups through an import. One other case of the group, on a hanging worktree, was red there on the unchanged file too; it is green in the full suite, so the import is the cause.)
- **F.** A line-by-line count over the base, both parents and the join, for all 192 files, differs in one line: the comment `242 cases` became `244 cases`, which is right. All 126 manifests equal their pins (11,552 entries) and every anchor resolves once (`check-plan-code.py --anchors .`). The growth rows of both sides stand once each. The #1126 cases call `handoff_line` directly, so `in_process` does not touch them, and they die for their mutations on this head.
- **Suites on this head:** compaction-state 244/244, agent-watchdog 173/173, session-state 221/221, goal-tree 1211/1211.
- **G.** #1122, #1126 and #1127: nothing found against them, but for the part of #1122 under Not checked. #1133: true but for CL1-3. #1137: true with git's default settings only (CL1-1).
- **H.** Not a loosening, at each place: the watchdog still exits 2 on a ledger fault; the handoff line has no verdict; the changed cases of `scripts/goal-tree.py` still fail for their defects; the stand-ins are stricter; no workflow, hook or `package.json` is touched.

## Not checked

- The mutations of #1133 and #1137 and the re-bound ones were not run; only their anchors and counts were checked.
- #1122: that the OLD case goes red with 1 s of waiting was not run again.
- The harness changes of backlogs #1134, #1123, #1124 and #1076 themselves, reviewed in their own four rounds; only the join was read.
- The predicted seconds in `scripts/sweep-growth.jsonl` were read, not recomputed.
- Linux, and any git but the one on this Mac.

VERDICT: NOT CONVERGED
