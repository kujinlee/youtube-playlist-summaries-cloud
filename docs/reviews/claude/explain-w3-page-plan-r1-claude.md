Reviewed head: 6e1693c8c107d7ebb75a50624a6d5b64c71da234

# Explain wave 3, features page: plan review, round 1, Claude half

Subject: `docs/superpowers/plans/2026-12-25-explain-plugin-wave-3-page.md` at `6e1693c8c`, against
`docs/superpowers/specs/2026-12-24-explain-plugin-wave-3-design.md`.

Method: the plan, the spec and the code they name were read. I ran greps, `git log`, `git status` and
`check-plan-task-order.py`. I built no prototype and ran no suite, mutation or `--wave N --run`. Where a finding
says "read", I traced the code and did not execute it.

No BLOCKER. Nine MAJOR, eight MINOR.

## Findings

### CL-1 — MAJOR (C, D) — Task 2 is told to require targets that Task 3 makes pass

- **Plan:** targets table, the P2 row, "red until Task 2"; Task 2 Step 3, "add the four P2 ids to W3-2".
- **True instead:** three of the four need a build that succeeds in a fresh world, which arrives with Task 3.
  - The features generator's first build exits 1 (spec F9). It has no seed retry until Task 3.
  - `w3-page-under-project-root` needs that page to exist.
  - `w3-root-settings` compares exit codes with `gen-backlog-page.py`, which already retries and exits 0.
  - `w3-out-flags` also goes through the composer for `--out`.
  - Only `w3-print-out` can be met by Task 2 alone.
- **Effect:** a required target that is NOT MET gives rc 1. Task 2's CI is red and the builder is stopped. The suite
  cases J1 and J2 have the same trouble unless their world already holds a page with a tray, which the plan does not say.
- **Fix:** require only `w3-print-out` in Task 2. Mark the other three "red until Task 3" and add them there. Say that
  J1 and J2 plant a page with a tray in the root.

### CL-2 — MAJOR (C, D) — Tasks 2, 3 and 4 must edit `check-explain-waves.py`, and the plan says they do not

- **Plan:** "Task 5's code touches only `scripts/check-explain-waves.py` and its manifest, which Tasks 2–4 do not
  edit"; the file map ("1, 5"); the Files lists of Tasks 2–4; Post-Plan Gate item 6.
- **True instead:** Task 1 Step 1 asks for a `pin_red` case on W3-2. `pin_red(workflow, cmd)` compares the whole command
  string with the `run:` values of `ci.yml`. Wave 2's pin `W5` holds the whole id list for that reason. Each time a
  task grows W3-2's list in `ci.yml`, the instrument's copy must grow in the same PR, or its self-test is red.
- The spec says so at lines 41–42: the cut adds the case to the CI step "and to the instrument where it repeats that list".
- **Effect:** the first builder after Task 1 gets a red suite in a file the task does not list. Task 5 and Tasks 2–4 are
  not disjoint.
- **Also:** Task 5 Step 3 says W3-2's list "is now every `w3-` id". Built beside Tasks 2–4, that is false until Task 4 has merged.
- **Fix:** add the instrument to the Files of Tasks 2–4 and to the file map. Withdraw the parallel claim, or name the
  one tuple both sides edit as a shared file. Correct gate item 6.

### CL-3 — MAJOR (A, D) — P5 (a)'s plain words `goals` and `goal-tree` are lost, and no step or case says so

- **Plan:** Task 4 Step 2 changes `page_markup.py`, `fragment_parts` and the `use_pages` call. M3 expects "the row text
  still shown".
- **Spec P5 (a):** "Each node heading shows the words `goals` and `goal-tree`, and each backlog row its text, all as plain text."
- **True instead (read):** `gen-features-page.xview_html` joins its links with `for v, h in links if h`. When
  `key_link` answers `None`, the word is dropped along with the link.
- **Effect:** a builder who follows Task 4 passes M1–M7 and does not meet P5 (a).
- **Fix:** name the `xview_html` edit in Step 2 (a missing href gives the escaped word). Add the two words to M3 and to
  what `w3-links-present-only` reads.

### CL-4 — MAJOR (A) — P7 (d) has no target

- **Plan:** the targets table covers "P7 (a)–(c)" only. The self-review says "P7 → Task 1's three targets and every
  task's mutation step".
- **Spec P7 (d)** asks for four things of the tree:
  - each script's mutation list holds at least one more entry than at the base commit, per cut that edits it;
  - each such entry names a case that cut added;
  - the instrument's own list holds one entry for each of P1 to P8;
  - the pin file agrees with every list.
- Spec line 79 exempts only the *last* sentence of (d), the pull request's sweep. P1 (e) wants every case of P1 to P8
  named in the CI step.
- **Effect:** a cut that ships with no new mutation, or one bound to an old case, turns nothing red.
- **Fix:** add a target such as `w3-mutations-grew`, red until Task 4, reading the manifests at `WAVE3_BASE` and in the
  tree. Say how it maps an entry to its cut.

### CL-5 — MAJOR (A) — P6 (g), the held words, has no check and no owner

- **Plan:** `w3-own-words` covers "P6 (a)–(f)". Task 5 will "print the held words of P6 (g) for a person to read".
- **Spec P6 (g):** the page's own words are "exactly those the instrument holds", after listed subtractions. That is an
  equality a machine checks. The person's reading comes on top of it.
- **Effect:** no task creates the held list, implements the subtraction or compares the two. Task 5 has nothing to print,
  and a new sentence about this repository could reach a stranger's page with everything green.
- **Fix:** give (g) a target and a task. It can go green only after Tasks 3 and 4 have both changed the page's words, so
  the held list is written or updated in Task 4.

### CL-6 — MAJOR (D) — P6's edits to the page appear in no implementation step

- **Plan:** Task 3 Step 2 lists the template, `seed_retry_args`, and "the generator's build order". K11 only says "as P6
  words them". "Not run" admits the P6 edits were never tried.
- **What a builder must find alone,** all in `gen-features-page.render`:
  - The `built` paragraph must depend on whether the refresh hook is installed. P6 (c) defines that as: the project's
    `.claude/settings.json` names the hook script, and the script exists.
  - The self-test sentence is visible prose in the second `legend` paragraph.
  - The last `legend` line says "Enforced by `scripts/check-features.py`" and changes in this repository too.
  - P7 (c) requires this repository's `built` text to stay equal apart from the time and the count.
- K11 says "in two worlds" and does not say that one has the hook installed and the other does not.
- **Fix:** add an implementation step naming the three edits and the function that decides "installed". Make K11 two
  rows, plus one for a settings file that names a hook script that is absent.

### CL-7 — MAJOR (D) — `seed_retry_args` as specified cannot keep `gen-backlog-page.py` as it is

- **Plan:** `seed_retry_args(rc, output, repo) -> list[str] | None`; "Both generators call it; neither keeps a copy of
  the rule"; gate item 5, "leaves every `gen-backlog-page.py` case's result as it is today".
- **True instead (read, `gen-backlog-page.py` `main` and `_seed_names`):**
  - There are three failure notes today: the composer would not load (with its reason), the seed was tried and failed
    too, and the seed page is not in the tree. A bare `None` cannot tell the last from "remedy not named".
  - The function lives in the composer, so a caller must first load the composer. `_seed_names` guards that load, because
    a composer that raises on import must not take the page with it. The plan never says who keeps the guard, nor that
    the features generator needs one for P8.
  - Existing cases replace `globals()["_seed_names"]`, and an entry in `scripts/mutations/gen-backlog-page.json` anchors
    to it. Moving the rule breaks both.
- **Fix:** return a value that carries the reason, or keep the notes in the caller and say how it tells the cases apart.
  Name the guarded loader both generators use. List the cases and the mutation entry that must move.

### CL-8 — MAJOR (D) — K6 and K7 omit the input that makes them fail

- **Plan:** K6 "page without tray, composer fails"; K7 "page with tray, nothing to lift". Only K5 says "seed removed".
- **Spec P8 (a)–(c):** "the seed page and every other page that has a tray are removed".
- **True instead (read):** with the seed page present, step 3 of the build order retries with `--source <seed>` and
  succeeds. K7 then gives a good page and exit 0, not `FAILED` and exit 1.
- K8–K10 also omit what P8 (d) requires: the seed page and a backlog page with its tray in place, and a stand-in that
  loads as the real composer does and leaves a marker when run. Without the marker, a build that never reached the
  stand-in would pass.
- **Fix:** copy P8's preconditions into the Input column of K6–K10.

### CL-9 — MAJOR (E, D) — M6 and `w3-home-page-unchanged` depend on whose home folder runs them

- **Plan:** M6 is "this repository, root unset: the page's set of hrefs equals the set before the task". Links are drawn
  only to "the generated pages present in the page root".
- **True instead:** with the root unset, the page root is `~/explainers`. On a CI runner, or under a scratch `HOME`, the
  other three pages are absent. The build after Task 4 drops their links and the sets differ. P7 (c) avoids this by
  requiring "the three other pages present"; the plan repeats that nowhere.
- **Effect:** M6 fails in CI, or passes only on a machine that has the pages. `w3-home-page-unchanged` is required from
  Task 1 and would first go red in Task 4, far from its cause.
- **Fix:** in M6 and in that target's row, state a scratch `HOME` with stand-ins for the three pages in `explainers/`.

### CL-10 — MINOR (D) — The private file has no stated place

- **Plan:** Task 3, build steps 2 and 6: "compose into a private file", then `os.replace`.
- In the system's temporary folder, `os.replace` fails when that is another filesystem.
- In the page root as `*.html`, a crash leaves a file that `brief-compose.find_source` (`root.glob("*.html")`, newest
  first) can take as its tray source.
- The fragment and the page are also two replaces. The plan does not say which goes first or what a failure between them leaves.
- **Fix:** name a private folder inside the page root, removed in a `finally`, and state the order.

### CL-11 — MINOR (D) — `scripts/check-fixture-variation.py` is never named

- It pins, per file, the list of `function.parameter` it examines, including `page_markup.py`, `gen-features-page.py`,
  `brief-compose.py` and `check-explain-waves.py`.
- New functions such as `use_pages`, `page_absent`, `seed_retry_args` and Task 1's rules are likely to change those lists.
- **Fix:** add the file to the per-task footer and to the append-only list.

### CL-12 — MINOR (D) — Task 1 breaks an existing case the plan does not mention

- The case "wave 2 Task 5: WAVES holds wave 1 …" in `check-explain-waves.py` expects `sorted(WAVES)` to be `[1, 2]` and
  the text "the waves are 1, 2". Adding `WAVES[3]` turns it red.
- **Fix:** name it in Task 1 Step 1, as Task 2 does for its `regen-pages.py` case.

### CL-13 — MINOR (D) — `WAVES[3].accept` cannot be "not set"

- **Plan:** Task 5 Step 1, "see them fail (`WAVES[3].accept` is not set)".
- `Wave.accept` is a dataclass field with no default, so Task 1 must pass something to build `WAVES[3]`.
- **Effect:** the plan does not say what `--wave 3 --acceptance` answers between Tasks 1 and 5.
- **Fix:** Task 1 registers a function that reports CANNOT RUN, with a case. Task 5 replaces it.

### CL-14 — MINOR (C, G) — W3-2 has no time limit and no time estimate

- The wave 1 and wave 2 steps carry `timeout-minutes` of 6 and 8, inside a job capped at 30 minutes.
- W3-2 runs six suites in the tree and needs their case counts at the base commit. `gen-backlog-page.py` alone takes
  about 85 s by the plan's own figure, and each child has a 240 s bound. The builds and server starts come on top.
- **Fix:** give the step a cap in Task 1, record its measured time, and say how the base counts are obtained.

### CL-15 — MINOR (B) — The plan cites "P7 (e)", which does not exist

- It appears in "Mutation floor and growth" and in Task 1 Step 3. The spec's P7 ends at (d), which holds that text.
- **Fix:** write P7 (d) in both places.

### CL-16 — MINOR (F) — A missing `docs/backlog.md` gets a refusal with nothing to copy

- The features generator refuses on a missing `docs/features.md` or `docs/backlog.md`. The plan rewrites only the first.
- A stranger who copies the features template and has no backlog meets the bare second message, although
  `scripts/backlog-template.md` ships in the same subset.
- `w3-no-tree-refusal` runs the one copy command "and then builds", so its world must already hold a backlog. The plan
  does not say so.
- **Fix:** state that precondition in the target and in Task 5's sequence. Either name the backlog's copy command in the
  second refusal or record that it is left.

### CL-17 — MINOR (E) — A comment beside `SERVED_ROOT_PAGES` becomes false

- The comment above the constant in `explainer-serve.py` names the features page among those that write to the home
  folder. Task 2 makes that untrue.
- **Fix:** add the comment to Task 2 Step 2.

## Held

- **A.** P1 (a)–(d), P3, P4 and P8 each have a target and suite cases. Q3 A″ is built as answered (K5–K10), and so is Q4
  A. Work owned by the checkers spec was not counted as missing.
- **B.** `key_link` has exactly the five callers outside `page_markup.py` that the plan names. `--replaces` is not needed
  (`compose_kind`, rule 2). The `regen-pages.py` case Task 2 changes exists as described. `fragment_parts` does turn
  `None` into the text `None` (read).
- **C.** `check-plan-task-order.py` on the plan: rc 0, "no forward references". Red targets that are not required do not
  turn CI red. The job of the wave steps checks out full history, so `WAVE3_BASE` will be reachable. Tasks 2, 3 and 4
  are correctly serial.
- **D.** A new subset needs no registration beyond the files Task 1 lists.
- **E.** Composing into a private file loses no page answers: the composer carries nothing over from the page it
  replaces. `make_own_root` in `regen-pages.py` follows `SERVED_ROOT_PAGES`. The refresh hook goes through
  `regen-pages.py --page features` and holds no path of its own. The four other callers of `key_link` are unchanged while
  `PAGES` is `None`.
- **F.** The refusal names a file the subset ships, once Task 3 adds the template to the map.
- **G.** The arithmetic is right: 3963.4 / 1875 = 2.11, 14.5 h → 30.6 h, 9.0 h → 19.0 h, 23.5 h → 49.6 h,
  16 × 72 = 1,152. The pooled inputs and the 2.13 match `docs/marketplace/spend-log.md`.

## Not checked

- **A, D.** No prototype was built. CL-1, CL-3, CL-7, CL-8 and CL-9 come from reading the code, not from a failing run.
- **B.** The plan's quoted outputs (336/336, 80/80, 351/351, 169/170, `0 gaps`) were not re-run, nor was the closure of
  the new subset.
- **C.** I did not measure how long W3-2 would take.
- **D.** I did not confirm that `check-fixture-variation.py` would refuse each new function, or whether
  `check-selftest-counts.py` needs a change.
- **E.** I did not drive a live server's Refresh for the features page, the tray round trip, or `check-page-types.py --built`.
- **F.** The template with `check-features.py` (K12) was not run.
- **G.** I did not confirm the flat 72 s per mutation. `scripts/sweep-costs.json` prices each script separately, from
  0.256 (`page_markup.py`) to 83.0 (`explainer-serve.py`), so the 1,152 s may be wrong for these scripts. I did not
  compute what `check-sweep-growth.py` would charge.

VERDICT: NOT CONVERGED
