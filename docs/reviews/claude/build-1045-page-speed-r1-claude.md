Reviewed head: 0eafa59dd959fb1a3486674a624f8b3434b031de

# Backlog #1045 (backlog page build speed), round 1, Claude half

Subject: `git diff ab5a8ba71 HEAD`. Both suites ran with a temporary HOME: `gen-backlog-page.py --self-test` ended
`348/348 passed` (rc 0), `page_chrome.py --self-test` ended `243/243 passed` (rc 0).

No BLOCKER and no MAJOR. Four MINOR findings: two test gaps, one stale comment, one leftover repeated parse.

## Findings

### CL-1 (MINOR): the "working copy equal to the last commit" case cannot fail for what its name says

- **Where:** `scripts/gen-backlog-page.py`, `with_working` and the case `backlog #1045: a working copy equal to the last
  commit adds no version of its own`.
- **Input:** the comparison of the working copy with the last version removed, so the working copy is always added.
- **What happens:** the whole suite stays green, 348/348. `changes_from_versions` records nothing for a version equal to
  the one before it, so an extra equal version cannot be seen in any row's history. The history was also unchanged on
  all 24 repository states listed under Held.
- **What should happen:** either the case looks at what `with_working` yields (one entry, not two), or its name claims
  only what it observes: the row's last change is still the commit.
- **Evidence:** mutant M9, on the new cases and on the full suite.

### CL-2 (MINOR): no case pins that a batch answer must be a blob

- **Where:** `scripts/gen-backlog-page.py`, `_batch_blob`, the `head[1] == b"blob"` test.
- **Input:** that test removed, then a history in which one commit holds a directory at `docs/backlog.md`.
- **What happens:** the suite stays green, 348/348, but the raw tree object is taken for the file's text and the history
  differs from what `ab5a8ba71` gives. The shipped code is right on this input; only the test is missing.
- **What should happen:** one case in which the batch answers with a `tree` header and body, and that version is then
  asked of `git show`.
- **Evidence:** mutant M3 on the full suite, then on the 24 states: it differs on the directory state only.

### CL-3 (MINOR): a comment still describes the read this change removed

- **Where:** `scripts/gen-backlog-page.py:3410`: "`attach_history` is stubbed: it shells out to `git show` once per
  historical version of docs/backlog.md, which is seconds of work irrelevant to this path."
- **What happens:** `attach_history` now runs one `git cat-file --batch`. The real build I ran used no `git show` at all.
- **What should happen:** name the batch read. The reason for the stub still holds: the history took 12 s here.

### CL-4 (MINOR): the composer still parses one text twice, and the backlog row says each text is parsed once

- **Where:** `scripts/brief-compose.py`, whose own uncached `_scan` (class `_DocScan`) has several callers on the same
  content. `docs/backlog.md` row 1045: "each text parsed once".
- **What happens:** on the real page (6.9 million characters) `_DocScan` parsed one text 2 times, 3.7 s in total, so
  about 1.8 s is repeated work of the kind this change removes. The row's sentence is true of `page_chrome._scan` only.
- **What should happen:** keep that parse too, or file it. Either way the row should say that `page_chrome` parses each
  text once.
- **Evidence:** parse counts taken in the generator and in its composer child during a real build.

## Held

- **A, same bytes.** A real build of this repository's page with the old and the new code, clock fixed: the fragment
  and the composed page are byte-identical (`cmp`). The old build used the old `page_chrome` in both processes.
  `attach_history` old against new gave the same result, or the same exception, on 24 fixture states: plain; file
  deleted; empty; not UTF-8 (the same `UnicodeDecodeError`); a line shaped like a batch header; CRLF; no final newline;
  odd separators, BOM and NUL; a directory, a symlink or a gitlink in place of the file; renamed in; SHA-256; no
  history; a broken `.git`; large versions; a missing, truncated or garbage blob; a blob file holding other content; a
  missing tree; a shallow clone; a replace ref; a textconv attribute. With git absent from PATH both raise the same
  `FileNotFoundError`. A working copy equal to the last commit also matched.
- **B.** On those states and with the stand-ins below, I found no input where a reported failure became silent, or the
  reverse. A version neither read can answer is skipped, as before.
- **C.** Stand-in gits that exit at once, answer once then die, are killed inside a body, close stdout and stay alive,
  write 5 MB to stderr, flood stdout, or state a size 5 too large or 5 too small: every run ended within 8 s and left no
  child and no extra open file. The history was right in all but two, the stand-in that supplied made-up content and
  the one that understated sizes (the byte after a body is read but not checked to be a newline). Both need a git that
  misreports what it stores. The requests come from a file, so they cannot block against unread output. Neither the old
  nor the new read has a time limit of its own; `regen-pages.py`'s 120 s limit covers both, and by reading, it ends the
  whole process group. With the reading Python alone ended by SIGKILL, its git child was gone within a second.
- **D.** By reading: in `page_chrome.py` every caller of `_scan` only joins, counts, tests membership or reads
  `title_end`. `goal-tree.py` and `explainer-serve.py` reach it through `assert_wired`. The object is filled before it
  is returned, so two threads can at worst parse twice. The server uses it on its index page only: 18,896 characters
  here, 6 KB kept.
- **E.** My mutants: 17, of which 7 were caught and 10 survive. Two survivors are test gaps (CL-1, CL-2); the others
  change no history. All are named in the table.
- **F.** Confirmed by running: 526 `git show` calls before (525 at the base, plus this branch's commit), 7 git processes
  after, 2,444 MB against 357 MB, 10 parses in the generator, 24 parses of 4 texts in the composer. One run each took
  133.8 s before and 53.3 s after, at different loads, so that is not a controlled comparison. Exceptions: CL-3, CL-4.
- **G.** The one repeated cost I found is CL-4.
- **Checks.** `check-plan-code.py --anchors .` and `check-sweep-growth.py --base ab5a8ba71` both pass.

| Mutant | Result |
|---|---|
| M1 newlines not translated | survives; no history differs on the 24 states |
| M2 the batch's added newline kept | survives; no history differs on the 24 states |
| M3 any object type taken as a blob | **survives; CL-2** |
| M4 separator byte not read | caught |
| M5 no kill and no wait | survives; clean-up only |
| M6 failed show taken as an empty version | caught |
| M7 failed show ends the walk | caught |
| M8 working copy added when there is no history | caught |
| M9 working copy always added | **survives; CL-1** |
| M10 newest version first | caught |
| M11 no guard for an empty list | survives; no history differs on the 24 states |
| M12 git's stderr shown | survives; output noise only |
| M13 stdout not closed | survives; clean-up only |
| P1 one kept page instead of two | survives; speed only |
| P2 every page kept | survives; memory only |
| P3 kept by length | caught |
| P4 kept by first 200 characters | caught |

## Not checked

- The full mutation sweep, including the branch's own new manifest entries: only their anchors were checked.
- `check-selftest-counts.py` and `check-ratchet-contract.py`: I stopped the first after about seven and a half
  minutes, still running, before the second began, so neither has a result.
- M1, M2, M11 and M13 ran against the six new cases only; M3, M5, M9, M12, P1 and P2 survived a full suite.
- By reading only: `page_chrome._scan` swallows an exception and returns the partial parse, which is now also kept.
- The timings stated in the row and in comments: they depend on load.
- A partial clone that fetches missing objects, since that reaches a remote.

VERDICT: CONVERGED
