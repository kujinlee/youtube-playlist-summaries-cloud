# Round 11 — `plan-811` — coordinator — a line continuation hid the `$` of an ANSI-C quote; continuations now read as join-or-split

```yaml
round: 11
fixes_nontrivial: true
subject: plan-811
halves:
  codex: skipped
  claude: ran
findings:
  - {id: F1, severity: Blocking, aim: deliverable, fix_induced: true, component: classifier, disposition: fixed}
  - {id: F2, severity: High, aim: deliverable, fix_induced: false, component: classifier, disposition: filed}
```

REVIEW GAP: codex — alternation (round 11 is the Claude half).

Claude reviewed `8949791c`: `docs/reviews/claude/plan-811-r11-claude.md`, 1 BLOCKER, 1 High, NOT CONVERGED. F1: `g$\<newline>'\x68' pr create --fill`
ran gh under bash 3.2 and was trigger-free (fix-induced by P21's fold). The reviewer EXTENDED the row-44 fuzz generator and found 168 such misses.

Fold `7889262e`: every backslash-newline is read as join-OR-split before either reading (plain deletion was measured unsound: `# x\<nl>git push`
runs git), and every `$` is deleted. man bash 3.2 names nothing else removed before tokenising. Fuzz on the plan's extracted code: base N=2000
seed 811, 1,077 starts, 0 misses; extended N=3003 seed 1111, 0 F1-class misses (round 10's code missed 274). Corpus 3,078 / 1,287 (3.21%) unchanged.

F2 (High, FILED): `echo push origin feat | xargs git` — a command word other than git runs git, P20's out-of-scope wrapper class; its price unmeasured.
