# Round 2 — `stop-hook-warning-label` (backlog #756, #757) — coordinator — Codex NOT CONVERGED

Codex reviewed the round-1 fold `f37736f3`. It ran each of the 16 new closing-table mutations in a scratch copy;
each made its named case fail.

| id | severity | finding | disposition |
|---|---|---|---|
| Y1 | MAJOR | `block-idle-stop.sh:272`: rc 3 + non-blank output is taken as a warning; an observer that `sys.exit(3)`s with a diagnostic, or prints only ANSI codes, is shown as a WARNING at exit 0 | FIX, two parts. (a) rc 3 IS the observers' warn contract; make it enforced rather than asserted — a guard (self-test case) that each observer's only path to 3 is its `WARN` constant, so a diagnostic exit 3 cannot be added silently; reword the hook's "no Python crash exits 3" to say exactly what is true. (b) Strip ANSI/control sequences before the blank test |
| Y2 | MAJOR | `check-closing-table.py:930`: a duplicate tool_use id collapses in a set; a new act sharing a warned act's id is suppressed | FIX: count coverage as a MULTISET (an id covers only as many acts as times it was logged), or treat a duplicate id as uncovered — re-warn rather than suppress |
| Y3 | MINOR | `check-banner-armed.py:3329`: the structural test matches the loop's literal text, so a comment satisfies it | FIX: assert on the executed code (strip comments, or run the hook) |
| Y4 | NIT | hook header names four scripts; it runs five observers plus plan-progress | FIX |

REVIEW GAP: claude — alternation (round 2 is the Codex half's turn).

```yaml
round: 2
fixes_nontrivial: true
subject: stop-hook-warning-label
halves:
  codex: ran
  claude: gap
findings:
  - {id: Y1, severity: MAJOR, aim: deliverable, fix_induced: true, component: stop-hook, disposition: fixed}
  - {id: Y2, severity: MAJOR, aim: deliverable, fix_induced: true, component: closing-table, disposition: fixed}
  - {id: Y3, severity: MINOR, aim: deliverable, fix_induced: true, component: banner-armed, disposition: fixed}
  - {id: Y4, severity: NIT, aim: deliverable, fix_induced: false, component: stop-hook, disposition: fixed}
```

Review: `docs/reviews/codex/stop-hook-warning-label-r2-codex.md`.
