Reviewed head: 7071fd00e13b9781e06161a3f7a01ca0051ed628

Scope: `git diff fc265cafb..HEAD`, backlog #1088 and backlog #1103. Mutants ran on copies outside the worktree.

## Findings

### CL-1 — MAJOR — three new mutation entries name a case that does not exist, so the sweep rejects them

**Where:** `scripts/mutations/check-explain-waves.json`, the first three of the six new entries: "backlog #1088: one new mutation counts for every cut whose cases it names", "… a mutation given to one cut is never taken back for another", "… each case name counts as a mutation of its own".

**Claim (G):** each entry dies by the case its `expect` names.

**What is true:** each `expect` holds only the opening words of the case's name. The harness needs the whole name: `parse_fail_names` cuts the `[FAIL]` line at the last `: got `, and a kill is accepted only when `fails.count(w) == 1` (`scripts/check-plan-code.py`).

Evidence: the full `--self-test` on a staged copy, one mutant at a time. The unmutated copy passes 413/413. Each of the three mutants gives rc 1 and 412/413, with exactly one red case, whose name is not equal to `expect`:

| Entries | `expect` | Name of the red case |
|---|---|---|
| first and second | `explain wave 3 P7: w3-mutations-grew counts one new mutation for one cut` | the same, then `: NOT MET, naming the cut and the script, when one names the cases of two cuts and an unrelated one makes up the growth, or when three cuts share two; MET when a mutation of each cut's own can be found, whichever comes first in the list` |
| third | `explain wave 3 P7: w3-mutations-grew reads a mutation that names one case` | the same, then `, one that names a list of them, each of the list a name of its own, and one that names none; without the base commit it reads none of them` |

So CI's sweep will not credit the three to the case they name. `check-plan-code.py --anchors .` passes and cannot see it: it checks the `old` texts, not the case names.

**Fix:** put the full case names in the three `expect` fields. The code and the cases need no change: the right case goes red each time.

## Held

- **A.** `without_their_own` agreed with brute force on the number of keys left out in 40,000 random inputs (0 to 6 keys, up to 6 entries, repeated entries and keys with none included). A chain of 900 keys works; one of 1,100 raises RecursionError. The keys are cut and script pairs, a handful in all, so this is out of reach.
- **B.** The rule is MET on the real lists, read from git and both base commits, with every named case taken as passed (the suites were not run). With all of a script's names put in one entry and the growth made up by unrelated ones, it is NOT MET for `gen-features-page.py` (naming K, M and N) and `check-features.py` (naming N). From reading: entries are keyed by script and position, so the tray pair is taken together, two equal entries count as two, and one entry with two names of one cut serves that cut once. When cuts compete for too few entries the message names those left out by the assignment, which can be any of the competing cuts.
- **C.** Every reader of `obs["new"]` was changed: the rule's two, the fetch, the fixtures and the C3 cases. No other wave reads it.
- **D.** I ran `fetch_w3_keeps` and its rule with each check taken out of the generator in the wave tree. Control: MET. No exit-code check: NOT MET, the reason given was "exited 0 and wrote a page without the Ask tray". No missing-page check: NOT MET, the reason was `[Errno 2]`. No tray check: NOT MET, the page was replaced. The words in `W3_COMPOSER_WAYS` match what the generator prints. Only the beginning is compared, and the path and the composer's own output come after it, so I found no way for them to fail a right generator.
- **E.** The changed fixtures keep their reasons. The wrong lines for the three stand-in ways that give a reason now carry the right one, so they still fail on the end of the line and not on the new prefix; "a page with the tray" has no prefix and tests every line as before. Four older entries bound to the `w3-mutations-grew`, `w3-keeps-tray-page` and case-name cases still die by the names they give (run over those cases only).
- **F.** The new case passes on today's code (385/385). With `got["late"][:1]` it is the only red case, and the entry's `expect` matches exactly. The snapshot has two merges, backlog #40 and backlog #41, and its one step names backlog #11. The expected text is the text of the item `agenda_item` builds.
- **G, the rest.** The three P8 entries and the backlog #1103 entry each die by exactly the case they name and by no other. All seven `old` texts are found once. The pins equal the lists (354 and 290), the docstrings equal the runs (413 and 385), and the growth row is right (6 x 30.0 + 13.63 = 194). The two backlog rows' closing sentences are right; both still say `PR #NNN`, to be filled in when the pull request has a number.
- **H.** Both choices are sound. The row asks for a different mutation for each cut and script, and P1 to P8 and C1 to C4 are not cuts; the docstring says only that the list holds one for each. On the real list a different mutation for each of the twelve can be found. The real composer's failure comes from outside the generator, and the generator's exit-code check is held by the exit 3 way.

## Not checked

- `check-explain-waves.py --wave 3 --run --only w3-mutations-grew`: 3 to 5 minutes, over this half's limit for one command. The rule was run on the real lists without the suites, so "printed as passed" on the real tree was not seen.
- CI's sweep itself, and any older mutation outside the four named under E.
- The staged copies had no `node_modules`; both suites pass in full without it.

VERDICT: NOT CONVERGED
