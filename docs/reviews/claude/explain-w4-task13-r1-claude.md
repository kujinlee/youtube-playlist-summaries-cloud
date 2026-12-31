Reviewed head: 99e83820925a92f1e155bf206b474eb41aadd748

## Findings

**CL1-1 — MAJOR — `scripts/check-explain-waves.py:6028` (`WAVE4_CUTS`) and `:6032` (`WAVE4_BASE_COUNTS`); claims C and D.**
Claim: `w4-suites-here` runs "the suite of each script a cut edited", and `w4-mutations-grew` holds that each cut added a
mutation to each script it edits (spec P8 (a) and (d)).
Instead: the table is the plan's, written before the cuts were built, and three scripts that cuts edited are missing.
Evidence: `git log --no-merges 024d25dbc..HEAD -- scripts/<f>`, and the lists and suites at both commits:

| Script | Edited by (commit subjects) | Mutations, base -> head | Cases, base -> head |
|---|---|---|---|
| `gen-backlog-page.py` | cut 3: d0ee740bd, 13209fa91 | 158 -> 158 | 354 -> 356 |
| `brief-compose.py` | cut 2: ca41d1c73 | 221 -> 221 | 353 -> 353 |
| `gen-features-page.py` | cut 4: bd40f02c0; Tasks 9 and 10: 8c61d53ea, b31816913 | 140 -> 144 | 132 -> 135 |

So P8 (d), as the spec words it, is false for the first two, while `w4-mutations-grew` reads MET. The first two edits are of
refusal texts. The three suites are not run by `w4-suites-here`. A failure in them is still seen by another CI step
(`check-selftest-counts.py`); a case dropped together with its docstring count is compared with the base by nobody.
Smallest fix: add the three scripts to their cuts, with base counts 354, 353 and 132; add one mutation each for
`gen-backlog-page.py` (the new refusal text) and `brief-compose.py`, or write the exception into the spec and the rule's
docstring.

**CL1-2 — MINOR — `w4_clone_runner_rule` (`:6122`), `w4_clone_command_rule` (`:6150`); claim A.**
Claim: each is NOT MET when the clone builds another page than before.
Instead: of the page's content only the archive link and the refresh line are read (which is all P8 (b) asks). In a scratch
copy, committed, `render_tree_html` made to return `<div class="tree"></div>`: both targets MET. The page without its NEEDS YOU
part: both MET. Whether another suite sees these breaks was not run; a defect that shows only with this repository's own data
is seen by no target of wave 4 that I found.
Smallest fix: ask the page for the `goal-<slug>` ids of `docs/goal-threads.md`, or for one of them.

**CL1-3 — MINOR — `_w4_clone_verdict` (`:6111`); claim A.**
Claim: NOT MET when the clone builds an old page.
Instead: the commit compared is the one the clone's origin holds, not the one the page was built from. With
`regen-pages.py` made to check out `HEAD~1` after `clone_tree`, both targets are MET, and the text names the tip. Control:
the same break with a parent that lacks the archive link is NOT MET, so the parent really was built. The page does not hold
the commit it was built from.
Smallest fix: state the bound in the docstring, or have the page or the runner say the commit it read and compare that.

**CL1-4 — MINOR — `.github/workflows/ci.yml:1047-1056`, the cap of W4-2; claim F.**
Claim: the cap of 23 minutes protects the step.
Instead: the sum is right (1.25 x 883 + 240 = 1344 s), but T is from a loaded Mac, as the comment says, and the job around it
has 30 minutes (`:845`). `verify-2` took 14:33 (run 52910241758) and 15:18 (run 52929519722) without a wave 4 step. A step that
hangs would probably be ended by the job's cap before its own. I expect 20 to 23 minutes in all, and about 28 if the job
starts from its slow end of 21; that is an estimate, not a measurement.
Smallest fix: read T from the first CI run and lower the cap to 1.25 x T + 240 s; if the job then passes 25 minutes, move W4-2
to a job of its own. Four of the six suites (`goal-tree`, `regen-pages`, `backlog_status`, `backlog_vocab`) already have steps
in `verify-2`, so they run twice there.

**CL1-5 — MINOR — `w4_suites_rule` (`:6036`); claim C.**
Claim: a suite that failed or ended early is NOT MET.
Instead: only the exit code and the last line are read. Real rule and real `run_child`, on a stand-in suite with base count 7:
one that prints `NOT RUN: 3 cases`, `[FAIL] a`, `9/9 self-test cases passed` and exits 0 is MET; so is one whose whole output
is `copied 9/9 passed`. `wave1_suite_rule` refuses the words SKIP and NOT RUN and compares with the docstring's count; this one
does neither. I know of no suite that does this today.
Smallest fix: use the wave 1 rule's two extra tests here.

**CL1-6 — MINOR — `wave4_clone` (`:6066`); claim B.**
Claim (the comment at `:6086`): the clone works from a shallow tree.
Instead: in a `--depth 1` checkout both clone targets are NOT MET: the runner exits 2 with "REGEN_MAIN_CHECKOUT ... is not a
checkout of the repository ... belongs to (neither its common dir nor its clone's alternates)". It is loud, and CI has the full
history (`fetch-depth: 0`, `ci.yml:860`), so no gate is wrong; but a product fault is named where the checkout is the cause.
Smallest fix: NOT RUN, with "a shallow checkout", as `w4-mutations-grew` says it.

## Held

- **A.** Broken by hand in committed scratch copies, real targets by `--run --only`. Archive link removed: runner target NOT MET,
  "the page lacks the archive link". Refresh line removed: NOT MET, "the page lacks the refresh line" (the command target stays
  MET in both; its row does not ask for them). Refusal naming `--page goal-treee`: both NOT MET. Runner that exits 0, prints
  nothing and writes nothing: both NOT RUN, exit 2. Clone's origin set to the parent commit (runner target only): NOT MET, "the
  clone holds another commit than the one under test". Unbroken: both MET. Exceptions: CL1-2, CL1-3.
- **B.** MET with a space in the path, and with GH_TOKEN, EXPLAINER_SERVE_ROOT and EXPLAINER_SERVE_PORT set in the caller; the
  children get six variables, none of those three. No alternates; the stand-in `gh` left no call unanswered. MET in a linked
  worktree with a detached HEAD whose uncommitted edit removes the archive link: the edit did not reach the clone, the text says
  so, and the source was left as it was. The only `/Users/` in the page is the path of the run's own scratch folder. I found no
  socket or URL call in the code read. Exception: CL1-6.
- **C.** Real run in scratch: MET, 6 suites, 2301 cases. Base counts equal those the suites state at 024d25dbc (1138, 574, 172, 7,
  106, 197). By the rule: fewer cases, 9 of 10, and a full count followed by exit 1 are NOT MET; no output is NOT RUN.
  Exceptions: CL1-1, CL1-5.
- **D.** New entries are told by name; the bound is in the rule's docstring and in a case, not in the MET line. Shallow checkout
  with `--require w4-mutations-grew`: NOT RUN, exit 2, "a shallow clone?". Exception: CL1-1.
- **E.** One id removed from `ci.yml`: self-test red, 511 of 513. One id removed from `WAVE4_REQUIRED`: red, 510 of 513, and "every
  target of the wave is required, each once" is among the failures. The run itself only prints a later target that is red; that
  case is what catches it. By reading: a required target that is NOT MET exits 1, and one left out by `--only` exits 2.
- **F.** The cap follows from the times named. Exception: CL1-4.
- **G.** The merge has one conflict, in `check-explain-waves.py`; nothing lost or doubled was seen in `--remerge-diff`. Unchanged
  self-test: 513 of 513. The four points of row 1125 each have a named mutation and case that match the sentence (read, not run).
- **H.** Not a loosening. No target, case or pin was removed that I saw, and the required list grew. The step's cap went from 12 to
  23 minutes (`ci.yml:1056`), which lets a slow step run longer but passes nothing that was refused.

## Not checked

- G: the new mutations were not run by hand; `--mutate` was not run.
- F: I found no CI run of this head to take T from.
- B: no network trace was made; "no network" rests on reading the code and on the stand-in `gh`. A running server was not tried.
- A: whether another suite goes red for the breaks of CL1-2 and CL1-3.
- The full wave 4 run with every required target, as the brief forbids it.

VERDICT: NOT CONVERGED
