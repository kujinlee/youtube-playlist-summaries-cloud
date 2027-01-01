Reviewed head: cb2f181b272c597f90d7d9d323a500dee35a9d07

## Findings

### CL3-1 BLOCKER (rare input, from small-defects-joint, PR #835): the delete hook lets through a delete that origin/master refuses

Place: `scripts/check-rm-backup.py`, the `cd` branch of the command reader, `if here is not None and (risky or not os.path.isdir(dest)):`. Master tests `os.path.isdir(here)`. Flagged id `f7ce2083a59f`.

Claim refuted: the new test only adds refusals. `docs/reviews/claude/small-defects-1068-r1-claude.md:60` says "when the path as written is a directory, the collapsed one exists".

What is true: with a symbolic link before `..`, the path as written is a directory and the collapsed one is missing, and the shell follows a third path. World: `a/link -> other/deep`, a file `other/b/keep.txt`, `other/b` a directory, no `a/b` as the hook sees it. Command `cd a/link/../b; rm keep.txt`:
- this branch: `('plan', [])`, so the delete is allowed and nothing is backed up;
- origin/master: `Refuse: the relative target keep.txt follows a cd the hook cannot follow`;
- `/bin/bash` and `/bin/zsh` both end with 0 and `keep.txt` is gone.

With `&&` in place of `;` both versions allow it, so that hole is older. `cd none/..; rm keep.txt` is refused now and was allowed on master, which is what the change was for. It is a Blocker only by the brief's definition ("a gate passes that master refused"): the command is rare. The code belongs to PR #835, so the fix belongs there, before it merges.

Smallest fix: certain only when both exist: `if here is not None and (risky or not (os.path.isdir(dest) and os.path.isdir(here))):`, with a case of this shape. Tried on a scratch copy: the command is refused again, `cd none/..` stays refused, and the suite passes 193 of 193.

### CL3-2 MAJOR (words only): the note of `--add` says the page leaves the entry off, and the page shows it

Place: `scripts/session-state.py`, `unhung_note`: its docstring, both notes ("the goal tree page leaves this entry off until ...", "without which the goal tree page leaves this entry off"), the case "... and says the page leaves it off", and row 1145 ("`--add` now says that the page leaves it off"). Claim E.

What is true: `derive` in `scripts/goal-tree.py` puts an entry whose goal has no heading among the loose ones, and the tree draws it. Derived and printed in a scratch world with the goal `h` and no `## GOAL h`:

    IN FLIGHT, UNDER NO GOAL (from .claude/inflight.jsonl)
    └─ my-entry · the work of my entry · ⚠ its goal 'h' is not declared in docs/goal-threads.md · ...
    ⚠ ledger: entry my-entry: goal 'h' is not declared in docs/goal-threads.md

Where its reference is a thread of another goal, it is shown in flight there. So the entry is on the page in both states; only its place under its own goal is missing. Round 1 (CX1-1) took the same wrong premise, and its ruling did not look at the page.

Smallest fix: say "the goal tree page shows this entry under no goal until `## GOAL h` is in docs/goal-threads.md", and the same in the second note, the docstring, the case name with its two mutations' `expect`, and the row.

### CL3-3 MINOR: a narrower rule keeps the `PROBES` names right and gives back nearly all of the loss

Place: `scripts/check-plan-code.py`, `known_length`. Claim B.

Rule R1: a way after the first counts only when it accounts for the WHOLE name (`if way and <the sum> != len(name): continue`). Counted over the distinct names of the 127 manifests, and the 29 names made from the keys of `PROBES`:

| last word gone | as shipped | R1 | first way only (before) |
|---|---|---|---|
| spelled: refused / listed / pass | 8,699 / 320 / 3 | 8,855 / 164 / 3 | 8,856 / 164 / 2 |
| built: refused / listed / pass | 468 / 232 / 19 | 537 / 163 / 19 | 538 / 163 / 18 |
| the 719 built names, whole: pass / listed | 647 / 72 | 647 / 72 | 647 / 72 |
| `PROBES` names, whole | 29 pass | 29 pass | 14 refused, 14 listed, 1 pass |

Of 1,869 names printed by the suites I ran, none that is listed as shipped is refused by R1. Its cost: a right name that has a part known only at the run AND whose first places are wrong is judged by the first way, as before this fix. Neither set above holds one.

Tried on a scratch copy: one case of the suite then differs, "when a later fixed part has no other place, the one before it moves to its next place", whose third name is refused in place of listed; so the case changes with the rule. (Three more were red only because the clone has no node_modules.)

Smallest fix: R1, one line, that case, and the figures of the comment and the row; or say in the row why the wider rule is kept.

### CL3-4 MINOR: the figures of row 1143 are not those of this head

Place: `docs/backlog.md`, row 1143, and the comment above `KNOWN_SHARE`. Claim H. Counted here with the script's own functions: 12,705 names, 11,857 spelled whole (the row: 12,672 and 11,824); cut by the last word, 8,699 of 9,022 refused, 320 listed, three pass (the row: 8,679 of 8,999, 318, two). 766 built, 82 listed, and 468 / 232 / 19 of 719 are right. The later mutations of the join moved them. Fix: count once more after the last fold, or name the commit the figures were counted at.

## Held

- A: no real name is refused. `known_length` is never lower than in round 1: its first way is the old one, and every further way can only raise the best. So all of the 12,000 names that round 1 recorded and did not see refused stay accepted or listed, and the 9 refused ones were `PROBES` names: all 29 I built from its keys now pass whole. Tried again with 2,295 names printed by 48 suites: 2,191 whole, 102 listed, 2 refused. Those two are message lines of `check-memory-index-budget.py` that my filter took for names, not case names.
- B: the brief's figures for built names reproduce; for spelled ones see CL3-4. The loss is larger than it has to be: CL3-3.
- C: `_splits` gave the same ways as a brute-force search on 8,000 random inputs, and the same first way. Hostile shapes (300 built texts; 50 fixed parts over 2,000 equal letters; 40 built texts over a name of 300 words; 9,999 characters) took 0.30 s at most under load. With the right way beyond the 200th, the right name and the same name with one letter wrong are both refused, as the docstring allows. No wrong name passed at the bound. `--anchors` on this tree: rc 0, 127 manifests, 11,905 entries, 82 NOT CHECKED, 28.5 s under a load of 30 to 60.
- D: through the real command line in a scratch project, each script absent, empty, `SystemExit(0)`, `RuntimeError`, `OSError` at load. `--add`: check-features.py bad gives rc 2 CANNOT RUN (an empty file: rc 1, a traceback), nothing stored. goal-tree.py bad: with `none` in both it stores and ends with 0; with a reference in `--after` or `--done-when` it ends with 1 or 2 and stores nothing. No run ended with 0 and nothing stored, or stored and failed. `--set-after` and `--set-done-when`: with `none` they write and end with 0; with a reference and a bad script, rc 1 or 2 and the ledger unchanged. `--done`: with either script bad it removes the entry, prints `ledger: removed`, and then ends with 1 or 2, because the thread line cannot be made. Master does the same, and the line says what was done.
- E, apart from CL3-2: `--add` ended with 0 for a threads file that is absent, empty, a directory, a dangling link, without read permission, with CRLF, with the heading in a code fence, and with a malformed line beside the heading. What cannot be read is said as NOT CHECKED.
- F: 640 digits are read, 641, 4,301 and 5,000 are named as a bad line, by the quick check (its case), by the page's builder (`MALFORMED — line 3`) and by `--add` (nothing stored). 640 is the lowest limit that Python lets a machine set, so the place is right. In `--after` and `--done-when` there is no such limit: 641 digits are stored, 5,000 end with 2 and nothing stored.
- G: 14 new or re-bound mutations run one at a time in private clones, and each turned the case it names red, exactly once: 1 of check-features (a reference number too long), 8 of session-state (no heading said, any heading passes, no threads file, unreadable file, exit at load of each script, the cause left out, the note after the write), 5 of check-plan-code (one way only, the part before not moved, placed again, no bound on the ways, byte order mark).
- H: no backlog row is lost or doubled against origin/master or 68ac415e3; rows 1142 to 1146 are the new ones. `sweep-growth.jsonl` keeps master's lines as its beginning and adds 13, none twice. No manifest holds a mutation name or an edit twice. Of master's mutations 9 names are gone: 7 of goal-tree.json moved to check-features.json with the grammar, 2 of ci-capacity.json were replaced with the rule they changed. The counts equal the pins (`--anchors`). Words: CL3-2 and CL3-4.
- I: apart from CL3-1, two flagged lines let through what master refused. Both are intended, and ruled under PR #835: `7e2a18af52ac` and `63894ade3bc9`.

## Not checked

- A: I recorded printed names of 48 of the 127 suites (many print none); for the rest I rest on round 1's record and on the argument above. I did not record the names of goal-tree, session-state, check-plan-code, ci-capacity, explainer-serve or check-explain-waves.
- B: nothing left.
- C: nothing left.
- D: a script that kills its own process or never returns at load.
- E: a page built by the whole command for the entry of CL3-2; I derived the tree and printed it with goal-tree.py's own functions.
- F: the quick check on a whole scratch project (mine lacked a tier list, so it was CANNOT RUN there); its suite case covers it.
- G: three new check-plan-code mutations (a part taken from the last one, a built text laid in every way, every way reads the built texts), the re-bound one with `if stop < 0`, and the mutations that came before 68ac415e3.
- H: the prices in `sweep-growth.jsonl` against the gate, and the two `self-test` counts in the headers.
- I: the two ids ruled under PR #835 and the ci-capacity ones were read in the code, not run.

## Loosening answers
LOOSENING-CHECK 7e2a18af52ac: finding: a port whose last connection attempt inside the wait timed out is now judged free, where master said it is still held (intended, ruled under PR #835)
LOOSENING-CHECK c103a75293a5: not a loosening
LOOSENING-CHECK f147366b062d: not a loosening
LOOSENING-CHECK 9fa50bc4c0f4: not a loosening
LOOSENING-CHECK 5a626b4f26a2: not a loosening
LOOSENING-CHECK d319fb1371c8: not a loosening
LOOSENING-CHECK 4783d88fb981: not a loosening
LOOSENING-CHECK e06ddb29387d: not a loosening
LOOSENING-CHECK 2d23b98a388e: not a loosening
LOOSENING-CHECK 63894ade3bc9: finding: a recorded plan is no longer refused for a malformed converged_plan line that holds its file name, when the only path in that line is another regular plan on origin/master (intended, ruled under PR #835)
LOOSENING-CHECK 6e6e6be7d0b2: not a loosening
LOOSENING-CHECK 217a44539ad8: not a loosening
LOOSENING-CHECK ffcd4421c7b7: not a loosening
LOOSENING-CHECK 1b3a1c3b0f62: not a loosening
LOOSENING-CHECK 5c8228e8ab34: not a loosening
LOOSENING-CHECK 14643cf163d1: not a loosening
LOOSENING-CHECK 4af73b922b10: not a loosening
LOOSENING-CHECK 18528eee3a6c: not a loosening
LOOSENING-CHECK f0483b0cc088: not a loosening
LOOSENING-CHECK 4cd40a6d1e7f: not a loosening
LOOSENING-CHECK 54285fe31f17: not a loosening
LOOSENING-CHECK 7fc114051fdb: not a loosening
LOOSENING-CHECK 32f7d32bd41f: not a loosening
LOOSENING-CHECK 2282d0a59056: not a loosening
LOOSENING-CHECK a9e48f41e646: not a loosening
LOOSENING-CHECK c3ce8150506a: not a loosening
LOOSENING-CHECK f7ce2083a59f: finding: CL3-1, `cd a/link/../b; rm keep.txt` with a symbolic link before `..` is allowed with no backup, where master refused it
LOOSENING-CHECK 2b2328349bd1: not a loosening
LOOSENING-CHECK b5b7eec2b60d: not a loosening
LOOSENING-CHECK 3e5a30bba213: not a loosening
LOOSENING-CHECK f87c6e435367: not a loosening
LOOSENING-CHECK e559b3f3448c: not a loosening
LOOSENING-CHECK 998d005f01fb: not a loosening
LOOSENING-CHECK 2e09a20ae366: not a loosening
LOOSENING-CHECK 580e3de4af87: not a loosening
LOOSENING-CHECK 14d44e4c6dfc: not a loosening
LOOSENING-CHECK ce250dbea0a4: not a loosening
LOOSENING-CHECK 76be1df6416f: not a loosening
LOOSENING-CHECK 2576240752c7: not a loosening
LOOSENING-CHECK 5af7fe68d334: not a loosening
LOOSENING-CHECK 4ed918f278c8: not a loosening
LOOSENING-CHECK 85755010fdd8: not a loosening
LOOSENING-CHECK a526bae962be: not a loosening
LOOSENING-CHECK 130a81534a83: not a loosening
LOOSENING-CHECK 172e61c2d356: not a loosening
LOOSENING-CHECK 7fecaf926958: not a loosening
LOOSENING-CHECK 339cff510ed9: not a loosening
LOOSENING-CHECK c9601067c4d3: not a loosening
LOOSENING-CHECK d09c57408835: not a loosening
LOOSENING-CHECK 85ea836f693e: not a loosening
LOOSENING-CHECK 02e2b0e25f77: not a loosening
LOOSENING-CHECK 1c2aa8119a20: not a loosening
LOOSENING-CHECK 1cedf31d87b5: not a loosening
LOOSENING-CHECK 64c448f538ee: not a loosening
LOOSENING-CHECK 4e9c024e07d4: not a loosening

VERDICT: NOT CONVERGED
