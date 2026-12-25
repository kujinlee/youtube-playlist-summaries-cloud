<!-- codex-review: model=gpt-6.1-terra -->

CX-1 — **MINOR**, [scripts/ci-capacity.py, `_task3_cases`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-1028-quoted-tilde/scripts/ci-capacity.py:5747): the case name says it tests “every form of `${...}` the list reads,” but the table is a sample. For example, `_PARAM` accepts `${a[10]}`, while the table has no two-digit subscript. A scratch mutation restricting subscripts to one digit left that table green. The case name should describe a sample, consistent with the corrected comment immediately above it.

## Held

- The required full suite ran with a temporary HOME: **1116/1116 passed**.
- On `/bin/bash` 3.2, 1,593 `_PARAM`-accepted forms from the requested parameter, operator, and tail grid ran no marker-writing stand-in. This is evidence for the sampled shapes, not a proof for all accepted text.
- Among 1,038 sampled parameter and expanding-body override commands compared with `a281863b7`, the 20 changed verdicts all had a colon after `^` or `,`. The sampled override results matched.
- All four new mutation entries turned their named cases red. The three re-anchored entries also reached their named cases. Five additional mutations were tried on scratch copies.

## Not checked

- The scratch mutation suites had unrelated failures from missing fixture files, including failures that prevented some parts from completing. Consequently, I could not establish that each mutation turns **exactly** its named case red, or reliably assess every new table row in isolation.
- The grid did not prove that no accepted expansion can hide a closing brace or cause a second evaluation under every possible parameter value. The override comparison was likewise a sample.

VERDICT: NOT CONVERGED
