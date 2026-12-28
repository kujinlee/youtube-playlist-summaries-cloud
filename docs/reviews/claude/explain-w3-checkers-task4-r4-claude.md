Reviewed head: 96f3a30fb939bc81baf6faa9f77c361cc8b701e8

Explain wave 3, checkers, Task 4, round 4, Claude half alone. Everything below was run on copies outside the repository.

## Findings

### CL4-1 — MINOR — `scripts/check-features.py`, `_slugless` and the case "without its trunks' `slug:` lines the feature tree has no level-2 node (this repository)"

**Claim refuted:** A, "no accepted edit turns the self-test red", with the `## Items` heading as the only exception.

**What is true:** a `docs/features.md` that holds only trunk nodes, with no `###` heading at all, is accepted and turns this case red. I
reduced the file to one slugged trunk that carries every area, emptied `docs/goal-threads.md` to its title, and pointed the backlog's
`epic:` tags at that trunk. `check-features.py` and `check-features.py --goal-tree` both exit 0. The self-test exits 1 with one red
case: `got (False, [], []) want (True, [], [])`. The cause is the `> 0` in
`len(nodes) == len(re.findall(r"(?m)^###", text)) > 0`.

**Why not a Blocker:** by the letter of the rule a sound edit turns red, but this one needs all 42 deeper nodes of this repository's
tree to be deleted at once. No ordinary pull request does that, and the red case names itself.

**Fix:** either write it down as a second accepted exception, or drop `> 0` from `_slugless` and keep it as a condition of the
fixture case only. The `> 0` stops an empty read from passing, so writing the exception down is the cheaper choice.

**Caused by an earlier fix:** no. The base commit `40b7ea813` already holds the `> 0`, and the folds kept it.

## Held

**A. Accepted edits, apart from CL4-1.**
- 65 kinds of edit, each run through the plain check, `--goal-tree` and the self-test: 60 accepted and green, 4 refused by the checks
  themselves, 1 accepted and red (CL4-1).
- 180 random combinations of 2 to 6 of the 60 green kinds (seed 11): 175 accepted and green, 2 refused by the checks and green, 3 that
  could not be applied together. No combination was accepted and red.
- Kinds covered: CRLF, a byte order mark, no final newline, control and Unicode line separators inside a field; `done:`, `was:`,
  `adrs:`, `proposed:` and blank lines around a trunk's `slug:`; slugless trunks with and without prose; headings without a space;
  `f-` and `goal-` slugs with no partner; node text that holds the very words the cases filter on; Items rows with odd spacing, tabs,
  leading zeros and non-ASCII digits; the `Found during testing` table moved first, also with the same row number; duplicate rows, a
  split table, a table with no delimiter, two `## Items` headings; threads file empty or with new headings; answers with keys; new
  ADRs, plans and specs.
- An `## Items` table with its header kept and all its rows deleted is refused by the plain check (exit 2), so it is no exception.

**B. Every real-tree case can go red.** Faults put in the reader, with the real cases each turned red:

| Real case | Reader fault that turns it red |
|---|---|
| decorated row in the REAL `## Items` table | `backlog_areas` returns no problem; its "line inside a table" problem is dropped |
| no level-2 node without `slug:` lines | `parse_features` makes a node of a `## ` heading; skips one heading; pops `>` instead of `>=` |
| no `f-` or `goal-` id clash | `slug_problems` refuses a `goal-` or `f` prefix with no partner |
| slug grammar | `SLUG` narrowed to no hyphen, or to at most three |
| threads names | `thread_name_problems` refuses current slugs |
| L8, both files gone | `goal_tree_kept` always true |

- The matching fault in the file also turns each of the first five red (`f-` partner, `goal-` partner of a current and of a former slug,
  bad node slug, bad trunk slug, retired threads heading, a decorated row already in the table).
- Bound: the three cases that want an empty list cannot see a reader that has gone blind, only one that refuses too much. Two of them
  also filter on message words. Rewording "f- id", "goal- id" or "is not a slug" turns 1, 2 and 1 other cases red, so the blind side
  is held by the fixture cases.

**C. The NOT RUN split.**
- In a folder with only `scripts/`: exit 4, `6 cases NOT RUN`, `150/150 self-test cases passed`, the six named whole.
- `--only` and `--require` on `w3-features-suite-world` and `w3-features-suite-here`: 2 met, exit 0.
- Seven faults in the copy, each making both targets NOT MET and the run exit 1: a case NOT RUN here, silently skipped here,
  dropped everywhere, renamed, doubled, added, and counted as passed elsewhere.

**D. The 8 entries the folds added.** Each turns the case it names red once. I read the got and want values of all eight, and each
differs in the place its name describes (for example the row taken from another table is `| 3 | x | open |`). "A heading with no space"
also turns the real-tree case red, which is settled as no finding.

**E. Counts.** 156 cases here, 150 and 6 elsewhere; `written` 156; 111 entries in the manifest and 111 pinned; the growth row is
15 x 5.055 = 76 s, which is 96 to 111 entries. `check-selftest-counts.py --only check-features.py`, `check-plan-code.py --anchors .`
and `check-fixture-variation.py scripts/check-features.py` raise nothing.

## Not checked

- The other 103 entries of `scripts/mutations/check-features.json`, and the whole mutation sweep.
- The other wave 3 targets, and any suite but the one of `check-features.py`.
- One gap that is older than this change, so not a finding: removing `branch = []` at a `## ` heading in `parse_features` leaves the
  suite green, at the base commit `40b7ea813` (155 of 155) as well as here (156 of 156).
- Edits to files outside the list in claim A, such as `docs/marketplace/components.json`.

VERDICT: CONVERGED
