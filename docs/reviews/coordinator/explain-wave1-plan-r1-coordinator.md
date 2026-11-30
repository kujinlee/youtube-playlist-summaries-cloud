# Round 1 — `explain-wave1-plan` — coordinator — NOT CONVERGED (both halves); folded

Subject: `docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md` at `0587e5d0` (reviewed head), folded on
branch `explain-wave1-plan` from `9bed395c`. The approved spec is
`docs/superpowers/specs/2026-11-29-explain-plugin-wave-1-design.md`.

The two halves:
- Codex: `docs/reviews/codex/explain-wave1-plan-r1-codex.md`. 2 BLOCKER, 6 MAJOR, 1 MINOR. NOT CONVERGED.
- Claude: `docs/reviews/claude/explain-wave1-plan-r1-claude.md`. 0 BLOCKER, 2 MAJOR, 3 MINOR, 2 NIT. NOT CONVERGED.

Round 1 runs both halves. Every finding was checked against the code at `9bed395c` and **every finding held**. None
is rejected. Two dispositions were decided by the brief before the fold:
- **C2/m3.** Keep spec §5's "exit 0 with every case run". The real-page cases get fixtures. No erratum, because no
  case was shown to be unable to get one.
- **C3.** The replacement for the bootstrap is named, it joins the set, and a case proves it. No bootstrap ships.

```yaml
round: 1
fixes_nontrivial: true
subject: explain-wave1-plan
halves:
  codex: ran
  claude: ran
findings:
  - {id: C1, severity: High, aim: deliverable, fix_induced: false, component: acceptance-run, disposition: fixed}
  - {id: C2, severity: High, aim: deliverable, fix_induced: false, component: server-suite, disposition: fixed}
  - {id: C3, severity: High, aim: deliverable, fix_induced: false, component: page-root, disposition: fixed}
  - {id: C4, severity: High, aim: instrument, fix_induced: false, component: ratchet, disposition: fixed}
  - {id: C5, severity: High, aim: instrument, fix_induced: false, component: ratchet, disposition: fixed}
  - {id: C6, severity: High, aim: deliverable, fix_induced: false, component: registration, disposition: fixed}
  - {id: C7, severity: High, aim: instrument, fix_induced: false, component: per-task-footer, disposition: fixed}
  - {id: C8, severity: High, aim: deliverable, fix_induced: false, component: steering-page, disposition: fixed}
  - {id: C9, severity: Medium, aim: instrument, fix_induced: false, component: closure, disposition: fixed}
  - {id: M1, severity: High, aim: deliverable, fix_induced: false, component: serve-copy-move, disposition: fixed}
  - {id: M2, severity: High, aim: deliverable, fix_induced: false, component: serve-copy-move, disposition: fixed}
  - {id: m1, severity: Medium, aim: instrument, fix_induced: false, component: registration, disposition: fixed}
  - {id: m2, severity: Medium, aim: instrument, fix_induced: false, component: harness, disposition: fixed}
  - {id: m3, severity: Medium, aim: deliverable, fix_induced: false, component: server-suite, disposition: fixed}
  - {id: n1, severity: Low, aim: deliverable, fix_induced: false, component: serve-copy-move, disposition: fixed}
  - {id: n2, severity: Low, aim: deliverable, fix_induced: false, component: serve-copy-move, disposition: fixed}
```

**Counts.** 16 findings: **2 BLOCKER, 8 MAJOR, 4 MINOR, 2 NIT.** 16 are fixed, 0 rejected and 0 filed. C2 and m3
are one defect reported by both halves.

## Findings

Codex's findings are numbered C1–C9 in the order of its file. Claude's keep their own ids.

| Id | Sev | Finding | Verified at | Disposition |
|---|---|---|---|---|
| C1 | BLOCKER | Task 11 calls `mkt_isolate.py --root <world>` once per step. Each CLI call runs `build_world`, which refuses a root that is not empty | `mkt_isolate.py:174-181` (`build_world` takes a root that is "absent or empty") and `:483` (`main`). `mkt_stage.py:85` already imports the module as a library | **Fixed.** Task 11 imports `mkt_isolate` as a library, the way `mkt_stage.py` does, in this order: one `build_world` on an empty `<dir>/world`, one `preflight(world, port)`, then the tree is written into `<world.root>/repo`, then one `run_isolated(...)` per step with `cwd` inside the world (`:431`). The new behaviour 7 says `build_world` is called once per run |
| C2 | BLOCKER | Target 13 accepts rc 4 and two NOT RUN cases. Spec §5 requires "exit 0 with every case run" | spec §5, the wave-1-only tree row. The server's real-page reads are `explainer-serve.py:3644-3645` and `:3648-3649`. `retired_target` decides by name (`:340`, `:1068`, `:1094`), so a fixture page works | **Fixed. The spec's target is kept.** Target 13 is now rc 0 with every case run. Task 9 turns the two archive cases into one fixture case, run at two page roots. The real-file reads move to `regen-pages.py`'s suite. Task 11 step 2 and Choice 6 are rewritten. **No erratum**, because every case can get a fixture |
| C3 | MAJOR | No bootstrap ships, but Q4-A says "the bootstrap or its replacement joins the set" | spec §8 Q4-A. The page-root rule exists at `explainer-serve.py:144-145` and `ask_answerer.py:104-107`. `brief-compose.py:76` hardcodes `~/explainers`. `explainer-delivery.md:60` names `bootstrap-explainers.sh` | **Fixed.** Task 10 and Choice 1 name the replacement: the page-root rule (`EXPLAINER_SERVE_ROOT`, else `~/explainers`), coded in explainer-serve, ask-answerer and brief-compose, plus one contract sentence. All four are already members of the set, so the set stays at 8. The case that proves it is the new target 16 `page-root-per-project`, plus behaviour 8: the contract's `exec_edges` do not include `bootstrap-explainers.sh`, and `closure-skill` is still 8. No bootstrap ships |
| C4 | MAJOR | Task 1 Step 5 says targets 7 and 8 must be NOT MET today, but the table said they were "not reachable" | the plan's Task 1 table rows 7 and 8, which needed a stand-in registration that today's server does not read | **Fixed.** Rows 7 and 8 now say NOT MET with the reason that would be observed today. Row 8 requires the legal set to be exactly `goals`. Step 5 runs both today |
| C5 | MAJOR | S2 makes `get-root` MET, but S1's ratchet rejects a MET target that is not required. Task 2 Step 5 asked for the old `--require` first | the ratchet rule in Task 1 (rc 1 on a MET target that is not required), and Task 2 Step 5 | **Fixed.** `get-root` moves to slice S2 in Task 1's table. Task 2 Step 5 runs `--require closure-brief-compose,get-root`, and `ci.yml` is in Task 2's Files |
| C6 | MAJOR | Task 4's Files list leaves out the runner, but its interface needs the runner to assert that the dashboard is gone | `regen-pages.py:1045-1046` already asserts the four live keys and that the dashboard is absent | **Fixed (narrowed).** The interface now cites `:1045-1046`. No runner code is edited, and the runner is touched only to reword a case name. Step 2 is reworded to match |
| C7 | MAJOR | The plan leaves out the checklist's per-task tracking, the per-task Claude and Codex reviews and their artifacts. Tasks 7 and 12 have no behaviour table and no red step | `process-checklists.md:34` (Per-Task Checklist) | **Fixed, once.** A new section, *The standard per-task footer*, is added under Global Constraints. It covers TaskCreate tracking, red first, both review halves per task (with review-ids, file paths, a recorded verdict, a coordinator doc per round, and `check-review-rounds.py` exiting 0 before the push), BLOCKER/MAJOR addressed, and a spend-log line. Every task's last step cites it (12 `**Footer**` citations), and so does the Post-Plan Gate. Tasks 7 and 12 now have behaviour tables and a Step 0 red step |
| C8 | MAJOR | Task 12 would put a backlog row in place of the steering page's `measured` grade | spec §7. `docs/explainers/2026-11-23-brief-publishable-components.html` is composed from its `.fragment.html` by `brief-compose.py`, and no generator owns it | **Fixed.** Task 12 edits the fragment and recomposes the page with `brief-compose.py`. Behaviours 2 and 3: the wave-1 cost is graded `measured`, no other wave's grade changes, and the output equals the committed page. The backlog-row substitute is removed, and the FAILS IF gains this condition |
| C9 | MINOR | Task 3 Step 3 asks for the runner's 19-component set without giving an invocation that lists it | the plan's CLI section: `--component-closure` needs `--subset` or `--expect` and prints differences only. **Measured further:** on the archive copy, regen-pages is 20 components / 14.75 h after cut A. It is 19 / 14.25 h only after cut D | **Fixed, and extended.** Task 3 Step 3 asserts 20 / 14.75 h, given as a literal list of 20 passed with `--expect`. Task 5 Step 5 asserts 19 / 14.25 h, which is the 20 minus `hook-regen-features-page`. Task 3 notes that the drop to 19 comes from cut D |
| M1 | MAJOR | Task 2 renames the flag on `_inside_suite_tmp`, which reads no flag. The real readers are elsewhere | `regen-pages.py:516-524` reads only the `tempfile.tempdir` prefix. The readers are `:236` (`_suite_may_write`), `:534` and `:536` (`refresh_serve_copy`), and `:441` (`fresh`, which stays). The server arms its guard at `explainer-serve.py:2072` | **Fixed.** `:236`, `:534` and `:536` become `_COPY_IN_SUITE`. `fresh` keeps the runner's flag and `_suite_owns` keeps the server's `_IN_SUITE`. Behaviour 4 turns each flag off while the other is on, in both directions. The FAILS IF lists the renamed lines. Choice 10 is updated to match |
| M2 | MAJOR | A rebound name keeps resolving its globals in the server module, so the runner suite's writes to `globals()` no longer reach the moved code | `regen-pages.py:856` (`_IN_SUITE`) and `:1275-1277` / `:1294` (`GIT_GRACE` and `GIT_DRAIN`, which `_stop_git` reads at `:187`, `:194` and `:200`). I checked every `globals()[...] =` in the runner suite: `_IN_SUITE`, `GIT_GRACE`, `GIT_DRAIN` and `GROUP_GRACE`. None of them assigns a moved function name | **Fixed.** The runner suite now writes `_server()._COPY_IN_SUITE` and sets the grace override on the server module. Binding is eager, and the plan says why: a PEP 562 `__getattr__` does not serve bare global reads. Behaviour 5 is extended. New behaviour 6: the grace override reaches `_stop_git`, and the case fails if the wait is about 5 s |
| m1 | MINOR | Task 3 behaviour 13 ("without loading the server") contradicts Task 2's eager binding | Task 2 binds at module level, so importing the runner already runs the server | **Fixed.** Behaviour 13 is now an AST check: `REGENERABLE` is a literal in the runner's own source, and `regenerable()` contains no `spec_from_file_location` call |
| m2 | MINOR | Most of Task 8's harness change already exists, and "exits 2" was never shown | `check-plan-code.py:1125-1140` (`control_is_green` is `rc == 0 and summary_total(out) is not None`) and `:2504-2508` (the generic CANNOT RUN line). I did not find a line that maps that path to process rc 2 either | **Fixed.** Task 8 now says what already exists and cites it. The only new thing is the sentence that names the NOT RUN count. Behaviour 5's red case is that sentence, which today's generic line does not match. Behaviour 5 observes the process rc by running the harness, rather than citing it |
| m3 | MINOR | The plan read rc 4 differently from the text of spec §5 | the same as C2 | **Fixed with C2.** The spec's text governs |
| n1 | NIT | After the move, `_inside_suite_tmp` and `_suite_owns` sit in one file, and the docstring's "independent copy" reason stops being true | `regen-pages.py:517-519` | **Fixed.** Task 2 rewrites the docstring: the two stay apart because each guards a different write (the copy versus the fetcher), so a dedup would bring back the single mutant point described at `explainer-serve.py:2041-2044` |
| n2 | NIT | "The 13 constants" are not listed | Task 2 Interfaces | **Fixed.** The list in the plan: `GIT_DRAIN`, `GIT_GRACE`, `GIT_TIMEOUT`, `LOCK_FILE`, `LOCK_REL`, `LOCK_WAIT`, `MAIN_CHECKOUT_ENV`, `REPO_VARS`, `SERVE_COPY_ENV`, `SERVE_COPY_LOCK_WAIT`, `SHA`, `_HELD_FDS`, plus `ROOT`→`REPO` and the flag. The plan also lists the readers that stay in the runner. `_HELD_FDS` is shared and must never be reassigned |

## The plan's code, re-run

I extracted all three fenced blocks again and ran them on a `git archive` copy of `9bed395c`. The copy needed
`git init` and `git add -A`, because `component_files` calls `git ls-files`.
- Both JSON blocks parse.
- The closure algorithm reproduces the spec's *Today* figures:
  - `skill-explain-topic`: 22 components / 15.75 h, 14 of them outside the set;
  - `explainer-serve` and `regen-pages`: 20 / 14.75 h;
  - `brief-compose`: 3 / 1.5 h.
- On a second copy, I removed only `gen-features-page.py`'s edge to `regen-features-page`. The results were
  `regen-pages` 19 / 14.25 h and `gen-features-page` 9 / 6.25 h. That is the measurement behind C9's extension.

## Next round

Round 2 alternates, so one half runs. The fix was not trivial: the server suite's target changed, the acceptance
run's structure changed, and a target was added. So round 2 should look most closely at Task 9 (the fixture case at
two roots, and the real-file reads in the runner's suite), Task 11's library use of `mkt_isolate`, and target 16.
