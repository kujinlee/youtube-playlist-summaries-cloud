# Round 5 — `land-1208` — coordinator — Codex half (past the cap); CONVERGED (both BLOCKER claims are the branch's intended changes; one MEDIUM filed)

```yaml
round: 5
fixes_nontrivial: false
subject: land-1208
component: launcher-checks
fix_induced: true
halves:
  claude: gap
  codex: ran
findings:
  - {id: R5-CX-B1, severity: Blocking, aim: instrument, fix_induced: false, component: launcher-checks, disposition: refuted}
  - {id: R5-CX-B2, severity: Blocking, aim: deliverable, fix_induced: false, component: run-hook-launcher, disposition: refuted}
  - {id: R5-CX-M1, severity: Medium, aim: instrument, fix_induced: true, component: launcher-checks, disposition: filed}
```

Header note (per-finding fields added after the fact): R5-CX-B1 and R5-CX-B2 are refuted, so neither records a defect
a fold introduced (`fix_induced: false`). R5-CX-B2 is `aim: deliverable` and `component: run-hook-launcher` because it
is about where the launcher routes a usage hook (backlog #829's change), not about a check that measures it.

REVIEW GAP: claude — alternation. Claude took round 4; the Codex half reviews the round-4 fold `1ebb23b9`.

The review is `docs/reviews/codex/land-1208-r5-codex.md`: check-run-hook 261/261, t11 41/41, a 3-copy load test with no
false red, both hand-applied fold mutations killed. Alarms of 2, 3, 4 and 6 s each give six row-19 faults; a fourth call
on the owner arm gives counts `{separate: 3, owner: 4}`, charge 20 and site count 4. Every launcher the round-4 decisions
named is refused.

## Why the two BLOCKER claims are refuted

**R5-CX-B1 (flagged `b1d917b48070`, `8121e685925e`).** Master's row 19 parses ONE literal alarm expression,
`... exit 127' (\d+) git`, and computes no term when it finds anything else. The branch's launcher arms a second
expression, `"$secs"` (`.claude/hooks/run-hook.sh:119`), on purpose: the registry lookup got its own 1 s alarm in the round-1
fold `3d96e3c9` (R1-CX-H1). So master's parser refuses the branch's OWN launcher, and any launcher of that shape; no
branch can both carry that change and refuse what master's parser refused. That is the intended change, not a loosening.
The extra unarmed `/usr/bin/git` inside a redefined `git_clean` is the PATH-bypass call already filed as R4-CL-M1, and
master's parser was blind to it on master's own launcher shape too (one literal alarm, three `git_clean -C` sites).

**R5-CX-B2 (flagged `c07b04ed90c7`).** With the working directory in a foreign checkout and `CLAUDE_PROJECT_DIR` naming an
exported project, master ran the FOREIGN checkout's usage hook; the branch runs the project's own. That routing is
backlog #829's purpose (`fix-829-hook-root`). The round-4 Claude half reached the same answer with its own fixture. The
rc difference is which hook's verdict is read; the branch reads the right one.

## Filed

**R5-CX-M1.** A run with one HIGH and one LOW reading is re-run, and a clean re-run then passes, so a high reading is not
always red at once. Only a launcher whose armed alarms CHANGE between runs reaches this: a fixed launcher reproduces the
same readings, so its low reading exhausts the 3 re-runs and is red. Filed to the backlog: a high reading in any attempt
should be red. This is the third round in a row with a finding caused by the previous fold in `launcher-checks`. It is
not folded (past the cap, not a BLOCKER), and it is reported to the owner.
