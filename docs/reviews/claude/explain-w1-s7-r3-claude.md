Reviewed head: 78a7e7877b715a0a61e09212a0545890cdff12b8

# Explain wave 1 S7 (PR #676) — review round 3, Claude half

Range: `git diff 68ffeba8..HEAD` (r2 fold `ea73ee89` + merge of origin/master `78a7e787`), whole branch for context.
Experiments ran in a `git archive HEAD` copy under the session scratchpad (`s7r3-copy.n2Uu`), never in the worktree.

## Findings

### H1 (High) — the r2 fold unbound two of the r1 mutation-manifest entries; the PR's mutation sweep refuses them

`scripts/mutations/check-explain-wave1.json:484` ("acceptance lets the map reader's CannotRun escape as a traceback
(S7 r1, Codex H2)") anchors on `iso.CannotRun, _css().CannotRun, OSError)`, and `:495` ("acceptance lets an OSError in
the world escape as a traceback (S7 r1, Codex H2, Claude L5)") anchors on `_css().CannotRun, OSError) as e:`. The r2
fold rewrote that clause (`scripts/check-explain-wave1.py:957`, now
`except (NotRun, iso.CannotRun, OSError, *((_CSS.CannotRun,) if _CSS is not None else ())) as e:`), so neither anchor
occurs in the file any more. The r2 coordinator note says "the sweep's manifest keeps the five r1 entries"
(`docs/reviews/coordinator/explain-w1-s7-r2-coordinator.md:15`); two of the five are dead.

Reproduction:
- all-manifest resolve (every `scripts/mutations/*.json` entry, `src.count(anchor) == 1`): 7203 anchors, **2 unbound**,
  exactly these two. At `68ffeba8` the first anchor occurs once.
- `python3 scripts/check-plan-code.py --mutate . --only check-explain-wave1.py` in the archive copy: rc 1, both entries
  `anchor NOT FOUND in the delivered file — refused before any tree is staged (backlog #252)`, then `NOT MEASURED`.
  The manifest is in this PR's diff, so PR CI selects it; the sweep will be red.

The clause these two entries guarded (r1 Codex H2: a map-reader refusal or an OSError in the world is CANNOT RUN, not a
traceback) is therefore no longer mutation-witnessed at all — the protection the r1 fold paid for lapsed silently.
**Fix:** re-bind both to the new text — e.g. entry 1 replaces
`OSError, *((_CSS.CannotRun,) if _CSS is not None else ())) as e:` with `OSError) as e:`; entry 2 replaces
`iso.CannotRun, OSError, *(` with `iso.CannotRun, *(` — and confirm each still names a case that goes red. Then re-run
the all-manifest resolve before pushing.

### M1 (Medium) — Task 12's FAILS IF clause "the steering page's wave-1 cost is not graded `measured`" fires, and nothing says so

Plan `docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md:1214-1216` (Task 12): "**FAILS IF:** … or the
steering page's wave-1 cost is not graded `measured`". Task 12 behaviour 2 likewise expects
`<span class="tag tm">measured</span>`. The branch grades it `<span class="tag ti">reconstructed</span>`
(`docs/explainers/2026-11-23-brief-publishable-components.fragment.html:188` and `:303`, and the composed page).
The grade is the honest one — it follows from Task 7's `date` clause being NOT MET — but it means a second FAILS IF
clause fires, and the branch only ever states the first:

- plan note (`:772-775`) sits under Task 7 and names only Task 7's `date` clause;
- roadmap `docs/roadmap-to-launch.md:2478` ticks S7 "(Tasks 7, 11, 12)" with "⚠ Task 7's FAILS IF clause … is NOT MET"
  and nothing about Task 12;
- backlog #788's Fix and FAILS IF speak only of Task 7's clause; the owner-ruling alternative ("transcript timestamps
  satisfy spec §7") would satisfy Task 7 but does not, by itself, say whether the page may then say `measured`;
- spend-log `:26` names Task 7 only.

The r1 coordinator fold (`explain-w1-s7-r1-coordinator.md:27`) changed the tag to `reconstructed` in answer to Claude
M2 but did not carry the consequence to Task 12's clause. **Fix (prose only):** add a Task 12 note beside the Task 7 one
("the `measured` clause is NOT MET for wave 1 — graded `reconstructed`, backlog #788"), extend the roadmap ⚠ line to
both clauses, and have #788's Fix say the steering grade becomes `measured` only once wave 2's times are taken live (or
the owner's ruling covers the grade too).

### L1 (Low) — no mutation witnesses either r2 clause (answer to brief question 4)

The r2 coordinator chose not to add manifest entries for the port-range guard (`:984`) or the conditional
reader-`CannotRun` (`:957`). Each has a case, and I re-ran both hand controls: port guard → `if False` gives
`OverflowError: connect_ex(): port must be 0-65535.`, rc 1; restoring `_css().CannotRun` with the reader absent gives
`RAISED FileNotFoundError`. So both cases are load-bearing today. Alone this is a small gap (a deleted guard turns its
own case red immediately); but with H1 the clause at `:957` currently has **no** manifest coverage, and the re-bind in H1
is the natural moment to add the two entries (port guard → `if False:`; the starred tuple → `_css().CannotRun`, expecting
"a refusal with the map reader missing is still rc 2 CANNOT RUN, never a traceback"). Fold with H1 or file; not blocking.

## Questions in the brief, answered

1. **r2 fold — refusals and world I/O.** Refuted where I could reach:
   - `--port` 65536, -1, 0, and 99999999999999999999 → rc 2 `CANNOT RUN: --port N is outside 1-65535`, no world
     directory created. `" 80"` and `1_000` are accepted by `int()` and run a full acceptance (rc 1, a step NOT MET, no
     traceback) — in range, a real run, not a refusal path.
   - Refusal with the reader missing (`SCRIPTS` → nonexistent, `_CSS` None, `--world` inside the repository): rc 2
     CANNOT RUN at HEAD; with the r1 clause restored, `RAISED FileNotFoundError` (control red).
   - Remaining world-setup raisers traced: `_commit` turns a failed git into `NotRun`; a missing `git` binary is
     `FileNotFoundError` (OSError, caught); `wave1_tree` maps `css.Refused` to `NotRun`; the reader's `CannotRun` is
     raised only after `_css()` set `_CSS`, so the conditional names it; mkt_isolate's refusals are all `CannotRun`.
     The one escape left is `_mkt_isolate` catching only `ImportError` — an import-time error of another type crashes,
     which is a bug in mkt_isolate and correctly not swallowed.
   - Swallowing: `OSError` is broad (an `OSError` from a genuine bug — e.g. a mistyped path in our own code — becomes
     rc 2 CANNOT RUN, not rc 1). That is the r1 design (Codex H2) and rc 2 is loud, never a pass; not re-raised here.
2. **The merge.** Rows 778–788 each occur exactly once at HEAD. Per-row three-way check over every numbered row
   (HEAD vs both parents): no row lost, none altered beyond a side's own edit; 784/785/786 from master, 788 from the
   branch; 763 and 765 differ between the sides and HEAD keeps the branch's edit, which is the side that changed them
   from the merge base. Intact.
3. **FAILS IF lines.** Task 11's clauses: a full `--acceptance` at HEAD in the archive copy (free port) is rc 0,
   steps 1–5 and 7 MET, step 6 reports 6 files (not judged), leaks 0 — none of Task 11's clauses fires. (The rc 1 runs
   at ports 80 and 1000 above are those ports, not the code; a free port is the normal path.) Task 7: `date` clause NOT MET as stated; sum and run-coverage clauses not re-derived by me this round
   (r2 Codex re-derived 31/579 and 37/871). Task 12: the `measured` clause fires — M1. The honesty statement is
   accurate where it appears (spend-log, plan note, roadmap, steering page `reconstructed`), but incomplete: it names
   one firing clause of two.
4. **Mutation entries for the r2 clauses.** A real but small gap on its own (L1); the larger defect is H1.

## Gates

| Command | rc | Note |
|---|---|---|
| `check-explain-wave1.py --self-test` | 0 | 133/133 |
| `check-selftest-counts.py --changed` | 0 | 68 of 99 pinned suites run |
| `check-fixture-variation.py` | 0 | one ⭐ ratchet hint for `codex-review.py` (`intrusions.before`), not this branch's |
| `check-docs.py` | 0 | |
| `check-review-rounds.py` | 0 | 0 silent gaps |
| `gen-backlog-page.py --self-test` | 0 | 253/253 |
| all-manifest anchor resolve (`src.count(anchor)==1`) | — | 2 of 7203 unbound (H1) |
| `check-plan-code.py --mutate . --only check-explain-wave1.py` (archive copy) | 1 | refused: the two H1 anchors |
| `check-explain-wave1.py --acceptance --world <fresh>` (archive copy, free port) | 0 | every step MET, leaks 0 |
| control: port guard disabled (copy) | 1 | `OverflowError` — case is load-bearing |
| control: `_css().CannotRun` restored, reader missing (copy) | — | `RAISED FileNotFoundError` — case is load-bearing |

## NOT RUN

- The full mutation sweep (PR CI's); the `--only` diagnostic stopped at the anchor refusal before staging anything.
- A live `--acceptance` in the real worktree (the brief confines experiments to the archive copy; the copy's run is rc 0).
- Re-derivation of the spend-log sums (r2 Codex did it; no spend-log change in this round's range).

VERDICT: NOT CONVERGED
