<!-- codex-review: model=gpt-6.1-terra -->

**X1-H1 — NEEDS YOU section passes with a different attribute order**  
Severity: HIGH · BLOCKER: yes · Caused by this branch: yes · [scripts/check-page-types.py:251](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/comp-suite-s4-gate/scripts/check-page-types.py:251)

I committed a new topic page in the disposable copy containing:

```html
<meta name="page-type" content="topic">
<section id="main" class="needs"><h2>NEEDS YOU</h2><p>Decision waits.</p></section>
```

`python3 scripts/check-page-types.py --base bbf165cf28dfa74da6084d17c1fe1b063e7d7820` exited **0**, reporting zero problems. The page displays NEEDS YOU outside `/goal-tree`, but the check searches for the literal prefix `<section class="needs`; valid attribute ordering evades it. This also makes the closure claims for backlog rows 473 and 479 incomplete.

**Fix:** Parse section elements and inspect their class tokens independently of attribute order, quoting, and case; add full-gate cases for those variations. Commit `f80fc68e` has no page-type gate, so it does not provide this check either.

**Commands run**

- `python3 scripts/check-page-types.py --self-test` — exit 0; 51/51 cases passed.
- `python3 scripts/check-page-types.py --base f80fc68e` — exit 0; generated-page sections reported as not checked without `--built`.
- In the disposable copy, committed and checked page variants against `bbf165cf`: untyped, comment-only declaration, script-text declaration, and two declarations each failed; an entity-encoded valid type passed; non-UTF-8 returned exit 2; a new exemption-list entry failed; a symlink to a missing page failed; an untyped `.fragment.html` was excluded and passed.
- `python3 scripts/check-page-types.py --base does-not-exist`, `--base ''`, and bare `--base` — each exited 2.
- `python3 scripts/gen-features-page.py --out /tmp/page-review-s4/features-review.html` — generated a features page successfully. I did not complete a `--built` gate run against all generated pages.
- `python3 scripts/check-plan-code.py --mutate . --only scripts/check-page-types.py --shard 1/10` — exit 2: the harness refuses combining `--only` and a shard.
- `python3 scripts/check-plan-code.py --mutate . --only scripts/check-page-types.py` — interrupted during its control run; no mutations were measured. Mutation effectiveness therefore remains unverified.
- Inspected the specified plan tasks, spec, backlog rows, workflow, changed pins, and process text. The disposable copy was deleted.

VERDICT: NOT CONVERGED
