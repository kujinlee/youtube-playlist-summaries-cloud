Reviewed head: a0b08d66c20208c255a3d1b91ae9d4733def301c

# Spec review r1 (Claude half): concurrency control, backlog #811

**PROOF OF SUBJECT.** `git rev-parse HEAD` = `a0b08d66c20208c255a3d1b91ae9d4733def301c`;
`git log --oneline -1` = `a0b08d66 Concurrency control spec DRAFT (backlog #811): four layers, measured; one file per backlog row recommended first`.
Subject: `docs/superpowers/specs/2026-12-03-concurrency-control-design.md` (453 lines) and
`docs/explainers/2026-12-03-brief-concurrency-control-spec-walkthrough.html` (790 lines), both read in full.

**Mandate (narrow):** design soundness against the 12-03 waste; the ticket layer as a concurrency protocol;
owner-readability of the decision cards; scope. Number re-derivation and reader completeness are the Codex half's.

## Summary

The diagnosis (§2) is good and honestly bounded. The design has three problems that matter more than any
detail: (1) the recommended first slice does not touch the 12-03 incident, and the layer that does (S4) is
attached at a seam that misses the most common way a CI run starts; (2) the ticket layer's file-granular overlap
test is coarser than git's, and the spec's own §2 numbers say it would refuse most concurrent build pairs; (3) the
layer-1 cutover falsifier is unsatisfiable as written, because the backlog is not in number order. The Q1 card
also tells the owner option A "keeps" the 2026-09-10 decision while defeating two of that decision's stated reasons.

| Severity | Count |
|---|---|
| Blocking | 0 |
| High | 6 |
| Medium | 4 |
| Low | 3 |

## Findings

### H1 (High) — Layer 3 is attached to `git push`, but opening a pull request starts CI without one

**Where:** spec §5.1, lines 281-285 ("A push to a branch with no open pull request starts no CI and is never
refused"); §2.6 line 104-105 (draft PRs run CI); walkthrough §9 ("A push that would start one more run…").

**Evidence (MEASURED, this review):** `.github/workflows/ci.yml:14-24` and `schema-gates.yml:113-114` trigger on
`pull_request` (default types: opened, synchronize, reopened). The usual sequence is push-then-`gh pr create`: the
push is exempt by the spec's own rule (no PR yet), and `gh pr create` starts a 39-job run that no hook sees.
`docs/dev-process.md` (the `check-plan-code.py` row) tells the coordinator to "open a DRAFT PR at slice start", and
§2.6 measured that a draft runs CI — so every slice start is an unguarded run. Separately, `ci.yml:53-55` sets
`cancel-in-progress` for `pull_request`, so a re-push to a PR whose run is in flight REPLACES that run; a counter
that includes the target PR's own run would refuse the ordinary fix-push.

**Consequence:** S4 "prevents the 12-03 event" (§8 line 365) is not established: if the seven 12-03 runs were
started by opening PRs (not verified here — no GitHub calls allowed), S4 as specified would have refused none.

**Fix:** guard the CI-starting commands, not the push: `gh pr create` (draft or not), `gh pr ready`,
`gh pr reopen`, `gh run rerun`, a push to a branch WITH an open PR, and the `batch/**` push. Count in-flight runs
excluding the target PR's own (it is cancelled, not added). Add to §5.2 FAILS IF: "a `gh pr create` starts a run
at the limit with no refusal".

### H2 (High) — The recommended first slice would not have prevented 12-03, and the card does not say so

**Where:** spec §8 lines 362-372, §9 Q4 lines 399-401; walkthrough Q4 card (line 408-409) and §1 figure caption
(line 239).

**Evidence:** the 12-03 waste had two parts (backlog #811 as the spec records it, §2.6): (a) seven runs STARTED
within minutes against ~20 slots — starvation at start; (b) each merge re-dirtied the others. Layer 1 does
nothing for (a): seven independent PRs with zero shared files still start 7 x 39 jobs at once. For (b), S1 alone
leaves 16 of 26 conflicting pairs (§2.4, the spec's own number), and the spec itself says "either alone leaves most
pairs conflicting, because one conflicting file is enough to stop a pull request's CI" (line 371-372). So on 12-03,
with S1 shipped: same starvation, and most merges still re-dirty their siblings through the two logs.

**What S1 WOULD change:** the backlog stops being a conflict source (22 of 36 pairs touch it), a duplicate row
number becomes a loud add/add, and a one-row read stops costing 1.9 MB. Real value, but it is the long-run
saving, not the incident.

**Fix:** (1) say this plainly in §8 and on the Q4 card: "S1 alone would not have changed 12-03; S4 is the only
slice aimed at it, and S1+S2 together are needed before re-dirtying falls to 7 of 26". (2) Add Q4 option C:
"S4 first (S-M), because it replaces an interim rule that lives only in memory" — or ship S4 as its own backlog
row ahead of this spec's approval, since it is the interim rule mechanised and needs no layer-1 decision.
(3) Consider S2 before S1: same combined result, S+S, one reader each, proves the loader before the seven-reader
migration — the spec already names this argument (line 370) and then recommends against it on a saving that only
materialises with both.

### H3 (High) — The cutover falsifier contradicts the loader: the backlog is not in number order

**Where:** spec §3.1 line 124 ("the loader splices the rows, in number order") vs lines 128-130 ("the loader's
output for the new tree must equal the old file byte for byte"); §3.3 line 205.

**Evidence (MEASURED, `git show a26af4c6:docs/backlog.md`, parsed by line):** 745 rows; **19 adjacent
inversions** in the Items table (it opens 31, 18, 6, 7, 5, 1, …; 604 precedes 600 at lines 580-581). Three rows
(9, 10, 11, lines 787-789) live in a SECOND table under `## Found during testing` with three columns, not six.
Number-ordered splicing therefore cannot reproduce the file byte for byte, and "one row per file … the short
`backlog.md` keeps the four small sections" does not say where the three-column rows go.

**Fix:** choose one and write it down: (a) the loader preserves an explicit order (an order key per file, or a
tracked order list — which is itself a shared append point, so prefer a sort key = today's position, new rows
sort last by number), and the byte-equality proof stands; or (b) accept a one-time reorder at cutover and replace
byte equality with "every reader's parse of the old file equals its parse of the loader's output" (row set, cells,
statuses). Decide the second table explicitly (fold it into the row store with its schema, or leave it inline as
non-row text).

### H4 (High) — Tickets and the overlap symptom work at FILE granularity; §2 measured that files overstate conflicts several-fold

**Where:** spec §4.1 lines 215-219 (a request "that overlaps a live ticket's write set is refused"); §4.3;
§6.1 line 312 (symptom: "two open pull requests whose changed files overlap … minus the layer 1 directories").

**Evidence (the spec's own MEASURED numbers, §2.2-2.3):** `scripts/mutations/expected_mutations.py` is touched by
24 of 37 merges but conflicts in 3 of 36 pairs; `scripts/check-shipping-sets.py` 13 vs 3. Git merges these at hunk
granularity; a ticket compares file names. Every build that adds a mutation needs the pin file (sampled below:
PR #683 and PR #679 both changed `expected_mutations.py` and `check-shipping-sets.py`), so any two concurrent build
agents that each declare their real write set overlap, and the second is refused. That serialises builds — the
§1 not-goal ("Serialising agents") — to prevent conflicts that §2.4 says do not happen. The layer-4 symptom has
the same defect: it would fire on most pairs of open PRs (noise, which trains the reader to ignore it).

**Fix:** (1) Declare a class of HUNK-MERGEABLE shared files (the pins, `check-selftest-counts.py`'s declared
counts) that are excluded from grant overlap, keeping today's convention that briefs forbid them and the
coordinator applies the pin change (`prompt-661-build.txt:9`, `prompt-798-build.txt:32`). (2) For the symptom,
replace file overlap with the §2.3 instrument itself: `git merge-tree --write-tree` of the two PR heads — local,
exact, already written. (3) Add to §4.3 FAILS IF: "a grant is refused for two write sets whose merge-tree replay
is clean".

### H5 (High) — A ticket keyed on the worktree cannot tell apart two agents that share one worktree

**Where:** spec §4.1 lines 221-229 ("finds the live ticket for that checkout"), 235-240.

**Evidence:** round 1 runs both review halves concurrently in one worktree (`docs/plugins.md` → *Code Review*,
"Round 1 concurrently — measured safe"); this review runs beside a Codex half in the same tree. A Phase-6 agent
and a reviewer also share a tree in this session's history. With one ticket per checkout, either both agents
get the union write set (the reviewer may then edit the builder's code, silently) or a second ticket for the same
checkout is refused/undefined. The spec chose the worktree key because the child's `name`/`cwd` in hook input is
NOT MEASURED (line 236-237) — but `agent_id` IS measured and is present on every child call.

**Fix:** bind at first use: the grant creates an UNBOUND ticket for a checkout and a write set; the first
subagent `Edit`/`Write` into that checkout whose path falls in an unbound ticket's set binds that ticket to the
call's `agent_id`; later calls from that `agent_id` are checked against its own ticket. Two tickets on one checkout
are then legal when their write sets are disjoint. State in §4.3 Bound what happens before binding.

### H6 (High) — Q1 tells the owner option A keeps the 2026-09-10 decision; it defeats two of that decision's stated reasons

**Where:** spec §9 Q1 lines 380-382 ("It keeps Markdown (the 2026-09-10 decision)"); walkthrough §4 lead-in
("Option A keeps that") and Q1 card (line 307).

**Evidence:** the recorded 2026-09-10 decision (memory `backlog-md-stays-markdown`) gives its deciding reasons:
the file's primary audience reads it **rendered on GitHub**, and `attach_history` diffs **historical versions of
the file through git**, so a format change "breaks 'what changed in this row, when' for everything before the
cut". Option A keeps the cell format but loses both: GitHub renders `docs/backlog.md` with no rows (and each
`docs/backlog/<N>.md` as a header-less pipe line, i.e. literal `|` text — the very rendering failure the file's
preamble lines 22-26 warn about), and `gen-backlog-page.py` `attach_history` (line 1605; the history walk at
lines 1121-1133) reads `docs/backlog.md` at old commits, so after the cut a row's history splits across two paths.
§3.2 lists "reads the file at an old commit" as an open site but never says the loader must read pre-cutover commits.

**Fix:** on the card and in Q1, state: "A keeps the Markdown cell format; it gives up the GitHub-rendered table
and needs the history walk to read both shapes". Add the loader requirement "given a commit before the cutover,
return that commit's `docs/backlog.md`" to §3.1, and a FAILS IF for it. Mitigations to offer: each row file
carries the two header lines (so it renders as a one-row table on GitHub, the loader strips them).

### M1 (Medium) — "Refuse and report, never wait" turns each unforeseen file into an agent restart; the estimate says that is most build tasks

**Where:** spec §4.1 line 212 ("Today a brief says in prose what an agent may edit ('You MAY edit … Do NOT
edit …')"), line 230.

**Evidence (ESTIMATE, from the scratchpad briefs and two merged PRs):**
- Briefs carry DENY lists, not allow lists: of 116 `prompt-*.txt`, 22 contain "Do NOT edit" and only 3 contain
  "MAY edit" (`481-build-fold-r1`, `481-build-fold-r3`, `649-fold-r1`). So a write set does not exist today; the
  coordinator would author one per brief from scratch.
- `prompt-768-build.txt` names `scripts/gen-features-page.py` and `scripts/goal-tree.py`; merged PR #683
  (`2e9a4988`) also changed `scripts/check-shipping-sets.py`, two mutation manifests, `expected_mutations.py` and
  `sweep-growth.jsonl`. `prompt-793-build.txt` plus `prompt-793-r1-fold.txt` never name
  `scripts/check-stalled-work.py`; merged PR #679 (`585e7e79`) changed it and its manifest.
- Bound: a PR diff is the union of build, folds and coordinator, so this over-counts what one agent touched. Still,
  in 2 of 2 sampled PRs at least one code file outside every named brief was changed. My estimate: a hand-written
  allow list would refuse something in a majority of build/fold tasks, mostly gate-mandated files (manifests,
  pins, self-test counts).

A refused agent "reports and ends its turn"; under the fresh-agent-per-task rule the follow-up is a NEW agent
re-reading the context — the cost is a restart, not a round trip.

**Fix:** let the agent extend its own ticket: `ticket.py extend <path>` is the same deterministic grant (refuses
only on a live overlap, no waiting), so the coordinator hears only about real collisions. Derive the default
write set (subject file + its `scripts/mutations/<name>.json` + its review file) rather than hand-listing it.
Correct line 212's description of today's briefs.

### M2 (Medium) — Lease expiry is unspecified on the enforcement path, and renewal depends on an idle coordinator

**Where:** spec §4.1 lines 220-221.

**Evidence:** "An expired ticket blocks nothing" says what a GRANT does; it does not say what the HOOK does for a
subagent writing into a checkout whose ticket expired. Deny = a live, slow agent (a build with a 10-minute local
mutation run) is killed mid-write; allow = a second grant can now overlap a still-writing holder. "The coordinator
renews" — but the coordinator is idle while agents run (the watchdog memory exists because it is).

**Fix:** state the hook's behaviour on expiry (recommend: allow and log, since the hazard is the overlapping second
grant), and make the grant, not the hook, treat a ticket as live while its checkout shows activity (index/worktree
mtime within N minutes, or the agent's recent hook calls, which the hook itself can stamp). Add the expiry case to
§4.3 FAILS IF.

### M3 (Medium) — Grant atomicity is stated only for the row allocator

**Where:** spec §3.1 line 132-133 (allocator "under a file lock"); §4.1 lines 215-219 (grant, no lock stated).

**Evidence:** "all at once" is the two-phase property; it prevents deadlock but not two concurrent `grant` calls
each reading the store, each seeing no overlap, each writing. Coordinator-only callers make this rare; the M1 fix
(agent self-extend) makes it common.

**Fix:** one sentence: every read-check-write of the ticket store runs under the same `flock` in the git common
directory as `next-row`; a self-test races two grants.

### M4 (Medium) — Named resources stay a "record" though the hazardous operations are scripts that could take them

**Where:** spec §4.2 lines 244-248.

**Evidence:** the `reviews-top-level` hazard is "during a Codex run", and Codex runs only through
`scripts/codex-review.py`; Postgres role work runs through repo scripts. A script can acquire and release a named
resource itself, which is enforcement, not a record — the hook's Bash blindness does not apply.

**Fix:** have `codex-review.py` (and the schema-gate runner) acquire their named resource for the run's duration
and refuse when held; keep the ticket record for the rest.

### L1 (Low) — Q3 and Q7 are mechanical; the coordinator should decide them

**Where:** walkthrough Q3 (line 326), Q7 (line 385); spec §9 Q3, Q7.

Q3 cannot be answered until NOT MEASURED item 4 (cross-subject order, spec line 433) is enumerated, which the
spec assigns to the plan — the owner would be choosing blind; the plan should measure and decide. Q7 is the
house pattern (the owner already chose refusal-with-override for push gates; a warning reaching only the
assistant is a known-weak channel). **Fix:** remove both cards; state the default and its trigger to revisit.

### L2 (Low) — Card labels and option text

The Q-label and the DECISION number disagree (Q5 = "DECISION 4 of 8", Q4 = "DECISION 7 of 8"), so "I pick Q4 A"
is ambiguous to a reader scanning numbers. Option labels live only in `data-decision-options` attributes, rendered
by script; with JavaScript off a card reads "Recommended: A." with no A. Q7's card gives no consequence for B.
**Fix:** renumber Q to page order; put each option's one-line text in the card body.

### L3 (Low) — The capacity table omits runs the coordinator's own merge starts

A merge pushes master, which runs `verify` and `schema-gates` (`ci.yml:17-24`, `schema-gates.yml:113-118`), and
a PR run is 40 checks (39 + schema-gates), as §2.6's "40 checks" shows. Small, but the table claims to be what
the check counts. **Fix:** list master-push runs and the schema-gates job in the table, or state they are excluded.

## Scope

- No settled ADR is changed. ADR-0001/0007 are correctly left alone.
- The 2026-09-10 backlog-format decision IS partly reversed (H6); it is a recorded owner decision, not an ADR,
  and the owner should see that on the card. Moving the backlog to a directory is a lasting layout decision of
  the kind ADRs record — consider writing one with S1.
- Layer 3 (S4) is the interim rule mechanised and does not depend on any layer-1 choice; it could be its own
  backlog row and ship before this spec is approved (H2).

## Commands run (rc)

| Command | rc |
|---|---|
| `git rev-parse HEAD`; `git log --oneline -1` | 0 |
| read spec 1-453, walkthrough stripped to text, `grep` of `data-decision-*` | 0 |
| `git show a26af4c6:docs/backlog.md` + line parse (rows, order, sections) | 0 |
| `grep` of workflow triggers / concurrency in `ci.yml`, `schema-gates.yml` | 0 |
| `grep` over 116 `prompt-*.txt` (deny vs allow lists; named paths in 768/793 briefs) | 0 |
| `git show --stat 2e9a4988`, `git show --stat 585e7e79` | 0 |
| `git log --first-parent --since=2026-11-26` per pin file | 0 |
| `grep` in `check-agent-long-call.py`, `check-usage-pace.py`, `review-method.md`, `gen-backlog-page.py` | 0 |

## NOT RUN

- The §2.3 `git merge-tree` simulation was not re-run (the Codex half's mandate).
- How the seven 12-03 runs were started (`gh pr create` vs push) — no GitHub calls permitted; H1's consequence
  for 12-03 is therefore conditional, the trigger mechanics are not.
- No live PreToolUse probe of a subagent payload; no measurement of cross-subject decision-log order.
- The M1 estimate sampled 2 merged PRs and the brief corpus, not every brief's landing; `landing-*.md` files carry
  no "edited outside the brief" lines to count.
- `docs/reviews/` not read beyond listing `docs/reviews/claude/`.

VERDICT: NOT CONVERGED
