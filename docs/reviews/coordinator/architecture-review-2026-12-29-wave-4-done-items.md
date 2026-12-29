# Architecture review (Phase 6, narrow): the done items of the wave 4 spec (backlog #1115)

**Verdict: LAND WITH A NAMED EDIT.** The ten done items are sound as a structure. The fix-induced findings share one cause: a promise is made in one place, and a done item or a prose line copies PART of it by hand. The edit puts each such promise in one table that the item reads row by row. No scope, hour, question or recommendation changes.
**Subject:** `docs/superpowers/specs/2026-12-29-explain-plugin-wave-4-design.md` at `80826d170`. **Armed by** rounds 2 (CX-2, CX-3) and 3 (CL-1). **Runs:** 21 scratch worlds of the 24 components, built as §1 says, scratch home, the stand-in `gh`, `--out` as every facts row used; the folder is deleted. `scripts/`, `.claude/`, `.agents/` do not differ between `a236ae750` and `80826d170` (`git diff --stat`, empty).

## 1. Each fix-induced finding
| Finding | Fault of | Evidence |
|---|---|---|
| CX-2 | how the item is built | Part K promised two things. P9 observed one. The item copied part of a promise. READ. |
| CX-3 | how the item is built | Cut 7's table has a column "in this repository". No item followed the file there. READ. |
| CL-1 | how the item is built | RAN. P4 (d) names two refusals. Five write the earlier page: backlog file, asks folder, origin, login, ledger line. |
| CL-2 (not fix-induced) | the same cause | RAN. Cut 5 names two files. Only one had an observation. Reproduced in a world on `main`. |

**One cause.** A list lives in a cut, a part or a table. An item restates some of its members in a bracket. Nothing lets a reader count the members against the copy. Each fold then adds members by hand and misses some.
**The proof that it is structure, not one edit:** round 3's own fix for CL-1 names the asks folder and the origin. Run today it would be wrong again. A missing `docs/backlog.md` writes the earlier page too, and a missing `docs/features.md` does not. The table holds those two as ONE row, so no wording of that row can be right.

## 2. Can a change of structure remove it
Yes, for the table. A table with fixed columns leaves no cell to forget: every row must say what each run leaves.
P4 then names no input at all, and §4 only points. That removes three copies and the bracket in P4 (c).

Other places of the same shape, searched in every item:
- **P7 (d)** says it "holds what cut 7 keeps" and lists four of the six kept things. Same fault, not yet found.
- **Cut 1 names `--print-out`.** No item observes it. Today `goal-tree.py --print-out` is refused as unknown (RAN).
- **Cut 5, `session-state.py`.** CL-2. No item observes it.
- **Cut 1, `explainer-serve.py`.** P5 (a) holds today with the file unedited [F15]. Its only holder is P8 (a), through the suite of `regen-pages.py` (READ: the comment above `SERVED_ROOT_PAGES`). NOT RUN. Named in the map below.
- No item cannot fail. P2 (d), P7 (d), P10 (b) hold today and are guards on our side, as the spec says.

## 3. The edit, ready to paste
**E1. §2: replace the table "What a project must have, and what it sees without it" and its heading line with:**
```
**What a project must have, and what it sees without it.** The table states what holds AFTER the wave. "new" is a
page built from this run. "earlier" is a page written from the newest complete snapshot, which says so. "none" is
no page. Today differs in two rows only. R1: no message names a template [F6]. R7: exit 2, "couldn't find remote
ref refs/heads/master", no page [F9]. The rule the rows show: a hand-written input that is absent or wrong leaves
no page; a live read that fails leaves the earlier page.

| Row | The project lacks (R10, R11: has) | Exit | Words the message holds | Page, after an earlier complete snapshot | Page, with none |
|---|---|---|---|---|---|
| R1 | `docs/goal-threads.md` | 2 [F6] | `docs/goal-threads.md does not exist` [F6], and the path of the shipped template (cut 6) | none [F30] | none [F30] |
| R2 | `docs/features.md` | 2 [F12] | `docs/features.md cannot be read` [F12] | none [F30] | none [F30] |
| R3 | `docs/backlog.md` | 2 [F12] | `docs/backlog.md NOT READ` [F12] | earlier [F30] | none [F30] |
| R4 | `docs/asks/` | 2 [F7] | `docs/asks/ is missing` [F7] | earlier [F30] | none [F7] |
| R5 | a remote `origin` | 2 [F7] | `git fetch origin exited 128` [F7] | earlier [F30] | none [F7] |
| R6 | a logged-in `gh` (owner decision) | 2 [F8] | `gh pr list: exited` [F8] | earlier [F8][F29] | none [F7] |
| R7 | a branch named `master` | 0 (cut 5) | none | new (cut 5) | new (cut 5) |
| R8 | the ledger `.claude/inflight.jsonl` | 0 [F22] | none | new [F30] | new [F22] |
| R9 | `docs/goal-tree-answers.json` | 0 [F22] | none | new [F30] | new [F22] |
| R10 | a goal heading that is no node of the features file | 1 [F12] | `names no node of docs/features.md` [F12] | none [F30] | none [F30] |
| R11 | a line in the threads file that is not a thread | 1 [F12] | `MALFORMED — line` [F12] | none [F30] | none [F30] |
| R12 | a readable ledger line | 2 [F23] | `unreadable` and `NOT READ` [F23] | earlier [F23] | none [F23] |
```
**E2. §1: replace P4, from its heading to the end of its "Before" paragraph, with:**
```
**P4. A missing input gives what §2's table says.** Each row of the table "What a project must have" is run twice:
in a world with no snapshot, and in a world where one build has already succeeded. This item names no input.
(a) The exit code is the row's, in both runs.
(b) Where the row's page cell is "new": `goal-tree.html` in the page root is newer than the start and does not
hold "could NOT run".
(c) Where the row's code is not 0: the message holds each of the row's words, prints no traceback, and names no
script absent from the world.
(d) Where the row's page cell is "earlier": the page is newer than the start and holds "could NOT run" and "newest
COMPLETE snapshot". Where it is "none": no `goal-tree.html` is newer than the start.
(e) In the world on `main`: the page text holds no word `master`; and `python3 scripts/session-state.py --done <id>`,
for an entry whose thread names a ref of the committed threads file, prints no line holding `NOT CHECKED` or
`origin/master`.
Before: every cell holds today but those of R1's template and R7 [F6][F9]; the cells cite their rows. The plain
command names an absent script [F5]. (e) fails for the state report [F31]; the page of a `main` project is not
built today [F9]. The login row's words on the page in a world are NOT VERIFIED; in a clone they hold [F29].
```
**E3. §4: replace the bullet "A broken ledger line, or no login, still leaves a page" with:**
```
- **Some refusals still leave a page** when an earlier complete snapshot exists, and the page says it is the older
  one. Which ones is the column "after an earlier complete snapshot" of §2's table. It is not restated here.
```
**E4. §1, P2: add after (d), and add to its "Before":**
```
(e) In the world, `python3 scripts/goal-tree.py --print-out` exits 0, prints the path of `goal-tree.html` in the
page root, and leaves no file newer than the start.
```
Before: `--print-out` is refused as an unknown argument, exit 2 [F31].

**E5. §1, P7 (d): replace "Its text holds what cut 7 keeps:" with:** "Its text holds four of the six things cut 7
keeps; the note on the first line of `--print` and the format of the reply are kept and not observed:".

**E6. §1: add after the paragraph that begins "**Done** is the ten items below":**
```
**Each cut, and the observation that is false when its file is left alone.** A cut or a file added later gets a row here first.

| Cut | File | Observation |
|---|---|---|
| 1 | `goal-tree.py` | P2 (a), (b), (e) |
| 1 | `explainer-serve.py`, `regen-pages.py` | P8 (a), the suite of `regen-pages.py` (READ, NOT RUN) |
| 2 | `goal-tree.py` | P5 (b) |
| 3 | `backlog_vocab.py` or its caller | P3 (c) |
| 4 | `goal-tree.py` | P3 (d), (e) |
| 5 | `goal-tree.py` | P4, row R7 |
| 5 | `session-state.py` | P4 (e) |
| 6 | the template, `goal-tree.py` | P1 (a); P4, row R1 |
| 7 | `.claude/commands/goal-tree.md` | P7 (b), (c); P8 (c) |
| 8 | `session-state.py` | P10 (a) |
```
**E7. §3: add two rows, and in the opening paragraph add "F30 and F31 at `80826d170`":**
```
| F30 | W | What each missing input leaves, with and without an earlier complete snapshot | for each of nine inputs, two new worlds; in the second, `gt --out first.html` first (exit 0); then take the input away and `gt --out x.html`; `grep` `x.html` for "could NOT run" and "newest COMPLETE snapshot". The nine: the threads file, the features file, the backlog file, `docs/asks/` moved away, `origin` renamed, a `gh` that exits 4, a heading `## GOAL nope`, a prose line under a goal, `not json` in the ledger. Then `gt --out` twice in a world with no ledger and no answers file | with none: no `x.html`, all nine. After a snapshot: `x.html` written and holding both phrases for the backlog file, `docs/asks/`, `origin`, the `gh` and the ledger line; no `x.html` for the threads file, the features file, the heading and the prose line. Codes and words as [F6][F7][F8][F12][F23]; no traceback. Twice: exit 0 both; the second page does not hold "could NOT run" |
| F31 | W | In a world on `main`, closing a ledger entry cannot check its thread. `--print-out` is no flag of the goal tree | a world made with `git init -b main`; `run python3 scripts/session-state.py --add u1 "w" "d" --goal welcome-screen --thread "fix · backlog #1 · the first thread" --after none --done-when none`; `run python3 scripts/session-state.py --done u1`; the same two in a world on `master`; `gt --print-out` | `main`: "ledger: added u1"; "⚠ thread NOT CHECKED — origin/master:docs/goal-threads.md could not be read (exit 128: fatal: invalid object name 'origin/master'.)", "ledger: removed u1", exit 0. `master`: "ledger: added u1", "ledger: removed u1". `--print-out`: exit 2 "unrecognized arguments: --print-out". The page of the `master` world holds the word `master` once, "(master <sha>)" |
```
**E8. Two references follow.** §2, the line on part J, and §5 item 6 both say "P4 (d)". They stay true as written. P9 (b) says "every input of §2's table"; it stays true, and now means twelve rows.
**Said separately, not part of the edit.** Hours: P4 now makes up to 24 runs and P2 one more. Part J's 3.75 h was argued for two refusals. I did not change it and did not measure it. My 18 runs of F30 ended inside one call bounded at 260 s, so the cost is in writing the rows, not in running them. The three owner questions: I doubt none.

## 4. What would show this verdict wrong
- A cell of E1 found false by running it. Then the table is no better than the prose it replaced.
- Round 4 finds, in `done-items`, another item that copies part of a list. Then the map of E6 was not enough.
- The plan cannot write P4 as one rule over the rows, and needs special code for rows other than R1 and R7.
- A refusal outside the table writes the earlier page, an unreadable answers file say (§5 item 5, NOT VERIFIED).

## 5. Decided here and not written down
- **The rule behind the table.** A wrong hand-written input leaves no page; a failed live read leaves the earlier
  one. The code decided it. No spec, ADR or item says it. E1 writes it as one sentence.
- **"Same" was never decided for four rows.** The owner decided the login row. That a missing backlog file, asks
  folder, origin or ledger line also leaves an old page is inherited from the code, and kept by saying "same".
- **The words are literal.** A case needs text the message really holds. F7 writes "gh pr list exited 4"; the
  message is "gh: gh pr list: exited 4" [F8]. E1 uses only strings a facts row quotes.
- **Every fact used `--out`.** P4 will use the plain command of cut 1. That the earlier page then lands in the page
  root is a promise of cut 1, not an observation.
- **`--print-out` was decided in a cut's file cell** and nowhere else. E4 gives it an item.

## Not run
The plain command after cut 1 (not built). Any row with the real `gh`. R7 with an earlier snapshot. The suite of `regen-pages.py`. `check-explain-waves.py --run`, the mutation sweep, CI, a browser, the document guards.
