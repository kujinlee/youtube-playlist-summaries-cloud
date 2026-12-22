Reviewed head: c1a3b15f21e50e339163044a2dee6be069d33064

# explain wave 2 Task 13, round 1, Claude half

Subject: `git diff 27c7b4130 HEAD`, head c1a3b15f2 (one commit, 7 files), worktree `.claude/worktrees/explain-w2-t13`.
All scratch is outside the repository (`~/.claude-tmp/.../scratchpad/t13r1c/`). Every run that writes pages ran with a temporary
HOME. No git command that writes was run.

## Checked

1. **Head.** `git rev-parse --short HEAD` → `c1a3b15f2`; `git log 27c7b4130..HEAD` → one commit.
2. **`gen-backlog-page.py --self-test` in this repository** (temp HOME) → `346/346 passed`, rc 0, real 74.65 s. That is under the
   120 s CI control limit, about the same as the ~73 s before. No `NOT RUN:` line. Three lines contain "NOT RUN", and all three are
   text inside case names.
3. **The same suite in the staged wave-2 world** (built by `check-explain-waves.wave2_world`, with no `docs/` directory) → rc 4,
   95 `NOT RUN:` lines, 251 `ok`, `251/251 passed`, 17.8 s, no `[FAIL]`, no Traceback. Each of the 6 `MUST_RUN` names prints
   `  ok` exactly once.
4. **Enumeration of over-skipping and unguarded real content (item 1).** A script (`enum.py`) collected all 346 registrations:
   95 `real_case`, 251 `case`. For each one it took the transitive closure of the names its function reaches and compared that
   with a set of names that touch real content. The set includes the real-data stand-ins, `BACKLOG`, `DATA`, `REPO`, `main`,
   `read_backlog`, `attach_history`, `publish_rows` and `_cell_split`. Results:
   - **`real_case` with no real name reached:** only "Task 10 r1 CL-M2: a dangling symlink…". It is correctly real: it goes
     through `_main_with_data` → `main()`, which reads the real `BACKLOG`. No case is over-skipped.
   - **`case` reaching a real name, each one traced by hand:**
     - The two `publish_rows` cases build a temporary tree: benign.
     - The six `main RUN` cases go through `_main_end_to_end`, which swaps `BACKLOG`, `DATA`, `attach_history`, `_seed_names`,
       argv, HOME and `EXPLAINER_SERVE_ROOT`: correct.
     - Three cases are `inspect.getsource(main)` proxies: benign.
     - The two `unlaid_rows` cases are a name collision. `_short` is rebound at about line 4126, and the groups `_short` is used
       eagerly: benign.
     - **The not-JSON data case at 5079 is NOT benign.** See finding M-1.
5. **rc contract (item 3, behaviour 8).** By reading: `_tally` → `report_not_run()` → `suite_rc(passed, ran, k)`. Failures win
   (rc 1) over NOT RUN (rc 4). rc 4 is only possible with k > 0, and every NOT RUN goes through `not_run(name, …)`, which prints
   the name. Measured: the spec's mutation applied in the world copy gives 6 `[FAIL]` and 95 `NOT RUN:` → **rc 1**. Mutation 144
   (a tuple of names reaching `suite_rc`) is killed by the behaviour-8 case (see 9).
6. **main-RUN harness (item 4)**, read at 3398-3455:
   - It still asserts: the UNREAD row on the terminal (`⚠  UNREAD: 1 line(s)`), the INCOMPLETE box, the qualified note on both
     channels, and the no-Ask-tray arm.
   - The `finally` block restores `BACKLOG`, `DATA`, `attach_history`, `_seed_names`, `sys.argv`, HOME, `EXPLAINER_SERVE_ROOT`,
     `page_markup.REPO` and `page_markup.ROWS`. The cwd is never changed. Nothing module-global is left mutated.
   - The old page-size check (`len(page) > 100_000`) is replaced by an exact card set, `_e2e_cards() == [1, 2, 9]`. See L-1.
7. **`check-explain-waves.py --self-test`** (temp HOME) → `245/245 self-test cases passed`, rc 0. By reading
   (`suites_fresh_rule`, ~1544), behaviour 7 holds:
   - `MUST_RUN` gives NOT MET for a name that is missing, NOT RUN, or `[FAIL]`, and for rc 4 with no names.
   - It counts `^  ok     <name>$` only when rc is 0 or 4.
   - `W2_CUT_I` is in W5, and `ci.yml --require` gains `w2-suites-fresh`.
   - `MUST_RUN` names 5 main-RUN cases where the plan says 4. The extra one is the qualified-notes case. That is stricter, so it
     is acceptable.
8. **`check-plan-code.py --anchors .`** → `every mutation anchor resolves exactly once — 121 manifests, 9683 entries`, rc 0.
9. **Mutations really kill (item 6).** Each was applied to a `git archive HEAD` copy and its suite run there:
   - gen-backlog-page 143 (the spec's mutation): rc 1, 344/346. Its named case FAILs, and so does "…page was written at all".
   - gen-backlog-page 144: rc 1, 345/346. Exactly the behaviour-8 case FAILs.
   - gen-backlog-page 145 (the inverted guard): rc 1, 250/251. Exactly the behaviour-1 case FAILs.
   - check-explain-waves 169: rc 1, 243/245. The named WAVES/W-5 case FAILs, and so does the ci.yml pin.
   - check-explain-waves 170: rc 1, 244/245. Exactly the behaviours 3-4 case FAILs.
   - `expected_mutations.py` counts (146, 171) match the manifests.
10. **Sweep growth (item 7).** `check-sweep-growth.py --base origin/master` → growth 772.1 s, allowance 773 s from 4 rows,
    `OK — covered by the allowance`. The Task 13 row (246 s) equals 3 × 62.1 for gen-backlog-page plus 2 × 30 for
    check-explain-waves, using `sweep-costs.json` prices (62.01 and 30.0).
11. **Behaviour 5 (the spec's mutation in the world fails, it does not skip):** shown in 5, with rc 1 and 6 FAIL.

## Findings

**M-1 (MEDIUM, verified).** The case at `scripts/gen-backlog-page.py:5079` ("Task 10 behaviour 4, a second defect: a file that is
not JSON…") is left as `case`, but it reads the real backlog and passes VACUOUSLY in any repository without `docs/backlog.md`.
- **Why it is reached:** `_main_with_data` swaps only `DATA`, `attach_history` and `_seed_names` (5016-5022), never `BACKLOG`. So
  `main()` reads this repository's `docs/backlog.md` first.
- **What happens without it:** in a fresh tree with no `docs/backlog.md`, `main()` refuses on the missing backlog before it opens
  the data file. That refusal is rc 2, one line, and no page, which equals the asserted `(2, 1, None)`. The not-JSON refusal is
  never exercised.
- **Demonstrated:** in a copy of the world tree with `docs/backlog-page.json` = `{` and no backlog, `gen-backlog-page.py --out …`
  printed `REFUSED: …/docs/backlog.md does not exist — copy the shipped template …`, rc 2, and wrote no page.
- **Why it matters:** this is the "real content case that reports `ok` elsewhere without testing anything" class that Task 13
  exists to close. Its sibling at 5073 asserts `"backlog-page.json" in o[2]`; this one dropped that clause.
- **Fix, any one of these:**
  - mark it `real_case`;
  - add `"backlog-page.json" in o[2]` to the tuple (then, outside this repository, it would honestly FAIL rather than
    vacuously pass, so pair it with `real_case`);
  - make `_main_with_data` plant `SAMPLE` as `BACKLOG`.

**L-1 (LOW, verified, no action required).** The case "…and the page was written at all"
(`scripts/gen-backlog-page.py:3465`) no longer checks page size. Its `len(page) > 100_000` became `_e2e_cards() == [1, 2, 9]`.
That is stronger as an identity check, and a size floor means nothing on a page built from SAMPLE. Recorded only because the brief
asked whether the page-size check survives: it does not, and its replacement covers "a page was written" (the card list is empty
when no page exists).

VERDICT: NOT CONVERGED
