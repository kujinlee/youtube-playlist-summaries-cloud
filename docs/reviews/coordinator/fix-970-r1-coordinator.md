# Round 1 — `fix-970` (backlog #970, the goal tree's agenda step states) — coordinator — folded

Both halves ran on head `3b031a0ad`. Codex: NOT CONVERGED (2 High, 3 Medium, 1 Info). Claude: 1 Medium, 4 Lows,
1 Info. Every finding is dispositioned below; the round-2 review reads the fold.

```yaml
round: 1
fixes_nontrivial: true
subject: fix-970
halves:
  claude: ran
  codex: ran
findings:
  - {id: R1-CX-H1, severity: High, aim: deliverable, fix_induced: false, component: agenda-step-source, disposition: fixed}
  - {id: R1-CX-H2, severity: High, aim: deliverable, fix_induced: false, component: branch-rows, disposition: fixed}
  - {id: R1-CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: branch-rows, disposition: fixed}
  - {id: R1-CX-M2, severity: Medium, aim: deliverable, fix_induced: false, component: derive-thread, disposition: fixed}
  - {id: R1-CX-M3, severity: Medium, aim: deliverable, fix_induced: false, component: agenda-step-source, disposition: declined}
  - {id: R1-CX-I1, severity: Info, aim: instrument, fix_induced: false, component: agenda-step-source, disposition: refuted}
  - {id: R1-CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: agenda-step-source, disposition: fixed}
  - {id: R1-CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: branch-rows, disposition: fixed}
  - {id: R1-CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: branch-rows, disposition: fixed}
  - {id: R1-CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: derive-thread, disposition: fixed}
  - {id: R1-CL-L4, severity: Low, aim: deliverable, fix_induced: false, component: branch-rows, disposition: fixed}
  - {id: R1-CL-I1, severity: Info, aim: deliverable, fix_induced: false, component: agenda-step-source, disposition: refuted}
```

## The findings

- **R1-CX-H1 (High, `:3309`) = R1-CL-M1 (Medium) — FIXED.** Two sides of one defect: the branch overwrote the stored
  `refs` with the declared status source. Old records therefore kept their mention-derived source (Codex), and
  the three consumers that read `refs` as "every key this step mentions" lost keys (Claude): goal tagging, the
  digest's `named` set, and the waits lookup. Now `refs` stores every mention again. `derive_agenda` re-reads the
  status source from the step's TEXT through `step_refs` at derive time, so a record written before this branch
  follows the same rule with no migration. The false BOUND in `parse_agenda`'s docstring is replaced. Cases:
  stored refs are the mentions; an OLD-shaped record with a merged PR among its mentions renders `next`, not ✅;
  `<goal slug> · backlog #N slice S1` still tags its goal and is not listed late; the waits lookup still answers.
- **R1-CX-H2 (High, `:2417`) = R1-CL-L2 (Low) — FIXED.** The same `gh pr list` call now asks for `headRefOid`
  and `isCrossRepository`. `branch_rows` reads `git show <headRefOid>:docs/backlog.md`, the PR's actual head
  commit, never a branch name. A fork PR is not read, and the note names it as "a fork's branch". A missing oid
  is reported as unread. A head commit that is not fetched is also reported as unread, with the reason. A row is
  therefore never attributed from the wrong branch, and never from a stale ref: an oid either resolves to that
  exact commit or it fails. Cases: a fork is not attributed and is named; a missing oid is named.
- **R1-CL-L1 (Low) — FIXED.** `collect` passes `fetch_why` into `branch_rows`. An unfetched head's note now
  says the fetch failed and why. Case: the fetch-failed collect fixture names PR #31 and the `git fetch` error.
- **R1-CX-M1 (Medium, `:2418`) = R1-CL-L4 (Low) — FIXED.** All the reads share one deadline,
  `BRANCH_ROWS_BUDGET_S = 10` s, which is well under the Refresh run's 60 s. Each read gets at most what is left
  (minimum 1 s, maximum 30 s). PRs reached after the deadline are named as unread ("the shared 10 s budget ran
  out"). Case: an injectable clock, ticks `[0, 0, 7, 11]` → PRs #31 and #32 read, PR #36 named; the timeouts
  given are `[10, 3]`.
- **R1-CX-M2 (Medium, `:1350`) = R1-CL-L3 (Low) — FIXED.** The filed and fated details are now composed
  independently in `derive_thread`. The filed clause replaces "no PR names it yet" instead of being appended to
  it, and every fate is still named beside a filed row. A filed row counts as live, so the state does not flip
  to superseded; only the fate's words show. One case each: filed + superseded →
  `backlog #500 filed in PR #31, not merged · superseded → backlog #41`; filed + an open PR → the PR detail kept.
- **R1-CX-M3 (Medium, `:11029`, the garble) — DECLINED: no code change.** Claude's I1 identified the reported
  string `backlog #967, backlog #968, backlog #docs/backlog.md`. It is the old step-4 CANNOT RUN message with its
  middle elided: `CANNOT RUN — backlog #967, backlog #968, backlog #`…`docs/backlog.md`. Stored refs were
  `[967, 968, 966]`, and the elided part is `966 is not a row of the Items table in `. No producer puts a path
  where a key's number belongs: `KEY_REF` and the `#(\d+)` read are digit-only, and the refs are integers. Part
  (2) of the branch removes that message for a row filed on an open branch. The property case stays as a guard
  against a future regression, and its mutation checks that it can fail.
- **R1-CX-I1 (Info) — REFUTED as a finding: no action.** Codex reports that the self-test passed (834/834) and
  that the full sweep was not run. That is a statement of what it ran, not a defect.
- **R1-CL-I1 (Info) — REFUTED as a finding: no action.** It is the evidence used for R1-CX-M3 above.

## Mutations

803 -> 819: 18 added, 2 retired, and 5 re-anchored to the new text with the same intent.

- **Retired:** "an unread open branch is not named" (its anchor is gone; four reason-named entries replace it)
  and "collect does not ask for each open PR's head branch" (the field is gone; two field-named entries replace
  it).
- **Re-anchored:** "two rows with one fate print it twice", "an agenda step naming a row or PR is NOT derived",
  "collect never reads the open branches", the head-commit field, and the fork field.
- **Added, per finding:**
  - CX-H1/CL-M1: the stored refs used as the source; parse storing the declared source; waits keyed on the
    declared source.
  - CX-M2/CL-L3: a fate hidden beside a filed row; the filed clause put beside "no PR names it yet"; the prior
    detail dropped.
  - CX-H2/CL-L1/L2: the branch name read instead of the oid; a fork read; a fork, a missing oid, an unfetched
    head or a past-deadline PR not named; the fetch failure not said; collect not asking for the oid or the fork
    bit; collect not passing `fetch_why`.
  - CX-M1/CL-L4: no shared deadline; each read given the full 30 s.

**Run:** 38 entries were run through `run_mutations` on a staged copy of the tree, in five shards: every entry
whose name carries `970`, plus the two re-anchored older ones. Result: **38 killed, 0 survivors**. The control
was the same tree's self-test, which passed 841/841. The other 781 goal-tree entries were not run locally (the
full `--only scripts/goal-tree.py` sweep is past the 10-minute local budget); CI runs them. Every anchor in all
118 manifests resolves exactly once (`--anchors`).

## Next

Round 2 (one half, alternation) reads the fold.
