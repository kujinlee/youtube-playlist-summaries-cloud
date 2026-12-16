# Round 2 — `fix-970` (backlog #970, the goal tree's agenda step states) — coordinator — folded

One half ran (alternation): Codex, on the r1 fold. NOT CONVERGED (1 High, 1 Medium caused by the r1 fold, 1 Low older
than the branch). Every finding is dispositioned below; the round-3 review reads this fold.

REVIEW GAP: claude — alternation

```yaml
round: 2
fixes_nontrivial: true
subject: fix-970
halves:
  claude: gap
  codex: ran
findings:
  - {id: R2-CX-H1, severity: High, aim: deliverable, fix_induced: true, component: agenda-step-source, disposition: fixed}
  - {id: R2-CX-M1, severity: Medium, aim: deliverable, fix_induced: true, component: branch-rows, disposition: fixed}
  - {id: R2-CX-L1, severity: Low, aim: deliverable, fix_induced: false, component: branch-rows, disposition: fixed}
```

## The findings

- **R2-CX-H1 (High, `:3353`) — FIXED.** Codex marked this fold-caused: r1's fold kept the waits lookup keyed on
  the step's stored MENTIONS, and its case and mutation pinned that. `derive_agenda` now looks waits up by the
  declared source (`step_refs(text)`), the same key set the state follows. Stored mentions still drive goal tags and
  the digest's `named` set. Checked first: `step_refs("backlog #12 · watch PR #20")` returns `[["backlog", 12]]`, so
  backlog #12 is unambiguously the source and PR #20 is context. Case: a wait on a thread whose refs are only
  backlog #12 makes that step ❌ blocked. A thread naming only PR #20 does not block it, and neither does a thread
  naming both keys (Codex's converse) or no thread at all: each reads ⬜ next. `parse_agenda`'s docstring no longer
  lists the waits lookup as a use of the stored mentions.
- **R2-CX-M1 (Medium, `:2446`, caused by the r1 fold) — FIXED.** Each read is now given `min(30, left)`, the
  fractional time left, with no `int()` rounding it down. A new `_head_unread_why` names why a failed
  `git show <oid>:docs/backlog.md` failed:
  - **a timeout** (exit 124 from the runner): "reading its head X timed out after 3.5 s", using the time this
    function gave the read, not the child's text;
  - **a head not in this clone**: `git cat-file -e <oid>` exits 1 (measured: 1 for an absent object, 0 for a
    present one, 128 for an absent path). The fetch failure is still said when there was one;
  - **a head with no backlog file**: the object is present, and `git cat-file -e <oid>:docs/backlog.md` exits 128;
  - **git's own error**: the object and the path are both present, so the reason is git show's exit and message.

  A probe that cannot answer (no time left, a timeout, or any other exit) leaves git show's own exit and message
  as the reason. "Not fetched" is never the default. The probes share the one deadline. Cases: one case covers six
  worlds (timeout, not fetched, no file, git error, an unanswering probe, no time left to probe) and asserts each
  reason and each timeout given (3.5 s). The deadline case now ticks 6.5, so it pins a fractional 3.5 s.
- **R2-CX-L1 (Low, `:1345`, older than the branch) — FIXED.** The missing-row arm is now part of the composed
  arm. CANNOT RUN keeps its state precedence (rule 1), and the branch-filed rows and every fate are named after its
  reason. The prior detail (for example "no PR names it yet") is not appended beside CANNOT RUN; only the filed and
  fated clauses are, as the finding asks. Case: `backlog #73, backlog #500, backlog #777` (superseded, filed in
  PR #31, missing) → `CANNOT RUN — backlog #777 is not a row of the Items table in docs/backlog.md · backlog #500
  filed in PR #31, not merged · superseded → backlog #41`. Two expectations in the existing r0 case for (2) also
  gained the filed clause, which is the intended change.

## Mutations

819 → 825: 6 added, none retired, 11 re-anchored to the new text with the same intent.

- **Added:**
  - the head read given whole seconds (`int(left)`);
  - a timeout not named;
  - every failure called "not fetched";
  - a missing backlog file not told from git's own error;
  - the object probe never asked;
  - a missing row hiding the filed rows and fates.
- **Re-anchored:**
  - "the waits lookup keys on the declared source" is now REVERSED. It is renamed "keys on the step's mentions, not
    its declared source" and expects the new High case;
  - "a step takes no `waits`";
  - "backlog #612: derived with no clock";
  - "a ref to a row the backlog does not have" (Codex 3);
  - "a fate hides a LIVE row's state";
  - "an agenda step … is NOT derived";
  - the garbled-key mutation;
  - "a branch-filed row hides another row's fate";
  - "a head not in this clone is skipped but not named";
  - "a failed fetch is not said";
  - "the full 30 s".

**Run:** 47 entries were each applied to a staged copy of the tree, and the goal-tree self-test was run on it. They
were every entry whose name starts with `970 `, including the 6 new ones, plus the 5 re-anchored older ones.
Result: **47 killed, 0 survivors**, and in each kill the named case is red. The control was the same staged tree
unmutated: 843/843 green. The other 778 goal-tree entries were not run locally; CI runs them. Every anchor in all 118 manifests resolves exactly once
(`--anchors`).

## Next

Round 3 (one half, alternation: Claude) reads this fold.
