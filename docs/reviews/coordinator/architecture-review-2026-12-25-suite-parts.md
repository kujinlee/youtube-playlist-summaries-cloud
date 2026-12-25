# Architecture review (Phase 6, narrow) — the runner for a suite split into parts (`suite-parts-823`, backlog #823 slice 1)

**Verdict: slice 1 is safe to land as it stands. MUST: nothing. The record is not thrashing in the rule's sense: no
mechanism was rewritten twice, and every fix held. It is also not "two unrelated slips": it is one recurring class in
the cases (a fold's own proof was not shown able to fail) plus the tail of a chain that belongs to the cleanup. The
cleanup's list of stated bounds is at its prose floor. No redesign is worth its cost before landing. Two backlog rows
are FILED below: three contract points slice 2 must settle in its plan, and one low row on the caller's relay.**

**Subject:** `scripts/suite_parts.py` and, in `scripts/ci-capacity.py`, `_self_test`, `_self_test_parts`, `_count_tail`,
at `de612c0da`. **Armed by** `check-review-decision.py --subject suite-parts-823` (re-run): *thrashing:
'suite-parts-cases' carried fix-induced findings in r2 and r3*; rank *NO LEAD*, cases and cleanup tied at 3.

**Read first:** `docs/review-method.md` → *The arming condition — full account*; the three rulings and the halves they
cite; the design, `architecture-review-2026-12-05-parallel-parts.md`; `CONTEXT.md` and `docs/adr/`, where no file
names the runner. Not re-opened: *Cannot-run* is a third outcome (`CONTEXT.md`), ADR-0014, and the design's F5.

**Tagging:** **[M]** measured here, by running it or by reading the named commit's `git diff`. **[I]** inferred. Runs
used one copy of `scripts/*.py` in one `mktemp -d` folder outside the repository, HOME inside it, removed afterwards.

## 1. Thrashing, or unrelated slips under one label? — one row per fix-induced finding

| Finding | Component | Mechanism | Written by | Did its fix re-open the fix before it? |
|---|---|---|---|---|
| r2 CX-1 | callers | a part's NOT RUN count drives a loop in `_self_test_parts`, with no limit | `35397c249` (r1 point 10) | No. Fixed in the runner (`MOST`); the loop is unchanged |
| r2 CX-2 | callers | the catch-all in `_self_test.body` relays the suite's own `Stopped`/`Fatal` as a case | `35397c249` (r1 point 9) | No. Two exceptions are let through; the catch stands |
| r2 CX-5 | callers | the same catch-all: an exception whose `str` raises is not relayed | `35397c249` (point 9) | Declined; still present; exit 2, never 0 |
| r2 CX-6 | callers | the comment in `_count_tail` on exit 4 | `35397c249` (point 10) | No. Wording |
| r2 CX-4 | cases | the growth row's seconds, entered before the prices were final (1971, wanted 1973) | `35397c249` (r1 point 8) | No. The r2 fold set 2325; unchanged since |
| r3 CL-2, input 1 | cleanup | one sentence of the bounds, false when SIGCHLD is ignored after the cleanup asked | `8462e6921` (r2 point 3) | No. Wording; the behaviour is the one r2 accepted |
| r3 CL-3 | cases | case 54 listed the reaped part first, so asking once still passed | `8462e6921` (r2 point 3) | No. One line in the case; no product line |

- **Against "unrelated", first: the cases component has one class in every round.** [M, documents and commits] Round 1:
  CL-8, four edits kept the suite green and six cases had no mutation. Round 2: CX-4, and `32edfda0e`, where the
  coordinator found a stub line that stopped the sweep from crediting cases 6 and 7 (in no round's list). Round 3:
  CL-3. Four times a fold delivered a case, a mutation or a ledger number without the observation that makes it fail.
- **CL-3 is the tail of a chain that lives in the cleanup.** [M] Round 1's ruling said *no signal is ever sent to a
  number the kernel may have given away*. Round 2's CX-3 refuted that. Its fix, the question to the kernel, produced
  both fix-induced findings of round 3. CX-3 is recorded `fix_induced: false`, which is right about the code ([M]
  `_end` at `833528312`, before any review, has the same `returncode is None` line) and not about the claim.

**Why it is still not thrashing.** [M] No row re-opens an earlier fix; no mechanism was written, rewritten and found
defective again, which is the shape the rule exists for. Findings ran 17, 7, 4; the worst was BLOCKER, MAJOR, MINOR.
With CL-3 counted as cleanup, round 2 has no fix-induced cleanup finding. [M] At this head the edit CL-3 names (a
`break` after the first question in `_end`) turns case 54 red and no other: 53/54, exit 1. Unedited: 54/54, 10.3 s.

**Prose floor: yes, in one place.** [I] Round 3's CL-1 and CL-2 are sentences in the stated bounds, not behaviour.
Three of about ten spell out what follows when another reaper takes a part; each is one more sentence to refute.

## 2. Can a redesign remove a class?

| Class | Findings | Smallest change | Worth it now? |
|---|---|---|---|
| A. Another reaper in the calling process | r1 CX-4, CX-6; r2 CX-3; r3 CL-2 | none in code; in text, one precondition for three consequences | No. FILE, with slice 2 |
| B. An interrupt inside `_end` | r3 CL-1 | run `_end` with SIGINT deferred | Not now; slice 2 needs it. FILE |
| C. The caller's catch-all | r2 CX-2, CX-5 | one relay point inside `suite_stop.State._count` | No. FILE, low |
| D. The NOT RUN count | r2 CX-1, CX-6 | none | NOTHING: `MOST` bounds it |
| E. A fold's proof not shown to fail | r1 CL-8; r2 CX-4, `32edfda0e`; r3 CL-3 | none in the design | NOTHING: a per-task rule, not the runner |

- **A.** [I] Asking and then signalling by number cannot be one step without a handle on the process. Linux has one
  (a pidfd); macOS, where this suite is developed, does not. A supervisor process for each part is a new mechanism
  larger than the class. [M] `ci-capacity.py` contains no `SIGCHLD`; `explainer-serve.py` names it only inside one case
  that runs in a child process. What ends the findings is text: *the calling process must not reap or ignore its
  children during the call; if it does, the one promise kept is that the run is never green.* It rides with slice 2.
- **B.** [M] `explainer-serve.py` has `interrupts_deferred()` (line 2216, backlog #888), and its `end_run` wraps the
  shard cleanup in it. Shared and used by `_end`, it removes this bound. Today a part ends itself about 0.5 s after
  its starter's exit [M, round 3 and case 36].
- **C.** [M] `State` counts a case at six sites (`record`, a refused name, a record off the main thread, the red
  probe, a body that returned a value, a body that ended early). The child relays at one, `_record_case`, and the
  catch-all covers a second by hand, which is why it needs a list of exceptions to let through. [M] What the gap costs:
  a green case recorded off the main thread gives *its summary says 1/2 passed, its records say 2/2*, CANNOT RUN,
  exit 2; a duplicate green name, exit 1; a `ValueError` in the body, exit 1 with its name. Never 0, because the
  runner compares each summary with its records. The redesign buys exit 1 for exit 2 in rare shapes and costs a change
  to `suite_stop.py`, which every early-stop suite depends on. Not worth it for one caller.
- **D, E.** [I] The count is bounded at 100,000 a part. Case 54's order is held by a hand-tried edit, not a manifest
  entry (the one entry naming case 54 deletes the question; it does not ask it once): acceptable at MINOR.

## 3. Does the contract fit slice 2 (`explainer-serve.py`)?

Read, not run [I]: `_self_test`, `_shard_problem`, `merge_shards`, `_run_shards`, `end_run`, `end_shards`,
`shard_leak_reason`, `_shard_watchdog`. **Fits as it is:** one deadline (it has none today, design F4); the relay by
a pipe of its own; a problem is exit 2 unless a case was red; `child()` before `fixture_git.isolated()`; the parent's
own cases before and after the shards go to the same `record`. **Does not fit, three points:**

1. **How a part is ended.** `end_shards` sends SIGINT and waits 3 s so each `suite_servers()` block ends its servers,
   then kills; `sweep_claims` ends what a killed shard left; both run with interrupts deferred. `_end` sends SIGKILL to
   the group at once. The caller can still sweep after `run_parts` ends; a grace would be a keyword, default none.
2. **What a part does when its starter is gone.** `_shard_watchdog` interrupts the main thread so the cleanup runs,
   then exits after the grace. `_watch` kills the group and exits at once, and nobody sweeps then: slice 2 needs a
   hook or a grace on the child's side, or proof that every server is in the group.
3. **What the summary carries.** A shard's summary holds its shard number, every registered name, each executed
   `(index, name)` and a leak verdict; `merge_shards` checks that each shard ran exactly its own assignment and that
   all registered one suite. The runner's summary holds four numbers, `record` is not told its part, and the `total`
   check is a sum, so one part over and one under cancel. There NOT RUN is counted inside `ran`; here, beside it.

**Cheaper now? No.** Each change is an addition with a default that leaves `ci-capacity.py` as it is, so it costs the
same later; made now it is designed without its only user. Point 3 is a real choice and belongs in slice 2's plan.

## 4. MUST, FILE, NOTHING

**MUST (before landing): nothing.** [M, rounds 2 and 3, and here] No false green and no signal to a process not ours.
[M] Since the last reviewed head (`32edfda0e`) `scripts/` changed by docstring lines and one reordered list in case 54.

**FILE, row 1 (into backlog #823's slice 2, or a row it points to):**
> 🟡 **Slice 2 of backlog #823 settles three contract points in its plan before any code** (Phase 6,
> `architecture-review-2026-12-25-suite-parts.md` section 3). (1) The end of a part: `explainer-serve.py` interrupts,
> waits 3 s and sweeps claims, with SIGINT deferred; `suite_parts._end` kills at once and can be interrupted. Move
> `interrupts_deferred` to a shared module and use it in `_end`, which retires the stated bound on an interrupt inside
> the cleanup; decide whether a grace before the kill is a keyword of `run_parts`. (2) The orphan watcher: unwind, or
> kill at once. (3) The summary: where the check that each part ran exactly its own assignment lives, how the leak
> verdict travels, whether NOT RUN is inside `ran`. In the same change, replace the three sentences on another reaper
> in STATED BOUNDS with one precondition and the one promise kept (never green). **Fails if** the plan lacks a
> decision for any of the three, or slice 2 lands with `end_run`'s deferral lost.

**FILE, row 2 (low):**
> 🟢 **A part on `suite_stop` relays its cases at one of the six places `State` counts one** (Phase 6, same document,
> section 2 C). `ci-capacity.py` relays in `_record_case` and, by hand, in a catch-all that must let `Stopped` and
> `Fatal` through. The other sites end as a summary that disagrees with its records: exit 2, never 0 (measured
> 2026-12-25). Fix when wanted: one optional relay called from `State._count`, and the catch-all goes.
> **Trigger:** a second suite on `suite_stop` moves onto `suite_parts`, or a second finding lands on the catch-all.

**NOTHING:** classes D and E; a narrower window for class A; CX-5 and CL-4, declined in their rounds, stay declined.

## Verification — what this review ran, and what it did NOT

- [M] `suite_parts.py --self-test` on the copy, unedited and with the `break`: the two results in section 1. The
  growth row reads 963, 1971, 2325, 2325 at `308f6d04d`, `35397c249`, `8462e6921` and this head.
- [M] `ci-capacity.py`'s real `_self_test` over one stub part `t6`: the three shapes in section 2 C and a control. The
  control also exits 1 (the declared count, as a stub must), so each exit 1 above was read from its `[FAIL]` line.
- **NOT run:** the whole `ci-capacity.py --self-test` (round 3: 1122/1122 at `32edfda0e`; that file is unchanged
  since); any mutation sweep; `check-sweep-growth.py`; anything on Linux; anything of `explainer-serve.py`.
