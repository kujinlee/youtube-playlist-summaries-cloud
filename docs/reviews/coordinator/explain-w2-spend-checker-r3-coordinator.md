# Round 3 — `explain-w2-spend-checker` — coordinator — NOT CONVERGED (THRASHING in `typed-times`: the r2 year rule misplaces a Start just after now)

REVIEW GAP: codex — alternation (rounds 2+ run one half; round 2 ran Codex).

```yaml
round: 3
fixes_nontrivial: true
subject: explain-w2-spend-checker
halves:
  claude: ran
  codex: "GAP: alternation"
findings:
  - {id: CL3-M1, severity: Medium, aim: deliverable, fix_induced: true, component: typed-times, disposition: fixed}
  - {id: CL3-L1, severity: Low, aim: deliverable, fix_induced: false, component: coordinator-estimate, disposition: fixed}
  - {id: CL3-L2, severity: Low, aim: deliverable, fix_induced: false, component: transcript-span, disposition: fixed}
  - {id: CL3-L3, severity: Low, aim: deliverable, fix_induced: false, component: coordinator-estimate, disposition: fixed}
```

Claude (Opus) on head `393ec17d`: self-test 29/29; all 25 mutations killed by their named case on a scratch copy; the
wave-1 dry run is byte-identical; r2's X2-H1 (privacy) and X2-M3 (estimate) verified fixed. Filed at
`docs/reviews/claude/explain-w2-spend-checker-r3-claude.md`.

- **CL3-M1** a Start typed even one minute after now is silently placed a YEAR earlier (the End's one-day slack then
  never refuses it): `06-20 12:01 → 12:30` read at 12:00 lists `: 0` unlisted runs with rc 0. Also: a US clocks-back hour, and
  `02-28 23:50 → 02-29 00:10` read at 23:45 wrongly refused. Caused by r2's X2-M2 fold.
- **CL3-L1** a coordinator record whose `message` is a string crashes with an `AttributeError` traceback (`:474`).
- **CL3-L2** a non-string timestamp or an unparseable line in a subagent transcript is skipped, not refused; if it held
  the first timestamp, the measured minutes shrink (90 → 10) (`:287-292`).
- **CL3-L3** a truncated session line naming a needle is not counted as dropped, so "no tool call names a needle"
  prints — the wording X2-M3 meant to end (`:468-471`).

## Thrashing or prose floor? — THRASHING (Phase 6 arms)

Two consecutive rounds carry findings caused by the previous round's own fix, in ONE component, `typed-times`:
r2's X2-M2 (`fix_induced: true`, from r1's year choice) and r3's CL3-M1 (from r2's year rule). Each round replaced one
year-guessing rule with another, and each new rule misplaced a different boundary. That is the shape the arming condition names.

**Can a redesign remove it? Yes.** The class is "the checker GUESSES which year a month-day belongs to". The redesign
stops guessing near the boundary: a typed time is accepted only when exactly one year places it inside the plausible
window. When now is close enough to the boundary that two years are plausible, the line is REFUSED as ambiguous, with
the fix named (type the year). The fold must show that every r1–r3 counterexample is either placed correctly or refused
as ambiguous by THAT one rule, not by a special case, and that the wave-1 dry run is unchanged. The three LOWs are
direct fixes, each with a case.

Disposition `fixed` means the redesign fold below. Round 4 (Codex, under alternation) reviews it. From r4, findings are
FILED unless a BLOCKER (§0 Q4c).
