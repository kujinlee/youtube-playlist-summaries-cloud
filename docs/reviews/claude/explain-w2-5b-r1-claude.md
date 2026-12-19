Reviewed head: 25c53f05d455fcb6aafcfdde833ac7cd3dbf4c78

# explain wave 2 Task 5b (the status vocabulary gets a module of its own) — round 1 — Claude half

Subject: `git diff 9d1b28ca6..HEAD` in worktree `explain-w2-s1b-vocab`, against the plan
`docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md` §Task 5b (behaviours 1–14, FAILS IF, mutation list).
Mandate: refute the build's claims by running code. Every probe ran against the worktree read-only, or against a
`git archive HEAD` copy under the session scratchpad (`.../scratchpad/m5b/`), never the worktree's files.

## Findings

| # | Sev | Where | Failure scenario | How verified |
|---|---|---|---|---|
| L1 | LOW | `scripts/backlog_status.py:60-72` (`_Forwarding`) | The refusal covers `setattr` only. `del backlog_status.row_pin` SUCCEEDS, after which `backlog_status.row_pin` raises `AttributeError` (the module `__getattr__` at :53 forwards only the five `REBOUND` names, not the seven from-imported ones). `vars(backlog_status)["PENDING"] = x` also succeeds and shadows the owner (`backlog_status.PENDING is backlog_vocab.PENDING` → `False`). Both contradict the FAILS IF clause "`backlog_status.<name>` can differ from `backlog_vocab.<name>` at any moment". No file in `scripts/` does either today (grep for `setattr(`/`patch.object(` on any alias: none), so this is a gap in the guarantee, not a live defect. Fix if wanted: a `__delattr__` mirror of `__setattr__`; the `vars()` write cannot be closed and should be named as the bound. | probe script: `del` → no raise, `hasattr(s,"row_pin")` → `False`; `vars` write → `s.PENDING is v.PENDING` `False`. `setattr` on all 12 names → `AttributeError` naming `backlog_vocab.<NAME>` (correct). `mock.patch.object(s,"PENDING",…)` → refused. |
| L2 | LOW | commit `161e3707e` message, item 4 | It reports "35 (STATUSES 14, ROOT 13, RECORD_PATH 7, CLOSED 1)" read sites converted, and says the plan's 46 is "a different count, reported, not absorbed". That is a miscount, not a different population. A tokenizer over the pre-edit file at `657cc7475` gives exactly the plan's 46 (ROOT 17, RECORD_PATH 11, STATUSES 16, CLOSED 2). The new file holds **41** `_V.<NAME>` tokens (ROOT 16, RECORD_PATH 10, STATUSES 14, CLOSED 1). The other 5: 2 are the `global ROOT, RECORD_PATH` tokens of the old `_apply_cli`, which are bindings rather than reads and were correctly deleted, and 3 are the old test line `:2432`, which was rewritten. The commit's 13/7 leaves out `_apply_cli`'s three `_V.ROOT`/`_V.RECORD_PATH` lines (`:1515/1516/1520`). **No site was missed.** No bare read of any of the five remains: the only bare tokens are the keyword arguments `STATUSES=`/`CLOSED=` at `:2376`. Only the PR/commit prose is wrong. | tokenize both versions and count `NAME` tokens by their preceding `X.`; listing by line. |
| L3 | LOW | `scripts/mutations/backlog_status.json`, "case 1.2 still skips the old owner" | The mutant rewrites `VOCAB_FILE = "backlog_vocab.py"` → `pathlib.Path(__file__).name`. `VOCAB_FILE` is also the file that cases 2, 9b and 10 copy into temp trees, and case 3.24 / the vocabulary's own-suite case read it too. So the mutant turns **6** cases red, not just behaviour 2's. The named case does die for the named reason (`([], [])` vs `(['backlog_status.py'], [])`), so the harness's attribution holds. But the mutant is broader than its name: a regression that only re-pointed `skip=` in case 1.2 is tested here only incidentally. A tighter mutant would edit the `skip=` argument at the call site of case 1.2. | applied to a copy, ran the suite: 6 `[FAIL]` lines including the named one. |
| L4 | LOW (process; informational) | `docs/marketplace/inventory.json` (row `backlog-vocab`), `docs/asks/2026-12-19-d1-answer-over-backlog-vocab.md` | Behaviour 14 expects `check-inventory.py` to report "no finding naming `backlog-vocab`". It exits **rc=3**: the D1 checkpoint fires again because a phase-1 row joined, and its message names `backlog-vocab`. The build anticipated this and filed the ask, so this is the checkpoint working as designed and not a defect. Two consequences: the merge HOLDs on the owner's answer, and behaviour 14 as written is not met. The coordinator should record that in the PR rather than tick behaviour 14. | `python3 scripts/check-inventory.py` → rc=3, first line `CHECKPOINT: the D1 checkpoint FIRED over 34 phase-1 rows … phase-1 rows now also: backlog-vocab.` |

No BLOCKER, HIGH or MEDIUM.

## What I tried to break and could not

- **Probe 1 — two live copies of the vocabulary.** The plan's mechanism holds:
  - Through the old name, `setattr` on all 12 *Produces* names is refused, naming `backlog_vocab.<NAME>`. After the
    refusal, `vars(backlog_status)` holds none of the five.
  - A binding entered in the owner is seen through the old name: `mock.patch.object(backlog_vocab, "PENDING", …)`,
    then `backlog_status.PENDING` and `backlog_status.is_pending`.
  - A path-load of `backlog_status.py` under another name (`bs2`, registered in `sys.modules`) gets class
    `_Forwarding` and `_V is backlog_vocab`, and refuses writes too. An unregistered path-load raises `KeyError` at
    `:34`, which predates this diff.
  - A path-load of `backlog_vocab.py` under another name does create a second copy. No script does this. It is
    exactly what the goal-tree mutation simulates, and that mutant is killed (below).
  - The other importers all read through forwarding or through the owner:
    - `gen-status-ask-page` (`BS.STATUSES`, `BS.norm_ask_path`, `BS.load_record`, `BS.row_pin`, and
      `BS.RECORD_REL`, which stays in `backlog_status`);
    - `goal-tree` (`_BS.STATUSES`, `_BS.NEEDS_YOU`, `_BS.bound_pending`, `_BS.row_pin`);
    - `check-reference-namespace` (now `import backlog_status` by name; `migrate_line`/`_cells` present).
  - Every `_BS.<name>` that `gen-backlog-page.py` and `check-docs.py` use exists in `backlog_vocab`.
  - The generator's 8 writes (`:3067/3071/4702/4708/4808/4812/4854/4860`) now rebind the owner.
  - `backlog_status.py` has no `global` statement and no `globals()` write, and no module-level binding of the five.
- **Probe 3 — mutations.**
  - Run with `check-plan-code.py --mutate . --only …` (it stages a copy):
    - `backlog_vocab.json`: 8/8 killed and attributed;
    - `check-docs.json`: 8/8;
    - `check-reference-namespace.json`: 44/44.
  - The 5 new `backlog_status.json` entries were applied by hand to copies. The control copy is green (99/99). Each
    turns its named case red:
    - PENDING by value → case 4, plus 3 and 4b;
    - case-1.2 skip → behaviour 2 (see L3);
    - `_apply_cli` own root → behaviour 7, plus 3, 4b and four apply cases;
    - `__setattr__` dropped → 4b only;
    - from-imported `STATUSES` → 3b only.
  - The rewritten goal-tree mutation (a second `backlog_vocab` loaded by path) was applied to a copy. The control is
    green (856/856). The named case goes red with `([False], [], [False], [])` vs `([True], [7], [False], [])`: the
    binding no longer reaches the parser or the reader, which is the reason the case names.
  - The case has a control read under `bound_pending({})`, so it cannot pass on an ambient EVERY_ROW.
  - The mutant also raises `ShapeError` in the neighbouring "pending row waits on the owner" case. That is collateral,
    and attribution is still correct.
- **Probe 4 — closures and pins.**
  - `--component-closure … gen-features-page --expect <12 ids>` prints `12 components, 7.75 h next-project`, matching
    `check-explain-waves.py`.
  - `--map` → `0 gaps`.
  - `--closure shipping-sets.json` → `0 gaps`.
  - The edge pin `(458, "5ec3febaab554b5f")` is verified by `check-shipping-sets.py --self-test`: 241/241.
  - `check-plan-code.py --anchors`: every anchor resolves exactly once (121 manifests, 9569 entries).
- **Suites** (all rc 0):

  | Script | Result |
  |---|---|
  | `backlog_vocab` | 7/7 |
  | `backlog_status` | 99/99 (91 − 3 moved + 11 new) |
  | `gen-backlog-page` | 285/285 |
  | `check-docs` | 22/22 |
  | `goal-tree` | 856/856 |
  | `check-reference-namespace` | rc 0 |
  | `check-shipping-sets` | 241/241 |
  | `check-explain-waves` | rc 0 |
  | `check-fixture-variation` | 87/87 |
  | `check-selftest-counts` | rc 0 |
  | `gen-status-ask-page` | rc 0 |

- **Behaviour 8:** neither shipped reader's text holds `backlog_status`; the page text now names
  `scripts/backlog_vocab.py`, which does own the closed set.

VERDICT: CONVERGED
