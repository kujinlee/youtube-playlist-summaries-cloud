Reviewed head: 3ead635330e4dabb7a17118f9d06aa259e194e0d

# Full sweep on time (backlog #1070): round 1, Claude half

Reviewed: `git diff 0ed6500e8..HEAD`. Five findings, all MINOR. I found no way for a pull request to merge without its
checks, and no way for the full sweep to stop in silence for longer than the 36 h stale limit.

## Findings

### CL-1 (MINOR; claims A, D, G): a dispatch on a `batch/**` branch enters the heavy group, and nothing counts it
- **Where:** `.github/workflows/ci.yml`, `concurrency.group` and the comment above it; `scripts/ci-capacity.py`, `_GROUP_GRID`,
  `is_heavy`, `_light_kind`.
- **Claim:** "the dispatch is never in the heavy group, so it never holds a pull request's run either".
- **True instead:** the group's second arm is `startsWith(github.ref, 'refs/heads/batch/')` with no event test. Evaluating the
  key for `workflow_dispatch` on `batch/x` gives `ci-heavy`. For the same run `is_heavy` is False and `_light_kind` is "the
  nightly sweep". So that dispatch can hold the one heavy slot, or replace (cancel) a pending pull request's run, while the
  capacity gate counts nothing. `heavy_group_drift` returns no problem, because its grid holds a dispatch on master only.
  It turns no required check green: both aggregates fail on a dispatch off master.
- **Fix:** put `github.event_name == 'push' &&` in the batch arm (and in `GROUP_MODELED_CONDS`), and give the grid a dispatch
  row for a batch branch.

### CL-2 (MINOR; claim D): a dispatch off master is labeled "the nightly sweep"
- **Where:** `scripts/ci-capacity.py`, `_light_kind`.
- **Claim:** a plain dispatched run cannot be mistaken for something else.
- **True instead:** the test is workflow and event only. A `workflow_dispatch` run on `feat`, whose sweep job is skipped, came
  back as "the nightly sweep" and was given the sweep's 12 jobs. Someone reading `--status` would wait for a sweep that is
  not running.
- **Fix:** also require `r.branch == "master"`, with a case for a dispatch on another branch.

### CL-3 (MINOR; claim C): an unreadable status, or a start time in the future, reads as "none is due"
- **Where:** `scripts/start-full-sweep.py`, `due`.
- **Claim:** "Anything it cannot read is CannotRun".
- **True instead:** `r["status"] != "completed"` is true for `""` and for null, so a run with either answers "NOT STARTED, none
  is due" with exit 0. The window test has no lower bound, so a run dated about a month ahead (-736 h) that is running or
  green does the same. A missing key does raise CannotRun. I have not seen GitHub return an empty status; a local clock far
  behind would produce the future date. The 36 h stale line in `session-state.py` limits how long this could hide.
- **Fix:** raise CannotRun when the status is not a non-empty string, and when `hours` is below a small negative allowance.
  Add a case for each.

### CL-4 (MINOR; claims C, D): a sweep that turns green on a re-run counts for the starter, not for the stale alarm
- **Where:** `scripts/start-full-sweep.py`, `due`; the `full-sweep-green` marker step in `.github/workflows/ci.yml`.
- **Claim:** every reader of "last green full sweep" agrees.
- **True instead:** `due` reads the run's conclusion, whichever attempt set it. The marker that `session-state.py` reads is
  written on the first attempt only. After a red run is re-run to green, the starter says none is due for the rest of the
  12 h, while `session-state.py` can still report the sweep as stale. Found by reading, not by a live run. The next start
  after the window corrects it.
- **Fix:** ask for `attempt` in the run list and count a green run only at attempt 1, or state the difference in both places.

### CL-5 (MINOR; claim G): prose that still describes the schedule
- **`docs/marketplace/inventory.json` lines 169 and 1988:** "the nightly cron is '30 8 * * *'" and "ci.yml cron '30 8 * * *'
  runs the full sweep". ci.yml has no cron now; the fallback cron is in `nightly-sweep.yml`. Line 169 also says "max-parallel
  12 on the schedule".
- **`scripts/check-plan-code.py`:** "the schedule and a `batch/**` push run the WHOLE manifest" (near l.1119), "run on the
  nightly schedule" (l.659), and the derivation of "~38 h" (l.613-617) from the wait for the next cron plus GitHub's delay to
  a scheduled run. `docs/dev-process.md` repeats "~38 h", though this diff changes its cause.
- **`.github/workflows/ci.yml`:** the seeds comment, "On the SCHEDULE only" (l.1783).
- **`scripts/ci-capacity.py`:** the docstring still lists "a scheduled run" among what the gate does not cover (l.18).
- **`scripts/sweep-costs.py --fit`:** it labels the full sweep's row "schedule".
- **Fix:** name the dispatched run in each, and derive the hours again or drop the number.

## Held

- **A.** By reading each job's `if` against each event and ref: a dispatch off master (branch or tag) skips the sweep, and both
  aggregates then fail, `mutation-sweep-complete` because the result is not `success` and `verify` through
  `dispatch_problems`. Both use `always()`, so neither is skipped into a pass there. Pull requests and pushes to master behave
  as before. The closed key sets for the aggregate and half jobs in `gates-for-pr.py` still exclude `continue-on-error`.
- **B.** By reading: the two seeds, time limit, `max-parallel`, whole manifests, cost records, red alert and green marker are
  all keyed to the dispatched run. The file-open audit (backlog #979) was never built, so nothing was lost there.
- **C.** Probes of `due`: red and cancelled runs start one; a red run listed above a running one does not; a null conclusion on
  a completed run starts one; a missing status or conclusion, and a `null` list, are CannotRun. A run still going after 13 h
  does start another, but by the concurrency key it queues behind the first and does not run beside it.
- **D.** `batch-ci.py` and `check-merge-ready.py` list runs with `--event push`, and `check-stalled-work.py` counts only
  pull-request CI runs. The `schedule` conditions that remain belong to `schema-gates.yml`.
- **E.** By reading: `contents: read` covers the checkout, `actions: write` covers the list and the dispatch, and a non-zero
  exit fails the job.
- **F.** All 17 mutations of `start-full-sweep.py` and the 5 new ones of `gates-for-pr.py`, applied to copies, turned their
  named case red. The controls were green.
- **G.** Apart from CL-1 and CL-5, the changed prose I read matches the code.
- **Commands with exit 0:** the self-tests of start-full-sweep (17), gates-for-pr (107), sweep-costs (67), sweep-red-alert (56),
  session-state (197), check-merge-ready (474) and check-python-pin (114); `check-plan-code.py --anchors .`;
  check-ratchet-contract, check-docs, check-fixture-variation and check-inventory. `ci-capacity.py --self-test` printed
  1125/1125 passed; I did not capture its exit code.
- **Flagged lines:** the 20 ids answered `finding:` below are in code outside this diff: it reached the branch with its base,
  `0ed6500e8`. They look intended, so they carry no CL id, but each does let through something master refused.

## Not checked

- **A, B, E:** nothing was run on GitHub. That the token can start the dispatch, and that the dispatched run behaves as read,
  is unproven until the first one.
- **C:** the nightly job on the owner's machine, which is not armed until this merges.
- **D:** no live run list was read.
- **F:** `check-plan-code.py --mutate` was not run (the brief forbids it), nor were `check-sweep-growth.py`,
  `suite_parts.py --self-test` and `check-fixture-variation.py --self-test`. I did not run the changed mutation in
  `sweep-costs.json`.
- **Fit:** `sweep-costs.py --fit` says both rows fit, the non-nightly one at 4075 s of 4080 s. I did not check its cost figures
  against real runs.

## Loosening answers
LOOSENING-CHECK c648ae32c940: finding: an implementation dispatch while .claude/plan-gate-pending still exists, when check-plan-gate-marker.py answers FINISHED; master refused until the file was removed (backlog #954)
LOOSENING-CHECK 87d62672d29a: finding: an implementation dispatch while .claude/plan-gate-pending still exists, when check-plan-gate-marker.py answers FINISHED; master refused until the file was removed (backlog #954)
LOOSENING-CHECK 09a6cebca519: not a loosening
LOOSENING-CHECK 1dcdc07e6019: not a loosening
LOOSENING-CHECK 38dda95f0cb0: not a loosening
LOOSENING-CHECK b88869bc1472: not a loosening
LOOSENING-CHECK c8445c174cc5: not a loosening
LOOSENING-CHECK ccf4f7ea2a50: not a loosening
LOOSENING-CHECK 7c0577324d4c: not a loosening
LOOSENING-CHECK 681d4e161f9e: not a loosening
LOOSENING-CHECK 875c8f8ad69f: not a loosening
LOOSENING-CHECK 83a6c7fce9dd: not a loosening
LOOSENING-CHECK bdb0215b2271: not a loosening
LOOSENING-CHECK 69e4f96712d6: not a loosening
LOOSENING-CHECK 256f9f5ca8b4: not a loosening
LOOSENING-CHECK 33984596f11b: finding: a table row with too few cells reads NO_STATUS instead of raising ValueError; the row itself is still held, as `moved`, but the run goes on with the other rows
LOOSENING-CHECK cc8522f1e3b5: not a loosening
LOOSENING-CHECK e0efa39c4b5a: not a loosening
LOOSENING-CHECK b13729c63b96: not a loosening
LOOSENING-CHECK 9808e98762bd: not a loosening
LOOSENING-CHECK 297faf1da6c6: not a loosening
LOOSENING-CHECK 67410fad0292: not a loosening
LOOSENING-CHECK 16d172707be7: not a loosening
LOOSENING-CHECK de782abd0d47: not a loosening
LOOSENING-CHECK 5269a32ffc21: not a loosening
LOOSENING-CHECK ac098b6d6dc6: not a loosening
LOOSENING-CHECK ada31e99a68b: not a loosening
LOOSENING-CHECK 6c004566dae4: not a loosening
LOOSENING-CHECK a44723e47a06: not a loosening
LOOSENING-CHECK b33e8ed9916b: not a loosening
LOOSENING-CHECK efee3add6148: not a loosening
LOOSENING-CHECK 9752fc966f7a: not a loosening
LOOSENING-CHECK fe135b1d54f7: not a loosening
LOOSENING-CHECK 0266d6e842dc: not a loosening
LOOSENING-CHECK 9ea3edf114c2: not a loosening
LOOSENING-CHECK 2c61c79d7fd9: not a loosening
LOOSENING-CHECK af99ab998a1d: not a loosening
LOOSENING-CHECK a760b926e1e4: not a loosening
LOOSENING-CHECK 8fae997f53f3: not a loosening
LOOSENING-CHECK 5a633dcab9d3: not a loosening
LOOSENING-CHECK 49e05b2b0b7a: not a loosening
LOOSENING-CHECK 6f80b1bc38c4: not a loosening
LOOSENING-CHECK 6a9a7b835c10: not a loosening
LOOSENING-CHECK 8c17d8af480c: not a loosening
LOOSENING-CHECK 76ba8912a772: not a loosening
LOOSENING-CHECK 236573875210: not a loosening
LOOSENING-CHECK 397caece3aba: not a loosening
LOOSENING-CHECK 2a335c09197f: not a loosening
LOOSENING-CHECK 7221e735c315: not a loosening
LOOSENING-CHECK 4d0e6e6eb5c4: not a loosening
LOOSENING-CHECK 357de6b165b0: not a loosening
LOOSENING-CHECK 10fef712aff3: not a loosening
LOOSENING-CHECK 978e8216fb96: not a loosening
LOOSENING-CHECK 0201eaf3ab97: not a loosening
LOOSENING-CHECK 4a1f942984b0: not a loosening
LOOSENING-CHECK fbe75e869409: not a loosening
LOOSENING-CHECK 08f08bcc90fb: not a loosening
LOOSENING-CHECK 1cd608941af8: not a loosening
LOOSENING-CHECK bd349ab68b49: not a loosening
LOOSENING-CHECK f295d2ca5c07: not a loosening
LOOSENING-CHECK e6bfc36cc4f8: not a loosening
LOOSENING-CHECK ea477cbbb7f2: not a loosening
LOOSENING-CHECK 088930bd4072: not a loosening
LOOSENING-CHECK e7afe24ee241: not a loosening
LOOSENING-CHECK 53618a5e2a1b: not a loosening
LOOSENING-CHECK f15ccaa6751e: not a loosening
LOOSENING-CHECK e73789a072ac: not a loosening
LOOSENING-CHECK 5116ece1dff0: finding: rm with no backup or size limit, and a plain find -delete or -exec rm, inside this session's own s/<number>/scratchpad folder; master backed those up or refused them (backlog #1051; the script records an owner yes of 2026-12-25, which I did not verify)
LOOSENING-CHECK 6363c1e719ff: finding: rm with no backup or size limit, and a plain find -delete or -exec rm, inside this session's own s/<number>/scratchpad folder; master backed those up or refused them (backlog #1051; the script records an owner yes of 2026-12-25, which I did not verify)
LOOSENING-CHECK de5af615efcd: not a loosening
LOOSENING-CHECK 16b94d45396a: finding: rm with no backup or size limit, and a plain find -delete or -exec rm, inside this session's own s/<number>/scratchpad folder; master backed those up or refused them (backlog #1051; the script records an owner yes of 2026-12-25, which I did not verify)
LOOSENING-CHECK 8c6a53ca575f: finding: rm with no backup or size limit, and a plain find -delete or -exec rm, inside this session's own s/<number>/scratchpad folder; master backed those up or refused them (backlog #1051; the script records an owner yes of 2026-12-25, which I did not verify)
LOOSENING-CHECK ad149546ec01: finding: rm with no backup or size limit, and a plain find -delete or -exec rm, inside this session's own s/<number>/scratchpad folder; master backed those up or refused them (backlog #1051; the script records an owner yes of 2026-12-25, which I did not verify)
LOOSENING-CHECK b46847a18f5a: finding: rm with no backup or size limit, and a plain find -delete or -exec rm, inside this session's own s/<number>/scratchpad folder; master backed those up or refused them (backlog #1051; the script records an owner yes of 2026-12-25, which I did not verify)
LOOSENING-CHECK 356030be08ec: finding: rm with no backup or size limit, and a plain find -delete or -exec rm, inside this session's own s/<number>/scratchpad folder; master backed those up or refused them (backlog #1051; the script records an owner yes of 2026-12-25, which I did not verify)
LOOSENING-CHECK 46b25a215b7f: finding: rm with no backup or size limit, and a plain find -delete or -exec rm, inside this session's own s/<number>/scratchpad folder; master backed those up or refused them (backlog #1051; the script records an owner yes of 2026-12-25, which I did not verify)
LOOSENING-CHECK 775ea60e354d: finding: rm with no backup or size limit, and a plain find -delete or -exec rm, inside this session's own s/<number>/scratchpad folder; master backed those up or refused them (backlog #1051; the script records an owner yes of 2026-12-25, which I did not verify)
LOOSENING-CHECK b0e5abc75c9a: finding: rm with no backup or size limit, and a plain find -delete or -exec rm, inside this session's own s/<number>/scratchpad folder; master backed those up or refused them (backlog #1051; the script records an owner yes of 2026-12-25, which I did not verify)
LOOSENING-CHECK fbe4485ad529: finding: rm with no backup or size limit, and a plain find -delete or -exec rm, inside this session's own s/<number>/scratchpad folder; master backed those up or refused them (backlog #1051; the script records an owner yes of 2026-12-25, which I did not verify)
LOOSENING-CHECK d1fb8e099801: not a loosening
LOOSENING-CHECK d5dd51edaf1d: not a loosening
LOOSENING-CHECK ccb1252d67c2: not a loosening
LOOSENING-CHECK 4f1c22f4bb12: not a loosening
LOOSENING-CHECK 21b5fcde0784: not a loosening
LOOSENING-CHECK d048bba635db: not a loosening
LOOSENING-CHECK d62cbf799a38: not a loosening
LOOSENING-CHECK e8fc5494818c: not a loosening
LOOSENING-CHECK 8c409481f33e: not a loosening
LOOSENING-CHECK faf461af6537: not a loosening
LOOSENING-CHECK e8e23aba61b1: not a loosening
LOOSENING-CHECK 39b8d7d69979: not a loosening
LOOSENING-CHECK 2cad6f25a659: not a loosening
LOOSENING-CHECK b58a9969d698: not a loosening
LOOSENING-CHECK 34a253092218: not a loosening
LOOSENING-CHECK 43dde90e9160: not a loosening
LOOSENING-CHECK cd8ad5949499: not a loosening
LOOSENING-CHECK fc3ee4738a59: not a loosening
LOOSENING-CHECK fbee51ddae06: not a loosening
LOOSENING-CHECK 8755b5aa865f: not a loosening
LOOSENING-CHECK f2b4bebc106b: not a loosening
LOOSENING-CHECK 21214fe7eb26: not a loosening
LOOSENING-CHECK 1df823cb07b2: not a loosening
LOOSENING-CHECK deed7a246614: not a loosening
LOOSENING-CHECK b06079e72dc3: not a loosening
LOOSENING-CHECK e3b9b120e43e: not a loosening
LOOSENING-CHECK 2b3dab98957f: not a loosening
LOOSENING-CHECK 0e08f8a46604: not a loosening
LOOSENING-CHECK fee7d2722446: not a loosening
LOOSENING-CHECK 6bab205eae21: not a loosening
LOOSENING-CHECK 61bb9bf80f5c: not a loosening
LOOSENING-CHECK b532243be638: not a loosening
LOOSENING-CHECK dfb39ce484b2: not a loosening
LOOSENING-CHECK b821d1e44859: not a loosening
LOOSENING-CHECK acf99d2f364f: not a loosening
LOOSENING-CHECK 4a96f5f73996: not a loosening
LOOSENING-CHECK 997444eb5e3e: not a loosening
LOOSENING-CHECK cdbe096dd63f: not a loosening
LOOSENING-CHECK 8aff44e8da09: not a loosening
LOOSENING-CHECK e505ac682d2c: not a loosening
LOOSENING-CHECK dc6ddb21252e: not a loosening
LOOSENING-CHECK 5df73c162d23: not a loosening
LOOSENING-CHECK 7b27c74df403: not a loosening
LOOSENING-CHECK 592f9b841230: not a loosening
LOOSENING-CHECK a224489da769: not a loosening
LOOSENING-CHECK 164f04d19d4e: not a loosening
LOOSENING-CHECK 8425e4289f15: not a loosening
LOOSENING-CHECK e056f506200d: not a loosening
LOOSENING-CHECK cad08e654ccb: not a loosening
LOOSENING-CHECK 54543be67923: not a loosening
LOOSENING-CHECK 57fed6a5bc4b: not a loosening
LOOSENING-CHECK 4fa18f2dbaba: not a loosening
LOOSENING-CHECK f8558af162d1: not a loosening
LOOSENING-CHECK ebb7ac27d11d: not a loosening
LOOSENING-CHECK 24a3f1908601: not a loosening
LOOSENING-CHECK 810ec1aa1ab2: not a loosening
LOOSENING-CHECK c74ae5366472: not a loosening
LOOSENING-CHECK aeee4917625c: not a loosening
LOOSENING-CHECK 230fe8bbfd19: not a loosening
LOOSENING-CHECK 80e6342e82c1: not a loosening
LOOSENING-CHECK 85373b9d1d01: not a loosening
LOOSENING-CHECK f3c7b33135f9: not a loosening
LOOSENING-CHECK 4f68235b0b36: not a loosening
LOOSENING-CHECK 144700c267b3: not a loosening
LOOSENING-CHECK 591c59ccd880: not a loosening
LOOSENING-CHECK d6125fd1c3c0: not a loosening
LOOSENING-CHECK c514030f7773: not a loosening
LOOSENING-CHECK 50a8487aee10: not a loosening
LOOSENING-CHECK ba4d5b316b76: not a loosening
LOOSENING-CHECK fc3970b5484d: not a loosening
LOOSENING-CHECK 185d542d8ca4: not a loosening
LOOSENING-CHECK bae3036a3233: not a loosening
LOOSENING-CHECK cf62be72a2e3: not a loosening
LOOSENING-CHECK ae34913015b6: not a loosening
LOOSENING-CHECK 3da01f59a89b: not a loosening
LOOSENING-CHECK b072a96653ef: not a loosening
LOOSENING-CHECK 5accedc007a1: not a loosening
LOOSENING-CHECK b0e3a92ede7c: not a loosening
LOOSENING-CHECK 256915843077: not a loosening
LOOSENING-CHECK cb6194b25dde: not a loosening
LOOSENING-CHECK 868d20fa20ac: not a loosening
LOOSENING-CHECK ecc5340cc46e: not a loosening
LOOSENING-CHECK 7289967f9ccd: not a loosening
LOOSENING-CHECK 5a36cb6b31cc: not a loosening
LOOSENING-CHECK 4ec62987b7ef: not a loosening
LOOSENING-CHECK dfc963c611f9: not a loosening
LOOSENING-CHECK 7afcd3505864: not a loosening
LOOSENING-CHECK d18811e2ebab: not a loosening
LOOSENING-CHECK a97b94f9424c: not a loosening
LOOSENING-CHECK b6a5e5fa6b70: not a loosening
LOOSENING-CHECK d753ec8a11de: not a loosening
LOOSENING-CHECK fe9b138f8790: not a loosening
LOOSENING-CHECK 1b477853972b: not a loosening
LOOSENING-CHECK 0a0b5f014d42: not a loosening
LOOSENING-CHECK d0d648d38aed: not a loosening
LOOSENING-CHECK 6f14b030c6f4: not a loosening
LOOSENING-CHECK f74d88a7be07: not a loosening
LOOSENING-CHECK 247d028c6fe2: not a loosening
LOOSENING-CHECK 48bac9ada42e: not a loosening
LOOSENING-CHECK 1b44b224eed6: not a loosening
LOOSENING-CHECK 0ab476c60434: not a loosening
LOOSENING-CHECK 45cea1cdaaf2: not a loosening
LOOSENING-CHECK 54328c8c1ec5: not a loosening
LOOSENING-CHECK b6e291fe7751: finding: an audit-log line with event `list` is accepted; master raised WorldFault (the hook now writes that event, and EVENT_FIELDS checks its fields)
LOOSENING-CHECK ddbc6df40d30: not a loosening
LOOSENING-CHECK 8e85ccf4fc2d: not a loosening
LOOSENING-CHECK 881a5906e547: not a loosening
LOOSENING-CHECK 2ca733467fd4: not a loosening
LOOSENING-CHECK 72a405281c55: not a loosening
LOOSENING-CHECK 615c8a38d051: not a loosening
LOOSENING-CHECK 0d84a8d9ea5c: not a loosening
LOOSENING-CHECK 241823418755: not a loosening
LOOSENING-CHECK a085d7a44b1a: not a loosening
LOOSENING-CHECK 12050da42a8d: not a loosening
LOOSENING-CHECK 25e28ada3d22: finding: after a slow startup the child can start a title call that master's wall-clock end refused, because its span counts from its own start; the parent's limit still holds
LOOSENING-CHECK c2e986b34e54: finding: after a slow startup the child can start a title call that master's wall-clock end refused, because its span counts from its own start; the parent's limit still holds
LOOSENING-CHECK 3ae914a82c80: not a loosening
LOOSENING-CHECK 856ec688d4f4: not a loosening
LOOSENING-CHECK 7520cc5216ca: finding: a page Refresh that finds the page lock held after its title pass waits up to BUILD_WAIT and then builds; master answered 409 at once (builds still run one at a time)
LOOSENING-CHECK e40a6db619cf: not a loosening
LOOSENING-CHECK af7ee4d018ad: finding: a page Refresh that finds the page lock held after its title pass waits up to BUILD_WAIT and then builds; master answered 409 at once (builds still run one at a time)
LOOSENING-CHECK 5088c969183f: finding: a page Refresh that finds the page lock held after its title pass waits up to BUILD_WAIT and then builds; master answered 409 at once (builds still run one at a time)
LOOSENING-CHECK 122fff25041d: not a loosening
LOOSENING-CHECK 74f8dcfe2769: not a loosening
LOOSENING-CHECK e8e007fd1d9d: not a loosening
LOOSENING-CHECK 6f6f7189a67f: not a loosening
LOOSENING-CHECK 4915297a6f5e: not a loosening
LOOSENING-CHECK 466d04a075f8: not a loosening
LOOSENING-CHECK 640fcb96c37d: not a loosening
LOOSENING-CHECK d0bd8c928006: not a loosening
LOOSENING-CHECK 9f119d3b0ff1: not a loosening
VERDICT: CONVERGED
