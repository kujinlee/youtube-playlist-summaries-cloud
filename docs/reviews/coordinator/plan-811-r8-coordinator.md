# Round 8 — `plan-811` — coordinator — escaped start words slipped past the trigger; literal spellings now caught, run-time-built names out of scope (P20)

```yaml
round: 8
fixes_nontrivial: true
subject: plan-811
halves:
  codex: ran
  claude: skipped
findings:
  - {id: R8-1, severity: Blocking, aim: deliverable, fix_induced: true, component: classifier, disposition: fixed}
```

REVIEW GAP: claude — alternation (round 8 is the Codex half).

Codex reviewed `ad5614b4`: `docs/reviews/codex/plan-811-r8-codex.md`, 1 BLOCKER, NOT CONVERGED. `has_trigger` split words on the backslash, so
`g\it push origin feat` and `g\h pr create --fill` were trigger-free while bash runs git/gh. Fix-induced: P18's trigger-based inversion.

**Classifier: fix-induced findings in rounds 6, 7 and 8** — each a matcher under-approximating shell word construction. Fold `2ebab55a` made the trigger
over-approximate by construction (spliced characters deleted, substring match, and any `$`/glob/eval/brace/alias counted). Measured price (prototype,
one owner's corpus, counts only): `unread` 16,635 of 40,051 commands (41.5% of ALL) — at the limit about 2 in 5 ordinary commands refused.

**Coordinator decision P20** (owner AFK, owner may revisit; `c60b51b0`): the trigger is sound for every LITERAL spelling (backslashes, quotes and the `$` of
`$'…'` deleted, case ignored, matched as words) and a command word BUILT at run time (expansion, glob, alias) is out of scope — the spec bounds the gate
as best-effort on the outer command ("an alias is not seen"); layer 4's over-capacity line is the lagging check. Measured: word matching 3,078
triggered / 1,287 `unread` (3.21%); substring 5,472 / 2,774 (6.93%) — words kept. Round 7 was 3,081 / 1,289 (3.2%). Soundness is claimed only for
the eight spellings of Task 3 row 43.
