# Round 3 — `fix-868-shipping-sets` — coordinator — Claude half; NOT CONVERGED — THRASHING, Phase 6 armed

```yaml
round: 3
fixes_nontrivial: true
subject: fix-868-shipping-sets
halves:
  claude: ran
  codex: gap
findings:
  - {id: R3-CL-H1, severity: High, aim: deliverable, fix_induced: true, component: edges_at, disposition: fixed}
  - {id: R3-CL-M1, severity: Medium, aim: deliverable, fix_induced: true, component: edges_at, disposition: fixed}
  - {id: R3-CL-L1, severity: Low, aim: deliverable, fix_induced: true, component: edges_at, disposition: fixed}
  - {id: R3-CL-L2, severity: Low, aim: instrument, fix_induced: true, component: edges_at, disposition: fixed}
```

REVIEW GAP: codex — alternation. The Claude half took round 3.

The subject is `f855a0e7`, and the review is `docs/reviews/claude/fix-868-shipping-sets-r3-claude.md`. The reviewer:
- ran the self-test (225/225);
- found no way to READ through a link to outside the temp dir;
- found that every refused link gets a NOTE, and that the fixpoint terminates;
- reported that the wrapper listed no flagged lines.

## Thrashing — answered: ARMED

The component in every finding is `edges_at`, the hand-written layout of the merge-base tree that round 1's fold added.
- Round 2's finding, R2-CX-M1 (a symlink laid out as a regular file), was caused by round 1's fold, which wrote every
  entry as a regular file.
- Round 3's findings were caused by round 2's fold:
  - R3-CL-M1: a `.py` link to a non-`.py` target is read as empty;
  - R3-CL-L1: a link to the tree root is refused;
  - R3-CL-L2: neither the absolute-path check nor the fixpoint has a case that kills its mutant.
- R3-CL-H1 is the same layout's: a tree entry named `..` is written outside the temp dir.

That is two consecutive rounds whose findings came from the previous round's own fix, in one component: the arming
condition. Phase 6 runs instead of a round 4 patch.

## The question for Phase 6

**Can a redesign remove the class?** Every finding is a way a hand-made layout diverges from what `git` itself checks out.
The hypothesis to test: check the merge base out with git into a temp work tree, using a temp index, for example
`GIT_INDEX_FILE=<tmp> git --work-tree=<tmp dir> checkout <mb> -- .` or `git worktree add --detach`. Then git's own rules
apply:
- git refuses a path with `..`, so H1 cannot happen;
- symlinks are made the way a checkout makes them, so M1 and L1 cannot happen;
- a gitlink becomes an empty directory.

The base set then equals what a real checkout would give, and the hand-written layout, its fixpoint and its NOTE
machinery are deleted.

The Phase 6 review must try to REFUTE this. It must answer:
- the cost per call;
- whether a checkout can leave state in the repository (the index, worktree metadata, hooks);
- what it does on a shallow clone;
- whether reads through an escaping link then match the live reader.
