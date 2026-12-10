# Round 3 — `fix-790-anchors-only` — coordinator — Codex NOT CONVERGED: the hook guesses which tree it is pushing, and the CI reader accepts YAML it cannot read. Both are THRASHING, so both get a redesign

```yaml
round: 3
fixes_nontrivial: true
subject: fix-790-anchors-only
halves:
  claude: gap
  codex: ran
findings:
  - {id: X3-H1, severity: High, aim: deliverable, fix_induced: true, component: pre-push-hook, disposition: fixed}
  - {id: X3-M1, severity: Medium, aim: deliverable, fix_induced: true, component: wiring-cases, disposition: fixed}
  - {id: X3-M2, severity: Medium, aim: deliverable, fix_induced: true, component: wiring-cases, disposition: fixed}
  - {id: X3-M3, severity: Medium, aim: deliverable, fix_induced: false, component: pre-push-hook, disposition: fixed}
```

REVIEW GAP: claude — alternation (round 2 was the Claude half).

**Subject:** `4d621b20`, the r2 fold. The review is `docs/reviews/codex/fix-790-anchors-only-r3-codex.md`, VERDICT: NOT CONVERGED.
- **Self-test:** 636/636.
- **Mutations:** the 8 new or re-bound ones each die by their named case.

**Findings:**
- **X3-H1** (fix-induced, from CL2-L1's points-back test). Two `.git` files can name the same git dir. Codex moved a worktree, copied a tree into its old path, and copied the `.git` file there too. The hook then read the copy and passed a push from the moved tree, whose anchor is unbound.
- **X3-M1** (fix-induced, from CL2-L3's step allow-list). `verify` can `needs:` a job that is skipped, so the anchor step never runs.
- **X3-M2** (fix-induced, from CL2-L3). An escaped key such as `"if": false` is compared as raw text, so a YAML parser reads it as `if:` while the reader sees nothing.
- **X3-M3** (not fix-induced; predates the branch). A checkout made with `git init --separate-git-dir` is refused, though its `.git` file points back.

## Phase 6, short form: can a redesign remove these?

Thrashing: `pre-push-hook` and `wiring-cases` carried fix-induced findings in r2 and r3. The test: *can a redesign remove it?* For both components, yes.

**The hook guesses which tree it is in, and it does not need to.** Git starts a pre-push hook with its working directory at the top of the work tree being pushed. That is git's documented behaviour for hooks in a non-bare repository. So `git rev-parse --show-toplevel`, run in the hook's own directory, IS the tree being pushed, and no recorded path has to be trusted.
- **What changes:** the `gitdir`-file read, `_points_back` and the `GIT_WORK_TREE` branch all go. In their place: `top=$(git rev-parse --show-toplevel)`.
- **When it refuses:** if that fails or prints nothing, which is the case for a bare repository or a `--git-dir` push from outside any tree.
- **What it dissolves:** X3-H1, because no recorded path is read, so no stale or duplicated one can be. X3-M3, because `rev-parse` understands `--separate-git-dir` and submodule-style `.git` files.
- **What r1–r2 found that this keeps:** an unresolvable tree still refuses.

**The CI reader tries to prove a negative over YAML, and that cannot terminate.** Every round adds a shape it misses: first `continue-on-error`, then quoting, then `needs` and escaped keys. A reader that enumerates what it REFUSES is always one shape short.
- **The redesign:** an ALLOW-LIST at every level, and any syntax it cannot read FAILS CLOSED.
  - The workflow may have only `name`, `on`, `permissions`, `concurrency`, `env` and `jobs`.
  - The `verify` job may have only `name`, `runs-on`, `timeout-minutes`, `env` and `steps`, so `needs`, `if`, `continue-on-error`, `strategy` and `defaults` are all refused.
  - The step may have only `name` and `run`.
  - Any key that is quoted, escaped, an anchor or alias (`&`, `*`, `<<`), or flow-style is refused as UNREADABLE, never compared.
- **Where it cannot help:** the reader still cannot check what GitHub itself does. The `on:` triggers the gate must cover are named in the case, and that bound is stated.

These two redesigns are folded as the r3 fix. Round 4 reviews the fold under the cap (§0 Q4c): only a BLOCKER gets fixed after that.

## ⟳ The premise was REFUTED in one layout, and the hook rule is amended

Before building anything, the fold agent tested the premise against real pushes under git 2.49.0.
- **Where it holds:** `--show-toplevel` names the pushed tree in every layout but one.
- **Where it fails:** a push given a git dir and no work tree (`git --git-dir=X`, or `GIT_DIR=X`). Git documents this case: it takes the current directory as the top, and `rev-parse` succeeds. So the refusal condition as written ("fails or is empty") never fires.
- **Why it matters:** run from inside ANOTHER checkout, the hook would read that checkout's anchors. That reopens r1's X-H2.

**The amended rule:** accept `top=$(git rev-parse --show-toplevel)` only if git, run in `top` with `GIT_DIR`, `GIT_WORK_TREE` and `GIT_COMMON_DIR` cleared, resolves the same `--absolute-git-dir` as the hook does. The two are compared as physical paths, and any mismatch refuses. Git does all the resolving, so no `gitdir` file or recorded path is parsed.

**Verified against real pushes:**
- **Reads the right tree:**
  - the main checkout, and a subdirectory of it;
  - a linked worktree;
  - both halves of X3-H1;
  - a relative-paths worktree;
  - a separate-git-dir checkout;
  - `--git-dir` plus a `--work-tree` that names the right tree.
- **Refuses:**
  - `--git-dir` from outside any tree;
  - `--git-dir` from inside another checkout;
  - `--git-dir` plus a `--work-tree` that names the wrong tree.
- **Evidence:** `f790-r3fold/premise.sh` and `premise2.sh` in the session scratchpad, with their logs.
