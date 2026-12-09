Reviewed head: 0a1828ec176ed1b979b984d92b65d341d7040bdf

# Round 3 — `fix-829-hook-root` — Claude half

Subject: `git diff origin/master...HEAD -- .claude/hooks/run-hook.sh scripts/check-run-hook.py`, round-2 fold `0a1828ec`.
Mandate: refute each of the five contract clauses with a concrete input.

## What was run

- `python3 scripts/check-run-hook.py --self-test` on the worktree at `0a1828ec`: **234/234 passed, exit 0**.
- Six `git archive HEAD` copies outside the repo. Each mutant was applied by hand with an independent literal
  replacement (not the script's MUTANTS table), and `python3 scripts/check-run-hook.py` (the 129 worlds) was run on
  each copy. The unmutated copy gave `ok — every world as required`, exit 0. Every mutant exited 1, red on exactly the
  cases it names:
  - n4c (`printf 'rc=0\0'`): red on H1ERR, H1SLOW, H2PROJ, and also H1USAGE.
  - n5 (`not_run` before the no-project warning): red on W14 unset, W14 empty, F829REL, F829RELU, F829UNSET, H2UNSET
    and H2REL.
  - n6 (`?*` taken as absolute): red on F829REL, F829RELU and H2REL.
  - n8 (`| tr '\001' '\0'`): red on H1FORGE. It is also red on the four git-failure cases, because `tr` hides git's
    status. H1FORGE goes red from the forgery itself: git succeeds there, so `tr` returns 0 and the forged field
    matches.
  - n9 (the warning silenced): red on the same seven cases as n5.
  - n10 (`case $name in`): red on M1PLAIN and M1PLAINOUT.
- Edge worlds built with `edge.sh` in the session scratchpad, against the real launcher:
  - A registered worktree whose path holds a newline (`wt\nnl`): its own copy runs.
  - A registered worktree whose path holds glob characters and a backslash (`wt*[g]\x`): its own copy runs.
  - Three unregistered repositories whose names the glob `wt*[g]\x` would match, or nearly match (`wt*[g]y`, `wtAgx`,
    `wtgx`): the PROJECT's copy runs in each, so no pattern matching happens.
  - CLAUDE_PROJECT_DIR with a trailing slash, as a symlink to main, and as symlink plus slash: every routing is
    correct.
  - CLAUDE_PROJECT_DIR set to `.` or `''` in a registered worktree: its own copy runs, with the warning.
- Real repo: 53 worktrees, and `git worktree list --porcelain -z` takes 0.026 s, so the per-hook cost is negligible.

## Clause by clause

1. **Never NOT RUN where master runs a hook.** Not refuted. Every `root=$proj` reassignment needs an absolute project
   that the launcher command itself was loaded from: `${CLAUDE_PROJECT_DIR:-.}/.claude/hooks/run-hook.sh`. That
   project therefore holds `.claude/hooks/`. When git cannot list, or there is no usable project, the walked checkout
   keeps its own copy, as on master.
2. **A foreign checkout runs the project's copy.** Holds. Confirmed for three near-miss names, the forged
   `\001worktree` path (H1FORGE) and the prefix case.
3. **Only a whole `worktree <path>` field proves a worktree.** Holds for the reader:
   - `[ "$f" = "worktree $root" ]` is a `test` string comparison, not a pattern match. The glob-name worlds above show
     it.
   - Every field git emits carries a keyword prefix (`worktree`, `HEAD`, `branch`, `locked`, `prunable`, `bare`,
     `detached`), or is the empty record terminator. No field can equal `rc=0`.
   - The marker is always the last field read. A listing cut short by the alarm concatenates with the marker into
     `<partial>rc=142`, which is not `rc=0`.
   - The alarm lives in the perl/git process only. `printf` runs after git exits, in the substitution's subshell, and
     no alarm covers it, so there is no window in which the alarm kills the marker.
   - Even if the partial field plus marker happened to equal `worktree $root`, `last != rc=0` sends the walk to the
     warning path anyway.
   - One gap, R3-CL-L1: the listing is matched by PATH, not identity.
4. **git cannot answer, or no usable project ⇒ master's behaviour, with a warning.** Holds for an error, the alarm,
   unset, empty and relative. One gap, R3-CL-L2: git exits 0 but lists nothing.
5. **An exported project never calls git.** Holds for every hook except `ci-capacity*`. The header's wording overstates
   it there (R3-CL-L3). `exported=` is assigned before any use (line 101), so an inherited `exported=1` is reset.
   The `exported-` prefix makes no arm match, so every hook name other than usage/ci routes as before.

Cases whose expectation changed (W14 unset and empty, F829REL, F829RELU, F829UNSET):

- They now assert master's behaviour plus the warning. That is the contract's clause 4, not a weakening.
- F829RELU lost its `want_out=SYSTEM_JSON`. That is correct, because the hook now runs. It has no `want_err_lines`,
  but n5 and n9 kill it all the same.
- H2UNSET and H2REL add a gate that exits 2 in a registered worktree. That is a stronger test than before.

## Findings

### R3-CL-L1 (LOW): a stale registry entry re-occupied by an unrelated repository is "proven" (`.claude/hooks/run-hook.sh:162-171`)

- **Input:**
  1. `git -C main worktree add stale`
  2. `rm -rf stale`, with no `git worktree prune`
  3. `git init stale`, then add `stale/.claude/hooks/p.sh`
  4. From `stale` with `CLAUDE_PROJECT_DIR=main`, launch `p.sh`.
- **Observed:** `git worktree list --porcelain` still prints `worktree …/stale`, not marked prunable, because the
  registry's gitdir names `stale/.git` and that now exists as a directory. The launcher prints
  `RAN ROGUE stale-reoccupied`, rc=0.
- This is master's behaviour, so clause 1 holds. Clause 2 is defeated for a path the registry once held. The header
  bullet says "Not registered (… a pruned worktree): the project's copy". An unpruned stale entry is not covered and is
  not stated as a bound.
- **Fix:** state the bound in the header: identity is the registry's path, so a re-occupied path counts as registered.
  Do not add a check; `git worktree prune` is git's own answer.

### R3-CL-L2 (LOW): a git that exits 0 with an EMPTY listing routes a registered worktree to the project's copy (`.claude/hooks/run-hook.sh:171`)

- **Input:** a PATH shim `git` that exits 0 with no output for `worktree list` and defers to the real git otherwise.
  cwd is the registered worktree `wt*[g]\x`, and `CLAUDE_PROJECT_DIR=main`.
- **Observed:** `RAN main`, rc=0. Master runs the worktree's own copy. This is the 10-26 review's r1 loss: a worktree's
  gate is replaced by main's.
- A real `git worktree list` always prints at least the main worktree. A zero-field answer is therefore malformed and
  belongs with "git cannot answer" (clause 4), not with "proven foreign".
- The hook still runs, so this is not NOT RUN, and it needs a broken or wrapped git: LOW.
- **Fix:** treat `rc=0` with no `worktree ` field at all as could-not-list (one more condition on line 166). Add a case
  with an empty-listing shim.

### R3-CL-L3 (LOW): wording

- **Lines 22 and 196-198** say an exported project's hooks never ask git. A `ci-capacity*` hook still runs
  `git rev-parse` with an exported `CLAUDE_PROJECT_DIR`. Its branch never sets `exported`, and it then reaches
  `usage_not_run`, exit 1, as on master. This is correct behaviour, but the sentence is unscoped. Add "(not a
  `ci-capacity*` hook, which needs git's common dir and is NOT RUN there, as on master)".
- **Line 145:** `${proj:-unset}` prints `(unset)` for an EMPTY `CLAUDE_PROJECT_DIR`. The edge run above shows
  `CLAUDE_PROJECT_DIR (unset) is not an absolute path` when the variable was set to `''`. Print `(${proj:-empty or
  unset})`, or quote the value.

No BLOCKER, HIGH or MEDIUM finding. Every round-2 fix (R2-CX-H1, R2-CX-H2, R2-CX-M1) is confirmed by its case, and
each case is killed by its mutant.

VERDICT: CONVERGED
