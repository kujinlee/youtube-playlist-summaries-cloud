Reviewed head: fceeb98e7f19d19dc99ef48836d2bc38f68668e9

# explain-w1-s6 r4 (Claude half): the merge of origin/master (PR #673, e64790d5) into PR #674

Subject: the conflict resolution in merge fceeb98e (parents c2e37895 = S6 branch, e64790d5 = master; merge base
4d2f76f8; master gained #671, #672 and #673 since that base). Mandate: refute the resolution. Every check ran in
a `git archive HEAD` copy (node_modules symlinked from the worktree; a second copy `git init`-ed for the git-reading
`--run`), except `check-sweep-growth.py --base origin/master` and `check-backlog-closure.py`, which ran read-only
in the worktree (git status clean afterwards).

## Findings

None at BLOCKER, High, Medium or Low. Each refutation attempt and what it found:

1. **ci.yml `--require` list: adding `server-suite-wave1-only` was RIGHT.** The merge base's list had 10 targets.
   The branch's (HEAD^1) list added `server-suite-wave1-only` (commit 35829a7d, S6 plan Task 9: "ci.yml:
   server-suite-wave1-only joins check-explain-wave1's --require list") and `page-root-per-project` (Task 10).
   Master's (HEAD^2) list added the six of #671/#673 (`closure-generator`, `closure-runner`,
   `generator-suite-without-hook`, `hook-suite-without-hook`, `subset-gate-closed`, `subset-gate-fires`) and never
   had S6's two because master never had S6. The target itself existed in the script at the base (14 mentions at
   4d2f76f8); it was simply not required until S6 made the server suite run without the repo tree. So the merge's
   18 = 10 + 6 (master) + 2 (branch), no duplicates (`uniq -d` empty). It equals the script's own identity-case
   literal of 18 targets (`scripts/check-explain-wave1.py` "the targets are the fifteen of plan Task 1, the two
   subset gates of Task 6 and target 16"). `--run --require <that list>`: **18 met, 0 not met, 0 not run, rc 0**,
   including `server-suite-wave1-only — self-test: 416/416 passed`.
2. **Nothing dropped.** For each of the 8 FILES, every line either side added since the base was searched for
   verbatim in HEAD. The only misses are lines the resolution deliberately replaced: the two `--require` lines, the
   two docstring case counts (`# 86` / `# 89` -> `# 95`), the two target identity-case labels/literals, the pins
   (`373`/`24`/`21` -> `373`/`27`), and the sweep-costs `sources` string and `"mutations": 19`. backlog.md,
   decision-log.jsonl, check-explain-wave1.json and sweep-growth.jsonl: 0 missing either side.
3. **Mutation manifest.** check-explain-wave1.json: base 18, branch 24, master 21, HEAD 27; HEAD's set equals
   (branch ∪ master) minus anything either side removed (neither removed any), 27 unique. check-plan-code.json:
   base 370, branch 373, master 370 (its 370 -> 375 -> 370 netted 0), HEAD 373.
4. **Pins recomputed from the manifests, not from the diffs.** Every key of `EXPECTED_MUTATIONS` (110) against the
   count of entries in `scripts/mutations/*.json`: 0 mismatches; total 7,141, the same total `sweep-costs.py --fit`
   prints.
5. **Mutations.** `check-plan-code.py --mutate . --only scripts/check-explain-wave1.py --allow-long-local`:
   27 mutations, 27 killed, 27 attributed to the case each names, 0 survivors, rc 0 (a diagnostic slice). The
   first attempt without node_modules was CANNOT RUN and was discarded, not counted.
6. **sweep-costs.json row** for check-explain-wave1: `mutations` 27 (= pin), price 36 s (branch's) over master's
   33 s. Keeping the higher price is conservative; the sources string records the re-time (median 24.13 s x 1.44 =
   35 s). check-plan-code's row is master's pooled one (1110 / 19 samples), correct since the branch had not
   re-priced it. `--fit` FITS both events (schedule 7,184 / 7,380 s, 3% spare; other 3,622 / 3,780 s, 4%).
7. **Ledgers.** sweep-growth.jsonl: master's 9 rows then the branch's 6, none duplicated; `check-sweep-growth.py
   --base origin/master` growth 643.4 s against a 665 s allowance (38+228+229+1+114+55), OK. decision-log.jsonl:
   405 rows, all parse, 0 duplicate lines, branch's two `explain-w1-s6` rows last; `check-decision-scheme.py` rc 0
   (its WARN lines are corpus-level triggers, not about this merge). backlog.md: master's rows 777-781 and the
   branch's 782-783 both present, row 754 takes master's text, no duplicate row number.

## rc table

| Command (where) | rc | Result |
|---|---|---|
| `check-explain-wave1.py --self-test` (copy) | 0 | 95/95 |
| `check-explain-wave1.py --run --require <ci.yml's 18>` (git-init copy) | 0 | 18 met, 0 not met, 0 not run |
| `check-plan-code.py --mutate . --only scripts/check-explain-wave1.py --allow-long-local` (copy) | 0 | 27/27 killed, 0 survivors |
| `check-plan-code.py --self-test` (copy) | 0 | 508/508 |
| `sweep-costs.py --fit` (copy) | 0 | FITS, both events |
| `sweep-costs.py --self-test` (copy) | 0 | 65/65 |
| `check-sweep-growth.py --base origin/master` (worktree) | 0 | 643.4 s <= 665 s |
| `check-sweep-growth.py --self-test` (worktree) | 0 | 50/50 |
| `check-decision-scheme.py` (copy) | 0 | WARN only |
| `gen-backlog-page.py --self-test` (copy) | 0 | 253/253 |
| `check-backlog-closure.py` (worktree) | 0 | 10 stale-row WARNs, none about rows this merge touched |
| pins vs manifests (ad-hoc AST + JSON count, copy) | — | 0 mismatches, total 7,141 |

## NOT RUN

- The full `check-plan-code.py --mutate .` sweep (only the check-explain-wave1 slice ran); check-plan-code's own
  373 mutations were not run here.
- `check-shipping-sets.py --self-test` (no FILE in this merge is owned by it; its subset gates were exercised
  through targets `subset-gate-closed` / `subset-gate-fires`, both MET).
- `check-review-recorded.py` (this file is what it waits on).
- `check-explain-wave1.py --run` in the copy WITHOUT git: 17 NOT RUN (CANNOT RUN, not a repo) — an artefact of the
  copy, superseded by the git-init copy's 18 met.
- `check-backlog-closure.py` in the copy: CANNOT RUN (one-commit history) — superseded by the worktree run.

VERDICT: CONVERGED
