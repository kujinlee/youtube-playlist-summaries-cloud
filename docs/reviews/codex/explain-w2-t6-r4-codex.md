<!-- codex-review: model=gpt-6.1-terra -->

**BLOCKER — G3’s guard does not observe `DEPENDS`.** [scripts/check-explain-waves.py:1989](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w2-t6b/scripts/check-explain-waves.py:1989) plants and checks only a `ROOTS` key. After Task 9, a G3 implementation can read `roots` from the data file but still read `depends` from the old literal, or stop judging dependencies altogether. The planted stale root is still refused, so the guard is green although G3 no longer judges `ROOTS` **and** `DEPENDS` as specified. This conclusion follows from the plant and the two independent G3 loops; the future Task 9 implementation was not available to run.

A redesign removes this: make the G3 guard run separate observations for a stale root key and a stale dependency root, with corresponding old-location decoys after Task 9. This is a blocker under the requested definition because the guard can be wrong at Task 9.

On the stage design: **a no-flip design is possible, but it needs another observable milestone.** For example, derive the stage from the presence of a stable Task 9 reader API, then test that API’s contract separately. That removes the manual constant and its pin, but couples the guard to an implementation shape that must survive refactoring. Without an independent milestone, the two worlds are observationally ambiguous: after Task 8 a literal reader is correct, while after Task 9 the same reader is the mutation. The explicit stage is a reasonable tradeoff, provided its synchronization cost is accepted.

Walking the intended sequence:

- **Task 8:** both sources exist, stage is `literals`, and the three current literal readers can reach their plants.
- **Task 9:** with the prescribed flip, file readers reach the plants and the literal decoys detect the specified whole-reader reversion, subject to the G3 `DEPENDS` gap above.
- **Task 10:** with stage `data`, plants go into the file; if the flip was missed, `FORGOTTEN_FLIP` makes the guards red once the literals disappear. A missed flip can leave them green for the wrong reason during Task 9 itself; row 11 explicitly requires the flip, and Task 9 also requires reader mutations and a source check.

The stage remains an intentional ambient module value, passed through `Ctx` by the command runner. The plant functions and their cases now receive their stage explicitly; I found no additional later-task stage dependency in that plumbing. The Task 6 amendments and Task 9/10 notes describe the final mechanism consistently, although the round 2 amendment’s historical refusal-rule description must be read with its round 3 replacement.

`--self-test` passed **231/231**. I started `--wave 2 --run` but did not obtain its final tally; its partial output included the expected red-before targets, so I do not treat it as completed evidence. The master comparison for the flagged lines used the predecessor filename, `scripts/check-explain-wave1.py`: the default subset and rc-2 handling are preserved, and the added context value applies to the new guards.

## Loosening answers
LOOSENING-CHECK 89c4ac11312a: not a loosening
LOOSENING-CHECK 05c7ae90633d: not a loosening
LOOSENING-CHECK 52cc777be69c: not a loosening
VERDICT: NOT CONVERGED
