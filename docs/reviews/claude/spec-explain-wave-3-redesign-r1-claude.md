Reviewed head: 83b9bafe77f88ceee8a15d3399e418ca14f08082

# Wave-3 spec, redesigned form — round 1, Claude half

Document: `docs/superpowers/specs/2026-12-24-explain-plugin-wave-3-design.md`. §9 was not reviewed.

**Rows of §4:** 50. Run: 49 (F1 to F49, by a script that takes the commands, the world builder and the tree from the
document itself). Reproduced: 49. The only differences are values that vary per build: times, world commits, and the
checksum in F37, which was equal before and after the build in my run as in the row. F50 is a READ row, checked by
reading `fetch_every_suite` and `suites_fresh_rule`'s description in `scripts/check-explain-waves.py`: it supports
its claim. Not run: 0. The suites were run (F6, F31 to F33, F48).

Class: (a) untrue or unsupported sentence about present behaviour outside §4; (b) facts row that does not reproduce;
(c) something else.

## Findings

### CL-1 — MAJOR (a) — "the page reports tree problems itself" is false for most tree problems

- **Where:** §8 Q2, row "the reader of the features page", column C. No row is cited.
- **Input:** a world of §4 with both goal-tree files present so that `check-features.py` can answer. One fault at a
  time in `docs/features.md`; then `check-features.py`, then `gen-features-page.py --out <new file>`.
- **What happens:**

| Fault | Checker | Page |
|---|---|---|
| malformed `done:` line | exit 1, named | built, exit 0, band "docs/features.md does not validate" |
| area claimed by two nodes (F20's edit) | exit 1, named | built, exit 0, nothing said |
| `state: weird` on three nodes | exit 1, three problems | built, exit 0, nothing said |
| a node with no `for:` line | exit 1, named | built, exit 0, nothing said |
| a row whose area no node claims | exit 1, area named | **no page**, exit 1 (CL-2) |

- **Why:** the `warn` band in `render()` is filled only from the problems the parser returns, not from the checker's
  other rules.
- **Should be:** the cell states which problems the page shows. As written it tells the owner that option C (and
  Q6-B, which also leaves the checker unusable) loses nothing for the reader.

### CL-2 — MAJOR (c) — the owner tables omit the situation in which the page is refused outright

- **Where:** §8 Q2, Q3 and Q6. §8 says each table "has a row for each situation a person can be in".
- **Input:** in the world, `areas: (site)` changed to `areas: (zzz)`, so open rows have an area no node claims. This
  is what a new project gets by adding a backlog row with a new area, item 7 (b)'s own case.
- **What happens:** `gen-features-page.py` prints
  `REFUSED — G7: the cards' primary open-gap counts sum to 2, but the backlog has 4 distinct open rows. …`, exits 1
  and writes no page. The message names neither the area nor the row. `check-features.py`, when it can run, says
  ``backlog area `site / print` is claimed by no node``.
- **Effect on the questions:** no cut changes this. Under Q2-A the person can run the checker and learn the area.
  Under Q2-C and Q6-B the checker exits 2, so nothing tells them. Q2 says "No difference" for the reader in all
  three columns; Q6 says "The same page" for A and B. The case for the recommended answers is stronger than the
  tables show, and B's cost is understated.
- **Should be:** a row for this situation in Q2 and Q6, stating both outcomes.

### CL-3 — MAJOR (c) — no cut names the declaration the new template needs, nor the CI step of item 1 (c)

- **Where:** §5 cut K "Files"; "Declaring the wave-3 subset is one line" (In plain words); §3 row "Set".
- **Evidence:** in `docs/marketplace/components.json`, component `gen-features-page` has `files` =
  `["scripts/gen-features-page.py"]` only. The backlog template ships because it is listed under `gen-backlog-page`
  there, and it is also listed in `docs/marketplace/shipping-sets.json`. The world is staged from these file lists.
- **What happens:** a builder who adds the subset line and does cut K's listed files gets a world with no
  `scripts/features-template.md`. The world of §2 cannot be staged (its `docs/features.md` is copied from that file)
  and item 3 (b) and (c) fail.
- **Second part:** item 1 (c) needs a new step in `.github/workflows/ci.yml` (one exists per wave). Neither the
  "Set" row nor any cut names it; cut L names a different CI line.
- **Should be:** cut K names the declaration of the template in the component map; "Set" names the CI step.
  Neither is in §9.

### CL-4 — MAJOR (a) — "eight were run on this commit … Three have a part marked NOT RUN … 4, 9 and 10" is untrue

- **Where:** "What could not be run", In plain words; repeated by the "Before" lines of §2.
- **Evidence:** parts of the "eight" with no row and no NOT RUN mark:
  - item 5 (d), following every link. Q4 itself says "following them was not run".
  - item 3 (c), running the printed copy command: impossible, no command is printed [F18] and no template exists [F47].
  - item 2 (d), nine settings for two generators: §4 has only the F10 refusal and single settings.
  - item 6 (b), one more node with no goal tree.
- **What should happen:** those lettered parts say NOT RUN with a reason, and the count is corrected.
- **For information:** I followed the links of 5 (d) on a page built with the backlog page and two stand-ins,
  served by the world's own server on port 7497. Every link starting with `/` answered 200.

### CL-5 — MAJOR (a) — this repository's page is not "rebuilt on every edit"

- **Where:** §8 Q3, last table row ("is rebuilt on every edit"); also "What is cut from the wave" ("The hook that
  rebuilds the page on every edit"). F37, cited in the Q3 row, was run by hand in a world and shows nothing of this.
- **Evidence:** `.claude/hooks/regen-features-page.sh` exits 0 unless the edited file is `docs/features.md`,
  `docs/backlog.md`, or under `docs/adr/`, `docs/superpowers/specs/`, `docs/superpowers/plans/` or `docs/reviews/`.
  When it does run, it builds from `origin/master`, not from the edit.
- **Should be:** "rebuilt from master when one of its source files is edited", with a row. The effect is small; it is
  MAJOR only because the brief puts every false present-tense sentence there.

### CL-6 — MINOR (c) — item 9 can pass while the page still makes a claim about this repository

- **Where:** §2 item 9 against the goal "No sentence on the page describes this repository"; `render()` in
  `scripts/gen-features-page.py`, last `legend` paragraph.
- **Input:** any build in the world. The page reads "Tree: docs/features.md · Enforced by scripts/check-features.py".
- **What happens:** in this repository a CI step enforces it. In a new project nothing does. The line passes
  9 (b) to (d), and cut K changes "two sentences", not this one. Item 10 (c) would report a change to it, since the
  line is not among the values set aside. Under Q6-B the named script exits 2 there, yet Q6 says "the goal as written
  is met".
- **Should be:** either item 9 and cut K cover the line, or the goal's sentence is narrowed to what item 9 tests.

### CL-7 — MINOR (c) — Q2 column A omits its own refusal, and F22 tests a malformed line

- **Where:** §8 Q2 first row, column A; cut L; item 7 (f); F22.
- **What happens:** Q2-A and cut L say a project with neither file gets exit 0. Item 7 (f) requires exit 2 when a node
  has a `done:` line. The owner is not told of that exception.
- **Also:** F22's line, `done: the welcome screen ships`, is not a valid `done:` line. With both files present the
  checker answers a malformed one with exit 1 (`has a malformed done: line`), not 2. So after cut L the exit for
  F22's input is open, and item 7 (f) does not say which form it means. A valid line,
  `done: 2026-12-24 10:00 "yes"`, also gives exit 2 today with neither file (run).
- **Should be:** a Q2 row for the case, and "a well-formed `done:` line" in item 7 (f).

### CL-8 — MINOR (a) — present-tense sentences with no row, or with a row that shows less

No row cited:

- "Page root … It is `~/explainers` unless the variable `EXPLAINER_SERVE_ROOT` is set": true of the backlog generator
  and the server, not of the features generator today [F12].
- Item 4: the driver "runs the page's own script in jsdom … not a real browser".
- Cut L: "the other scripts that read the two files are not in the subset". True by reading F42 against the map.
- Q3: "The composer is the step that lifts the Ask tray from another page, or from the shipped seed page".
- "Claimed: it loads, and its suite passes" (`check-anchors`): the suite does not pass in a world today [F33]; it
  reads as a present claim but is one about after cut N.

Row shows less than the sentence:

- Q3: "marks the page for any exit but 0" cites F39, which tried exits 1 and 0 only. `mark_pages` in
  `scripts/regen-pages.py` does treat every non-zero code alike, so the sentence is true; the row does not show it.
- Q3, "no page yet; the composer fails even so" cites F9, where the seed page was never tried.
- Q3, "this repository … A failed compose keeps the page" cites F37, which ran in a world.

## Held

1. **Rows (point 1):** all 49 runnable rows reproduce; F50 reads as stated.
2. **Closure (point 6):** a copy of the map with the subset added prints `0 gaps`, exit 0; the three components reach
   only each other and wave 2's subset [F2] [F3].
3. **Hours (point 7):** 2.0 + 2.0 + 3.5 + 1.5 + 2.5 + 3.5 + 2.5 = 17.5; without L and N 12.5; Q2-C 16.0; Q4-B 15.0; the
   5.0 h of Q6 agrees.
4. **Links to documents:** I expected `/src/docs/…` links to be dead in a new project. With a spec, a review and a
   commit added, both links answered 200 from the world's server, and the commit showed as plain text with no remote
   and with a remote that is not GitHub.
5. **Second build:** I expected a rebuild to lose the tray when the generator's own page is the only one. The backlog
   generator, whose rule cut K shares, built twice in a row and kept its tray both times.
6. **A dropped band:** items 5 and 9 have no spec, decision or commit in their world, but item 10 (c) compares this
   repository's page, which has them, so a build that dropped one would be caught.
7. **Item 11 and Q3 column A″** agree with each other in all four composer situations.
8. **Item 10 (a):** six of the eight suites have rows, and the two that do not are named NOT RUN.

## Not checked

- The suites of `explainer-serve.py` and `regen-pages.py`, and any real rebuild through `regen-pages.py`.
- Item 4's tray round trip: jsdom is not installed in this worktree, and linking it in was not allowed.
- Item 2 (d)'s nine settings on the backlog generator, so I cannot say each is reachable as described.
- The outside figures quoted in §3 (inventory 2.0 h and 11.0 h, steering page 1.5 h and 3.0 h, wave 2's 22.5 h) and
  the quoted answers of earlier waves.
- Whether every file in F40 to F43 needs an edit: §9 leaves that to the plan. No mutation was run.
- The other half's review was not opened.

VERDICT: NOT CONVERGED
