# Concurrency control for parallel agents and pull requests

> **Anchor:** `dev-speed` — **ADR:** none
> **Goal:** A change gets its verdict as fast as the evidence allows, with mutation coverage identical.

**Status:** 🟠 current — APPROVED by the owner 2026-12-03 15:48 on the walkthrough page (Q1 D, Q2 A, Q3 A — each the
recommended option; §9 records the answers). Written for backlog #811; review rounds 1 to 3 are folded (§11
to §13); ⟳ 2026-12-09: slices S1 and S1b are built and merged (the CI capacity gate and the shared ci-heavy concurrency group, pull requests #698 to #723). This is a Phase 1 artifact. The owner's approval on the walkthrough page
(`docs/explainers/2026-12-03-brief-concurrency-control-spec-walkthrough.html`) is the gate. §9 lists three
questions for the owner, each with options and a recommendation, and four decisions the coordinator made.
Measurements were taken at `origin/master` `a26af4c6`; every number says whether it is MEASURED, RECORDED
elsewhere, or an ESTIMATE. Every MEASURED number in §2 is printed by the command in Appendix A.

## In plain words

Several agents work at once, each in its own worktree, and each opens a pull request. They still collide in
two ways. First, every pull request starts a CI run of 39 heavy jobs, and the account runs 20 jobs at a time,
so runs started together starve each other. Second, every pull request appends to the same few files (the
backlog, the review decision log and the sweep-growth ledger), so whichever merges first makes the others
conflict with master. GitHub runs no CI on a conflicting pull request, so each must merge master in and start
its CI again.

Today only memory and written rules notice this. This spec replaces them with four layers:

1. **Separate.** Make the shared files stop being shared: one file per entry, so two pull requests that each
   add an entry never touch the same file.
2. **Tickets.** A small deterministic script hands out the few resources that only one agent may use at a
   time (the main working tree, the Postgres roles, a port). Ordinary source files get no ticket: git already
   merges two edits to different parts of one file.
3. **Capacity.** Before a command that starts a CI run, a check compares what is already running with a
   limit. It sees the commands an agent types, not every way a run can start (§5.4 lists what it misses).
4. **Symptom watch.** On every prompt, a check looks for the signs of a collision nobody declared.

The recommended first slice is layer 3, the capacity gate. It is the only slice aimed at what happened on
12-03, it is small, and it depends on no other decision (§8).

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

All from `git` at `origin/master` `a26af4c6`, by the command in Appendix A, re-run for this fold on
2026-12-03. It prints every MEASURED number in §2.1 to §2.5.

**2.1 The window (MEASURED).** The 42 commits `f9979fa0..a26af4c6` on master's first-parent line: every
commit made on or after 2026-11-26 00:00 PST (per day: 7, 4, 8, 4, 6, 6, 4, 3). Each has ONE parent: a pull
request lands here as a squash commit, so `git log --merges` finds none, and "commit" below means one
landed pull request. The command asserts this.

⚠ The first draft said "37 merges". It selected with `--since=2026-11-26`, which git reads as that date at
the CURRENT time of day, so the count depended on when it was run. The window is now a commit range, which
cannot move. Every number below is from the re-run and replaces the draft's.

**2.2 Which files the commits touch (MEASURED).**

| File | Commits that touch it, of 42 |
|---|---|
| `docs/backlog.md` | 39 |
| `docs/reviews/decision-scheme/decision-log.jsonl` | 30 |
| `scripts/mutations/expected_mutations.py` | 28 |
| `scripts/sweep-growth.jsonl` | 19 |
| `scripts/check-shipping-sets.py` | 15 |
| `.github/workflows/ci.yml` | 12 |

**2.3 Which files would actually conflict (MEASURED, a replay).** "Touched by" overstates: git merges two
edits to different parts of one file. So for each of the 41 adjacent pairs of commits, the second was
replayed as if the first had not landed (`git merge-tree --write-tree --merge-base=<first> <first>^
<second>`), which conflicts exactly where the two changes overlap.

| Result | Adjacent pairs, of 41 |
|---|---|
| would conflict | 29 |
| conflict in nothing but the backlog, the two logs and the two pin files | 21 |
| conflict in `docs/backlog.md` | 25 |
| conflict in `decision-log.jsonl` | 18 |
| conflict in `scripts/sweep-growth.jsonl` | 14 |
| conflict in `scripts/mutations/expected_mutations.py` | 5 |
| conflict in `scripts/check-shipping-sets.py` | 3 |
| conflict in `.github/workflows/ci.yml` | 1 |

**2.4 What each separation would buy (MODELLED from the same 29 conflicting pairs, not measured on an
implementation).** The 29 pairs and the files each conflicts in are MEASURED. The rows below are
arithmetic on those sets: a path is struck from each pair's conflict set and the pairs with nothing left
are counted. That assumes every conflict on the struck path disappears and that the new shape adds none
(a conflict in the short `docs/backlog.md` that remains, or between two loaders, is not modelled). Two
columns, because one file per row does not remove a conflict between two commits that edit the SAME row.
What the replay measures there is narrower than that: 6 of the 25 backlog pairs are pairs in which the
backlog conflicts AND both commits changed at least one common row. It does not show that the conflicting
hunk is in that row. So the second column is a model too; it is the one to read for the backlog.

| Made conflict-free | Pairs still conflicting, if every conflict on the path vanished (MODELLED) | …if a pair whose two commits changed a common backlog row still conflicts (MODELLED) |
|---|---|---|
| nothing (today) | 29 | 29 |
| the two JSON-lines logs only | 25 | 25 |
| `docs/backlog.md` only | 19 | 21 |
| backlog + both logs | 10 | 12 |
| backlog + both logs + the two pin files | 8 | 10 |

Three readings. First, in this model neither separation is worth much alone: the logs remove 4 pairs, the
backlog 8, both together 17. One conflicting file is enough to stop a pull request's CI, so the parts add up only
together. Second, the pin files buy 2 more pairs, not none (the draft said none on its smaller window).
Third, no log line was edited or removed in the window (MEASURED: 0), so for the logs "every conflict
vanishes" holds when each RECORD is its own file; with one file per SUBJECT (§9 D1), two commits that append
to one subject's file still conflict, and how many of the 18 pairs that is was NOT MEASURED.

⚠ **Bound of this measurement.** It is a replay over ADJACENT landed commits. It does not count the real
DIRTY transitions (that needs GitHub's event history, NOT MEASURED), it counts a pair that was never open
at the same time, it misses a pair two commits apart, and it cannot see a pull request that conflicted and
never landed. It ranks the files. It is not a forecast of hours saved, and it is not a measurement of
agents working at the same time.

**2.5 What the backlog changes are (MEASURED).** Over the 42 commits, 57 rows were ADDED and 81 rows were
MODIFIED in place (a status tick, a fold note); 12 commits did both. So one file per row must make an edit
to an existing row cheap too, not only an append.

**2.6 The CI queue.**

- One pull-request run is 39 heavy jobs: `verify` and 38 sweep shards (MEASURED: the shard matrix in
  `.github/workflows/ci.yml` lists 38). `ci.yml` also declares `mutation-sweep-complete`, and
  `schema-gates.yml` adds one job, so a pull request shows about 40 checks.
- The account ran exactly 20 jobs at once (RECORDED, `ci.yml`, the CONCURRENCY comment at the shard matrix,
  measured on PR #445). One run alone therefore fills every slot.
- A push to master runs 2 jobs (`verify` and `schema-gates`; the sweep jobs are skipped there by their
  `if:`). A push to `batch/**` runs the full sweep. The nightly schedule is capped at 12 shards at once.
  (MEASURED by reading the two workflow files.)
- What starts a pull-request run (MEASURED: both workflows trigger on `pull_request` and declare no
  `types:`, so GitHub's default applies: opened, synchronize, reopened). No workflow filters on `draft`, so
  a draft pull request runs CI like any other.
- `ci.yml` already has a `concurrency:` group, keyed per event and per ref, with `cancel-in-progress` for
  pull requests (MEASURED, its `concurrency:` block): a new push to one pull request replaces THAT pull request's
  run. It serialises nothing across pull requests.
- **The 12-03 incident is RECORDED, not measured.** The session that opened backlog #811 recorded seven
  pull requests pushed within minutes, and after an hour six of them had 1 to 7 of 40 checks done. Seven
  runs are 273 heavy jobs against 20 slots (arithmetic on the figures above). ⚠ This fold could not verify
  the incident from the repository: no GitHub calls were allowed, and backlog row 811 is on no branch yet
  (MEASURED: no ref's `docs/backlog.md` holds a row 811). How the seven runs were started (a push, or
  opening the pull request) is NOT MEASURED.

**2.7 Size.** `docs/backlog.md` is 1,881,541 bytes and 745 rows (MEASURED). An agent that needs one row
reads or greps a 1.9 MB file. The rows are in two tables: 742 in `## Items` (six columns) and 3 (rows 9, 10
and 11) in `## Found during testing` (three columns). The Items table is not in number order: it has 19
adjacent inversions (RECORDED, round 1 Claude half, C-H3). No row number appears twice (MEASURED).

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
| `docs/backlog.md` rows | `docs/backlog/<N>.md`, one row per file (shape below) | the loader splices the rows into the two tables of a short `docs/backlog.md` |
| `docs/reviews/decision-scheme/decision-log.jsonl` | `docs/reviews/decision-scheme/log/<subject>.jsonl`, one file per SUBJECT (§9 D1) | the loader concatenates the files, sorted by file name |
| `scripts/sweep-growth.jsonl` | `scripts/sweep-growth/<date>-<subject>.json`, one record per file | the allowance is the sum over the files a branch adds |

**The shape of a row file.** Three parts, so that the file says where it belongs and still renders as a
table on GitHub:

1. One comment line: the row's SECTION (`items` or `found-during-testing`) and, for a row that existed at
   the cutover, its ORDER (its position in that table on the cutover commit).
2. The two header lines of its section's table. With them GitHub renders the file as a one-row table;
   without them it shows a line of literal pipes.
3. The row's own line, unchanged.

**The loader.** For each section it takes that section's files, sorts them by order and then by number (a
row filed after the cutover has no order and sorts last, by number), strips parts 1 and 2, and splices the
row lines at that section's marker in the short `docs/backlog.md`, which keeps the preamble, both table
headers and the `Bundles`, `Sequence` and `Notes` sections. The result is the text the single file holds
today, so the readers' parsers do not change: each reader swaps its open call for the loader.

**The cutover proof.** The loader's output for the new tree must equal the old file byte for byte. The
order key and the section are what make that possible with a table that is not in number order and a
second table of a different width (X2, C-H3).

**Reading an old commit.** `gen-backlog-page.py` builds each row's history by walking `git log --
docs/backlog.md` and reading the file at each commit (`attach_history`). After the cutover a row-only
commit never touches that path. So the loader takes a commit: if that commit's tree has `docs/backlog/`,
it splices from that tree; otherwise it returns that commit's `docs/backlog.md`. The history walk lists
commits that touch EITHER path, and the page's "last changed" time reads the newest of the short file and
the row files. This is a named open risk of the slice (§3.3), because its cost on 745 files per commit is
NOT MEASURED.

**Citations.** A citation by number ("backlog #641") is unaffected: the generated page resolves it, and
`docs/backlog/641.md` now resolves it too. `docs/backlog.md` stays at its path, so a link to the file still
opens; it opens the preamble and a pointer, not the rows. A citation by LINE into the file breaks, and such
citations exist (MEASURED: `git grep -n 'backlog\.md:[0-9]' a26af4c6 -- docs scripts` prints 222 lines in
163 files: 154 under `docs/reviews/`, 5 under `docs/explainers/`, 3 under `docs/superpowers/`, and
`docs/dashboard-entries.md`; none under `scripts/`. 3 of those lines also carry a `#L<n>` link.) Round 1's
fold wrote "0 files" here; that was false. After the cutover each of these names a line of the short
file, which holds no rows. They are NOT rewritten: nearly all are review records, which are not edited
after filing, and a line number in a file that grows already goes stale when a row is inserted above it.
What still resolves is the row NUMBER, where the citing sentence gives one; how many of the 222 lines
give one is NOT MEASURED.

**Row numbers get one allocator.** `scripts/ticket.py next-row` (the same script as layer 2) hands out the
next number under a file lock in the git common directory, which every worktree of this clone shares
(MEASURED: `git rev-parse --git-common-dir` in a linked worktree prints the main checkout's `.git`). The
floor is the highest of: the highest row on `origin/master`, the highest in any local branch, and the
highest already handed out.

**P6 is replaced, not deleted.** Today `batch-ci.py`'s postcondition P6 refuses a row number that appears
twice in the assembled tree. The allocator cannot stand in for it: it sees one clone, not a fork or a
number typed by hand, and git merges two IDENTICAL added files without a conflict. So the loader has a
whole-tree validation: every file under `docs/backlog/` is named `<N>.md`, holds exactly one row line whose
number is N, carries the header of the section it names, and no number appears in two sections. CI runs it
on every pull request, and `batch-ci.py` runs it on the assembled tree in P6's place. P6 is removed only in
the commit that adds the validation and a mutation that kills it. Two different rows under one number are
one path with two contents, which git reports as a conflict.

**Pins stay where they are.** `scripts/mutations/expected_mutations.py` and the edge pins in
`scripts/check-shipping-sets.py` are cross-entry invariants: a count must equal what it counts. §2.4
measured them at 2 of the 29 pairs once the three ledgers are separated, so this spec does NOT migrate
them. Trigger to revisit: the post-migration replay (§10; Appendix A as written cannot read the migrated
ledgers) shows either pin file in more than 3 of the pairs that still conflict.

### 3.2 Migration cost — the readers

Found by `grep` over `scripts/`, `.github/`, `.claude/hooks/` and `.githooks/` at `a26af4c6`. "Content
reader" means it opens the file and parses it; "path-keyed" means it only names the path (a trigger, a
scope list, a union policy).

**`docs/backlog.md` — 7 content readers FOUND; a lower bound, not a count of all readers.** The draft
counted "13 open sites" and round 1's fold "27 lines"; neither came with a query (X7, X2-7). The query is
now stated: `git grep -nE 'read_text|"show"' a26af4c6 -- 'scripts/*.py' | grep -i backlog` prints 35 lines
in 11 files (MEASURED). 31 are in the seven readers below, self-tests included. The other 4 were read one
by one and are not reads of the live file: `gen-goals-page.py` (reads the SOURCE of `gen-backlog-page.py`),
`check-merge-ready.py` (reads the pin file; "backlog" is in a comment), `batch-ci.py` and
`mkt_seed_repo.py` (fixture repositories in a self-test). ⚠ The query sees only a line that names both a
read call and the word. It misses a read through a variable (`check-docs.py` passes a path into a
function) and any reader outside `scripts/*.py`, so the complete list is NOT MEASURED and is the first
task of the slice's plan.

| Reader | What it does with the file | Lines the query prints |
|---|---|---|
| `scripts/gen-backlog-page.py` | owns the row parser; reads the file at old commits for row history | 21 (1 is the history read; most of the rest are its self-test) |
| `scripts/gen-features-page.py` | parses rows through `gen-backlog-page`'s parser | 1 |
| `scripts/goal-tree.py` | row fates, closed rows, open rows by node | 3 |
| `scripts/check-features.py` | areas and kind markers | 3 |
| `scripts/check-docs.py` | checks over the table | 1 found; reads through a variable |
| `scripts/check-group-claims.py` | its own row parser | 1 |
| `scripts/check-backlog-closure.py` | its own row parser | 1 |

**Path-keyed, 7 places.** `scripts/batch-ci.py` (`UNION_FILES`, the `rows` policy: removed; P6: replaced,
§3.1), `scripts/regen-pages.py` (the page registry's source list), `scripts/check-reference-namespace.py`
(its scope list and its per-file diff), `scripts/check-review-recorded.py` (it derives the documents a
gate is bound to from the gate's own code, so re-pointing a gate at the directory changes what a review
must cover; the `docs/backlog.md` literal at its line 1638 is a self-test fixture), the two hooks
`.claude/hooks/regen-backlog-page.sh` and `.claude/hooks/regen-features-page.sh` (fire on a write to the
path), and **5 of the 110 mutation manifests**, which name the backlog file in a mutation's anchor or
case and must move with their reader (MEASURED: `git grep -l 'backlog\.md' -- scripts/mutations/*.json`).
Not readers of the live file: `scripts/mkt_seed_repo.py` (seeds a fixture repository).

**`decision-log.jsonl` — 1 content reader, 2 path-keyed.** `scripts/check-decision-scheme.py` (`LOG`).
Path-keyed: `scripts/batch-ci.py` (the `records` policy, removed) and `scripts/check-merge-ready.py` (an
exact-name pattern for the files a kept answer covers). ⚠ The reader depends on FILE ORDER (MEASURED:
`check-decision-scheme.py` lines 372, 455 and 789 say file order is the append order, used inside one
unit's group). One file per subject keeps that order inside the file. Whether any check needs the order
ACROSS subjects is NOT MEASURED (§9 D1 says what happens if one does).

**`scripts/sweep-growth.jsonl` — 1 content reader, 2 path-keyed, 1 described writer.**
`scripts/check-sweep-growth.py` (`LEDGER`; it compares the branch with its base and refuses an edited or
removed base row). Path-keyed: `scripts/batch-ci.py` (the `records` policy, removed) and
`.github/workflows/ci.yml` (runs the check). `scripts/sweep-costs.py`'s docstring tells a refresh pull
request to append its own row to this file; that instruction changes with the ledger's shape (X2-7).

**The two pin files — not migrated, but they have readers.** `scripts/check-merge-ready.py` and
`scripts/check-plan-code.py` read `scripts/mutations/expected_mutations.py` (their `PINS_FILE`), and
`scripts/check-selftest-counts.py` names it (MEASURED: `git grep -n expected_mutations a26af4c6 --
'scripts/*.py'`, 3 files). Nothing here changes them; they are listed because a later decision to migrate
the pins (§3.1's trigger) starts from this list.

**Row-number race — the two ways out, and what each costs.**

| Way | Cost | Bound |
|---|---|---|
| Allocator at filing (decided, §9 D3) | one small command and a lock file; the brief tells an agent to call it | sees one clone on one machine; a second clone or a pull request from a fork is not covered |
| Number assigned at merge | every citation written before the merge (commit subjects, the PR title, review ids, the row's own cross-references) must be rewritten at merge; backlog #641's own row was renumbered by hand once, at a re-merge | removes the race entirely, on any machine |

Size ESTIMATE (not measured): the two logs are S each; the backlog is M to L, most of it the self-tests
and mutation manifests of the seven readers and the old-commit loader, not the splice.

### 3.3 Covers, bound, falsifier, open risks

- **Covers:** two pull requests that each ADD entries; two that edit DIFFERENT existing rows.
- **Bound:** two pull requests that edit the SAME row still conflict, which is a true conflict (6 of the
  25 backlog pairs changed a common row, §2.4). A reader that is not switched to the loader reads a short file and must fail
  loudly, not report zero rows (each backlog reader already refuses an empty parse; the plan re-checks all
  seven). Pins are not covered. The replay cannot see two OPEN branches, so a duplicate number between
  open branches is the validation's and layer 4's to report, not this falsifier's.
- **FAILS IF:** the loader's text at the cutover commit differs from the old file by one byte; or the
  validation passes a tree with a misnamed row file, a file whose row number is not its name, or one
  number in two files; or, after it ships, the post-migration replay (§10) finds a ledger path in a
  conflicting pair whose two commits only added entries or edited different rows. ⚠ Appendix A as written
  cannot observe this: it knows the three old paths only (X2-6).
- **Open risk 1, the old-commit loader.** FAILS IF the generated page's history for any row differs,
  for commits before the cutover, from the history the page shows today; or a commit after the cutover
  that changes only a row file is missing from that row's history. Its cost per commit is NOT MEASURED.
- **Open risk 2, the GitHub view.** The single rendered table is gone (§9 Q2 says so on the card). The
  generated backlog page is the full view. Nothing falsifies a reading habit; the owner decides it.

## 4. Layer 2 — tickets for exclusive resources

### 4.1 What a ticket is for, and what it is not for

Round 1 found that the draft's tickets, which listed the FILES an agent may write, would refuse most pairs
of build agents (C-H4): the pin files are touched by 28 and 15 of 42 commits but conflict in 5 and 3 of 41
pairs, because git merges at the level of a hunk and a ticket compares file names. It also found that no
such list exists today: briefs carry "Do NOT edit" lists, not allow lists (22 of 116 briefs against 3,
C-M1), so every brief would need a list written from scratch, and a file the list forgot would cost an
agent restart.

So tickets cover only **declared EXCLUSIVE resources**: things two agents cannot share even when they
change different lines. Ordinary source files are left to git's merge, and a real overlap between two open
pull requests is reported by layer 4, with the same instrument §2.3 used.

| Resource | Why exclusive | Who takes it |
|---|---|---|
| `main-tree` | `git` in the main working tree moves the checkout every agent's worktree hangs off (hazard 2 of the review method) | the coordinator's grant, for an agent that must work there |
| `postgres-roles` | role work on the one local database (hazard 1) | `scripts/check-schema-gates.sh` takes it itself for its run |
| `reviews-top-level` | writes at the top of `docs/reviews/` during a Codex run (hazard 3) | `scripts/codex-review.py` takes it itself for its run |
| `port:<n>` | one listener per port | the coordinator's grant, or the script that binds the port |
| `entry:<ledger>/<id>`: one EXISTING entry of a separated ledger (layer 1) | two editors of one entry conflict on its lines (§2.3's 6 same-row pairs) | the coordinator's grant, for an agent whose brief edits that entry (ticking a row, say) |

**The three ledgers are not coordinator-only today** (C3-H2). They are written by the coordinator and, when a
brief allows it, by build and fold agents: `check-sweep-growth.py` (backlog #755) refuses a pull request whose
own diff does not record its sweep growth, so an agent that adds a mutation must write `sweep-growth.jsonl` to
get its gate green. ESTIMATE, from this session's 29 landing files and 120 briefs (scratchpad, not a tracked
corpus): 4 of 29 landings record a subagent writing a ledger itself (three `sweep-growth.jsonl` rows, one
`docs/backlog.md` edit of an existing row plus a new row); 51 of 120 briefs mention `docs/backlog.md`, 33
`sweep-growth.jsonl`. So a rule that refused every subagent write to a ledger would refuse roughly one build or
fold agent in seven mid-task, on a write its brief authorised. The rule is therefore narrower:

- **Once a ledger is separated (S2, S3), ADDING an entry file is allowed to anyone**: that is the commutative
  write layer 1 exists to make safe. An EDIT of an entry that exists on the base branch is refused to a
  subagent unless it holds that entry's `entry:` ticket. An entry the agent's own branch added is its own and
  may be edited.
- **Until a ledger is separated, it is handled as today**: a brief may let its agent write it, nothing refuses
  the write, and the audit (§4.2) lists it to the coordinator when the agent reports. S6 ships after S2 and S3
  (§8); a ledger not yet separated when S6 ships is not covered by its rule (a).
- **The residual round trip** (an agent refused, reporting, and a coordinator turn granting the entry) falls on
  an agent that edits an existing entry its brief did not grant. ESTIMATE: 1 of the 29 landings (the backlog
  row tick above); NOT MEASURED on the separated shape.

A script that performs a hazardous operation takes and releases its own resource (C-M4). That is
enforcement, not a record: it does not depend on a hook seeing a shell command.

### 4.2 Mechanism

- **`scripts/ticket.py grant <resource> --holder <label>`** grants the resource or refuses with the name
  of the live holder. One request names all the resources it needs and gets all or none, so nobody holds
  one resource while waiting for another, and there is no deadlock.
- **Atomic.** Every read-check-write of the ticket store (grant, release, revoke, bind, `next-row`) runs
  under ONE `flock` on one lock file in the git common directory. A self-test races two grants for one
  resource and requires exactly one winner (X4, C-M3).
- **Held until it is given up; a clock never frees it** (X2-3). Round 1's fold re-granted a ticket once
  its expiry and a last-seen interval had passed. That displaces a holder that is still working: an agent
  inside one long shell call, or one that left a background process, makes no checked call, so "last
  seen" is not a heartbeat, and refusing the old holder's NEXT checked write does not stop a process that
  is already writing. So a grant for a held resource succeeds in three cases only:
  1. the holder RELEASED it;
  2. the holder is PROVABLY GONE. A script that takes its own resource records its process id and that
     process's start time. The grant looks the process up; no process with that id and start time means
     the holder ended. An agent holder has no such proof: this spec knows no signal a script can read that
     shows a subagent has ended (NOT MEASURED), so case 2 never applies to an agent's ticket;
  3. the coordinator REVOKED it: `scripts/ticket.py revoke <resource> --reason <text>`. It is refused
     while a script holder's process is still running. For an agent's ticket it is the coordinator's
     statement that the agent has ended; the script cannot check that statement. ⚠ **Who called it is not
     visible to the script** (C3-M1): `agent_id` is a field of the hook payload, not of the environment a
     `python3 scripts/ticket.py revoke` process runs in. So the refusal from a subagent is a `Bash`
     PreToolUse hook on the OUTER command text (a `Bash` payload carries `agent_id`, MEASURED), and it is
     best-effort with §5.1's bound: `python -c`, a wrapper script or an alias is not seen. The backstop is
     the record: every revoke stores when, why, and the caller's `agent_id` when the hook saw one (else
     `unknown`), and `ticket.py list` prints every revoke since a given time.
- **Stale is reported, never acted on.** A ticket carries a stale-after time and a last-seen time
  (scripts stamp it while they run; the hook stamps it on each call it checks). A refused grant prints
  the holder, how long ago it was last seen, and whether it is past stale-after. Nothing else reads them.
- **What this costs.** An agent that dies without releasing (killed, crashed, out of budget) blocks its
  resource until the coordinator revokes. So for agent-held tickets the coordinator must act; round 1's
  "the coordinator does not have to be awake" (C-M2) no longer holds for that case. A script that dies is
  freed by case 2 without anyone.
- **On the enforcement path, age never refuses a holder.** A bound holder's write is allowed and stamped
  until its ticket is released or revoked. After a revoke its next checked write is refused and it is
  told to report and stop.
- **Identity is bound at first use** (C-H5). A grant creates an UNBOUND ticket: the coordinator cannot
  know the child's `agent_id` before the child exists. The first subagent call that needs the resource
  binds the ticket to that call's `agent_id`, under the lock; a later call with a different `agent_id` is
  refused. Two agents in one worktree therefore hold different tickets or none. Before binding, any one
  subagent can take the ticket: that is the bound, and it is stated in the grant's output.
- **Enforced by a PreToolUse hook on `Edit` and `Write`, for a subagent only.** It refuses (a) an EDIT of a
  separated ledger's entry that exists on the base branch, in any checkout, by a subagent that does not
  hold that entry's `entry:` ticket (adding a new entry file is allowed; a ledger not yet separated is not
  covered, §4.1), and (b) a
  write under the main working tree by a subagent that does not hold `main-tree`. Paths are compared after
  resolving symbolic links on both sides (the file's real directory against each checkout's real root), so
  a link inside a worktree that points into the main tree is judged by where it lands. A path outside
  every checkout of this repository (a scratchpad) is always allowed.
- **⚠ The hook rests on a fact that is NOT MEASURED.** A subagent's `Bash` payload carries a non-empty
  top-level `agent_id` and the main session's does not (MEASURED on Claude Code 2.1.309, recorded in
  `scripts/check-agent-long-call.py`). Whether `Edit` and `Write` payloads carry it, and the shape of their
  `file_path`, is NOT MEASURED (X5). The hook is not built until the probe below passes.
- **An audit for what the hook cannot see.** `scripts/ticket.py audit --since <sha>` (the checkout's HEAD
  when the agent was spawned) lists the ledger files (and, once separated, the entry files) the agent changed, across four sets, each
  named: committed since that commit, staged, unstaged, and untracked. The coordinator runs it when an
  agent reports.
- **Stored under the git common directory**, so every worktree of this clone sees the same tickets and
  nothing is committed.

### 4.3 Covers, bound, falsifier, cost

- **Covers:** two holders of one exclusive resource (the second is refused at the grant, or at the
  script's start); a subagent's `Edit` or `Write` that edits an existing entry of a separated ledger
  without its `entry:` ticket, or writes into the main tree without `main-tree`.
- **Bound:** two agents changing the same lines of an ordinary file are NOT covered here (layer 4 reports
  the pair). A write made by a shell command, `python -c` or a `git` operation is invisible to the hook;
  the audit sees it only after the fact, and only for the ledgers. The main session is never refused.
  Tickets live in one clone. Codex runs outside Claude Code's hooks; it is covered only where its wrapper
  takes a resource. An unbound ticket can be taken by any one subagent. A revoke is only as true as the
  coordinator's belief that the agent ended: revoking a live agent's ticket re-creates the overlap, and
  a call already running is not stopped. A script that exits and leaves a background child still writing
  counts as gone. A ledger not yet separated is not covered by the hook at all (§4.1). The refusal of a
  subagent's `revoke` sees the outer command only.
- **What the measurement says it is worth:** nothing in the conflict count. After layer 1, 12 of 41 pairs
  still conflict, on code, plan and pin files, and this layer no longer claims them. Its value is the
  three hazards the review method says nothing enforces, which have no count.
- **The probe that gates the hook.** One real subagent, spawned by the Agent tool, with a marker hook that
  dumps its stdin, makes four calls: an `Edit`, a `Write`, a `Bash` write, and a `Write` through a
  symbolic link that points outside its worktree. The payloads are recorded in the hook's docstring.
- **FAILS IF:** the probe shows no `agent_id` on `Edit` or `Write` (then the hook cannot be built on this
  seam, and that is the result); or two grants raced for one resource both succeed; or a subagent's edit
  of a separated ledger's entry that exists on the base branch, without that entry's ticket, or a write
  through a link into the main tree, succeeds with the hook installed; or a subagent's write that ADDS a
  new entry file to a separated ledger is refused (seeded: a fold agent adding one `sweep-growth` entry);
  or `python3 scripts/ticket.py revoke` typed as the outer command of a subagent's `Bash` call succeeds; or
  a revoke leaves no record of when, why and by whom; or a second grant
  succeeds while the first holder's process is still running, however far past its stale-after time
  (seeded: a holder asleep past it); or an agent's ticket is re-granted with no release and no revoke; or
  a holder's write is refused only for its age; or the audit passes a checkout with a
  ledger change in any of its four sets.
- **Cost (ESTIMATE):** S to M for the store, the grant and the two scripts that take a resource; S to M for
  the hook after the probe. Smaller than the draft's L, because no brief changes and there is no write set.
  The running cost is the round trip of §4.1: under round 2's rule (every subagent ledger write refused)
  about one build or fold agent in seven (4 of 29 landings, ESTIMATE); under this rule an agent that edits
  an existing entry its brief did not grant (1 of 29 landings, ESTIMATE). Each costs a report and a
  coordinator turn, not a CI run.

## 5. Layer 3 — a capacity gate on the commands that start CI

### 5.1 Which events start a run

Round 1 found the draft gated only `git push`, and that opening a pull request starts CI with no push
(X6, C-H1). The gate covers the commands in the table below, in ONE PreToolUse `Bash` hook (the seam
`.claude/hooks/block-default-branch-push.sh` already uses), for the main session and for subagents alike.

⚠ **The hook is a best-effort choke point, not a complete one** (X2-1). It reads the text of the outer
command. It does not see a `git push` or a `gh` call made INSIDE a Python or shell script, behind an
alias, or by a git hook, and no command at all starts a scheduled run. This spec does not chase those
routes through the hook: proving that nothing else starts a run by intercepting commands cannot be
finished. Instead, a script of this repository that starts a run asks `ci-capacity.py` itself (the same
rule as §4.1: a script takes its own resource); §5.4 states what stays uncovered; and §5.5 names the
server-side complement that does not depend on seeing a command.

| Command | GitHub event | What it starts | The gate |
|---|---|---|---|
| `gh pr create`, draft or not | `pull_request` opened | a full run: 39 heavy jobs | counted and refused at the limit |
| `git push` to a branch with an open pull request, when the pushed commit merges cleanly with the base (decided LOCALLY, below), including a push of a merge commit that resolves a conflict | synchronize | a full run; it replaces that pull request's earlier `pull_request` run of the same workflow, and nothing else | allowed at the limit ONLY when every heavy run in flight is one this push replaces (§5.2); otherwise refused |
| `gh pr reopen` | reopened | a full run | counted and refused at the limit |
| `gh pr ready` | ready_for_review | nothing today: no workflow lists that type | gated anyway; a self-test fails if a workflow gains a `types:` line the gate does not know |
| `gh run rerun` of a heavy run | re-run | that run again | counted and refused at the limit |
| `gh workflow run` | dispatch | `ci.yml` declares no dispatch trigger, so nothing there; `strace-measure.yml`: 6 jobs; `schema-gates.yml`: its two jobs | a light run: never refused, printed in the gate's answer. A self-test fails if `ci.yml` gains a dispatch trigger |
| `scripts/batch-ci.py`: its push to `batch/**`, and `land`'s push that refreshes a pull request's head | push; synchronize | the full sweep, once for many pull requests; a full pull-request run | INVISIBLE to the hook (the push is inside the script). The script calls `ci-capacity.py` itself: before the `batch/**` push, and ONCE at the start of `land` (below) |
| `gh pr merge`, `batch-ci.py land` | push to master | 2 jobs: `verify` and `schema-gates` | never refused; listed so the table is complete |
| no command: the nightly schedule | schedule | the full sweep, at most 12 shards at once; `schema-gates.yml`'s `prod-drift` | cannot be refused; printed in the gate's answer |
| `git push` to a branch with no pull request, or to one whose pushed commit still conflicts with the base (decided locally) | none | nothing | never refused |

**Whether a push starts a run is decided locally, never from GitHub's mergeable state** (C3-B1). The state a
pull request has BEFORE the push says nothing about the run the push starts: the push that ends a re-merge
(master merged into a pull request that master had made CONFLICTING) resolves the conflict, and GitHub then
starts a full run (RECORDED: the premise of this spec and backlog #545; not observed this round). After a
merge that is the commonest start of all. GitHub's mergeable field is also often `UNKNOWN` right after master
moves. So for a branch with an open pull request the gate fetches the base branch and computes
`git merge-tree --write-tree origin/<base> <pushed-sha>`, the instrument of §2.3 and §6.1: exit 0 (clean)
means the push starts a run and is counted; exit 1 (conflict) means it starts none and is never refused.
**When in doubt it counts:** a pushed commit the hook cannot resolve from the command's refspec, a fetch that
fails, or a `merge-tree` exit other than 0 or 1 is treated as a push that starts a run. The gate reads no
`mergeable` field at all. Bound: GitHub merges against its own view of the base; a base that moves between
the fetch and the push can make the two answers differ, and layer 4's "more runs than the limit" line is the
lagging check for that case.

**`batch-ci.py land` asks once, before its first merge** (C3-M3). `land` merges its members in order and,
when a later member has become DIRTY, pushes ONE refresh to that member and stops (`_refresh` in
`batch-ci.py` returns after its push). So `land` asks `ci-capacity.py` once at its start for the whole
sequence, and that admission covers its one possible refresh push: a refusal can never fall between a merge
and the refresh, where it would leave a member merged and the next DIRTY with no run. Refused at the start,
`land` is a STOP that merges nothing, like its existing STOP paths. `land` releases its reservation when it
exits without a refresh.

### 5.2 Mechanism

`scripts/ci-capacity.py` reads the workflow runs in flight (one `gh` query, as `check-stalled-work.py`
already makes) and answers whether one more run fits a declared RESOURCE TABLE (a small tracked data
file):

| Resource | Limit (the starting value) | Source |
|---|---|---|
| CI runner slots | 20 at once | RECORDED, `ci.yml` (PR #445) |
| heavy jobs in one heavy run | 39 | MEASURED, `ci.yml` (`verify` + 38 shards) |
| heavy runs in flight: a pull-request run OR a batch run, not one of each | 1 (§9 Q1) | a decision |
| jobs a push to master starts | 2, not limited | MEASURED, the two workflow files |
| the nightly sweep | at most 12 jobs at once, not limited | MEASURED, `ci.yml` (`max-parallel`) |
| a `strace-measure.yml` run (a pull request that changes its two paths, or a dispatch) | 6 jobs, not limited | MEASURED, that workflow file |

**It counts workflow RUNS, not pull requests** (X2-2). A heavy run is one run of `ci.yml` whose event is
`pull_request` or a push to `batch/**`, queued or in progress, whoever or whatever started it: a re-run
counts while it runs, and so does a run started from GitHub's web page. Round 1's fold subtracted "the
target pull request's own run" from the count. That is too wide: a pull request can have a run its push
does not replace. So the one exception is exact. A push to a pull request's branch is allowed at the
limit only when EVERY heavy run in flight is one that push replaces, which is a `ci.yml` run
with event `pull_request` on that same pull request (MEASURED by reading the key of `ci.yml`'s
`concurrency:` group: workflow, event, ref; that GitHub then cancels it is RECORDED, the comment above
that block). Who cancels it differs by slice (C3-M2): in S1 it is GitHub's per-pull-request group, as
today; after S1b that group is gone and it is the GATE, after the push succeeded (§5.5). The set is the same
in both: that pull request's own `pull_request` runs of `ci.yml`. Round 1's fold also gave pull-request
runs and batch runs a limit of one EACH, which allowed two full sweeps on 20 slots; there is now one limit
for both.

**What is not limited, and why it is said out loud.** The nightly sweep, a master push, a
`strace-measure.yml` run and `schema-gates.yml`'s runs take slots and are not refused: nothing the gate
sees starts the first two, and the others are small. The gate prints each one it finds in flight beside
its answer. So "one heavy run" does not mean 20 free slots: beside the nightly sweep a heavy run has as
few as 8.

**At the limit the gate REFUSES** and names the pull request whose run is in flight and the override, as
the default-branch push hook's refusals do (§9 D2).

**Two coordinators racing.** Asking GitHub and then starting a run is not one atomic step. So the gate
writes a RESERVATION before it allows the command: under the same `flock` as layer 2, in the git common
directory, it re-counts (runs in flight plus live reservations), and either refuses or records "this pull
request is about to start a run". A reservation ends when its run appears in the query, or after ten
minutes. Two sessions in one clone therefore cannot both pass. ⚠ A second clone, another machine, a
click in GitHub's web page, or a start the hook cannot see (§5.1) is NOT covered; layer 4 reports "more
runs in flight than the limit" after the fact (§6.1), and §5.5 is the complement.

It replaces the interim rule in backlog #811 ("CI runs on the FRONT pull request only while landing a
queue"), which lives only in memory today, with a queue rule of two parts (C3-H1):

- **The gate holds the limit on STARTS.** It does not gate a merge: `gh pr merge` and `batch-ci.py land`
  are never refused (§5.1).
- **Merge the front pull request before admitting the next start.** A merge voids the run in flight
  whenever that run's pull request conflicts with the merged one. At a limit of one there is at most one
  such run per merge; it is voided only if the coordinator admitted a start before merging a pull request
  whose run had already finished green. So, beside an ADMIT, the gate prints each open pull request whose
  latest heavy run finished green, that is not merged, and whose head conflicts with the admitted one's
  (`git merge-tree --write-tree` of the two heads, as §6.1). It is a printed line, not a refusal:
  merge-when-ready waits on review, and refusing a start for it would stall the queue on a human. `scripts/batch-ci.py` stays the way to land a queue in one run.
⚠ `docs/dev-process.md` tells the coordinator to open a draft pull request at slice start so the full
sweep runs early. At a limit of one, that command is refused while another run is in flight. The slice's
plan must reword that line; it is a real cost of option A in §9 Q1.

### 5.3 GitHub's own `concurrency:` group, evaluated

A server-side alternative: put every pull-request run in ONE repository-wide group.

- **What it serialises.** GitHub runs one run per group at a time. That closes the race §5.2 cannot (any
  clone, any machine, the web page).
- **What it does with the rest.** A group holds ONE pending run. A newer pending run replaces the older
  pending one, which is cancelled. (RECORDED: GitHub's documentation, and this repository's own `ci.yml`
  comment above its `concurrency:` block, "a second push replaces (cancels) the first's pending run". NOT MEASURED on
  this account for a repository-wide group.)
- **On 12-03.** Of seven runs started within minutes, the first would have run alone on all 20 slots, the
  seventh would have waited, and five would have been cancelled. A cancelled run is neither green nor red: it
  reports nothing (`schema-gates.yml`'s own comment). Each of the five needs a hand re-run, and
  each re-run cancels whichever run is pending then. Which run goes first is arrival order, not the
  coordinator's choice of front pull request. So it would have ended the starvation and replaced it with
  five silent cancellations.
- **What it costs.** A workflow has one workflow-level group. Today's is per pull request, and it is what
  cancels a stale run when a pull request is pushed again. One repository-wide group either loses that or,
  with `cancel-in-progress`, lets a push to one pull request cancel another's run. A job-level group on the
  shard job would serialise the 38 shards, not the runs.

**Recommendation: the client-side gate, and NOT the repository-wide group IN ITS PLACE.** The gate
chooses the front pull request and refuses loudly; the group picks by arrival and cancels silently. The
group in the gate's place stays available as §9 Q1 option C. The group BEHIND the gate is a different
thing, evaluated in §5.5.

### 5.4 Covers, bound, falsifier, cost

- **Covers:** the commands in §5.1's table, typed as a `Bash` call by the main session or a subagent, in
  one clone; a push classified by the run it will START (the local `merge-tree`), not by the pull
  request's state before it; and `batch-ci.py`'s two pushes, by the script's own call.
- **Bound:** the table lists what somebody thought of. NOT covered, each by name: a `git push` or `gh`
  call inside any other script, behind a shell alias or function, or made by a git hook; a run started
  from GitHub's web page, another clone or another machine; a scheduled run. `batch-ci.py` is the one
  tracked script found that pushes to GitHub (a grep at `a26af4c6` for a push or a `gh` call built as an
  argument list; the other matches are self-test fixtures pushing to a local repository); that the list
  is complete is NOT MEASURED. The gate reads GitHub at one moment, and the reservation covers one clone.
  The local merge answer can differ from GitHub's when the base moves between the fetch and the push.
  A merge is not gated: the queue rule's line beside an admit (§5.2) is advice.
  Light runs are printed, not limited (§5.2). Weekly usage is NOT added here:
  `scripts/check-usage-pace.py` already gates spawns on it, and a second mechanism for one concern is the
  smell §7 exists to catch.
- **FAILS IF:** any command in §5.1's "refused at the limit" rows, typed as the outer command, starts a
  run while the count in flight is at the limit and no refusal was printed (one seeded case per row,
  `gh pr create --draft` among them); or a push to a pull request whose own `pull_request` run is the
  only heavy run in flight is refused; or that push is ALLOWED while a heavy run it does not replace is in
  flight (another pull request's, or a batch's); or a push of a merge commit to a pull request that is
  CONFLICTING on GitHub, whose pushed commit merges cleanly with the base, is allowed at the limit while
  another pull request's run is in flight (seeded with the fake `gh` reporting `CONFLICTING`, and again
  `UNKNOWN`); or a push whose pushed commit still conflicts with the base is refused; or the gate's answer
  changes when only the fake `gh`'s `mergeable` field changes; or a pull-request run and a batch run are
  both admitted; or `batch-ci.py` pushes at the limit with no refusal (seeded by running the script, not
  the hook); or `land` refused at its start merges anything, or an admitted `land` is refused at its
  refresh push (seeded: two members, the second DIRTY after the first lands); or an admit prints no line
  for a seeded open pull request whose run finished green, that is not merged, and that conflicts with the
  admitted one; or
  two gate calls raced under the lock both pass; or `gh` cannot be reached and the check stays silent
  instead of saying NOT RUN. ⚠ These cases show the listed routes are gated. They do not show that no
  other route exists.
- **Cost (ESTIMATE):** S to M.

### 5.5 The server-side complement: the group BEHIND the gate

The hook cannot see every start, and no amount of interception makes it complete (§5.1). GitHub's
`concurrency:` group can: it acts on the run, however the run was started.

- **What it is.** The SAME-REPOSITORY pull-request runs and the `batch/**` runs of `ci.yml` share ONE
  group, with `cancel-in-progress` off. The schedule and the master push keep today's keys, so the nightly
  sweep neither waits behind a pull request nor cancels one. ⟳ (#811 S1b Task 12 round 1 F1) A FORK's
  pull request keeps today's per-pull-request key too: in the shared group each run it queued would
  replace the owner's PENDING run, so an outside contributor could keep cancelling them. The gate still
  counts a fork's run as heavy (it uses the same runners) — a stated difference between "heavy" and "in
  the group", which the gate's own self-test declares.
- **What it closes.** Two heavy runs at once, from any route: a script, an alias, the web page, another
  clone. That is exactly the gate's stated bound, for heavy runs.
- **What it does not close.** Light runs, scheduled runs and a fork's pull-request runs are outside the
  group. It limits to one RUNNING run; it does not choose the front pull request, and it refuses nothing.
  `cancel-in-progress` off spares only the RUNNING member: the group's one PENDING run is still replaced
  (cancelled) by the next run queued behind it.
- **What it costs, and why it is behind the gate and not in its place.** (1) Today's per-pull-request
  group is what cancels a stale run when its pull request is pushed again. With one shared group that
  cancel is gone, so the gate does it, and it PUSHES FIRST AND CANCELS AFTER (C3-M2): before an allowed
  push to a pull request whose own run is in flight, the gate records that run's id; after the push, a
  PostToolUse step on the same `Bash` call checks that the push landed (the remote branch's head, read by
  `git ls-remote`, equals the pushed commit) and only then cancels the recorded run by its id
  (`gh run cancel <id>`). With `cancel-in-progress` off, the new run waits behind the old one until then.
  A push that failed (non-fast-forward, the network, the default-branch hook, the plan-leak pre-push
  hook) cancels nothing, so the pull request keeps its run. A push the gate does not see leaves the stale
  run to finish. (2) A group holds one waiting run; a second waiting run cancels the first, silently (§5.3).
  With the gate in front that happens only when two starts got past the gate, and layer 4's "more runs
  than the limit" line is extended to name a cancelled run on an open pull request's head with no later
  pull-request run for that pull request. A replaced `batch/**` run is not a pull request's head: `batch-ci.py
  status` reports it (NO VERDICT).
- **What is NOT MEASURED.** Everything above about GitHub's behaviour is RECORDED from its documentation
  and this repository's comments (§5.3). So it ships as its own slice AFTER the gate (S1b, §8), and only
  after a probe on this account: two heavy runs started within a minute, one of them from the web page.
- **FAILS IF:** in the probe, jobs of both runs are in progress at the same moment; or the nightly sweep
  is held or cancelled by a pull-request run; or a run cancelled by the group on an open pull request's
  head produces no layer-4 line; or, with the group installed, an allowed push to a pull request leaves
  that pull request's earlier run in progress; or a push that FAILED leaves that pull request's earlier
  run cancelled (seeded: a push rejected as non-fast-forward).

**Recommended (§9 Q1 option D): the gate first, then this group behind it once the probe passes.** If the
probe fails, the result is option A with its bound, and nothing is lost.

## 6. Layer 4 — a symptom watch on every prompt

### 6.1 Mechanism

The net for whatever nobody declared. `scripts/check-stalled-work.py --hook` already runs on every prompt
(`.claude/hooks/stalled-work.sh`) and already reports a conflicting pull request with no CI (backlog #545).
Four symptoms are added to it, each derived, none taken from an agent's report:

| Symptom | Derived from |
|---|---|
| a pull request's checks pending far past normal | the same `gh` query; "normal" is the sweep's own measured end-to-end time, read from where it is recorded, never typed here |
| two open pull requests that would conflict with EACH OTHER | `git merge-tree --write-tree` of the two heads, the instrument of §2.3 (C-H4); local and exact. A head that is not in the local object store prints NOT RUN for that pair, never silence |
| two local branches that each add the same new backlog row number | `git ls-tree` over local branches; no network |
| more heavy runs in flight than layer 3's limit | the same `gh` query; this is the lagging check for the race §5.2 cannot close and for a start the gate cannot see (§5.4) |

A quiet agent is already covered (signals (a) and (c) of that script) and is not added again.

### 6.2 Covers, bound, falsifier, cost

- **Covers:** exactly the four symptoms above, plus what the script reports today. It does NOT cover "any
  undeclared collision": a collision that shows none of these signs is not seen (X8).
- **Bound:** it reports after the waste has started. It is advice on the prompt: it never blocks. It runs
  only when a prompt arrives, so it is silent while the coordinator is idle. Its seeded cases prove each
  symptom's fixture is detected, nothing wider.
- **FAILS IF:** a seeded case of each symptom produces no line; or the check cannot run and prints nothing.
- **Cost (ESTIMATE):** S per symptom; the script, its hook and its self-test harness exist.

## 7. Coherence

### 7.1 Concern → mechanism

| Concern | Mechanism | Evidence |
|---|---|---|
| CI must not be started past its capacity | layer 3: the gate on the listed CI-starting commands; GitHub's group behind it for a start the gate cannot see (§5.5) | backlog #811, 12-03 (RECORDED); 39 heavy jobs against 20 slots |
| independent entries must not conflict | layer 1: one file per entry, one loader | §2.4: 29 pairs → 12 |
| one row number, one row | layer 1: the allocator, and the whole-tree validation | backlog #641: two pull requests both filed row 635 |
| one holder of an exclusive resource | layer 2: the grant, and the scripts that take their own resource | review method: three hazards, none enforced |
| a subagent must not edit an existing ledger entry it was not granted, or write the main tree | layer 2: the hook, then the audit | review method, hazard 2; §4.1 |
| the listed symptoms of an undeclared collision are seen | layer 4: the symptom watch | backlog #545 is the same shape |

Each concern has one mechanism. The audit and the hook serve one concern at two times (before the write,
after the work), and layer 4's "more runs than the limit" is the lagging half of layer 3's gate; that is
the split between a leading gate and a lagging check. The gate and the group of §5.5 are one concern at
two places: the gate decides WHICH run goes and refuses out loud, where a command can be seen; the group
holds the limit where no command can be seen. Each has a falsifier of its own.

### 7.2 What already does this, and why it is not enough

| New mechanism | What exists | Why it is insufficient |
|---|---|---|
| the capacity gate | `.claude/hooks/block-default-branch-push.sh` gates a push by its branch; `ci.yml`'s per-pull-request `concurrency:` group | neither looks at how many runs are in flight across pull requests |
| one file per entry | `scripts/batch-ci.py` `UNION_FILES` (line 103) resolves these conflicts by union | only inside a batch; a single pull request is still CONFLICTING on GitHub and gets no CI (backlog #545) |
| the allocator | `batch-ci.py` postcondition P6 (line 597) refuses a row number that appears twice | it fires at the batch, after both rows were written, cited and reviewed |
| the grant | the brief's prose; `.claude/inflight.jsonl` (`scripts/session-state.py` line 95) records what is in flight | prose is not checked; the in-flight ledger records work, not resources |
| the hook | `.claude/hooks/agent-long-call.sh` uses the same `agent_id` seam, on `Bash` | it bounds a call's duration, not its target |
| the symptom watch | `scripts/check-stalled-work.py` | it has none of the four symptoms; they are added to it, not built beside it |

`git`'s built-in `merge=union` attribute was considered for the three logs and rejected: backlog #641
records a union merge that dropped a heading, and whether GitHub's own mergeability check honours the
attribute is NOT MEASURED.

## 8. Slices, in order

Each slice is a branch and a pull request of its own, shippable alone.

| # | Slice | Size (ESTIMATE) | Effect |
|---|---|---|---|
| S1 | **Capacity gate** on the listed CI-starting commands (§5), with layer 4's "more runs than the limit" line | S–M | a heavy run started by a command the gate sees is refused while another is in flight, so seven typed starts do not queue 273 jobs on 20 slots; a push that ends a re-merge is counted like any other start (§5.1). A merge is not gated: it voids at most the ONE run in flight, and only when the two pull requests conflict (in the replay, neighbours conflict in 29 of 41 pairs); with the queue rule followed (merge the front first, §5.2) it voids none. A start the gate cannot see is not prevented (§5.4) |
| S1b | **GitHub's group behind the gate** (§5.5), only after its probe and only if §9 Q1 is answered D | S | holds one heavy run at a time for a start the gate cannot see |
| S2 | **The two JSON-lines logs** to directories; remove the `records` policy | S + S | alone: 29 conflicting pairs → 25; proves the loader on one reader each |
| S3 | **Backlog: one file per row**, the loader with its old-commit path, the validation that replaces P6, the allocator | M–L | with S2: 25 → 12; alone it would be 29 → 21. One row is a small file, not 1.9 MB |
| S4 | **Symptom watch**: the other three symptoms | S | none claimed; it is the net |
| S5 | **Tickets**: the store, the grant, the two scripts that take their own resource, the audit | S–M | the three hazards; no conflict count |
| S6 | **Tickets**: the refusal hook, only after the probe of §4.3 | S–M | refuses a subagent's edit of an existing ledger entry without its ticket, or a write into the main tree; adding an entry stays allowed |

**S1 first, because it is the only slice aimed at the measured incident, and it is the cheapest.** What
went wrong on 12-03 was seven runs started together (RECORDED). No separation changes that: seven pull
requests that share no file still start 7 × 39 heavy jobs on 20 slots.

**What the backlog slice (the draft's first slice) would and would NOT have changed on 12-03.**

- It would NOT have reduced the starvation at all.
- It would NOT have stopped most merges from re-dirtying the other pull requests: with the backlog alone
  separated, 21 of the 29 conflicting pairs still conflict, through the two logs and the pins.
- It WOULD have removed the backlog as a conflict source (25 of 41 pairs touch it), turned a duplicate row
  number into a loud conflict, and made a one-row read a small file. That is the long-run saving, and it
  needs S2 with it (29 → 12 together) before re-dirtying falls by more than a quarter.

**Why the gate is the larger saving, in numbers.** One run already needs 39 heavy jobs on 20 slots, so a
second run started beside it adds no throughput; it only delays both (arithmetic on RECORDED figures, an
ESTIMATE of the effect). On voided runs the gate's claim is BOUNDED, not zero (C3-H1): it gates starts,
not merges, so a merge can still void the one run in flight when the two pull requests conflict, which
neighbours did in 29 of 41 pairs (MEASURED). That is at most one voided run per merge, against up to six
on 12-03 (seven runs in flight, RECORDED), and none when the front pull request is merged before the next
start is admitted (the queue rule, §5.2, printed beside each admit). The backlog slice alone leaves 21
conflicting pairs and both separation slices 12 (MODELLED, §2.4), but changes nothing about how many runs
are in flight to be voided. The gate costs S to M and no reader migration; the backlog slice costs M to L. ⚠ The gate does not
remove the CONFLICT: a pull request behind the front one must still merge master in before its own run.
That re-merge is what S2 and S3 remove, which is why they follow.

**S2 before S3.** Together they are the result that matters. The logs go first because each has one
reader, so the loader pattern, the removal of a union policy and the cutover proof are exercised on the
small case before the seven-reader migration.

**After S3, measure again** before building S5 and S6, over the commits since S3 shipped, with the
post-migration replay that S2 and S3 deliver (§10). Appendix A as written cannot do it.

## 9. Decisions

### Decided by the coordinator (mechanical; not on the owner's cards; say so on the approval card to overturn one)

**D1. The decision log is split one file per SUBJECT**, records inside in append order. Reason: it keeps
the file order the one reader relies on inside a unit as a property of the file. Trigger to revisit: the
plan's enumeration finds a check that reads order ACROSS subjects, or the re-measurement shows two pull
requests appending to one subject's file; then each record becomes its own file with its order declared.

**D2. At the limit, the capacity gate REFUSES, with the override named in the refusal.** Reason: it is the
shape the owner already chose for the default-branch push hook, and a warning printed to a tool's output
reaches the assistant, not reliably the owner.

**D3. The row-number race is removed by an allocator at filing time**, under the git common directory
(an owner question, Q3, until round 3; C3-L2). Reason: it is cheap, it covers every worktree of this clone, where all agents
here run, and it is reversible; the whole-tree validation (§3.1) is the backstop for a second clone, another
machine or a number typed by hand. Declined: a number assigned at merge (every citation written before the
merge must be rewritten), and no allocator (a duplicate is found only at merge, after the row was cited).
Trigger to revisit: the validation catches a duplicate that the allocator should have prevented.

**D4. The slices ship in the order of §8: the capacity gate (and S1b behind it, if Q1 is answered D), then
the two logs, then the backlog** (an owner question, Q5, until round 3; C3-L2). Reason: it follows from Q1 and §8's numbers. The
gate is the only slice aimed at 12-03 and the cheapest; the logs prove the loader on one reader each before
the seven-reader migration. Declined: the backlog before the logs (the larger single split, 29 → 21, on the
hardest migration with the loader unproven), and the backlog first (12-03 could repeat until the gate ships).

### Answered by the owner (2026-12-03 15:47–15:48, on the walkthrough page)

| Card | Answer |
|---|---|
| Q1 | **D** — one heavy run: the gate, then GitHub's group behind it (S1b after its probe) |
| Q2 | **A** — one Markdown file per row, one loader |
| Q3 | **A** — the grant now in its turn, the refusal hook only after the probe |
| APPROVE | Approved with the answers above; none of the coordinator's decisions overturned |

The options as they were put to the owner follow, unchanged.

### The owner's questions as asked (numbered in the walkthrough page's order)

**Q1. How many pull-request CI runs may be in flight, and who enforces it?**
- A. One heavy run (a pull-request run or a batch run, not one of each), enforced by the client-side gate
  of §5 alone. One run fills all 20 slots, and the gate chooses the front pull request. Consequence: a
  draft pull request at slice start is refused while another run is in flight. Bound: a start the gate
  cannot see (inside a script, the web page, another clone) is only reported afterwards.
- B. Two, same gate. Each run takes about twice as long; a merge can void the other run.
- C. GitHub's repository-wide `concurrency:` group instead of the gate. Race-free on every machine, but it
  cancels all but one waiting run silently and picks by arrival order (§5.3).
- D. A, and then GitHub's group BEHIND the gate (§5.5), after a probe on this account. **Recommended.**
  The gate still chooses and refuses; the group holds the limit for a start the gate cannot see.
  Consequence: one more small slice and an edit to `ci.yml`; the gate takes over cancelling a pull
  request's stale run. If the probe fails, this is option A.

**Q2. What shape does the backlog take?**
- A. One Markdown file per row under `docs/backlog/`, and a short `docs/backlog.md`; one loader returns
  today's text. **Recommended.** ⚠ Against the 2026-09-10 decision that the backlog stays Markdown
  (recorded in `docs/memory/backlog-md-stays-markdown.md`), option A is honest only if stated this way:
  - it KEEPS the Markdown cell format, hand-editing a row as prose, and every reader's parser;
  - it DEFEATS that decision's first stated reason: the file's main audience reads it rendered on GitHub
    as one table. After A, `docs/backlog.md` on GitHub shows no rows; each row file renders as a one-row
    table, and the full view is the generated page;
  - it keeps that decision's second stated reason (row history through git across the change) ONLY
    through new work: the loader's old-commit path (§3.1, open risk 1). Without it, history before the
    cutover is lost to the page.
- B. Keep the single file and rely on the capacity gate and batch landing. No migration; the 25
  conflicting pairs stay, and every pull request behind the front one re-merges master.

**Q3. How much of the ticket layer is built?**
- A. S5 in its order (the store, the grant, the two scripts that take their own resource, the audit), and
  S6 (the hook) only if the probe of §4.3 shows `agent_id` on `Edit` and `Write`. **Recommended.**
  Consequence: an agent that edits an existing ledger entry its brief did not grant is refused and reports,
  costing a coordinator turn (ESTIMATE 1 of 29 landings, §4.1); adding an entry is never refused.
- B. S5 and S6 together, probing first but not waiting for the re-measurement.
- C. No tickets: layers 1, 3 and 4 only. The three hazards stay enforced by convention.

## 10. Verification — how each claim is re-measured

Every MEASURED number in §2.1 to §2.5 is printed by the command in Appendix A, which reads only `git` and
runs from any clone that has commit `a26af4c6`. §2.4's rows are that command's arithmetic on its measured
conflict sets, a model (X2-5). It is NOT a script under `scripts/`: it has no self-test and no caller, and
adding one is a decision for the slice that needs it.

**The post-migration replay is a deliverable of S2 and S3, not Appendix A with two values changed**
(X2-6). Appendix A names the three old paths, reads rows only from `docs/backlog.md`, and tests conflict
paths against those exact names, so after the migration it would call a conflict in `docs/backlog/<N>.md`
a non-ledger conflict and find no changed rows. Each separation slice therefore ships the replay's update
for its ledger, in the same pull request: a conflict path counts as a ledger path if it is an old path OR
lies under that ledger's directory, and a pair's changed rows are read from the row-file paths its two
commits changed. On the migrated shape "two commits conflict in the same row" is then a conflict in one
row file, observed and no longer modelled. That replay, run over the commits since S3 shipped, is what
§3.1's pin trigger, §3.3's falsifier and §8 mean; its result is written into the backlog row with its
commit.

**NOT MEASURED, stated once:**

1. The 12-03 incident itself (seven runs; 1 to 7 of 40 checks after an hour): RECORDED by the session
   that opened backlog #811, not verified from the repository, whose backlog has no row 811 on any branch.
2. How those seven runs were started (a push or `gh pr create`).
3. Real DIRTY transitions and CI restarts per file (needs GitHub's event history).
4. Whether a subagent's `Edit` and `Write` hook input carries `agent_id`, and the shape of `file_path` and
   `cwd` there. Measured for `Bash` only.
5. GitHub's behaviour for a repository-wide `concurrency:` group on this account (§5.3 quotes the
   documentation and an in-repository comment).
6. Whether `gh pr ready` starts a run. Read from the workflow files (no `types:`), not observed.
7. Whether GitHub's mergeability check honours `merge=union`.
8. Whether any decision-log check depends on record order ACROSS subjects, and how many of the 18 log
   pairs append to one subject.
9. The complete list of places that read `docs/backlog.md` (the stated query prints 35 lines, 31 of them
   in seven readers; reads through a variable or outside `scripts/*.py` are not found by it).
10. The cost of the old-commit loader over 745 files per commit.
11. Hours or tokens saved, and how long one run takes alone against two together. §2 ranks causes; it
    does not price them.
12. The size of each slice; every size above is an estimate.
13. Whether the separations remove the pairs §2.4 says: its rows are a model. The 6 "same row" pairs are
    pairs that conflict in the backlog and changed a common row, not pairs shown to conflict IN that row.
14. The complete list of ways a CI run can start without a command the hook sees. One tracked script that
    pushes to GitHub was found (`batch-ci.py`).
15. GitHub's behaviour for the group of §5.5 on this account (one shared group for pull-request and batch
    runs, `cancel-in-progress` off): RECORDED from documentation; gated on its probe.
16. Any signal a script can read that proves a subagent has ended. None is known, so an agent's ticket is
    freed only by release or revoke.
17. How many of the 222 line citations into `docs/backlog.md` also give a row number.
18. That a push which resolves a pull request's conflict starts a full `synchronize` run (RECORDED: this
    spec's premise and backlog #545), and how often the gate's local `merge-tree` answer differs from
    GitHub's test merge (§5.1).
19. The ledger-write rates of §4.1 and §4.3: an ESTIMATE from this session's 29 landing files and 120
    briefs, an untracked corpus, not a measurement over the repository.

## 11. Review response — round 1

Codex half: `docs/reviews/codex/concurrency-spec-811-r1-codex.md`, cited X1 to X9. Claude half:
`docs/reviews/claude/concurrency-spec-811-r1-claude.md`, cited C-H1 to C-L3. All 22 findings are accepted
and fixed. Two proposed REMEDIES were declined, with the reason, because the finding was fixed another way.

| Finding | Severity | Disposition | How |
|---|---|---|---|
| X1 | Blocking | fixed | the window is a commit range of single-parent squash commits; the replay is Appendix A; it was re-run and every number replaced (§2). The draft's `--since` selection depended on the time of day |
| X2 | High | fixed | a row file carries its section and its order; the loader sorts by them, so byte equality is satisfiable (§3.1) |
| X3 | High | fixed | the loader reads an old commit in either shape; the history walk covers both paths; citation compatibility stated (§3.1); named open risk with its falsifier (§3.3) |
| X4 | High | fixed | P6 is replaced by a whole-tree validation, not deleted (§3.1); every ticket-store operation runs under one `flock`, with a raced self-test (§4.2) |
| X5 | High | fixed | `agent_id` on `Edit` and `Write` is labelled NOT MEASURED; the hook waits for a real-subagent probe of `Edit`, `Write`, `Bash` and a symlinked path; symlinks are resolved; the audit names its four sets (§4.2, §4.3) |
| X6 | High | fixed | the gate covers every CI-starting command (§5.1) and the race is closed in one clone by a reservation, bounded elsewhere by layer 4 (§5.2) |
| X7 | Medium | fixed | the unreproducible "13 open sites" is replaced by a stated grep (27 lines) and a NOT MEASURED complete list; the 5 manifests are a seventh path-keyed place; `check-review-recorded.py` described correctly (§3.2) |
| X8 | Medium | fixed | each layer's claims are narrowed to what its falsifier observes (§3.3, §4.3, §6.2) |
| X9 | Medium | fixed | §2.4 now measures the pairs that changed the SAME row (6) and gives both columns; the tickets' "seven-pair ceiling" claim is removed (§4.3) |
| C-H1 | High | fixed | as X6; the target pull request's own run is excluded from the count; a seeded `gh pr create --draft` case is in the falsifier (§5.1, §5.4) |
| C-H2 | High | fixed | §8 and the walkthrough say what the backlog slice would and would NOT have changed on 12-03; the capacity gate is now S1, justified with numbers |
| C-H3 | High | fixed | as X2; the second table is a section of the row store with its own header (§2.7, §3.1) |
| C-H4 | High | fixed | tickets cover declared exclusive resources only; ordinary files are left to git; the overlap symptom uses `git merge-tree` of the two heads (§4.1, §6.1) |
| C-H5 | High | fixed | a ticket binds to the first `agent_id` that uses it; the bound before binding is stated (§4.2) |
| C-H6 | High | fixed | Q2 states which reasons of the 2026-09-10 decision option A keeps and which it defeats; the old-commit loader is a requirement; row files carry the header lines (§9 Q2, §3.1) |
| C-M1 | Medium | fixed | file write sets are removed, so there is no allow list to forget; the description of today's briefs is corrected (§4.1) |
| C-M2 | Medium | fixed | expiry on the enforcement path and liveness without an awake coordinator are specified (§4.2), with a FAILS IF (§4.3) |
| C-M3 | Medium | fixed | as X4: one `flock`, a raced self-test (§4.2) |
| C-M4 | Medium | fixed | `codex-review.py` and `check-schema-gates.sh` take their own resource (§4.1) |
| C-L1 | Low | fixed | the two mechanical questions are decided as D1 and D2 and removed from the cards (§9) |
| C-L2 | Low | fixed | questions are renumbered in page order, and each option's text is in the card body |
| C-L3 | Low | fixed | the capacity table lists the master-push jobs and the `schema-gates` job (§2.6, §5.2) |

**Remedies declined.**

- C-M1 proposed that an agent extend its own ticket (`ticket.py extend <path>`). Declined: with no file
  write sets there is nothing to extend, and §4.1's own evidence (28 of 42 commits touch a pin file that
  conflicts in 5 of 41 pairs) is why file tickets were dropped rather than made extensible.
- C-H2 proposed shipping the capacity gate as its own backlog row BEFORE this spec is approved. Declined
  here: it is now this spec's first slice and needs only §9 Q1; shipping ahead of approval is the owner's
  call, not a fold's.

## 12. Review response — round 2

One half this round (the round topology alternates from round 2): Codex,
`docs/reviews/codex/concurrency-spec-811-r2-codex.md`, cited X2-1 to X2-8. All 8 are accepted and fixed;
none is rejected. Where a fix withdraws something round 1's fold wrote, the row says so.

| Finding | Severity | Disposition | How |
|---|---|---|---|
| X2-1 | High | fixed | the hook is stated as a best-effort choke point and the routes it cannot see are named (§5.1, §5.4); `batch-ci.py` asks the capacity check itself; the schedule and `strace-measure.yml` are in the tables (§5.1, §5.2); "every command" and "no run is started beside another" are withdrawn (§5, §8); GitHub's group BEHIND the gate is the complement, with its own probe and falsifier (§5.5, §9 Q1 option D) |
| X2-2 | High | fixed | the gate counts workflow runs, not pull requests; a push is allowed at the limit only when every heavy run in flight is one its own event cancels; re-runs count; one limit covers pull-request and batch runs together; the unlimited light and scheduled runs are named (§5.2) |
| X2-3 | High | fixed | a ticket is never re-granted on a clock: only on release, on a script holder proven gone by process id and start time, or on the coordinator's revoke. The cost (a dead agent blocks its resource until a revoke) is stated; the falsifier seeds a holder still running past its stale time (§4.2, §4.3). Withdraws round 1's expiry-plus-last-seen rule |
| X2-4 | Medium | fixed | the false "0 files" is replaced by the measured 222 lines in 163 files, with the command, and what happens to them (§3.1) |
| X2-5 | Medium | fixed | §2.4's rows are labelled MODELLED; the 6 is described as what the replay observes (a backlog conflict and a common changed row), not as a same-row conflict (§2.4, §8, §10) |
| X2-6 | Medium | fixed | the post-migration replay is a deliverable of S2 and S3 with its path rule stated; every place that said "re-run Appendix A" now names it (§3.1, §3.3, §8, §10) |
| X2-7 | Medium | fixed | the query is stated and re-run: 35 lines in 11 files, 31 in seven readers, the other 4 classified; "7 content readers" is a lower bound; `sweep-costs.py`'s writer instruction and the pin file's readers are listed (§3.2). `strace-measure.yml` is in the capacity tables (§5) |
| X2-8 | Low | fixed | Appendix A says what it writes: unreferenced tree objects (Appendix A) |

## 13. Review response — round 3

One half this round (the topology alternates): Claude, `docs/reviews/claude/concurrency-spec-811-r3-claude.md`,
cited C3-B1 to C3-L2. All 8 are accepted and fixed; none is rejected. Where a fix withdraws something an
earlier fold wrote, the row says so. Appendix A was re-run and printed the same numbers.

| Finding | Severity | Disposition | How |
|---|---|---|---|
| C3-B1 | Blocking | fixed | a push is classified by the run it will START: `git merge-tree --write-tree origin/<base> <pushed-sha>` computed locally; clean ⇒ counted, conflicting ⇒ never refused; doubt ⇒ counted; GitHub's `mergeable` field is not read. Seeded cases: a merge-commit push to a CONFLICTING (and an UNKNOWN) pull request at the limit is refused; the answer does not move with `mergeable` (§5.1, §5.4) |
| C3-H1 | High | fixed | "0 of 41" is withdrawn: merges are not gated, so a merge voids at most the one run in flight, and none when the front pull request is merged first. That ordering is the queue rule replacing backlog #811's interim rule, and the gate prints it beside each admit, with a seeded case (§5.2, §5.4, §8) |
| C3-H2 | High | fixed | "coordinator-only today" is withdrawn: briefs let build and fold agents write the ledgers. Adding an entry file to a separated ledger is allowed; an edit of an existing entry needs an `entry:` ticket; an unseparated ledger is handled as today and is outside the hook. The ESTIMATE (4 of 29 landings under the old rule, 1 of 29 residual) is in the cost and Q3 (§4.1, §4.2, §4.3, §9 Q3) |
| C3-M1 | Medium | fixed | the subagent refusal of `revoke` is a `Bash` hook on the outer command, best-effort with §5.1's bound; every revoke records when, why and by whom; both in the FAILS IF (§4.2, §4.3) |
| C3-M2 | Medium | fixed | push first, cancel after: the gate records the old run's id and cancels it only after `git ls-remote` shows the push landed; a failed push cancels nothing (seeded). §5.2 names who cancels in S1 and after S1b (§5.2, §5.5) |
| C3-M3 | Medium | fixed | `land` asks capacity once at its start; that admission covers its one possible refresh push (`_refresh` stops after it); refused at the start it merges nothing. Seeded (§5.1, §5.4) |
| C3-L1 | Low | fixed | the approval card no longer names a round; it says the plan is written next |
| C3-L2 | Low | fixed | Q3 (allocator) and Q5 (order) become coordinator decisions D3 and D4, with reasons and what was declined; the ticket question is renumbered Q3; the page has three owner cards and the approval card (§9) |

## Appendix A — the replay, runnable

Run from the repository root of any clone that has commit `a26af4c6`. It reads only `git` and changes no
tracked file, no ref and no working tree. It is not write-free: `git merge-tree --write-tree` writes the
merged tree objects into the object database, unreferenced. It takes about ten seconds (git 2.38 or newer,
for `merge-tree --write-tree`). `START` is excluded and `END` is included. It measures the ledgers in
their shape at `a26af4c6` only (§10).

```bash
python3 - <<'PY'
import collections, re, subprocess
START, END = "f9979fa0", "a26af4c6"
BACKLOG = "docs/backlog.md"
LOGS = ["docs/reviews/decision-scheme/decision-log.jsonl", "scripts/sweep-growth.jsonl"]
PINS = ["scripts/mutations/expected_mutations.py", "scripts/check-shipping-sets.py"]
def git(*a):
    return subprocess.run(["git", *a], capture_output=True, text=True)
commits = git("rev-list", "--first-parent", "--reverse", f"{START}..{END}").stdout.split()
one_parent = [len(git("rev-list", "--parents", "-n1", c).stdout.split()) == 2 for c in commits]
assert commits and all(one_parent), "the window is empty or holds a real merge commit"
def rows(sha):
    text = git("show", f"{sha}:{BACKLOG}").stdout
    return {m.group(1): ln for ln in text.splitlines() if (m := re.match(r"\| (\d+) \|", ln))}
touch, changed = collections.Counter(), {}
added = modified = both = log_edits = 0
for c in commits:
    touch.update(git("diff", "--name-only", f"{c}^", c).stdout.split("\n"))
    for ln in git("diff", f"{c}^", c, "--", *LOGS).stdout.splitlines():
        log_edits += ln.startswith("-") and not ln.startswith("---")
    old, new = rows(f"{c}^"), rows(c)
    a = {n for n in new if n not in old}
    m = {n for n in new if n in old and new[n] != old[n]}
    added += len(a); modified += len(m); both += bool(a and m); changed[c] = a | m
pairs = list(zip(commits, commits[1:]))
conf, kept = [], []
for first, second in pairs:
    r = git("merge-tree", "--write-tree", "--name-only", "--no-messages",
            f"--merge-base={first}", f"{first}^", second)
    assert r.returncode in (0, 1), r.stderr
    files = set(r.stdout.splitlines()[1:]) - {""} if r.returncode == 1 else set()
    if files:
        conf.append(files)
        kept.append(bool(BACKLOG in files and changed[first] & changed[second]))
day = lambda c: git("show", "-s", "--format=%cd", "--date=format:%m-%d", c).stdout.strip()
print(f"commits {len(commits)}  adjacent pairs {len(pairs)}  conflicting pairs {len(conf)}")
print("per day:", sorted(collections.Counter(map(day, commits)).items()))
for f in [BACKLOG, *LOGS, *PINS, ".github/workflows/ci.yml"]:
    print(f"touched by {touch[f]:2d} commits, conflicts in {sum(f in s for s in conf):2d} pairs: {f}")
print(f"backlog rows: {added} added, {modified} modified in place, {both} commits did both")
print("backlog-conflicting pairs whose two commits changed the SAME row:", sum(kept))
print("existing log lines removed or edited:", log_edits)
ledgers = {BACKLOG, *LOGS, *PINS}
print("conflict in nothing but backlog, logs and pins:", sum(not (s - ledgers) for s in conf))
def left(free, same_row):
    return sum(bool(s - set(free)) or (same_row and k) for s, k in zip(conf, kept))
for name, free in [("two logs", LOGS), ("backlog", [BACKLOG]), ("backlog + logs", [BACKLOG, *LOGS]),
                   ("backlog + logs + pins", [BACKLOG, *LOGS, *PINS])]:
    same = BACKLOG in free
    print(f"still conflicting, conflict-free {name}: {left(free, False)}"
          f"  (same-row pairs kept: {left(free, same)})")
PY
```

What it printed for the round-1 fold, and again unchanged for the round-2 and round-3 folds (2026-12-03,
git 2.49.0; about 11 s):

```text
commits 42  adjacent pairs 41  conflicting pairs 29
per day: [('11-26', 7), ('11-27', 4), ('11-28', 8), ('11-29', 4), ('11-30', 6), ('12-01', 6), ('12-02', 4), ('12-03', 3)]
touched by 39 commits, conflicts in 25 pairs: docs/backlog.md
touched by 30 commits, conflicts in 18 pairs: docs/reviews/decision-scheme/decision-log.jsonl
touched by 19 commits, conflicts in 14 pairs: scripts/sweep-growth.jsonl
touched by 28 commits, conflicts in  5 pairs: scripts/mutations/expected_mutations.py
touched by 15 commits, conflicts in  3 pairs: scripts/check-shipping-sets.py
touched by 12 commits, conflicts in  1 pairs: .github/workflows/ci.yml
backlog rows: 57 added, 81 modified in place, 12 commits did both
backlog-conflicting pairs whose two commits changed the SAME row: 6
existing log lines removed or edited: 0
conflict in nothing but backlog, logs and pins: 21
still conflicting, conflict-free two logs: 25  (same-row pairs kept: 25)
still conflicting, conflict-free backlog: 19  (same-row pairs kept: 21)
still conflicting, conflict-free backlog + logs: 10  (same-row pairs kept: 12)
still conflicting, conflict-free backlog + logs + pins: 8  (same-row pairs kept: 10)
```

The per-day dates are the committer's local dates; they are the one line that depends on the machine's
time zone (these are Pacific time). Every count is independent of it.

## Prior art

`python3 scripts/prior-art.py --decisions ticket lease allocator UNION_FILES "one file per" merge=union`,
run at `a26af4c6` over 3,950 documents:

- **ADR-0001** (hand-rolled Postgres job queue): lease fencing for cloud jobs. Same word, different
  domain; nothing is re-decided. Its re-grant on expiry is NOT borrowed: there a fencing token stops the
  old holder's write, and here nothing can stop a process already writing (§4.2).
- **ADR-0007** (artifacts are an append-only log; nothing coordinates writers): the product's answer to
  concurrent writers is the one layer 1 copies for the harness, an append-only store of separate entries.
- Specs from stage 1D to 1F (reservations, leases): product money paths, not the harness.
- No ADR or spec about agent tickets, a row-number allocator or a CI capacity check was found.

Found by reading, outside that search: backlog #67 and `docs/review-method.md` → *Running agents
concurrently* (classify the operation; three serialised hazards, none enforced); backlog #641 (one file
per entry, closed MOOT); backlog #534 (`batch-ci.py`, the union policies and their postconditions);
backlog #545 (no CI on a conflicting pull request); backlog #359 (the typed mutation total removed
because every pair of pull requests collided on one line); `docs/asks/` (the one-file-per-entry store);
the 2026-09-10 decision that the backlog stays Markdown (`docs/memory/backlog-md-stays-markdown.md`).
