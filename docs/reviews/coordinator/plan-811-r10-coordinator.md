# Round 10 — `plan-811` — coordinator — a comment misled the quote pairing; every read is now pairing-free, falsified by a bash differential fuzz (P21)

```yaml
round: 10
fixes_nontrivial: true
subject: plan-811
halves:
  codex: ran
  claude: skipped
findings:
  - {id: R10-1, severity: Blocking, aim: deliverable, fix_induced: true, component: classifier, disposition: fixed}
```

REVIEW GAP: claude — alternation (round 10 is the Codex half).

Codex reviewed `944917fb`: `docs/reviews/codex/plan-811-r10-codex.md`, 1 BLOCKER, NOT CONVERGED. A comment line `# $'` misled both of round 9's
pairing reads, so `g$'\x68' pr create --fill` on the next line was trigger-free while bash ran gh (fix-induced by the r9 fold).

**Diagnosis:** the classifier had a fix-induced BLOCKER in rounds 6-10; rounds 8-10 share one shape — a read that pairs quotes needs bash's
grammar (comments, heredocs, nesting), and each fold's missing piece of grammar was the next hole. Comment tracking would have been the same move again.
**Coordinator decision P21** (owner AFK, owner may revisit; fold `786d330a`): every read is PAIRING-FREE — reading A deletes backslashes, quotes and
the quote-preceding `$`; reading B deletes the quotes and that `$` and decodes every backslash escape wherever it sits; the trigger fires if either
spells a start. The plan argues (not proves) reading B can only ADD letters. The falsifier is a DIFFERENTIAL FUZZ against real bash (Task 3 row 44):
N=2000, seed 811, 1,077 real starts, 0 misses; round 9's code missed 235 of 1,626 on the same generator. Corpus: 3,078 / 1,287 `unread` (3.21%) unchanged.
Bound: fuzzed on macOS bash 3.2 only; Linux bash 5 not measured (filed with the plan PR).
