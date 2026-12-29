Reviewed head: f55343f0e2a635371ffeec2641ea52b984f73d60

## Findings

### CL-1 — MINOR — the note beside the mutation count says 4 mutations were re-bound; there are 5
- **Where:** `scripts/mutations/expected_mutations.py:516`, the dated note on `"scripts/goal-tree.py": 1171`.
- **Input:** `scripts/mutations/goal-tree.json` at `6f225e0b8` and at HEAD, compared entry by entry, by name.
- **What happens:** the note says "15 added … 4 re-bound". 15 entries are new, as it says, and none is gone, but 5 old entries changed: "a malformed agenda is drawn as an empty plan", "the agenda window is not escaped", "backlog #647: the STALE line no longer says who acts …", "backlog #997 r1: a page's current agenda does not say when it was judged", "backlog #1032: --agenda with no agenda recorded prints nothing of it".
- **What should happen:** the note says 5. The pinned number, 1171, is right, and no check reads the note.
- **Fix:** in that note, `4 re-bound. 2026-12-28 backlog #1092` becomes `5 re-bound. 2026-12-28 backlog #1092`.

## Held

- **Suites.** `goal-tree.py --self-test`: 1138 of 1138, first run. `check-plan-code.py --anchors .`: every anchor resolves once and every count equals its pin.
- **No gap, no change.** `main` was run with the script of `6f225e0b8` and with HEAD's, over the same documents, a frozen copy of three real snapshots and of the real agenda log, and a fixed clock. The exit codes, the text and the whole page are byte-identical for a snapshot that holds the newest agenda (current, expired, finished and stale, no end declared), for one with no agenda over a missing or empty log, and for one from before agendas over a missing or empty log. Over a gap, the pages differ only inside the NEEDS YOU and agenda sections.
- **The matrix on HEAD.** 6 snapshot states x 13 log states x 2 clocks, 156 pairs of text and page. The log states include a newer agenda, one recorded in the same minute, an older log put back, an interrupted write, missing, empty, not JSON, not UTF-8, a folder in its place, and 200,000 nested brackets. Every run exited 0. Text and page state the same agenda facts in 144; the other 12, a folder in place of the log, differ in my comparison because it rewrote the temporary path on the page only. A second run of the agenda section's own functions over every gap state (62 states, 2 clocks), with no path rewritten, found text and page alike in all 124.
- **The next action.** Every gap prints `To read the log now: python3 scripts/goal-tree.py --agenda` under the heading, in text and page. In those 124, neither the agenda section nor NEEDS YOU's line prints "no current agenda", "the current plan", "re-records the agenda" or "Record the next one". The awk filter of the owner's `/agenda` script, run on two of these texts, keeps the line's words.
- **The ruling on round 2's CX-1 stands.** Searched `scripts/`, the hooks, the commands, the skills and the documents: only `goal-tree.py` writes the agenda log, through `_locked`, which appends and cuts nothing but blank lines after the last record. The one documented repair, in the refusal of `_open_or_refuse`, is about a closing record with no successor, so it does not touch a recorded agenda. In the real logs, read only: of 650 snapshots that hold an agenda, none differs from the log's record of the same id and time in window, end, change condition or step texts. One early identity, from before ids were stored in snapshots, has no match.
- **Mutations changed after round 1,** all four, one at a time in a scratch copy: "every newest agenda is called newer", the STALE advice, the done advice, and the re-bound backlog #647 one. Each turns red the case it names, and the printed difference is the one its name states.
- **Row 1109.** `--landed=~/p.md` reads the file in a scratch home folder at HEAD, and says NOT READ with the old script. `--record-agenda=~/a.txt` is held by its self-test case.
- **Row 1122.** The case sets the ask budget to 1.0 s, reads 20 asks, and uses a fetch of 1.2 s of real time, as the row says. It did not fail in my run.
- **Rows 1044 and 1109, and the changed docstrings and comments of the script,** agree with what ran.

## Not checked

- `--agenda` and `--snapshot --print` were not compared between the two versions by a run. READ: `agenda_gap` is set only when the run derived nothing, so neither can reach the changed words; the self-test cases of both pass.
- The mutations that did not change after round 1 were not run again. Linux was not run.
- READ, not run: `--agenda` catches only `Malformed`, so the nested-bracket log that the replay survives would still end it in a traceback. That code is older than this change, and no command writes such a line.
- READ, not run, and outside this change: `scripts/check-stalled-work.py` judges STALE-AGENDA from the newest logged snapshot and does not read the agenda log, so until a complete run is logged it can still ask for an agenda that was just recorded.

VERDICT: CONVERGED
