Reviewed head: 1b9168533f15252d96e3128aad65b61346088585

## Findings

### CL1-1 (MAJOR) — the page says `no commit yet` of a repository that has commits

- **Place:** `scripts/gen-goals-page.py:663` (`collect`), `:2643-2646` (`main`).
- **Claim:** the plan's row W2 and the comment on `NO_COMMIT` (line 313) say the words stand where "the project has none".
- **True instead:** they stand whenever git exits with any error. A scratch project with one commit, built by the real command:
  - git refuses the folder (`GIT_TEST_ASSUME_DIFFERENT_OWNER=1`; git says `fatal: detected dubious ownership in repository`):
    `Generated from the node tree · no commit yet · no commit yet ... commit UNKNOWN (git exited 128)`, and on each card
    `derived from git at no commit yet`. Exit 0. The same folder without that refusal: `derived from git at e9a6bf90`.
  - `.git/HEAD` damaged: the same words.
  - Before the change all three places said `unknown`, which was true. Now the top line also disagrees with the bar beside it.
- **Smallest fix:** say `NO_COMMIT` only when git shows an unborn branch (`git symbolic-ref -q HEAD` answers and
  `git rev-parse -q --verify HEAD` exits 1), or there is no repository; else keep `unknown`. One case with a git that exits 128 and a commit there.

### CL1-2 (MINOR) — a header with no backticks and no `ADR:` part is in no list, and is counted as declaring none

- **Place:** `ANCHOR_CLAIM`, `scripts/check-anchors.py:88`.
- **Evidence:** `> **Anchor:** alpha` under a title: no `header not read:` line, not on the page's list, and it is in
  `3 more under docs/superpowers/specs and /plans declare no anchor`. So is `> **Anchor**: `alpha` — **ADR:** 0001`.
  Each of R10's two mistakes alone is found; both together are not.
- **Smallest fix:** none in the pattern (the plan's prose line `**Anchor:** none` is the same form); say the bound where the words are explained (Task 4's page).

### CL1-3 (MINOR) — a document that only quotes a header is listed under `Header not read`

- **Place:** `unread_headers`, `scripts/gen-goals-page.py:547`.
- **Evidence:** a spec with no header and the line ``Every spec opens with `**Anchor:** `alpha`` and that is all.`` is listed, and so is
  an ADR whose Context quotes it. This repository has no such document (its list is empty). The plan's W6 defines the list by `anchor_claims`, so the code does what the plan says.
- **Smallest fix:** state the bound in the docstring of `unread_headers`.

### CL1-4 (MINOR) — in a shallow clone the page says `no commit subject ends in (#N)` of a document whose commit has one

- **Place:** `scripts/gen-goals-page.py:853`.
- **Evidence:** a scratch project whose spec and plan were committed by `older words (#5)`, `newer words (#5)` and `newest words (#5)`
  shows pull request 5. Its clone with `--depth 1` says `no commit subject ends in (#N)` on both cards, exit 0, and nothing says that the history is cut.
- **Smallest fix:** where `git rev-parse --is-shallow-repository` prints `true`, say so beside the words; or state the bound.

### CL1-5 (MINOR) — `w5-page-words` is MET for a page that lists, under `Header not read`, a document with no header or one that does not exist

- **Place:** `_w5_counts` and `_w5_words_faults`, `scripts/check-explain-waves.py:6668-6684`. The expected number of documents without an anchor is taken from the page's own list.
- **Evidence:** `w5_words_rule` called on a written good page (MET), changed in one thing each time:
  - a document with no header added to `unread`, and its count one less: MET, `0 with no anchor, as counted in the world`;
  - `docs/superpowers/plans/ghost.md`, in no world, added to `unread`: MET;
  - the words `716 review files` added: MET (`716 files` is NOT MET).
  The BOUND in the docstring names none of the three. The generator's own suite does hold the first one (mutation "a document with no header is listed as not read").
- **Smallest fix:** a fault for an entry of `unread` that is not in a list `meant` read from the world's files; else add the three to the BOUND.

### CL1-6 (MINOR) — the pattern for the number of documents also matches the line of a pull request, so the target is falsely NOT MET once a world has one

- **Place:** `W5_COUNTS["documents"]`, `scripts/check-explain-waves.py:6651`; the page's line is `gen-goals-page.py:897` (`on {n} documents`).
- **Evidence:** on this repository's page, built at the head, the pattern finds the true `90` and then about 190 numbers of pull request lines
  (`55`, `22`, `4`, ...). Each that differs is a fault. The five worlds of today hold no document, so nothing is red now; Task 4 points the
  target at "used 1", and one pull request on two documents there is enough. It fails loudly, never silently.
- **Smallest fix:** `r"(\d+) documents, \d+ with a milestone spine"`.

### CL1-7 (MINOR) — the spend log lacks rows of this branch

- **Place:** `docs/marketplace/spend-log.md:691` and after.
- **Evidence:** the rows go from `Task 2 r2 fold` to `Task 3 build`. There is none for the review round 3 of Task 2 or the architecture review
  (commit `1e18ee7cb` records both), nor for the build of the page writer's sentence (`d4c9c0d4b`).
- **Smallest fix:** add the three rows with the fold of this round.

## Held

- **A.** 247 documents: `anchor_claims` of both commits equal in all. 22,620 written heads (right, bare, two on a line, no ADR part, a line end,
  a quoted example, line 12 and later, CRLF; also read as an ADR): `parse_header` never differs and no old claim is lost, so no refusal can become a pass.
  `check-anchors.py` and `check-goal-status.py` exit 0 with the same last lines at both commits.
- **A, callers.** `check-anchors.parse_header` (takes only a well-formed claim), `check-goal-status.living_documents` (enforces when ANY claim names
  an armed node, so a wider pattern only adds refusals) and `gen-goals-page.unread_headers`. With the owner's pattern changed in a scratch clone, twice
  (second form dropped; capitals allowed), `check-goal-status.py --self-test` exits 1 by `#731 identity: the literal copy ...`: the copy can disagree.
- **B, the rest.** A long status line with `<b>`, `&`, backticks and a URL, a file name with markup, and a commit subject with markup are escaped; of two
  Status lines the first is shown; an empty one is `status line not understood: **Status:**`; `ADR-0099 ... no such record in docs/adr` is true.
- **C, the count.** 18 written documents, two ADRs among those listed: the number that declares no anchor is the number of specs and plans in neither list; no path twice.
- **D.** One number, one second, the newer commit on the plan: `newer words`. With a git that gives no answer: `older words`, the answer of before. One later
  second and no answer: still the newest, so git is not needed there. After `git mv` of the spec its card keeps the pull request through `--follow`.
  The row of backlog #1158 is rightly done. Build of this repository's page, one run each: 27.0 s at the base, 27.6 s at the head.
- **E, the rest.** NOT MET without `words`, `cards` or `unread`, and with empty words. The real page's words hold each of the five counts.
- **F.** Built at `1e18ee7cb`, at the head, and at the head with the old scripts. Kinds of changed line: the commit, day and build time; four
  `no status declared` to `status line not understood: ...`; the sentence that held "716 files"; the footer line. Nothing else.
- **G.** 13 states on 3.14 and 3.12: one FAILED line, exit 1, no page changed, no folder left. No reader of the goals page's old words is left
  (`git grep`; the hits are the features page's, the goal tree's, and the mutation that brings them back). After the rename only a failing `os.close` in
  `_folder_locked` could print the sentence; that was read, not run.
- **H.** The 148th case, shown red in a scratch clone: with the clause `is_after(kept, p)` turned into `not is_after(p, kept)` it is the ONLY red, 147/148; with
  the arguments swapped, or the answer not used, it and its neighbour are red. Control 148/148. No manifest entry names it, so the sweep does not hold it.
  Mutations of this change run alone in private clones: 31 of the 41 new or re-bound ones (all 23 of the generator, 2 of `check-anchors`, 1 of `page_markup`,
  the first 5 of 15 of `check-explain-waves`), each red by the case it names.
- **I.** `check-sweep-growth.py`: growth 1,216.1 s, allowance 1,217 s, OK. The margin is 0.9 s: any mutation that a fold adds needs its own row.
  `check-plan-code.py --anchors .` is clean: every anchor once, every count equal to its pin. ci.yml, `WAVE5_REQUIRED` and the plan's five ticks agree.
  The real target, run alone in this worktree with `--require w5-page-words`: MET, exit 0. Its five pages hold 0 documents, so three of its five counts are only ever 0 there.

## Not checked

- G: a failing `os.close` after the rename (above). D: a history with commits whose times go backwards.
- E: the whole `--wave 5 --run` (only `w5-page-words` was run); so for the other targets of waves 2 to 5 "no changed answer" rests on reading the diff.
- H: the other 10 new mutations of `check-explain-waves.json` (stopped for time); the whole suites of `check-explain-waves.py` and `page_markup.py` unmutated, and the plan's M17 list beyond the two checks named under A.
- I: the row of backlog #1161 was compared with section 4 of the architecture review and agrees; the faults it tells of `gen-features-page.py` were not run again.

VERDICT: NOT CONVERGED
