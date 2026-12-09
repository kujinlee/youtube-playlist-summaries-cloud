Reviewed head: 74d569d77d541e301cf09af8491816d46415c125

# land-1208 — review round 6, Claude half

Scope: the code committed after round 5. That is the four `--no-ff` merges (beed286e, 1ecdedc8, 5fa626be, 285764dd), the two
doc/ledger commits 1015890c and 5b02610b, and 74d569d7. Round cap: findings are filed unless they are a BLOCKER.

## Findings

None. No BLOCKER, HIGH, MEDIUM or LOW was found in the code under review. The evidence for each part follows.

## 1. The four merges — conflict resolution against both parents

Each merge was compared with `git diff <sha>^1 <sha>` and `git diff <sha>^2 <sha>`.

- **beed286e (fix-870-union-log).**
  - `docs/decision-log.jsonl` is the multiset union: 452 + 1 = 453 lines, with nothing dropped or doubled.
  - The `expected_mutations.py` pin for check-review-recorded.py is 109 → 121. That is branch-side only, so master had no
    competing entry.
- **1ecdedc8 (fix-869-selftest-counts).**
  - The decision log is a union.
  - In `scripts/mutations/check-selftest-counts.json`, the r2 entry's anchor was re-bound from the r1 anchor it
    duplicated to `p / "package.json").is_file()]` → `.exists()]`. The mutation is still the one its name gives, and
    `load_manifests` would have refused the duplicate.
  - The pin is 49, which matches the manifest (35 on master).
- **5fa626be (fix-868-shipping-sets).**
  - The shipping-sets edge pin moves 395 → 396 / `3f4d0f8f85c945aa`. The one gained edge is ci-capacity.py →
    check-run-hook.py, which is this branch's row-19 change.
  - Master's `pin_verdict` form is kept.
  - The pin is 230 → 254.
- **285764dd (fix-849-stalled-dirty).** This is the large union in `scripts/check-stalled-work.py`, and both sides are
  present.
  - **Master's PR #723 (#811 S1b Task 12)** is all there: `cancelled_facts`, `cancelled_item`, `RECENT_SHARE`,
    `CANCELLED_UNREAD`, `recent_future` in `_collect`, and **the `recent-unread:` prefix in `note_lines`'s
    `startswith` tuple**, which is now `("agenda-unread:", "capacity-unread:", "recent-unread:", "builder-unread:")`.
  - **#849** is all there: `stranded_facts`, `builder_item`, `BUILDER_SHARE`, `FUTURE_SLACK_S`, `STRANDED_PRUNE`,
    `NOTE_NAMES`, `SCRATCH_UNREAD` and `MAINLINE_UNREAD`.
  - The shared parts were checked one by one:
    - `HOOK_FIRST = ("OVER-CAPACITY", "STRANDED")`;
    - `HOOK_UNREAD` names all four checks;
    - `collect` wraps `_collect` and carries `builders`.
  - The declared count is 323 at the merge and 327 at HEAD. The manifest pin is 210, which is master's 183 plus #849's
    net 27 (`197 + 13`), and that matches the manifest.
  - The shipping pin is 398 / `488edc497754139b`.
  - The four re-anchored mutation entries make the same edits as before, with longer anchors that are now unique.
  - The one entry that crashed with a KeyError at the merge, the #849 `HOOK_UNREAD` entry, was named in the merge
    message. 74d569d7 rewrote it as the #881 entry, anchored at
    `NOTE_NAMES = {**{k: v for k, v in HOOK_UNREAD.items() if k != BUILDER_UNREAD}, SCRATCH_UNREAD`, and its expect is
    the new #881 summary-names case.

## 2. 1015890c and 5b02610b — are the numbers the gate's own?

- **1015890c (sweep-growth rows).**
  - I ran `python3 scripts/check-sweep-growth.py --base origin/master` (rc 0). It reports growth of 2,170.9 s against an
    allowance of 2173 s from 6 rows, and prints "OK — covered by the allowance".
  - The per-script counts quoted in the rows match `expected_mutations.py` on master and at HEAD:

    | Script | Master | HEAD |
    |---|---|---|
    | check-review-recorded | 109 | 121 |
    | check-selftest-counts | 35 | 49 |
    | check-shipping-sets | 230 | 254 |
    | check-stalled-work | 183 | 210 |
    | ci-capacity | 380 | 389 |
    | check-run-hook | 51 | 59 |

- **5b02610b (backlog #879–#883, goal threads).** These are doc rows that cite their coordinator round documents. The
  rows contain no counts that a gate computes, so there is no gate number to compare. The two goal-thread lines name
  backlog #862 / PR #718 and #811 / PR #723, both of which are merged on master.

## 3. 74d569d7

### Hand mutants against the new cases

Each mutant was applied to a fresh clone outside the repo, made the function ignore the parameter its case names, and
ran the full self-test. The harness is `scratchpad/r6/mut.py`, which refuses an anchor that does not match exactly once.

| Mutant | Function — parameter ignored | Edit | Result |
|---|---|---|---|
| RH1 | check-run-hook `cannot_run_names` — position of the mark | the mark found in ANY element, not `got[0]` | **RED**, the named case: got `['late','lost']` want `['lost']` |
| RH2 | check-run-hook `timer_fake_fault` — `perl` | `find_perl()` replaces the given perl | **RED**, the named case: got False want True |
| RH3 | check-run-hook `observe_calls` — `tries` | `OBSERVE_TRIES` replaces `tries` | **RED**, the named case (3 tries, not 2) |
| RH4 | check-run-hook `ci_route_calls` — `launcher` | the repo's launcher, not the one given | **RED**, the named case: got `(2, 10, 0)` want `(2, 12, 2)` |
| SW1 | check-stalled-work `stranded_facts` — `quiet_s` | a fixed 1800 | **RED**, the named case |
| SW5 | check-stalled-work `stranded_facts` — `base` | `"/m"` replaces `base` | **RED**, the named case, plus R3-CX-L1 |
| SW4 | check-stalled-work `stranded_facts` — `clock` | `time.monotonic()` | **RED**, the named case |
| SW2 | check-stalled-work `own_newest_ns` — `clock` | `time.monotonic()` | **RED**, the named case |
| SW3 | check-stalled-work `cannot_run_report` — `scratch` | `None` passed to `items_from` | **RED**, the named case: got `['s1']` want `['wt/s1']` |
| SC1 | check-selftest-counts `node_half` — `packages` | `NODE_PACKAGES` | **RED**, the named case |
| SC2 | check-selftest-counts `node_marked` — the single-quoted corpus | the regex restricted to `"node"` | **RED**, the named case: got `[]` want `['e']` |
| SS1 | check-shipping-sets `renderer_note` — `root` | `REPO` replaces `root` | **RED**, the named case and `print_renderer_note` |

That is 12 mutants across all four scripts, and all are red on the case that names the parameter. The first attempt
at SW1 used a name that does not exist (`QUIET_MIN`) and went red by NameError. I discarded it and re-ran it with a
literal, which is the result shown above.

### The other 74d569d7 changes

- **The `run`→`go` rename** in check-run-hook.py is local to the `captured(...)` helper. No other name shadows it, and
  the suite is 265/265.
- **The NODE_BINARY_ONLY entry for check-stalled-work.py** is not a loosening.
  - A NODE_BINARY_ONLY suite is always run.
  - Only `NODE_SUITES` members are the ones `node_half` turns into NOT RUN (exit 2) when packages are missing.
  - So the classification makes the suite run in MORE environments, never fewer.
  - The script names node only as `node_modules` in `STRANDED_PRUNE`, plus GraphQL `nodes`.
  - I checked the claim that it needs no packages on a fresh clone with no `node_modules`:
    `check-stalled-work.py --self-test` gave 327/327.

### The flagged lines

- **The selftest-counts ids** (lines 58, 748, 752, 799, 997, 1100) belong to the `report`/`audit` change.
  - `audit` now returns `(problems, cannot, agreed)`, and `node_half`'s NOT RUN suites go into `cannot`, which is exit 2.
  - `report` adds one stderr line only when there is CANNOT RUN and nothing red. Its return codes are unchanged.
  - The self-test call sites were updated to the 3-tuple.
- **33dc264f2c90** is docstring prose.
- **The run-hook.sh and ci-capacity row-19 ids** were answered in rounds 4–5. Re-read at HEAD:
  - `git_clean` is still alarmed at 5 s, and its fault is still CANNOT RUN.
  - The second alarm expression is R1-CX-H1's.
  - Exported-project routing is backlog #829's stated purpose.
  - The row-19 reader treats an unreadable launcher as `""`, so `alarm19` is empty, `launcher_t` is None and the row
    is a failure, not a pass.

## Self-tests run at 74d569d7

- `python3 scripts/check-run-hook.py --self-test` — 265/265 self-test cases passed, rc=0
- `python3 scripts/check-stalled-work.py --self-test` — 327/327 self-test cases passed, rc=0
- `python3 scripts/check-selftest-counts.py --self-test` — 78/78, rc=0
- `python3 scripts/check-shipping-sets.py --self-test` — 241/241 self-test cases passed, rc=0
- `python3 scripts/check-fixture-variation.py` — "fixture variation OK — 3094 parameter(s) examined across 119
  file(s); 98 known-unvaried ratcheted, 105 exempt with a written reason", rc=0
- `python3 scripts/check-review-recorded.py --self-test` — 320/320, rc=0

## Loosening answers
LOOSENING-CHECK aaf31c45917d: not a loosening
LOOSENING-CHECK 310f0d015957: not a loosening
LOOSENING-CHECK 086521c531df: not a loosening
LOOSENING-CHECK c07b04ed90c7: not a loosening
LOOSENING-CHECK 41f5df146e3d: not a loosening
LOOSENING-CHECK 0f42de057223: not a loosening
LOOSENING-CHECK 37c10fd441c2: not a loosening
LOOSENING-CHECK 91efcf007363: not a loosening
LOOSENING-CHECK b64b7c1c6f0a: not a loosening
LOOSENING-CHECK 1b0ee63dc27e: not a loosening
LOOSENING-CHECK c699425e03de: not a loosening
LOOSENING-CHECK 0fb250c27424: not a loosening
LOOSENING-CHECK 33dc264f2c90: not a loosening
LOOSENING-CHECK dc1aae130f8d: not a loosening
LOOSENING-CHECK 817c64551d3b: not a loosening
LOOSENING-CHECK 8215ba5b60e7: not a loosening
LOOSENING-CHECK b1d917b48070: not a loosening
LOOSENING-CHECK a5a8bd115fd1: not a loosening
LOOSENING-CHECK 8121e685925e: not a loosening

VERDICT: CONVERGED
