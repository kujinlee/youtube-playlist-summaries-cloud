<!-- codex-review: model=gpt-6.1-terra -->

1. **BLOCKER — Task 2, lines 318–322; Task 3, lines 371–376.** `all proposed` supplies a value for every owner-list row without an individual decision. That is a default, which the approved spec forbids. It also lets a row added after the ask receive a proposal the owner never saw: `decide` applies the flag to the current list. Require an explicit answer for each owner-list row and reject unanswered additions.

2. **BLOCKER — Tasks 3–5, lines 237, 380–381, 421–423, 482–493.** The migration uses `gen-backlog-page.parse`, but Task 4 changes that parser to reject the unmigrated backlog before Task 5 runs the migration. The prescribed real-file migration therefore cannot read its input. Give the one-time migration a compatible legacy reader, or run it before switching the parser while landing both changes together.

3. **High — Task 7, lines 565–585; Decision 8.** Case 3.9 must rederive counts from the old commit using the word map and recorded answers, but Task 7 deletes the map, classifier and migration while retaining the case. The retained test cannot perform its stated reconstruction. Preserve a sufficient independent migration oracle for the pin, or redesign the pin so it remains executable after the one-time code is removed.

4. **High — Task 2, lines 312–322; Task 3, lines 371–379 and case 3.7.** Rows with unusual Item ticks are flagged only if they already have a status reason, and the answer grammar accepts only a status value. An otherwise clean row with `✅ **Title**` has no way to receive the severity decision case 3.7 requires. Include every unresolved Item transformation on the ask, define its answer format, and make migration refuse until it is answered.

5. **High — Reader inventory, lines 100–124; Task 6, lines 526–551.** The inventory omits `scripts/goal-tree.py:row_fates` and `fate_text`/`FATE_RE`, which interpret the Status prose. Prepending `done ` makes an originally leading `**SUPERSEDED**` or `**WITHDRAWN**` cease to match the anchored fate expression, changing the goal-tree result. Update that consumer to examine the prose after the facet and add before/after coverage for leading and historical fate markers.

6. **High — Slices, lines 185–201; Task 6, lines 526–551.** S2 removes Item ticks and changes the parser, but `check-group-claims.load_rows` continues using its independent ✅ rule until S3. A migrated `done` row with no Status-cell tick is counted open in S2. The goal-tree owner predicate likewise remains on the old marker until S3. Move these dependent readers into S2, or retain compatible data until their switch, and verify each slice against the real backlog.

7. **High — Task 7, lines 565–588.** `readers_agree` promises to compare each reader’s reported state with all four facet values, but `closed_rows`, `row_markers` as currently conceived, and open-gap results expose subsets or binary closure, not four distinct states. An absent `parked` row can be indistinguishable from an absent `open` row; a missing row can also look like a negative result. Define each reader’s expected projection and completeness separately, then test omissions and wrong classifications for each projection.

8. **High — Task 6, lines 531–545.** The proposed `needs_from_backlog` reads text after the facet, while its action detection relies on `ACTION_SUFFIX` after the old marker. For `needs-you NEEDS-OWNER-ACTION — …`, the text begins with `NEEDS-OWNER`, so a straightforward suffix check produces a decision or leaves the marker in the displayed text. Specify parsing of the preserved marker and test both action and decision rows with and without it.

9. **Medium — Task 4, case 4.8 and mutation, lines 434–435 and 447–452.** The case checks only that the message contains the four words in order. Replacing a message generated from `STATUSES` with the same literal produces identical output, so the named mutation survives. Vary or stub the vocabulary during the test and assert that the message changes with it.

10. **Medium — Task 7, case 7.2 and mutation, lines 576–588.** The real backlog is readable in the passing case. Mutating the refusal path to return an empty list is never exercised, so its named case cannot kill the mutation. Add a missing or refused input to the case and assert a failure or explicit unreadable result.

11. **Medium — Task 4, Step 4, lines 447–452.** The instruction to run `--only` “and an entry filter” names no supported entry-filter option. The current `check-plan-code.py --help` offers script selection and shards, not an entry selector. Specify a runnable isolated-manifest procedure or a supported shard invocation that demonstrably exercises the five entries.

12. **Medium — Task 5, case 5.2, lines 475–478.** The plan refers to an existing JavaScript-evaluation helper in `gen-backlog-page.py`; I could not find one. The case therefore lacks the stated execution mechanism. Specify and provide a runnable way to execute the filter script, including its runtime dependency, or test an extracted shared filtering function.

13. **Medium — Task 5, Step 7, lines 504–509.** Searching only for the literal `✅ (was` misses instructions phrased as “mark closed with ✅” or using another example. Those writers can reintroduce the removed state marker. Search for the broader closure and tick conventions, inspect the hits, and test the governing instructions.

14. **Medium — Decision 1 and case 1.2, lines 128–145 and 257–258.** The AST check detects only a single literal collection containing all four values. Four separate constants, a dictionary assembled from separate entries, or a second registry split across statements bypass it. Make the check cover the actual prohibited duplicate definitions, and include negative fixtures for those forms.

15. **Low — Task 1, lines 243–245.** The specified order strips leading non-alphanumeric characters before checking for a leading parenthetical; that strips the opening `(`, so `(was OPEN) DONE` becomes `was OPEN) DONE` and case 1.5 fails. Preserve or recognize the opening parenthesis before stripping decoration.

I independently reproduced the headline classification at HEAD: **910 rows, 825 clean** (`open` 513, `done` 309, `parked` 3), and **85 owner-list rows** by first reason (56 unmapped, 25 tick contradictions, two done-word/read-open, two owner candidates). The plan contains no fenced code blocks to extract; I checked the runnable commands relevant to the findings above.

VERDICT: NOT CONVERGED
