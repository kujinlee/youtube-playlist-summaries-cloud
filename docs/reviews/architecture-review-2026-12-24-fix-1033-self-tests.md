# Architecture review (Phase 6): the self-tests of `check-selftest-counts` output safety (backlog #1033; branch `fix-1033-report-gaps`)

## Verdict

**KEEP the script's output handling. Change the shape of the site cases, and only that.** No production line
changes. The two fix-caused findings are different in kind: one is a sentence, which no redesign removes; the
other (CL-3) is one member of a class that the fold as ruled would leave open at four other sites. One hostile
sample, defined once and used by every site case, closes the class for less code than "a case each".

Read at HEAD `8c13ef951` (round 3 ruling). Nothing in `scripts/` was edited; every run was on a scratch copy of
the one script, with a green control (127/127).

`python3 scripts/check-review-decision.py --subject fix-1033` (exit 1):

```
ARCHITECTURE_REVIEW — thrashing: 'self-tests' carried fix-induced findings in r2 and r3
  scope-rank: NO LEAD — 2 components tied at 3 appearance(s)   tied: self-tests, suite-evidence
```

Both tied components were examined.

| Question | Answer |
|---|---|
| 1. Thrashing with a cause in the design? | **Not in the script. Yes, a small one, in the self-test.** See the two findings below. |
| 2. Can a redesign remove it? | Round 2's CX-2: **no**. Round 3's CL-3: **yes**, a redesign of the cases, not of the output. |
| 3. Would ONE output function remove the class for less code? | **No.** It changes the report's format and still needs a guard against a bare `print` (Finding 3). |
| 4. Does one hand-written case per site invite CL-3? | **Yes, measured: 12 of 27 half-broken sanitisers stay green** (Finding 2). |

## Finding 1: CX-2 (round 2) is a sentence that outlived a decision

The comment said only a timed-out suite's output keeps a carriage return; round 1 made a finished suite keep
them too. `docs/review-method.md` (*Can a redesign remove it?*) names this kind as not a mechanism defect: "a
sentence that outlived the decision it described". It is corrected at this head; round 3 found no other.

## Finding 2: CL-3 (round 3) is one of five, and the cause is how the site cases pick their input

`neutral` does three things: it reads a lone carriage return as a line end, it puts the bar at the start of
every line after the first, and it breaks `##[`. Nine places call it. Each has its own case, and each case's
input was chosen by hand, so each proves the clauses its input happens to hold.

Measured: at each of the nine call sites `neutral` was replaced by a version that keeps only part of it, and
the whole self-test was run (27 runs, about 14 s each).

| Replacement at the site | Sites where all 127 cases stay green |
|---|---|
| breaks `##[` only (no bar, no line ends) | **5 of 9**: heartbeat, population line, node line, "nothing to check" (CL-3), "verified" line |
| bar only (does not break `##[`) | 0 of 9 |
| bar and `##[`, but a lone carriage return is not a line end | **7 of 9**: the five above, the crashed-check line, `cannot_run` |

The cause is visible in the cases: four use a name like `##[error]a.py`, with no line end in it, and the round
2 case copied that form (`HEAD^{/##[error]}`). The manifest's entries for these sites delete `neutral` whole,
so none sees a half. One more case for CL-3 fixes one row of five and leaves the next reviewer four more of the
same finding, so the rule was right to fire, even though the code is right at every site today.

## Finding 3: one output function is the wrong cure

The idea was tested by reading and by running `neutral` on its own output.

- `neutral` cannot simply be moved to the point of printing. `evidence` joins its own lines with a line end
  and an indent, and those lines carry no bar on purpose: the bar marks what the suite wrote. `neutral` over a
  finished report gives `|       counted as printed; ...` and breaks the `##[` inside the script's own note.
  It is not idempotent either: applied twice it gives `##[\\error]` and two bars.
- So a single exit needs either a new report format (a bar on the script's own heading lines too, which lets
  a suite forge them, and rewrites the 33 expected lines that spell the format plus the anchors of up to 14
  manifest entries that name `neutral`), or a marked type for text the script wrote. Both are more code than
  the nine calls they replace.
- It does not remove the "caller forgot" class (round 1's CX-2, round 2's CX-1). A new line can use `print`
  instead of the exit just as it can forget `neutral` today. What closes that class is a case that lists the
  prints outside the self-test, and that case works equally with the present design.
- Round 3 read every print outside the self-test (15 lines of them) and drove each with both command forms:
  none prints a value raw. The class is closed at this head by reading; it is not open.

## What the fold should do

1. **CL-3, changed.** Not one more case. Define one sample once in the self-test, holding all three clauses,
   for example `"a\r::error::b ##[error]c\nd"`, and what `neutral` makes of it
   (`"a\n      | ::error::b ##[\\error]c\n      | d"`). Use it as the foreign value in every site case: the
   heartbeat name, the crashed check's name, the three audit names, the `--only` name, the `--base`, the two
   `cannot_run` errors. A file of that name can be created (checked on macOS). Cases are edited, not added.
2. **Prove it once, outside the manifest.** Re-run the 27 replacements above on a scratch copy; the fold is done
   when none of the 27 stays green. No new mutation entry: the existing whole-deletion entries keep their names
   only if the case names are kept, so keep them, or update the `expect` of each renamed one.
3. **CL-2, unchanged.** It is about the cut, not about `neutral`, and one case over a long CRLF stream is right.
4. **CL-1 and CL-5, unchanged.** Docstring text.
5. **Optional, the coordinator's call:** one case that pins which functions outside the self-test call `print`,
   so a new print site is red until someone classifies it. About ten lines and one mutation. It is the only
   thing that guards the "caller forgot" class mechanically. Not required here: nothing is open today.

## Bounds

- GitHub's runner was not observed. The 27 runs were on macOS, on a copy whose sibling scripts were links.
- "33 expected lines" and "up to 14" are greps of the self-test and the manifest. No single-exit prototype was
  built: the format objection was enough to stop.
- The site cases with the shared sample were not written or run here. Step 2 is the check that they work.
