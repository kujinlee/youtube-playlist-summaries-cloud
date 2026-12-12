# Round 2 — `fix-942-usage-pace-parallel` — coordinator — Codex NOT CONVERGED on one Medium and one Low, both declined; no code change

```yaml
round: 2
fixes_nontrivial: false
subject: fix-942-usage-pace-parallel
halves:
  claude: gap
  codex: ran
findings:
  - {id: CX2-M1, severity: Medium, aim: deliverable, fix_induced: false, component: held-open-bound, disposition: declined}
  - {id: CX2-L1, severity: Low, aim: deliverable, fix_induced: false, component: hook-band-case, disposition: declined}
```

REVIEW GAP: claude — alternation (rounds 2+ run one half; round 1 ran both).

**Subject:** `75bd83fee`. Review: `docs/reviews/codex/fix-942-usage-pace-parallel-r2-codex.md`.

- **CX2-M1 (Medium) → DECLINED, the intended change.** Codex: the branch bounds `held - closed_startup < 1.5 s`
  where master bounded `held < 2.5 s`, so e.g. a 1.6 s start-up with a 2.7 s held run passes here and failed on
  master. That input IS the false refusal backlog #942 was filed for: master's absolute bound went red when load
  slowed the hook's start-up, not its read. The defect the case guards is a hook overrunning its 1 s read deadline,
  and that is measured by the difference, which is still caught: Codex's own run killed the 2.2 s deadline mutant
  idle on both cases (difference 2.187 s each), and the fix stayed green across eight concurrent self-tests (wake
  0.875–1.012 s, prompt 0.828–0.996 s). The coordinator's round-2 prompt asked "at least as strict as master for
  every input master rejected"; that framing was too broad, since the fix by design accepts master's load-only
  rejections. Codex's residual note (baseline and held run are sequential, so drift between them eats the 0.1 s
  worst-case slack measured at load average 190–280) is the bound already written in the code comment and r1.
- **CX2-L1 (Low) → DECLINED, answered in r1.** The spawn-hook case moved from 75.1% to 82.5%; the 65.1 / 75.1 /
  exactly-15 / exactly-30 band edges are still checked in-process at a fixed clock, and the hook passes the figure
  through to the same function.

Not thrashing: neither finding came from round 1's fold (the margin and the mutation); both are about the branch's
original design. Round 3: the Claude half.
