Reviewed head: e37334660d2736ebdddcd17d2264df2ed1119d6b

Subject: `git diff aabce22ca..e37334660`, Task 5 of `docs/superpowers/plans/2026-12-29-explain-plugin-wave-4.md`
(backlog #1115, cut 2). Every trial used scratch copies of the tree, a scratch home folder and a scratch page root.

## Findings

### CL-1 (MINOR): the time-limit case passes when the two runs share no limit
- **Place:** `scripts/goal-tree.py`, `_cases_1115_c2`, the case "explain wave 4 cut 2: the second run has what is left of the one time limit".
- **Claim:** the case holds that the second run gets only what the first left of `COMPOSE_TIMEOUT`.
- **True instead:** it asserts `0 < second timeout < COMPOSE_TIMEOUT`. In a scratch copy I set
  `ends = time.monotonic() + COMPOSE_TIMEOUT` again just after the first run, so each run has a limit of its own and
  the two may take twice `COMPOSE_TIMEOUT`. Output: `limit restarted after run 1: 8 cases, red []`. A fixed
  `timeout=COMPOSE_TIMEOUT - 0.001` also passes all 8. The plain `timeout=COMPOSE_TIMEOUT` goes red. The shipped
  code is right; nothing holds it there, and there is no mutation for it.
- **Smallest fix:** the fake first run already sleeps 0.01 s, so assert `times[-1][1] <= COMPOSE_TIMEOUT - 0.01`.

### CL-2 (MINOR): with no seed page, the warning advises an option this command refuses
- **Place:** `write_page`, the reason built from the first run's refusal and the note of `seed_retry`.
- **Claim (C):** the reason says what to do.
- **True instead:** the page and the report say "For a project's first page, re-run with
  `--source .agents/skills/explain-topic/seed-page.html`", then that this very file is not in this tree. The
  reader's command has no such option: `goal-tree.py --source x` ends with
  `error: unrecognized arguments: --source x`. The advice is older than this change and comes from
  `brief-compose.py`; but this change now runs the retry itself, so the advice is left only where it cannot work.
- **Smallest fix:** let the note say what to do (put the seed page back by installing the package again, or build
  another page with a question box first), in `brief-compose.seed_retry`, the one place the generators share.

### CL-3 (MINOR): the docstring of `write_page` gives a reason that is no longer true
- **Place:** `write_page`, "A missing tray is NOT fatal — a fresh clone has no explainer to lift one from".
- **True instead:** after this change a fresh clone with no other page takes the tray from the seed page (in the
  trial: one question box, one tray, no warning).
- **Smallest fix:** "a tree may hold neither a page nor a seed page to lift one from".

### CL-4 (MINOR): when the composer's guard is broken, the case that names it is never reported
- **Place:** `_cases_1115_c2`, the case "a composer that will not load leaves the page without its box, and it is said".
- **Evidence:** with the `except (Exception, SystemExit)` of `_seed_retry` narrowed to `except Exception`, the
  `SystemExit` leaves the case function: `raised SystemExit`, `5 recorded; red []`. In a whole suite such a raise
  shows as `[FAIL] suite body ended early: SystemExit`. The suite is red, but not by this case's name, so a mutation
  of the guard whose `expect` is this case could not be killed by it. No such entry exists today. The time-limit case
  and the report case are lost with it.
- **Smallest fix:** record what the second `write_page` raised, and compare it in the case.

## Held

- **A.** First build and second build into the same root: `id="qbox"` 1, `id="tray"` 1, no `tray-missing`, both times.
  Every failing state under C: no box, and the warning. A page in the root without a tray does not stop the retry.
- **B.** The built page holds none of the seed page's text, title or stamp; its one title is "Goal tree". The lifted
  script takes the page name from `location.pathname`, so it carries no name of the seed page (read, not sent to a
  server).
- **C.** Tried: seed page absent, empty, not UTF-8, unreadable (mode 0); no page root; a page in the root with half a
  tray; a slow composer. The page was written each time and the cause given was the real one. The advice is CL-2.
- **D.** `timeout=0` raises `TimeoutExpired`, which is caught. With the limit set to 3 s and a first run that used most
  or all of it, the whole `write_page` took 3.02 to 3.03 s and said "did not finish in 3s" and that the seed was tried.
  The load of the composer counts against the second run's time.
- **E.** The other callers in `scripts/goal-tree.py` pass no `seeded`, which is optional. At the call site, dropping
  `seeded=seeded`, or `*seeded`, each turns "a first page has the question box" red.
- **F.** With a page holding a tray in the root, the old and the new script gave the same page (stamps set aside), the
  same fragment, the same report and the same reason; the tray was that page's.
- **G.** Broken by hand, each red by a relevant case: second run given the full limit; report without the seed's name,
  and with it on a failure; note dropped; retry on any failure; the seed read from the script's folder and not `ROOT`.
  Of the three without a mutation, the shared limit and the report's wording go red by their own cases (but see
  CL-1); the composer that will not load goes red only as in CL-4.
- **H.** `check-plan-code.py --anchors .`: every anchor resolves once, 126 manifests, every count equals its pin.
  Entry 1 by its edit: its `expect` case is red. Entry 2 in the whole suite: its `expect` case is red; other cases of
  this cut and two of backlog #847 are red too, and the suite then ends early, after the named case. goal-tree.py
  has `MUTATION_EARLY_STOP = True`, under which a sweep run stops at the named case (read, not run).
  `check-sweep-growth.py`: growth 378.8 s, allowance 379 s, OK.
- **I.** Apart from CL-3 no false sentence was found in what I read; `check-selftest-counts.py` and
  `check-fixture-variation.py` are OK. The skill's sentence on a first page is about the composer and stays true.
- **J.** The plan's cases exist and hold what its table says; neither half of FAILS IF was seen.
- **K.** Not a loosening. The changed backlog #847 case now runs in a tree with no seed page and still asserts the
  "no page in" refusal; the new failure paths keep the warning.
- The whole suite in a scratch copy of this head: `1165/1165 self-test cases passed`, 122 s on a loaded machine.

## Not checked

- The page in a browser, and a question sent from it to a server.
- The mutation sweep itself; both new entries were applied by hand only, entry 1 against this cut's cases alone.
- `check-explain-waves.py --run`, a clone, and a real installed project.
- What the 8 new cases add to every goal-tree.py mutant's run. They took 4.4 s here, under load, beside a 122 s suite,
  and the growth row prices only the two new entries. This is for the coordinator's count of the room in the nightly
  sweep.

VERDICT: CONVERGED
