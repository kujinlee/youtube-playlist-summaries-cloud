Reviewed head: 70a82a1ecd8db82269839f4db94c90503acca627

# Round 3 — `fix-883-restored-bytes` — Claude half

Subject: `70a82a1e` (the round-2 fold, `git diff 5def0f81..70a82a1e`), base `21cc64a0`. The mandate was to refute
(1) the acceptance of R2-CX-H1, (2) the new `tail_verdict` wording, (3) the new case and its mutation, and (4) the gates.
None of the four was refuted. Two LOW findings, neither a blocker and neither a defect in what the fold changed.

## 1. R2-CX-H1 acceptance: no cheap extra condition exists, as far as the tree and the commit graph can show

**Claim tested:** that some cheap condition keeps the stacked squash-merge clear and refuses Codex's repro.

**Result: refuted by construction.** A stacked child that was BRANCHED from its parent's tip, or that merged its parent
as a FAST-FORWARD (which is what the self-test fixture at `scripts/check-review-recorded.py:3283-3286` does: `kid` is
created at `_b883` and merges `parent` before it has any commits of its own), has the same commit graph and the same
trees as Codex's repro. In both, `base -> E -> R` on the branch, `base -> E'` on master with E' having E's tree, then a
merge of master and a resolution back to R. The two differ only in commit messages. So any rule that reads only trees
and topology gives both the same answer.

I prototyped the most plausible cheap condition anyway: **count master's entry as held only when a commit OFF the
round's first-parent chain wrote it**, meaning it arrived by merging another branch. I monkeypatched
`_round_history` in a scratch driver; no tracked file was edited:
`/Users/kujinlee/.claude-tmp/claude-501/s/001930516083/scratchpad/r883r3/proto.py`.

| Scenario | as shipped (`orig`) | with the side-branch condition (`side`) |
|---|---|---|
| Codex repro (the branch writes master's future bytes itself) | CLEARED | charged |
| stacked, the child merges its parent (fast-forward) | CLEARED | **charged: a false refusal** |
| stacked, the child branched from its parent's tip | CLEARED | **charged: a false refusal** |
| self-test with the condition applied | 365/365 | **363/365**: `#883 R1-CL-H1 FAILS IF, real git: a stacked branch whose parent was squash-merged clears` and the `_round_history` parse case |

Commands: `python3 -I proto.py <worktree> orig` and `python3 -I proto.py <worktree> side selftest`.

The condition brings back exactly the false refusal that R1-CL-H1 removed, on the fixture built from
`build-811-s1-t8`. Without a lineage signal that survives a squash, which git does not record, the content-not-lineage
bound is the one that can be held. **The acceptance stands.**

**Is the bound written where it would be read?**
- `round_held_master`'s docstring (`:1101-1106`) and the SCOPE text (`:101-105`) are accurate. Both state the
  repro's exact shape: bytes written before the round, then undone after master is merged.
- The author of a REFUSED branch reads the refusal, which names master's move (`:1185-1188`, "a revert of master's change that no round reviewed"), so that author gets it.
- The author of a CLEARED branch gets only the generic pass line. See R3-CL-L1.

## 2. `tail_verdict` wording: every combination reads true

I built ten inputs from `MasterMoved` and plain paths and printed the message for each (the inline script in the
CHECK table below):

| Rounds | Headline | Closest-round lines |
|---|---|---|
| 1 round, committed only | "committed after every one of them" | "never saw: x" |
| 1 round, master only | "none saw the guarded code about to merge." | "Master changed … y" |
| 1 round, mixed | "every one of them" | both lines, each under its own wording |
| 2 rounds, all committed | "every one of them" | "never saw" |
| 2 rounds, all master-only | "none saw …" | "Master changed" |
| closest is master-only, the other committed | "committed after 1 of them, and the other 1 lack only master's change since" | "Master changed" only |
| closest is committed, the other master-only | same headline | "never saw" only |
| 3 rounds: 1 committed, 2 master-only | "after 1 of them, and the other 2 …" | "Master changed" |
| closest mixed, the other master-only | "after 1 of them …" | both lines |
| 1 clean round + 1 master-only | rc 0, pass names `a` | (none) |

Every headline is true of its input. When every round has a committed-after path, the closest round has one too, so the
"never saw" line always backs up "every one of them". When `after == 0`, `committed` is empty for every round, so no
committed-after line can appear. A minor style point, not a finding: "the other 1 lack" is ungrammatical when the
count is 1.

## 3. The new case and its mutation

I applied the mutation (`after = len(tails) if committed else 0`) by hand to a copy of `scripts/` OUTSIDE the
repository (`/Users/kujinlee/.claude-tmp/claude-501/s/001930516083/scratchpad/r883r3/mut/`).
- **Baseline copy, unmutated:** 362/365. The 3 failures are environmental: the copy is not the repository. They are the
  gate-code derivation case and the two `merge-delta r4 BLOCKER` full-CLI cases.
- **Mutated copy:** 361/365. The same 3 failures, plus exactly one more:
  `#883 R2-CX-M1 FAILS IF: a master-only round is counted as committed after` (got `(True, False, False, True)`).
- The control case `#883 R2-CX-M1 control` stays green under the mutant, as a control should.
- Every one of the 145 edit anchors in `scripts/mutations/check-review-recorded.json` occurs exactly once in the
  script, and the manifest has 145 entries, which matches `EXPECTED_MUTATIONS`.

## Findings

### R3-CL-L1 — LOW — a branch cleared by the history bound gets no line saying so
`scripts/check-review-recorded.py:1649-1650` (`round_tails` drops a path when `round_held_master` holds) and `:1162`
(the pass message). A path cleared by `round_held_master` disappears from the tail, so the branch passes with the
generic "the final tree was in the tree handed to …". That line is TRUE: HEAD's bytes were in the round's tree. But the
coordinator's acceptance rests on the bound being "written down where an author reads it", and the author of a
cleared branch is never pointed at it. This repository has a precedent for exactly this: the r4 High at `:2561-2564`
required that a stacked pass NAME what cleared it, so that it is visible in the log. Codex's repro is the case where
that visibility would matter.
- **Shown by:** `python3 /tmp/review883-repro.py` from the worktree. It prints `tails: ({'r.verdict.json': []}, 0)`,
  and nothing in the tail result records that the history bound did the clearing.
- **Suggested fix:** carry a count or a list of history-cleared paths out of `round_tails`, and append one line to the
  pass, such as "cleared by the round's own history (stated bound, `round_held_master`): <paths>".
- **Caused by round 2's fold?** No. The clearing arrived in the round-1 fold (R1-CL-H1). Round 2 accepted the bound
  without surfacing it.

### R3-CL-L2 — LOW — two written statements of the refusal were not updated with the wording the fold fixed
- `scripts/check-review-recorded.py:116`, under FAILS IF: "every round this branch recorded has guarded code committed
  after it -> exit 1". Since #883, exit 1 also fires when every round lacks only master's change and nothing was
  committed after any round. R2-CX-M1 fixed exactly this false claim in the OUTPUT and left the same claim in the
  docstring (`after-fixing-search-for-the-class`).
- `scripts/mutations/expected_mutations.py:1374-1377`. The last `⟳` history note says `121 -> 130`, but the pin is
  `145`. Neither the round-1 fold's +14 nor round 2's +1 has a note, although every earlier change to this pin
  carries one.
- **Shown by:** `grep -n "committed after" scripts/check-review-recorded.py` (line 116), and
  `grep -n -B12 '"scripts/check-review-recorded.py": 145' scripts/mutations/expected_mutations.py`.
- **Caused by round 2's fold?** Partly. Both gaps predate round 2, but the fold touched both places (it rewrote the
  headline, and it bumped the pin 144 -> 145) without fixing either. No gate reads these comments, so there is no
  runtime effect.

No BLOCKER, HIGH or MEDIUM. Round 2's fold introduced no defect: its wording is true in every combination, and its
case and mutation work as named.

## CHECK / RESULT

| Check | Result |
|---|---|
| `python3 scripts/check-review-recorded.py --self-test` | 365/365, rc 0 |
| `/usr/local/bin/python3.12 scripts/check-review-recorded.py --self-test` | 365/365, rc 0 |
| `python3 scripts/check-sweep-growth.py --base 21cc64a0` | OK, growth 27.3 s against an allowance of 28 s, rc 0 |
| `python3 scripts/check-reference-namespace.py --base 21cc64a0` | OK, rc 0 |
| `python3 scripts/check-docs.py` | Documentation integrity OK, rc 0 |
| `python3 scripts/check-ratchet-contract.py` | OK, rc 0 |
| `python3 scripts/check-selftest-counts.py --only scripts/check-review-recorded.py` | verified, rc 0 |
| All 145 manifest edit anchors occur exactly once | yes (145 of 145) |
| The mutation, hand-applied in a scratch copy | only its named case goes red (baseline 362, mutant 361) |
| Codex repro `/tmp/review883-repro.py` | cleared (`tails: {'r.verdict.json': []}`), as the stated bound says |
| Side-branch condition prototype | refuses the repro AND both stacked shapes; self-test 363/365, so rejected |
| `tail_verdict`, 10 combinations | every headline true |

Each rc was read by itself, never through a pipe.

VERDICT: CONVERGED
