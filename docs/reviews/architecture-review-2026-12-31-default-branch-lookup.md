# Architecture review, narrow: the default-branch lookup and its repair (2026-12-31)

**Recommendation.** Take the candidate: the repair writes the one record the lookup reads, with no step before it.
Change the words only; `default_branch` keeps every line of its logic. I could not refute it in 16 states.
Fix one more message in the same change: the one at `goal-tree.py:3546` sends a new project in a circle today.

Read at head 08449f2d9 of the worktree `explain-w4-t8`, git 2.49.0. Every result is from scratch repositories with
a scratch HOME, made and deleted by two scripts of mine (session scratchpad, `archlookup/`). No real remote was used.

## 1. Why the sentence keeps failing
**The property every version lacked: the repair has no precondition of its own.** The lookup reads one local
name, `refs/remotes/origin/HEAD` (`session-state.py:704`). Every repair went through `git remote set-head`, which
needs more: `-a` needs a remote that answers with a branch; the named form needs `refs/remotes/origin/<branch>`,
so a fetch that brings it. The refusal is printed exactly where the remote is absent, empty, unreachable or
broken, so each precondition fails in some state where the sentence is shown. Each fold added one more step.

Lookup after obeying each version, in six states where the lookup refuses (measured):

| State | r1 `set-head -a` | r2 fetch, `-a` | r3 fetch, `set-head origin main` | candidate |
|---|---|---|---|---|
| no remote | refused | refused | refused | main |
| empty remote | refused | refused | refused | main |
| remote HEAD names no branch, never fetched | refused | refused | main | main |
| the same, fetch refspec leaves `main` out | refused | refused | refused | main |
| remote unreachable, `main` fetched before | refused | refused | main | main |
| remote unreachable, never fetched | refused | refused | refused | main |

The words at head work in 2 of 6. The cases share the cause: the one case that obeys the printed commands
(`session-state.py:2663`–`2680`) builds one state; the goal-tree case (`goal-tree.py:11156`–`11182`) compares text.

## 2. The candidate, attacked
`git symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/<default-branch>` held in every state tried:
- **Linked worktree; bare main checkout with a worktree; shallow clone; reftable:** reads `main`, the build ran.
- **Single-branch clone:** the r3 words fail (`Not a valid ref: refs/remotes/origin/main`); the candidate reads
  `main` and the build ran. The build fetches with its own refspec (`fetch_refspec`, `goal-tree.py:2552`).
- **Remote not named origin:** the record is set and read. The build then says `git fetch origin exited 128:
  fatal: 'origin' does not appear to be a git repository`. True, not a circle, no command.
- **Stale record** (branch renamed on the remote): the lookup believes the old name (the stated BOUND); the build
  prints the message of line 3546. In a single-branch clone the r3 words fail twice; the candidate ends it.
- **Mistyped branch** (`mian`): git accepts it, the lookup answers `mian`. With a remote the build says `origin has
  no branch mian`, so the name is shown. With no remote the fetch error comes first. A name with a space: git exits 128.
Found wrong, none of it caused by the candidate:
- **F1, Major, the circle.** After the repair in a new project on `main`, with an empty remote or one that lacks
  `main`, the build prints the message of line 3546. Obeyed: fetch exits 0, `set-head origin main` exits 1, the same
  message returns; so it does after the candidate's command. The true step is to send `main` up; then the build ran.
- **F2, Low.** A target typed as `main` or `refs/heads/main` is accepted; the lookup then says "no local record", untrue.
- **F3, Low.** After the repair with nothing fetched, the thread line (`session-state.py:805`) names no fetch; git call run only.

## 3. Three shapes
| Shape | Code | Cases | Mutations | Covers |
|---|---|---|---|---|
| **A. Words only** (recommended): one constant holds the record command; line 3546 names both forks | about 6 lines, 2 files, no logic | the obey case loops over 6 states; 1 new goal-tree case | 2 re-anchored (`session-state.json:2597`, `:2649`), 1 new | 6 of 6, and F1 |
| B. The script repairs itself: on a gone branch it asks the remote and writes the record | about 15 lines, one more git call, a write in a read path | 3 new | 2 to 3 new | 0 of 6: in each state the remote names no branch. A rename only; ends the BOUND |
| C. No refusal: a second source (a config key, the checked-out branch) | about 10 lines, a second rule | 4 or more | 2 or more | 6 of 6 by a guess; `session-state.py:699` says "never a guess" |

The figures for B and C are estimates, not built. A removes states; B and C add them. The words stay in one place.

## 4. The exact words, and the cases
`SET_HEAD` = `git symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/<default-branch>`

**Message 1** (`session-state.py:718`): `origin's default branch could not be read ({why}); name it yourself:`
then the constant in backticks. The three earlier steps (add the remote, push, fetch) go.
**Message 2** (`goal-tree.py:3546`): ` — origin has no branch {branch}: if {branch} is this project's branch, send it
up: `git push origin {branch}`; if the default branch has another name, name it: ` then the constant in backticks.

I took the commands out of these sentences by pattern and ran them. Message 1: the lookup answered in all six
states, with `main`, `trunk` and `release/é`. Message 2: in each of three worlds the true fork ended the message.
Cases that go red on wrong words, each running the printed command with real git:
1. **session-state, replaces the obey case.** The six states of the table, with `main` and `trunk`: take every
   backticked `git` command out of the refusal, run it, look again, expect the name. Red on the r1, r2, r3 words.
2. **goal-tree, new.** Three worlds: an empty remote, record `main`; a remote with only `trunk`, record `main`
   (one of them a single-branch clone); record `mian`, remote with `main`. Take both commands out, run the true
   fork, build again, expect no error under `merged`. Red on today's words in all three.
3. Message 2 has no mutation today (`goal-tree.json` holds none of its words). Add one that drops the first fork.

## 5. Spec and refusals
**The spec: no.** Its only line is open point 9 (`2026-12-29-explain-plugin-wave-4-design.md:344`), "How the
branch is read"; the read does not change. No ADR and no line of `CONTEXT.md` names the lookup.
**A refusal loosened: no.** `default_branch` (`session-state.py:703`–`719`) refuses in the same states. One check
moves, and the fold should say so: `set-head` checked the typed name against a fetched branch; `symbolic-ref`
checks nothing. The build's next fetch now names a wrong branch (the `mian` run).

## Not checked
- The CLI end to end: I called `collect` with a scratch root, every non-git command refused, and read
  `errors["merged"]`. The page, `--landed` and the print with no build (`goal-tree.py:3374`, `:7061`) were not run.
- A network remote, credentials, `insteadOf`; a git older than 2.49; `remote.origin.followRemoteHEAD` not default.
- Names a shell would change; the placeholder left in, typed into a shell; a hook that refuses Message 2's first fork.
- The suites and the mutation sweep: the worktree was not changed, so nothing was run.
