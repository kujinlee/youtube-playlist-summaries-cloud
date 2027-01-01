Reviewed head: 3f54de8439201e491d35e2c9357e8210f5a9642a

# explain-w5-plan, round 1, Claude half

Subject: `docs/superpowers/plans/2027-01-01-explain-plugin-wave-5.md`. Trials ran on 2027-01-01 in a scratch copy made with
`git archive HEAD`, with a scratch home. Worlds were made with the instrument's own `wave4_world` plus
`scripts/gen-goals-page.py` and the smallest data file of the spec.

## Findings

### CL1-1 · MAJOR · claims B, E, F, H, J · Measured "not run" (e); word W6; Task 3, case "generator suite, W6" and first step

**Claim.** `anchor_claims` in `scripts/check-anchors.py` finds each form of R10's nearly right header.

**What is true.** It finds one of the two. Its pattern `ANCHOR_CLAIM` requires backticks: `\*\*Anchor:\*\*\s*`([^`]+)``. Run:

```
no backticks          claims=[]                            goals.parse_header=None
no ADR part           claims=[('welcome-screen', False)]   goals.parse_header=None
no backticks, no ADR  claims=[]                            goals.parse_header=None
```

So the W6 case "a header with no backticks … in the build output and the page's list" cannot pass with the reader the plan
names. *Global Constraints* forbids a second reader. The stop rule of Task 3's first step is "If it finds **neither** form,
stop"; it finds one, so the rule does not fire and the builder has to guess. G6 row R10 asks for both forms.
`w5-missing-input-R10` is "one entry a row" and does not say that both forms are observed, so a build that names only the
`ADR:` form could read MET there.

**Smallest fix.** Decide it in the plan: widen `ANCHOR_CLAIM` in its owner, `scripts/check-anchors.py` (then that script, its
list, and `W3_SUITE_LISTS` if a case is added, join Task 3's Files, and the effect on the gate over this repository's documents
is measured first). Say that R10 is observed in both forms.

### CL1-2 · MAJOR · claims B, J · Task 1, step 4, and the Interfaces line for `written_by_run` (a start-state finding)

**Claim.** `written_by_run(path, run)` "puts nothing or a marked file at `path` (the start state), runs"; `w4_page_run` is made
to use it; the targets of waves 2 to 4 still read MET, shown by "their rules' suite cases".

**What is true.** `w4_page_run` is also called on a project whose page was built before, and `w4_row_rule` requires that page to
be the first build's, byte for byte. I replaced the start state inside `w4_page_run` and ran the first row of `W4_ROWS`:

```
as is  : True,  "rc 2 twice, with the row's words; …"
marked : False, "with no page: a page was there before the run; after a snapshot: the page before the run is not the first build's"
nothing: False, "after a snapshot: the page before the run is not the first build's"
```

Either start state turns wave 4's `w4-missing-input-*` rows NOT MET. The check the step names cannot see it: those suite cases
judge observations written by hand and never call `w4_page_run`. Only W4-2 in CI would go red. The judgement "this run wrote
the page" also has an owner already, `_page_age_faults`.

**Smallest fix.** Leave `w4_page_run` alone. Let `written_by_run` serve `fetch_under_root` and wave 5, and share only the
judgement (`_page_age_faults`). Otherwise give the helper a third start state, "as it is". Name the real targets
(`w2-page-under-project-root`, one `w4-missing-input-*`, `w4-main-page`) as what the step runs.

### CL1-3 · MAJOR · claim A · Task 3, target `w5-page-words`

**Claim.** The target shows G4.

**What is true.** G4 FAILS IF the page holds "the count "716", **or any count of files that was not counted in the world**". The
target's Expected cell and its NOT MET list hold "716", an ADR number, a record path and "Enforced by"; no case holds another
count. A build that replaces "716" with another fixed number, such as "over 700 files", meets every target. Task 3's own
FAILS IF names the clause ("the page names a count that the run did not make"), but nothing observes it.

**Smallest fix.** Have the rule compare each count in the footer and the standfirst with the one the instrument counts in the
world (bare and used 1), and add the NOT MET case "a page with another fixed count".

### CL1-4 · MAJOR · claim A · done-item table, "G8, the file written with the variable unset" → `w5-print-out`

**Claim.** `w5-print-out` shows that the plain command here writes the same file as before with `EXPLAINER_SERVE_ROOT` unset.

**What is true.** Its input is `--print-out`, which writes nothing; it compares a printed path. No row of the plan runs the
plain command with the variable unset and looks at the file: `w5-plain-builds` runs with a page root, and `w5-here-unchanged`
builds "into one full page root". A generator whose `--print-out` is right and whose build writes elsewhere when the variable
is unset meets every target. Task 2's FAILS IF names this failure with no case behind it.

**Smallest fix.** Add to `w5-print-out`, or to `w5-here-unchanged`, one run of the plain command with the variable unset and a
scratch home: the file written is the path `--print-out` named, and no other file is new.

### CL1-5 · MINOR · claims A, C · Task 2, step 2 against its case "a compose that fails"

The step says to build "the private folder and `_seed_retry` as the features page has them", and Interfaces names that page's
`write_page` as "the model to follow". The case demands "no `goals.html` and no fragment where there was none; an earlier one
byte for byte". The model does the opposite. With a composer that fails and no page there, `write_page` of
`scripts/gen-features-page.py` left `features.html` (the bare fragment, no question box) and reported no failure; an earlier
page with no tray was overwritten. The case is clear enough to decide it, hence Minor.
**Fix.** Say where the goals page departs from the model: a failed compose writes nothing and exits other than 0.

### CL1-6 · MINOR · claims A, F · Measured "not run" (d); Task 3, case W7; spec §9 CX4-4

Each number is shown once, as the plan says, but not always with its newest commit. One pair, `(#7)` on a February commit to
spec and plan and on a March commit to the plan only: the card shows "PR #7 · 2026-02-01", the older one. `thread_prs` keeps
the first document's record (`merged.setdefault`), and the spec comes first. Within one document the newest is kept. The case
"one with two commits of one number" passes on today's code if both commits touch one document, and no task says the code is
wrong here. **Fix.** Write the case with the newer commit touching the plan only, and name `thread_prs` in Task 3.

### CL1-7 · MINOR · claim J · Task 2, step 5: "the diff must be empty in this task"

It cannot be. The same generator run twice a minute apart on one commit gave 2 changed lines: the chrome line holds the build
time, and across a commit it holds the sha too. Spec G8 allows that line. **Fix.** "empty but for the line that names the
commit and the build time". Say also that the generator before the change needs `--out`, since it does not use the page root.

### CL1-8 · MINOR · claims B, J · Task 1, `wave5_world` "on `wave4_world`"

`wave4_world` passes a literal `4` to `new_project`, so a world built on it holds wave 4's subset, without the goals
generator; and it commits everything in `files`, while the spec's smallest data file is "not committed". The plan does not say
which gives way. If the generator is added by hand, as I did in my trial, the worlds no longer show that the subset
`explain-wave-5` is enough. **Fix.** Say that `wave4_world` gains a `wave` parameter, and that the data file is written after
the commit.

### CL1-9 · MINOR · claim A · NOT MET lists shorter than their done items

*A target rule, and its cases* says each task's table lists every clause broken alone. Missing: for `w5-plain-builds`, a second
card for one node and a card for no node (G2 says "exactly one"); for `w5-conventions`, the words of W6 changed (R10; only W5
is listed); for `w5-smallest-data-file` and `w5-print-out`, any NOT MET case at all. **Fix.** Add them.

### CL1-10 · MINOR · claim C · Task 1, step 1 against its FAILS IF

The step orders a new column in spec §9 and a changed `main` row in spec §5. The FAILS IF fails the task if "any sentence
outside the six corrections changes". Both cannot hold. **Fix.** Except those two places in the FAILS IF.

## Held

- **A.** G1, G3b, G5, G6 apart from R10, and G7 each have a target or case for their clauses, apart from the findings above.
- **B.** `python3 scripts/check-plan-task-order.py` on the plan: 7 tasks produce, 7 consume, no forward references.
- **C.** The sums hold: 996 minutes, 62 entries (30, 29, 2, 1), 999 s. M13's counts and growth-file length are the files'.
- **D.** The three page roots, both start states, R13's single one, the smallest data file, used 1 and used 2 are each in the
  target the done-item table names.
- **E.** Re-run with the plan's result: M1, M2 (plain and `--out`), M3, M4, M5 (four and four links), M8's words, M9, M10 (here
  118/118; smallest data file `shown (1) exceeds total (0)`), M14. Carried rows run in a world with documents: R10 in both
  forms (the plan is off the page, "1 more … declare no anchor"), R11 ("no status declared"), R5 (exit 1, names slug and
  document). All agree.
- **F.** Server, variable unset, scratch home, free port: `/goals` answered 200 with the same 133135 characters before and after
  `goals` joined `SERVED_ROOT_PAGES`; `generated_page('goals')` is `<home>/explainers/goals.html`. Task 2's first step does not
  stop. Task 3's first step: CL1-1. Pull request numbers once: yes, with CL1-6.
- **G.** The plan's entries were added task by task in the scratch copy, as distinct entries. `sweep-costs.py --fit` exits 0
  after every task; the "other" line goes 4032, 4038, 4042, 4042, 4042, 4051, 4051 s against 4080 s. So the plan does not stop
  part-way at these numbers, and 29 s are left. `check-sweep-growth.py` asks for a row of 998 s in all. *Points reported*,
  point 2, can now carry this result. It holds for today's `master`; other branches' entries use the same room.
- **H.** With a lazy load of `gen-features-page.py` added to the generator in the scratch copy, the closure of the 25 components
  prints "0 gaps" and `pages_beside` is reached; the features page does not load the goals generator, so there is no cycle.
  The generator's `_seed_retry` is a call to `brief-compose.seed_retry`, not a second rule.
- **I.** The three points are open, apart from the part of point 2 answered under G. No choice in the table changes what the
  spec promises.
- **J.** Apart from CL1-1, CL1-2, CL1-7 and CL1-8, I found no sentence where a builder must guess.

## Not checked

- **A.** No target was built, so each rule was judged by its table only.
- **B.** Of the older targets, one wave 4 row was run with the changed helper; `w2-page-under-project-root` was not.
- **E.** M6, M7, M11's refusal for the absent conventions page, and M10 in bare were not run again. M12, M15 and M16 were read
  in part. Spec rows T12, T19 and T24 were not run.
- **F.** The server trial was done in a scratch copy with one commit, not in this checkout.
- **G.** Real entries may be priced or packed otherwise; no mutation was run.
- **H.** The unshipped runner's suite was not run with the plan's change.
- **I.** Git older than 2.47: none here, as the plan says.

VERDICT: NOT CONVERGED
