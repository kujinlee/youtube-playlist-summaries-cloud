Reviewed head: 0b0fe123f1fce12f107274164e2c312590dae4ce

# comp-suite-plan — round 1, Claude half

**Subject:** `docs/superpowers/plans/2026-12-09-comprehensibility-suite.md` at `0b0fe123` (branch `comp-suite-plan`),
implementing the approved spec `docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md`. The owner's §6 answers
(Q1–Q5, all A) are taken as binding and are not re-argued here.

**Stance:** adversarial (`superpowers:requesting-code-review`). The question is what makes the plan fail when a fresh
subagent executes it task by task.

**What was run:**
- The plan's measurement rows (lines 35–46) were re-derived against the tree.
  - Rows 35, 36, 37, 43 and 44 reproduce.
  - Row 39 does NOT reproduce (H1).
  - The living-document count is now 215, not 214 (L1).
- The `Status` forms under `docs/superpowers/specs/` were read against `check-goal-status.STATUS_LINE`.
- The symbols the plan names were checked one by one:
  - In `goal-tree.py`: `needs_from_*`, `consolidate`, `_item`, `NEEDS_SOURCES`, `needs_not_read`, `NEGATED`.
  - In `check-ask-store.py`: `read_asks`, `answered`.
  - In `brief-compose.py`: `compose`, `main` default `--out`, `DECISION_JS`.
  - In `explainer-serve.py`: `RELOAD_JS`, the `_run_reload_js` harness, `resolve_page`.
  - In `regen-pages.py`: `REGENERABLE`, `PAGE_SOURCES`.
- The mutation pins the plan cites reproduce, against 113 manifests.

## Findings

### R1-CL-H1 — Task 10 fixes 2 of the 4 unreadable approved specs, so 3 approved walkthroughs keep inviting answers
- **Where:**
  - Plan line 39 (the measurement row: "two approved specs use the unreadable `**Status: …` form").
  - Task 10, plan lines 441–474.
- **Measured:** four approved specs open with `**Status: …` (bold around the whole line), and `STATUS_LINE`
  (`^\*\*Status:\*\*\s*(.+)$`) cannot read that form:
  - marketplace-inventory (10-15);
  - explain-plugin-wave-1 (11-29);
  - explain-wave-2;
  - concurrency-control.
- Three of the four have served walkthroughs:
  - `2026-10-15-brief-marketplace-inventory-walkthrough`;
  - `2026-11-29-brief-explain-wave1-spec-walkthrough`;
  - the wave-2 and concurrency briefs.
- goal-node-tree (11-23) was also approved, but its wording differs again.
- Wave-1's sentence runs "APPROVED 2026-11-29 by the owner". Task 9's `APPROVAL` regex
  (`\bAPPROVED by the owner (\d{4}-\d{2}-\d{2})…`) does not match that word order, even after a Status-line rewrite.
- **Failure:** Task 10 rewrites only wave-2 and concurrency and types four pages.
  - Once the plan is done, the marketplace, wave-1 and goal-node-tree walkthroughs still show live decision cards with no
    APPROVED banner.
  - That is exactly the owner's 12-09 report ("I didn't know that I need to make decisions…"), and the plan's own row 39
    asserts the count is two.
- **Fix:**
  - Re-measure row 39 with a command, not by hand: grep `^\*\*Status:` across specs and plans and list them all.
  - Either bring every approved document with a walkthrough into Task 10, normalising each to the `APPROVED by the owner
    <date>` form Task 9 reads, or name the rest in *Not covered* as a BOUND with the count.
  - Add a Task 9 case built on the wave-1 word order, so the regex's scope is a decision rather than an accident.

### R1-CL-H2 — Task 6 `answered_but_waiting` has no input, no call site and no NOT READ path
- **Where:** plan lines 282–306.
- **Measured:** `check-ask-store.read_asks` returns OPEN asks only; answered ones are skipped in `_judge_asks`.
- **Failure:** an implementer has to pick one of three choices, and the plan names none of them.
  - **No input.** `answered_but_waiting` needs answered asks, so the implementer must either write a second reader of
    `docs/asks/` or change `read_asks`. A second reader breaks the "ONE reader" rule (the `needs_from_asks` docstring;
    spec §2.3).
  - **No `rows` source.** The function takes `rows`, but nothing in the assembly at `goal-tree.py` ~2369–2437 produces
    backlog rows as a value. `needs_from_backlog` returns items, not rows.
  - **No call site and no errors key.** No line says where in that sequence it runs, or which `NEEDS_SOURCES` /
    `needs_not_read` key reports its failure. An unreadable ask store would therefore vanish silently, against "cannot run
    is a failure".
  - **The flag collides.** It writes `flag`, but `_item` has ONE `flag` slot, which `settled_in_prose` and the "may
    already be answered by" note already use. The second writer overwrites the first.
  - **Branch copies.** Ask copies on branches and in worktrees (backlog #862, `where`) are not mentioned.
- **Fix:**
  - Add `read_asks(..., include_answered=True)`, or a sibling in `check-ask-store.py` that returns answered asks, so there
    is still one parser.
  - State that it reuses the backlog items `needs_from_backlog` already built.
  - Give the exact call site and an errors key, plus a case where an unreadable store prints `⚠ NOT READ`.
  - Make `flag` a list, or state the precedence, and add a case with both flags present.

### R1-CL-M1 — Task 9.8 relies on a JS harness that cannot see the banner or the buttons
- **Where:** plan line 414 and lines 428–431 ("the suite's existing JS-stub harness").
- **Measured:** `explainer-serve.py` `_run_reload_js` (~line 6071) stubs `document.querySelectorAll` to return `[]` and
  `fetch` to return `'r1'` for every URL other than `/_stale`.
- **Failure:** in that harness:
  - a "buttons are disabled" assertion iterates nothing and passes vacuously;
  - a `/_approval` fetch returns `'r1'`, not JSON.
- **Fix:**
  - Say a new DOM stub is required: elements carrying a `disabled` property, and a `/_approval` response.
  - Add the negative control: the same page with the banner code removed must go red.

### R1-CL-M2 — disabling the buttons once does not stop an answer from being sent
- **Where:** plan lines 400–403.
- **Measured:** `brief-compose.py` `DECISION_JS` (~line 1325) re-enables or redraws `.ex-pick` boxes in three places:
  `busy(box,false)`, `sent` and `offer`. The "change" path redraws the box.
- **Failure:** the banner disables the buttons once, at load. A later redraw (`offer`, `change`, or a failed send
  restoring `busy`) brings them back enabled. The spec's FAILS IF, "a card button that still sends an answer", can then
  occur on an APPROVED page.
- **Fix:** gate it inside `DECISION_JS`'s `send` on a page-level flag that the approval client sets, or remove the boxes
  rather than disabling them. Add a case that runs `offer`/`change` after approval and asserts no POST.

### R1-CL-M3 — `--out` lets a new untyped page compose, against spec §5 (Q4-A)
- **Where:** Task 8, plan lines 347–350.
- **Measured:** spec §5 Q4-A says it "FAILS IF a new page is composed with no type".
  - The plan refuses an untyped compose only when `--out` is absent.
  - With `--out`, the compose goes ahead "as today".
  - The Task 11 gate sees only tracked pages, not `~/explainers` or another project served through
    `EXPLAINER_SERVE_ROOT`.
- **Failure:** a new untyped page composed with `--out` meets the spec's failure condition, and no gate notices.
- **Fix:** refuse an untyped NEW page whatever `--out` says. A page is new when no file exists at the output path. Or
  state the `--out` exemption as a BOUND in *Not covered* and trace it to Q4-A, so it is a decision rather than a gap.

### R1-CL-M4 — Task 8 does not say which repository `walks` resolves against
- **Where:** Task 8, plan lines ~330–360.
- **Failure:** the composer and server also serve other projects through `EXPLAINER_SERVE_ROOT`, and the plan leaves the
  repository unnamed.
  - Resolving `walks: docs/superpowers/specs/x.md` against this script's `REPO` reads the wrong project's document.
  - That yields a wrong APPROVED banner (Task 9), or a false "missing document".
- **Fix:** name the root, the served root, and add a case with two roots holding the same relative path.

### R1-CL-M5 — Task 9's negation test is a second copy of goal-tree's `NEGATED`
- **Where:** Task 9, plan lines ~390–398 (the `not`/`never` guard in `approval`).
- **Measured:** `goal-tree.py` already defines `NEGATED`, which `settled_in_prose` uses for the same question: whether a
  sentence states the decision, or negates it.
- **Failure:** two copies of one rule drift, and this repository's own vocabulary-collision measurements show it. The
  goal tree and the banner can then disagree about one document.
- **Fix:** import the one regex (or move it to `page_markup`), and add a case that feeds both consumers the same sentence.

### R1-CL-M6 — whether the type meta lands once or twice is left to the implementer
- **Where:** Task 8, step 8.4.
- **Measured:** `compose` keeps the fragment's text before the first `</style>` in `<head>`.
- **Failure:** a fragment that already carries the `page-type` meta gets a second one from `compose`. Which meta
  `page_type` reads then depends on order. Step 8.4's double-meta risk is real, but the plan never says which layer owns
  the meta.
- **Fix:** state that `compose` is the only writer and strips any meta in the fragment. Add a case with a fragment that
  carries a different type.

### R1-CL-L1 — Task 4's reader must re-read every document, and its count is stale
- **Where:** Task 4 and its measurement row.
- **Measured:**
  - `check-goal-status.living_documents` returns `{rel, name, anchor, claims, state, why}`, with no heading or text.
  - It raises `ValueError` on an unreadable file.
  - The plan says 214 documents; there are 215 today.
- **Failure:** the implementer finds no heading for the item text and has to re-read the files, which the plan does not
  state. A `ValueError` that is not caught takes down the whole NEEDS YOU block instead of yielding one `⚠ NOT READ` line.
- **Fix:**
  - Say where the item's text comes from.
  - Catch `ValueError` into an errors key on `NEEDS_SOURCES`.
  - Derive the count at run time instead of writing it.

### R1-CL-L2 — Task 10 Step 2's rewrite leaves an unmatched `**`
- **Where:** Task 10 Step 2.
- **Failure:** the replacement for the `**Status: …` line closes the bold after `Status:`. The paragraph's original
  trailing `**` is left behind, and the stray bold runs into the next paragraph.
- **Fix:** give the whole before and after lines, and add a case that the rendered spec has balanced `**`.

### R1-CL-L3 — `approval()` ignores the parsed state
- **Where:** Task 9, `approval` / `approval_verdict`.
- **Failure:** `approval()` matches the sentence alone and never checks the parsed state. A document whose state is
  ⛔ obsolete but still contains "APPROVED by the owner <date>" (Task 1 makes one) shows an APPROVED banner.
- **Fix:** have `approval_verdict` return OBSOLETE (or no banner) when the state is ⛔, and add a case built on that
  document.

### R1-CL-L4 — Task 3's case is a source-text test
- **Where:** Task 3 (`PAGE_SOURCES` case).
- **Note:** it greps the script's source for a string rather than calling `regen-pages`. Acceptable, because it is red
  today and goes green only with the edit. It is still weaker than asserting `PAGE_SOURCES["goals"]` contains the new
  path through an import. Optional.

### Verified, no finding
- The `REGENERABLE` keys (backlog-table, goals, features, goal-tree) match Task 7's `PAGE_TYPES` entries.
- Task 5's `needs_group` survives `consolidate`, because merged items keep their group through `also`.
- `PAGE_SOURCES["goals"] = ["docs/roadmap-to-launch.md"]` is stale (gen-goals-page never reads the roadmap). Task 3 is
  right to correct it.

**Counts:** 0 BLOCKER, 2 HIGH, 6 MEDIUM, 4 LOW.

VERDICT: NOT CONVERGED
