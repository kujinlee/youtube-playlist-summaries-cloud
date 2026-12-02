# Architecture review (Phase 6) — PR #678, the prompt-name refusal (`stalled-work-prompt-skip`, backlog #614 first half)

- **Subject:** branch `stalled-work-prompt-skip`, PR #678. `scripts/codex-review.py` refuses a `--prompt-file` whose
  basename has the review-half shape; `scripts/record-review-verdict.py` refuses such a `--prompt`; the shape is a
  literal twin of `check-stalled-work.HALF_RE`.
- **Armed by:** THRASHING. `python3 scripts/check-merge-ready.py --pr 678` printed: *thrashing armed:
  stalled-work-prompt-skip's component 'prompt-name-refusal-wording' carried fix-induced findings in both r3 and r4*.
- **Read first:** `docs/dev-process.md` → Phase 6; `docs/review-method.md` → *The arming condition — full account*;
  `CONTEXT.md` (→ *Review identity*); `docs/adr/` (17 records, none governs review tooling; none re-litigated); the
  PR diff; rounds 1–5 under `docs/reviews/{claude,codex,coordinator}/stalled-work-prompt-skip-r*.md`; commits
  25630090 (the r2 redesign), 236c505e and 9c907dd3.
- **Changed by this review:** this document and two rows in `docs/backlog.md` (793, 794). No code.
- **Tagging:** **[M]** measured in this review, by running the thing; **[I]** inferred from reading.
- **Baseline:** reviewed at 9c907dd3 (the code head; 0f84e9a4 on top adds only round-5 review documents).
  Self-tests on a `git archive` copy of that head [M]: `codex-review.py` 237/237, `record-review-verdict.py`
  101/101, `check-stalled-work.py` 254/254.
- **Instrument:** two scratch copies outside the repository (`git archive` of 3f1a1ede and of 9c907dd3, each
  `git init`-ed so `check-shipping-sets.py --map` can run), and prototypes applied to the second copy only.

## Conclusion

**PROSE FLOOR / BRANCH COVERAGE, NOT A WRONG SHAPE. Nothing here blocks the merge.** The arming is close to a false
positive, and the one real mechanism defect in the component was already removed by the round-3 fold.

1. **The r3 → r4 "fix-induced" link is not to the previous round's fix [M].** Round 4's L1 (a basename ending in a
   newline gets a wrong suggested name) comes from `base[:-3]`, and that slice is already in the round-2 redesign
   commit: `git show 25630090:scripts/codex-review.py` has `prompt-{base[:-3]}.txt`. The round-3 fold edited the
   same line (to stop `prompt-prompt-` doubling) and kept the slice. So round 4 found a round-2 defect that round
   3 walked past, in a line round 3 touched. That is one finding the fold failed to remove, not a finding the fold
   created.
2. **The component's three findings are two different things.** Round 3's L1 was a mechanism defect: one function
   returned a finished sentence starting `CANNOT RUN`, and the second caller rewrote it with `.replace` to fit its
   own exit code. The round-3 fold removed that mechanism: `prompt_name_refusal` now returns a reason only, and
   each caller prints its own prefix and its own rc. Round 3's L3 and round 4's L1 are both in one small place:
   the EXAMPLE name, built by slicing the basename. That is branch coverage of a string builder, all Low.
3. **The rc split is not a defect [M].** `record-review-verdict.py` has had `RC_WRITTEN, RC_REFUSED, RC_CANNOT_RUN
   = 0, 1, 2` since before this PR; "refused" is rc 1 there and rc 2 in `codex-review.py`. Each script follows its
   own contract; round 4's Codex half checked the split and reported it consistent. A shared owner for the WORDING
   would re-create the coupling round 3 removed.
4. **What does have a structural cause is next to the armed component, not in it.** Two things, both filed:
   - the half-name grammar has no single owner: this PR added one more copy of a regex that already lived in three
     scripts, and binding the new copy cost a CI red, a twin, an equality case, a mutation and two round-5 Lows
     (backlog #793);
   - `docs/plugins.md` states `codex-review.py`'s rc 2 as "fall back" plus a growing list of exceptions, while
     every rc-2 exit in the script is an invocation refusal where falling back is wrong (backlog #794).

**The observations that would make this conclusion wrong:**

- `git show 25630090:scripts/codex-review.py | grep -c 'base\[:-3\]'` prints 0 (then round 4's L1 was created by
  the round-3 fold, and the arming is exact).
- A round after this one reports a finding in `prompt_name_refusal` that is not about the example name.
- `record-review-verdict.py`'s rc for a refusal is found documented somewhere as 2.

## 1. The finding chain, per finding

Component `prompt-name-refusal-wording`, plus the neighbours that share its code.

| Round | Finding | What it is | Caused by previous fold? | Can a redesign remove it? | Kind |
|---|---|---|---|---|---|
| r3 | Claude M1, `rc-contract-docs` | `docs/plugins.md` said rc 2 → fall back; the new refusal is rc 2 and must not fall back | yes (the r2 redesign added the exit) | **yes** — state rc 2 by class, not by exception list (#794) | prose contract |
| r3 | Claude L1, `prompt-name-refusal-wording` | the rc-1 caller printed `CANNOT RUN`, patched with `.replace` | yes (r2 redesign) | yes, and it was: reason-only function, r3 fold | mechanism, **removed** |
| r3 | Claude L3, `prompt-name-refusal-wording` | `prompt-x-r1-codex.md` was told `prompt-prompt-x-…` | yes (r2 redesign) | yes — build the example from the match groups (#793) | branch coverage |
| r4 | Codex L1, `prompt-name-refusal-wording` | `x-r1-codex.md\n` is refused and told a wrong name | **no** — `base[:-3]` is in 25630090; the r3 fold kept it [M] | yes — same repair as r3 L3 (#793) | branch coverage |
| CI | 236c505e | importing `check-stalled-work` made package `recall` reach an unshipped hook | yes (r2 redesign's import) | yes — own the shape in a module with no hook (#793) | composition |
| r5 | Claude L1, L2 | the twin's stated reason is wrong; a drifted twin is caught only by the other script's suite | yes (236c505e) | yes — no twin, no reason to state (#793) | prose / locality |

Round 4's L1, re-measured at 9c907dd3 [M]: `prompt_name_refusal('x-r1-codex.md\n')` suggests
`prompt-x-r1-codex..txt`. (The review and backlog row 614 quote `prompt-x-r1-codex.m.txt`; the defect is real, the
quoted string is not what the head prints.)

## 2. The structural cause

**Not the wording, and not the rc.** Two facts sit under the chain.

**(a) One grammar, four scripts, no owner [M].** The review-name shape `<subject>-r<N>-<who>.md` is written out in
`scripts/check-review-rounds.py` (`SHAPES`, two orders, three writers), `scripts/check-stalled-work.py` (`HALF_RE`,
`COORD_RE`), `scripts/check-merge-ready.py` (`COORD_DOC`) and, since this PR, `scripts/codex-review.py`
(`HALF_NAME_RE`). The PR needed "exactly what `--scratch` reports", reached for the script that reports it, and
that script drags a hook into a package's closure. Reproduced [M]: `check-shipping-sets.py --map` on 3f1a1ede
prints `hidden: .claude/hooks/stalled-work.sh — package 'recall' executes it, and only the glob exclusion
'.claude/hooks/*' covers it`, 1 gap, rc 1; on 9c907dd3, 0 gaps, rc 0. The twin is the correct local repair and it
is bound in CI (`check-selftest-counts.py` re-runs both suites). It is also a second copy with a comment whose
reason is wrong: `docs/marketplace/components.json` lists `codex-review.py` as an EXCLUSION; it does not ship, the
closure walk merely reaches it (round 5 L1 says the same).

**(b) An rc documented as a rule plus exceptions [M].** `codex-review.py`'s `main` has nine exits with rc 2: the
retired `--verdict`, the half-named prompt, `--out` missing, `--review-id` missing, a refused review id, a refused
`--out` path, no prompt, an unwritable verdict path, an existing file without `--allow-overwrite`. None of them
means Codex is unavailable; the "gate did NOT run, fall back" exit is rc 1. `docs/plugins.md` line 127 says
`2 = CANNOT RUN → fall back` and names two exceptions. Every refusal added to the script is a new exception the
line does not carry until a reviewer finds it; round 3's M1 was that.

## 3. The redesigns, measured

| Redesign | Result [M] | Verdict |
|---|---|---|
| **A.** `codex-review.py` drops its regex and asks `check-review-rounds.parse` (already imported) | `--map` 0 gaps, but 236/237: `parse` also accepts the legacy order, so `s6-codex-r1.md` is refused although `--scratch` does not report it, and the refusal's sentence becomes false | rejected |
| **B1.** `check-review-rounds.py` owns `HALF_NAME_RE`; `codex-review.py` takes `_rounds.HALF_NAME_RE`; `check-stalled-work.py` loads `check-review-rounds.py` by path | 237/237, 101/101, 254/254, `check-review-rounds.py` 90/90, `--map` 0 gaps; load cost 6 ms (min of 5) | **recommended**, filed #793 |
| **C.** build the example from the match (`subject`, `n`, `who`), stripping any leading `prompt-` | over six names incl. `x-r1-codex.md\n` and `prompt-prompt-x-r1-claude.md`: every suggestion is `prompt-<subject>-r<N>-<who>.txt` and none is itself refused | **recommended**, rides #793 |
| **D.** one shared owner for the refusal's wording and rc | not built: it is the coupling the r3 fold removed | rejected |
| **E.** `docs/plugins.md` states rc 2 by class | prose only | **recommended**, filed #794 |

B1 is a prototype, not a patch: it deletes the twin, its equality case and its mutation, and moves the shipping
edge pin again. `check-shipping-sets.py --self-test` could not be read in the scratch copy (172/213, the failures
are `CANNOT RUN … node_modules/markdown-it … is absent`): **treat that suite as NOT RUN** for B1.

## 4. Tried, and failed, to find a live hole

- The refused set equals the reported set at head: the identity case passes, and Prototype A's failure shows the
  case is live (it went red on the one name where the two sets differ).
- Corpus [M]: 3,465 filed `.md` under `docs/reviews/`; 1,734 match the half shape; 63 are legacy-order only. The
  session scratch top level held 674 files, 0 half-named, 20 named `prompt-*.txt`; `check-stalled-work.py --scratch`
  reported 0 unfolded halves.
- The stated BOUND stands and is already on row 614: a brief written by hand, or handed to an agent without either
  tool, is not refused.

## 5. Decided this slice and not written down

- **"Refused" has two exit codes on purpose** — rc 2 in `codex-review.py`, rc 1 in `record-review-verdict.py`.
  Each follows its own script's contract. Recorded here; row 794 puts the first half in `docs/plugins.md`.
- **A package-reachable script may not import a script with a hook**, even when both are exclusions. The guard
  (`check-shipping-sets.py --map`) enforces it; the comment at the twin explains it with the wrong word ("ships").

## 6. For the coordinator

- **Before the merge:** nothing from this review. The thrash gate is answered by this document being committed in
  the PR's range.
- **Backlog #793** — one owner for the half-name shape in `check-review-rounds.py`, the twin deleted, the example
  built from the match. Closes r4 L1 and r5 L1/L2 on row 614. Size S.
- **Backlog #794** — `docs/plugins.md` rc line: rc 2 is an invocation refusal, fix and re-run; fall back on rc 1
  only. Size XS.
- Row numbers start at 793 because the open branch `explain-w2-spec` (PR #677) already uses 791 and 792.
