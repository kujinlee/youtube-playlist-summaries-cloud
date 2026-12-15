# Architecture review (Phase 6) — how `--owner-list` names the commit of the backlog it counts (backlog #471 slice S1)

Convened 2026-12-15 by `check-merge-ready.py --pr 757`, which holds PR #757 with *thrashing armed: component
'owner-list-cli' carried fix-induced findings in both r2 and r3*
(`docs/reviews/coordinator/status-s1-classify-r2-coordinator.md`, `…-r3-coordinator.md`). Subject:
`owner_list_main` in `scripts/backlog_status.py` at `cc85e56d5`. Nothing was implemented here; this document names
the change and slice S2 makes it. No ADR is reopened (none of `docs/adr/` covers this command).

## Verdict — THRASHING, in one mechanism: the label. The other Lows are independent

**The label is thrashing.** The command counts the working-tree file and prints a commit read separately, so
something must prove the two are the same file. Three rounds each replaced that proof, and each replacement had an
input it answered wrongly. The proof the round-3 review proposes next was built and measured here: it answers
wrongly in the unsafe direction. A different shape removes the proof, so by the method's one test (*can a redesign
remove it?*, `docs/review-method.md`) this is a mechanism defect.

**The rest is not.** R2-CX-L2 (invalid UTF-8), R3-CL-L2 (which repository `--root` resolves to) and R3-CL-L3 (a
history comment in the mutation harness) were not caused by one another, and each is a single-sentence or
single-line matter.

**Recommendation: merge S1 as it is.** Nothing in S1's code must change before the merge. What must change is the
instruction carried into S2: S2 does **not** apply the fixes the round-3 review proposes for R3-CL-L1 and R3-CL-L2;
it makes the redesign below, once, when it edits this function.

## The class

| Round | Finding | The proof that the counted file is the commit's | Input it answers wrongly |
|---|---|---|---|
| r1 R1-CL-L5 | an edited backlog is labelled with the bare HEAD | none | every uncommitted edit |
| r2 R2-CX-L1 (from the r1 fold) | a git-ignored backlog is labelled with the bare HEAD | `git status --porcelain` is empty | an ignored file (status does not list it) |
| r3 R3-CL-L1 (from the r2 fold) | a clean checkout under `eol=crlf` is labelled `+dirty` | the file's bytes equal `git show HEAD:./docs/backlog.md` | a file git rewrites on checkout |
| this review (from the r2 fold) | a commit landing between the two git calls gives a bare label for a file the named commit does not hold | the same | `rev-parse HEAD` and `show HEAD:` each resolve HEAD |
| the r3 review's proposed fix, not applied | — | `git diff --quiet HEAD` plus `git ls-files --error-unmatch` | an edited file under `skip-worktree` or `assume-unchanged`: **bare label** |

Severity stayed at Low in every round, which is the thrashing shape (`docs/review-method.md`, *Both shapes*): the
findings did not move from "cannot work" to "under-specified", they moved from one input to the next.

## Measured

Three versions of the script were run in a scratch copy of `scripts/` (not committed) over synthetic repositories
under the session scratchpad, git 2.49.0. **cur** is `cc85e56d5`. **P** is cur with the r3 review's proposed fix.
**A** is the redesign. Each fixture commits a two-row backlog; "edited" means a third row was added afterwards.

| Fixture | `git status` on the file | cur | P | A |
|---|---|---|---|---|
| clean | empty | bare, 2 rows | bare, 2 rows | commit, 2 rows |
| edited, unstaged | ` M` | `+dirty`, 3 rows | `+dirty`, 3 rows | commit, 2 rows |
| edited, staged | `M ` | `+dirty`, 3 rows | `+dirty`, 3 rows | commit, 2 rows |
| git-ignored, never committed | empty | `+dirty`, 2 rows | `+dirty`, 2 rows | refused, rc 2 |
| `eol=crlf`, clean checkout | empty | `+dirty`, 2 rows (R3-CL-L1) | bare, 2 rows | commit, 2 rows |
| edited under `skip-worktree` | empty | `+dirty`, 3 rows | **bare, 3 rows — wrong** | commit, 2 rows |
| edited under `assume-unchanged` | empty | `+dirty`, 3 rows | **bare, 3 rows — wrong** | commit, 2 rows |
| `--root` a subdirectory of another repository, file untracked there | `??` | outer commit `+dirty`, 3 rows (R3-CL-L2) | the same | refused, rc 2 |
| the same, file committed in the outer repository | empty | outer commit, bare | outer commit, bare | outer commit |
| `GIT_DIR` names another repository | ` M` | that repository's commit `+dirty`, 3 rows (R3-CL-L2) | the same | that repository's commit, its 2 rows |
| a commit lands after `rev-parse` (a stand-in `git` on `PATH` commits the staged third row once `rev-parse` has answered) | — | **first commit, bare, 3 rows — wrong**: the first commit holds 2 | not run | first commit, 2 rows |

Two things follow.

- **cur is sound except for the race.** In every other fixture a bare label appears only where the counted bytes
  are the named commit's bytes. The race is a few milliseconds wide and needs a commit in the same checkout; it is
  Low, and it is the fourth input of the class, not a reason to hold S1.
- **P would have been round 4's finding, and a worse one.** It trades a false `+dirty` for a false bare label. That
  is the measured reason the next change is a redesign and not a fourth proof.

## The redesign — count the commit's file

`owner_list_main` resolves HEAD **once** to a full commit id, reads `git show <id>:./docs/backlog.md`, and counts
**those bytes**. The label is that commit. There is no `+dirty` and no comparison.

```
sha  = git -C root rev-parse HEAD                      non-zero exit: refuse (as today)
blob = git -C root show <sha>:./docs/backlog.md        non-zero exit: refuse, "<sha> holds no docs/backlog.md"
count blob; print "Measured at <sha, 9 digits>: …"
```

- R2-CX-L1's inputs (untracked, ignored) become a refusal. R3-CL-L1 and the race cannot be stated: the label and
  the count come from one object.
- R3-CL-L2 changes form. With the file untracked in an enclosing repository the command refuses. With the file
  committed there, or with `GIT_DIR` set, the line names the commit whose file it counted, which is true. The
  r3 review's proposed check (`--show-toplevel` equals the root) is **not** added: it compares two paths, and on
  this machine a temporary directory has two spellings, so it would be the next comparison to get an input wrong.
  One docstring sentence states the bound instead: *the repository is the one `git -C root` resolves*.
- The every-read refusals (not UTF-8, unread line, short row, no rows, rows that do not reconcile) are untouched;
  they run on the blob's bytes.

**Cost, measured on the prototype:** 13 lines replace 12. With A in place the suite ran 29/33: the three cases that
moved are `a count over an edited backlog says its file is not the commit's`, `a count over a backlog HEAD does not
hold says its file is not the commit's`, and the `not utf-8` input of `the owner list refuses a backlog it cannot
read whole` (its fixture writes the bad bytes after the commit). The fourth red case was this review's own two
prototype files sitting in the scratch `scripts/` (the four-values walker saw them); it is not a result. The two
label mutations in `scripts/mutations/backlog_status.json` (the `+dirty` line's) are replaced, not re-anchored.

**What is given up:** a count of uncommitted edits. Nothing reads one. A search of `*.py`, `*.yml`, `*.json` and
`*.sh` at `cc85e56d5` finds no caller of `--owner-list` outside its own script; its one use in the plan is Task 2
Step 3 (copy the printed counts, with their commit, into the commit message), which is done. The flag's own help
text already says *measured at HEAD*. Task 3 moves the command onto `classify_rows` and Task 7 deletes it.

**The plan sentence that changes:** `--owner-list` "reads `docs/backlog.md` in the working tree" becomes "reads
HEAD's `docs/backlog.md`". It is an interface line of the plan, not of the approved spec.

### The alternative considered — keep the working-tree read and drop the commit

Print the counts with a hash of the bytes counted and no commit. It removes the class too and needs no git. It
was not chosen because Step 3's purpose is a count tied to a commit, and the caller would then tie it by hand,
which is where round 1 started.

## Refuting the verdict

The first conclusion was tested from the other side: *these are independent Lows in one component, the prose floor.*

- **For it.** Every finding is Low and cur fails safe outside the race. R3-CL-L1 itself says the docstring is
  accurate and offers "state the bound in the docstring" as a fix, which reads as under-specification. Under
  `eol=crlf` the counted bytes really are not the blob's bytes, so `+dirty` can be defended as true.
- **Against it, and deciding.** A sentence in the docstring would have closed R3-CL-L1 and left the race, which no
  sentence closes. The fix the round proposed instead fails on two more inputs, measured above. And the redesign
  dissolves four rows of the class table at once, where a prose-floor finding survives every reshaping.
- **Where the refutation holds.** R3-CL-L2 is not part of the chain (round 3 marked it not fix-induced, and it is
  about which repository, not about dirtiness). R3-CL-L3 is a comment in another component. R2-CX-L2 predates the
  folds. The thrashing is one mechanism wide, not the whole command.

## Per-finding disposition

| Finding | Caused by the previous fold? | Does the redesign remove it? | Kind | In S2 |
|---|---|---|---|---|
| R2-CX-L1 | yes (r1) | yes — refusal | mechanism | covered by the redesign; its case becomes a refusal case |
| R2-CX-L2 | no | no (already fixed) | branch coverage | nothing |
| R3-CL-L1 | yes (r2) | yes — cannot be stated | mechanism | the redesign; **not** `git diff --quiet` |
| R3-CL-L2 | no | in part — the label is always true of the bytes counted | bound | one docstring sentence; **not** the top-level check |
| R3-CL-L3 | yes (r1, a comment) | no — another component | editorial | add the missing history line |
| the race (this review) | yes (r2) | yes — one resolution of HEAD | mechanism | the redesign |

## Stop condition for the next round, committed now

After S2 makes the redesign, the review round that covers it applies these, in order:

1. **Fails if** any input makes the command print a commit that does not hold the bytes it counted. That is a
   BLOCKER for this function, and the response is the retreat in 3, not a fix.
2. **Fails if** the diff adds any comparison between the working-tree file and a commit, or a second resolution of
   HEAD, to this function. Refuse the change; do not review it for correctness.
3. **The retreat.** If round N+1 carries a finding in `owner-list-cli` caused by the redesign's own fold, the commit
   is removed from the printed line (counts only, the alternative above) and no further round is spent on the
   function. It is deleted in Task 7.
4. Any other finding on this function that is not a false label is FILED, not folded, for the same reason.

**What would show this review wrong:** a caller that needs the count of an uncommitted backlog. None exists at
`cc85e56d5`; if S2 creates one, it takes the alternative (a content hash, no commit), not a fourth proof.

## Not written down until now

- The label's meaning. Round 1 said "the file counted is not the commit's"; the code after round 2 means "the bytes
  differ from HEAD's blob"; round 3 read it as "git would call the file modified". Three meanings, one word. The
  redesign has no such word.
- `--owner-list` is transitional (Task 7 deletes it). Rounds 2 and 3 treated it as a lasting interface.

**Bounds of this review.** One component, one function. The classifier, the ask's text and the mutation manifest
were not re-reviewed. The scratch prototypes were run on macOS with git 2.49.0 only; CI's git was not exercised.
