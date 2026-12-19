# Round 1 — `fix-1001` — coordinator — NOT CONVERGED (both halves); ACCRETE (bind the answer to its record line)

```yaml
round: 1
fixes_nontrivial: true
subject: fix-1001
halves:
  codex: ran
  claude: ran
findings:
  - {id: CX-H1, severity: High, aim: deliverable, fix_induced: false, component: answer-record, disposition: fixed}
  - {id: CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: record-path, disposition: fixed}
  - {id: CX-I1, severity: Low, aim: deliverable, fix_induced: false, component: answer-record, disposition: declined}
  - {id: CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: answer-record, disposition: fixed}
  - {id: CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: record-path, disposition: fixed}
  - {id: CL-L2, severity: Low, aim: instrument, fix_induced: false, component: answer-binding, disposition: fixed}
  - {id: CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: answer-shape, disposition: fixed}
  - {id: CL-I1, severity: Low, aim: deliverable, fix_induced: false, component: backlog-row, disposition: declined}
  - {id: CL-I2, severity: Low, aim: deliverable, fix_induced: false, component: answer-record, disposition: declined}
  - {id: CL-I3, severity: Low, aim: deliverable, fix_induced: false, component: answer-record, disposition: declined}
  - {id: CL-I4, severity: Low, aim: deliverable, fix_induced: false, component: answer-binding, disposition: declined}
```

Reviewed head `4a81386c4`. Halves: `docs/reviews/claude/fix-1001-r1-claude.md` (NOT CONVERGED: M1, L1-L3, I1-I4) and
`docs/reviews/codex/fix-1001-r1-codex.md` (NOT CONVERGED: High, Medium, Info).

**The halves agree on the main defect.** The only link from `checkpoint_answer` to the owner was "the `recorded_in`
file contains the date somewhere". A changed bar, a removed H4 line, or a self-citing record (`inventory.json`
contains its own date) all re-answered the checkpoint. Measured by Claude on a scratch copy: rc 0 with
`answered 2026-11-23: the public bar` printed, recorded in `inventory.json` itself.

## Rulings

| Finding | Ruling | What changed |
|---|---|---|
| **CX-H1** (Codex High) / **CL-M1 a, b** (Claude M1, scenario 2) | FIXED | A record must hold ONE line carrying the step id (`H4`, matched as a word), the answer's date and its bar in double quotes (`_answer_line`). The date alone, the parts split across lines, a different step (`H44`), or the other bar all give rc 1. ⚠ Deviation from the brief, with its reason: the bar is matched QUOTED, because the plan's real H4 line names BOTH bars ("... pays the public bar"); unquoted matching would let `bar: "the public bar"` pass on the genuine record. A case pins the real line's shape both ways. A `recorded_in` that is one of the guard's own inputs (the five `docs/marketplace` files, every scan, the spec, the practices doc), compared after resolving, is rc 2 |
| **CL-M1 c** (refreshing `fired_over` silences a re-fire) | DECLINED, bound STATED | No digest scheme. The docstring's exit-code paragraph and the "what certifies the answer" paragraph now state it as an accepted bound: rc 0 means the RECORDED answer matches the checkpoint now, and whoever edits `inventory.json` can rewrite `fired_over` and so re-answer it. The record-line binding makes a WRONG bar or a removed answer fail; it does not make a refreshed `fired_over` visible |
| **CX-M1** (Codex Medium) / **CL-L1** | FIXED | Each `recorded_in` path is resolved and must stay under the resolved root, else rc 2. Cases: a symlink out (rc 2), a symlink in-tree (rc 0, the adjacent negative: symlinks are not refused as such), a symlink to `inventory.json` (rc 2, the input check runs on resolved paths) |
| **CL-L2** | FIXED | New case: an answered firing beside a phase-`later` row at 9x holds (rc 0). The `pop = rows` mutation now goes red on it (verified by hand, 349/350) and is in the manifest |
| **CL-L3** | FIXED | A `fired_over` whose `over_3x` is not inside its `phase1`, or that would not fire (`2*|over_3x| <= |phase1|`), is rc 2. Two cases; the `ans-left` fixture, which described a non-firing checkpoint (2 of 4), now describes a firing one (3 of 4) |
| **CX-I1** | DECLINED (no defect) | Codex's own run: 336/336, live rc 0, anchors resolve, CI still turns rc 3 into a warning. Re-run on the fold below |
| **CL-I1** (backlog #1001's row is on branch `status-stays-current`) | DECLINED here, NOTED | Nothing changes on this branch. Whoever lands the two branches orders them, or ticks the row when `status-stays-current` lands, so `check-backlog-closure.py` does not warn. The `note` in `inventory.json` cites `docs/asks/2026-12-18-marketplace-d1-public-bar.md`, which also lives on that branch |
| **CL-I2** (a directory reported as "does not exist") | DECLINED | The rc 1 is correct; the wording is a nit |
| **CL-I3** (`note` is unchecked) | DECLINED | Free text by design; the re-affirmation claim is not load-bearing for the guard, which reads the record line |
| **CL-I4** | DECLINED (no defect) | Confirms the stated bound on re-pricing |

## Codex's LOOSENING-CHECK lines

`a79b4ad3948e` and `f32729b3f2b6` answer "finding: an answered firing now exits 0 where master reported the checkpoint
and exited 3". That is the INTENDED change of backlog #1001, not a defect: the owner answered Human step H4 on
2026-11-23 ("my next project"), and before this branch the guard exited 3 forever after that answer, which produced a
duplicate ask. An answered firing exits 0 only while its record line states that answer and `fired_over` equals the
checkpoint now; an unanswered firing still exits 3, and CI still passes rc 3 as a warning.

## Mutations

Twelve new entries in `scripts/mutations/check-inventory.json` (157 -> 169), and the r0 entry "a record that does not
mention the date passes" re-anchored on `_answer_line` (renamed "a record with no line stating the answer passes").
Each was hand-applied to a scratch copy and its NAMED case went red (`[FAIL] <expect>`); the full `--mutate` run was
not made locally. Two candidate mutations were NOT added because their kill depends on the platform's temp
directory (macOS `/var` is a symlink to `/private/var`, Linux `/tmp` is not): dropping `.resolve()` from the record
path, and from the input set. Those two resolutions are therefore unwitnessed by a mutation.
