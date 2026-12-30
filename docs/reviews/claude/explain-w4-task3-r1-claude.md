Reviewed head: 979c0d3b3038aa654958fb83820a261ad1f2805f

Subject: `git diff f072f3478..HEAD -- .github scripts` (wave 4 plan Task 3). Claude half, round 1. Read independently of
the Codex half.

## Findings

### CL-1 (MAJOR) The required backlog-page target can go red with no change to the page
- **Place:** `scripts/check-explain-waves.py:5439` (`fetch_w4_backlog`), `:5435` (`_build_days`), the case at `:10496`;
  the age is made in `scripts/gen-backlog-page.py:1846` (`_ago`).
- **Claim:** the pair is "built again, once, when midnight fell between the two builds, for an age in days would differ".
- **True instead:** an age does not change at midnight. `_ago` computes `(now - when).days`, so each row's age changes at
  the time of day of that row's last commit. With the clock `_ago` reads replaced, for a commit at 14:22:10:

      2026-12-25 14:22:05  4d ago      2026-12-25 14:22:15  5d ago
      2026-12-25 23:59:55  5d ago      2026-12-26 00:00:05  5d ago

  The guard rebuilds at an instant where no age changes, and does not rebuild where one does. I took the real pair (MET),
  moved one row's age by one day in the `before` page as such an instant does, and gave it to `fetch_w4_backlog` through
  its `build` parameter: NOT MET, one build, "the page differs from line 539".
- **How often:** the real page has 1070 age marks with 50 distinct times of day. The two builds started 37.9 s apart in
  one run and 68.9 s in another. A pair straddles one of those times for 2.2% and 3.9% of the start times in a day.
  Those gaps are from this Mac under load; CI's gap is not measured. The target is in the required list, so each such
  run is a false red of `verify-2`.
- **Why no case sees it:** the case feeds pages whose stamps cross midnight, so it asserts the mechanism, not that an age
  changed.
- **Smallest fix:** build the pair again, once, when the two pages differ only in the words inside
  `<span class="age" ...><time ...>`; or set those words aside as a third stamp, keeping the `datetime` and `title`
  attributes compared. Turn the case to a pair whose age differs on one calendar day. Correct the docstring and the
  plan's sentence.

### CL-2 (MAJOR) `w4-served` does not judge the status of the page's own request
- **Place:** `scripts/check-explain-waves.py:5354` (`w4_served_rule`): `(_, told)` drops the status.
- **Claim:** spec P5 (c): the request sent with the page's header "answers 200 with JSON whose `ok` is true".
- **True instead:** any status passes. The rule called with the page at 200, the request with its header at **500** and
  body `{"ok": true}`, and the request without it at 403 gives `(True, 'the page and its request are answered; ...')`.
- **Reach:** today's `since_response` checks a child's answer whole before it passes it on, so the target's present MET is
  not in doubt. The grade is by the brief's definition (a stated behaviour that does not hold), not by present harm.
- **Smallest fix:** keep the status and add "the page's request with its header answered <status>" when it is not 200, with
  one more negative in the `w4-served` case.

### CL-3 (MINOR) Pin W4-2 stays green when its step is in a job that does not run on a pull request
- **Place:** `scripts/check-explain-waves.py:5751` (`pin_red`), `:5724` (`step_runs`), `:5758` (`step_excused`).
- **Claim:** the pin goes red when the step is put in such a job.
- **True instead:** I took the step out of the text of `ci.yml` and put the same `run:` in a new job with
  `if: github.event_name == 'schedule'`: `pin_red` gave `None`, `step_excused` gave `[]`. The readers' docstrings state
  this bound (backlog #1005) and the earlier pins read by them have it, so it is inherited, not made here.
- **Smallest fix:** none in this task; #1005 owns it. The claim should not be made for W4-2.

### CL-4 (MINOR) `w4-served` and `w4-page-links` do not see a `gh` call the server makes
- **Place:** `scripts/check-explain-waves.py:5186` (`w4_answers`).
- **Claim:** the plan's correction of 2026-12-30: "a target whose run made such a call is NOT MET and names it".
- **True instead (READ):** `w4_run` reads the log of unanswered `gh` calls; `w4_answers` starts the server with
  `world_served` and never reads it, so its observation has no such field and the two rules cannot name one. For the
  "since" request no call is missed today: `goal-tree.py:6718` says `--since-query` "reads the log only: no fetch, no derive".
- **Smallest fix:** read `gh_log` before and after the server's requests, and judge the new lines in both rules.

### CL-5 (MINOR) The `Built` stamp is not found where the zone's short name is a number
- **Place:** `scripts/check-explain-waves.py:5412` (`W4_STAMPS`), `[A-Z]{3,5}`; the page writes `%Z`
  (`gen-backlog-page.py:5857`).
- **True instead (INFERRED from the pattern):** a machine whose `%Z` is `-03` or `+03` writes a stamp the pattern cannot
  match, so the target is NOT MET there with "the stamp `Built` is there 0 times". A machine on `PST` or `UTC` is not
  affected.
- **Smallest fix:** `(?:[A-Z]{3,5}|[+-]\d{2,4})`.

### CL-6 (MINOR) A suite case's name says less than it holds
- **Place:** `scripts/check-explain-waves.py:8268`: "WAVES holds wave 1 ... and, from Task 6, waves 2 and 3". It now asserts
  `[1, 2, 3, 4]`. The plan lets the cases keep their names "where they can"; this one names the waves it lists.
- **Smallest fix:** "waves 2, 3 and 4", and re-bind any mutation entry whose `expect` is that name.

## Held

- **A.** My runs of all fourteen targets left the worktree clean. No `explain-wave1-run-*` folder in the temp folder is
  from today (the newest of 27 is of 27 December), and no server from my runs was left. By reading, the environment is the
  one `build_world` makes from nothing, and the stand-in `gh` does not overwrite a real one.
- **B.** The eight required targets are MET today, and their rules hold apart from CL-1, CL-2 and CL-4. Two wrong products
  still read MET: `w4-served` takes a 500 or a 404 without the header as well as a refusal, which the plan's row allows;
  `w4-page-nodes-threads` stays MET when the thread is under its goal and is also shown in a block with no goal id, which
  its docstring gives to the page's history. Both were shown by calling the rules; I did not grade them.
- **C.** The six others are NOT MET today for the reason printed: three files in no component; the row not listed; three
  forbidden words; `/goals` and `/work-lines-archive` at 404; no question box; both sweep lines in the world. By reading, a
  target that turns MET while not required exits 1. Nothing goes red while one stays NOT MET: the closer is plan Task 13,
  whose suite case requires `W4_NOT_YET_REQUIRED` to be empty.
- **D.** By reading, a server that does not start, a missing base commit and a failed archive raise `NotRun`; the suite's
  loop over all fourteen targets gives each an empty observation and gets NOT MET.
- **E.** The step's ids equal `WAVE4_REQUIRED`, eight, in order. By reading, the pin's case drives a changed and a dropped
  step. The cap's arithmetic is right (1.25 x 224 + 240 = 520 s, 9 min) and the comment says it is not measured in CI. Not
  held: CL-3.
- **F.** `--self-test`: 461/461 in 54 s. `check-fixture-variation.py`: OK. Not held: the midnight case (CL-1).
- **G.** `check-plan-code.py --anchors .`: every anchor resolves once and every pin agrees. I applied each of the eight new
  entries by hand in a scratch clone and ran `--self-test --part wave3`: 120/120 unchanged, and every entry red through
  the case its `expect` names. `check-sweep-growth.py`: OK, covered by the allowance.
- **H.** By reading, the functions taken out of wave 3's code keep their behaviour, and earlier cases changed only in the
  list of known waves and in the excused-step case, which gained W4-2.
- **I.** Not held for the docstring in CL-1 and the name in CL-6. `WAVE4_PAGE_BASE` is a commit of `master` before Task 2's
  scripts, while the plan says it "holds cut 1". The code comment claims only that it holds no cut that touches the backlog
  page, and `gen-backlog-page.py`, `page_chrome.py`, `backlog_vocab.py` and `backlog_status.py` do not differ between it
  and HEAD.
- **J.** Not a loosening. The change adds a required step (`.github/workflows/ci.yml`, job `verify-2`), raises the mutation
  pin from 387 to 395 and adds a growth row the size of its eight entries (216 s). I found no earlier step, list, cap or
  pin relaxed.

## Not checked

- Any CI run: the step's duration there, and the gap between the two backlog builds (CL-1's rate).
- `check-plan-code.py --mutate` and the unscoped `--wave N --run` of waves 1 to 3, which the brief forbids. H rests on
  reading and on the self-test.
- `check-selftest-counts.py`. The count in the file's docstring, 461, equals the run's.
- Whether each of the six targets turns MET once its cut is built: those cuts are not in this tree. In particular, whether
  `w4-page-waiting` finds the row's title as the page will write it.
- D by experiment: I removed no tool and forced no timeout in the world.
- Two runs of the instrument at the same moment.

VERDICT: NOT CONVERGED
