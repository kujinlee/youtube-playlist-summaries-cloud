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

## Fold applied

Applied on top of `82b70e557`. Suites after the fold: `page_markup` 308, `brief-compose` 338, both green; pin
`page_markup.py` 135 → 136.

| Id | What changed | Witness (case / mutation, each proved red via the case it names) |
|---|---|---|
| R2-CX-M1 | `subject_pages` runs `path.stat()` (following links) before any open, inside the one `except OSError` arm: a dangling link or a stat error → the existing "could not be read" note; `S_ISDIR` → skipped; any other non-`S_ISREG` file (FIFO, socket, device) → a note "`<name>`: is not a regular file (a FIFO, socket or device), so it is not opened …", never opened; only a regular file is read. The skip line now tests only the name (`.fragment.html`, generated) | new case 1.17 (a FIFO `p.html` beside the `_base` pages; the reader runs in a daemon thread joined with a 5 s timeout, a blocked reader released by a non-blocking writer open + close; asserts not hung, exactly one note naming `p.html` as not a regular file, the readable pages still listed); mutation "the regular-file check dropped, so a FIFO is opened (and blocks)" KILLED by the sweep without hanging it. Case 1.16 (dangling symlink → note, directory skipped) still green, and its 3 mutations still KILLED; the generated-name and `is_file()` entries re-anchored onto the rewritten skip line, same intent |

Mutation proof: `check-plan-code.py --mutate . --only scripts/page_markup.py` — terminated; 136 mutations, 136 killed,
136 attributed, 0 survivors (a diagnostic slice). `check-plan-code.py --anchors .`: every anchor resolves exactly once
(116 manifests, 8906 entries).
