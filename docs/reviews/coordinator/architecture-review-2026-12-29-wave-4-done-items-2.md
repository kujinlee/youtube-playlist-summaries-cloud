# Architecture review 2 (Phase 6, narrow): the done items of the wave 4 spec (backlog #1115)

**Verdict: LAND WITH A NAMED EDIT.** No redesign. The table of §2 stays. Three sentences that were never run are replaced by what a run shows, one row is added, and P4 observes each page state through one marker in place of two phrases and a file time. The spec ends no longer than it is.
**Subject:** `docs/superpowers/specs/2026-12-29-explain-plugin-wave-4-design.md` at `032153af0`. **Armed by** rounds 3 (CL-1) and 4 (CX-1, CX-2, CX-4). **Runs:** 26 scratch worlds of the 24 components, built as §1 says: scratch home, a stand-in `gh`, a bare `origin`, `--out`. The folder is deleted. `scripts/`, `.claude/` and `.agents/` do not differ between `80826d170` and `032153af0` (`git diff --stat`, empty).

## 1. Each finding of round 4
| Finding | Kind | Evidence | Would another shape remove it? |
|---|---|---|---|
| CX-1 | a false sentence | RAN, 5 worlds. After each refusal the page at the same path kept its bytes and its time. "none is no page" was written by the first review and never run over one path. | No. The cells are right. The definition is wrong. |
| CX-2 | a false sentence, and a missed case | READ: "the rule the rows show" contradicts R3 and R12 of the table under it. RAN: a wrong answers file gives exit 0 and a new page. | No. The sentence goes. The case gets a row. |
| CX-3 | an observation that names the mechanism | RAN. Two phrases and a file time do not say whose data the page holds. A thread added between the two builds does. | Partly, see §2. |
| CX-4 | an observation with one input | RAN. When the thread IS found, `--done` prints only "ledger: removed u1". A skipped check prints the same. | No. It needs the second input. |
| CX-5 | a false cell of a facts row | RAN. The message is "gh: gh pr list: exited 4:". | No. |

**The first review's verdict, tested against its own §4.** No cell of its table was false in a run. No refusal outside the table writes the earlier page. No other item copies part of a list. Its claim holds: the table is the right shape. Its edit added two things it did not run: the meaning of "none", and the sentence that sums up the rows. Both are CX-1 and CX-2. That is the cause of round 4, and it is not a property of the done items.
**The claim that the structure is wrong, tested.** A structure fault would show as a finding no wording of one place can fix. Each of the five is fixed in one place. So the two rounds are not one fault that keeps coming back. They are sentences written without a run.

## 2. Do the done items hold more than a spec should
**In one place, yes.** P4 (b) and (d) state HOW a page is recognised: two phrases and a file time. That is detail of a case. What the owner is promised is WHICH DATA the page holds.
**The cut as proposed (P4 says only "each row holds", the how moves to §5): I do not recommend it whole.**
- CX-1: it only hides it. The fault is the meaning of "none" in §2. With the how moved out, the plan would have to decide what "no page" means beside a page that is already there.
- CX-3: it removes the wording, and loses the falsifier. The plan could write a case that looks for two phrases again. Nothing would notice: the mutation list of part L holds entries for the scripts a cut edits, not one for every case.
- CX-4: it only hides it. A case with one input passes with the check skipped, wherever it is written.
**What I keep from the cut.** P4 names the three things that must be told apart, and each by ONE observation I ran: a thread added after the first build. A new page holds it. An earlier page holds the first thread and not it. "none" leaves the bytes alone. That is what holds, not how a case is coded. It takes fewer lines than the phrases did.

## 3. Facts settled by running
| | Input | Exit | What was seen |
|---|---|---|---|
| a | a page built to `p.html`; then the threads file, or the features file, taken away; or a heading `## GOAL nope`; or a prose line; then the build to `p.html` again | 2, 2, 1, 1 | `p.html` has the same hash and the same time, all four. Its text says "Built 2026-12-29 04:16 · newest snapshot 2026-12-29 04:16". Nothing on it says a later run was refused. |
| a | the same, with the backlog file and the snapshot log taken away | 2 | the same: "holds no complete snapshot, so no page was rendered", `p.html` unchanged |
| b | `not json` in `docs/goal-tree-answers.json`, with no snapshot and after one | 0, 0 | a NEW page, no "could NOT run". Terminal: "⚠  goal tree: answers NOT shown — goal-tree-answers.json is unreadable (JSONDecodeError: …)". Page: "⚠ Answers to questions asked here are NOT shown: goal-tree-answers.json is unreadable (JSONDecodeError: …)" |
| b | `[]`; `{"a": 1}`; `{"answers": "x"}`; `{"answers": [{"key": "k"}]}`; each twice | 0, all eight | a new page each time. The reason differs: "unreadable (TypeError: …)", "unreadable (KeyError: 'answers')", "`answers` is str, not a list", "entry [0] lack key, q or a". All hold "answers NOT shown" in the terminal and "NOT shown" on the page. |
| c | a `gh` that exits 4, with no snapshot | 2 | "CANNOT RUN — the snapshot was NOT logged: gh: gh pr list: exited 4:" then "CANNOT RUN — .claude/goal-tree-log.jsonl holds no complete snapshot, so no page was rendered." |
| c | the same after a snapshot | 2 | the first line, then "goal tree page -> x.html". The page: "The live read at 2026-12-29 04:18 could NOT run, so it was not logged: gh: gh pr list: exited 4:. The tree below is the newest COMPLETE snapshot." |
| d | `--done`, branch `master`, the thread is in the committed threads file | 0 | "ledger: removed u1" and nothing else |
| d | `--done`, branch `master`, the thread (`backlog #2`) is not in it | 0 | "⚠ this entry's thread is on NO tracked goal on origin/master — the goal tree drops it now; add under `## GOAL welcome-screen` of docs/goal-threads.md: - fix · backlog #2 · another thread", then "ledger: removed u2" |
| d | `--done`, branch `main` | 0 | as [F31]: "⚠ thread NOT CHECKED — origin/master:docs/goal-threads.md could not be read (exit 128: …)", then "ledger: removed u1" |
| e | a build; a second thread added; then each of the five "earlier" inputs (backlog file, `docs/asks/`, `origin`, a `gh` that exits 4, a ledger line), each in its own world, to the same path | 2, all five | the page is newer, holds the first thread, does not hold the second, and holds both phrases; no traceback. With the stand-in of §1 the next build holds the second thread and no "could NOT run". |

## 4. The edit, ready to paste
**E1. §2: replace the paragraph above the table, "**What a project must have** … leaves the earlier page.", with:**
```
**What a project must have, and what it sees without it.** The table states what holds AFTER the wave. A page cell
says what the run WRITES. "new": a page from this run's read. "earlier": a page from the newest complete snapshot,
which says the live read could not run. "none": nothing; a page built before stays byte for byte [F32]. Today
differs in two rows only. R1: no message names a template [F6]. R7: exit 2, "couldn't find remote ref
refs/heads/master", no page [F9].
```
**E2. §2: add under row R12:**
```
| R13 | a readable `docs/goal-tree-answers.json` (it is not JSON, or JSON of another shape) | 0 [F32] | `answers NOT shown` [F32] | new [F32] | new [F32] |
```
**E3. §1: replace P4, from its heading to the end of its "Before" paragraph, with:**
```
**P4. A missing input gives what §2's table says.** Each row of that table is run twice: in a world with no snapshot,
and in one where a build has succeeded and a second thread was then added to the threads file.
(a) Both runs: the exit code is the row's; the message holds each of the row's words, prints no traceback and
names no script absent from the world.
(b) "new": `goal-tree.html` in the page root is newer than the start, holds the second thread where one was
added, and does not hold "could NOT run".
(c) "none": `goal-tree.html` has the bytes it had before the run, or is absent if it was absent.
(d) "earlier": the page is newer than the start, holds the first thread and "could NOT run", and not the second.
(e) In the world on `main`: the page text holds no word `master`. `session-state.py --done <id>` exits 0 and prints
no `NOT CHECKED` and no `master`; for an entry whose thread is not in the committed threads file it prints "on NO
tracked goal" and `main`, and for one whose thread is there it prints no line that begins `⚠`.
Before: every cell holds today but those of R1's template and R7 [F6][F9][F32]. The plain command names an absent
script [F5]. (e) fails for the state report [F31]; a `main` project gets no page today [F9].
```
The letter (d) still means the earlier page, so §2's line on part J and §5 item 6 stay true as written.

**E4. §4: replace the bullet "Some refusals still leave a page" with:**
```
- **After a refusal the browser may still show a page.** Where the table says "earlier", the page says it is the
  older one. Where it says "none", the page built before is still served, and nothing on it says a later run was refused.
```
**E5. §3, row F7, Output cell: replace** `"gh pr list exited 4"` **with** `"gh: gh pr list: exited 4:"`.
**E6. §3: add a row, and in the opening paragraph put "F32 at commit `032153af0`, " before "F30 and F31 at commit":**
```
| F32 | W | A refusal that writes no page leaves an older page at that path as it was. A wrong answers file is no refusal. An earlier page holds the snapshot's threads. Closing an entry says nothing when its thread is found | `gt --out p.html`; take the threads file away, or the features file, or add `## GOAL nope`, or a prose line; `gt --out p.html`; `shasum` and `stat` before and after. `not json`, `[]`, `{"a": 1}`, `{"answers": "x"}` in `docs/goal-tree-answers.json`, each with no snapshot and after one; `gt --out x.html`. `gt --out p.html`; append `- fix · backlog #2 · the second thread`; take away each of the five "earlier" inputs of [F30]; `gt --out p.html`; `grep -c`. In a world on `master`: `session-state.py --add` then `--done`, for a thread of the committed file and for one that is not in it | same hash and time, four of four, exits 2, 2, 1, 1; the page says "Built <time> · newest snapshot <time>". Answers: exit 0, eight of eight, "⚠  goal tree: answers NOT shown — …", a new page that holds "Answers to questions asked here are NOT shown" and no "could NOT run". Earlier: exit 2, five of five, the page newer, holds "the first thread", not "the second thread", and both phrases. `--done`: "ledger: removed u1" alone; then "⚠ this entry's thread is on NO tracked goal on origin/master — the goal tree drops it now", "ledger: removed u2", exit 0 both |
```
**Length.** P4 goes from 15 lines to 13. One table row and one facts row are added. The other pieces keep their line count. Net: 0 lines.
**Two more places, for the coordinator.** P9 (b) says "every input of §2's table": it stays true and now means thirteen rows. The Status line should name this second review.
**Said separately, not part of the edit.** Hours, scope, the three questions and their recommendations: I doubt none. One thing is not asked and perhaps should be, as a later row and not a fourth question now: whether a "none" refusal should mark or remove the older page. Its cost is NOT MEASURED. The terminal does say the refusal.

## 5. For the owner, on CX-1
When a file the tree needs is missing, the command says so in the terminal and writes nothing. The page you built before is still there and still opens, showing only its own build time, so read the terminal and not the page to know the run was refused.

## 6. What would show this verdict wrong
- Round 5 finds a new fault in P4 or the table caused by THIS edit, in a sentence that §3 above did run. Then the cause is not "written without a run", and the done items need the full cut of §2.
- After cut 1, the plain command removes or rewrites the page in the page root on a "none" refusal. Then E1 and E4 are false. All my runs used `--out`.
- A row whose page cell is "new" cannot carry a second thread, or an "earlier" page shows it. I ran five "earlier" rows and one "new" build, not R7, R8, R9 or R13 with the marker.
- A wrong answers file of some sixth shape refuses, or writes the earlier page. I ran five shapes.
- The plan cannot write (e) because the text for a thread that is not found does not name the branch after cut 5.

## Decided here and not written down before
- **"none" never meant the page is gone.** The code leaves an older page alone. E1 and E4 now say so.
- **A found thread is silent.** `--done` gives no sign that it checked. Only the input that is NOT found shows the check ran.

## Not run
The plain command after cut 1 (not built). R7 after the wave. The marker thread on rows R7, R8, R9 and R13. A real `gh`. A server or a browser over the older page. The clone of [F28]. `check-explain-waves.py --run`, any suite, the document guards, the mutation sweep, CI. Codex's own runs were not repeated beyond CX-1, CX-2, CX-4 and CX-5.
