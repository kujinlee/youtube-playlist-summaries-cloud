Reviewed head: e7804b0438b101f7a52a48203eb4a62abcbf6e95

# Backlog #1045 (backlog page build speed), round 3, Claude half

Subject: `git diff ab5a8ba71 HEAD`, with e7804b043 read hardest. Both suites ran with a temporary HOME:
`gen-backlog-page.py --self-test` ended `351/351 passed`, `page_chrome.py --self-test` ended `243/243 passed` (rc 0).

No BLOCKER and no MAJOR. Two MINOR findings: one test gap, one count in the backlog row.

## Findings

### CL3-1 (MINOR, fix-induced yes): no case gives the reader a valid answer for another commit that was asked for

- **Where:** `scripts/gen-backlog-page.py`, `_batch_blob`, the `if said != name` test, and the case `backlog #1045: an
  answer that names another object is no version's, and every version stays with its own commit`.
- **Input:** a mutant that compares only the path, `if not said.endswith(b":docs/backlog.md")`. A second mutant that
  compares only the length also survives.
- **What happens:** the path mutant passes the whole suite, 351/351. It has the very defect the commit was written to
  remove. With three commits holding 1, 2 and 3 rows and a batch output whose first answer is lost, it yields versions
  of 2, 3 and 3 rows. The shipped code yields 1, 2 and 3 on the same output.
- **Why:** the case's two extra answers name `extra` and forty zeros. Neither is an object that was asked for, so
  neither has the right form of name.
- **What should happen:** the case also drives an output in which the wrong name is another requested commit's, for
  example the real answers with the first one removed.
- The shipped code is right. Only the test is missing.

### CL3-2 (MINOR, fix-induced no): "7 git processes" counts the generator only, and the row says it of the build

- **Where:** `docs/backlog.md` row 1045: "525 of the build's 531 git processes" and "After it: 7 git processes".
- **Input:** a full build of this repository's page, with a `git` first on PATH that logs its arguments and then runs
  the real one.
- **What happens:** 9 git processes: 7 from the generator (`remote get-url`, `log`, `cat-file`, `rev-parse`, `log -1`,
  `rev-parse`, `status`), then `rev-parse` and `status` again from the composer, whose
  `page_chrome.provenance` call (`scripts/brief-compose.py:2272`) runs them. No `git show` ran.
- **What should happen:** say "7 in the generator", or 9 for the build. The same two are missing from the 531.

## Held

- **A, binding.** With real git, no answer was bound to the wrong version on any state under C. With 21 stand-in gits,
  every commit got its own text: answers reversed, every answer twice, the first or a middle one lost, a blank or
  warning line put in, a false `missing`, an `ambiguous`, a size far too large, and a git that ignores the format and
  prints the plain header. A symlink's blob is its target text, as with `git show`. A submodule or a directory at the
  path costs one `git show`. A 20 MB version is read whole. Over this repository's own history the batch yielded all
  527 commits in order, and 137 of them, compared with `git show`, were equal.
- **B, the split.** Git's page says input is split at the first whitespace. A name here is a hexadecimal id and
  `:docs/backlog.md`, with no whitespace, so there is one way to split it. `%(rest)` is in the `git-cat-file` page of both
  gits here (2.49.0 and Apple's 2.50.1), and both gave the right history. No release note installed here names
  `%(rest)`. The 1.8.4 notes add `--batch-check=<format>`, so local documentation gives 1.8.4 as the earliest possible
  version and does not state the exact one. I imitated a git without it in two ways, an unknown format element and a
  usage error with exit 129. Each time every version came from `git show` and was right, only slower.
- **C, same bytes.** 42 comparisons of old and new, 0 different: 37 repository states with git 2.49.0 and 5 of those
  again with Apple's git. Compared: each row's history, the page fragment `build` returns, or the exception. The states:
  plain; deleted and restored; deleted last; directory, symlink or submodule at the path; not UTF-8; CRLF and lone CR;
  empty; one newline; no final newline; a line like the old header; a line ending ` missing`; lines in the new header's
  shape naming real commits; the new shape as an unfinished last line; NUL, BOM and odd separators; 20 MB; SHA-256;
  the same content twice; no `.git`; no commits; broken HEAD; missing blob; missing tree; blob truncated early or late;
  garbage blob; replaced blob; replaced commit; grafts file; shallow clone; packed; merge; textconv; a branch named as a
  commit's id; colour always on; git absent. My first run of these was void (my fixture's table header was refused in all
  of them); the figures are from the corrected run, in which 31 of the 37 states gave rows a history.
- The real page, clock fixed, generator old and new: fragment (6,935,039 bytes) and composed page (6,950,328 bytes) are
  identical by `cmp`. Both builds used the new `page_chrome.py`; round 1 compared that file old against new.
- **D, hangs and leftovers.** Stand-ins killed at once, inside a header and inside a body; one that closes its output and
  stays alive ignoring SIGTERM; one that answers all and stays alive; one that answers all and floods; 5 MB on stderr.
  Each ended within 1 s, the child's pid was gone, and no extra file was open. With real git, the same held for a
  generator closed early, dropped, given a KeyboardInterrupt, or left by a consumer that raised. A git that stays alive
  and silent in the middle of an answer still blocks; that is CX-2 of round 1, declined.
- **E, the branch's mutations.** All 9 that name #1045 turn their named case red (8 in the generator, 1 in
  `page_chrome.py`, which printed 10 parses against 1). Seven of the 8 generator mutations turn red that one case
  alone. The one that skips an unanswered version turns 6 red, its own among them. The 8 were run against the nine #1045
  cases, the `page_chrome.py` one against its full suite.

| My mutant in e7804b043's lines | Result |
|---|---|
| name sent once | red, 3 cases |
| `%(objectname)` in place of `%(rest)` | red, 3 cases |
| another name does not end the batch | red, 1 case |
| only the path of the name compared | **green, full suite; CL3-1** |
| only the length of the name compared | **green; CL3-1** |
| any non-header answer for the right name keeps the batch in step | green; a later answer must still carry its own name |
| `missing` matched as a suffix | green; differs only for an answer git does not document |
| header matched without its end | green; differs only for an answer git does not document |
| another name accepted when it says `missing` | green; that version still goes to `git show`, and later names are still checked |

- **F, prose.** The changed docstrings, comments, case names and mutation names agree with the code and with what I ran,
  except CL3-2. The counts 351 and 243 are the suites' own. `check-sweep-growth.py --base ab5a8ba71` passes (496.4 s
  against 497 s allowed) and `check-plan-code.py --anchors .` passes. New-code builds took 62 s and 33 s here.

## Not checked

- A real git older than 2.49.0; those were imitated only.
- The surviving mutants other than the path one ran against the nine #1045 cases, not the full suite.
- The row's memory figures, its old-code timings, and the composer's 1.8 s second parse: not measured again.
- A partial clone that fetches missing objects, since that reaches a remote.
- The full mutation sweep.

VERDICT: CONVERGED
