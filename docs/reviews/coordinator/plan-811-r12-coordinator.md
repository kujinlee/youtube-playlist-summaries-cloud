# Round 12 — `plan-811` — coordinator — a NUL escape truncates an ANSI-C quote; decoder now checked against bash over every escape form

```yaml
round: 12
fixes_nontrivial: true
subject: plan-811
halves:
  codex: ran
  claude: skipped
findings:
  - {id: R12-1, severity: Blocking, aim: deliverable, fix_induced: false, component: classifier, disposition: fixed}
```

REVIEW GAP: claude — alternation (round 12 is the Codex half).

Codex reviewed `f7c9da32`: `docs/reviews/codex/plan-811-r12-codex.md`, 1 BLOCKER, NOT CONVERGED. `g$'\c@junk'h pr create` ran gh under bash 3.2:
bash truncates an ANSI-C body at its first decoded NUL; reading B kept the rest. Not fix-induced by round 11's fold: the decode table has lacked NUL
truncation since round 9's fold (a gap in modelled semantics, not a regression).

**Class fix** (fold `be0910d7`): reading B is also taken with each run of NUL escapes cut up to the next unescaped `'` (pairing-free, forward-only),
the uncut reading kept. NEW Task 3 row 45, an EXHAUSTIVE decoder differential against bash 3.2 over 1,907 escape forms: mismatches that could LOSE a
start letter 12 → 0; the 182 remaining only ADD letters (e.g. `\u` decoded though bash 3.2 does not — which is what bash 5 does). Row 44's fuzz
generators are now fenced code: base seed 811 1,077 starts / extended seeds 1111 and 2, 0 misses (xargs class excluded). Corpus 3,078 / 1,287 (3.21%) unchanged.
