Reviewed head: 13333a876bc7894163ead48d9577788b2b91e112

# fix-952-953 — round 1, Claude half

## Scope

`git diff e806c30af..HEAD` (3 commits): `scripts/prune-merged-worktrees.py` (backlog #952, rule 2's batch
clause: `contained_by`, `landed_in`, `evaluate(landed=)`, `_batch_world`), `scripts/goal-tree.py` (backlog
#953: `not_read`, `not_read_line`, `agenda_recap`, `agenda_html`, `agenda_context`), the two mutation
manifests and pins, `scripts/sweep-growth.jsonl`, `docs/backlog.md` rows 952-954. I set out to REFUTE the
builder's claims: graph-walk direction, unfetched heads, fork PRs, the 2 h hold, commits beyond the batch,
branch reuse, the HEAD race, and for #953 an unread checkout dropped, a running one hidden, or `nothing
running` printed while checkouts are unread.

## Findings

### M1 (MEDIUM) — a FRESH branch started at a squash-merged PR's head is archived; before this change it was KEPT

`scripts/prune-merged-worktrees.py:38-45` (docstring) and `:320-349` (`landed_in`), `:385-393` (`evaluate`).

The docstring says the clause never admits "a fresh branch with no commit of its own" and relies on the
`--not refs/remotes/origin/master` exclusion to make that true. That only holds when the branch was
started at a master commit. This repo SQUASH-merges, so every merged PR's head (and every commit of its
history) is outside `origin/master` and inside the walked graph. A new branch created at the tip of any
merged PR (a stacked follow-up, a worktree made with `git worktree add -b next <path> <merged-branch>`,
a branch made from a `land-*` tip) has `HEAD == that PR's headRefOid`, is `contained_by` it, and passes
rule 2 by the batch clause. Rule 4 does not stop it: no tracked change (untracked files are not looked
at, `--untracked-files=no`), and 0 commits missing from `origin/<branch>` (or, with no remote branch, the
live-HEAD recheck passes because HEAD is under the merged head).

**Failure scenario:** PR on `br-a` squash-merged 5 h ago. Someone starts `br-fresh` at `br-a`'s tip to
continue the work, maybe creates a few untracked files, and walks away (no process with its cwd there). The
next prune run archives it as `landed in br-a`. Before this branch: KEPT `no merged PR`.

**Evidence (scratch probe, outside the repo):**
`/Users/kujinlee/.claude-tmp/claude-501/s/810838017353/scratchpad/rv952/probe1.py` builds the script's own
`_repo` world, squash-merges `br-a` into master, then adds `br-fresh` (at `br-a`'s head, published) and
`br-freshnp` (at `br-a`'s head, never published). `--dry-run` output:

```
WOULD-ARCHIVE fresh (br-fresh) a5e77490fd41 [landed in br-a a5e77490fd41] -> ...
WOULD-ARCHIVE freshnp (br-freshnp) a5e77490fd41 [landed in br-a a5e77490fd41] -> ...
prune-merged-worktrees: WOULD-ARCHIVE 3, KEPT 0
```

The damage is bounded (a move, undo printed; a live cwd is still KEPT by lsof), which is why MEDIUM and not
HIGH, but it is exactly the "branch reused after landing" case the hunt names, and it contradicts the
clause's own written exemption.

**Fix (a hypothesis, not tested):** a HEAD that is EQUAL to a merged PR head of a DIFFERENT branch name is
a fork point, not a landed member — a batch member's tip is a parent of a batch merge commit, never the
batch head itself. Refusing the clause when `HEAD in merged and merged[HEAD].name != br` closes the
probe's case. It does not close a fresh branch started at an INTERIOR commit of another PR's history; the
fuller rule is "HEAD is a parent of a merge commit in the graph whose first parent is not HEAD" (a member
merged in), or restricting the clause to PRs whose `headRefName` is a batch name. Note the real dry run
admits `hse-d` via a PR on `harness-ships-elsewhere` at `HEAD == 284d9dc5833b`, i.e. a legitimate member
pushed under another name, so the equality rule as stated would KEEP that one (fewer archived, the safe
direction).

### L1 (LOW, test gap) — the batch world never squashes, so it cannot see M1's regime

`scripts/prune-merged-worktrees.py:1266-1316` (`_batch_world`). The batch helper `--no-ff`-merges members
into a detached worktree and pushes the result as `land-*`; master never receives it, by squash or
otherwise. In the real repo the batch PR is squash-merged into master, which is what puts every merged
head's history in the walked graph. The `inmaster` negative therefore tests only "at a master commit", not
"at a squash-merged head". Adding a squash of `land-old` into master plus a fresh branch at a merged head as
an adjacent negative would pin M1's fix.

### L2 (LOW, pre-existing, widened in reach) — the HEAD race when `origin/<branch>` exists

`scripts/prune-merged-worktrees.py:405-412`. The live-HEAD recheck runs only when `origin/<branch>` is
absent. With the remote branch present, a commit made AND pushed between the listing and the move leaves
`origin/<br>..HEAD` at 0, and the worktree is archived although its HEAD is no longer under any merged head.
Identical for the own-PR path before this change; it now also applies to batch members, which usually keep
their remote branch. Nothing is lost (a move, the commit is on the remote). Not a blocker; noting it so the
"HEAD moving between listing and move" hunt item has an answer.

### Refuted (looked for, not found)

- **Walk direction:** `contained_by` maps parent -> children and walks DESCENDANTS of HEAD, collecting merged
  heads among them — i.e. merged heads that contain HEAD. Correct. The graph lists every edge of every
  commit reachable from a present merged head beyond master (`rev-list --parents`, no pathspec, so no
  simplification), so the walk is complete.
- **Unfetched heads:** `cat-file --batch-check` prints `<oid> missing`; `ln.split()[1:2] == ["commit"]` drops
  it. Covered by the `gone-elsewhere` fixture and its mutation.
- **Fork PRs:** filtered by `isCrossRepository is False` in `landed_in`; `bfork` case and mutation.
- **Commit beyond the batch head:** not in any merged head's ancestry -> absent from `contained_by`'s answer
  -> `no merged PR`; `beyond` case.
- **Batch merged under 2 h:** every containing head's time is added to `heads`, and the hold reads `heads`;
  `brecent` case and mutation. Containment by a LATER stacked batch also holds (conservative).
- **Own open PR:** rule 1 still runs first on the branch's own name; `bopen` case.
- **goal-tree #953:** an `unread` or `ahead` unlisted checkout goes to `not_read` and `continue`s, so it is
  never a stray row; `building` ones stay rows; `gone` ones are filtered upstream at `goal-tree.py:1442`.
  `not_read_line` names every row (grouped by why, no label dropped); the page suppresses `nothing running`
  when `checkouts_not_read` is non-empty (`:4175`); the recap never says "Nothing" with them present
  (`:3179`). The CANNOT RUN branch takes precedence in the recap via `elif` — correct, since an unreadable
  listing subsumes it. The `("notread", ...)` kind added to `agenda_context` is not rendered twice on the
  page: `agenda_html` only renders the `stale` kind from that list (`:4191-4193`). The counts in the falsifier
  (`1 running and 0 owed ... (⚠ 2 checkouts NOT READ)`) match what the code computes.

## Checks run

- `python3 scripts/prune-merged-worktrees.py --self-test` -> `121/121 passed`, rc 0 (31 s).
- `python3 scripts/goal-tree.py --self-test` -> `784/784 self-test cases passed`, rc 0 (31 s).
- `python3 scripts/prune-merged-worktrees.py --dry-run` on the real repo (NOT the real mode) -> rc 0,
  `WOULD-ARCHIVE 33, KEPT 19`, matching backlog #952's closing note. Every WOULD-ARCHIVE row carries a
  `[landed in ...]` tag; KEPT rows are live cwd (8), current worktree, detached (5), unpushed commits (1),
  no merged PR (4).
- Scratch probe `/Users/kujinlee/.claude-tmp/claude-501/s/810838017353/scratchpad/rv952/probe1.py` (M1).
- Read: the full `evaluate`, `landed_in`, `contained_by`, `archive_one`, the #952 mutation entries; in
  goal-tree `worktree_build`, the `checkouts_active` producer (`:1430-1447`), `agenda_digest`, `agenda_recap`,
  `agenda_context`, the Running-now section of `agenda_html`.
- Not run: the mutation sweep (over the local 10-min budget; CI runs it).

## Verdict

One MEDIUM (M1): the batch clause archives a fresh branch started at a squash-merged PR's head, which the
clause's own docstring says it never does and which the previous code KEPT. Two LOWs.

VERDICT: NOT CONVERGED
