Reviewed head: c21631c1237182ebc101abe8ab1a6b6747c08e4a

# review-decision-661 — round 1 — Claude half

Subject: branch `review-decision-661` (backlog #661, #656) at HEAD `c21631c1` (build `117336ef`, landing `c21631c1`).
Reviewed: `git diff origin/master..HEAD` — `scripts/check-review-decision.py`, its mutation manifest,
`docs/round-header-template.md`. Mandate: REFUTE the claim.

## Findings

### C1 — Medium — deliverable — `rounds-for` — the exact subject match drops a real round, so a previously-whole subject now refuses

`scripts/check-review-decision.py:717` (`ROUND_FILE = ^(?P<subject>.+)-r(?P<n>\d+)-coordinator\.md$`) and the new
filter in `rounds_for` (`:776-777`). The corpus holds two coordinator files of the shape `<s>-rN-<suffix>-coordinator.md`:
`dashboard-retire-spec-r4-phase6-coordinator.md` and `586-slice1-phase6-coordinator.md`. The first is a ROUND of
`dashboard-retire-spec` — its header says `round: 5`, `subject: dashboard-retire-spec`, and its prose says it took
the slot after r4 *because* `check-review-decision.py` refuses two documents claiming one round. The old glob read
it; `ROUND_FILE` does not match it, so the new `rounds_for` silently skips it.

Measured (old module = `origin/master`'s file, new = HEAD's, both over this worktree's `docs/reviews/coordinator`,
`decide(rounds, "full-loop", True)`):

| subject | old rounds | new rounds | old decision | new decision |
|---|---|---|---|---|
| `dashboard-retire-spec` | 7 (r1-r4, r4-phase6 as 5, r6, r7) | 6 | ROUND_OWED | **CANNOT_RUN** — "rounds are not gapless: found [1, 2, 3, 4, 6, 7]" |
| `plan-586` | 11 (own r1-r3 + `plan-586-redesign` r1-r8) | 3 | CANNOT_RUN (duplicate rounds [1,2,3]) | ARCHITECTURE_REVIEW (`ledger-trust` fix-induced in r2 and r3) |

`plan-586` is the intended fix and its new answer is right (the redesign subject is separate; `plan-586` did go to a
redesign). `dashboard-retire-spec` is a regression: question (5) of the brief — did any previously-whole subject start
refusing? — is answered YES, by this subject. It fails CLOSED (CANNOT RUN, exit 2), which is why this is Medium and not
High. `recorded_subjects` shares the grammar, so it also cannot name such a subject. No self-test case carries a
`-rN-<suffix>` file name, which is why 160/160 and 40/40 are green over it.

Fix (a hypothesis — run it on the corpus): let the grammar accept an optional suffix after the round number,
`-r(?P<n>\d+)(?:-[a-z0-9]+)?-coordinator\.md$` (greedy `.+` still backtracks to `dashboard-retire-spec`, and
`plan-586-redesign-r1` still resolves to `plan-586-redesign`), plus a case with a `<s>-rN-phase6` file; or decide the
suffix shape is illegal and rename the file — but then say so in `round-header-template.md`.

### C2 — Low — instrument — `main-wiring` — the CLI wiring of #656 is pinned by no case and no mutation

`scripts/check-review-decision.py:1453-1463`. Every #656 case drives `recorded_subjects`, `resolve_subject` and
`rounds_for` directly; nothing drives `main()`. Reverting `rounds = rounds_for(subject)` to `rounds_for(branch)`, or
dropping `args.subject` from the `resolve_subject` call, survives the self-test. Verified by hand instead: with
`REPO` pointed at a fixture holding `hse-b` and `hse-c` and `_git` stubbed to branch `hse`, `main([])` prints
`CANNOT RUN — no rounds recorded as 'hse', and 2 subjects under it (hse-b, hse-c) — pass --subject to name one` and
returns **2** (the CANNOT RUN code, not a pass). The behaviour is right today; nothing keeps it right.

### C3 — Low — deliverable — `resolve-subject` — edge inputs to `--subject` are not refused

- `--subject ""` is falsy, so it silently falls through to branch resolution (`if explicit:`, `:733`).
- `--subject <name with no rounds>` reports `rounds=0` and prints no note — indistinguishable from a branch that has
  not been reviewed. A typo'd slice name reads as "no review yet", which `decide` answers as round-owed, so it fails
  safe, but the reader is not told the name matched nothing.
- `--subject 'a[1]'` reads 0 rounds although `a[1]-r1-coordinator.md` exists (the subject is a glob pattern in
  `d.glob(f"{subject}-r*...")`). Git refnames forbid `[`, so only `--subject` can reach it; pre-existing, now reachable.

### C4 — Low — instrument — `round-file-grammar` — a second copy of the coordinator file-name grammar

`ROUND_FILE` (`check-review-decision.py:717`) restates `COORD_DOC` in `scripts/check-merge-ready.py:1806`
(`(?P<subject>.+)-r(?P<n>\d+)-coordinator\.md`). Today they agree, including on C1's blind spot; a fix to C1 in one
will not reach the other. Import one from the other, or note the pairing at both.

## Brief questions, answered

1. **Aliases.** The mapping happens inside `_validate`, which `parse_header` calls for every finding; `round_blocker`,
   `review_scope`/`scope_tally`, `converged`, `convergence_unreachable` and `main`'s summary all read the rounds
   `rounds_for` returned through `parse_header`, so all see the canonical value. `parse_round` (the UNVALIDATED reader
   `check-merge-ready.py` uses) is NOT mapped, but that consumer reads only `fix_induced`/`component`, never
   severity — no gap. Mixed-case canonicals map (`HIGH`, `blocking`, `medium` cases pass). No alias collides with a
   canonical (the table is lower-cased keys onto four values, position for position). Major→High agrees with
   `round_blocker`'s "Blocking/High open blocks" and with the review halves' use of MAJOR as the tier below a BLOCKER;
   for the six subjects newly read whole (`586-slice2`, `586-slice3`, `619r1`, `agent-watchdog`,
   `mutation-early-stop`, `phase6-detector4`) I re-ran with `major→Medium` and NO decision changes, so no real
   coordinator doc's decision turns on High-vs-Medium today; the documents whose decision changes are those six,
   from CANNOT RUN to an answer (e.g. `phase6-detector4`: ROUND_OWED, r1's fixes non-trivial — right, r1 folded code).
   `Nit` still refuses in 9 subjects' first-failing finding (`drop-explain-skills`, `explain-w1-task1`, ...) — the
   stated intent.
2. **resolve_subject fixtures** (pure function + `main` on a temp REPO): own rounds AND slices → own, slices named;
   no own + one slice → that slice, with a note; two slices → raises, `main` rc=2; `x-a` vs `x-ab` → branch `x-a`
   does not take `x-ab`, branch `x` refuses both; regex metacharacters (`a.b`, `a+b`) → literal (`startswith`, no
   regex); branch with `/` → no file name can carry one, so it resolves to itself, `rounds=0` (true). All correct.
3. **rounds_for exact match.** `<s>-rN-coordinator.md` with N = 1, 2, 10, 11 → [1, 2, 10, 11]. It reads
   `coordinator/` only, as before — the `claude/` and `codex/` halves were never its input. Every subject whose count
   changed: `plan-586` 11→3 (correct) and `dashboard-retire-spec` 7→6 (wrong — C1). No other subject's count or
   error changed except through the severity mapping.
4. **Mutations.** All 7 hand-applied on a detached scratch worktree: each kills its named case. The broad ones also
   kill neighbours (alias removal: 15 failures; MAJOR→Medium: 4) — expected, the named case is among them; none is
   equivalent. Harness: `check-plan-code.py --mutate . --only scripts/check-review-decision.py` on the scratch copy →
   40 mutations, 40 killed, 40 attributed, 0 survivors.
5. **Disposition/aim stops.** The subjects that moved from a severity refusal to a disposition/aim refusal were
   refusing before too — no regression there. The one previously-whole subject that now refuses is
   `dashboard-retire-spec`, through C1, not through the mapping.

Claim's numbers: severity refusals **39 → 6** reproduced exactly (counting `has severity=` errors over the 238
subjects the old glob names). Whole subjects measured **125 → 131** here against the claimed 126 → 132 — the same +6;
the off-by-one is the corpus size (238 here vs 239 claimed), not worth a finding.

## Gates (run at `c21631c1`, measured under load)

| check | rc | result |
|---|---|---|
| `check-review-decision.py --self-test` | 0 | 160/160 |
| `check-selftest-counts.py --only scripts/check-review-decision.py` | 0 | pin verified |
| `check-fixture-variation.py` | 0 | OK |
| `check-shipping-sets.py --self-test` | 0 | 213/213 |
| `check-shipping-sets.py --map docs/marketplace/components.json` | 0 | 0 gaps |
| `check-ratchet-contract.py` | 0 | 73 guards, OK |
| `check-docs.py` | 0 | integrity OK |
| `gen-backlog-page.py --self-test` | 0 | 253/253 |
| `check-sweep-growth.py` | 0 | covered by the 1 s allowance |
| all-manifest anchor resolve (7175 mutations) | 0 | 0 problems |
| `check-plan-code.py --mutate . --only scripts/check-review-decision.py` (scratch worktree) | 0 | 40/40 killed, 0 survivors |

NOT RUN: `test:integration`, `test:e2e` (not touched by this diff); the full mutation sweep (CI's).

VERDICT: NOT CONVERGED
