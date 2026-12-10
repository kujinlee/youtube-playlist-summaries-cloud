# Round 1 — `goal-tree-needs-lows` — coordinator — one LOW fixed, one MEDIUM declined with a measurement

```yaml
round: 1
fixes_nontrivial: true
subject: goal-tree-needs-lows
halves:
  claude: ran
  codex: ran
findings:
  - {id: X1-M1, severity: Medium, aim: deliverable, fix_induced: false, component: goal-tree, disposition: declined}
  - {id: CL1-L1, severity: Low, aim: deliverable, fix_induced: false, component: goal-tree, disposition: fixed}
```

**Q0:** a local change to one program's reads and display (backlog #900, #903, #904, #907); instrument: its self-test and
mutations, plus a comparison of old and new output over the logged snapshots (566, run by the Claude half).

**Subject:** `c6688d35`. Reviews: `docs/reviews/codex/goal-tree-needs-lows-r1-codex.md` (NOT CONVERGED, for X1-M1) and
`docs/reviews/claude/goal-tree-needs-lows-r1-claude.md` (CONVERGED).

**The findings:**
- **X1-M1** (declined). A failed answered-ask read is printed on the mark line and again on the CANNOT RUN line. Every
  unreadable source already does this: on the newest logged snapshot, a failed `backlog` read printed its reason twice
  and so did the answered-ask read, in `render_text`. The two lines say different things: what the reader may be misled
  about, and why the snapshot was not logged. Hiding the second for one source alone would make it the exception.
  The "said once" rule of backlog #903 is about one problem reported by both ask reads, and it holds.
- **CL1-L1** (fixed). `changes()` reported every ask as cleared when a snapshot's `needs` was not a list. It now reports
  nothing new and nothing cleared against an unreadable side. One case, red before the fix (772/773) and green after
  (773/773), and one mutation, 726 -> 727, whose edit restores the old behaviour.

**Next:** round 2, the Codex half, on the fold.
