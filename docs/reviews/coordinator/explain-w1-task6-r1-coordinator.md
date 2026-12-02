# Round 1 — `explain-w1-task6` — coordinator — the subset run lists what it cannot resolve; a skill-less subset is refused

Subject: plan Task 6 of `docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md` (the gate
`check-shipping-sets.py --closure … --subset explain-wave-1`, backlog #762), PR #673, branch `explain-w1-s5-gate`.
Reviewed head 989c4a7f.

- Codex: `docs/reviews/codex/explain-w1-task6-r1-codex.md`. 2 High, 1 Medium (H1, H2, M3). NOT CONVERGED.
- Claude: `docs/reviews/claude/explain-w1-task6-r1-claude.md`. 2 Low (L1, L2). CONVERGED.

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w1-task6
halves:
  codex: ran
  claude: ran
findings:
  - {id: H1, severity: High, aim: deliverable, fix_induced: false, component: subset-closure, disposition: fixed}
  - {id: L1, severity: Low, aim: deliverable, fix_induced: false, component: subset-closure, disposition: fixed}
  - {id: H2, severity: High, aim: deliverable, fix_induced: false, component: ci-require-list, disposition: refuted}
  - {id: M3, severity: Medium, aim: deliverable, fix_induced: false, component: subset-closure, disposition: fixed}
  - {id: L2, severity: Low, aim: adjacent, fix_induced: false, component: closure-reader, disposition: filed}
```

**H1 (Codex, High) together with L1 (Claude, Low): the subset run hid loads the reader could not resolve.** It is
folded as **parity plus a filed question**, and that is a narrower thing than Codex asked for. I read the
whole-package rule first: `closure_main` prints each `unresolved:` line and the hand-off tally, and its rc is
`1 if gaps else 0`. An unresolved load is never a gap, so the whole-package run PASSES with it listed. Measured at
the fold: the whole-package `--closure docs/marketplace/shipping-sets.json` is rc 0, `0 gaps`, and the subset run
lists 43 `explain-wave-1: unresolved:` lines over the real tree, also rc 0.

- The fix: the two lists move into one function, `closure_notes(name, reached)`. `closure_main` and
  `subset_closure_main` both call it, so the subset run prints the same `unresolved: … listed, not checked` lines
  and the same tally, under the subset's name. The rc rule is unchanged and is the same in both modes.
- Codex's trial (`runpy.run_path(sys.argv[1])` appended to the server) still exits 0 in both modes. It now SAYS so.
- Whether an unresolved load should fail the closure in BOTH modes (the house rule is that "cannot determine" is a
  failure) is filed as backlog **#780**. It is a change to the whole-package gate as much as to this one, and it
  would need an exemption for each of the loads the real package lists today.
- Case, with an independent literal: `--closure --subset: an unresolved load (runpy of argv) is listed under the
  subset's name with the hand-off tally, and the rc is the whole-package run's (PR #673 r1 H1)`. It runs both
  modes over one world and asserts `(0, [w: unresolved: scripts/a.py:2 …, w: 1 cwd-relative …, 0 gaps])` and the
  `pkg:` equivalent.
- `check-explain-wave1.py`'s two subset rules now read the gap lines and the last line, not the whole output,
  because the output now carries the notes. The fixture fetch cases expect the stand-in server's two unresolved
  lines (58, 107), so the in-process path is witnessed carrying them.
- Mutations: `check-shipping-sets.json` "the subset run drops the unresolved lines and the hand-off tally";
  `check-explain-wave1.json` "subset-gate-closed reads the last line only".

**H2 (Codex, High): four S4 targets are absent from the CI `--require` line.** Refuted for this branch, with no code
change. `git show origin/explain-w1-s4-hook-cases:.github/workflows/ci.yml` line 958 (PR #671, head b9916dcc, OPEN)
adds exactly `closure-generator,closure-runner,generator-suite-without-hook,hook-suite-without-hook` to the same
line. At this head those four are NOT MET or NOT RUN, because S4's work is not on this branch, so requiring them
here would turn CI red.

- ⛔ **Merge-order constraint: PR #671 (S4) merges BEFORE PR #673 (S5).** S5's merge of master in must resolve
  the `--require` line to the UNION: S4's fourteen plus `subset-gate-closed,subset-gate-fires`, sixteen in all.
- The ratchet enforces the union. If the resolution keeps S5's line, the four become MET-but-unrequired, and
  `--run` exits 1 with `— add it to --require`. Claude's half reached the same conclusion.

**M3 (Codex, Medium): the gate passed after its entry point was removed from the subset.** Fixed with the small
rule: a subset that carries no skill (no `skills/*/SKILL.md` among its installed files) is **REFUSED**, rc 1, with
no `gap:` line. A subset with no skill has no root that a user invokes, and its walk would otherwise run over the
scripts alone. Codex's trial (dropping `skill-explain-topic`) is now REFUSED.

- Bound: dropping ONE skill of several still passes this gate. The required `closure-skill` target covers that
  case for wave 1: the closure of `skill-explain-topic` must EQUAL the subset.
- Why not the wider rule (every component marked as an entry): the map gives `roles: ["entry-point"]` to every
  script, `goal-tree` included, and `goal-tree` is not in the subset. The declaration marks no roots at all, so
  "the declared roots" does not exist to seed from.
- Case: `--closure --subset: a subset that carries no skill is REFUSED, rc 1, no `gap:` line (PR #673 r1 M3)`.
  Mutation: "a subset that carries no skill is walked over its scripts alone".
- The wave-1 fixture's subset gained a skill component so its fetch cases still reach the closure.

**L2 (Claude, Low): `exec(open(...).read())` is unseen by `python_loads`.** Filed as backlog **#781**, not folded.
It is in the existing reader and affects the whole-package run equally, so PR #673 did not introduce it.

Pins: `check-shipping-sets.py` 227 → 229, `check-explain-wave1.py` 19 → 20. Two entries were re-bound: the rc 1 at
zero gaps entry (its print line gained `closure_notes`) and the subset-gate-fires entry (now on the gap-line rule).
Every anchor in both manifests matches exactly once. One `sweep-growth.jsonl` row covers the three new mutations.

Next: round 2, one half by alternation (Claude), the other `REVIEW GAP: codex — alternation`.
