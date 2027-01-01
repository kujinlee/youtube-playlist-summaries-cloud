Reviewed head: 0e65977cb7c92b95cbf956b2d1d85ab06c943be2

## Findings

### CL3-1 (Minor): the PR text says that no third place passes now; the Python pin check is one

- **Place:** the PR text, section "Does it loosen a gate?": "No other place was found that passes now and was refused before." The code is `job_blocks` in `scripts/check-python-pin.py` (backlog #1043).
- **Claim:** C.
- **True instead:** a workflow with a key before `jobs:` that has the name of a later, pinned job was refused and now passes. I gave `unpinned_jobs` of both versions this text: `on:` with a key `push:`, then `jobs:` with a pinned job `a` and a pinned job `push`.
  - origin/master: `['w.yml:push']`, which is a refusal. This head: `[]`.
  - The refusal was false, because the job is pinned. The same text with an unpinned second job is refused by both versions.
  - The change is also stricter in the other direction: a bare job whose only pin stands after `jobs:` passed on master and is refused now.
  - None of the 4 live workflows is affected: their blocks are equal in both versions.
- **Smallest fix:** one sentence in the PR text, beside the one on backlog #1112: a second false failure goes, in the Python pin check (backlog #1043). No code change.

### CL3-2 (Minor): the PR text says that the reviews agree on the plan gate; one of them ranked it a Blocker

- **Place:** the PR text, same section: "Reviews of its own branch and of the joined tree read this line and agree that it is narrow."
- **Claim:** C.
- **True instead:** `docs/reviews/codex/small-defects-joint-r1-codex.md` line 3 reports the change as "CX1-1 — BLOCKER", and the coordinator declined it. The Claude halves call it narrow. The ruling is sound, but the sentence hides that one half disagreed.
- **Smallest fix:** "The Claude reviews call it narrow; Codex ranked it a Blocker, and the coordinator declined that because it is what backlog #1056 asks for."

## Held

- **A.** The list `_rf` has 16 files, all different, and `DATA_PATHS` declares 16 single files. I ran the real lines of the case alone, with the module's own functions:
  - as it is: green;
  - a declared file taken out of the list: red, and it names `wave-4-acceptance.md`;
  - an undeclared file put in: red, and it names `components.json`;
  - one swapped for the other, so that the count stays 16: red, and it names both.
- **B.** I could not build a held port that the branch calls free.
  - Real sockets, both versions, a wait of 1 s: a listener that stays, a listener with its queue full, a live child server, and a socket bound without listening are held in both. A listener that closes at 0.4 s or 1.4 s, and a free port, are free in both.
  - 20,000 random histories on a stand-in clock (held, slow, let go, taken again, tries of 0 to 0.5 s): the branch said "free" without a refused last try 0 times, said "held" after a refused last try 0 times, and called a port that was never let go free 0 times.
  - The answers differ in 835 histories, all in one direction: master held, branch free. In each of them the last try of the branch was refused, so the port was free at that moment.
  - A server that still runs is judged by `end_server` before the port is looked at, and `end_claimed` is the same in both versions. I agree with the ruling on CX2-1.
- **C.** Apart from CL3-1 and CL3-2:
  - Plan gate, 8 cases through `lacks` of both versions. Only one changes: a plan with its own good record, beside a bad line that names exactly one other plan. Without a good record, with a bad line that names the plan itself or both plans, with a newer bad round of the same subject, or with an other plan that is not on origin/master, both versions refuse.
  - The sentence on backlog #1112 is true, by B.
  - The sentence on the delete hook agrees with the record of its round 3 (40,000 generated commands, none looser).
  - By reading, no further change from a refusal to a pass in `check-plan-task-order.py`, `check-selftest-counts.py`, `batch-ci.py`, `codex-review.py`, `compaction-state.py`, `session-state.py`, `ci-capacity.py`, `transcript_browser.py` or `gates-for-pr.py`.
- **The three ids answered as findings** are the two intended changes: 63894ade3bc9 is backlog #1056, and 7e2a18af52ac with c103a75293a5 is backlog #1112. They are findings only by the strict wording of the answer form. I ask for no code change for them.

## Not checked

- **A.** The whole self-test was not run, as the brief asks. The case was run outside it, with its own lines.
- **B.** Linux was not tried. The real sockets ran on macOS only, and the stand-in clock does not depend on the system.
- **C.** The 40,000 delete commands were not generated again. The places in the last list were read, not run. The flagged lines other than those of the plan gate and the port check were judged by reading.
- No mutation was run: the one code change after round 2 is a number in a case, and claim A was tested directly.

## Loosening answers
LOOSENING-CHECK 7e2a18af52ac: finding: a port let go during the last try before the deadline is now reported free, where master reported it held (on purpose, backlog #1112)
LOOSENING-CHECK c103a75293a5: finding: a port let go during the last try before the deadline is now reported free, where master reported it held (on purpose, backlog #1112)
LOOSENING-CHECK 4783d88fb981: not a loosening
LOOSENING-CHECK e06ddb29387d: not a loosening
LOOSENING-CHECK 2d23b98a388e: not a loosening
LOOSENING-CHECK 63894ade3bc9: finding: a plan with its own good record now passes beside a bad record line that names exactly one other regular plan on origin/master (on purpose, backlog #1056)
LOOSENING-CHECK 6e6e6be7d0b2: not a loosening
LOOSENING-CHECK 217a44539ad8: not a loosening
LOOSENING-CHECK ffcd4421c7b7: not a loosening
LOOSENING-CHECK 1b3a1c3b0f62: not a loosening
LOOSENING-CHECK 5c8228e8ab34: not a loosening
LOOSENING-CHECK 14643cf163d1: not a loosening
LOOSENING-CHECK 4af73b922b10: not a loosening
LOOSENING-CHECK 18528eee3a6c: not a loosening
LOOSENING-CHECK f0483b0cc088: not a loosening
LOOSENING-CHECK 4cd40a6d1e7f: not a loosening
LOOSENING-CHECK 54285fe31f17: not a loosening
LOOSENING-CHECK 7fc114051fdb: not a loosening
LOOSENING-CHECK 32f7d32bd41f: not a loosening
LOOSENING-CHECK 2282d0a59056: not a loosening
LOOSENING-CHECK a9e48f41e646: not a loosening
LOOSENING-CHECK c3ce8150506a: not a loosening
LOOSENING-CHECK f7ce2083a59f: not a loosening
LOOSENING-CHECK 2b2328349bd1: not a loosening
LOOSENING-CHECK b5b7eec2b60d: not a loosening
LOOSENING-CHECK 3e5a30bba213: not a loosening
LOOSENING-CHECK f87c6e435367: not a loosening
LOOSENING-CHECK e559b3f3448c: not a loosening
LOOSENING-CHECK 998d005f01fb: not a loosening
LOOSENING-CHECK 2e09a20ae366: not a loosening
LOOSENING-CHECK 580e3de4af87: not a loosening
LOOSENING-CHECK 14d44e4c6dfc: not a loosening
LOOSENING-CHECK 85755010fdd8: not a loosening
LOOSENING-CHECK 7fecaf926958: not a loosening
LOOSENING-CHECK 339cff510ed9: not a loosening
LOOSENING-CHECK c9601067c4d3: not a loosening
LOOSENING-CHECK 1c2aa8119a20: not a loosening
LOOSENING-CHECK 1cedf31d87b5: not a loosening
LOOSENING-CHECK 64c448f538ee: not a loosening
LOOSENING-CHECK 4e9c024e07d4: not a loosening
VERDICT: CONVERGED
