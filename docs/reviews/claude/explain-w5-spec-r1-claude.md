Reviewed head: 731a46bef3a09b36def7288c31e2da0f1261be90

Claude half, round 1, of `docs/superpowers/specs/2027-01-01-explain-plugin-wave-5-design.md` and row 1147 of
`docs/backlog.md`. "RUN" below is a command run on 2027-01-01 in a scratch project that holds the 30 files of
`explain-wave-4`, with a scratch HOME and a stand-in `gh`; "READ" is a line read in this worktree and not run.

## Findings

### CL1-1 — MAJOR — G1 can never pass: its command tests equality, not "nothing outside"
- **Place:** §6 G1.
- **Claim:** the closure command on the new subset exits 0 when nothing is outside it.
- **True instead:** RUN on a copy of `components.json` with `explain-wave-5` = wave 4's 24 components and
  `gen-goals-page`: exit **1**, no `outside:` line, 13 `missing:` lines (`agent-watchdog` … `suite-stop`).
  READ `scripts/check-shipping-sets.py:1201`: `return 1 if outside or missing else 0`. The subset holds more than one
  entry's closure by design, so a right build fails G1.
- **Fix:** use wave 4's form (`--closure docs/marketplace/shipping-sets.json docs/marketplace/components.json --subset
  explain-wave-5`, "0 gaps"), or say that only an `outside:` line fails it.

### CL1-2 — MAJOR — moving the page leaves the server's record of where it lives behind, and the spec does not name it
- **Place:** §2 cut D, §5, G2, G8, §8.
- **Claim:** the change of output folder touches the generator (and brief-compose) only.
- **True instead:** READ `scripts/explainer-serve.py:534-553`: `SERVED_ROOT_PAGES = {"backlog-table", "features",
  "goal-tree"}`, under a comment that says the goals generator writes a hard-coded place. RUN in the world with the page
  root set: `generated_page("features")` and `("goal-tree")` give `<world>/docs/explainers/…`; `generated_page("goals")`
  gives `<home>/explainers/goals.html`. Two effects of a build that does only what the spec says:
  (1) the cases in the suites of `explainer-serve.py` ("the goals page still answers GENERATED_DIR") and `regen-pages.py`
  (each generator held to `generated_page`) pin the old place; (2) the marker for a failed rebuild goes beside the home
  file, while the served page's `/_stale` reads the page root (RUN: a marker in the page root answers `failed`), so a
  failed rebuild of the goals page is silent. Not built, so the red suites are READ.
  Effect (1) is why this is not a Blocker: the suites would stop it.
- **Fix:** name both files in cut D and in the scope; add to G8 "a failed rebuild of the goals page is shown on the page".

### CL1-3 — MAJOR — G5's "today all of this already holds" is false for a natural build order
- **Place:** §6 G5, §3 [T12].
- **True instead:** RUN. Backlog, features and goal tree pages built first, goals page last: `href="/goals` occurs 0 times
  in `features.html` and 0 times in `goal-tree.html`; both said no goals page exists. After those two are built again:
  4 links each. G2's second world builds the other three first, so it meets exactly this. No cut or item says it.
- **Fix:** state the order, or the second build, in G5 and in the conventions page.

### CL1-4 — MAJOR — a ninth cut: the goals page links to pages that do not exist
- **Place:** §2's list of eight, G2, G5.
- **True instead:** RUN in a project with no commit, remote or `gh`: the goals page builds (exit 0); `goal-tree.py` exits 2
  and writes nothing; `goals.html` still holds 4 `href="/goal-tree…` links and no line that says one is missing.
  Served on a free port: `/goals` 200, `/goal-tree` **404**. The features page drops such links and says so. READ
  `scripts/gen-goals-page.py:874` (`xview_html`): no look at whether the page exists. G2's first-page world has the same
  for `/features`. G5 names no world, so a world with all four pages meets it.
- **Fix:** add the cut (the features page's rule), and observe G5 in the first-page world.

### CL1-5 — MAJOR — §1's table denies what two of the pages show, and forgets a thing
- **Place:** §1, the row on open backlog rows; the sentence on what only the goals page shows.
- **True instead:** RUN with `depends` naming a goal as root: the goals card shows "Backlog hanging off it / backlog #2 ·
  survives" (table: no). The goal tree card shows "⬜ queued · backlog #1" and "1 open backlog row not shown here … 2 open
  on /features" (table: no). The table also leaves out the card's "Explained by" links to topic pages, which neither
  other generator makes (READ: no use of the subject-page reader in `gen-features-page.py` or `goal-tree.py`).
  The table is what Question 1 rests on. The errors go both ways; they do not by themselves reverse the recommendation.
- **Fix:** "in part" in both cells with what is shown; add a row for the topic pages.

### CL1-6 — MAJOR — pull requests merged with GitHub's default button are invisible, and the card says there are none
- **Place:** §1 (pull requests that touched each document), §2, G3, G6.
- **True instead:** RUN with a real `--no-ff` merge, subject "Merge pull request #7 from x/topic": the card says
  "2027-01-06-search **no pull requests**". The reader takes only a subject that ends in `(#N)`, and `git log` of a path
  leaves merges out. This repository squashes, so it never sees this; a new project on the default does, every time.
  One of the things §1 offers the owner is then a false "no".
- **Fix:** read merge subjects too, or have the card and the conventions page say that only squash subjects count. Add an
  input row to G6.

### CL1-7 — MAJOR — G4 passes a build that keeps a string it names, and fails one that is right
- **Place:** §6 G4, §3 [T9].
- **True instead:** G4 forbids a count of files and a path the project lacks. "(ADR-0016)", one of T9's three strings, is
  neither: a build that leaves it meets G4. RUN, the other way: in a project with templates only, the page's ordinary
  standfirst names `docs/adr/` and `docs/superpowers/specs`, which that project lacks, so a right build fails, while G6's
  row R8 wants that world as today.
- **Fix:** forbid by name the count 716 and any ADR number the project does not hold; except the standard folder names.

### CL1-8 — MAJOR — Question 2's recommendation rests on a decision that was not taken
- **Place:** §7 Question 2, §5.
- **Claim:** both checks wait for the approved wave 3 checkers spec, which "already moves such project values into the data
  file".
- **True instead:** READ that spec. It is "APPROVED by the owner 2026-12-25, with every recommended answer"; its Question 1
  recommended A, where a new project's `check-anchors.py` stays "As today. Not claimed to work" (line 272). Moving the
  floor, the date and the folders is option B, not taken: "Transitional: revisit when a second project wants to audit its
  own document headers" (line 278). It nowhere mentions `check-goal-status.py` or its two built-in names. So with "out",
  **neither** check has an owner, and the owner is told that both do.
- **Fix:** say so in both places; file a backlog row that owns both, and name it in the option.

### CL1-9 — MINOR — the hours put to the owner leave out recorded gaps
- **Place:** §6, §7 Question 1.
- The owner reads 11 to 14 hours; only §8 says that 11 is "a floor more than a mean". READ
  `docs/marketplace/wave-4-acceptance.md`, "The hours": Task 14, the eight joint review rounds of PR #834 with their
  folds, and the coordinating session are not in the 32.5.
- **Fix:** in option A: "11 to 14 recorded hours; the coordinator's and joint reviews' time comes on top".

### CL1-10 — MINOR — inputs a new project meets that G6 has no row for
- **Place:** §6 G6. RUN, each exit 0 unless said:
  an `Anchor:` line without backticks or without the ADR part is only counted under "declare no anchor and are not shown";
  `**Status:** Draft` shows "no status declared"; a project with no commit shows "derived from git at unknown";
  `EXPLAINER_SERVE_ROOT` that names an absent folder gives exit 1, "names no directory".
- **Fix:** a row for the near-miss header (the likeliest first mistake), and one for no commit.

### CL1-11 — MINOR — the card can list a pull request that never touched the document
- **Place:** §1, G3. RUN: a plan created in PR #9 only is listed under PR #12 too, because `git log --follow` takes a
  similar short file for its ancestor. G3 fails on "a value that its world's documents do not hold", so short look-alike
  examples trip it.
- **Fix:** make the worked examples differ in text, or state the limit.

### CL1-12 — MINOR — the first-page failure has two forms and the spec names one
- **Place:** cut E, [T14], G2. RUN: folder absent: "no explainer directory at …", exit 1. Folder present and empty: "no page
  in … contains an Ask tray", exit 1.
- **Fix:** G2 observes both.

### CL1-13 — MINOR — state words that are not the page's
- **Place:** §1. "current, finished, obsolete" and "done, current or blocked". The grammar reads shipped, current, needs
  you, parked, obsolete; milestones are done, next, deferred, and only the spine gives them.
- **Fix:** use the page's words.

### CL1-14 — MINOR — three done items are looser than they read
- **Place:** G7: it fails only on exit 1, so a suite that exits 2, or marks most cases NOT RUN with 4, meets it. G3: does
  not observe "touched code", the amendment count or a plan's status, all of which §1 offers. Cut G: the conventions page
  has no file name.
- **Fix:** G7 names the cases that may be NOT RUN and allows exit 0 or 4 only; G3 adds the three; cut G names the file.

## Held

- **A.** Rows other than CL1-5's: ADR status and date, milestones, spec and plan pairs, spine and "docs only" are on the
  goals page alone; the features page shows gaps, the ADR title and document names, no document status.
- **B.** Cuts A to H are real where run: outside names [T1]; exit 2 without the data file, naming `gen-backlog-page.py`
  [T3]; the backlog page builds without it [T4]; `{"roots": {}, "depends": {}}` is accepted by the goals page and refused
  by the backlog page (`key 'version': missing`) [T5]; with the page root set the goals page still goes to the home folder
  [T6]; [T8], [T9], [T14], [T15]. A branch named `main`, two goals with documents, no remote, no `gh`, no commit: each
  builds, exit 0. With all four pages in the page root, each answers 200 when served. The ninth is CL1-4.
- **C.** G2, G6 and G8 can fail. G1, G4, G5, G7: see CL1-1, -7, -3, -14.
- **D.** R4 (exit 2, parse error named), R5 (exit 1, document named), R7 (the card is silent on an absent ADR, and
  `check-features.py` refuses it), R8 and R9 as the spec says. No after column seen to be worse for this repository.
- **E.** The hook's four outside names are as stated [T1]. G1 to G8 need no left-out row, except the server's record (CL1-2).
- **F.** 32.5, 28.3, 2.17 and 1.69 are in the record; 32.5 / 3.5 = 9.3; 1.5 × 9.3 = 14; 4 × 163 minutes = 10.9 hours.
- **G.** Question 1 is the owner's: the order of the waves was left open for re-pricing. Question 2 is too, once CL1-8 is
  repaired. No other decision found taken in silence, except by omission in CL1-2.
- **H.** Run again with the stated result: T1, T3, T4, T5, T6, T8, T9, T13, T14, T15, T17 (116 of 118 there, 118 of 118 here),
  T18, T19. T10, T11 in kind, with my own documents. T12 holds only when the goals page is built first (CL1-3).
- **Failure paths in `scripts/`.** The diff changes no line there (two files under `docs/`): nothing to answer.

## Not checked

- **B, D.** G6 rows R1, R2, R3 and R6 as runs of their own. Git older than 2.47, Linux, a real `gh`, a GitHub `origin`.
- **C, E.** CL1-2 as an actual build; `--fragment-only`; the runner (wave 6), which is absent from the world: the served
  page's rebuild answered 400, "no page runner is registered".
- **F.** §6's table of wave 4's mistakes against the two architecture reviews.
- **H.** T2, T7, T16 as a whole, T20. A reader who has not read the wave 4 spec: judged by nobody but me, and I had read it.

VERDICT: NOT CONVERGED
