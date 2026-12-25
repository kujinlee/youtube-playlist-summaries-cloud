Reviewed head: 37213922f0bf75ec95869d2a3fb6010fa498f89b

Claude half, round 1, of `docs/superpowers/specs/2026-12-24-explain-plugin-wave-3-design.md`.

**Method.** I built a scratch world: an empty git repository with the files of the 14 components, a scratch `HOME`,
and `EXPLAINER_SERVE_ROOT` set to a second scratch folder. I walked it by hand and served it on a spare port.
"Measured" below means I ran it there. "Read" means I read the code. Nothing in the repository was changed except
this file.

## Findings

### CL-1 — BLOCKER — §2 item 2, §4 finding 3, §5 cut K — the first page of a project does not build

- **Claim:** "`gen-features-page.py` exits 0 … *Present state: red — exit 0, but the page lands in
  `$HOME/explainers`*". The goal says a person "runs one command, and gets the features page with a working Ask tray".
- **True instead:** in the world item 2 describes, the command exits **1** and writes no page. It exits 0 only when
  some other page with a tray is already under the page root.
- **Evidence (measured):** shipped files, `docs/backlog.md` from the shipped template, a three-node
  `docs/features.md`, no page yet: `FAILED — brief-compose did not write …/features.html: brief-compose: no page in
  …/root contains an Ask tray … For a project's first page, re-run with --source …/seed-page.html`, rc 1. After
  `gen-backlog-page.py` had run once, the same command gave rc 0. Finding 5 says "wave 2 built that page", so
  finding 3's world probably held a page that item 2's world does not.
- **Cause (read):** `gen-features-page.py` calls the composer once. `gen-backlog-page.py` retries with the seed page
  (wave-2 Q4-A).
- **Why cut K does not cover it:** the §3 table prices "the tray on a first page" under cut K. The text of cut K in
  §5 never mentions it. A plan written from §5 would leave it out.
- **Smallest correction:** add the seed-page retry to cut K as a stated behaviour, citing wave-2 Q4-A. Say whether
  the generator shares wave 2's retry or copies it. Correct the present state of item 2 and finding 3. State in item
  2 that no page exists under the page root when the command runs.

### CL-2 — BLOCKER — §2 item 10 — the byte-equality check cannot pass as written

- **Claim:** "the features page built here is byte-equal to the one built at the merge base once the build date is
  masked."
- **True instead:** the page holds more than a date that moves. It prints the commit it was built from and whether
  the tree has uncommitted changes. It prints merged pull-request titles and a count of them. It shows open backlog
  rows, specs and plans. The wave's own commits change these.
- **Evidence:** measured header: `generated 2026-12-24 06:59 · e87a846 · uncommitted changes`. Measured body: "0 PR
  subjects were read at that moment". Read: `page_chrome.provenance(…, ROOT)` in `main`, and the git, spec and
  backlog bands.
- **Conflict with item 5 and cut M:** if the check runs with a scratch page root, `/goals` and `/goal-tree` do not
  exist there. The new generator then omits links that the old one draws, and the pages differ by design. The spec
  does not say which root the check uses.
- **Smallest correction:** use wave-2 item 8's form. Run both generators over one fixed input (same commit, same
  documents, same git history), with `goals.html` and `goal-tree.html` present under the page root. Mask the whole
  provenance line and the "Built" time. Or compare named content sets, as wave 2 did. CL-7's text change must also
  be named as an expected difference.

### CL-3 — MAJOR — §5 cut L, §7 risk 1 — one missing file passes as "no goal tree"

- **Claim:** "an absent `docs/goal-threads.md` and an absent `docs/goal-tree-answers.json` **each** mean 'this
  project keeps no goal tree'" (emphasis mine).
- **True instead:** a project with one of the two files does keep a goal tree. Its other file is lost or misplaced.
  Under "each", the gate passes and skips the checks that would have read the lost file.
- **Cases that would pass and should refuse:** (a) `goal-tree-answers.json` present, `goal-threads.md` deleted or
  saved under the wrong name; (b) the reverse; (c) a new project that has installed wave 4 and lost either file.
  Today (a) and (b) both give rc 2 (measured).
- **The two stated guards are not enough.** The `done:` exception covers nothing here today: a search of
  `docs/features.md` finds no `done:` line. The CI line runs only in this repository's CI. It does not cover a local
  run before a push, or any other project.
- **Smallest correction:** both absent means no goal tree. Exactly one absent stays CANNOT RUN and names the missing
  file. Keep the `done:` exception and the CI line. Add the one-file cases to item 7.
- **A wrong working directory is not a hole:** the paths come from the script's own location (read).

### CL-4 — MAJOR — §5 cut L, §2 item 10 — cut L reverses an existing test, and the spec says no behaviour changes

- **Claims:** "Each cut keeps finding 2 true: this repository's behaviour does not change", and here "the counts
  only grow".
- **True instead:** the suite holds the case "G2: an unreadable answers file is CANNOT RUN". Its first input is an
  **absent** answers file, and it expects rc 2. Cut L as written makes that rc 0. The expectation must be rewritten.
  The count can stay the same while the meaning is reversed, so item 10 cannot see it.
- **Evidence (read):** `scripts/check-features.py`, the case with `_drive_answers(None)` expecting `(2, True)`.
  §8 Q2-A itself says the change applies "in this repository too".
- **Smallest correction:** name this case in cut L with its old and new expectation. Say in §5 that cut L is the one
  cut that changes behaviour here. Under CL-3's rule the case can stay as it is, since only one file is absent.

### CL-5 — MAJOR — §5 cut M, §2 item 5 — the backlog links are dead too when only one command has run

- **Claim:** "no link on it is dead"; finding 5: "The four `/backlog-table#…` links resolve: wave 2 built that page."
- **True instead:** item 2's world has a backlog file, not a backlog page. The goal's "one command" does not build
  that page. The four links then point at nothing. Cut M covers only "a cross-view link", which finding 5 uses for
  `/goals` and `/goal-tree`.
- **Evidence:** measured: ten page links, four to `/backlog-table`, six to the two other pages. The server answered
  404 for the two pages that had no file. The 404 for a missing `/backlog-table` is inferred from that same rule.
- **Smallest correction:** choose one. Either the goal says two commands, and item 2 builds the backlog page first.
  Or cut M covers every page link, including the row links. The first is cheaper. It also hides CL-1 in the
  instrument, so CL-1's first-page case must then be observed separately.

### CL-6 — MAJOR — §5 cut J — the cut has readers the spec does not list

- **Claim:** cut J is one default in one generator, 1.0 h.
- **True instead (read):**
  - `scripts/explainer-serve.py`: `SERVED_ROOT_PAGES` holds only `backlog-table`. Every other generated page is
    looked up in `~/explainers`. After cut J the server's record of where `features` is written is wrong when the
    variable is set, so a failed-rebuild marker goes beside the wrong file. This is a wave-1 **shipped** file.
  - `scripts/regen-pages.py`, the case at `:1141`: it requires the literal home path for every generator except
    `gen-backlog-page`. Cut J turns it red. The model there is a generator that answers `--print-out`.
- Item 10 runs only the three suites, so it would pass with both of these broken.
- **Smallest correction:** list both files in cut J, add `--print-out`, add the two suites to item 10, and re-price.
  Wave 2's Task 11 is the model.

### CL-7 — MAJOR — §2 goal and item 9 — the page tells a new project things that are not true there

- **Claim:** "Nothing on the page describes this repository."
- **True instead (measured page text):** "Five of this page's six sources are files, and **the regen hook rebuilds
  it when one changes**." The hook is out of scope until wave 6. A reader is told the page keeps itself current. It
  does not.
- The footer also explains this project's own test: "the self-test asserts the lower-case marker on a card … measured,
  it did." That puzzles a stranger.
- The Refresh route answers "no page runner is registered — nothing is rebuildable in this install" (measured, 400).
  Wave 1 designed that state, so I do not count it as a defect. It does make the false sentence worse.
- Item 9 checks names, titles and slugs that come from data. It passes with all of this text present.
- **Smallest correction:** a sixth cut, or a line in cut K: the build note names the command to run and claims no
  hook unless one is installed; the self-test sentence goes. Item 9 also checks for the hook claim. §3 puts
  "Changing what the features page shows" out of scope, so that line needs an exception.

### CL-8 — MAJOR — §8 Q5 — two "DECIDED" entries go further than the record

- **Claim:** "suites build their own fixtures … (wave-1 Q7-A…)" and "the subset is cumulative (wave-2 Q5)" are
  DECIDED for wave 3.
- **The record:** wave-2 spec §8 Q5 is the question "Do wave-1's Q3-A, Q4-A, Q7-A and Q8-A carry **to wave 2**?". The
  owner's answer is "A — both carry, cumulative subset". That spec says Q3-A and Q7-A "were answered for named wave-1
  files", and it removed DECIDED marks that "went beyond their citations".
- Q4-A and Q8-A are different: wave 2 records both as "not scoped to wave 1". Those two hold.
- **Smallest correction:** mark the two entries "recommended, by the same reasoning as wave 2" and let the owner
  confirm them in one line. The mark is wrong, not the choice.

### CL-9 — MAJOR — Status, §4 "Already met", §2 items 1 and 4 — the spec leans on unmerged work and does not say so

- **Claim:** "**Already met by wave 2's work** … the instrument takes `--wave N`; the tray driver exists".
- **True instead:** the measured commit `f828b3cd5` is not an ancestor of the local `origin/master`. The branch is
  150 commits ahead of it. `scripts/explain-tray-drive.mjs` is not on `origin/master` at all. It belongs to wave 2's
  Task 15, on branch `explain-w2-t15` (PR #795, listed open at 07:00 today).
- **Smallest correction:** say in the status and in §6 that the figures and the "already met" list rest on wave 2's
  Task 15, unmerged. Add a condition: re-run §9 on master after Task 16, before the plan is written.

### CL-10 — MAJOR — §2 items 1 to 10 — each item can be passed by a wrong implementation

| Item | Wrong implementation that passes | Fix |
|---|---|---|
| 1 | the three components are listed, but the features template belongs to no component, so an install lacks it | stage item 2's world from the declared subset only, and say so |
| 2 | the build works only because a page was staged first | CL-1 |
| 3 | the message names a real file, but its copy command is wrong | run the printed command, then build |
| 4 | the line in the question file is an old one | require a fresh marker, as wave-2 item 3 does |
| 5 | the generator never draws a cross-view link | in the same world, add the two pages, rebuild, and require the links |
| 6 | the checker prints the count and skips every check | item 7 covers only two breakages; add a malformed tree and an unclaimed area |
| 7 | one absent file is a pass | CL-3 |
| 8 | the suite runs nothing and names every case NOT RUN, exit 4 | set a floor: only listed real-repository cases may be NOT RUN |
| 9 | hard-coded text about this project's hooks and tests | CL-7 |
| 10 | a test's expectation is reversed; two other suites are red | CL-4, CL-6 |

Items 5 and 8 matter most: each can be met by removing the thing it is about.

### CL-11 — MINOR — Status against §6 — two versions of wave 2's rule

- **Claim (Status):** the plan may not be written "until wave 2's **acceptance record** exists (wave-2 spec §7…)".
- **True instead:** wave-2 §7 fails if "the wave-3 plan is written while either wave-2 **row** is absent". Those are
  the calibration rows. §6 states it correctly. Wave 2's Task 16 produces both, so the practical effect is small.
- **Smallest correction:** use §6's wording in the status line.

### CL-12 — MINOR — §3, §8 Q2 — a smaller wave meets the stated goal, and the spec does not say so

- The goal speaks only of the page. Set, J, K, M and Run come to 7.5 h. Cut L (1.5 h) and cut N (3.5 h) serve the
  checker and the suites. Under Q2-C cut L goes, with items 6 and 7.
- Q2-C's cost is given as "0 h". It also saves cut L's 1.5 h, and that is not shown.
- I still think Q2-A, with CL-3's rule, is sound: a project that keeps a feature tree wants the check. The owner
  should see the trade.
- **Smallest correction:** add "a person can check the tree" to the goal, or show the smaller option and its hours.
- The hours add up to 12.5. J and K are under-priced if CL-1, CL-6 and CL-7 are accepted.

### CL-13 — MINOR — §5 cut M, §7 risk 3 — links depend on build order

- A project that builds `features` and then `goals` keeps a features page with no links until it is rebuilt. No
  source document of the features page has changed, so nothing would mark it stale. The printed line helps only the
  person at the terminal.
- **Smallest correction:** state this in risk 3, with the remedy: build the features page again.

### CL-14 — MINOR — terms — words with two meanings; a search of `CONTEXT.md` found no entry for them

- **absent:** the checker already prints "N absent" for nodes declared not built. Cut L adds "absent" files to the
  same summary line. Use "no goal tree kept" there.
- **page root "per project":** true only when `EXPLAINER_SERVE_ROOT` is set. Unset, every project shares
  `~/explainers`, and the pages overwrite each other. The spec never tells the user to set it. The goal should
  name that step.
- **set / subset:** "the wave-3 set" and "subset" are the same thing; a "shipping set" is also a package's file list
  in `shipping-sets.json`. Use "subset" throughout.
- **view / cross-view:** used in cut M and never defined. It decides whether CL-5's links are covered.
- **library only:** "It also ships the two checkers" sits beside "`check-anchors` ships as a library only". The file
  still runs as a command and fails there. Wave-2 Q7-A stated what was claimed (it loads, its suite passes). Copy
  that sentence.
- **component, world:** used as the earlier specs use them.

### CL-15 — MINOR — §2 item 4 — "loaded in a browser"

- The wave-2 driver loads the page in jsdom. Wave-2 item 3 says it does not claim "that a real browser renders the
  tray (jsdom is not one)".
- **Smallest correction:** say jsdom, and keep wave 2's stated bound.

## Held

- With neither goal-tree file, or with only one of them, the checker exits 2. With both present it exits 0 (measured).
- The page is written to `$HOME/explainers` whatever `EXPLAINER_SERVE_ROOT` says (measured).
- Six links to `/goals` and `/goal-tree`, four to `/backlog-table`, on a three-node page (measured).
- The missing-tree refusal is exit 2 and names no template (measured).
- The tray markup is present once a page can be built (measured, one `id="qbox"`). Later builds work.
- All three suites fail in a new project that has its own files; `check-anchors` passes 37 of 38 (measured).
- I saw no node name, row title or pull-request link of this repository on the page I built. This was a read of one
  page, not item 9's test.
- Q1-A and Q3-A are sound. Q4-A is sound with CL-5 and CL-13. The options are real choices.
- `gen-goals-page.py` still refuses a missing threads file (read), so it stays stricter than cut L. That is
  acceptable, since the goals page is wave 4.
- The owner's "next project first" answers of 2026-12-18 and 2026-12-19 are cited correctly.

## Not checked

- The closure figures, the suite counts in this repository and the inventory hours. The other half has them.
- The tray round trip on a features page. I saw only the markup.
- Item 9's two-tree test.
- The absent-file behaviour of `goal-tree.py`, `session-state.py` and `batch-ci.py`. I found where they name the files
  and did not run or trace them.
- Cuts J to N as built. My attempt to simulate cut J did not apply, so CL-6 rests on reading.
- The live state of PR #795; I made no network call.

VERDICT: NOT CONVERGED
