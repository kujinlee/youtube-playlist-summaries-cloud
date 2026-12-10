Reviewed head: c36a0a1b776eb94cb2fb12f9218c7a6fb00c39ee

# explain-w2-spend-checker — review round 1, Claude half (adversarial)

Subject: `git diff 9f4d7278..HEAD` — plan `docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md` Task 4,
spec `docs/superpowers/specs/2026-12-02-explain-plugin-wave-2-design.md` §7 items 1–7.

## What was run (all at c36a0a1b, in the worktree, 2026-12-09)

| Check | Result |
|---|---|
| `python3 scripts/check-spend-log.py --self-test` | 17/17, rc 0 |
| `python3 scripts/check-ratchet-contract.py` | `ratchet contract OK` |
| `python3 scripts/check-fixture-variation.py scripts/check-spend-log.py` | `fixture variation OK` |
| `python3 scripts/check-docs.py` | `Documentation integrity OK` |
| `python3 scripts/check-selftest-counts.py --changed` | flags `check-fixture-variation.py` and `check-main-drivable.py` suites red — see CL-H3 |
| `python3 scripts/check-main-drivable.py` / `--self-test` | rc 1 / 461/462 — CL-H3 |
| `python3 scripts/check-fixture-variation.py --self-test` | 66/67 — CL-H3 |
| Dry run re-executed with the exact command in the committed file's header | output byte-identical to the committed body (rc 0) |
| All 8 manifest mutations, applied to a scratch copy OUTSIDE the repo (`scripts/` + `fixture_git.py` + `ci.yml`) | each turns the case its `expect` names red (8/8) |
| 8 extra mutations of my own (same scratch copy) | 3 SURVIVE — see CL-H1, CL-M2, CL-L3 |
| Per-line comparison, checker minutes vs the log's Minutes column, all 68 wave-1 lines | every line within 0.95 min; sums 1451.5 (per-line, 1-dp) / 1451.3 (row sums) vs log 1450 |
| Probes of the parser/grader through `check()` with constructed spend logs (scratch) | see CL-H1, CL-H2, CL-M3, CL-M5, CL-L1, CL-L4 |

## Findings

### CL-H3 — HIGH — two CI guards go red on this branch: the new script is not registered with `check-main-drivable.py` or `check-fixture-variation.py`

Found by `python3 scripts/check-selftest-counts.py --changed`, which reported both suites red, then run directly
at c36a0a1b (both steps are in `ci.yml`, lines 853–870):

- `python3 scripts/check-main-drivable.py` → rc 1: `[D2_main_not_drivable] scripts/check-spend-log.py — no suite
  call reaches main(). ADR-0014: give main() its world as a defaulted parameter and drive it from a case, or pin
  it in MAIN_DEBT with the others.` Its `--self-test` → 461/462, the failing case "…the committed MAIN_DEBT
  reconciles against it with no findings". Case 16 does call `main([...])`, but from a closure the guard's
  reachability does not credit, and over a missing spend log that returns before `check()`.
- `python3 scripts/check-fixture-variation.py --self-test` → 66/67: `discovered but NOT pinned:
  ['check-spend-log.py'] — add each to EXAMINED_KEYS`. (The per-file run `check-fixture-variation.py
  scripts/check-spend-log.py` is OK; only the suite's registry case is red — which is why the brief's command
  passed.)

Either reds the PR's CI. Fix: drive `main` over a world a case builds (or pin it in `MAIN_DEBT` with a reason),
and add the file's key set to `EXAMINED_KEYS`; run both suites.

### CL-H1 — HIGH — an End before its Start is accepted as a ~1-year run when the months straddle "now" (`scripts/check-spend-log.py:200-201`)

`typed_span` unconditionally moves an End that resolved into the previous year forward to the Start's year:

```python
    if b.year == a.year - 1:          # End resolved into the year before (it is the later one): move it forward
        b = b.replace(year=a.year)
```

For any legitimate line this branch never fires (a real End is no later in the calendar than now+1 day, so it
resolves to the same year as a Start before it, and the 12-31 → 01-01 case is handled by the next two lines). It
fires only on bad input, and then it converts a refusal into a pass. Probed through `check()`:

- Start `01-01 00:10`, End `12-31 23:50` (swapped), read 2032-01-02 → `reconstructed 527020.0 min`, **rc 0**.
- Same mechanism in mid-year: read on 06-15, Start `06-01 10:00`, End `07-01 10:00` (an End two weeks in the
  future, i.e. a typo) → End resolves to last July, is moved forward, a 30-day run, rc 0 — where without the
  branch `b < a` refuses it.

This is plan behaviour 12 and the plan's FAILS IF ("exits 0 on behaviours 5–9 or 12"). A mutation deleting the
branch (`b = b.replace(year=a.year)` → `pass`) SURVIVES the self-test, so case 17 does not exercise it: case 17's
two lines resolve correctly without it. Fix: drop the branch, and add the swapped-across-the-year line to case 12
(must be rc 1); optionally refuse any typed time later than now + 1 day.

### CL-H2 — HIGH — a run line with the wrong number of cells is silently dropped; rc 0 and the row total shrinks (`scripts/check-spend-log.py:156-157`)

```python
        if len(cells) != len(want):
            continue
```

Inside the run table, a line with 6 or 8 cells (a missing cell, or an unescaped `|` in a run name or cite) is not
graded, not counted, not in `duplicates`, and produces no refusal. Probed: one good line + one 8-cell line →
`1 run lines`, rc 0; same with a 6-cell line. GitHub-flavoured Markdown renders such a row normally (extra cells
dropped, missing ones blank), so a reader of the log sees a run the checker never graded, and the row's total
— the numerator of a re-pricing ratio — is low with an rc 0. Spec §7 item 3: the checker "prints one line per
listed run". Fix: inside a recognised table, a row whose cell count differs is a refusal naming its line (rc 1);
add a case.

### CL-M1 — MEDIUM — the committed dry-run note states a false fact: `areview-673-r4-62151`'s transcript IS in the folder (`docs/marketplace/spend-log-wave-1-check.txt:21-22`)

The note says the one reconstructed agent line is "1 agent whose transcript is no longer in the folder
(areview-673-r4-62151)". The same file's unlisted listing (line ~111) shows
`ca92d502/agent-areview-673-r4-6215cc1610905491  12-01 23:48Z → 12-01 23:49Z  0.7 min`, and the log line
(`spend-log.md:82`, Task 6 r4 review, Claude (ledger merge)) is typed `12-01 15:48 → 12-01 15:49`, i.e. 23:48Z
in the log's UTC−8 — the same run. The Source cell's truncated id has a typo (`…62151` for `…6215c…`), so the
legacy prefix did not match. The note presents an inference ("aged out") as an observation, in a file committed
as the record of what the checker found. Fix: say the cite is a typo of `agent-areview-673-r4-6215cc1610905491`,
present and listed as unlisted; the line is reconstructed because of the typo, not retention. (This also means
"most of [the listing] is other work" includes at least one wave-1 run — say so.)

### CL-M2 — MEDIUM — the plan's headline FAILS IF ("graded measured from anything but the one cited record") has no case: prefix matching outside `--legacy-columns` survives (`scripts/check-spend-log.py:278`)

Mutation `if not paths and legacy:` → `if not paths:` (prefix resolution in wave-2 mode) leaves all 17 cases
green. No non-legacy case cites a strict prefix of an existing transcript id (c1's `aaa1`/`aaa2` are exact; c4
`zzz9`, c10 `gone` begin nothing). Spec §7 item 1: "nothing is found by pattern". The code is correct today; the
property is not pinned. Fix: in a non-legacy case, cite `aw1-build-01` with `aw1-build-0123456789` present and
assert `reconstructed` (my probe G shows today's code does this), and add the mutation to the manifest.

### CL-M3 — MEDIUM — under `--legacy-columns`, two lines whose different prefixes resolve to ONE transcript are both measured, rc 0 — a run counted twice (`scripts/check-spend-log.py:320-330`, `:441`)

`duplicates()` compares the raw cite strings, not the resolved record. Probed: cites `agent-aw1-build-01` and
`agent-aw1-build-012` with the one transcript `aw1-build-0123456789` → both `measured 7.0`, rc 0. Spec §7 "What
this proves: … no run is counted twice". The wave-1 dry run happens to have no such pair (39 legacy records,
all distinct — checked), so the committed totals are not affected. Fix: run the duplicate check over
`g.record` (falling back to the cite) after grading; add a case.

### CL-M4 — MEDIUM — the 127-minute coordinator row: the plan asks the dry run to judge credibility, and the note declines to; 16 of the 127 minutes lie after the wave's last End (`docs/marketplace/spend-log-wave-1-check.txt:28-32`)

Plan Task 4: "If the dry run over wave 1 attributes nothing credible, the row reads 'not recorded' and says why";
plan decision 8 makes the rule *transitional* pending exactly this dry run. The note says "Whether 127 minutes is
credible is a judgement this file does not make" — so the decision the step exists to produce is not made, and
Task 15/16 inherit an un-judged rule. Re-deriving the attribution (same session file, same needles): 222 tool
calls attributed, first 11-30 07:31Z, last **12-02 08:53Z**; 22 of them fall after the wave's last typed End
(12-01 23:07 local = 12-02 07:07Z); restricted to the wave's window the rule gives **111** min, not 127. The
labelling itself is right (printed apart, "estimated, never added to a ratio"). Fix: state a verdict (credible /
not recorded) with its reason, and disclose that the rule as written is not bounded by the wave's window (or
bound it).

### CL-M5 — MEDIUM — the unlisted listing prints `0` when it could not look (`scripts/check-spend-log.py:355-357`, `:463-465`)

`unlisted()` returns `[]` when `window()` is `None` (no line has both typed times — legal for an all-measured
wave, since only a reconstructed line must carry them). `check()` then prints "unlisted runs … inside the window
(a listing, not a check): 0". Probed: one measured line with blank Start/End plus an uncited stray inside its
span → "…: 0", the stray not shown. A committed "0" reads as "looked, found none". It cannot change the rc (by
design), but the house rule is that NOT RUN must say so. Fix: print "listing NOT RUN — no line has a typed Start
and End, so there is no window" (or take the window from the measured spans too).

### CL-L1 — LOW — one bad typed time is reported as two refusals (`scripts/check-spend-log.py:268-272` and `:259-262`)

`grade` appends the `typed_span` error up front, then `reconstructed()` calls `typed_span` again and appends it
again. Probed: the `backwards` line → two identical `REFUSED:` lines, "2 refusals". Same for a Feb 29 line. The
refusal count overstates. Fix: in `reconstructed()`, do not re-append when `errors` already holds the line's time
error.

### CL-L2 — LOW — "The differences are the log's truncation to the minute" is not the cause (`docs/marketplace/spend-log-wave-1-check.txt:18-19`)

The totals are honest in size (per line, every checker figure is within 0.95 min of the log's Minutes; 1451.3 vs
1450), but the stated mechanism is wrong: truncation can only make the log LOWER than the seconds-exact figure,
and the component row is the other way (870.2 vs log 871; e.g. Task 2 build 80.7 measured vs 81 logged). The
measured lines are read from transcript first/last timestamps, a different source from the log's typed minutes;
the difference is that, plus rounding. Fix: reword to "the log's typed, minute-rounded figures vs the transcripts'
first-to-last timestamps; no line differs by a minute or more".

### CL-L3 — LOW — case 14's comment claims "a text message naming it does not count"; nothing tests it (`scripts/check-spend-log.py:744`)

Mutation: count every content item, not only `tool_use` (`:390-391`) → SURVIVES. The text record at 10:22 sits
between attributed tool calls at 10:20 and 10:24, so counting it changes no span. Fix: put the text-only record
≥5 minutes from every tool call (e.g. 10:12), where counting it would add a span.

### CL-L4 — LOW — a malformed record crashes with a traceback and rc 1, the refusal code (`scripts/check-spend-log.py:236`; also `:188`)

A transcript record with `"timestamp": "not-a-time"` → `ValueError: Invalid isoformat string`, rc 1 —
indistinguishable from a refusal by rc, and the run is not named. Similarly a `02-29` line read in a non-leap year
is refused ("day 29 must be in range 1..28 … in year 2029") though the run was valid. Fix: treat an unparsable
transcript timestamp like "holds no timestamp" (reconstructed, named); resolve `02-29` against the nearest leap
year.

### CL-L5 — LOW — spec divergence not recorded: the committed output withholds the descriptions spec §7 items 3–4 print "so a reader can see what the cited run was"

`--no-descriptions` is not in the plan; the spec's item 5 says the WHOLE output, item 4's listing included, is
committed. Withholding transcript text from the repository is the right call (I checked: under the flag, the
graded lines, the unlisted listing and the coordinator row print only ids, times, run names from the log, and
the `WITHHELD` marker — no transcript text leaks; mutations dropping the flag in either printer are caught by
cases 1 and 11). But it changes what a committed check can show a reader, so it belongs in the plan's decision
list (or the spec) rather than only in the docstring.

### Observation (not a finding) — the shipping-sets pin 400 → 403 absorbs Task 3's edge

The commit says Task 3's branch (`explain-w2-pt`) added `codex-review.py → record-review-verdict.py` without moving
the pin. If so, `explain-w2-pt` alone is red on that case and can only land with, or after, this branch. Not
verified here (the 160 s self-test was not run at 9f4d7278); the coordinator should confirm the landing order.

## Registration

Consistent: manifest 8 mutations = `expected_mutations.py` pin 8; `shipping-sets.json` mutation-manifest list +1
(114 → 115); `sweep-costs.json` row (1.0 s each, 8 mutations) with a hand-timed note; `sweep-growth.jsonl` line
(115 s); `check-plan-code.py` entry; `check-selftest-counts.py` POPULATION entry; `ci.yml` step, pinned by case 13
(which goes red when the step text is removed). Backlog #788 row reworded as the plan asks.

## Verdict

Three HIGH findings: CL-H3 reds CI in two guards; CL-H1 means plan behaviour 12 passes on a swapped or future End (a plan FAILS IF), and CL-H2
silently drops a run line from the totals with rc 0. CL-M1 is a false statement in a committed record.

VERDICT: NOT CONVERGED
