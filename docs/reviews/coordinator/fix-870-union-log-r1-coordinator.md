# Round 1 — `fix-870-union-log` — coordinator — both halves; NOT CONVERGED

```yaml
round: 1
fixes_nontrivial: true
subject: fix-870-union-log
halves:
  claude: ran
  codex: ran
findings:
  - id: R1-CL-B1
    severity: BLOCKER
    disposition: fix
  - id: R1-CX-H1
    severity: HIGH
    disposition: fix
  - id: R1-CX-H2
    severity: HIGH
    disposition: fix
  - id: R1-CX-M1
    severity: MEDIUM
    disposition: fix
  - id: R1-CL-M1
    severity: MEDIUM
    disposition: fix
  - id: R1-CL-L1
    severity: LOW
    disposition: fix
  - id: R1-CL-L2
    severity: LOW
    disposition: accepted
```

Subject `a6eadc72`. Halves: `docs/reviews/codex/fix-870-union-log-r1-codex.md`,
`docs/reviews/claude/fix-870-union-log-r1-claude.md`. Both: self-test 302/302; the PR #714 control is red on
origin/master's script and green on HEAD's; 3 hand-applied mutations killed each. Both NOT CONVERGED on one
cause: the rule compares the log as SETS, and the sets come from two master sides.

**The decision — one rule replaces `log_lines_explained` (fixes B1, CX-H1, CX-H2, CX-M1, CL-M1, CL-L1):**
the log is compared as MULTISETS (`collections.Counter`) against ONE master side, the merge base of HEAD and
the base (`git merge-base <base> HEAD`, which `main` already computes). Once the branch has merged master,
master's rows are in that merge base, so master's rows need no second side, and a row copied from master's
tip without a merge is not in it. The round is cleared for the log only if ALL hold:
1. `Counter(HEAD) - Counter(merge_base)` ⊆ `Counter(seen)` — every copy the branch adds was seen by the round
   (a duplicate of a seen row, or a copy of a master row, is an EXTRA copy and charges: B1 F1/F2/F10, CX-H2);
2. `Counter(merge_base)` ⊆ `Counter(HEAD)` — no master row deleted (CL-M1);
3. `Counter(seen)` ⊆ `Counter(HEAD)` — no line the round saw is dropped;
4. the file's tree-entry MODE in HEAD equals the round's (CL-L1; the earlier mode BLOCKER stays fixed);
5. any of the three reads (seen, HEAD, merge base) failing → charge (CX-M1: no side ever reads as empty).
The `base`-side read and its argument plumbing go away. Each finding's fixture becomes a case that is red on
a6eadc72 and green after the fold.

- **R1-CL-L2** (reorder / a blank line after the round clears): ACCEPTED — the only consumer,
  `check-sweep-growth.py` `allowance()`, sums rows and ignores order. State the bound in the docstring;
  a blank line is a line like any other in the multiset, so it now charges as an extra copy.
