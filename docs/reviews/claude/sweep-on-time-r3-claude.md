Reviewed head: fa7c0a340a752b814fbb5dc2ff854cd1c7503e0b

# Backlog #1070, review round 3, Claude half

Scope: `git diff 0ed6500e8..HEAD`, with the fold `git diff 91bdb5850..HEAD` first. Two MINOR findings, both in prose. No BLOCKER, no MAJOR.

## Findings

### CL-1 (MINOR; claims I and G): the "~38 h" bound is too low for the sweep's present length
- **Where:** `scripts/check-plan-code.py`, the comment that explains what a scoped run does not see (lines 613-617);
  `docs/dev-process.md`, the `check-plan-code.py` row; the round 1 ruling on CL-5, "The '~38 h' bound still holds".
- **Claim:** a defect that only the full sweep sees is found up to about 38 h after its merge: 24 h, plus GitHub's delay of
  7-10 h, plus "up to 3.75 h of sweep".
- **What is true:** the first two parts give up to 34 h and hold. The third is an old length. This round's brief gives the sweep
  as 6 to 8 h, which makes the same sum 40 to 42 h. The committed cost table points the same way: I summed
  `check-plan-code.shard_estimate` over the 120 shards and got 229,010 s for one seed. Two seeds over 12 slots is about 10.6 h,
  before the 1.44 slowdown allowance. That is a prediction, not a measurement. 3.75 h is the 225 min that
  `session-state.py` records for runs of 11-08 to 11-14.
- **Effect:** the rewritten derivation reads as current, and the number a reader plans around is 2 to 4 h short. Nothing
  computes with it.
- **Fix:** put the present sweep length in the sum and correct the total in both files, or drop the total and give the parts.

### CL-2 (MINOR; claims D and G): two comments still describe the full sweep as a scheduled run
- **Where:** `scripts/session-state.py`, the comment on `FULL_SWEEP_STALE_HOURS` (lines 117-119); `scripts/check-merge-ready.py`,
  `ACCOUNTED_MENTIONS` (lines 362-365).
- **Claim:** 36 h is "the 24 h between crons, plus the spread MEASURED ... created 7-10 h after their cron time and 85-225 min
  long". The other comment says the full sweep moved "to the nightly schedule" and "the schedule and a master push queue apart".
- **What is true:** the sweep is a dispatch at the wake (about 10:00 UTC), with the cron as fallback, and ci.yml has no
  schedule. The limit still holds, for another reason. The longest ordinary gap runs from a night started at the wake to a
  night started by the fallback at 18:30 UTC. That is 32.5 h whatever the sweep's length, if both runs take the same time.
  So the value is right and its stated reason is not. The slack is about 3.5 h, which a later editor of either starter
  needs to know.
- **Fix:** derive 36 h from the two starters, and say "the nightly dispatch" in the two `ACCOUNTED_MENTIONS` comments.

## Held

- **H, the words.** `UNFINISHED` and `NOT_GREEN` with `success` cover the statuses and conclusions I know GitHub to document.
  From knowledge; not looked up.
- **H, ordinary lists.** I called `due()` directly, with no `gh`. All of these answer correctly: an empty conclusion and a null
  one on a run in progress; two green nights 24 h apart; a red run re-run and in progress; a run at exactly 12 h. I found no
  ordinary list that gives CANNOT RUN. 100 runs all inside 12 h does, as intended.
- **H, unreadable lists.** A run in the window with no `conclusion`, a list where a word belongs, `null`, `[null]`, `[1]`, `NaN`
  and a far-future date are all CannotRun. An unknown word on a run past the window is skipped, which cannot change the answer.
  A red run with no `databaseId` still answers "start one", which is right. JSON nested 200,000 deep escapes as a
  RecursionError: a traceback and a non-zero exit, and not something GitHub returns.
- **H, order.** `gh run list` gives newest first, from knowledge. The loop needs no order except between a readable stop and a
  later unreadable row, where stopping is correct.
- **I.**
  - CX-4 of round 1: the parser accepts the one new expression and refuses the old one, and it matches ci.yml.
  - CL-1 of round 1: the comments are in ci.yml and beside the drift grid, and say what the code does.
  - CL-4 of round 1: stated in the BOUNDS of `start-full-sweep.py`, and correct.
  - CL-5 of round 1: answered, except the 38 h bound (CL-1 above).
  - CX-1, CX-2 and CX-3 of round 2: the rulings match the tree.
- **J.** Each mutation was applied to a copy of its one script in a folder outside the repository, after a green control run:
  - `start-full-sweep.json`: 27 of 27 red through the case each names, the ten new ones included.
  - `gates-for-pr.json`: 5 of 5 for backlog #1070.
  - `sweep-costs.json`: the one changed entry, red through its named case.
- **A.** I worked out the two job conditions for seven event and ref pairs; both are matched as exact text in ci.yml.
  - A pull request and a batch push run the sweep and its aggregate.
  - A master push skips both, as before. A dispatch on master runs both.
  - A dispatch on a feature branch, a batch branch or a tag skips the sweep. `verify` is then red through `dispatch_problems`,
    and the sweep's aggregate still runs. No pair gives a pull request a skipped or green required check without its sweep.
  - `verify` is `if: always()`, so a failed half cannot turn into a skip.
- **B.** Two seeds, the 140-minute limit, 12 slots, the record uploads, the alert and the green marker all follow the dispatch,
  and `select_manifests` runs everything for any event but a pull request. No condition in ci.yml still tests for `schedule`.
  The one in `schema-gates.yml` belongs to its own cron. The file-open audit round 2 left open is not a step of the old
  scheduled run: it is filed work, backlog #979.
- **C.** Nothing in the fold lets a second sweep run beside a running one. Two cases are worth knowing, neither a finding:
  - A run re-run more than 12 h after its creation is past the window while it runs. The new run then queues behind it in the
    same concurrency group.
  - A sweep the old ci.yml started by its schedule is invisible to the starter, which lists dispatches only, and is in another
    group. That matters only on the day this merges, if someone starts a sweep by hand while the old one runs.
- **D.** `session-state.py` reads the green marker, which only a first attempt on master writes, so a dispatch elsewhere cannot
  leave one. `_light_kind` asks for branch master. `check-merge-ready.py` and `batch-ci.py` list `push` runs only.
  `sweep-costs.py` takes both event names as two-seed runs.
- **E.** `contents: read` and `actions: write` are what the checkout and the dispatch need. GitHub's rule that its own token
  starts no workflow exempts `workflow_dispatch`, from knowledge. A failed start exits 2 and the job is red.
- **F and G.** Apart from the two findings, the prose the fold changed matches the code.
- **Commands with exit 0:** the self-tests of start-full-sweep (22), gates-for-pr (107), sweep-costs (67), sweep-red-alert (56)
  and session-state (197). `check-plan-code.py --anchors .`, `check-docs.py` and `sweep-costs.py --fit` printed a pass; I read
  their output, not their exit codes. `--fit` leaves 2% on the nightly and 0% (5 s) on other events.
- **Flagged lines:** all 210 flagged ids are answered in the round 1 file. Newly answered here: 0.

## Not checked

- **A, B, E:** nothing was run on GitHub and no page was looked up. That the token can start the dispatch, and that the
  dispatched run behaves as read, waits for the first real night.
- **C:** that the owner's machine makes the call at the wake. It is not armed until this merges.
- **D:** the self-tests of ci-capacity, check-merge-ready and check-plan-code were not run this round.
- **J:** the new `ci-capacity.json` mutation was read, not run: its suite is long. The case it names expects a run on another
  branch not to be called the nightly sweep, which is what the mutation removes.
- **H:** GitHub's words and the default order of `gh run list` were not checked against its documents, since the brief forbids
  the network.
- **CL-1:** I measured no sweep. The 6 to 8 h is the brief's figure.

VERDICT: CONVERGED
