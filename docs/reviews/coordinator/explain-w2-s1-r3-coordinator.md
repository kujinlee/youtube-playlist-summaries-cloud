# Round 3 — `explain-w2-s1` — coordinator — NOT CONVERGED (Claude); THRASHING in `ci-pin` → Phase 6 armed

Half: [`claude/explain-w2-s1-r3-claude.md`](../claude/explain-w2-s1-r3-claude.md) (NOT CONVERGED, 3 Low, 2 Info), at `a6b28f494`.
REVIEW GAP: codex — alternation (round 2 was the Codex half).

```yaml
round: 3
fixes_nontrivial: true
subject: explain-w2-s1
halves:
  claude: ran
findings:
  - {id: CL1, severity: Low, aim: instrument, fix_induced: true, component: ci-pin, disposition: filed}
  - {id: CL2, severity: Low, aim: instrument, fix_induced: true, component: ci-pin, disposition: filed}
  - {id: CL3, severity: Low, aim: instrument, fix_induced: false, component: ci-pin, disposition: filed}
  - {id: CI1, severity: Info, aim: deliverable, fix_induced: false, component: wave-arg, disposition: filed}
  - {id: CI2, severity: Info, aim: deliverable, fix_induced: false, component: wave-arg, disposition: filed}
```

## Ruling: thrashing, so this round is not folded

Rounds 2 and 3 each carry a finding caused by the fold before them in one component, `ci-pin`. That component is
the hand-written workflow reader `step_runs` and `pin_red`, kept as two copies in `scripts/check-explain-waves.py`
and `scripts/check-spend-log.py`:

- r2 XL1 came from the r1 fold.
- r3 CL1 and CL2 come from the r2 fold, fe88367f6. CL1: a header with trailing spaces misplaces the block-scalar
  indent, which gives a false green. CL2: four of the five block-scalar mutants survive.

`dev-process.md` → *Phases*: this arms Phase 6. The findings are **deferred to the architecture review**, which
names the change; a fold then makes it.

The reviewer names a candidate redesign that would remove the whole class. It pins against a real YAML parse
(js-yaml is in `node_modules`; PyYAML is not installed) instead of a line reader. CL3, the pre-existing block forms
that read embedded text as a step, belongs to the same class. The review must test that candidate under the
question *can a redesign remove it?*; it is not adopted here.

`--wave` (`wave-arg`) held on every edge in r3. The ranker's tie (ci-pin = wave-arg at 2 appearances) is therefore
broken by evidence, not by first place: wave-arg is examined only to confirm it is a prose floor. CI1 and CI2 are
Info: the generated DRIVE docstring omits `--wave N`, and an over-long `--wave` value is echoed whole.

## Phase 6

The architecture review, [`architecture-review-2026-12-18-explain-w2-s1-ci-pin.md`](../architecture-review-2026-12-18-explain-w2-s1-ci-pin.md),
found the thrashing to be a seventh hand-written workflow reader and chose redesign B. The pin now asks the one
existing reader, scoped to the `verify` job, and refuses what it cannot read. Commit `be8474aa4` makes that change.
It deletes both copies of `step_runs` and gives `pin_red` a call to `gates-for-pr.job_step_runs`, which is red
CANNOT READ on any shape the reader refuses. That commit fixes CL1, CL2 and CL3: the trailing-space header, the
block-scalar skip whose mutants survived, and the `- |`, `run: &a |`, `run: !!str |` and quoted-key forms. The
review ruled `wave-arg` a prose floor, so CI1 and CI2 are filed as backlog #1004.

**Superseded by round 4 (2026-12-18).** Round 4's stop condition (a) fired, and the branch took retreat C, which
reverts `be8474aa4`. CL1, CL2 and CL3 are therefore no longer fixed: they are FILED as backlog #1005, as the retreat
prescribes. See [`explain-w2-s1-r4-coordinator.md`](explain-w2-s1-r4-coordinator.md).
