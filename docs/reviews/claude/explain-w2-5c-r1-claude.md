Reviewed head: c88873b7b04a753d0400e696622105560f7e952e

# explain-w2-5c, round 1, Claude half (adversarial)

Subject: wave-2 plan Task 5c. Diff `23ab8a8ae..c88873b7b` (3 commits, 9 files).

## What was run (at c88873b7b, in the worktree, read-only)

| Check | Result |
|---|---|
| `check-page-links.py --self-test` | 109/109, rc 0 |
| `gen-backlog-page.py --self-test` | 286/286, rc 0 (3.7 renamed; the name case passes) |
| `check-shipping-sets.py --self-test` | 241/241, rc 0 (the 458 / `3805a6200e5e3e16` pin holds) |
| `check-explain-waves.py --self-test` | 185/185, rc 0 |
| `--component-closure gen-features-page` | `11 components, 7.5 h next-project` — equals the new `closure_rule`; set equals the new `--expect` |
| `--component-closure regen-pages` | `25 components, 16.25 h next-project` — equals the new rule |
| `--closure … --subset explain-wave-2` | `1 gaps`: `scripts/check-features.py` only (behaviour 5 as the plan predicts) |
| `--closure shipping-sets.json` / `--map` / `--subset explain-wave-1` (the CI steps) | `0 gaps` each |
| `check-sweep-growth.py --base 23ab8a8ae` | growth 36.5 s, allowance 47 s, OK; against `origin/master` 162.6 s vs 163 s, OK |
| manifest lengths vs `expected_mutations.py` | `gen-backlog-page.json` 109 = 109; `check-page-links.json` 54 = 54 |
| mutation anchors | each new anchor occurs exactly once in its target |
| `grep check-page-links scripts/gen-backlog-page.py` | no match (behaviour 1 holds) |

A probe (`scratchpad/r5c/probe.py`) rebuilt the new checker case from `/private/tmp` with variations:
as written `(1, [], [], [])`; with `attach_explainers(_rows, {})` `(0, [], [], [])` (the T5c
check-page-links mutation dies on the count, as its `expect` names); with the `link_html` pass
skipped `(1, ['backlog #471'], [], [])` (the case fails on an unlinked key — behaviour 3);
`gb.page_markup is cpl.page_markup` is True (one module, so the save/restore of REPO/ROWS covers
the generator's reads). No cwd dependence.

## Questions from the brief

1. **Is any assertion of old 3.7 lost?** No. Old: `(len(before)==1 and byte-equal, unlinked, nested, dup) == (True, [], [], [])`.
   The generator keeps `len(before)==1 and byte-equal`; the checker case asserts the three rules over
   `link_html(build(...))` with its own `explained == 1` guard, so the old conjunction's "exactly one
   explained element" precondition is carried by both halves. The new fixture is stronger than the
   old one (rows carry `backlog #5` and `PR #12`; the old rows carried no key).
2. **Do the cases fail for the reason named?** Yes for both new mutations (above). The name case dies
   on the textual load the generator mutation inserts, and 3.7 is untouched by it.
3. **Ambient state?** Fixture rows are written in the case; REPO/ROWS saved and restored in
   `finally`; the generator is loaded by `SCRIPTS /` path (`__file__`-anchored). The page chrome the
   generator emits is real text the rules read — intended (it is the real page).
4. **Closure numbers, pin, hash?** Re-measured; all match (table). The pin's hash is validated by the
   suite passing.
5. **`check-page-links` left in the generator?** None.

## Findings

**LOW-1 — the fixture's planted keys never test the link pass.** `scripts/check-page-links.py:884-888`
says row 3's body names `backlog #5` and `PR #12` "so rule 1 has keys to read". But `build` already
links them through the generator's own renderer: with `link_html` skipped, `unlinked_keys` reports
only `backlog #471`, a key in the generator's page chrome, not either planted key. So the case's
power to catch a missing/broken link pass rests on chrome text the fixture does not control; if that
chrome mention is reworded away, the case would pass a page whose link pass did nothing. Scenario:
remove the `link_html` call and drop `backlog #471` from the chrome — the case stays green. Fix
(optional): plant a key where the renderer does not link it but `link_html` does, or reword the
comment so it does not claim the planted keys exercise rule 1.

**LOW-2 — `comprehensibility` still ships `check-page-links`, whose only reason was the edge this
task removes.** `scripts/check-shipping-sets.py:3612-3614` records that `check-page-links` "therefore
now ships in comprehensibility" because of `gen-backlog-page.py -> check-page-links.py`. After 5c,
no comprehensibility component's closure reaches `check-page-links` except its own (measured: one
`--component-closure` per component), and no skill, command or hook names it.
`docs/marketplace/shipping-sets.json:200,287` still declare it. Nothing fails (the closure checks
only find under-declaration), and Task 5c's Files do not list the data, so this is a decision, not a
defect: keep it (now a standalone checker in the package) or drop it in a follow-up. Name it in the
PR so it is not silently kept.

**LOW-3 (pre-existing, not in the diff) — case 3.7's byte-equal half can hardly fail with its fixture.**
Plan behaviour 2 says the case "fails when the link pass rewrites inside it". The `_ONE` fixture's
explained element holds no key since a5bbaf98c (noted in the 2026-12-12 plan, row 3.7), so
`link_html` has nothing to rewrite there; the generator manifest has no entry naming 3.7 (the
amendment's own search). Not introduced by 5c; worth a filed row if behaviour 2 is to be claimed as
witnessed.

No BLOCKER, HIGH or MEDIUM.

VERDICT: CONVERGED
