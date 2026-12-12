Reviewed head: 029f19baee3029dfc56472279c69b41f4f60dfa9

# Round 3 — `subject-s1-declare` — Claude half (adversarial code review)

Scope: the r2 fold `029f19bae` (R2-CX-M1, the FIFO hang) and the whole slice `origin/master..HEAD`, with
`scripts/page_markup.py` `subject_pages` (lines 1026-1074) and case 1.17 as the focus.

## What was run (each on head `029f19bae`)

| Check | Last line |
|---|---|
| `python3 scripts/page_markup.py --self-test` | `308/308 passed` |
| `python3 scripts/brief-compose.py --self-test` | `338/338 passed` |
| `python3 scripts/ask_answerer.py --self-test` | `136/136 self-test cases passed` |
| `python3 scripts/check-explain-wave1.py --self-test` | `176/176 self-test cases passed` |
| `python3 scripts/check-shipping-sets.py --self-test` (r1 could not run it; 3 m 29 s) | `241/241 self-test cases passed` |

### 1. Real inputs to `subject_pages` (probe in the scratchpad, reader in a daemon thread joined at 5 s)

One directory holding: a regular page, a FIFO `fifo.html`, a UNIX socket `sock.html`, a symlink to the FIFO
`lfifo.html`, a symlink to `/dev/null` `devnull.html`, a symlink to a directory `ldir.html`, a real directory `d.html`,
a two-link loop `loop1.html`/`loop2.html`, a dangling link `dang.html`, and a mode-000 file `unr.html`.

Result: **returned** (no hang). `fifo.html`, `sock.html`, `lfifo.html`, `devnull.html` → each one "is not a regular
file … not opened" note; `dang.html` → "could not be read (Errno 2)"; `loop1.html`, `loop2.html` → "could not be read
(Errno 62 Too many levels of symbolic links)"; `unr.html` → "could not be read (Errno 13)"; `ldir.html` and `d.html`
→ skipped silently; the regular page read. Every outcome matches the r2 ruling.

Between-stat-and-read changes (simulated by wrapping `Path.stat` so the file is swapped right after the stat
returns): file removed → "could not be read (Errno 2)" note; file replaced by a mode-000 file → "could not be read
(Errno 13)" note; **file replaced by a FIFO → the reader HANGS** (R3-CL-L1 below). No other path opens a non-regular
file.

### 2. Case 1.17 under its mutation (copy of `scripts/` in the scratchpad)

Applied `if not stat.S_ISREG(mode):` → `if False:`. Suite: rc=1 in 5.4 s, `307/308 passed`, the only FAIL is 1.17
(`got (None, True, False, False)`). The blocked reader was released (the non-blocking writer open succeeds on macOS
while a reader is blocked in `open`; verified separately: `released: True`), no case after 1.17 failed, and the
process exited normally — no leaked thread broke later cases.

### 3. Re-anchored and r1/r2 mutations, each applied alone in the copy

| Mutation | Result |
|---|---|
| Task 1: the generated-name skip removed (re-anchored) | red by its named 1.15 only, 307/308 |
| R1-CL-L2: `is_file()` filter re-added (re-anchored) | red by its named 1.16 (and 1.17), 306/308 — same intent: a dangling link silently skipped |
| R1-CX-L1: the OSError arm removed | red by 1.16, 307/308 |
| R1-CL-L2: an unreadable page skipped with no note | red by 1.16, 307/308 |
| R2-CX-M1: the regular-file check dropped | red by 1.17, 307/308, bounded |
| R1-CL-L3: `.strip()` | red by 1.2, 307/308 |
| (extra, not in the manifest) the `S_ISDIR` → `continue` lines removed | red by 1.16, 307/308 — see R3-CL-L2 |

Every anchor resolved exactly once in the copy. The re-anchored entries mean what they meant.

## Findings

### R3-CL-L1 — LOW — `scripts/page_markup.py:1047-1054` — stat-then-open leaves a race that still hangs

- **Scenario:** `path.stat()` reports a regular file; before `path.read_bytes()` runs, the name is replaced by a FIFO
  (unlink + mkfifo). `read_bytes()` opens the FIFO with no writer and blocks forever. Demonstrated by wrapping
  `Path.stat` to perform the swap after it returns: `fifo HUNG`, released only by an outside writer open.
- **Reachability:** latent. In S1 `subject_pages` has no caller outside its own self-test (`grep subject_pages
  scripts/*.py`), and the swap needs a concurrent writer in the explainer directory. Far narrower than R2-CX-M1, which
  hung on a FIFO that merely existed.
- **Caused by the r2 fold?** It is the residual of the fold's chosen shape (check by path, then open by path), not a
  regression: r1 hung unconditionally on the same input.
- **Fix (optional):** open first, check the open descriptor: `fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)`,
  `st = os.fstat(fd)`; if `S_ISDIR` → skip, if not `S_ISREG` → the note; else read from `fd` (clearing `O_NONBLOCK`
  is unnecessary for a regular file). `O_NONBLOCK` makes the FIFO open return at once, so no window remains. Or file it.

### R3-CL-L2 — LOW — `scripts/page_markup.py:1048-1049`, `scripts/mutations/page_markup.json` — the directory skip has no mutation of its own

- **Scenario:** a change that drops `if stat.S_ISDIR(mode): continue` turns every `*.html` directory into a spurious
  "is not a regular file (a FIFO, socket or device)" note — wrong wording about a directory. Case 1.16 does catch it
  (shown above: red by 1.16), but no manifest entry witnesses that line, so the sweep does not prove it.
- **Caused by the r2 fold?** No — pre-existing: at `82b70e557` the `path.is_dir()` term was never mutated on its own
  either. The fold moved the test onto its own line, which makes the entry cheap now.
- **Fix:** one entry: remove `            if stat.S_ISDIR(mode):\n                continue\n`, expect the 1.16 case name;
  pin 136 → 137. Or file it.

No finding at MEDIUM or above. R2-CX-M1 is closed: a FIFO, socket, device, or a link to any of them is never
opened; every stat failure (dangling link, loop, permission) is a note; directories and links to them are skipped;
case 1.17 is bounded under its mutation and leaves the rest of the suite intact.

VERDICT: CONVERGED
