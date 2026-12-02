Reviewed head: 9c907dd30a443c6c2e409b67028a0017dc549510
REVIEW GAP: codex — alternation (round 5 is one half, docs/review-method.md → *Round topology*)

# PR #678 r5 — Claude half (backlog #614 first half, the CI-red fix: literal twin instead of an import)

Delta: 236c505e (codex-review's `HALF_NAME_RE` becomes a literal twin of check-stalled-work's `HALF_RE`; the binding
cases move into check-stalled-work's `--self-test`; the shipping-sets edge pin moves 372 → 373) and 9c907dd3 (one
sweep-growth row). Round 5 is past the round cap (`docs/review-method.md` §0 Q4c): findings below are FILED unless a
BLOCKER. **There is no BLOCKER.** Experiments ran in `git archive` copies under fresh mktemp dirs.

## Findings

### L1 (Low, wording): "codex-review.py ships in the marketplace package 'recall'" is not what the map says

- The claim appears at `scripts/codex-review.py:123-124`, in backlog row 614, in the new `sweep-growth.jsonl` row
  and in the 236c505e message. But `docs/marketplace/components.json` (the `scripts/codex-review.py` entry) lists
  codex-review.py as an EXCLUSION ("governance: … never reached from a package entry-point"), and it is not in any
  package's file list in `docs/marketplace/shipping-sets.json`. It is not shipped.
- What is true, measured with `check-shipping-sets.reach()` over each package's component files: recall's closure
  REACHES `scripts/codex-review.py`, through shipped files that reference it (`docs/memory/running-codex.md`,
  `scripts/check-ratchet-contract.py`, `scripts/fixture_git.py`, and others). On the pre-fix tree (77045df4) the walk
  then carried on through the import into `scripts/check-stalled-work.py` and `.claude/hooks/stalled-work.sh`, and
  `--map` printed `hidden: .claude/hooks/stalled-work.sh — package 'recall' executes it, and only the glob exclusion
  '.claude/hooks/*' covers it`, `1 gaps`, rc 1. On HEAD, recall reaches neither file.
- So the fix is right, but the reason it gives is wrong. Someone who reads "ships in recall" will think the
  governance wrapper is in the plugin. The accurate wording is "recall's closure reaches it, as an excluded file, so
  its imports are walked too". A related point, outside this delta: the exclusion reason on codex-review.py ("never
  reached from a package entry-point") is contradicted by the same `reach()` measurement.
- Fix: reword the comment and the backlog row. File it; it is not a behaviour defect.

### L2 (Low, coverage locality): codex-review's own suite cannot see a drifted twin

- Measured in an archive copy: I widened codex-review's literal to `(claude|codex|gemini)`. `codex-review.py
  --self-test` still passed 237/237, and `check-stalled-work.py --self-test` went red on the twin case. The binding
  lives only in check-stalled-work's suite, so the `docs/plugins.md` instruction "run `codex-review.py --self-test`
  after touching the wrapper" does not catch a twin edit made in the wrapper. Its own independent-list case catches
  only a NARROWING that drops one of its three names.
- CI does catch it. `check-selftest-counts.py --jobs 4` (`.github/workflows/ci.yml`, "Declared self-test counts
  match the suites") re-runs every suite in `POPULATION`, and `check-stalled-work.py` is in it
  (`scripts/check-selftest-counts.py:179`). So this is not a hole in the merge gate. It is a slower local loop, and
  the mutation harness cannot witness a widening of codex-review's literal, because it runs only the mutated file's
  own suite.
- Fix (optional): add one line to codex-review's twin comment and to the plugins.md bullet saying that editing
  `HALF_NAME_RE` means running `check-stalled-work.py --self-test`. File it.

## Refutation attempts that held

1. **Does any path still pull check-stalled-work (or its hook) into a shipped package?** No.
   `check-shipping-sets.py --map docs/marketplace/components.json` → `0 gaps`, rc 0.
   `--closure docs/marketplace/shipping-sets.json` → `0 gaps`, rc 0. `reach()` per package on HEAD: recall reaches
   `check-review-rounds.py`, `codex-frontier-model.py`, `codex-review.py` and no `stalled` path. On 77045df4 it
   also reached `scripts/check-stalled-work.py` and `.claude/hooks/stalled-work.sh`. Note that `--closure ... --subset
   recall` is rc 2 ("'recall' is no subset of components.json"), because `--subset` names a map subset, not a
   package. I used `reach()` directly instead.
2. **Does the twin-equality case fail when either copy drifts?** Yes, both ways. With codex-review's literal widened
   (`|gemini`), check-stalled-work printed `[FAIL] #614 twin …` (253 passed, 1 FAILED), rc 1. With check-stalled-work's
   `HALF_RE` widened and codex-review restored, the same case failed with the operands reversed. It compares
   `(pattern, flags)`, so a flags-only drift (for example adding `re.I`) is caught too.
3. **Is the moved identity case over an INDEPENDENT literal list?** Yes. `names614` is a tuple literal, the same
   nine names as before (three half-shaped `.md`, six not). The expected value pairs codex-review's refusal against
   `unfolded(n, {})`, and its second component pins `unfolded` against `[True] * 3 + [False] * 6`. That pin is
   written out, not derived from either side's set, so moving both copies together still goes red. codex-review's
   remaining case pins its own refusals against `i < 3` over its own copy of the same literal list.
4. **Do the mutation entries bind the cases they name?** Yes. I applied both entries in archive copies. In each,
   the anchor occurs exactly once. check-stalled-work `[0-9]` for `\d` → exactly 1 FAIL, the named twin case.
   codex-review narrowed to `codex` only → exactly 1 FAIL, the named "independent list" case. Every anchor in the
   codex-review (95), record-review-verdict (25), check-stalled-work (152) and check-shipping-sets (229) manifests
   occurs exactly once in HEAD. No manifest still names `_stalled`. `expected_mutations.py` pins 152, which equals the
   manifest length.
5. **Any doc still saying the shape is imported from check-stalled-work?** No. `git grep` for
   `HALF_RE|HALF_NAME_RE|import.*stalled` outside `docs/reviews/` hits only the new twin comment, the shipping-sets
   pin comment, the manifests, and `record-review-verdict.py:225` ("The rule is codex-review's, imported"). That
   last line is true: r-r-v imports codex-review, not check-stalled-work. The `docs/plugins.md` rc line and its
   bullet name no mechanism.
6. **Sandbox copies.** Both codex-review self-test sandboxes stopped copying `check-stalled-work.py`. With no import
   left, nothing in them needs it, and the 237 cases pass. check-stalled-work loads codex-review by path with
   `dont_write_bytecode` saved and restored. codex-review's module-level imports (`codex-frontier-model`,
   `check-review-rounds`) resolve because check-stalled-work runs from the real `scripts/`.
7. **The pin.** The shipping-sets comment says one edge was gained (`check-stalled-work.py -> codex-review.py`) and
   none lost. That matches the reach result: the new edge starts at an excluded file that no package reaches, so no
   package grows.

## rc table

| Command | rc | Result |
|---|---|---|
| `python3 scripts/codex-review.py --self-test` | 0 | 237/237 |
| `python3 scripts/check-stalled-work.py --self-test` | 0 | 254/254 |
| `python3 scripts/record-review-verdict.py --self-test` | 0 | 101/101 |
| `python3 scripts/check-shipping-sets.py --map docs/marketplace/components.json` | 0 | 0 gaps |
| `python3 scripts/check-shipping-sets.py --closure docs/marketplace/shipping-sets.json` | 0 | 0 gaps |
| same `--map`, 77045df4 archive (control) | 1 | `hidden: .claude/hooks/stalled-work.sh … 'recall'`, 1 gaps |
| twin drift, either side, archive copy | 1 | the twin case red, 253/254 |
| the 2 delta mutations, by hand | 1 each | each killed by its named case only |

## NOT RUN

- `check-shipping-sets.py --self-test` on HEAD. CI ran it red before this fix. The control I ran on a 77045df4
  archive without `node_modules` was invalid (markdown-it absent, CANNOT RUN noise), so I used `--map`, `--closure`
  and `reach()` instead.
- `check-plan-code.py --mutate` (the harness): I applied the two entries by hand.
- `check-sweep-growth.py`, integration and e2e suites.

VERDICT: CONVERGED
