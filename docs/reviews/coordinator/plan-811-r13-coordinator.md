# Round 13 — `plan-811` — coordinator — backticks remove one layer of backslashes before re-parsing; the trigger now reads up to 6 layers

```yaml
round: 13
fixes_nontrivial: true
subject: plan-811
halves:
  codex: skipped
  claude: ran
findings:
  - {id: R13-1, severity: Blocking, aim: deliverable, fix_induced: false, component: classifier, disposition: fixed}
  - {id: R13-2, severity: High, aim: deliverable, fix_induced: false, component: classifier, disposition: filed}
  - {id: R13-3, severity: Low, aim: deliverable, fix_induced: false, component: classifier, disposition: fixed}
```

REVIEW GAP: codex — alternation (round 13 is the Claude half).

Claude reviewed `393eef19`: `docs/reviews/claude/plan-811-r13-claude.md`, 1 BLOCKER, 1 High, 1 Low, NOT CONVERGED. Rows 44 and 45 re-ran and matched the plan.
R13-1: inside backticks bash removes the backslash before `\`, `` ` `` and `$`, so `` `g$'\\x68' pr create` `` ran gh trigger-free (7 of 7 forms). Not fix-induced:
P21's claim that nothing else is removed before tokenising was false for command substitution. Fold `21be4f3d`: the text is also read with one layer of
backtick unescaping removed (incl. `\"`), up to 6 layers, union only; past 6 a remaining backtick fires. man bash 3.2: `$(…)` removes no backslashes; other
re-parse contexts (bash -c, eval, piped here-documents) are run-time and caught by the same reading. Fuzz with backtick wrapping: seed 1111 1,089 starts /
0 misses (round 12's code missed 251), seed 2 0 misses, base 0. Row 45 0 letter-losing. Corpus 3,078 / 1,287 (3.21%) unchanged.

R13-2 (High, FILED, coordinator decision under P20's alias class, spec line ~390 "an alias is not seen"): `git -c help.autocorrect=immediate psh` pushes —
git resolves the subcommand at run time (autocorrect, git alias, a `git-*` program). Named in Bounds. R13-3 (Low): `${x:-gh}`, `$1gh` named in the not-seen list.
