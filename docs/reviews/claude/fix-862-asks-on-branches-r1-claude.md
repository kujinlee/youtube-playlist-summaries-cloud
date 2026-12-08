Reviewed head: 5d3420e2c92a16f73681f0c1503583a29668676c
Verdict: NOT CONVERGED

Adversarial review, round 1, Claude half. Subject: backlog #862, `git diff 17267682..5d3420e2` (5 files), tree detached at
5d3420e2. Mandate: refute that NEEDS YOU now reads the asks on unmerged branches and in other worktrees without a false
"nothing waits on you".

## Findings

### R1-1 — HIGH — an ask on a branch that is on origin but not fetched is silently missed (`scripts/goal-tree.py:1825-1857`, with `collect`'s fetch at `scripts/goal-tree.py:2129`)

The reader takes the branch list from `git for-each-ref refs/heads refs/remotes/origin`, the refs this clone already
has. `collect` fetches only `origin master` (`run(["git", "fetch", "--quiet", "origin", "master"], root, 60)`), so a
branch pushed from anywhere else (another clone, a cloud session, a teammate) has no `refs/remotes/origin/<b>` and an
origin branch fetched earlier keeps its stale tip. Either way the ask is not read, and nothing is reported NOT READ:
the source looks fully read. That is the defect backlog #862 was filed for ("invisible until that branch merges"),
for one class of branch, and it breaks the change's own contract ("any source it cannot read is reported NOT READ").

Evidence (ran, `adv2.py` below): a bare origin; clone `a` pushes master; clone `b` pushes branch `fix-remote` holding
`docs/asks/2026-12-07-remote.md` (open); in `a` run exactly `git fetch --quiet origin master`, then `list_checkouts` →
`needs_from_asks` → `ask_copies` → `asks_with_copies`:

```
origin has: ['refs/heads/fix-remote', 'refs/heads/master']
shown: [] problems: []
```

Fix: fetch the branch refs too (`git fetch --quiet origin '+refs/heads/*:refs/remotes/origin/*'`, inside the same
60 s bound; collect already uses the network for `origin master`), and/or cross the open-PR list `collect` already
reads from `gh pr list` (add `headRefName,headRefOid`) against the local refs: an open PR whose head commit is not
present locally is `<branch> NOT READ (its head is not fetched)`. A fetch failure must turn into a NOT READ naming the
branches, not into the stale refs read as current. Add a case on the bare-origin world above.

### R1-2 — MEDIUM — "the newest copy decides" contradicts the store's own rule that an answer is permanent, and turns every stale copy into a false "open" (`scripts/goal-tree.py:1921`; the case "re-opened on a branch AFTER master answered it is OPEN")

`.claude/skills/needs-you/SKILL.md` and F1 in `scripts/check-ask-store.py` (`f1_problems`) make `## Answer` terminal:
an ask only grows, "a later change of mind is another note appended below the answer", a wrong ask is answered
("withdrawn: …"), never removed. So no legitimate copy can go from answered back to open: an OPEN copy that is newer
than an ANSWERED one is always a stale copy (a branch forked before the answer). The rule `max(time, -rank)` instead
lets such a copy win, and question 2 of the brief (what "newest" means) then has no stable answer, because every
input to `time` can be moved without the owner doing anything:

- a rebase or amend rewrites the committer time. Ran (`adv.py`, `s_rebased_old_open`): branch `b` edits A at
  t=1_700_000_500, master answers A at t=1_700_100_000 → A correctly hidden (`before`: only `z` shown); then
  `git rebase --force-rebase HEAD~2` on `b` at t=1_700_300_000 → `('2026-12-01-a', 'on branch b')` shown OPEN,
  with the owner's answer still on master.
- a branch that appends a note to its stale open copy after master's answer (F1 allows it: its base was open) re-opens
  it — exactly what the new case asserts as intended ("the rule is time, never 'an answer wins'").
- an uncommitted copy is timed by file mtime; a worktree created from a commit no ref reaches stamps every file "now".
  Ran (`s_detached_unreachable`): master answers A; a worktree detached at an orphaned commit with an open edit of A →
  `[('2026-12-01-a', 'uncommitted, in worktree wt')]` — shown open, and mislabelled "uncommitted" (it is committed).
- the reverse also misbehaves: an uncommitted ANSWER whose file keeps an old mtime (restored, `cp -p`) loses to the
  older open commit. Ran (`s_mtime_old`): `[('2026-12-01-a', 'on master')]` shown open.
- `core.autocrlf=true` makes every checked-out ask's bytes differ from its blob, so every committed ask in every
  worktree reads as an "uncommitted" copy timed by checkout mtime (ran `s_crlf`: `'uncommitted, in worktree wt'`).

All of these fail loud (an answered ask shown open), never quiet, hence MEDIUM, not HIGH — but they make the list nag
about answered decisions, which is how a NEEDS YOU list stops being read. Fix: the store's rule, not a clock: an ask
is answered when ANY readable copy is answered; otherwise it is open, labelled by the newest open copy (time only picks
the label). That deletes the clock-skew question, keeps every missed-open guarantee (an answered copy anywhere is the
owner's answer), and the "reopen" case inverts to "answered on master, still open on a stale branch → answered".

### R1-3 — MEDIUM — the worktree reads run outside the deadline that backlog #815 R2-CX-B1 put on every filesystem call on a checkout path (`scripts/goal-tree.py:1859-1905`)

`list_checkouts` resolves each worktree path in a daemon thread bounded by the shared `deadline`, and
`measure_worktrees` measures them under the same deadline, precisely because a path lookup can hang (R2-CX-B1). The new
`uncommitted()` then calls `os.path.isdir(p)`, `os.listdir`, `_read_ask_bytes` (`os.open`/`os.read`) and `os.stat` on
the same paths in the MAIN thread with no deadline. A worktree path that hung `measure_worktrees` (it returned CANNOT
RUN at the deadline, its thread still blocked) now blocks the page build itself, defeating the bound. Also the git
calls add up to 30+30+30+60 s plus 30 s per `git cat-file` winner (`asks_with_copies` `load`), past the Refresh's 60 s
bound the #847 folds measured against, though the real repository is fast (measured on this clone: 770 refs, 52
worktrees, 3557 unmerged commits — `rev-list --no-walk` 0.07 s, the branch `git log` 0.75 s). Evidence is by reading
the code (a hanging filesystem was not simulated). Fix: run the worktree pass under the `deadline` `collect` already
holds (the same thread-and-join pattern), and on expiry report `the worktrees' asks NOT READ (not read within N s)`;
share one budget across the git calls.

### R1-4 — LOW — a deleted (or renamed) ask on master makes NEEDS YOU NOT READ forever with a misleading reason (`scripts/goal-tree.py:1807-1818`)

The master read has no `--diff-filter`, so a deletion record (mode `000000`) becomes the newest "on master" copy; it
wins and `load` returns `not a regular file`. Ran (`s_deleted_on_master`):
`([], ['docs/asks/2026-12-01-a.md: not a regular file (on master)'])`. F1 refuses a deletion on a pull request, so this
needs a direct push or history from before the gate, hence LOW; but the reason names the wrong cause and nothing ever
clears it. Fix: a master record whose new mode is `000000` is `docs/asks/<name> was deleted on master (an ask is never
deleted)` — or skip it if a deletion is acceptable history.

### R1-5 — LOW — any stray file in ANY worktree's `docs/asks/` now makes the whole NEEDS YOU section NOT READ (`scripts/goal-tree.py:1859-1890`, `asks_with_copies` → `_judge_asks`)

Ran (`s_stray_file_other_worktree`): a `.DS_Store` in another worktree's `docs/asks/` →
`'docs/asks/.DS_Store: the name is not YYYY-MM-DD-<slug>.md … (uncommitted, in worktree wt)'`, so `errors["asks"]` is
set and the section reads NOT READ. The checkout's own directory already behaved this way; the change widens it from one
directory to every agent worktree (52 on this clone), where editor swap files and Finder metadata appear while an agent
works. Loud, not silent, hence LOW. Fix: keep it loud, but consider a name the gate cannot read as an ask being named
once per worktree without masking the asks that WERE read (it already does keep them — the cost is only that the whole
state reads NOT READ).

## Checked and not refuted

- Each of the 15 new mutations names its killing case by full name and goes red on it: all 15 applied on a copy
  outside the repository (control 707/707 green first); every one `named-case-red=True`.
- `EXPECTED_MUTATIONS["scripts/goal-tree.py"] == 674` equals the row count of `scripts/mutations/goal-tree.json` (674).
- `python3 scripts/goal-tree.py --self-test`: 707/707, rc 0.
- A squash-merged branch, a merged branch, an ask open on a branch and answered newer on master, a review worktree, a
  worktree directory deleted (`worktree … NOT READ (its directory is gone)`), the main checkout's uncommitted ask read
  from a worktree root: all behave as claimed (fixture cases plus `s_worktree_dir_gone`, `s_main_from_worktree_root`).
- A merge commit whose resolution re-opens an ask: shown, because path-limited history simplification follows the
  TREESAME parent (`s_merge_commit_reopen`). Not a finding.
- No network beyond `collect`'s existing `git fetch origin master`; no `gh` in the new code.
- Privacy: the page is written to `~/explainers/goal-tree.html` (outside the repository); the new code reads only
  `docs/asks/` in each checkout and never `.claude/plans/`. Problem lines carry absolute worktree paths, which stay on
  the local page.

## Commands run (rc)

- `git log --oneline -3; git diff --stat 17267682..5d3420e2; grep -n '^| 862 ' docs/backlog.md` — 0
- `git diff 17267682..5d3420e2 -- scripts/goal-tree.py` — 0
- `git --version; git refs verify; git log --raw … origin/master -- docs/asks/ …` — 0 (the trailing `cat .gitattributes`, absent, made the compound exit 1)
- `sed -n` ranges of `scripts/check-ask-store.py` and `scripts/goal-tree.py` — 0
- timing on this clone: `git for-each-ref | wc -l` (770), `git worktree list | wc -l` (52), `git rev-list --no-walk …` (0.07 s), the branch `git log … --not origin/master -- docs/asks/` (0.75 s) — 0
- `python3 scripts/goal-tree.py --self-test` — 0 (707/707)
- `python3 -I adv.py <tree>` (scratch `rv862/adv.py`: detached-unreachable, merge-reopen, deleted-on-master, rebase, old mtime, stray file, worktree gone, main-from-worktree, autocrlf) — 0
- `python3 -I adv2.py <tree>` (scratch `rv862/adv2.py`: the unfetched origin branch) — 0
- `python3 -I mut.py <tree> <copy> -1` (control, 707/707) — 0; `… 0 1 2 3 4 5 6 7` — 0; `… 8 9 10 11 12 13 14` — 0 (all 15 named cases red)
- `grep` of `.claude/skills/needs-you/SKILL.md` for the only-grows rule — 0

VERDICT: NOT CONVERGED
