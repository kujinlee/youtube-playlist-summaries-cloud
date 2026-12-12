# Round 1 — `subject-s1-declare` — coordinator — ❌ NOT CONVERGED (both halves)

Both halves ran on `0740a7b1d` (backlog #475 slice S1: Tasks 1, 2, 2b). No High, no blocker. Every
finding is accepted and folded before round 2.

```yaml
round: 1
fixes_nontrivial: true
subject: subject-s1-declare
halves:
  codex: ran
  claude: ran
findings:
  - {id: R1-CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: brief-compose-subject-line, disposition: fixed}
  - {id: R1-CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: brief-compose-subject-line, disposition: fixed}
  - {id: R1-CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: page-markup-subject-reader, disposition: fixed}
  - {id: R1-CX-L1, severity: Low, aim: deliverable, fix_induced: false, component: page-markup-subject-reader, disposition: fixed}
  - {id: R1-CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: page-markup-subject-reader, disposition: fixed}
  - {id: R1-CL-L4, severity: Low, aim: deliverable, fix_induced: false, component: brief-compose-subject-line, disposition: fixed}
  - {id: R1-CX-L2, severity: Low, aim: instrument, fix_induced: false, component: brief-compose-mutations, disposition: fixed}
```

## Rulings

| Id | Ruling |
|---|---|
| R1-CL-M1 | ACCEPT. A PR subject is never driven through `main`: `origin_repo(repo)` replaced by `None` stays green, and Task 2b's FAILS IF names exactly this. Add one end-to-end case composing in a temporary git repo whose origin is `o/r`, asserting the link, and a mutation on that call (brief-compose pin 200 → 201) |
| R1-CL-L1 | ACCEPT. 2b.2 also asserts the visible text `node:<slug>` |
| R1-CL-L2 + R1-CX-L1 | ACCEPT, one fix: the same gap seen twice. A page whose read raises `OSError` (a broken `*.html` symlink is a deterministic one) yields a NOTE naming it, and the other pages are still read; a case reaches the `except OSError` branch. A broken symlink must not be skipped silently |
| R1-CL-L3 | ACCEPT. A case asserts only ASCII white space is trimmed (a non-ASCII space around the value is refused, or kept, as the code intends today); `.strip()` must go red |
| R1-CL-L4 | ACCEPT. Rename 2b.9 to say what it can witness (an untyped fragment with a subject is refused before any line is drawn) |
| R1-CX-L2 | ACCEPT. Rebind the `frag_out.write_text` mutation to code this slice adds, keeping a mutation that makes the copied fragment lack the drawn line, still killed by 2b.6 |
