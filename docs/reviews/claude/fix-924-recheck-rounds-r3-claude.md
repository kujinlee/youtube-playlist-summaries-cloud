Reviewed head: 8c3bc70481496937a51ff938032e877fe8f877f4

# fix-924-recheck-rounds, round 3, Claude half

Scope: `git diff a62ebc9dc..HEAD` (the round 1 fold) and what it touches: `subject_kinds`, `round_kind`, `_moved_and_lines`,
`mark_kinds`, `close_filed`, `round_blocker`, `capped`, `thrash_window`, `hidden_rounds` in `scripts/check-review-decision.py`;
`strict_round`, `last_two_docs`, `thrash_gate` in `scripts/check-merge-ready.py`; `in_bug_hunts`, `_recheck_rounds`,
`_corpus_now` in `scripts/check-decision-scheme.py`; `docs/review-method.md` §0 Q4c. Round 1 and 2 coordinator documents read;
X2-L1 (declined) is not re-raised.

## Findings

### CL3-M1 — Medium — BLOCKER: no — caused by this branch: yes — a merge that DROPS master's lines is a 0-line re-check

`scripts/check-review-decision.py:198-217` (`_moved_and_lines`). The lines charged against the 60-line allowance are taken only
over the paths that changed between the hunt's reviewed commit `a` and now (`changed = names(a)`). A file the branch never
touched, whose master change the branch's merge throws away, is the same at `a` and at `b`, so it is never compared with "what
merging master gives" — although the tree now differs from that merge by every line master added.

Input (ran, `probe.py` case A, real git): base has `lib/a.py` (40 lines) and `lib/m.py` (10). Branch `s` adds one line to
`a.py`; r1 (hunt, `findings: []`, `fixes_nontrivial: false`) reviewed `s`. Master then adds 200 lines to `lib/m.py` and one to
`a.py`. The branch merges master but keeps its own `lib/m.py` (`git checkout <s> -- lib/m.py`). r2's verdict names that merge.

Observed: `{1: hunt, 2: ('recheck', "nothing was folded since the bug hunt r1, and 0 changed line(s) are not master's")}`.
`git diff --numstat origin/master <merge> -- lib/m.py` is `0 200`: the branch now ships a 200-line revert of master that no bug
hunt reviewed, and it passed as a re-check with 0 lines, past the one 60-line allowance (refutation target 1, "merges").

Should: a hunt (200 lines that master does not explain). Master has no re-check rule; not run at `a62ebc9dc`. The same
"paths changed since the round" shape is `check-review-recorded`'s; whether that gate also lets this merge through was not run.

Why not a BLOCKER: a round wrongly read as a re-check only stops it counting towards the cap. I found no path where it gives a
looser STOP: re-checks never count towards the 4 hunts that let `filed` answer, `converged` reads back to the last hunt, and an
empty re-check is left out of the thrash window (stricter). The effect is one extra folding round, which is the cap's subject,
not a false green.

Fix (local, tried in the scratch copy): measure over the branch's paths as well, `counted = sorted(set(names(a)) |
set(names(fork)))`, and pass `counted` to `_master_side`, `select_entries` and the line loop, keeping `moved` from `names(a)`.
With it, case A is `hunt` ("200 changed line(s) since r1 that master does not explain; 60 allowed") and
`check-review-decision.py --self-test` stays 271/271, so no current case holds this; a case for it goes with the fix.

### CL3-L1 — Low — BLOCKER: no — caused by this branch: yes — a re-check may find and fold new findings anywhere, and still counts as 0

`scripts/check-review-decision.py:145-165` (`round_kind`); `docs/review-method.md` §0 Q4c. Only a round that records a finding on
a tree that has NOT moved becomes a hunt. On a moved tree (up to 60 lines), a re-check that records and folds new Highs in code
it was not re-checking is still a re-check.

Input (ran, `probe.py` case B, real git): r1 hunt clean on a branch with `lib/old.py` (300 lines); 30 lines added to `lib/a.py`;
r2 records `R2-H1`, `R2-H2` (High, component `old`, `fixed`), `fixes_nontrivial: true`. Observed r2 = `recheck`. Case C (pure,
`mark_kinds` + `decide`): hunts r1, r2, r4, r6, r8 and finding-folding re-checks r3, r5, r7: r5 folds a High after five rounds
and the decision is ROUND_OWED; the cap's HOLD comes only at r7.

Bound: each such round needs a preceding round that folded nothing, and at the cap a non-trivial fix is a HOLD, so this
roughly doubles the rounds at most, never past the HOLD. The tool cannot tell a finding on the changed lines from one elsewhere,
so this is a stated bound, not a code fix: add to Q4c's ⚠ Bounds "a re-check's findings are not checked against the lines it
re-checks", or count a re-check that records a `fixed` finding outside a component the change touched — the first is cheaper.

## Pressed and held (ran, nothing found)

- **Hand breaks (refutation target 5)**: 14 behaviours broken one at a time in the scratch copy (`breaks.py`): found-on-unmoved
  as hunt; `moved` needing both baselines; only NEW flagged ids counting; `close_filed` keyed by id+component+severity; the
  `known < CAP_HUNTS` HOLD; the commit-exists check; High answered by hunts up to it; `hidden_rounds` sparing induced rounds;
  the larger half deciding; `declined` zeroing the allowance; an undecidable last hunt; the shallow-clone check; `thrash_window`;
  `converged` reading back to the hunt. All 14 went red, each on a case naming that behaviour.
- **Undecidable on purpose (target 2)**: from reading `capped`, `round_blockers`, `thrash_window`, `kind()`: undecidable counts
  towards `used` (the cap) but not `known`/`hunts`, so it can only HOLD sooner or keep `filed` open longer; an empty undecidable
  round is left out of the thrash window, which only keeps an armed pair in view; the round after a non-folding undecidable round
  is undecidable, and after a fold it is a hunt. The self-test cases that hold this went red when broken (above).
- **Filed Blocking (target 3)**: `close_filed` needs a later record with the same id, component and severity in `ANSWERED`;
  keying by id alone turned a case red. A later round recording `declined` closes it, which is what Q4c's "answered" says.
- **Scripts against Q4c (target 4)**: conditions 1-3, the undecidable paragraph, `filed` from the 4th hunt (Medium/Low any
  round, High from the 4th hunt, never Blocking), the last-fix HOLD and the thrash rule each match the code as read. `main()`
  marks rounds with `mark_kinds(subject_kinds(...))` before `decide`; `check-merge-ready` and `check-decision-scheme` call
  `hidden_rounds`/`subject_kinds` and re-derive nothing.
- **Merge gate against master**: `strict_round` is master's loop body moved verbatim (`r["round"] = n` became `{**r, "round": n}`).
  `last_two_docs` now leaves out only a round with no fix-induced finding that `strict_round` reads. Master's gate arms only
  when both of its last two rounds are induced, or HOLDs when one is unreadable; neither kind of round is ever left out, so
  the same two rounds are judged and every master HOLD still fires. X2-L1 is a loosening against `a62ebc9dc`, not master.

## What I ran

- `check-review-decision.py --self-test` 271/271 (worktree and scratch copy); `check-merge-ready.py --self-test` 474/474 (75 s,
  once); `check-decision-scheme.py --self-test` 282/282.
- `breaks.py` (14 hand breaks in a `git archive` copy of HEAD under the scratchpad, each restored).
- `probe.py`: real git repositories for cases A and B through `subject_kinds`, and case C through `mark_kinds` + `decide`; case
  A again against the copy with the CL3-M1 fix applied (hunt; self-test 271/271).

## Not run

- The mutation sweep (`check-plan-code.py --mutate`), as instructed; the manifest diffs were not read.
- `check-merge-ready.py` end to end (it asks GitHub); `thrash_gate` against master was judged by reading plus its self-test.
- Whether `check-review-recorded.py` itself requires a round after CL3-M1's merge.
- CL3-M1 at `a62ebc9dc`; the corpus figures in Q4c (1,296 rounds, 22 re-checks, 405 undecidable) were not re-derived.
- `check-decision-scheme.py` in a clone without the reviewed commits.

## Loosening answers
LOOSENING-CHECK 08af6dd5797d: not a loosening
LOOSENING-CHECK 6414d2c20a3b: not a loosening
LOOSENING-CHECK 130a6b31c135: not a loosening
LOOSENING-CHECK d4d9a231729a: not a loosening
LOOSENING-CHECK 8bc09b85bc1a: not a loosening
LOOSENING-CHECK 7ba89b7ce3d6: not a loosening
LOOSENING-CHECK ad0302c5ca59: not a loosening
LOOSENING-CHECK 5f28e9872c29: not a loosening
LOOSENING-CHECK 5313ab6cb322: not a loosening
LOOSENING-CHECK 1c0ee5d57ee7: not a loosening
LOOSENING-CHECK 294a7851e4f3: not a loosening
LOOSENING-CHECK b0ebfc09d31c: not a loosening
LOOSENING-CHECK 7a6d41728f5d: not a loosening
LOOSENING-CHECK fa6b4fa144e3: not a loosening
LOOSENING-CHECK 9b2be04ebf84: not a loosening
LOOSENING-CHECK 86d7ea84f9e9: not a loosening
LOOSENING-CHECK 539e6db50b8e: not a loosening
LOOSENING-CHECK 7bf941a64cff: not a loosening
LOOSENING-CHECK 8b6e929c5062: not a loosening
LOOSENING-CHECK 848965d6c9e5: not a loosening
LOOSENING-CHECK dc98cd6b7043: not a loosening
LOOSENING-CHECK a60941c43ba6: not a loosening
LOOSENING-CHECK 618d8441dbef: not a loosening
LOOSENING-CHECK 779f87a6357f: not a loosening
LOOSENING-CHECK 275d8a1ee51e: not a loosening
LOOSENING-CHECK f68171d88564: not a loosening
LOOSENING-CHECK dbc568e10ff0: not a loosening
LOOSENING-CHECK 3e7878c75ec8: not a loosening
LOOSENING-CHECK 40b39c08f32b: not a loosening
LOOSENING-CHECK 7a2cb6c2e2a1: not a loosening
LOOSENING-CHECK 352b1d3be1f0: not a loosening
LOOSENING-CHECK 5f9c959e461e: not a loosening
LOOSENING-CHECK 21b4f82ab1e9: not a loosening
LOOSENING-CHECK b39335b4e409: not a loosening
LOOSENING-CHECK e6b130dcea74: not a loosening
LOOSENING-CHECK b81298907872: not a loosening
LOOSENING-CHECK 90ff1c609638: not a loosening
LOOSENING-CHECK ff0cfbffe0fd: not a loosening
LOOSENING-CHECK 2549f59673bc: not a loosening
LOOSENING-CHECK 713f8ba2c39f: not a loosening
LOOSENING-CHECK 6aa13ba62037: not a loosening
LOOSENING-CHECK ab64355fb90d: not a loosening
LOOSENING-CHECK ddc3bab84a21: not a loosening
LOOSENING-CHECK f9677055b604: not a loosening
LOOSENING-CHECK db61ff42082e: not a loosening
LOOSENING-CHECK 7abc7d366acc: not a loosening
LOOSENING-CHECK 59686ee3b1a9: not a loosening
LOOSENING-CHECK 67bfbc524cf0: not a loosening
LOOSENING-CHECK 338e83cca2ed: not a loosening
LOOSENING-CHECK 6b172572ea49: not a loosening
LOOSENING-CHECK 6b1779174b3e: not a loosening
LOOSENING-CHECK bcee5ee0e3bb: not a loosening
LOOSENING-CHECK 30368e27af1a: not a loosening
LOOSENING-CHECK 59a65ed97834: not a loosening

VERDICT: NOT CONVERGED
