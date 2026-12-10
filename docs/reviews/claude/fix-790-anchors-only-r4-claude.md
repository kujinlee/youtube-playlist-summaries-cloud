Reviewed head: e8168dd1e16668b3a40265ccec38752c2dfedd71

# Round 4 — `fix-790-anchors-only` — Claude half (adversarial), under the round cap

**Subject:** the r3 fold `e8168dd1`. It redesigned `.githooks/pre-push` (which tree is read) and `anchors_ci_problems` in
`scripts/check-plan-code.py` (the W-1 `ci.yml` reader, now an allow-list at every level that fails closed).
**Mandate:** refute that the fold closes X3-H1, X3-M1, X3-M2 and X3-M3, and that it introduces nothing new.
**Cap (§0 Q4c):** from r4, only a BLOCKER is fixed; everything else is FILED.

## What was run (all evidence under the session scratchpad `f790-r4-claude/`)

- **Self-test:** on a `git archive e8168dd1` copy with `node_modules` linked, 649/649 passed. Without the link, 3
  HARNESS_TREE cases fail for an ambient reason: `node_modules` is missing from an archive.
- **`--anchors` on that copy:** rc 0, 113 manifests, 8247 entries.
- **The 12 new r3 mutations:** each was applied by hand to a fresh copy and the self-test run. **All 12 die, each by
  its named case** (`mut.py`, indices 0–11).
- **The hook's new points-back clause:** I deleted `|| [ "$own" != "$gd" ]` by hand. It dies by "`git --git-dir=… push`
  from inside ANOTHER checkout REFUSES". No manifest can target the hook, which `expected_mutations.py` already states.
- **X3-H1, X3-M3, the subdirectory push and the two `--git-dir` refusals:** these are the fold's own real-push cases,
  and they pass in the self-test above.
- **CI reader:** I wrote variant `ci.yml` files (`ci_attack.py`), read each with `anchors_ci_problems`, and parsed
  each with the repo's own `node_modules/js-yaml` (`parse.js`) to see what a YAML parser makes of it.
- **Hook:** real pushes to a local bare remote, run from a script file (`hook_attack.sh`). The same script was run
  against the r2 hook (`4d621b20`) to decide which findings the fix caused (`hook_attack2.sh`).

**X3-H1, X3-M1, X3-M2, X3-M3: closed as reported.** Codex's exact fixtures are now refused or read correctly, and
each case is killed by its mutation. The findings below are NEW shapes.

## Findings

### CL4-B1 — BLOCKER — fix_induced: no (predates the fold)

**Where:** `scripts/check-plan-code.py:2478-2483` (`anchors_ci_problems`, the job-key loop).

**What is wrong:** the reader assumes the `verify` job's keys sit at indent 4. A line at indent 4 is a job key, and a
line at indent 6 or more is taken to be UNDER a job key and is never read. YAML lets a mapping use any consistent
indent. So if the whole `verify` body is indented two more spaces, every job key is at indent 6, and none of them is
ever compared with the allow-list. The step reader (`_steps`) does not care about the indent, so it still finds the
W-1 step and is satisfied.

**Failing input:** the real `ci.yml`, with the `verify` body re-indented +2 and `if: false` added (`A_indent6_if.yml`):

```yaml
  verify:
      if: false
      runs-on: ubuntu-latest
      timeout-minutes: 30
      steps:
        - name: check-plan-code anchors (every manifest)
          run: python3 scripts/check-plan-code.py --anchors
        # (every other step is re-indented the same way)
```

- **The reader:** `anchors_ci_problems(...)` returns `[]`.
- **js-yaml** reads `jobs.verify` as `{if: false, runs-on, timeout-minutes, steps}`, with the W-1 step present.
- **On GitHub:** the job is skipped, a skipped job fails nothing, and the run is green with the anchors never
  resolved.
- **Control:** the same `if: false` at indent 4 (`B_control_if4.yml`) is reported.
- **Same hole, other keys:** `needs:` (X3-M1), `continue-on-error:`, `defaults:` and `strategy:` all pass the same
  way. X3-M1 and X3-M2 are closed only at indent 4.
- **Why fix_induced is no:** r2's reader had the same hard-coded `^    \S` filter. The fold kept that assumption, and
  added an "odd indent" UNREADABLE branch that covers indents 1–5 only.

**Suggested fix:** take the job's key indent from the FIRST non-blank, non-comment line of `body`.
- If that indent is not 4, report UNREADABLE (fail closed). Every other line at that indent is a job key.
- Also refuse a `verify` body that has no key line at that indent.
- Add a case with this fixture and a mutation that drops the check.

### CL4-M1 — MEDIUM — fix_induced: yes for the GIT_DIR half (r2 refused it); no for the `--work-tree` half (r2 passed it too)

**Where:** `.githooks/pre-push:38-44`, the points-back test.

**What is wrong:** the test accepts `top` when git, run in `top` with `GIT_*` cleared, finds the same git dir. It
never checks that `top` is the ROOT of that tree. A directory nested inside the checkout finds the same git dir by
discovery, so it is accepted, and its anchors are read instead of the checkout's.

**Failing input** (`hook_attack.sh`, scenarios a1 and a2):
- **The world:** a repository `R` whose committed anchor is unbound, with an untracked nested copy `R/copy` whose
  anchors resolve.
- **a1:** `cd R/copy && GIT_DIR=R/.git git push …` → **rc 0** ("1 entries read under …/R/copy").
  - Under the r2 hook this was rc 1, because r2 read `R`. So this half is fix-induced.
- **a2:** `git --git-dir=R/.git --work-tree=R/copy push …` → **rc 0**.
  - The r2 hook also passed this one.
  - The coordinator's r3 premise table says "`--git-dir` plus a `--work-tree` naming the wrong tree" REFUSES. That
    holds only for a wrong tree OUTSIDE the checkout.
- **Control:** from `R` itself the push is refused (rc 1).

**Why MEDIUM and not BLOCKER:** in both a1 and a2, git ITSELF names `R/copy` as the work tree: `GIT_DIR` with the
current directory as the top, or an explicit `--work-tree`. So the hook reads the tree git names, which is its stated
contract. The pushed commits are not read in any layout. That is r1 CL-L4's stated bound, and a far easier route
through it exists: pushing a branch that is not checked out passes with an unbound commit (scenario b2, rc 0). CI's W-1
step is the backstop for both. If the coordinator reads the cap's BLOCKER definition literally (a concrete push that
passes with an unbound anchor), this qualifies. The fix is one clause.

**Suggested fix:** additionally require `(unset GIT_DIR GIT_WORK_TREE GIT_COMMON_DIR; cd "$top" && git rev-parse
--show-toplevel)` to equal `top`, both compared after `pwd -P`. Under that rule a1, a2 and a3 refuse. The main
checkout, its subdirectories, linked worktrees and `--separate-git-dir` checkouts are unaffected, since in each of
them discovery returns `top` itself.

### CL4-L1 — LOW — fix_induced: yes

**Where:** `.githooks/pre-push:38-44`.

**What is wrong:** a push run from INSIDE the `.git` directory is now refused ("top: none").
- **Failing input:** `cd C/.git && git push …` on a clean checkout → rc 1 (scenario b1).
- **Under r2:** rc 0, and it read `C`. This is a regression.

**Why LOW and not BLOCKER:**
- It fails closed and names its cause, and `cd ..` is the remedy.
- In that directory git itself has no work tree: `--show-toplevel` fails, and `git status` says it must be run in a
  work tree.
- So it falls under the fold's stated bound that a push with no tree refuses, the same as a bare repository.

**Suggested fix:** none required. State it beside the bare-repository bound in the hook comment and in
`docs/process-checklists.md`.

### CL4-L2 — LOW — fix_induced: no (the bound text is new; the route predates the branch)

**Where:** `scripts/check-plan-code.py:2447` (the BOUND line in `anchors_ci_problems`), and the *Bounds* section of
`architecture-review-2026-12-09-fix-790-hook-and-ci-reader.md`.

**What is wrong:** the departure that refuses a workflow-level `env:` gives BASH_ENV as its reason. But any EARLIER
step in `verify` can run `echo "BASH_ENV=…" >> "$GITHUB_ENV"`, and so reach W-1's bash by the same route. An earlier
step can also prepend a `python3` shim through `$GITHUB_PATH`, or overwrite `scripts/check-plan-code.py`. The reader
checks no other step's `run:`, and cannot.

**Failing input:** insert, before W-1:

```yaml
      - name: x
        run: echo "BASH_ENV=/tmp/e" >> "$GITHUB_ENV"
```

together with a file whose content is `exit 0`. `anchors_ci_problems` returns `[]` (measured: `ci_attack.py`,
`L2_github_env`).

**Suggested fix:** keep the departure. It is sound, and stricter costs nothing today. Name this route in the stated
bound ("an earlier step of `verify` can change W-1's environment or the checker; only review sees that"), so the
bound does not imply that refusing workflow `env:` closes BASH_ENV.

## The deliberate departures

- **No workflow-level `env:`:** sound.
  - The real `ci.yml` has no top-level `env:` (its top-level keys are `name`, `on`, `concurrency` and `jobs`), so the
    allow-list refuses nothing in use.
  - The reason is correct, but incomplete; see CL4-L2.
- **No job `name:` or `env:`:** sound.
  - The real `verify` job uses `runs-on`, `timeout-minutes` and `steps` only.
  - A future benign addition fails CI loudly, naming the key. That is the right failure direction for an allow-list.
- **`defaults` allowed nowhere:** sound. Its refusal is killed by a mutation at the workflow level, and the job-level
  case also covers it, at indent 4 only (CL4-B1).

VERDICT: NOT CONVERGED
