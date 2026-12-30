# Architecture review: two components of the explain wave 4 plan

Reviewed head: e98fd776a64285d2d8e6785098df2b493b2aa136

The plan is `docs/superpowers/plans/2026-12-29-explain-plugin-wave-4.md`. Its text at this head is that of
`68d93101d` (`git diff --stat 68d93101d HEAD` names four review files and no plan). Armed by thrashing: the
coordinator's round 3 ruling. Read first: `CONTEXT.md` (canon, recital, soundness check), ADR-0014, and
`docs/review-method.md`, *The arming condition — full account*. No ADR is argued with here. Numbers of hours below
are ARGUED, as the plan's own are; none is measured.

## 1. One design failing, or slips of a long text?

**Component I (the instrument tasks): one design failing.** The plan reuses two functions of wave 3 by name, and
their bodies name wave 3 in more places than any round listed. Round 2 gave four parameters and three places
marked READ. Round 3 found two more (the exit code that is dropped; the six suites). Reading the bodies gives
eleven, quoted from `scripts/check-explain-waves.py`:

| Place | Names wave 3 by |
|---|---|
| `w3_mutations_rule` (3888) | `WAVE3_CUTS`; `f"explain wave 3 cut {cut}:"`; `f"explain wave 3 {k}:"`; `items` P1 to P8, C1 to C4; `W3_INSTRUMENT`; `_cut_groups` (`W3_TRAY_PAIR`) |
| `fetch_w3_mutations` (3937) | `WAVE3_BASE_COUNTS`; `W3_CHECKERS`; `W3_OK_LINE`; `w3_suite_run(ctx, rel, run)[1]`, which keeps the output and drops the exit code |
| `need_base` (3730), called by the fetch | its message: `wave 3 is compared with it`. No round named this one |

A parameter for each is a second function written inside the first. The same failing holds for the record:
"`accept_wave3` as the pattern" names a function with another input (a live run in a world; it reads no record).

**Component II (the default branch): one design failing.** The plan holds a list of readers, written by hand, and
says the list is complete. The table has nine rows. The code has 29 text literals that hold the word `master`
above the suite of `scripts/goal-tree.py`, in 18 functions and constants. Round 3 found four the table lacks. This
review found five more, in neither the table nor a review: line 1033 (`the fetch failed, so origin/master was
not brought up to date`), 1615 (`master commit`), 1925 (`not yet on master`), 2616 (`origin/master's asks NOT
READ`) and 2619 (the source label `on master`). Each is a word a person on a `main` project would read, which spec
P4 (e) forbids. A fourth hand list would be short again.

## 2. Component I

Signatures and callers today (`grep -n '<name>(' scripts/check-explain-waves.py`):

- `w3_mutations_rule(obs, cuts=None)`: the target at 4877; the suite at 9337, 10055, 10056.
- `fetch_w3_mutations(ctx, present=wave3_base_present, cuts=None, bases=(WAVE3_BASE, WAVE3_CHECKERS_BASE),
  run=run_child)`: the target at 4877; the suite at 9333, 9396, 9401, 10049, 10077.
- `w3_suite_run(ctx, script, run=run_child) -> tuple`: 3957 (the fetch) and 4810.
- `wave3_suites(ctx, run=run_child) -> dict`: 3749 and the target at 4874. It runs all six suites of wave 3.
- `wave3_base_present(src: Path, commit: str) -> bool`: `git cat-file -e <commit>^{commit}`. It names no wave
  and answers for any commit, so the plan's NOT READ about `WAVE4_BASE` is settled: it can be used as it is.
- `accept_main(argv, wave: Wave) -> int`: called from `main` (961). It calls `wave.accept(world, port, judged)`
  and turns any exception into `CANNOT RUN: <class>: <message>`, exit 2.
- `Wave(subset, targets, tree, accept)`: four fields, none with a default. Built at 4984 to 4986 and four times
  in the suite.

Four entries of the instrument's list are anchored inside the three functions the plan edits (one in the rule, two
in the fetch, one in `w3_suite_run`; counted by matching each entry's first text against each function's body).

| Option | What it edits | Hours against the plan | Entries | Risk |
|---|---|---|---|---|
| (a) the plan with round 3's repairs | six parameters (`passed` with the exit code, the suites to run), `need_base`'s message, four bound entries, ten call sites of wave 3 kept equal | Task 13 +0.55, Task 14a +0.35 | 4, or 5 | each fold has found one more name; three are left that take no parameter today |
| (b) a rule of wave 4's own | about 40 new lines; no line of wave 3 | Task 13 −0.10 | 3 | two rules for one kind of question; they share the helpers, so the parts that can drift are the prefix and the length rule, each held by a case |
| (c) the names lifted into `Wave` | `Wave` gets new fields; all seven places that build one; the two functions; their bound entries | Task 13 +1.0 | 4 | the widest edit of code that has merged and is accepted |

**(b) is smaller and safer, and it needs less than the plan thought.** Wave 3's rule asks that the named case
"was printed as passed". The spec's P8 (d) does not ask that. It asks three things: each list is longer; the pins
agree; CI's mutation sweep and `check-sweep-growth.py` pass on the pull request. The sweep already holds more
than "passed": `scripts/check-plan-code.py` counts a mutation only when the suite goes red through the exact case
the entry names (`unnamed = [(w, [f for f in fails if w == f]) for w in wants]`), so a name that is no case, or a
case that does not guard the edit, fails the pull request. That the case passes unmutated is `w4-suites-here`
(exit 0 of each suite). So wave 4's rule runs no suite and needs no `passed`. CL3-4 has nothing left to repair,
and point 7 (the suite of `goal-tree.py` prints no passed case) stops mattering to this plan.

Run for this review: a 24-line rule over seven hand-built observations, with `without_their_own` and `_few`
taken from the instrument. Whole: MET. An entry turned round with none added: `goal-tree.py: 11 mutations, not
the base's 10 and 2 more`. One entry for two cuts, another prefix, a name that is no text of the script, a base
that holds the prefix, a pin that disagrees: each NOT MET for its own reason.

**The record.** The spec names it once, in part J's list: "the acceptance record". It does not ask that a program
reads it. Round 1's CX-8 asked that something observes CI's runs, and the fold answered with a parser that no
check calls. What each demand of the record needs, and who checks it:

| Demand | Checked by | A program? |
|---|---|---|
| every target MET | pin W4-2 in CI, on the pull request of Task 13 | yes, today |
| lists longer, pins agree | `w4-mutations-grew`, in that same run | yes |
| CI's sweep and the growth check passed on each pull request | CI on each pull request; `check-merge-ready.py` refuses a merge with a failing check (its case `a failing check is NOT READY`) | yes, at each merge |
| the record says what those runs said | the reviewer of Task 14b's pull request, against CI's pages | a person |
| hours | a person | no |

The record is a recital of results whose canon is CI. A parser of the recital checks its form, not its truth.
The least is: no parser; the record follows the section of wave 3's record; a person reads it. `WAVES[4].accept`
is a three-line refusal, so `--wave 4 --acceptance` says CANNOT RUN and names the record.

**A question for the owner (the plan does not wait for it):** do you want a program to read the record? The spec
does not ask it. If yes, it costs what Task 14a costs today plus a way to call it (a `--record <file>` argument
and a step in Task 14b): about 1.0 hour, one entry, 27 sweep seconds.

## 3. Component II

The search, run for this review (a syntax-tree walk; text literals outside docstrings that match `\bmaster\b`):

| File | Whole file | Outside the suite | Where |
|---|---|---|---|
| `scripts/goal-tree.py` | 182 | 29 | lines 774, 1016, 1019, 1033, 1070 to 1081 (5), 1615, 1925, 2163, 2418, 2424, 2614 to 2642 (4), 3137, 3160, 3177, 3779 to 3790 (3), 5536, 5537, 6219, 6607, 6668 |
| `scripts/session-state.py` | 15 | 9 | `thread_handoff` 5; `render` 2 and `green_sweep_status` 2 (the nightly sweep, ours alone) |

`grep -c master` gives 89 and 18 lines, as spec [F19] says; most are comments. Two readers hold no literal of
their own and compare a text: `_blocker` (790, `detail.endswith(NOT_ON_MASTER)`) and `story` (5536, `c[20:]`,
the length of `declared on master: `).

| Design | Makes impossible | New edge | Lines |
|---|---|---|---|
| A. One value: `src["branch"]`, set once by each of the three entry points; copied into the snapshot; every text and git argument built from it | CL3-3 (each call has one stated input); round 2's CX2-4 and CX2-5 (an entry point that never asked) | the snapshot gets a key. `fingerprint` reads every key but `at` and `head`, so the key is written only when the branch is not `master`, and a snapshot without it is read as `master`. That keeps this repository's log and page byte for byte, and reads every older log | about 45 in `goal-tree.py`, 6 in `session-state.py` |
| B. A read by structure, not by a fixed length | the half of CL3-2 about `c[20:]`: `story` splits the line at its first `: ` (a branch name cannot hold a colon) | none found; on `master` the same bytes | 2 |
| C. A suite case that refuses the literal | CL3-2 whole and its class: a reader that is not on a list, in this plan or after it. It is a soundness check in `CONTEXT.md`'s sense: every match is accounted for | a kept literal needs a line in the case's list with its reason; a list entry that matches nothing must fail too, or the list rots | about 30, once, used by both suites |

A alone still leaves a hand list. C alone would pass with a second lookup written beside the first. A, B and C
together need no list in the plan: the list is the output of a command, and the case holds it empty.

`_blocker` needs no new field: the writer (`_pr_state`) and the reader both have `src`, so both call the same
function of the branch. A new field would be a second copy of what `merged_by_pr` already says.

## 4. Cost

| | Hours | Entries | Sweep seconds |
|---|---|---|---|
| The plan today | 19.20 | 51 | 959 |
| Component I: rule (b) | −0.10 | 0 | 0 |
| Component I: no record parser (Task 14a goes; its refusal moves to Task 3) | −0.50 | −1 | −27 |
| Component II: A, B, C | +0.60 (nine more places than the table priced, less the hand table) | 0 (one entry of five is swapped for the case's own) | 0 |
| After | 19.20 | 50 | 932 |

The hours do not fall, because Task 8 was priced on nine rows and there are 29 places. Option (a) would add about
0.9 hour and one or two entries. The fit has 5 s to spare; this change gives 27 s back and asks for none.

## 5. Decision

- **Component I: CHANGE.** Rule (b); delete the record parser. Answers CL3-1 and CL3-4.
- **Component II: CHANGE.** A, B and C in place of the table. Answers CL3-2 and CL3-3.
- **CL3-5:** an unrelated slip of a long text; the anchor is given with its next line. Tasks 3 and 4 beyond
  the value of `WAVES[4]` were not reviewed.

### Replacement text for the plan

**R1. Task 3, *Produces*.** After "`WAVES[4]`" add:

> `WAVES[4]` is `Wave(WAVE4_SUBSET, tuple(WAVE4_TARGETS), functools.partial(wave_tree, 4), no_acceptance_run)`.
> `no_acceptance_run(world_dir, port, judged)` raises `NotRun("wave 4 has no acceptance run: every target runs in
> CI under pin W4-2, and the record is docs/marketplace/wave-4-acceptance.md")`. `accept_main` prints that as
> `CANNOT RUN`, exit 2 (READ: its one outer seam). One suite case holds the exit code and the record's path.

**R2. Task 6.** In the entry's sentence, "`with bound_pending(EVERY_ROW):` becomes" is replaced by:

> the two lines `with bound_pending(EVERY_ROW):` and `rows = _parsed(text, unread)`, given together as the
> anchor (the first line alone matches twice in `scripts/backlog_status.py`, the two together once), become

The row of *Measured for this plan* that quotes the same edit takes the same words.

**R3. Task 8.** The bullet "Produces, in `goal-tree.py`, a function of the branch for each constant…", its table
of nine rows, and the paragraph after it down to "…marks that line and its reason." go. In their place:

> - Produces, in `goal-tree.py`: **one value.** `src["branch"]` is the name `default_branch` gave, or `None` when
>   the lookup failed. Three entry points set it, each once: `collect` (a build), `landed_report` (`--landed`,
>   bound 10 s), and `main` for a print with no build (bound 10 s). No function below them asks git for it. Every
>   git argument and every word that says `master` today is built from that value by the function that holds it
>   today: a function that has `src` reads it there; `behind_master`, `behind_ff`, `ask_copies`,
>   `read_merged_log` and `merged_log_reach` take it as a parameter; `behind_line` with no `src` takes the name
>   from `main`. `_blocker` compares with the same function of the branch that `_pr_state` writes with.
> - Produces: **the snapshot's key.** `derive` writes `"branch"` into the snapshot only when it is not `master`;
>   a snapshot without the key is read as `master` (every snapshot logged before this cut). `render_page`,
>   `_since_merge` and `changes` read it from the snapshot they already hold. `story` reads a change line by its
>   first `: ` and no longer by a length. In this repository no snapshot gets the key, so the log, the fingerprint
>   and the page are today's, byte for byte.
> - Produces: **the list of readers is the output of a command, not a table here.** `branch_literals(path)` in
>   `session-state.py` walks the syntax tree and gives each text literal, outside docstrings and outside the
>   suite's functions, that matches `\bmaster\b`. At `68d93101d` it gives 29 for `goal-tree.py` and 9 for
>   `session-state.py`. After this task it gives only the kept ones, each named in the case with its reason: the
>   snapshot's default; the refusal of the plain command where a runner is registered, and the help text beside
>   it (ours alone); in `session-state.py` the four literals of the nightly sweep (ours alone, cut 8).

In "How a failed lookup travels", after "…`errors["merged"]` is the lookup's sentence with the repair." add:

> In that case `src["branch"]` is `None`, and three calls have this input. `behind_master` is not called: the
> distance is `(None, <the lookup's sentence>)`, so `behind_line` says NOT READ with the repair. `behind_ff` is
> not called and its answer is `None`, its own word for not known. `ask_copies` is called with no branch: it adds
> `origin's default branch's asks NOT READ (<the lookup's sentence>)`, skips `refs/remotes/origin/HEAD` alone,
> and reads every branch tip as not merged, which is what it does today when `origin/master` cannot be parsed.

Two rows are added to the table of cases, and the row "every git argument names the branch" stays:

> | `explain wave 4 cut 5: no reader holds the literal` | `branch_literals` over each script at this tree; then over a hand-built source that holds `master` in an f-string, in a docstring and in a comment; then with one kept line that matches nothing | only the kept lines; then the f-string alone; then a refusal that names the line | the same | a reader not found by hand keeps the word |
> | `explain wave 4 cut 5: a failed lookup with a working fetch` | `collect` over a stand-in whose lookup fails and whose fetch works | the three inputs above; no call of `behind_master` or `behind_ff`; no traceback | n/a | a call gets a guess |

The first step "Enumerate first: …in a table in the pull request." becomes:

> - [ ] Write `branch_literals` and its case first, with every line it finds today in the kept list; the case is
>   green. Each later edit takes a line out of the list. The pull request quotes the list that is left.

In the step *Entries*, "one for each of the five functions" becomes "one for each of four git arguments; the
case's kept list read as accepting every line". The counts stay 9, 4 and 1.

**R4. Task 13.** In *Consumes*, "`w3_mutations_rule` and `fetch_w3_mutations`, the rule and the fetch of
`w3-mutations-grew`, reused and not written again;" becomes "`without_their_own`, `expect_names`, `_w3_manifest`,
`_few` and `wave3_base_present`, which name no wave;". The two bullets "Produces: four parameters…" and
"Produces: `passed` for the six scripts…" go. In their place:

> - Produces: `w4_mutations_rule(obs, cuts=WAVE4_CUTS)` and `fetch_w4_mutations(ctx, present=wave3_base_present)`,
>   wave 4's own, about 40 lines. No line of wave 3's rule, fetch or cases is edited. The fetch reads, for each
>   script a cut names: its list at this tree and at `WAVE4_BASE`, the script's text at both, and the pin file. A
>   base that is absent is NOT RUN with wave 4's own sentence. It runs no suite. The rule is NOT MET when a pair
>   of a cut and a script has no entry that the base's list lacks and whose `expect` begins `explain wave 4 cut
>   <n>:`; or that name is not in the script's text; or the base's script holds the prefix; or two pairs have one
>   entry between them; or a list is not longer than the base's by the number of cuts that edit the script; or the
>   pin file disagrees. What it does not ask, and who does: that the case passes is `w4-suites-here`; that the
>   edit turns exactly that case red is CI's mutation sweep on the cut's pull request (P8 (d), last clause).

In the table, the row `w4-mutations-grew` takes that rule in place of "wave 3's rule, whole", and "each suite's
passed cases" leaves its *Observes*. In the suite cases, "a new entry whose case is not among the passed cases"
becomes "a new entry whose name is not in the script's text", and "With `wave=3`… are not edited." goes. The first
step becomes "Write the rule and the fetch with their cases." The third entry becomes "the length rule (a list
no longer than the base's is refused)". In **FAILS IF**, "or on a case that did not pass" becomes "or on a name
that is no text of the script".

**R5. Task 14a goes whole**, with its rows in the slice map, the price table (0.65 h, one entry, 27 s) and the
rounds table, and `accept_wave4` in the closing list of names. Totals: 19.20 h, 50 entries, 932 s (R3 adds 0.60
to Task 8, R4 takes 0.10 from Task 13, this takes 0.50; 0.15 of Task 14a moves to Task 3 for R1).

**R6. Task 14b.** "`accept_wave4` (Task 14a), merged; CI's runs on the pull request of Task 14a" becomes "CI's
runs on the pull request of Task 13". "Tasks 1 to 14a… Task 14a's among them" becomes "Tasks 1 to 13". "The record
is read by `accept_wave4` in this pull request's own checks and by a person." becomes:

> The record is a recital of CI's results and no program reads it. Its P8 (d) section has the form of *The
> mutation sweep (C3 (f))* in wave 3's record: one line for each pull request, with the run's id, its conclusion,
> its commit, and each list's length at `WAVE4_BASE` and at the merge. The reviewer of this pull request opens
> two of those runs on CI's pages and says which. What makes the lines true is checked earlier, by a program:
> pin W4-2 on Task 13's pull request, and `check-merge-ready.py` at each merge, which refuses a failing check.

The step "Run `accept_wave4` over the record and quote its line." goes. The rows of *Every done item* and of the
transitional table that name `accept_wave4` say "the acceptance record, read by a person (Task 14b)".

## Not checked

- No suite was run and no cut was built: the hours are argued. The 29 and the 9 are measured at this head.
- Whether the page embeds a snapshot's keys elsewhere than `fingerprint` reads them. Writing the key only when
  the branch is not `master` makes the answer not matter here.
- The help text of `goal-tree.py` (6607) is kept as ours; whether a `main` project should see other words there
  is not a demand of P4 (e) as written, and was not asked of the owner.
- That the mutation sweep and the growth check are required checks on GitHub was not read (no network). The
  claim rests on `check-merge-ready.py` and the house rule to merge when it says READY.

DECISION: CHANGE
