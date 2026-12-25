Reviewed head: 408a0a542c12f52918d4c3e8278494b87dfc2f1d

# build-954-plan-gate-marker, round 1, Claude half

Subject: `git diff ab5a8ba71 HEAD`, backlog #954. The suite ran: 56/56, 8.8 s, temporary HOME.
"ALLOWED" below means the real `block-implementation-before-plan-gate.sh` exited 0 on an Agent payload `build task 1`,
in a scratch git repository armed by the real `check-plan-gate.sh`. The base fixture is the suite's own finished world:
plan, r1 folded, r2 CONVERGED.

## Findings

### CL-1 — BLOCKER — a plan edited after its converged round passes when both land in one squash commit
- Where: `scripts/check-plan-gate-marker.py`, `gather` (`in_order`), piece 4 ORDER. FIX-INDUCED: no.
- Input: on a branch, commit the plan with r2 CONVERGED; then a second commit adds `## Task 9: UNREVIEWED new task` to the plan; `git merge --squash`; update origin/master.
- Happens: ALLOWED. The plan's last commit and the commit that added the round are the same one, and `merge-base --is-ancestor X X` is true.
- Should: refuse, or compare the plan with the text the round reviewed.
- Weight: squash is this repository's normal merge. Both plans that count as finished today share one squash commit with their newest round (69321f456, beb286137), so ORDER decided nothing for either. I compared those two plans with their branch commits: neither changed after its last round. Backlog #954 itself names "a post-convergence fold included". The docstring's BOUNDS do not mention this.
- Direction (a hypothesis): have the round record the plan's blob id, and compare that with origin/master.
- Lesser variant, same piece: a true merge whose resolution restores the older plan text is also ALLOWED, because `git log -1 -- path` follows the unchanged parent. origin/master holds 82 merge commits.

### CL-2 — BLOCKER — a plan that was never reviewed is tied to another document's converged review
- Where: `tie`, `_find_subject`. FIX-INDUCED: no.
- Input a: `2026-01-03-other.md` says "Same shape as docs/reviews/coordinator/demo-plan-r2-coordinator.md"; that round says "The sibling 2026-01-03-other.md is not yet reviewed." The marker names only the other plan. ALLOWED.
- Input b: a plan cites `docs/reviews/coordinator/demo-spec-r1-coordinator.md`; that SPEC round is CONVERGED and names the plan's file. No plan review exists. ALLOWED.
- Why: the ownership check (`elsewhere`) runs only on `naming - cited`, so a mutual subject is never checked against other plans; and `is_plan_subject` is not asked of the mutual subject.
- Should: refuse when the tied subject is also tied to another plan, and when it is not a plan review.
- Base rate: over the 112 plans on origin/master no subject is tied to two plans today. One tie is to a subject that is not a plan review (`explain-w1-task1-behaviours`, for the wave 1 plan); that plan is refused only because of a stray `explain-wave1-plan`.

### CL-3 — BLOCKER — titles that deny or limit convergence are read as CONVERGED
- Where: `recorded_verdict`, `HEDGE`. FIX-INDUCED: no.
- Input: r2's title, header clean. Each of these was ALLOWED: `CONVERGED at round 2, round 3 owed` · `CONVERGED on the spec only` · `CONVERGED (Codex half); Claude half still owed` · `no CONVERGED yet` · `neither half CONVERGED` · `failed to reach CONVERGED` · `spec CONVERGED; plan review starts next` · `CONVERGED withdrawn` · `Codex CONVERGED, Claude BLOCKED`.
- Also ALLOWED: title `folded` with `Verdict: CONVERGED` only inside a code fence; and title `CONVERGED` with a line `Verdict: BLOCKED, do not build`, because a Verdict line without the word "converged" is dropped. That makes the docstring's "says nothing else there" false.
- Refused correctly: `NOT CONVERGED`, `round 2 converged, round 3 owed`.
- Should: accept a closed form instead of a list of forbidden words, for example a `verdict:` key in the yaml header.
- Bound: I listed the accepted corpus titles that hold a limiting word and read the first 60 lines. None was plainly a non-convergence, so this is reachable but not seen there.

### CL-4 — MAJOR — a newer review on origin/master that did not converge is missed
- Where: `tie` (`is_plan_subject`), `HALF_FILE`, `WRITERS`. FIX-INDUCED: no.
- Inputs, each ALLOWED: (a) `coordinator/demo-redesign-r1-coordinator.md`, title BLOCKED, non-trivial fixes, naming the plan: its subject has no `plan` segment, so it is ignored; (b) `codex/demo-plan-r3-codex-Final.md` with NOT CONVERGED: the capital letter fails `HALF_FILE`; (c) `docs/reviews/demo-plan-r3-codex.md` at the top level; (d) `claude/demo-plan-r2-claude.md`, the newest round's own half, saying NOT CONVERGED.
- Should: a review file that belongs to the plan by name or text and cannot be placed makes the answer undecided. Case (d) is close to the stated bound that the coordinator is believed; it deserves its own sentence.
- MAJOR, not BLOCKER: the plan text is unchanged since a round that did converge.

### CL-5 — MAJOR — the row's own `Fails if` is still met, by the plan the row was filed about
- Where: the rule as a whole. FIX-INDUCED: no.
- Measured over `docs/superpowers/plans/*.md` on origin/master (153bf780c): 112 plans, 2 finished. The builder's number is right. 100 of the 110 refusals are "no review subject is tied to it".
- `2026-12-12-explainer-subject-backlinks.md`, the backlog #475 plan the row describes, still refuses: "the plan changed on origin/master after round 4". Its S3 slice (0e5ca1eb0, PR #749) added a note to the plan. A plan that takes such a note in a slice PR blocks the next dispatch again.
- A plan in a removed worktree, which the row calls stale, refuses for ever as "cannot be read on disk", even when converged and merged. The suite pins this ("a plan whose file is gone is not finished").
- An ordinary week: the marker now only grows, so one plan that lacks a tie, takes a slice note, or loses its worktree blocks every later dispatch in that checkout until someone runs `rm`. That `rm` also drops every other plan the marker names, an unreviewed one included. Before, the file held only the last plan written.
- Should: narrow the row's `Fails if` and say so, or provide a way to drop ONE plan from the marker. The refusal text should warn that `rm` drops all of them.

### CL-6 — MAJOR — 15 of my 15 rule mutants stay green, several on the let-through path
- Where: `_self_test_body`, both hooks. FIX-INDUCED: no.
- Harness control: the unmutated copy is green; five others (disk not compared, hook always passes, arming replaces the file, hook ignores the FINISHED line, title not read) go red in cases about what they break.
- Green: hook drops `$RC -eq 0`; hook accepts FINISHED anywhere in the output; `_unmerged` reads only the plan's checkout, not `--root`; `GIT_*` not stripped; git timeout not caught; `elsewhere` without mutual naming; `is_plan_subject` by substring; an unplaceable coordinator round ignored; last half round instead of `max`; `HEDGE` without never/pending/until/unless; arming by substring (`grep -qF`); half rounds from codex only; a disk compare that ignores whitespace, so CRLF passes; reviews naming the plan not looked for under `claude/`; lower-case `converged` accepted.
- The worst: the hook's exit-code clause, the substring arming (plan `x.md` is never armed while `x.md.bak` is listed), and the unplaceable round.
- Should: a case for each. The sweep-growth row and the `expected_mutations.py` comment say "one per clause that can let a dispatch through"; that is not true.

### CL-7 — MINOR — a plan path holding a line separator is read as another plan
- Where: `marked_plans` (`splitlines`), `check-plan-gate.sh`. FIX-INDUCED: no.
- Input: plan `<finished plan>.md\nevil.md`, or the same with U+2028, armed by the real hook. ALLOWED: only the part before the separator is judged. By the brief's definition this is a let-through; I rate it MINOR because no real plan has such a name.
- Should: refuse a path with a control or separator character, and split on `\n` only.

### CL-8 — MINOR — unknown marker lines are skipped silently
- Where: `marked_plans`. FIX-INDUCED: no.
- Input: a finished `plan: ` line plus `  plan: <unreviewed>`, or `plan:<unreviewed>` without the space, or an unreviewed first line behind a BOM. Each gives exit 0. Only a hand edit makes these.
- Should: a line that is not one of the written shapes makes the marker unreadable.

### CL-9 — MINOR — wording
- `check-plan-gate.sh` still writes "clears when: the dual adversarial review of this plan converges (Post-Plan Gate 5/5)". Nothing clears the marker now, and convergence alone does not open the gate.
- Refusal step 5 does not say that the round needs a readable yaml header, or that a review file must name the plan's file. Both are required.
- `process-checklists.md`: "The sentinel then stops blocking by itself" omits "only after git fetch, and until the plan is next edited".
- FIX-INDUCED: no.

## Held

- A: r10 beats r9; NOT CONVERGED refuses; CRLF on disk refuses; `..` refuses; finished plans whose names hold a space, `ä` or `[1]` are found finished. Mode +x and a symlink to the same bytes pass, which matches "byte for byte". A missing origin/master refuses, and a linked worktree is judged with its own reviews (suite cases).
- B: empty, no `plan:` line, and unreadable: exit 2. CRLF and no final newline are read correctly. A directory in the marker's place gives exit 0 through `[[ -f ]]`, a line this diff does not change. 40 concurrent arms left 40 plans.
- C, now: script missing 2; FINISHED then exit 3: 2; FINISHED then a stderr line: 2; a CR after FINISHED: 0, correct; review payload: 0 (suite case). By reading, the old hook refused every one of these except the review payload. No python3: 0, from the unchanged `VERDICT="ALLOW"` fallback, so the old hook did the same.
- D: 1 plan 0.37 to 0.52 s, 5 plans 1.6 to 1.8 s, 20 plans 4.7 to 4.8 s, at load 6 to 8.
- G: "56 cases", 32 mutations and 510 s (32 x 15 + 30) agree with each other.

## Not checked

- The hook run from a linked worktree whose `.claude` differs from the main checkout's: not run. By reading, `run-hook.sh` picks that worktree's own hook, and the hook takes its marker and script from its own checkout.
- The hook's time limit was not run. settings.json sets none for this hook, so the harness default applies. From memory, not measured: a hook that times out does not block, so the dispatch would go through. `GIT_SECONDS` bounds each call, not the total.
- The local timings behind the sweep-costs row, and any CI cost.
- A stale origin/master and a review in a third checkout: both are stated bounds, not attacked. A plan split in two was not built; CL-2 input a is the nearest case.
- `check-plan-code.py --mutate` was not run, by the brief.

VERDICT: NOT CONVERGED
