<!-- codex-review: model=gpt-6.1-terra -->

## Findings

None found in the two-commit diff.

## Held

The self-test passed **1082/1082** cases. The anchor check passed, and the manifest contains **435** mutations. A sampled comparison against `/bin/bash` found no word the lexer marked safe that Bash expanded or changed.

The sole reader of `_Seg.targets` treats `None` as unsafe. I did not run the full mutation suite, so I did not independently verify every `expect` against its failing cases.

VERDICT: CONVERGED
