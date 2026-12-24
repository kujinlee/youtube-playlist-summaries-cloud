# Backlog #1036 (the one-pass task reader): round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: false
subject: fix-1036
halves:
  codex: ran
  claude: gap
findings:
  - {id: CX-1, severity: Low, aim: deliverable, fix_induced: false, component: plan-landed, disposition: declined, summary: "the phrase search slows down quadratically when the phrase itself is thousands of characters long"}
```

REVIEW GAP: claude — alternation

Reviewed head: 20b860f05d02f890cd1b5ae0451174f2ecafa056. No code changed after it.

Codex: NOT CONVERGED on one minor finding, declined below. No BLOCKER, and no wrong answer on a subject of
`origin/master`. Round 1 called this the last round. That was wrong: `check-review-decision.py` asks for two clean rounds
in a row on a change of this size, and this is the first, so round 3 (the Claude half only) is owed.

| Finding | Ruling | Evidence |
|---|---|---|
| CX-1 minor: `carries` is quadratic in a long, nearly matching phrase | DECLINED | `carries` is not changed by this branch (`git diff d91cb2971 HEAD` touches no line of it). The reported times are 0.087 s, 0.293 s and 1.225 s at subjects of 16,000 to 64,000 characters, with a phrase half as long. The longest subject on `origin/master` has 207 characters, and a phrase is one line that a plan's author writes. The answer is correct at every size. No sentence in the code or the plan note says the search is linear; the coordinator's own review prompt did, of the whole call, and that was too wide. |

## The round 1 bet

It predicted no BLOCKER, no Major and no subject of `origin/master` read wrongly. All three held. Codex compared the
1,992 subjects again and found 0 differences, and killed each of the 10 new mutations by its named case.

## Thrashing

No. Neither round has a finding caused by a fix.
