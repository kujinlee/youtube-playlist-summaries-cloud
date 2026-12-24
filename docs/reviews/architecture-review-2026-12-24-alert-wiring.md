# Architecture review — `alert_wiring` and the ci.yml case of backlog #1037 (2026-12-24)

**Armed by thrashing**, not by a count: round 1 of the backlog #1037 review added `alert_wiring`; round 2's two
findings were in it; round 3's CL-1 and CL-2 were in it again. Subject: `scripts/sweep-red-alert.py` at `e39d4a2e9`
(branch `fix-1037-alert-outside-ci`), one self-test case and the reader behind it. The refusal in `main` was not
reopened; nothing found here says it is wrong.

**Verdict: REDESIGN, and a small one. Replace the reader with a comparison against a literal copy of the step
(option b).** Every number below was produced by running the candidates on copies in a scratch directory; the
section *Not checked* lists what was not run.

## 1. What the case must protect

**One sentence:** when someone edits the alert step or its job in `.github/workflows/ci.yml`, a red scheduled sweep
must still reach `main` with SWEEP, EVENT, SHA and RUN_URL set, because since backlog #1037 `main` answers a missing
one by filing nothing.

**Whose mistake:** a future editor of ci.yml (a person or an agent), not an attacker. Before backlog #1037 a dropped
value produced a poorer issue; after it, no issue. The case exists to make that edit red in the pull request that
makes it.

**Why the reader thrashed — "can a redesign remove it?": yes.** All five findings of rounds 2 and 3 are one finding:
*a YAML shape that GitHub reads one way and the reader another*. A reader of a YAML subset has an open-ended list of
such shapes. A comparison of text has none, because it reads no YAML. That is a mechanism defect in the sense of
`docs/review-method.md` → *The stop condition*, so another fix round on the reader is not owed.

## 2. The comparison

Corpus: 30 edits of today's ci.yml — the 19 that rounds 1 to 3 named (r1-a..i, r2-a..g, r3-a..c), 5 harmful ones of
my own (x-a..e), 6 harmless ones modelled on what `git log -L` shows this step has actually undergone (h-a..f). The
truth for "harmful" comes from Ruby's YAML parser plus the real `main(env)` run with a fake `gh` first on PATH.

| | reader today | (a) reader + CL-1 fix | **(b) literal, pure text** | (b1) literal over `job_blocks`/`_steps` | (c) run time only | (c2) refusal before the PR branch | (d) Ruby YAML parser |
|---|---|---|---|---|---|---|---|
| Round 1's edits (5 harmful) | all red | all red | all red | all red | 0 seen on the PR; issue lost on the schedule | 2 of 5 red on the PR | all red |
| Round 2's edits (7 harmful) | all red | all red | all red | all red | 0 seen on the PR (2 by an unrelated accident) | 4 of 7 red on the PR | all red |
| r3-a `run:` continued with `--self-test` | **green** | red | red | red | not seen, ever | not seen | red |
| r3-b `run:` continued with a masking `\|\| true` | **green** | red | red | red | not seen | not seen | red |
| r3-c `needs:` continued on a deeper line | **green** | **green** | red | red | n/a (GitHub presumably rejects the file) | n/a | red |
| x-b SHA from an expression empty on the schedule | red | red | red | red | **not seen on the PR**, lost on the schedule | **not seen on the PR** | red |
| x-c the step's `if:` narrowed to pull requests | **green** | **green** | red | red | not seen | not seen | green as I wrote it |
| x-d `continue-on-error: true` on the step | **green** | **green** | red | red | not seen | not seen | red |
| x-e the JOB's `if:` excludes the schedule | green | green | green | green | not seen | not seen | green |
| Harmful edits missed, of 20 | 6 | 4 | **1** (x-e) | 1 | most | most | 2 |
| Harmless edits that go red, of 10 | 2 (step renamed, `needs:` as a block list) | 2 | **10** (every one) | 9 | 0 | 0 | 0 |
| Lines of the script | 744 | about +6 | **726** (−18) | not built | −99 with nothing added | +0, one block moved | adds a Ruby program and a dependency |
| Cases (65 today) | 65 | 66 or more | **61** (−11, +7) | — | 54 | 65, one REVERSED | — |
| Mutations (60 today, 12 on the reader) | 60 | 61 or more | **55** (−12, +7) | — | 48 | 60, one REVERSED | — |
| Green on today's ci.yml | yes | yes | yes | yes | yes | yes | yes |
| Green on PR #797's ci.yml | yes | yes | yes | yes | yes | yes | yes |
| Imports `check-python-pin.py` | yes | yes | **no** | yes | no | no | no |

**Cost on a harmless edit, measured.** `git log -L` on the step: created 2026-11-04, changed three times since
(11-07 the `if:` gained the batch clause; 11-12 a variable added; 11-14 renamed, `if:` and a variable changed), none in
the 40 days since. Two of the three were commits that already edited `sweep-red-alert.py`, and a rename is already a
red self-test today (`step_run_block` finds the step by `STEP_NAME`). The four value lines and the `run:` line have
not changed since creation. The job's `needs:` line has not changed since 2026-10-06. So option (b) asks for a
one-literal update about once every two to three weeks at the historical rate, in a file the same commit usually
touches anyway.

**Option (c), the question asked: does the alert job's own failure reach anyone on a scheduled master run?** Partly,
and late. With a value missing, `main` exits 2 on every scheduled run, so the job is red and the `full-sweep-green`
marker is never published; `scripts/session-state.py` then prints `STALE — last GREEN full sweep N h ago … over 36 h`
at a session start. That is a signal within 36 hours, but its text points at "a red one is its sweep-red issue",
which in this failure does not exist. No issue is opened by anything. And nothing shows on the pull request that
breaks the wiring: `main` returns from its pull-request branch before the refusal. Run time alone also cannot see
r3-a, r3-b, x-c, x-d (the script runs happily, or is skipped). So (c) is a backstop that already exists, not a
replacement.

**Option (c2)** (move the refusal ahead of the pull-request branch) makes a lost `needs:` or SWEEP red on the PR
itself, with no reader at all. It misses x-b and everything about `run:` and `if:`, and it reverses a pinned case
("a PULL REQUEST files nothing, so an empty value is not refused there") and its mutation: measured, 64 of 65. It
changes the refusal, which this review was told not to reopen. Not chosen.

**Option (d).** PyYAML is not installed locally and no script in the repository imports `yaml`. Ruby's parser gave
the truth for this review, but making a self-test depend on Ruby (2.6 locally; the runner's not checked) to guard one
step is not proportionate.

**A fifth shape, seen and not chosen — (e):** read SHA, EVENT and RUN_URL from the variables the runner sets on every
step (`GITHUB_SHA`, `GITHUB_EVENT_NAME`, `GITHUB_SERVER_URL`/`GITHUB_REPOSITORY`/`GITHUB_RUN_ID`) so only SWEEP is
wired. In the run-time simulation it makes x-a and x-b harmless. It rewrites `main`'s inputs and the suite's `step`
helper (the unadapted suite crashes), which is the refusal again. Worth an owner decision only if (b) thrashes.

## 3. The choice: (b), built and run on a copy

`alert_step_drift(text)` returns `None` or a message. It: finds the one non-comment line naming
`sweep-red-alert.py` (any other count is a difference); compares the 11 lines ending there with `ALERT_STEP`, by
equality; refuses a following line indented deeper than the step's first line (a continued command, another key of
the step); finds the job as the nearest line above at depth 2, and requires exactly one `    needs` line in it, equal
to `ALERT_NEEDS`, with no deeper line after it.

**Where the expected text lives:** two literals beside `STEP_NAME` in `scripts/sweep-red-alert.py` —
`ALERT_NEEDS = "    needs: mutation-sweep"` and `ALERT_STEP`, the step's 11 lines with their indentation, whose
first line is built from `STEP_NAME` so the name has one copy.

**What the failure tells an editor.** The case's own name carries the instruction, since a red case prints its name:
*"ci.yml holds the alert step as ALERT_STEP and its job's `needs:` as ALERT_NEEDS — if this is red you edited that
step: check SWEEP, EVENT, SHA and RUN_URL still arrive on a scheduled run, then update ALERT_STEP in
scripts/sweep-red-alert.py to the new lines"*, followed by the difference, e.g.
`line 7: have '          SHA: ${{ github.event.pull_request.head.sha }}', want '          SHA: ${{ github.sha }}'`.

**Deleted:** `alert_wiring` (40 lines), `ALERT_RUN`, `NEEDS_NAME`, `ENV_LINE`, the import of `check-python-pin.py`
from this script, the fixture `_fx`/`wired`, 11 cases (the ci.yml case and the ten `#1037 r1`/`r2` reader cases) and
the 12 mutations that anchor in `alert_wiring`.

**Cases that remain or arrive (61 in all, measured 61/61 on the copy):** the 54 untouched ones, all 11 refusal
mutations and their cases among them, plus seven:

1. ⭐ ci.yml holds the step as `ALERT_STEP` and the `needs:` as `ALERT_NEEDS` (the real file).
2. the literals inside a fixture with other jobs and a comment naming the script: no difference.
3. a change to any ONE line of the step is a difference, each of the 11 in turn.
4. a line removed from the step, or one added inside it.
5. a second line naming the script — before the step AND after it — or none.
6. a line after `run:` that belongs to the step: a continued command, another key.
7. `needs:` removed, another value, a comment after it, continued on a deeper line.

**Mutations (55): the 48 untouched, plus seven, each run by hand on a copy:**

| Mutation | Goes red via case | Measured |
|---|---|---|
| a second line naming the script is not counted (`!= 1` → `< 1`) | 5 | red, but ONLY once case 5 puts the second line AFTER the step; with it before, the mutant survived |
| only the step's last line is compared | 3 | red — and case 4 goes red too |
| the step is compared without its first three lines | 3 | red, case 3 alone |
| a line after `run:` is not looked at | 6 | red |
| any one `needs:` line will do | 7 | red |
| a continued `needs:` is not looked at | 7 | red |
| `needs:` is compared up to a comment | 7 | red |

Do not write "the step is found from the last line naming the script" (`at[0]` → `at[-1]`): it is an equivalent
mutant, measured surviving, because the count is checked first.

**The bound that is left, to state in the docstring:** not the job's `if:` (x-e: no candidate saw it; the 36-hour
STALE line is its only signal); not what GitHub puts in an expression; not a wrapper that runs the script without
naming it; and it is a change detector — an editor can update the literal without doing the check the message asks
for. It also still trusts indentation of two spaces per level in that job.

## 4. Stop condition for the review that follows the change

**Another round is justified only by one of these, shown by running it:**

- an edit of ci.yml that GitHub accepts, after which a red scheduled sweep files no issue, and case 1 stays green —
  other than the four bounds above;
- case 1 red on master's ci.yml or on PR #797's;
- one of the 54 untouched cases or 48 untouched mutations changed in meaning.

**Filed, not folded:** a harmless edit that goes red (that is the design); wording; a bound already stated; anything
about the job's `if:`; the STALE line's misleading "its sweep-red issue" wording (worth its own backlog row).

**If the follow-up review finds a text shape `alert_step_drift` misreads** — a finding of the same kind a third
time — do not patch it. The retreat, decided now: delete cases 2 to 7 and the function, keep only
`"\n".join(ALERT_STEP) in wf` and `ALERT_NEEDS in wf`, state the wider bound, and file the rest. Option (e) then goes
to the owner as an ask.

## Build instructions

1. In `scripts/sweep-red-alert.py`: replace `ALERT_RUN`, `NEEDS_NAME`, `ENV_LINE` with `ALERT_NEEDS` and `ALERT_STEP`;
   replace `alert_wiring` with `alert_step_drift`; replace the block from the comment "backlog #1037: `main` refuses
   an empty value" through the case "a workflow with no alert step RAISES" with the seven cases. A working version
   of all three is in the scratch file named below (`CONST`, `FUNC`, `CASES`); it passes 61/61. Check whether `re` is
   still needed (it is: one `re.match`). Update the module docstring's count and any sentence naming `alert_wiring`.
2. In `scripts/mutations/sweep-red-alert.json`: delete the 12 entries anchored in `alert_wiring`; add the seven
   above. The second one turns two cases red: confirm how the manifest's `expect` treats that before writing it, or
   use only the "without its first three lines" form.
3. Run `--self-test`, `check-plan-code.py --anchors .`, `check-selftest-counts`, the manifest's mutations with
   `--only sweep-red-alert.py`, and `check-sweep-growth.py` (the sweep gets cheaper: five fewer mutations).
4. Do not edit ci.yml. Do not touch `main`.

Scratch (session-local, may be cleared):
`/Users/kujinlee/.claude-tmp/claude-501/s/642214957085/scratchpad/arch1037.vhX3/` — `mkb.py` (the candidate and its
hand mutations), `harness.py` (the 30 edits and every candidate), `mkvariants.py` (options a, c2, e), `linkrun.py`,
`truth.rb`.

## Not checked

- **GitHub itself.** No workflow was run. "GitHub presumably rejects" (r1-a, r2-e, r3-c) and "a removed `needs:`
  gives an empty `needs.mutation-sweep.result`" are from reading, and the run-time columns come from my own small
  evaluator of `${{ }}`.
- Whether a failed scheduled run notifies anyone by email or otherwise; only the `session-state.py` STALE line was
  read.
- The mutation harness: the seven mutations were applied by hand to copies and the suite run; `check-plan-code.py
  --mutate` was not run, and no manifest entry was written. The anchors, the counts check and the sweep-growth check
  were not run on the candidate.
- Options (a) and (c2) were built and their suites run (65/65 and 64/65); (b1) and (d) exist only as harness
  functions; (e) only in the run-time simulation.
- Ruby on the CI runner; `actionlint`.
- The round 1 review halves were grepped, not read in full.
- "About +6 lines" for (a) and the case and mutation counts in columns other than (b) are estimates, not builds.
