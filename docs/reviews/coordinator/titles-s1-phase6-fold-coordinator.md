# Phase 6 fold — `titles-s1` (backlog #967 slice S1) — coordinator — the redesign applied; next is round 4, Codex alone

Not a review round. This file records the fold that applies the Recommendation of
[`architecture-review-2026-12-15-titles-call.md`](../architecture-review-2026-12-15-titles-call.md), convened by
round 3 ([`titles-s1-r3-coordinator.md`](titles-s1-r3-coordinator.md), THRASHING ARMED in `titles-call`). Its name
carries no `-r<N>-`, so `check-review-rounds.py` (`SHAPES`), `check-review-decision.py` (`ROUND_FILE`) and
`check-stalled-work.py` (`COORD_RE`) do not read it as a round; the precedent is `586-slice1-phase6-coordinator.md`.

## The redesign, as applied

The Recommendation was done as written, nothing added.

- **`call_model`'s handler** (`scripts/transcript_browser.py`). Kept: `except BaseException as exc:`, `p.kill()`,
  the reap bounded by `KILL_DRAIN`, closing the pipe without draining it, and re-raising a non-timeout exception.
  Deleted: `exited` (both assignments), `blind`, and two of the three raises. A timeout now has ONE sentence,
  `no answer in {timeout:g} s`, with no returncode. The handler reads no process state to choose its words.
- **The docstring.** The r1 clause "a run that EXITED while its output stayed open … is said to have done that" is
  replaced by the review's BOUND, word for word: `no answer in N s` says what this module saw, never why.
- **The `SIG_IGN` bound** (r3 Claude L1, on the non-zero-exit rule) moved from the handler's comment to a comment
  directly above `if p.returncode != 0:`. That rule is unchanged. Whether S2's parent restores `SIG_DFL` before
  it starts a pass child is still S2's to decide.
- **Cases.** 2.12, 2.13 and 2.14 are deleted: each asserted only which sentence was chosen. 2.11 is kept and
  re-pointed to `raised TitleFailed: no answer in 1 s`. Its `exited_first` seam and its returncode assertion are
  gone. The `poll=` seam of the `recorded` helper, used only by 2.12, is gone with it. 87 → 84 cases.
- **2.11 cannot race now.** It needs only the timeout to fire while the pipe is held. Something always holds the
  write end until the 1 s timeout: the run itself while it is alive, and the grandchild after the run has
  exited. So `communicate` cannot see EOF in time whatever the timing, and a timeout has one sentence. The
  round-2 and round-3 races (the run not yet exited at the timeout) changed which sentence was chosen. That
  choice no longer exists. One residual: under extreme load a run killed after it starts the grandchild but
  before it writes the pid file leaves that grandchild (a 600 s sleep) unkilled by the case's cleanup. The case
  stays green, and the leak is bounded by the sleep.
- **Mutations.** 84 → 78. Six are deleted with the classification they guarded: `exited = False` (r1, expected
  2.13), the r2 line deleted (2.12), `>= 0` dropped (2.3), `blind = False` (2.14), `if blind and not exited:`
  (2.14), and the `is not SIG_IGN` inversion (2.3). "Only a timeout kills and reaps the title call" is re-bound
  to `except BaseException as exc:` + `p.kill()` and still expects 2.9. On a scratch copy it was killed by 2.9
  (`got ('raised FixtureBoom: fixture', [None])`). The two neighbours were re-run there too: `p.kill()` removed
  (killed by 2.3) and the non-timeout re-raise deleted (killed by 2.9). The control on the same copy was 84/84.
- **Ledgers.** The pin in `scripts/mutations/expected_mutations.py` went 84 → 78. `scripts/sweep-costs.json` was
  re-priced from three timed runs: 6.54 / 6.12 / 6.54 s, median 6.54, ×1.44 = 9.42, ceil 10 s. It was 13 s, with
  78 mutations. The `titles-s1-core` row in `scripts/sweep-growth.jsonl` went from 980 s to
  (2+78)×10 − (2+44)×3 = 662 s.
- **The round 1–3 coordinator docs stay true.** They record what each round did at its own head. The new comments
  contradict none of them. The SIG_IGN bound is still "in the code comment" (r3), only moved, and no manifest
  entry names 2.11 (r3).

## The stop condition — verbatim from the review

> **The observation.** The round that reviews this fold carries a finding in `titles-call` that its header marks
> `fix_induced: true`.
>
> **What happens then.** Folding stops for this component. The finding is filed as a backlog row. The sentence
> stays `no answer in N s` and the bound stays as written. In particular, no fix is taken that puts a read of
> `p.poll()`, `p.returncode` or signal state back between `except BaseException` and the timeout's `raise`.

## The next review

**Round 4, the Codex half alone.** This follows the alternation: Claude ran round 3, so `REVIEW GAP: claude —
alternation`. Round 4 is past the round cap ([`review-method.md`](../../review-method.md) §0 Q4c), so its
findings are FILED as backlog rows unless one is a BLOCKER. The stop condition above applies on top of that.

## Decisions — the review's two "decided but not written down" items

1. **A failure reason on the transcript page is DISPLAY ONLY.** No code may branch on its wording, whether to
   retry, to count per reason, or to mark the page differently, without a spec change. If a distinction is ever
   needed, it goes in a typed field made from an observation that can be trusted, not in the sentence.
2. **For a finding whose only effect is a sentence, a stated bound is the default answer.** Code is the
   exception and needs a written reason. In this slice the reviewers' "optional; or state it as a BOUND" was
   twice answered with code, and that choice is what thrashed.
