# Round 1 — `build-811-t8` — coordinator

```yaml
round: 1
fixes_nontrivial: true
subject: build-811-t8
halves:
  claude: ran
  codex: ran
findings:
  - {id: R1-B1, severity: BLOCKER, aim: deliverable, fix_induced: false, component: capacity-line, disposition: fix}
  - {id: R1-CX-B2, severity: BLOCKER, aim: deliverable, fix_induced: false, component: capacity-line, disposition: fix}
  - {id: R1-CL-M1, severity: MEDIUM, aim: deliverable, fix_induced: false, component: capacity-line, disposition: fix}
  - {id: R1-CL-M2, severity: MEDIUM, aim: deliverable, fix_induced: false, component: capacity-line, disposition: fix}
  - {id: R1-CL-M3, severity: MEDIUM, aim: deliverable, fix_induced: false, component: capacity-line, disposition: fix}
  - {id: R1-CX-M1, severity: MEDIUM, aim: deliverable, fix_induced: false, component: capacity-mutations, disposition: fix}
  - {id: R1-CL-L1, severity: LOW, aim: deliverable, fix_induced: false, component: capacity-line, disposition: fix}
  - {id: R1-CL-L2, severity: LOW, aim: deliverable, fix_induced: false, component: capacity-line, disposition: fix}
  - {id: R1-CL-L3, severity: LOW, aim: deliverable, fix_induced: false, component: capacity-mutations, disposition: fix}
  - {id: R1-CL-L4, severity: LOW, aim: deliverable, fix_induced: false, component: capacity-line, disposition: fix}
```

NOT CONVERGED. Subject `fc5b90fd..859354f9`. Reviews: `docs/reviews/claude/build-811-t8-r1-claude.md`,
`docs/reviews/codex/build-811-t8-r1-codex.md`.

- **R1-B1 (BLOCKER, both halves independently)**: `hook_block`'s clear-state filter keeps only `AGENDA_UNREAD`
  notes, so a heavy-run count that could not be read (gh rc 1, bad JSON, deadline, a truncated 100-row list) prints
  NOTHING when nothing else is stalled, and is left out when something is. Fix: carry `CAPACITY_UNREAD` notes in both
  shapes; a hook case per failure mode; a mutation; correct the module docstring's bound.
- **R1-CX-B2 (BLOCKER)**: "the front" is chosen by `createdAt`, so an older QUEUED run is kept and a newer IN-PROGRESS
  run is named for cancel — work thrown away. **Decided here (with R1-CL-M3):** the line keeps `limit` runs and names
  only the excess `n - limit` for cancel. Keep order: runs already in progress before queued/waiting/requested/pending
  ones; within each, earlier start (`startedAt` if `gh_in_flight` returns it, else `createdAt`), then lower run id.
  Cancel the rest. If the fields needed are not in what `gh_in_flight` returns, use the status word alone for the
  first key and SAY so in the docstring. Update the Task 8 wording in the plan (`cancel all but the front` → `cancel
  down to the limit`) in the same commit. Cases: queued-older vs running-newer; reordered listings; limit 2 with three runs.
- **R1-CL-M1 (MEDIUM)**: no case reaches the production wiring; four mutants survive (default `runs=` on `main`, `run`,
  `hook_output` made a no-op; `collect` passing `b=None`). Two new exemption reasons in `check-fixture-variation.py`
  (`capacity_facts.b`, `capacity_facts.repo`) claim row 5 covers this, and it does not. Fix: a case driving the default
  path with a fake gh at the boundary, each of the four mutants added and killed; correct those two reasons.
- **R1-CL-M2 (MEDIUM)**: a slow `gh run list` spends the shared 15 s budget, and the whole check goes CANNOT RUN, though
  the docstring says a deadline costs one note. Fix: give the five queries their own sub-deadline inside the Budget so a
  slow query costs one note; if that is not clean, correct the docstring instead and say so.
- **R1-CX-M1 (MEDIUM) + R1-CL-L3 (LOW)**: several mutations fail cases besides the one they name; the pin comment says
  "5 rebound" where the diff changes 4. Fix: narrow each mutation (or the cases) so it fails only its named case, or
  name every case it fails; fix the comment.
- **R1-CL-L1**: no case asserts the line's age; a future `createdAt` gives a negative age — clamp to 0. **L2**: the
  comment of `AGENDA_UNREAD` now sits on `CAPACITY_UNREAD` (:231) and is false. **L4**: eight older DIRTY-NO-CI lines
  push OVER-CAPACITY out of the 8-line cap — tier-0 lines must survive the cap.

Phase 6 not armed (round 1). Decision-log row appended before round 2. Next: one fold agent for all ten; round 2 = Codex
only, `REVIEW GAP: claude — alternation`.
