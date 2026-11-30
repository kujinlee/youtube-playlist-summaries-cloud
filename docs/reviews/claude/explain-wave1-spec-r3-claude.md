Reviewed head: 20e8de5b8cf1568d47c760106066792c650868ef

# Round 3 — `explain-wave1-spec` — Claude adversarial half

Subject: `docs/superpowers/specs/2026-11-29-explain-plugin-wave-1-design.md` (DRAFT) at `20e8de5b`.
Mandate: refute the folded spec. Every figure in §4 and §5 was re-derived on a scratch copy by the method §9 states.
They all reproduce **except the Q6-C target**: see M3.

Counts: **0 BLOCKER, 5 MAJOR, 3 MINOR, 1 NIT.**

## Findings

### M1 — MAJOR — §8 Q6-A cannot reach its stated target of 8 components / 4.25 h. The Refresh runner's name stays in the server, and no question owns it
**Where:** §8 Q6-A (spec :325-329), §8 Q1 last bullets (:268 "The runner it hands off to is §8 Q6", :272), §5 row A (:126) and :131.
`explainer-serve.py` reaches `regen-pages.py` by two routes:
- the `_regen()` loader (`explainer-serve.py:1748-1753`), which serves the serve copy;
- the Refresh subprocess argv, `REGEN_EXEC([sys.executable, str(SCRIPTS / REGEN_RUNNER), "--page", want])`
  (`:2491`), with `REGEN_RUNNER = "regen-pages.py"` at `:191`.

Q6-A moves only the serve-copy functions. **Measured on a copy:** I pointed the `_regen()` loader at a dummy path,
and `python_loads` still yields `scripts/regen-pages.py`. The edge went away only when the `REGEN_RUNNER` literal was
changed as well (scratch `probe.py`).
- Q1 hands "the runner it hands off to" to Q6.
- Q6 (A and C) never says how the Refresh argv's runner name leaves the file. Only Q6-B mentions taking the load
  "out of the wave-1 file's text".

**Failure scenario:** the owner picks Q1-A and Q6-A, both recommended. The plan builds both exactly as written. Done
item 1's closure command still reaches `regen-pages` and 13 more components, and the FAILS IF fails. Nothing in the
spec says which side owns that edge.
**Caused by:** the round-1 fold. It added Q6 with "Target: 8 components" for A (`fc1bae8d`).

### M2 — MAJOR — Cut D's keep-true behaviour cannot move the closure. Today the hook load is already existence-guarded, and the measure counts it
**Where:** §5 row D (:129), §5 "What each cut must keep true" D (:147-151), FAILS IF D (:167-169).
§5 itself says a load under `if P.is_file():` is still an edge ("NO LOAD IS OPTIONAL", :114-119). It applies that
to cut A and raises Q1, but not to cut D.
- `gen-features-page.py:1671` builds `_HOOK = ROOT / ".claude" / "hooks" / "regen-features-page.sh"`.
- `_run_hook` already returns early `if not _HOOK.is_file()` (`:1676`).
- The measure still reports the edge. Deleting it is the only thing that takes `gen-features-page` from 20 components
  to 9: reproduced on the copy.

D's described change is to report NOT RUN where the hook is absent, which leaves the path in the text.
**Failure scenario:** the plan implements D as §5 describes it. FAILS IF D's closure command still lists
`hook-regen-features-page` and returns 20 components, not 9. D needs the same decision as Q1 (the name leaves the
file, or an optional-edge list), and no §8 question asks it.
**Caused by:** neither fix. It is latent from the draft (`4a45cadf` :116).

### M3 — MAJOR — Q6-C's target of "9 components, about 5.25 h" is wrong as worded. Cutting regen-pages' generator edges leaves 18 components / 12.75 h
**Where:** §5 :131-134, §8 Q6-C (:336-337).
`regen-pages.py`'s measured edges are `explainer-serve.py`, `fixture_git.py`, `gen-backlog-page.py`,
`gen-goals-page.py`, `goal-tree.py` and `session-state.py`. §5 row A itself separates "three generators and
`session-state.py` itself".

On the copy, `skill-explain-topic`'s closure with the table's four edges and regen-pages' three generator edges cut is
**18 components, 12.75 h**. It adds `session-state`, `check-features`, `gen-backlog-page`, `goal-tree`, `check-docs`
and others. Only when the `regen-pages.py → session-state.py` edge is cut as well does it reach **9 / 5.25**.
- That edge is a self-test load (`regen-pages.py:1586-1589`), not a generator.
- It is already an existence-guarded NOT RUN (`:1619`), so cutting it is a fourth instance of M2's problem.

**Failure scenario:** the owner chooses Q6-C on a price of about 5.25 h. The plan cuts the generator edges as the
spec says, and the closure is 18 components. Done item 1 fails, or the plan discovers a further unpriced cut.
**Caused by:** the round-1 fold, which wrote the Q6-C target (`fc1bae8d` :128, :312).

### M4 — MAJOR — §6 gate: the FAILS IF requires a line that `--closure` never prints
**Where:** §6 :188-194.
The FAILS IF requires the mutated run to print `<wave-1 set name>: gap: scripts/goal-tree.py — in no component and no
exclusion`. It cites `check-shipping-sets.py:885`, but that line is in `map_gaps`, the `--map` mode.
- `--closure` emits its gaps through `closure_gaps`: `gap: {p} — the package's own text reaches it, and its
  declaration omits it` (`:1007`). These are prefixed with the set's name at `:1295`.
- The self-test pins exactly that text for the closure mode (`:1773`, `:2106`).

The FAILS IF also says "An rc 1 whose only lines are not that `gap:` line is a failure of the gate". So **a correct
gate fails this FAILS IF**.

A second defect in the same line: in today's `--closure` the comprehensibility package's declaration already carries
`goal-tree.py`, so the mutation produces no gap at all. The gate can fire only in whatever mode §8 Q3 creates
(Q3-A's subset mode), whose output format is not yet defined. Under Q1-B, an optional-edge list covering
`explainer-serve.py → goal-tree.py` would exempt the very mutation chosen.

**Failure scenario:** the plan builds the gate correctly. The mutation run prints the closure-mode line, the FAILS IF
reads it as "not that gap: line", and the gate is declared broken. Or the plan bends the output to match the spec.
**Caused by:** the round-2 fix X7, which added the clean-tree observation and the mutated line with the `:885` format.

### M5 — MAJOR — Under Q1-A (recommended), the missing-generator FAILS IF cannot be observed
**Where:** §8 Q1-A trust rule (:261-266) against §5 keep-true A (:138-141) and FAILS IF A (:160-162).
The FAILS IF sets up "a tree with `gen-goals-page.py` removed" and requires `POST /regenerate {"page":"goals"}` to
return HTTP 404 with `not installed: goals — NOT REBUILT.`.

Q1-A's trust rule says the following:
- every table value must be a bare script name "that resolves to a file in the server's own `scripts/` directory and
  that declares itself the generator of that key";
- "a table naming a script without the matching marker is refused at start-up";
- "an absent table means no page is rebuildable".

The two cases go like this:
- **Table present, naming the absent `gen-goals-page.py`.** It fails "resolves to a file", so the server refuses to
  start. No 404 can be observed.
- **Table absent.** The server has no table, so it cannot know `goals` is a page at all. It must either answer an
  arbitrary key with "not installed: <key>", which contradicts the regression guard at :173-175 (a non-key gets the
  400 naming the legal set), or answer `goals` with the 400, which the FAILS IF lists as a failure.

**Failure scenario:** the owner picks Q1-A. The plan cannot satisfy keep-true A, the 404 FAILS IF and the 400
regression guard at once, and must quietly change one of them.
**Caused by:** the round-2 fix X6 (the exact 404 line), written against the round-1 trust rule ("resolves to a
file", `fc1bae8d` :246) and tightened further by the round-2 fix X5 (the marker).

### m1 — MINOR — D's NOT RUN count of 3 ignores the fourth hook case, which asserts the hook is present
**Where:** §5 keep-true D (:147-149), FAILS IF D (:168-169, "the line `3 NOT RUN`").
`gen-features-page.py:1672-1673` is a case of its own: `check("the hook this suite runs is present — a missing one is
CANNOT RUN, not a pass", _HOOK.is_file(), True)`. Three further cases run the hook through `_run_hook`.

With the hook absent, that presence case fails outright. The plan must then do one of two things:
- convert it to NOT RUN, which makes the count 4;
- delete it, which removes the red control silently rather than as §8 Q8 decides.

**Failure scenario:** a correct implementation prints `4 NOT RUN` and fails FAILS IF D.
**Caused by:** the round-2 fix X6, which fixed the count at exactly 3. The round-1 "three cases" wording carried the
miscount.

### m2 — MINOR — §7's denominator is fixed at 4.75 h, while §3 says Q4-A, Q6-C and Q7-B may add priced components
**Where:** §7 :237-238 and :246, against §3 :57-59 and :79.
Under Q6-C, the `regen-pages` component (next-project 1 h, public 6 h, so it pays 1 h) joins the set, and the argued
component price is 5.75 h. §7 still computes the ratio over 4.75 h.
**Failure scenario:** the calibration ratio is overstated by about 21% (5.75 / 4.75), and waves 3–7 are re-priced
from it.
**Caused by:** the round-2 fix X8, which let the set grow, without carrying that into §7.

### m3 — MINOR — Q8-B's cost leaves out that it contradicts the standing rule its own header quotes
**Where:** §8 Q8 (:353-361).
The header cites "Cannot run is a FAILURE, never a pass". Q8-B gives rc 0 to a run with NOT RUN cases, which is a
pass. Its stated cost ("rc 0 no longer means full coverage") understates this: choosing B amends a standing
owner rule, the way Q4-B's cost now says it moves the goal. As written, the fork looks more balanced than it is.
**Failure scenario:** the owner picks B as the cheaper option without seeing that it overturns their own rule.
**Caused by:** the round-1 fold, which added Q8.

### n1 — NIT — §6 lists three of the four `ALWAYS` bounds
**Where:** §6 :217-220, citing `mkt_isolate.py:57-62`.
`ALWAYS` has a fourth line: the OS user's keychain (`mkt_isolate.py:60-61`). The record prints all the `ALWAYS` lines
anyway, so only the spec's prose is incomplete.
**Caused by:** neither fix.

## Checked and not refuted

- §4 and §5, re-derived on a `git archive` copy of `20e8de5b`, importing `check-shipping-sets.py` unedited:
  - no cuts: 22 / 15.75 (`explainer-serve` 20 / 14.75, `goal-tree` 13 / 9.25);
  - the table's four edges: 20 / 14.25;
  - all five edges: 8 / 4.25 (`explainer-serve` 6 / 3.25);
  - C, first edge: no change; C, both edges: 11 / 6.75;
  - D: 9 / 6.25;
  - B: 3 / 1.5.

  The 8-set equals §3's table, and §3's hours match `inventory.json`.
- Line citations checked and correct:
  - `explainer-serve.py:142-143`, `:254-260`, `:2070`, `:2322`, `:2345`, `:2379`, `:2465-2470`, `:2491`, `:3460`,
    `:3645-3649`;
  - `brief-compose.py:606-609`, `:2996`; `check-features.py:400-407`; `goal-tree.py:1623`, `:1743`, `:1767`,
    `:3832`; `ask_answerer.py:2403-2407`;
  - `check-shipping-sets.py:644-656`, `:829`, `:106-110`; `regen-pages.py:569`; `ci.yml:958`;
  - `explainer-delivery.md:58-60`, `:166`, `:271`.
- The round-2 fix X3 (the extra-fields guard) matches `:2465` and `:2491`.
- The FAILS IF figure of 14 lines (22 − 8) holds, because the 8-set is a subset of today's closure.
- H4 (`2026-11-11-marketplace-inventory.md:1153`): Q2 states its conflict with H4's "cuts A–D are wave-1 work"
  openly, and wave 4 is the goal tree, as Q2-A says. ADR-0015 governs reader-facing pages citing decision symbols.
  The spec cites the inventory spec's sections rather than reprinting its symbols, so I found no conflict.
  `CONTEXT.md` has no term the spec misuses.

## What I ran (rc)

- `git archive HEAD | tar -x` into the scratchpad `r3/tree`, then `git init`, `add` and `commit` there: rc 0.
- `python3 -I r3/bin/measure.py r3/tree`, my scratch closure measure using `exec_edges` and `read_tokens` from the
  copy: rc 0 (the figures above).
- `python3 -I r3/bin/probe.py`, `python_loads` on the original server, on the server with its `_regen()` loader
  neutered, and with `REGEN_RUNNER` renamed: rc 0. The edge persisted until the literal changed (M1).
- `sed -n` and `grep -n` over the cited files: rc 0.
- Not run: `check-shipping-sets.py --closure`, which is CANNOT RUN without `node_modules`, as §9 says. Treat it as
  NOT RUN.

VERDICT: NOT CONVERGED
