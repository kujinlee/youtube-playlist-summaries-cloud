Reviewed head: d14a2cd4b62960420c87c99a46bd5ab44fb5265b

Round 3, Claude half, alone. Everything below was run in scratch copies outside the repository, with `HOME` inside them.

## Findings

### CL3-1 — MAJOR — `scripts/check-explain-waves.py`, `WAVE3_ALLOW` (through `wave3_world`, `fetch_w3_suite_world`)

**Claim.** The world that `w3-page-suite-world` runs in has no `mkdir`, so two cases of the page's suite that must run
there cannot pass. The target cannot be met by the suite that Task 5 describes.

**What is true.** `WAVE3_ALLOW = (*WAVE2_ALLOW, "cp")` gives a world whose `bin` holds `cp`, `git`, `node`, `python3` and
`sh`. When a project has no `docs` folder, the page's refusal prints `mkdir -p '<w>/tree/docs' && cp …`, and two shipped
cases run that command as printed. I ran the page suite in the instrument's own world (`wave3_world` and `w3_child`,
twice, the same result each time), with the one ADR lookup that ends the suite early made harmless, as the plan's own
measurement did:

- 121 of 127 pass. The plan (Task 5) expects 123: three real-tree cases and "collect: ADRs come from the node's adrs".
- The other two are "explain wave 3 cut K: a missing docs/features.md, or a missing docs/backlog.md, is refused with
  the one command that copies its template…" and "explain wave 3 cut K: with no docs folder the printed command makes
  it…". Each prints the right refusal; the command then makes nothing, and the last build ends `(2, False)`, not
  `(0, True)`.
- Control: the same run with `allow=(*WAVE3_ALLOW, "mkdir")` leaves exactly the plan's four, and 123/123 pass.

**Could the real programs print it?** Yes, this is the shipped suite. The plan says these cases read shipped files only,
so they belong on the must-run list, and the target then reads NOT MET with nothing wrong in the suite. Putting them on
the NOT-RUN list would turn the target green (6 of 127 is under the cap), but C3 allows that only for cases whose point
is a real file of this repository.

**Fix.** Add `mkdir` to `WAVE3_ALLOW`, whose comment already says it is there for the refusal's own command. The
acceptance world is built from the same list, and Task 6 runs this suite in it, so the fix belongs there and not in the
fetch alone. Pin it with a case that runs `mkdir -p <new>/docs && cp …` in a world built by `wave3_world`.

**Caused by an earlier fix?** No. The list is older than this work; Task 1 put the suites in that world. Rounds 1 and 2
did not run the page suite there.

### CL3-2 — MINOR — `scripts/check-explain-waves.py`, `W3_ANSWER[0]` and `_not_run_told`

**Claim.** Two clauses are held by no case.

**What is true.** I removed each condition of the new rules in turn and ran the 30 checker cases. Two edits leave all 30
green:

- `W3_ANSWER[0]` set to `("",)`: the words of a row that wants exit 0 then count on any line. The case about the
  checker's own answer covers exit 1 and 2 only, as its name says.
- `_not_run_told` taking the shortest listed name that fits, not the longest, against its docstring.

**Could the real programs print it?** The first: yes, a cut L that prints `no goal tree` on a line of its own beside the
summary. The rule refuses that today, and `w3-no-goal-tree` would refuse it too. The second: no; it needs two listed
names of which one is the other's start, up to ` — `, and no such pair is planned.

**Fix.** One more broken row in the C2 case (row 1, with `no goal tree` on a line of its own), and one pair of such names
in the C3 case; a mutation for each.

**Caused by an earlier fix?** The first clause came with round 1's fold. I did not trace when the second came.

## Held

**C. Right outputs, stricter rules.**
- A small cut L (skip the two name checks when neither file is there; the sentence on the summary line, or as a last
  `note — ` line after faults; `--goal-tree`; the CI step), run through the real fetches: `w3-no-goal-tree` met,
  `w3-checker-situations` met on all 46 rows, `w3-goal-tree-step` met.
- `check-anchors.py` changed as Task 3 says, in the real world: exit 4, 37 ran, 1 NOT RUN; world and here rules both met.
  (38 cases here; Task 3's two new cases were not written.)
- The page suite through `suite_rc`, with failures in the world printed as NOT RUN: both rules read met on its output
  (121 ran, 6 NOT RUN, because of CL3-1).
- `check-features.py`: the here rule is met on its 132 cases. With this repository's `docs` laid into the world, all 132
  pass there, so no program is missing for that suite as it is for the page's.
- **stdout and stderr.** `fixture_git` prints the NOT RUN lines and their count to stdout. A stand-in suite with the real
  132 and 127 names, run in the world and joined as `_child` joins them, was met with a warning on stderr at the start,
  among the cases, just before the total, and after it: the buffered stdout ends last. Then a warning before every single
  case in turn (259 runs, one over 13 KB of output): all met. Today's three suites print nothing on stderr here.
  A suite that flushed its total and then wrote to stderr would be refused; none does.

**A. Earlier findings.** On the real output of the anchors suite each of these is refused: exit 4 with no count, a count
of 9, two counts; 36/37, 38/38, no total, text after the total; a `✗` line, a `[FAIL]` line; a traceback at the line's
start, set in, or of an exception group; a case printed twice or lost; a NOT RUN with no reason or of another name; a
last line `  ok     case 37/37 passed` (CX2-1); here a `[FAIL]` with 38/39, a NOT RUN line, a count line; `written` one
off in both rules. Rows 2 and 7 with a crash that holds the word are refused, and so is a word on a note line. The step
is refused with `if: false`, `continue-on-error: true`, commented out, with `|| true`, naming one of two files, on a
line for each file, or with a traceback.

**B. Broken outputs still read as met.** I found none that the real programs could print:
- `w3-no-goal-tree` and row 1 accept a `✗` or `[FAIL]` line beside a sound summary at exit 0. `main` returns 1 before
  the summary when it holds a fault, and prints `[FAIL]` only in the self-test.
- Row 2 accepts a second fault about a missing goal-tree file. A checker that printed it would fail row 1, which wants
  exit 0 in the same state.
- The step accepts a refusal that names a file that is still there as well as the one that is gone. A real program could
  print that. C4 (c) asks only that each file that is gone is named, so it is within the spec.

**D. The audit log.** The world's list, less exactly `world/hook/audit.jsonl`, is the same before and after a real run.
`audit.jsonl.x` beside it, and an `audit.jsonl` in the tree, are each named. The case that says "a real wave-3 world"
builds one with `wave3_world` and runs a child in it.

**E. The required targets.** Comparing the top-level definitions at `7f6f0affd` and at this head, the changed ones are the
C1 to C4 rules, `W3Situation`, `suite_seen` and the case function. `_passed`, `suites_fresh_rule` and `step_excused` are
the same text. No required target reads a changed one.

**F. Cases, mutations, numbers.**
- The 35 entries that are new or re-anchored since `7f6f0affd`: each anchor is there once, and each edit turns red the
  case it names (35 of 35, over the 30 checker cases).
- 22 removals of my own, one condition each: 20 go red, the other two are CL3-2.
- The full self-test on an unchanged copy: 402/402, exit 0, which is the docstring's count. The manifest holds 335
  entries and the pin says 335. The growth row says 50 x 30 = 1500 s, and 18 + 31 + 1 = 50.

## Not checked

- The features suite with its cases split as Task 4 describes: my rough version ended early at a read of
  `docs/goal-threads.md`, so its real exit 4 output was replaced by the stand-in with its real names.
- The new cases of Tasks 3 to 5 (N-A1 to N-P2), which are not written; they could print something of their own.
- Task 6's acceptance run, and the other 300 mutations of the manifest.
- `check-fixture-variation.py`, `check-plan-code.py --anchors`, `check-sweep-growth.py` and the eighteen required targets
  were not run by me.

VERDICT: NOT CONVERGED
