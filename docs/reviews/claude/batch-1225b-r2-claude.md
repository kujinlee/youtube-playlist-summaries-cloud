Reviewed head: e0632afb35d850687dd44c5ea5c445a812adfe2f

# Batch 1225b joined tree, round 2, Claude half

REVIEW GAP: codex — alternation (round 1 was the Codex half; this round is the Claude half)

Subject: what the joining did in `git diff origin/master...HEAD` (origin/master 4678379ac, which is the merge base). Local runs
only; nothing was started on GitHub. Code was altered only in a copy outside the repository.

## Findings

**CL-1 — MAJOR — `scripts/sweep-costs.py`, docstring line 20 (`--self-test  # 66 cases`) — claim B.** The suite has 67 cases.
Part 5 added one ("so is a DISPATCHED run, the nightly's event now…") in 2697f5287 and left the count at 66.
Evidence: `python3 scripts/check-selftest-counts.py --only sweep-costs.py` exits 1 with
`sweep-costs.py: [DRIFT] the docstring declares 66 cases; the suite ran 67`. `.github/workflows/ci.yml:799` runs the same
check over every pinned suite, so the pull request goes red. `sweep-costs.py --self-test` alone passes 67/67, so
running a suite by itself does not show it.
Fix: 66 → 67, then `check-selftest-counts.py --only sweep-costs.py`.

**CL-2 — MINOR — `docs/dev-process.md` (HOLD, lines 37-39, the Phase 5 row, line 111) against `scripts/check-merge-ready.py`
(docstring line 12, `final_verdict`) and `.claude/hooks/block-default-branch-push.sh:404` — claim F.** The edited rule says of
exit 3: verify it line by line, and a FALSE hold merges. The script a session has just run prints "Do NOT merge; tell the
owner", and the hook's message says "Merge only on scripts/check-merge-ready.py READY; a HOLD goes to the owner". On master
all three agreed. The two texts left behind err on the safe side: following them costs an unneeded question to the owner,
never a wrong merge, hence MINOR.
Fix: have the two messages say what the rule says (verify each line; a real loosening, a deploy or data loss goes to the owner).
Any self-test case that pins the wording changes with it.

**CL-3 — MINOR — `docs/process-checklists.md:343` against `docs/dev-process.md` Phase 2 — claim F.** The spine now names
`docs/superpowers/plans/<date>-<slug>.md` as the plan's place; the checklist it points to still says
"Writing Plans → `docs/implementation-plan.md`". That old file exists, so a session following the checklist would write into it.
Fix: name the same path on line 343.

## The ruling on CX-1

The conclusion holds: CX-1 is not a blocker.

1. "The rule asks for `<temp folder>/<project>/<session id>/scratchpad`, and the id comes from the hook's payload and must be a
   full UUID": true of the older layout. `in_scratch` requires exactly one folder level, then the payload's id, then
   `scratchpad`, under `$CLAUDE_CODE_TMPDIR/claude-<uid>`. It leaves out the second accepted form, `s/<number>/scratchpad`.
2. "A folder with this session's id under another project name is still this session's": consistent with the code and with the id
   being unique to the session. Another session's id in the same place was protected in every probe.
3. "The probe used the current session's id in both paths": true. The round 1 text says
   `actual-project/<session>/scratchpad` and `other-project/<session>/scratchpad`.
4. "Master exempts any path that contains `/<session id>/scratchpad/`, so the new rule is the narrower one": true for the
   older layout (master exempts such a path outside the temp folder, and two project levels deep; HEAD exempts neither). It is not
   true of the rule as a whole: the numbered layout is newly exempt, which is the change the owner approved.

## Held

- **A.** For each of the ten merges examined, `git merge-tree` over its parents differs from the committed merge only in files
  that conflicted. For every file changed on both sides (`expected_mutations.py`, `sweep-growth.jsonl`, `decision-log.jsonl`,
  `backlog.md`) the lines of the result are exactly base plus both sides' changes; every other listed file was changed on one side
  only and equals that side. By parsed entries: no duplicate key or entry in `sweep-costs.json`, its manifest, `components.json`,
  `inventory.json`, `shipping-sets.json`; `sweep-growth.jsonl` 414 → 426 and the decision log 674 → 692, master's a prefix of
  each; 1025 backlog ids, none twice.
- **B, except CL-1.** 126 pins in `EXPECTED_MUTATIONS` equal the 126 manifests' lengths (10,874 entries, every anchor resolves once).
  The edge pin 485 holds: `check-shipping-sets.py --self-test` 241/241. The two new cost entries name 63 and 27 mutations, as
  their manifests do. `sweep-costs.py --fit` fits, with 5 s of 4080 to spare on the non-nightly budget: a batch that adds
  mutations will need a shard. Declared self-test counts were compared with a run for the changed suites that are pinned: all
  agree but `sweep-costs.py`.
- **C.** Each of the 15 parts of `ci-capacity.py` was run alone: t12 311, t3a 27, t3b 508, t3c 43, t3d 19, t3e 25, t4a 7, t4b 1,
  t4c 31, t4d 28, t4e 1, t5a 53, t5b 17, t6 14, t11 41 = 1126, the whole run's count and the declared one. The part list is
  master's. Six case names left the file: two were replaced by dispatch cases, and four (process cleanup) are covered by cases 29
  and 32-34 of `suite_parts.py`. In a copy, a red case planted in part t11 gave `[FAIL] PLANTED red`, 1126/1127, exit 1; a
  part made to exit 0 before its first case gave CANNOT RUN naming t11, exit 2.
- **D.** Every reader of the nightly run asks for `workflow_dispatch` (`session-state.py`, `start-full-sweep.py`, `sweep-costs.py`,
  `ci-capacity.py`, the marker steps and the red-sweep job in `ci.yml`); `batch-ci.py` and `check-merge-ready.py` ask for
  `push` only and are not affected. `nightly-sweep.yml` has `actions: write` and pins Python. `ci-capacity.py` is the only
  script that calls `suite_parts.py`. Self-tests green at HEAD: session-state 197, check-merge-ready 474, pre-ci-gates 114,
  gates-for-pr 107, brief-compose 352, sweep-red-alert 56, start-full-sweep 22, suite_parts 54, check-rm-backup 163.
- **E.** By command text given to `plan()`: exempt only inside this session's own folder in either layout. Backed up or refused:
  another session's folder in both layouts, `scratchpad-old`, a number with an extra digit, `..` chains out, links that lead out
  (`S/ln/`, `S/ln/e`, `S/ln/../f`, `S/*/`), unresolved, brace, `$(…)` and `read` variables, `CLAUDE_CODE_TMPDIR=` or
  `CLAUDE_CODE_SESSION_ID=` set in the command, a missing or malformed session id, and a `mktemp` template pointing out. Two
  forms leave an outside file unprotected on master as well, so the joining did not cause them: a link made and followed in the
  same command (`ln -s W/d S/new; rm -rf S/new/`, a bound the script states) and a `cd` redirected by `CDPATH` (backlog #1068).
- **F, except CL-2 and CL-3.** The whole part 6 diff was read. The scripts and folders it names exist; the sweep row of
  `dev-process.md` agrees with `start-full-sweep.py`, `ci.yml` and `session-state.py`.

## Not checked

- **A.** No listed file was left out. The comparison is of text and parsed entries, not of meaning, except as under C to F.
- **B.** `check-selftest-counts.py` over all 113 pinned suites: cut at 230 s, before it finished. The changed suites were run by
  name instead; unchanged suites were not. The seconds in the new cost entries were not re-timed.
- **C.** The red case was planted in one part (t11), not in each of the 15.
- **D.** Nothing was run on GitHub: that the dispatch, the fallback's token and the marker upload work there is read from the
  files, not seen. No mutation was run (`--mutate` was out of bounds).
- **E.** Delete forms other than `rm` and `find`; no delete was run.
- **F.** `docs/available-skills.md` is generated; only its diff was read.

VERDICT: NOT CONVERGED
