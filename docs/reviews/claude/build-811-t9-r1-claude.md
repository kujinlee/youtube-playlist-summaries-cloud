Reviewed head: 71bcb363ae7257be5fcb92d5843e4080a11f651b

# backlog #811 S1 Task 9, round 1, Claude half

Subject: `git diff 45243546..71bcb363`. It touches 4 files: `docs/dev-process.md`, `docs/process-checklists.md`,
`.github/workflows/ci.yml` and `scripts/sweep-costs.json`. I checked it against plan Task 9 Steps 1–5 and against
§5.1, §5.4 and P1–P21.

## Findings

### F1 — MEDIUM: the full row says `gh workflow run` and `gh pr merge` are "printed". The hook prints nothing for either.
- Where: `docs/process-checklists.md:1140`, the full row. It says "`gh workflow run` — light, printed, never
  refused" and "`gh pr merge` / `land` to master and the nightly schedule — never refused, printed".
- Evidence: `decide` returns `"ADMIT", [], []` before any advice is built when no start counts
  (`scripts/ci-capacity.py:2363-2364`: `if not any(s.counts for s in first) and not pushes: return "ADMIT", [], []`).
  A dispatch is `Start("dispatch", None, None, False, none)` (`:1554-1555`), and `merge` is in `_GH_QUIET`
  (`:1496`). The suite asserts that both produce no output at the limit. T5 row 7: `never = ["gh pr merge 7
  --squash", "gh workflow run strace-measure.yml", ...]` expects `["none"] * 4` (`:5509-5513`). T5 row 27's
  control: "without the crash gh pr merge prints nothing", `hk("gh pr merge 7 --squash") == ""` (`:5700`).
  The word "printed" was copied from spec §5.1's table. That table is not what the code does. Only the
  schedule's light run is printed, and only beside a decision on a counted start (T6 row 1).
- Why not a BLOCKER: this describes behaviour; it is not an instruction anyone acts on. Its cost is that a
  reader expects a line and sees none.
- Fix: "`gh workflow run` — light, never refused, prints nothing; `gh pr merge` / `land` to master — never
  refused, prints nothing; the nightly schedule's run, when in flight, is printed as a light run beside a
  decision on a counted start".

### F2 — MEDIUM: the full row quotes layer 4's line as "more heavy runs than the limit". That string is not printed.
- Where: `docs/process-checklists.md:1140`, "**Layer 4 (P7):** `scripts/check-stalled-work.py --hook` prints
  "more heavy runs than the limit"".
- Evidence: the line that is printed starts with `OVER-CAPACITY`. The case expects `"OVER-CAPACITY ci       2
  heavy CI runs in flight, limit 1: feat-a run 11, feat-b run 12 — cancel down …"`
  (`scripts/check-stalled-work.py:2293`). The state is named `HOOK_FIRST = "OVER-CAPACITY"` (`:235`). Searching
  the hook output for the quoted phrase finds nothing. The row also calls it "layer 4's line" in its bound
  sentence.
- Fix: write "prints an `OVER-CAPACITY` line (more heavy runs in flight than the limit)".

### F3 — MEDIUM: the ci-capacity price stays at 114 s, but the plan's own formula gives 115 s on the numbers recorded.
- Where: `scripts/sweep-costs.json:13`, the Task 9 entry, and the price `"mutation": 114` (`:587-592`).
- Evidence: Step 2 says "take the median, multiply by 1.44, round up". The entry records median 79.28:
  79.28 × 1.44 = 114.16, which rounds up to **115**. Pricing from the slowest run, as every earlier entry does,
  also gives 115: 79.34 × 1.44 = 114.25. The builder applied the "grew by more than a second" rule, which Step 2
  names for `batch-ci.py` and `check-stalled-work.py`. That is a defensible reading, because ci-capacity
  already had a row on master at 114/315 (checked with `git show origin/master:scripts/sweep-costs.json`), so
  this step was a re-price. But the slowest run grew 0.58 s, and 0.58 × 1.44 still crosses the integer. The
  entry also says the load was 3× the r1 fold's (10.59 against 3.35), so the real growth is at most this. That
  explains the result; it does not measure the growth. Both the price and the 114 → 115 difference come from
  runs taken under different loads.
- Size: 1 s × (315 + 2) ≈ 317 s of sweep cost not counted. `check-sweep-growth` has 0.5 s of headroom (882.5 of
  883), so pricing at 115 also needs a growth row.
- Fix (pick one): (a) re-time at a load comparable to 3.35, beside the r1 fold's tip under the same load as the
  r6 entry did, and apply the rule to that pair; or (b) price 115 and append a 317 s growth row. If the price
  stays, the entry should say plainly that this is the >1 s re-price rule, not the median formula Step 2 states.
- Verified true in the same entry: the restored Task 6 r1 fold entry. The price became 114 at `a0b86601` (`git
  show a0b86601:scripts/sweep-costs.json`: 114/315), while that commit's source line still ended at the Task 6
  (107 s) entry. So the entry was missing, as the diff says. Its numbers match sweep-growth.jsonl's Task 6 r1 row
  (load 3.35, 78.53–78.76 s, 78.76 × 1.44 = 113.41, rounded up to 114). 79.34 − 78.76 = 0.58 is correct.

### F4 — LOW: the reworded draft-PR rule makes `--status` sound sufficient. It does not show reservations.
- Where: `docs/dev-process.md:164` and `docs/process-checklists.md:1164`: "open a DRAFT PR once
  `ci-capacity.py --status` shows no heavy run in flight (the gate refuses it otherwise)". The full row says the
  same: "`--status` shows the count".
- Evidence: `status_lines` prints `f"CI capacity: {len(heavy)} heavy run… in flight, limit {limit}"` computed
  from `heavy_in_flight(gh_runs(run))` alone (`scripts/ci-capacity.py:620-633`). It reads no reservation file.
  The gate counts live reservations as well (docstring THE RESERVATION). So during a reservation's window (up to
  600 s after a `gh pr create` whose run is not visible yet), `--status` prints "0 heavy runs in flight, limit 1"
  and `gh pr create --draft` is still refused. The wording does match the real output word for word ("0 heavy
  runs in flight"); the claim is necessary but not sufficient. The parenthetical stays true.
- Fix: add "and no reservation is held" or "(a reservation not yet visible on GitHub can still refuse it)". Or
  leave it and file it.

### F5 — LOW: "a hook killed at its timeout … (stderr says NOT RUN)" is not what happens.
- Where: `docs/process-checklists.md:1140`, the bound: "A main checkout without the hook, or a hook killed at its
  timeout, is NOT gated (stderr says NOT RUN)."
- Evidence: the NOT RUN line comes from `.claude/hooks/ci-capacity.sh:16`, and only after the script returned
  non-zero, or from `run-hook.sh:61` when the hook is missing. A hook that Claude Code kills at its 60 s timeout
  is killed together with that wrapper, so nothing of ours writes NOT RUN. Whatever Claude Code reports about a
  timeout is the harness's. P14 makes the script deny first at 40 s, so this should be rare.
- Fix: limit "(stderr says NOT RUN)" to the missing-hook case.

## Probes

| # | Question | Probe | Result |
|---|---|---|---|
| 1 | Override name | `grep OVERRIDE scripts/ci-capacity.py` → `OVERRIDE = "ALLOW_CI_OVER_CAPACITY"` (:115), docstring "`ALLOW_CI_OVER_CAPACITY=1`" | matches both rows |
| 1 | Refused set | T5 refused list (:5433) `gh pr create`, `--draft`, `gh pr reopen 7`, `gh pr ready 7`, `gh run rerun 81`; `_NO_RESERVATION = ("pr-ready","unread")` (:1992) | matches (P6, P19) |
| 1 | Never-refused set | T5 row 7 (:5509) merge, dispatch, push with no PR, batch-ci plan → no output | "never refused" true; "printed" false (F1) |
| 1 | No `if:` (P4) | `.claude/settings.json:25-28` ci-capacity entry has `timeout: 60` and no `if` | true |
| 1 | TTL / lock / files | `RESERVATION_TTL_S = 600`, `LOCK_DEADLINE_S = 15`, `concurrency/ci-reservations.json`, `--repair`, `--fail-hook` | true |
| 1 | Limit in the table | `scripts/ci-capacity.json` `heavy_runs_in_flight.limit: 1` | true |
| 1 | Layer 4 text | `check-stalled-work.py:2293` | `OVER-CAPACITY …` (F2) |
| 1 | `--status` words | `status_lines` (:632) | "N heavy run(s) in flight, limit L", no reservations (F4) |
| 1 | P17 routing | `run-hook.sh:11,61` main checkout, NOT RUN exit 1 | true |
| 2 | CI step job | the step at ci.yml:467 sits in job `verify` (opened at :58), right after `check-agent-long-call self-test` | right job, same Python setup as its neighbour |
| 2 | Can it fail? | no `continue-on-error`, pipe or `\|\| true` on the step; `main` returns `_self_test(...)` → `suite_stop.run` rc | a failing suite turns `verify` red |
| 3 | Arithmetic | 78.76 × 1.44 = 113.41 → 114; 79.28 × 1.44 = 114.16 → 115; 79.34 × 1.44 = 114.25 → 115; 79.34 − 78.76 = 0.58 | restored entry right; price see F3 |
| 3 | Restored entry true | `git show 2ad737f5 / a0b86601 / 45243546:scripts/sweep-costs.json` | 107 → 114 at a0b86601, source line lacked the entry |
| 4 | Pins | expected_mutations.py `ci-capacity 315`, `batch-ci 132`, `check-stalled-work 170`; manifest lengths 315 / 132 / 170 | equal |
| 4 | Reprice of batch-ci / stalled-work | sweep-growth.jsonl rows 98, 99 rescaled them through the Task 7/8 folds; no case change since | not owed |
| 5 | Step 1 pointer row + full row + rewording | diff | present; text issues F1, F2, F4, F5 |

## Commands and rc

All were run in the worktree at 71bcb363, with `node_modules` symlinked. `origin/master` = 6036fa8d (it has moved
past the branch's merge base 84110344).

| Command | rc |
|---|---|
| `python3 scripts/check-docs.py` | 0 |
| `python3 scripts/check-anchors.py` | 0 |
| `python3 scripts/check-plan-file-tags.py` | 0 |
| `python3 scripts/check-reference-namespace.py --base origin/master` | 0 |
| `python3 scripts/check-doc-citations.py --base origin/master` | 0 |
| `python3 scripts/check-sweep-growth.py --base origin/master` | 0 (growth 882.5 s, allowance 883 s) |
| `python3 scripts/sweep-costs.py --fit` | 0 (schedule 7546 of 7680 s, 2% to spare) |
| `python3 scripts/check-python-pin.py` | 0 |
| Step 3 registries (`check-selftest-counts --changed`, `check-ratchet-contract`, `check-guard-coverage`, `check-fixture-variation`, `check-shipping-sets --map …`) | NOT RUN: the first one, `check-selftest-counts --changed`, was still running after 265 s at load 15 and I stopped it (the brief's 270 s bound), so none of the five reported an rc |

## NOT RUN

- I did not re-time `ci-capacity.py --self-test`. The machine's 1-minute load average was 15.56, which would
  inflate any timing and could not settle F3.
- `check-plan-code.py --self-test` (Step 3, last item): NOT RUN, over the per-call bound.
- Steps 6–7 are the coordinator's and are outside this subject.

VERDICT: NOT CONVERGED
