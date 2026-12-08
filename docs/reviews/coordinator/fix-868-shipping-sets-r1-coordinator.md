# Round 1 — `fix-868-shipping-sets` — coordinator — both halves; NOT CONVERGED (lost edges get no diagnosis)

```yaml
round: 1
fixes_nontrivial: true
subject: fix-868-shipping-sets
halves:
  claude: ran
  codex: ran
findings:
  - {id: R1-CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: branch_edges, disposition: fixed}
  - {id: R1-CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: branch_edges, disposition: fixed}
  - {id: R1-CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: branch_edges, disposition: fixed}
  - {id: R1-CL-L2, severity: Low, aim: instrument, fix_induced: false, component: branch_edges, disposition: fixed}
  - {id: R1-CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: renderer_note, disposition: fixed}
  - {id: R1-CX-L1, severity: Low, aim: deliverable, fix_induced: false, component: branch_edges, disposition: fixed}
```

Header note (aim, fix_induced and component added after the fact): what this branch SHIPS is the self-test's diagnosis
(`branch_edges`, `renderer_note` in `scripts/check-shipping-sets.py`), so a finding in what that diagnosis says is
`aim: deliverable`. CL-L2 asks only for cases and mutations at its two call sites, so it is `aim: instrument`.

The subject is `866d136c`. The halves are `docs/reviews/claude/fix-868-shipping-sets-r1-claude.md` and
`docs/reviews/codex/fix-868-shipping-sets-r1-codex.md`. Codex ran the full self-test, 216/216. Both halves killed
all six mutations in scratch copies. Both confirmed that no assertion was loosened and that the live edge set is unchanged.

CL-M1 and CX-M1 are the same finding: a branch that only LOSES an edge gets an empty list. The decisions below are binding on
the fold.

- **CL-M1 / CX-M1 / CL-L1.** `branch_edges` reports the DIFF of the edge set: the edges GAINED and LOST between the merge
  base and the working tree, each named. Compute the merge-base edge set by reading the merge-base tree (for example
  `git worktree add --detach` into a temp dir, or by feeding the merge-base blobs to the reader). Do not list every edge that
  touches a changed file. If the merge-base edge set cannot be computed, return a `NOT RUN: …` string, never `[]`. An
  empty diff with a red pin is itself worth saying: print "no edge moved since the merge base: the pin is stale on base".
  Cases: an edge gained, an edge lost through a rename, and an edge lost through a removed import. Each must be red on
  `866d136c` and green after.
- **CL-L2.** A case reads the DIAGNOSTIC OUTPUT at both call sites: the red pin's 4th element, and the NOTE line printed
  when the renderer is absent. A mutant that replaces `branch_edges(REPO, pairs)` with `[]`, or deletes `print(note)`, must
  die. Add both as mutations.
- **CL-L3.** `renderer_note` runs inside a guard: if it raises, the run prints a named CANNOT RUN line and the cases
  still run, as before this change. It must never be a traceback that kills the suite before case 1.
- **CX-L1.** Do not round-trip edges through the formatted `a -> b` string. Keep pairs as tuples until printing.

Every fixed finding gets a case that is red on `866d136c` and green after the fold. Update the declared count. Each new
mutation must be killed by its named case.
