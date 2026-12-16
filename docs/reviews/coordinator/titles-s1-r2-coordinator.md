# Round 2 — `titles-s1` (backlog #967 slice S1, plan Tasks 1–3) — coordinator

REVIEW GAP: claude — alternation (round 2 runs ONE half; Claude ran in round 1 and runs in round 3).

```yaml
round: 2
fixes_nontrivial: true
subject: titles-s1
halves:
  claude: gap
  codex: ran
findings:
  - {id: R2-CX-L1, severity: Low, aim: deliverable, fix_induced: true, component: titles-call, disposition: fixed}
  - {id: R2-CX-L2, severity: Low, aim: deliverable, fix_induced: true, component: titles-parse, disposition: fixed}
```

Codex (reviewed `7bd1ecb32`, the round-1 fold): NOT CONVERGED, 2 Low, no BLOCKER, High or Medium. Both Lows were
caused by the round-1 fold, so both are `fix_induced: true`. Both fixes are in `scripts/transcript_browser.py`. Each
new case was run before its fix and seen RED: 84/86, with 1.7 and 2.12 red. Each mutation is in
`scripts/mutations/transcript_browser.json` and is killed by the case it names.

**Thrashing does NOT arm.** The arming condition is two CONSECUTIVE rounds whose findings came from the previous
round's fix. Round 1's findings were not fix-induced (it was the first round), so this is the first fix-induced
round, not the second. If round 3 again carries findings caused by this fold, in `titles-call` or `titles-parse`,
Phase 6 arms.

**How the mutations were run.** As in round 1: the full transcript_browser sweep is over the 10-minute local
budget, and `--allow-long-local` was not used. The 6 entries this fold added or re-bound (3 new, 2 re-bound, 1
re-pointed to a new case) were run through `check-plan-code.py --mutate . --only scripts/transcript_browser.py` on a
scratch copy of the tree, with its manifest cut to those 6 and its pin to match: 6 killed, 6 attributed to the case
each names, 0 survivors. The other 75 entries are unchanged and their anchors resolve (`--anchors`). The full sweep
is CI's.

- **R2-CX-L1 — the "output stayed open" diagnosis raced.** `call_model` read `poll()` before `kill()`. A child that
  exited on its own between the two was reported as "no answer". The fix keeps the earlier `poll()` and, after the
  kill and the reap, also counts a returncode `>= 0` as an exit: the kill sends only SIGKILL, so a code `>= 0` means
  the child ended by itself.
  - Case **2.12** makes the race deterministic through a seam. `communicate` raises the timeout, and the FIRST
    `poll()` reaps the child and then reports it still running. That is the state where the child exits after the
    poll has looked. Before the fix it was red: "no answer in 1 s".
    - Mutation: the new line deleted (killed by 2.12).
  - Mutation: `>= 0` dropped, so the kill's own SIGKILL counts as an exit. It is killed by the existing case **2.3**,
    which expects "no answer in 1 s" from a run killed at its timeout.
  - Case **2.13**: a run that ends by a SIGTERM it sent itself, before the timeout's poll, is still told apart from one
    that never answered, though its code is negative. It was green before the fix, since it guards the earlier
    `poll()`. With the new line in place, 2.11's run exits with code 0, so the r1 mutation `exited = False` no longer
    goes red on 2.11. It now names 2.13 and is killed there.
- **R2-CX-L2 — an emoji-only title was refused as blank.** The coordinator decided this rule: a title or gist is
  blank only when EVERY character is punctuation, a space or a control/format character (`unicodedata.category`
  starts with P, Z or C). The new `_blank` holds it. The echoed `...`, `—` and `…` are refused. Emoji (category `So`),
  CJK, Korean and digits are kept.
  - Case **1.7** is renamed to say this. It gains `…` and ` . ` refused, and `{"title": "🚀", ...}` accepted. Before
    the fix it was red: the emoji title was refused as blank.
    - New mutation: `_blank` is the letter-or-digit rule again (killed by 1.7).
    - Re-bound to the new line: mutation 49 (a blank title accepted) and the r1 mutation that brings back
      `not title` (killed by 1.7).
  - Bound: after `_one_line` strips the text, a space never reaches `_blank` alone, and a control character never
    reaches it at all. So `Z` and `C` in the set cannot change a verdict today. They stay so that the rule says what
    blank means, and no mutation is written for them, since it could not die.

**Ledgers.**
- The mutation pin goes from 78 to 81.
- The 86-case suite ran in 9.83, 9.88 and 9.59 s locally (load average 8); median 9.83 × 1.44 = 14.16, rounded up to
  15 s. `sweep-costs.json` is updated to match.
- The `titles-s1-core` growth row is re-stated: (2+81)×15 − (2+44)×3 = 1107 s.
- An observation, not a change: in one run under load average 42, case 2.11 (unchanged, with a 2 s timeout) went red
  once: "no answer in 2 s", because the fake had not exited by its timeout. It passed in every other run. Its 2 s
  margin under load is a pre-existing bound and is left for round 3 to weigh.

**Round 3: Claude** (alternation: Codex ran round 2). REVIEW GAP: codex — alternation.
**The round cap:** from round 4, a finding is FILED, not folded, unless it is a BLOCKER
([`review-method.md`](../../review-method.md) §0 Q4c).
