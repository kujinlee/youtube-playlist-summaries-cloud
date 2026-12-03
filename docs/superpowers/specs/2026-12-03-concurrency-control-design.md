# Concurrency control for parallel agents and pull requests

> **Anchor:** `dev-speed` — **ADR:** none
> **Goal:** A change gets its verdict as fast as the evidence allows, with mutation coverage identical.

**Status: DRAFT 2026-12-03, written for backlog #811. Not reviewed, not approved, nothing here is built.**
This is a Phase 1 artifact. The owner's approval on the walkthrough page
(`docs/explainers/2026-12-03-brief-concurrency-control-spec-walkthrough.html`) is the gate. §9 lists seven
questions for the owner, each with options and a recommendation. Measurements were taken at `origin/master`
`a26af4c6`; every number below says whether it is MEASURED, RECORDED elsewhere, or an ESTIMATE.

## In plain words

Several agents work at once, each in its own worktree, and each opens a pull request. They still collide,
because every pull request appends to the same few files: the backlog, the review decision log and the
sweep-growth ledger. Whichever pull request merges first makes the others conflict with master. GitHub runs
no CI on a conflicting pull request, so each one must merge master in and start its CI again, behind a queue
that holds about 20 jobs at a time while one run needs 39.

Today only memory and written rules notice this. This spec replaces them with four layers, cheapest first:

1. **Separate.** Make the shared files stop being shared: one file per entry, so two pull requests that each
   add an entry never touch the same file. This removes most of the conflicts (measured, §2).
2. **Tickets.** Before an agent starts, a small deterministic script records which files it may write and
   refuses a second agent whose files overlap. A hook refuses a write outside the ticket.
3. **Capacity.** Before the coordinator starts a CI run or merges, a check compares what is already running
   with a short table of limits.
4. **Symptom watch.** On every prompt, a check looks for the signs of a collision nobody declared.

The recommended first slice is the backlog: one file per row, plus one allocator for row numbers.

## 1. Goal, and what is not the goal

**Goal.** Two pieces of work that are logically independent do not cost each other a CI run, a re-merge or
a wait. Where they are not independent, the collision is found before tokens and CI minutes are spent on
it, by a script and not by an awake orchestrator.

**Not the goal.**

- Serialising agents. The owner's standing direction (backlog #67, quoted in `docs/review-method.md` →
  *Running agents concurrently*) is to serialise the dangerous OPERATION and run the rest in parallel.
- A general lock manager. Agents never wait on a lock. A refused agent reports and ends its turn.
- Changing what CI runs, or the mutation coverage. The node's own sentence forbids that.
- The product's own concurrency. ADR-0001 (the job queue's leases) and ADR-0007 (artifacts are an
  append-only log; nothing coordinates writers) are about cloud jobs and artifacts. This spec is about the
  development harness and re-opens neither.

## 2. What was measured

All from `git` at `origin/master` `a26af4c6`, 2026-12-03, by the script described in §10.

**2.1 The window.** 37 first-parent merges to master since 2026-11-26 (per day: 2, 4, 8, 4, 6, 6, 4, 3).

**2.2 Which files the merges touch (MEASURED).**

| File | Merges that touch it, of 37 |
|---|---|
| `docs/backlog.md` | 34 |
| `docs/reviews/decision-scheme/decision-log.jsonl` | 26 |
| `scripts/mutations/expected_mutations.py` | 24 |
| `scripts/sweep-growth.jsonl` | 19 |
| `scripts/check-shipping-sets.py` | 13 |
| `.github/workflows/ci.yml` | 10 |

**2.3 Which files would actually conflict (MEASURED, a simulation).** "Touched by" overstates: git merges two
edits to different parts of one file. So for each of the 36 adjacent pairs of merges, the second merge was
replayed as if the first had not landed (`git merge-tree --write-tree --merge-base=<first> <first>^ <second>`),
which conflicts exactly where the two changes overlap.

| Result | Adjacent pairs, of 36 |
|---|---|
| would conflict | 26 |
| conflict ONLY in the four ledgers of backlog #811 | 19 |
| conflict in `docs/backlog.md` | 22 |
| conflict in `decision-log.jsonl` | 16 |
| conflict in `scripts/sweep-growth.jsonl` | 14 |
| conflict in `scripts/mutations/expected_mutations.py` | 3 |
| conflict in `scripts/check-shipping-sets.py` | 3 |

**2.4 What each fix would buy (MEASURED on the same 26 conflicting pairs).**

| Made conflict-free | Pairs still conflicting, of 26 |
|---|---|
| the two JSON-lines logs only | 22 |
| `docs/backlog.md` only | 16 |
| backlog + both logs | 7 |
| backlog + both logs + the mutation pins | 7 |

Two readings follow. First, the three append-only files are the whole of layer 1's measurable saving: 26
conflicting pairs become 7. Second, the mutation pins buy nothing more: 24 merges touch them, but they edit
different keys, and only 3 pairs overlap, each of which also conflicts elsewhere.

⚠ **Bound of this measurement.** It is a simulation over ADJACENT merges. It does not count the real DIRTY
transitions (that needs GitHub's event history, NOT MEASURED), it counts a pair that was never open at the
same time, and it misses a pair two merges apart. It ranks the files; it is not a forecast of hours saved.

**2.5 What the backlog changes are (MEASURED).** Over the 37 merges, 54 rows were ADDED and 76 rows were
MODIFIED in place (a status tick, a fold note); 10 merges did both. So one file per row must make an edit to
an existing row cheap too, not only an append.

**2.6 The CI queue (RECORDED, not re-measured).** One run is 39 jobs (38 sweep shards and `verify`); the
account ran exactly 20 jobs at once (`.github/workflows/ci.yml`, the CONCURRENCY comment at the shard
matrix, measured on PR #445). Backlog #811 records seven pull requests pushed within minutes on 12-03:
after an hour six of them had 1 to 7 of 40 checks done. No workflow file filters on `draft`, so a draft
pull request runs CI like any other (MEASURED by grep over `.github/workflows/`).

**2.7 Size.** `docs/backlog.md` is 1,881,541 bytes and 745 rows (MEASURED). An agent that needs one row
reads or greps a 1.9 MB file.

## 3. Layer 1 — separate where practical

### 3.1 Mechanism

A shared-truth ledger becomes a DIRECTORY of entries. Adding an entry adds a file. Two pull requests that
add different entries touch different paths, so git has nothing to merge. Every aggregate (the table, the
log in order, a total) is derived when it is read, by ONE loader per ledger that every reader calls.

The precedent is `docs/asks/` (one file per ask; `scripts/check-ask-store.py` reads the tree through
`git ls-tree`). Backlog #641 proposed the same shape for the dashboard entries and closed MOOT when that
file was retired; it named the backlog as "the likely second".

| Ledger | Becomes | Aggregate, derived at read |
|---|---|---|
| `docs/backlog.md` rows | `docs/backlog/<N>.md`, one row per file, the row's line unchanged | the loader splices the rows, in number order, into the table of a short `docs/backlog.md` that keeps the preamble, the header and the four small sections (`Bundles`, `Found during testing`, `Sequence`, `Notes`) |
| `docs/reviews/decision-scheme/decision-log.jsonl` | `docs/reviews/decision-scheme/log/<subject>.jsonl`, one file per SUBJECT (§9 Q3) | the loader concatenates the files |
| `scripts/sweep-growth.jsonl` | `scripts/sweep-growth/<date>-<subject>.json`, one record per file | the allowance is the sum over the files a branch adds |

**The loader returns the same text the single file holds today.** For the backlog that means the readers'
parsers do not change: each reader swaps its open call for the loader. The cutover commit proves it: the
loader's output for the new tree must equal the old file byte for byte.

**Row numbers get one allocator.** `scripts/ticket.py next-row` (the same script as layer 2) hands out the
next number under a file lock in the git common directory, which every worktree of this clone shares
(MEASURED: `git rev-parse --git-common-dir` in a linked worktree prints the main checkout's `.git`). The
floor is the highest of: the highest row on `origin/master`, the highest in any local branch, and the
highest already handed out. And because a row is now a file, two pull requests that still pick the same
number collide as an add/add conflict on one path, which git reports loudly; today git can merge two
different rows with one number silently, and only `batch-ci.py`'s postcondition P6 notices.

**Pins stay where they are.** `scripts/mutations/expected_mutations.py` and the edge pins in
`scripts/check-shipping-sets.py` are cross-entry invariants: a count must equal what it counts. §2.4
measured their conflicts at 3 of 36 pairs with no saving from moving them, so this spec does NOT migrate
them. Trigger to revisit: the §10 measurement, re-run after layer 1 ships, shows either file in more than 3
of the remaining conflicting pairs.

### 3.2 Migration cost — the readers, counted

Counted by `grep` over `scripts/`, `.github/`, `.claude/hooks/` and `.githooks/` at `a26af4c6`, then by
reading each hit's open site. "Content reader" means it opens the file and parses it; "path-keyed" means it
only names the path (a trigger, a scope list, a union policy). 110 mutation manifests exist; 5 name the
backlog file.

**`docs/backlog.md` — 7 content readers with 13 open sites, 6 path-keyed places.**

| Reader | What it does with the file | Open sites |
|---|---|---|
| `scripts/gen-backlog-page.py` | owns the row parser; also reads the file at an old commit (`git show <sha>:docs/backlog.md`) | 2 |
| `scripts/gen-features-page.py` | parses rows through `gen-backlog-page`'s parser | 2 |
| `scripts/goal-tree.py` | row fates, closed rows, open rows by node | 3 |
| `scripts/check-features.py` | areas and kind markers | 3 |
| `scripts/check-docs.py` | three checks over the table | 3 |
| `scripts/check-group-claims.py` | its own row parser | 1 |
| `scripts/check-backlog-closure.py` | its own row parser | 1 |

Path-keyed: `scripts/batch-ci.py` (`UNION_FILES`, the `rows` policy and postcondition P6: DELETED by this
layer, not migrated), `scripts/regen-pages.py` (the page registry's source list),
`scripts/check-reference-namespace.py` (its scope list and its per-file diff),
`scripts/check-review-recorded.py` (a doc list), `.claude/hooks/regen-backlog-page.sh` and
`.claude/hooks/regen-features-page.sh` (fire on a write to the path). Not readers of the live file, so not
counted: `scripts/mkt_seed_repo.py` (seeds a fixture repository) and 11 scripts that only mention the name
in a comment or a self-test string.

**`decision-log.jsonl` — 1 content reader, 2 path-keyed.** `scripts/check-decision-scheme.py` (`LOG`).
Path-keyed: `scripts/batch-ci.py` (the `records` policy, deleted) and `scripts/check-merge-ready.py` (an
exact-name pattern for the files a kept answer covers). ⚠ The reader depends on FILE ORDER (MEASURED:
`check-decision-scheme.py` lines 372, 455 and 789 say file order is the append order, used inside one
unit's group). One file per subject keeps that order inside the file. Whether any check needs the order
ACROSS subjects is NOT MEASURED; the plan must enumerate it before choosing the file name.

**`scripts/sweep-growth.jsonl` — 1 content reader, 2 path-keyed.** `scripts/check-sweep-growth.py`
(`LEDGER`; it compares the branch with its base and refuses an edited or removed base row). Path-keyed:
`scripts/batch-ci.py` (the `records` policy, deleted) and `.github/workflows/ci.yml` (runs the check).

**`scripts/mutations/expected_mutations.py` — 2 content readers.** `scripts/check-plan-code.py`
(`read_pins`) and `scripts/check-merge-ready.py` (reads it at the merge base and at the head). Listed for
completeness; not migrated (§3.1).

**Row-number race — the two ways out, and what each costs.**

| Way | Cost | Bound |
|---|---|---|
| Allocator at filing (recommended, §9 Q2) | one small command and a lock file; the brief tells an agent to call it | sees one clone on one machine; a second clone or a pull request from a fork is not covered |
| Number assigned at merge | every citation written before the merge (commit subjects, the PR title, review ids, the row's own cross-references) must be rewritten at merge; backlog #641's own row was renumbered by hand once, at a re-merge | removes the race entirely, on any machine |

Size ESTIMATE (not measured): the two logs are S each; the backlog is M to L, most of it the self-tests
and mutation manifests of the seven readers, not the loader.

### 3.3 Covers, bound, falsifier

- **Covers:** two pull requests that each ADD entries; two that edit DIFFERENT existing rows.
- **Bound:** two pull requests that edit the SAME row still conflict, which is a true conflict. A reader
  that is not switched to the loader reads a short file and must fail loudly, not report zero rows (each
  backlog reader already refuses an empty parse; the plan re-checks all seven). Pins are not covered.
- **FAILS IF:** after it ships, the §10 measurement finds a ledger path in any conflicting pair whose two
  merges only added entries or edited different rows; or the loader's text at the cutover commit differs
  from the old file by one byte; or two open branches hold the same new row number and nothing reports it.

## 4. Layer 2 — tickets for agents

### 4.1 Mechanism

Today a brief says in prose what an agent may edit ("You MAY edit … Do NOT edit …"). That declared plan
becomes a machine-readable REQUEST, and a deterministic script grants it.

- **Request.** The coordinator runs `scripts/ticket.py grant` before spawning: the worktree, the write set
  (paths or globs inside it), any named resource (§4.2), and an expiry.
- **Grant, all at once.** The script grants the whole request or nothing. A request that overlaps a live
  ticket's write set is refused with the name of the holder. Nobody ever holds one resource while waiting
  for another, so there is no deadlock (conservative two-phase locking).
- **A lease, not a lock.** A ticket expires. An expired ticket blocks nothing, so a dead agent cannot hold
  a file forever. The coordinator renews or releases it; removing the worktree releases it.
- **Stored under the git common directory**, so every worktree of this clone sees the same tickets and
  nothing is committed.
- **Enforced by a PreToolUse hook on `Edit` and `Write`.** The hook acts only when the hook input carries
  a non-empty top-level `agent_id`, which is how a subagent's call is told from the main session's
  (MEASURED on Claude Code 2.1.309, recorded in `scripts/check-agent-long-call.py`; the one reader is
  `check-usage-pace.sent_by_subagent`). It finds the checkout that contains the tool's `file_path`, finds
  the live ticket for that checkout, and refuses a path outside its write set. A path outside every
  checkout of this repository (a scratchpad) is always allowed.
- **Refused agents report and stop.** The refusal text says so. The orchestrator hears only about refusals.
- **An audit closes the gap the hook cannot see.** `scripts/ticket.py audit` compares what a worktree's
  branch actually changed (`git diff --name-only` against its base, plus uncommitted files) with its
  ticket. The coordinator runs it when an agent reports and before the push.

**Why the ticket is keyed on the WORKTREE and not on the agent.** The spawn hook runs before the child
exists, so it cannot know the child's `agent_id`; and whether the child's hook input carries the Agent
tool's `name` or a `cwd` is NOT MEASURED (the 11-01 measurement recorded `agent_id` and `agent_type`
only). `Edit` and `Write` carry an absolute `file_path`, and the checkout that contains it is a fact of
the filesystem. So the design needs only the two measured things: "a subagent made this call" and "this
is the file".

### 4.2 Named resources

The three operations `docs/review-method.md` lists as "must be serialised, none mechanically enforced"
become named, exclusive resources a ticket can hold: `postgres-roles`, `main-tree-git`,
`reviews-top-level`. Ports join the same table. A grant refuses a second holder. ⚠ The hook cannot enforce
these (they are done through Bash), so for a named resource the ticket is a RECORD that makes the grant
refuse; it does not stop an agent that ignores its brief.

### 4.3 Covers, bound, falsifier, cost

- **Covers:** two agents given overlapping files (refused at grant, before any tokens are spent); a
  subagent editing outside its brief through `Edit` or `Write` (refused at the call); a subagent writing
  in the main checkout with no ticket (hazard 2 of the review method).
- **Bound:** a write made by a Bash command is invisible to the hook; the audit sees it only after the
  fact. A file nobody declared is not protected. The main session is never refused. Tickets live in one
  clone. Codex runs outside Claude Code's hooks entirely.
- **What the measurement says it is worth:** after layer 1, 7 of 36 adjacent pairs still conflict, all on
  code or plan files (MEASURED, §2.4). That is the most this layer can remove from the conflict count. Its
  other value, the three serialised hazards, has no count.
- **FAILS IF:** a subagent's `Edit` or `Write` outside its ticket succeeds (a self-test on the measured
  payload shape, and one live probe from a real subagent before the hook is trusted); or two live tickets
  overlap; or two merged pull requests conflicted on a file that both tickets held; or the audit passes a
  branch whose diff names a file outside its ticket.
- **Cost (ESTIMATE):** L. A new script with a lease store, a hook, the audit, and a change to how every
  brief is written.

## 5. Layer 3 — a capacity check at the coordinator's own push and merge

### 5.1 Mechanism

Agents never push or merge; the coordinator does. So capacity that agents never touch is checked once, at
the coordinator's own action, against a declared RESOURCE TABLE (a small tracked data file):

| Resource | Limit (the starting value) | Source |
|---|---|---|
| CI runner slots | 20 at once | RECORDED, `ci.yml` (PR #445) |
| jobs in one pull-request run | 39 | RECORDED, backlog #641 |
| pull-request CI runs in flight | 1, plus one batch run (§9 Q6) | a decision |

`scripts/ci-capacity.py` reads the open pull requests and their in-flight runs (one `gh` query, as
`check-stalled-work.py` already makes) and answers whether one more run fits. It is called from the place
the coordinator already passes through on a push: the PreToolUse `Bash` hook that
`.claude/hooks/block-default-branch-push.sh` uses. A push to a branch with no open pull request starts no
CI and is never refused. A refusal names the override, as that hook's refusals do.

It replaces the interim rule in backlog #811 ("CI runs on the FRONT pull request only while landing a
queue"), which lives only in memory today. `scripts/batch-ci.py` stays the way to land a queue in one run.

### 5.2 Covers, bound, falsifier, cost

- **Covers:** the 12-03 event, seven runs started within minutes against 20 slots.
- **Bound:** the table is never complete; it lists what somebody thought of. It reads GitHub at one
  moment. Weekly usage is NOT added here: `scripts/check-usage-pace.py` already gates spawns on it, and a
  second mechanism for one concern is the smell §7 exists to catch.
- **FAILS IF:** the coordinator's push starts a pull-request run while the count in flight is at the
  limit and no refusal was printed; or `gh` cannot be reached and the check stays silent instead of
  saying NOT RUN.
- **Cost (ESTIMATE):** S to M.

## 6. Layer 4 — a symptom watch on every prompt

### 6.1 Mechanism

The net for whatever nobody declared. `scripts/check-stalled-work.py --hook` already runs on every prompt
(`.claude/hooks/stalled-work.sh`) and already reports a conflicting pull request with no CI (backlog #545).
Three symptoms are added to it, each derived, none taken from an agent's report:

| Symptom | Derived from |
|---|---|
| a pull request's checks pending far past normal | the same `gh` query; "normal" is the sweep's own measured end-to-end time, read from where it is recorded, never typed here |
| two open pull requests whose changed files overlap | the files each pull request changes, minus the layer 1 directories |
| two local branches that each add the same new backlog row number | `git ls-tree` over local branches; no network |

A quiet agent is already covered (signals (a) and (c) of that script) and is not added again.

### 6.2 Covers, bound, falsifier, cost

- **Covers:** a collision on a resource in no ticket and no table.
- **Bound:** it reports after the waste has started. It is advice on the prompt: it never blocks. It runs
  only when a prompt arrives, so it is silent while the coordinator is idle.
- **FAILS IF:** a seeded case of each symptom produces no line; or the check cannot run and prints nothing.
- **Cost (ESTIMATE):** S per symptom; the script, its hook and its self-test harness exist.

## 7. Coherence

### 7.1 Concern → mechanism

| Concern | Mechanism | Evidence |
|---|---|---|
| independent entries must not conflict | layer 1: one file per entry, one loader | §2.4: 26 pairs → 7 |
| one row number, one row | layer 1: the allocator, and add/add on one path | backlog #641: two pull requests both filed row 635 |
| two agents must not be given the same file | layer 2: the grant | §2.4: the 7 remaining pairs |
| an agent must not write outside its brief | layer 2: the hook, then the audit | review method, hazard 2 |
| CI must not be started past its capacity | layer 3: the capacity check | backlog #811, 12-03 |
| an undeclared collision must be seen | layer 4: the symptom watch | backlog #545 is the same shape |

Each concern has one mechanism. The audit and the hook serve one concern at two times (before the write,
after the work); that is the same split as a leading gate and a lagging check, and §4.1 says which is which.

### 7.2 What already does this, and why it is not enough

| New mechanism | What exists | Why it is insufficient |
|---|---|---|
| one file per entry | `scripts/batch-ci.py` `UNION_FILES` (line 103) resolves these conflicts by union | only inside a batch; a single pull request is still CONFLICTING on GitHub and gets no CI (backlog #545) |
| the allocator | `batch-ci.py` postcondition P6 (line 597) refuses a row number that appears twice | it fires at the batch, after both rows were written, cited and reviewed |
| the grant | the brief's prose; `.claude/inflight.jsonl` (`scripts/session-state.py` line 95) records what is in flight | prose is not checked; the in-flight ledger records work, not files |
| the hook | `.claude/hooks/agent-long-call.sh` uses the same `agent_id` seam | it bounds a call's duration, not its target |
| the capacity check | `.claude/hooks/block-default-branch-push.sh` gates a push by its branch | it does not look at CI |
| the symptom watch | `scripts/check-stalled-work.py` | it has none of the three symptoms; they are added to it, not built beside it |

`git`'s built-in `merge=union` attribute was considered for the three logs and rejected: backlog #641
records a union merge that dropped a heading, and whether GitHub's own mergeability check honours the
attribute is NOT MEASURED.

## 8. Slices, in order

Each slice is a branch and a pull request of its own, shippable alone.

| # | Slice | Size (ESTIMATE) | Measured effect |
|---|---|---|---|
| S1 | **Backlog: one file per row, the loader, the row-number allocator**; delete the `rows` union policy and P6 | M–L | 26 conflicting pairs → 16, alone; one row is a small file, not 1.9 MB |
| S2 | **The two JSON-lines logs** to directories; delete the `records` policy | S + S | with S1: 16 → 7 |
| S3 | **Symptom watch**: the three symptoms | S | none claimed; it is the net |
| S4 | **Capacity check** at the coordinator's push and merge | S–M | prevents the 12-03 event |
| S5 | **Tickets**: grant, lease store, audit | M | at most the 7 remaining pairs; the three hazards |
| S6 | **Tickets**: the PreToolUse refusal hook, after a live probe | M | makes S5 binding for `Edit` and `Write` |

**S1 first, because it is the largest single measured saving.** No other single change removes more than 4
of the 26 pairs. S2 is cheaper and could go first to prove the pattern on one reader (§9 Q4). S1 and S2
together are the result that matters; either alone leaves most pairs conflicting, because one conflicting
file is enough to stop a pull request's CI.

**After S2, measure again** (§10) before building S5 and S6. If the remaining conflicts are as few as the
simulation says, the hook may not be worth its cost (§9 Q5).

## 9. Open decisions for the owner

**Q1. What shape does the backlog take?**
- A. One Markdown file per row under `docs/backlog/`, and a short `docs/backlog.md` that keeps the header
  and the small sections; one loader returns today's text. **Recommended.** It keeps Markdown (the
  2026-09-10 decision), and readers keep their parsers.
- B. Keep the single file and rely on batch landing and the interim rule. No migration; the 22 conflicting
  pairs stay.

**Q2. How is the row-number race removed?**
- A. An allocator at filing time, under the git common directory. **Recommended.** Cheap; covers every
  worktree of this clone.
- B. The number is assigned at merge. Removes the race everywhere, but every citation written before the
  merge must be rewritten.
- C. Neither: one file per row turns a duplicate into a loud add/add conflict, and that is accepted.

**Q3. How fine is the decision log split?**
- A. One file per SUBJECT, records inside in append order. **Recommended.** It keeps the file order the
  reader relies on inside a unit; a subject is one branch's work.
- B. One file per RECORD, ordered by a timestamp in the name. Fully commutative, but the order becomes a
  declared value instead of a property of the file.

**Q4. Which slice ships first?**
- A. S1, the backlog. **Recommended**: the largest measured saving (26 → 16 alone).
- B. S2, the two logs: the smallest change (one reader each), proves the loader pattern first, 26 → 22.

**Q5. How much of the ticket layer is built?**
- A. S5 now in its order (grant and audit), and S6 (the refusal hook) only after the re-measurement and a
  live probe of the hook input. **Recommended.**
- B. S5 and S6 together, without waiting.
- C. No tickets: layers 1, 3 and 4 only, and revisit if the re-measurement shows more than the 7 pairs.

**Q6. How many pull-request CI runs may be in flight?**
- A. One, plus one batch run. **Recommended.** One run already needs 39 jobs against 20 slots, and
  `batch-ci.py` lands a queue in one run.
- B. Two.
- C. No limit once layer 1 ships (runs are no longer voided by each merge, only queued).

**Q7. What does the capacity check do when the limit is reached?**
- A. Refuse the push, with a named override in the refusal text. **Recommended**: the same shape as the
  default-branch push hook.
- B. Warn only.

## 10. Verification — how each claim is re-measured

The §2 numbers come from one script (kept in the session scratchpad for this draft; S1's plan moves it
into `scripts/` with a self-test so the falsifiers of §3.3 can be run by anyone). It lists the first-parent
merges since a date and, for each adjacent pair, runs the `git merge-tree` replay of §2.3. It reads only
`git`. It is re-run after S2 ships, over the merges since that ship date, and the result is written into
the backlog row with its commit.

**NOT MEASURED, stated once:**

1. Real DIRTY transitions and CI restarts per file (needs GitHub's event history).
2. Whether a subagent's PreToolUse hook input carries `cwd` or the Agent tool's `name`.
3. Whether GitHub's mergeability check honours `merge=union`.
4. Whether any decision-log check depends on record order ACROSS subjects.
5. Hours or tokens saved. §2 ranks causes; it does not price them.
6. The size of each slice; every size above is an estimate.

## Prior art

`python3 scripts/prior-art.py --decisions ticket lease allocator UNION_FILES "one file per" merge=union`,
run at `a26af4c6` over 3,950 documents:

- **ADR-0001** (hand-rolled Postgres job queue): lease fencing for cloud jobs. Same word, different
  domain; the lease-with-expiry idea is borrowed, nothing is re-decided.
- **ADR-0007** (artifacts are an append-only log; nothing coordinates writers): the product's answer to
  concurrent writers is the one layer 1 copies for the harness, an append-only store of separate entries.
- Specs from stage 1D to 1F (reservations, leases): product money paths, not the harness.
- No ADR or spec about agent tickets, a row-number allocator or a CI capacity check was found.

Found by reading, outside that search: backlog #67 and `docs/review-method.md` → *Running agents
concurrently* (classify the operation; three serialised hazards, none enforced); backlog #641 (one file
per entry, closed MOOT); backlog #534 (`batch-ci.py`, the union policies and their postconditions);
backlog #545 (no CI on a conflicting pull request); backlog #359 (the typed mutation total removed
because every pair of pull requests collided on one line); `docs/asks/` (the one-file-per-entry store).
