# Round 2 — `subject-s1-declare` — coordinator — ❌ NOT CONVERGED (Codex)

REVIEW GAP: claude — alternation

Codex ran on `b2f33a616` (the r1 fold). One Medium, caused by the r1 fold: the r0→r1 fix for R1-CL-L2/R1-CX-L1
widened `subject_pages`' filter from "regular files only" to "everything but directories", so a FIFO named `*.html`
is now opened and `read_bytes()` blocks forever. The decision-log bet for this subject is LOST (its failure
observation was "a fix-induced finding from this fold").

```yaml
round: 2
fixes_nontrivial: true
subject: subject-s1-declare
halves:
  codex: ran
  claude: gap
findings:
  - {id: R2-CX-M1, severity: Medium, aim: deliverable, fix_induced: true, component: page-markup-subject-reader, disposition: fixed}
```

## Rulings

| Id | Ruling |
|---|---|
| R2-CX-M1 | ACCEPT. `stat()` (following links) before any open: a dangling link or a stat error → the existing "could not be read" note; a directory → skipped as today; any other non-regular file (FIFO, socket, device) → a note naming it, never opened; only a regular file is read. A case with a FIFO `*.html` returns promptly with that note (bounded, never a hang); the broken-symlink case 1.16 still holds; a mutation that drops the regular-file check goes red WITHOUT hanging the suite (the case must bound the read, e.g. run the reader in a thread/subprocess with a timeout) |
