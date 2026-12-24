# Backlog #1029, a red suite shows its evidence: round 1 ruling and fold (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: fix-1029
halves:
  codex: ran
  claude: ran
findings:
  - {id: CX-1, severity: Major, aim: deliverable, fix_induced: false, component: selftest-counts, disposition: fixed, summary: "a [FAIL] line after a colour code or a NUL is not recognised, and an earlier one hides the tail"}
  - {id: CX-2, severity: Major, aim: deliverable, fix_induced: false, component: selftest-counts, disposition: fixed, summary: "stdout and stderr are joined mid-line, so a marker at the start of stderr is lost"}
  - {id: CX-3, severity: Major, aim: deliverable, fix_induced: false, component: selftest-counts, disposition: fixed, summary: "no case reads the printed report"}
  - {id: CX-4, severity: Minor, aim: deliverable, fix_induced: false, component: selftest-counts, disposition: refuted, summary: "seven mutations turn more cases red than the one they name; the harness allows that"}
  - {id: CX-5, severity: Minor, aim: deliverable, fix_induced: false, component: selftest-counts, disposition: fixed, summary: "a line is printed without a length limit, PATH included; the limit is added, a redactor is not"}
  - {id: CL-1, severity: Major, aim: deliverable, fix_induced: false, component: selftest-counts, disposition: fixed, summary: "the got/want and traceback lines under a [FAIL] line are dropped"}
  - {id: CL-2, severity: Medium, aim: deliverable, fix_induced: false, component: selftest-counts, disposition: fixed, summary: "three mutants of the printed report and of stderr survive"}
  - {id: CL-3, severity: Medium, aim: deliverable, fix_induced: false, component: selftest-counts, disposition: fixed, summary: "at exit 4 most NOT RUN cases are not shown"}
  - {id: CL-4, severity: Low, aim: deliverable, fix_induced: false, component: selftest-counts, disposition: fixed, summary: "any [FAIL] line hides a later, different cause of death"}
  - {id: CL-5, severity: Low, aim: deliverable, fix_induced: false, component: selftest-counts, disposition: fixed, summary: "15 lines of stderr hide all of stdout"}
  - {id: CL-6, severity: Low, aim: deliverable, fix_induced: false, component: selftest-counts, disposition: fixed, summary: "a line is never cut, so a broken fixture_git isolation could print a whole environment"}
```

Reviewed head: 184d6c0da0c19be268c5a39a884eb304668a49bf (both halves). Folded at e7aa736f4, and at 4f322b72f (a flaw in the fold
itself, found by running it on a real suite).

Codex: NOT CONVERGED, 3 MAJOR, 2 MINOR. Claude: NOT CONVERGED, 1 MAJOR, 2 MEDIUM, 3 LOW. Ten fixed, one refuted (CX-4), none filed.

**One root cause for six of them** (CX-1, CX-2, CL-1, CL-3, CL-4, CL-5): `evidence()` took a recognised `[FAIL]` line as
proof that nothing else mattered. Now the marked lines come first, and a labelled tail of EACH stream always follows.

| Finding | Ruling | What changed | Evidence |
|---|---|---|---|
| CX-1 MAJOR: marker after ANSI or NUL | FIX | e7aa736f4: `printed_lines` removes control sequences and control characters before markers are read, and a carriage return ends a line. | The reviewer's input now lists `[FAIL] fixture demonstration` and `[FAIL] actual failure`. 3 mutations. |
| CX-2 MAJOR: streams joined mid-line | FIX | e7aa736f4: `run_self_test` returns the streams apart, and so does `captured` for the two timeout paths. The count parser had the same join (`1/1 passed` with no newline, then a warning, read as no count): fixed too. | The reviewer's input now shows `[FAIL] actual stderr failure`. 2 mutations. |
| CX-3 MAJOR, CL-2 MEDIUM: the printed report is untested | FIX | e7aa736f4: two cases run real suites (red on both streams, crashed, killed, NOT RUN, green) through `run_self_test`, `check_one`, `audit` and `report`, at 1 and 4 jobs. One reads the ✗ loop, one the ? loop. | CL-2's three mutants are in the manifest, each killed by the case its `expect` names. |
| CX-4 MINOR: seven mutations turn extra cases red | REFUTED | None. | `check-plan-code.py` states the rule: "A mutation may legitimately break several behaviours, so `expect` accepts a LIST — every entry must resolve to exactly one red case". It matches each `expect` entry to one red case NAME, and does not count the other red cases. |
| CX-5 MINOR, CL-6 LOW: no length limit, disclosure | FIX the limit, no redactor | e7aa736f4: each shown line is cut at 2,000 characters and says how many are not shown. The docstring states that nothing is redacted. | The lines come from `fixture_git.py`'s own whole-environment comparison cases. The CI step that runs this check sets no `env:` and no secret, so no secret path was found. A 5,000,000-character line gives a 2,263-character verdict. |
| CL-1 MAJOR: detail lines dropped | FIX | e7aa736f4: the deeper-indented lines after a marked line are shown, at most 16 per case and 120 together. A longer detail keeps both ends, since a traceback names its exception last. 4f322b72f: a passing case's line ends the detail. | Real suites, below. 8 mutations. |
| CL-3 MEDIUM: NOT RUN cases not shown | FIX | e7aa736f4: at exit 4, `NOT RUN:` lines are marked lines. The fixture prints more `ok` lines than the tail holds. | Real suite, below. 2 mutations. |
| CL-4 LOW: a `[FAIL]` line hides the cause of death | FIX | e7aa736f4: the tail always follows. | The reviewer's input (`[FAIL] a demo`, an error line, `os._exit(3)`) now shows the error line. |
| CL-5 LOW: stderr crowds out stdout | FIX | e7aa736f4: one labelled tail per stream. | 30 lines on stderr no longer hide the one line on stdout. |

## The reviewers' real-suite inputs, rerun on a clone

- `regen-pages.py` with `raise RuntimeError("planted RV1029 cause")` between two cases: the report shows `after case: …`,
  the traceback and `RuntimeError: planted RV1029 cause` under its ✗ line.
- `check-goal-status.py` with one wrong expected value: `[FAIL] armed: every anchored node`, then its `got:` and `want:`.
- `gen-backlog-page.py` with `docs/marketplace/components.json` moved away (a real exit 4): 40 `NOT RUN:` lines, then
  `… 50 more` (90 in all). At e7aa736f4 this showed `ok` lines as detail; that is what 4f322b72f fixes.

## Re-bound mutations

Thirteen older entries lost their anchor to the new signatures and were re-anchored with their intent unchanged, except one:
"another marker's lines hide the tail" is now "marked lines hide the tail", the wider rule. All are killed by their named cases.

## Gates (at 4f322b72f)

- `check-selftest-counts.py --self-test`: 125/125 (112 before the fold).
- Mutations: 94 → 115. All 37 of #1029's and the re-anchored #487 one are killed by the case each names, on archive copies
  beside an unmutated control at 125/125. The full `--mutate` was not run (house rule: CI runs it).
- `check-plan-code.py --anchors .` OK (9879 entries).
- `check-sweep-growth.py --base origin/master`: this branch's row is raised from 196 s to 452 s.

## Thrashing

This is the first round, so no finding came from an earlier fold. NOT CHECKED: how GitHub renders an indented `::error::` line
that a red suite printed.
