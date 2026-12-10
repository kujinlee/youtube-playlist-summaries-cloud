<!-- codex-review: model=gpt-6.1-terra -->

No findings in the scoped diff. The three targeted mutations went red in their named cases. The cited medians support the stated estimate: `62 × (34.31 / 72.58) = 29.3`, rounded up to 30 seconds.

The self-test passed under the observed machine load, but I did not run it with a two-CPU limit or inject an exception into each concurrent world. Those results do not establish freedom from load-related flakes or process leaks in every exception path.

## Commands run

- `git diff 72e12553aff2fbaef892c2f3d010154110ed3050..HEAD -- scripts/check-explain-wave1.py scripts/sweep-costs.json` and focused source inspection: reviewed the scoped changes.
- `python3 scripts/check-explain-wave1.py --self-test`: **176/176 passed**.
- In one scratch copy, ran the self-test with three selected manifest mutations: the bad-registration mutation produced **175/176**, the outside-survivor mutation **165/176**, and the deleted-directory ownership mutation **175/176**. Each named case went red.
- Removed the scratch copy and self-test log.

## Loosening answers
LOOSENING-CHECK 2c6140bd11ed: not a loosening
LOOSENING-CHECK 710153e6d071: not a loosening
LOOSENING-CHECK d2f3d794ba83: not a loosening
LOOSENING-CHECK 4edff20cde59: not a loosening
LOOSENING-CHECK 8b9a269aec8f: not a loosening
LOOSENING-CHECK c05abe7c5fd1: not a loosening
LOOSENING-CHECK 4530c4de920a: not a loosening
LOOSENING-CHECK aab544d46eff: not a loosening
LOOSENING-CHECK b25ac3356b45: not a loosening
LOOSENING-CHECK 6aceefee1ffc: not a loosening
LOOSENING-CHECK e3a500d3caf8: not a loosening
LOOSENING-CHECK 42a54197537c: not a loosening
LOOSENING-CHECK 30e7ce5e23bf: not a loosening
LOOSENING-CHECK e08221a77eb7: not a loosening
LOOSENING-CHECK e83c2f21b281: not a loosening
VERDICT: CONVERGED
