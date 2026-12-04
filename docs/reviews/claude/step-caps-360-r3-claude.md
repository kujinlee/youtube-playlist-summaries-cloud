Reviewed head: 442ead88f1f6def8a2617dbccf2d537ebaa38a39

# Round 3 — `step-caps-360` — Claude half (alternation)

Scope: `git show db58d7bb -- .github/workflows/ci.yml docs/backlog.md` (round 2 fold) and the row-360 Status change in
`442ead88` (the falsifier result). Read first: `docs/reviews/codex/step-caps-360-r2-codex.md`,
`docs/reviews/coordinator/step-caps-360-r2-coordinator.md`.

## Findings

### M1 (Medium) — row 360 says the falsifier's draft PR is closed; PR #688 is OPEN

- **Where:** `docs/backlog.md:350`, row 360 Status: "the draft PR is closed unmerged".
- **Evidence:** `gh api repos/kujinlee/youtube-playlist-summaries-cloud/pulls/688 --jq '.state,.merged,.draft,.head.ref'`
  at review time returned `open`, `false`, `true`, `falsify-360`. The PR is unmerged and a draft, but it is not closed.
- **Why it matters:** this is the falsifier record the property names. Everything else in the record matches the
  run (see the check below). This one sentence states a PR state that is false at HEAD. The open draft still carries
  `sleep 3600; npm ci` on `falsify-360`.
- **Fix:** close PR #688 (and delete `falsify-360`), which makes the sentence true with no tree edit. The other
  option is to reword it to "the draft PR is to be closed unmerged".
- **fix_induced:** no. `db58d7bb` did not cause it. It came in with `442ead88`, which is new in this round's scope.

### I1 (Info, no action) — the two comments understate. They do not overclaim.

- `.github/workflows/ci.yml:977-980` (explain wave-1). The normal run is at most 112 s and the per-child bound is 240 s
  (`check-explain-wave1.py:497`, `fetch_suite` → `run_child(..., timeout=240)`). Every other `run_child` in the `--run`
  path is at 120 s or less (`:208` default, `:238`/`:478-479` 30 s, `request` 60 s at `:255`). One hung child therefore
  ends by about 112 − (its normal time) + 240 ≤ 352 s < 360 s, whenever it starts, as long as the normal run stays at
  or under 112 s. "ONE hang that starts early is named" is therefore weaker than what holds, not stronger. The
  headroom is 8 s. That is consistent with the comment's own "a late one can be cut off" once the normal run grows. No
  overclaim.
- `.github/workflows/ci.yml:818-821` (self-test counts). The inner bound is `run_self_test` 600 s plus `kill_group`'s
  two `grace` waits of 2 s each (`check-selftest-counts.py:469-506`), so about 604 s, not exactly 600. With
  `--jobs 4`, one early hang ends by about 604 s + scheduling, well under 900 s. The names reach the output only in
  the end-of-run report (`run_suites` collects every future before returning, `:563-571`), and the comment now says
  so. "Two hangs … can still be cut off" is a "can", and that is accurate: two hangs on separate workers both end
  near 604 s, but two hangs queued behind each other or started late can pass 900 s. No overclaim.

### Refutation attempts that failed (the property holds there)

1. **Overclaim (Q1):** neither edited comment claims a hang the cap cannot name. Both now say only ONE early hang is
   named by the script, and that otherwise the STEP is named. Row 360's sentence repeats this and cites backlog #802.
   "Nine `verify` steps capped" matches a `js-yaml` count: 15 `verify` steps carry `timeout-minutes`, and 6 of those
   are the ffmpeg steps from PR #407. "max 292 s over 159 verify jobs" agrees with Codex r2's independent 35-job sample
   (max 292 s). I did not re-derive the full 159-job window (see NOT RUN).
2. **Cap below an inner bound or the measured max (Q2):** 15 min (900 s) > 604 s + 292 s = 896 s. That is tight (4 s)
   but above. 6 min (360 s) > 240 s + 112 s = 352 s. Neither cap changed in `db58d7bb` (comments only). No cap is below
   its cited maximum. ⚠ Both margins are thin (4 s and 8 s), and the self-test counts are growing about 8 s/day per
   the comment. Once the normal run grows by more than about 4 s, a hang that starts early on the self-test counts step
   can also be cut off and named only by the step. The comment's wording ("ONE hang that starts early") does not
   promise more than that, and #802 is the cure. Not a finding against the property as stated.
3. **Falsifier record vs the job (Q3):** job 144150473955 (run 47076928458, branch `falsify-360`, head `c7f04aad`):
   `verify` concluded `failure`. Step 13 "Install dependencies" ran `sleep 3600; npm ci` (log line 1267-1268) from
   11:12:57Z to 11:17:10Z, 4m13s, and failed. Log line 1278:
   `##[error]The action 'Install dependencies' has timed out after 4 minutes.`, which matches row 360 verbatim. Job
   ran 11:12:15Z to 11:17:13Z = 4m58s, which matches "job over at 4m58s". Steps 14-133 were skipped. Matches, except
   for M1.

## Commands

| Command | rc | Result |
|---|---:|---|
| `python3 scripts/check-docs.py` | 0 | Documentation integrity OK |
| `python3 scripts/check-python-pin.py` | 0 | passed (notes the local Python is not 3.12; not a failure) |
| `node -e` js-yaml parse of `.github/workflows/ci.yml` | 0 | parses; `verify` 132 steps, 15 with `timeout-minutes` |
| `gh api .../actions/jobs/144150473955` | 0 | steps and timings quoted above |
| `gh api .../actions/jobs/144150473955/logs` | 0 | timeout error line quoted above |
| `gh api .../pulls/688` (read-only) | 0 | `open`, unmerged, draft |

## NOT RUN

- I did not re-derive the 159-job, 2026-11-27..12-03 maxima (292 s, 112 s). I relied on Codex r2's 35-job sample,
  which agrees on 292 s and 112 s.
- I did not run the late-start and two-hang experiments live. The bounds above come from the cited control flow.
- I did not run the guard self-tests (`check-plan-code`, `sweep-costs`, ...). They are unchanged since round 2, where
  Codex ran them at rc 0.

VERDICT: NOT CONVERGED
