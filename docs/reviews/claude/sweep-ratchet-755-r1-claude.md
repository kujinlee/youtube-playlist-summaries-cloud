# Round 1 — sweep-ratchet-755 — Claude half

Subject: branch `sweep-ratchet-755` at 814881d4 (one commit on master fe274cf0; `git merge-base origin/master HEAD`
is fe274cf0, the same commit as `origin/master`).

## What I ran

| Check | Result |
|---|---|
| `python3 scripts/check-sweep-growth.py --self-test` | 28/28 cases pass (7.4 s) |
| `python3 scripts/check-sweep-growth.py` (vs origin/master) | rc 0: base 48,683.5 s, branch 48,956.5 s, growth 273.0 s, allowance 273 s from 1 row |
| `python3 scripts/check-plan-code.py --mutate . --only scripts/check-sweep-growth.py` | 19 mutations, 19 killed, 19 attributed to the case each names, 0 survivors |
| `python3 scripts/check-shipping-sets.py --self-test` | 176/176 cases pass (the pin moved to 365 / 4bdebcb00e80f426) |
| Probes: my own scratch worlds calling `run_check` directly (scratchpad `probe/probe.py`) | the results are in the findings below |

## Findings

| # | Sev | Where | Finding |
|---|---|---|---|
| M1 | MAJOR | `scripts/check-sweep-growth.py:241-245` | The same PR that adds mutations can lower their price, so most of the growth disappears from the figure |
| m1 | MINOR | `scripts/check-sweep-growth.py:13-21`, `:238` | Renaming an expensive target prices it at the defaults; the "retired" cost then covers real growth elsewhere |
| m2 | MINOR | `scripts/check-sweep-growth.py:238`; `ci.yml` step | The base is `origin/master`, not the merge base. A stale branch gets a wrong verdict |
| m3 | MINOR | `scripts/batch-ci.py:102` (`UNION_FILES`) | `scripts/sweep-growth.jsonl` is append-only but is not a union file, so two growth PRs in one batch conflict |
| m4 | MINOR | `scripts/mutations/check-sweep-growth.json`; self-test | No mutant for the boundary the brief names (`<=` → `<`), or for several refusal clauses; the row key-set and empty-subject checks have no case |
| n1 | NIT | `run_check` / `snapshot` | An unexpected exception exits 1 (REFUSED) where it should exit 2 (CANNOT RUN). Fail-closed, but the code is wrong |
| n2 | NIT | `docs/backlog.md` row 755 | "hand-priced at 13 s each": the 273 s is 19 × 13 plus 26 s fixed (control + re-control) |

### M1 — a same-PR re-price hides the growth it ships (MAJOR)

`growth = cost(HEAD manifests, HEAD table) − cost(BASE manifests, HEAD table)`. The design reason is sound: a re-price
by itself never moves the figure. But the branch controls both inputs. The price list is a tracked file the PR can edit,
and this very branch adds a hand-priced row to it (`sweep-costs.json`, `check-sweep-growth.py` at 13 s). So a PR that
adds mutations and lowers their target's price in the same commit has its growth measured at the new, lower price.
`_item_cost` floors a mutation at 1 ms (`max(1, row[2])`).

Probe 1 (measured): base has target `a` with 100 mutations at 20 s each. The branch grows `a` to 200 mutations and
sets its price to 0.001 s. Real added cost: about 2,000 s. Reported: `growth_ms = 100`, i.e. 0.1 s. One ledger row of
`"seconds": 1` covers it, and the row records 1 s for 2,000 s of real growth.

Probe 2 (measured): a NEW target `b` with 100 mutations, hand-priced at 0.001 s. At the defaults it would cost about
1,002 s; it is reported as 0.1 s. A new target is the most common way to grow the sweep, and its price is exactly what
the author writes by hand (as this branch did), so this is the realistic path, not only an adversarial one.

The real sweep is then cut using the low price until the next nightly `sweep-costs.py` refresh re-prices it. The
ratchet never runs again for that growth, because it is on the base from then on.

Why this is MAJOR: the row's stated purpose is that growth becomes "a recorded decision, never a by-product", and the
recorded seconds are the decision. When the recorded figure can be off by about 20,000×, the brake stops nothing.

Fix (one option): price BOTH sides at ONE merged table, using for each target `max(base row, head row)`, and for a
target neither prices, the defaults. Since one table still prices both sides, a re-price with unchanged manifests still
gives 0 (the existing case "a pure re-price with unchanged manifests passes" still holds). Lowering a price can no
longer hide growth. For a target that is new on the branch, floor its head price at the table's defaults, so a hand
price can only raise the estimate. Add two cases, probes 1 and 2 above, each failing on today's code.

### m1 — renaming an expensive target hands its cost back as allowance (MINOR)

Probe 4 (measured): the base has `a` with 100 mutations at 55 s each (5,500 s; the same price class as
`explainer-serve.py`). The branch renames the target and manifest to an unpriced `c`, and also adds 50 mutations to
`b`. Reported: `growth_ms = −3,998,000`, rc 0, no row. The renamed suite costs as much as before. It is now priced at
the defaults (about 1,000 s) because the cost table is keyed on the target path. That 4,500 s gap covers the 502 s of
real new growth on `b`. M1's fix does not close this, because the head table has no row for `c`. Either state it as a
bound in the docstring ("a rename re-prices a suite at the defaults until the next nightly"), or carry a renamed
target's price over (git's rename detection on `scripts/<stem>.py`). It needs a rename in the same PR, so it is
narrower than M1.

### m2 — the base is `origin/master`, not the merge base (MINOR)

`run_check` diffs HEAD against `base` as given. In CI the pull-request checkout is the merge ref, so HEAD contains
master and the subtraction is correct. Locally, as the `check-merge-ready.py` comment advertises (`--base
origin/master`), a branch forked before master moved compares its own tree with master's later tree:

- Probe 3 (measured): master gained a covered growth (a manifest plus a ledger row) after the fork, and the branch adds
  10 mutations of its own. Result: rc 1, "a row on the base was edited or removed — … append-only", naming master's
  row. The branch edited nothing. The refusal is real, but its reason is false.
- If master instead RETIRED cost after the fork, `growth = B − X` comes out smaller than the branch's own growth `B`,
  so a local run passes a branch that CI would refuse.

There is also a narrow race in CI. `origin/master` is fetched at checkout time, and the merge ref was built by GitHub
earlier. If master moves in between, the CI step sees the same skew. Fix: compare against `git merge-base <base> HEAD`.
This is a no-op on the merge ref and correct on a stale branch.

### m3 — the ledger is append-only but not a union file (MINOR)

`batch-ci.py`'s `UNION_FILES` lists `decision-log.jsonl` as `records`, but not `scripts/sweep-growth.jsonl`. Every PR
that adds mutations must now append a row, and two such PRs append at the same end of the file. In a batch the second
one conflicts, and a conflict outside `UNION_FILES` EJECTS that PR. Each PR passes on its own, so the failure shows up
only when two are batched. Fix: add the ledger as a `records` union file (the multiset rule in `allowance` already
accepts reordered lines).

### m4 — mutation and case gaps (MINOR)

The 19 mutations all die (measured), but the manifest does not hold the boundary the brief names. `within`'s `<=` → `<`
is not a manifest entry, and neither is `allow_s * 1000` → `allow_s`. Both would be killed today by "within: equal to
the allowance passes…" (by inspection: `within(3000, 3)` becomes False). The gap is in the record, not in the testing.

Also absent from the manifest: the HEAD-snapshot `if why: return cannot(why)` (`:236`), `if costs is None` (`:242`), the
`_plan_code` failure arm (`:230`), and `main`'s stderr routing for rc 2.

These two checks have no case at all:
- The key-set check (`sorted(row) != sorted(ROW_KEYS)`): delete it and a row with an EXTRA key is accepted with no
  case going red. A row with a missing key raises an uncaught `KeyError` (exit 1 with a traceback).
- The empty-`subject` check.

### n1 — unexpected exceptions exit 1, not 2 (NIT)

`subprocess.run(..., text=True)` decodes blobs with the locale codec, so a non-UTF-8 manifest blob raises
`UnicodeDecodeError` inside `snapshot`. That exception, and any other unexpected one in `run_check` after `_plan_code`,
is uncaught, and Python exits 1. That reads as "REFUSED", not as CANNOT RUN. It is not fail-open (it is loud and
non-zero), but the docstring promises exit 2 for "a revision's tree cannot be read". Wrap `run_check`'s body, or pass
`encoding="utf-8", errors="strict"` and catch the error.

The Pyright possibly-None warnings (`base_ledger`/`head_ledger` passed to `parse_ledger`) are NOT real.
`snapshot` returns `(None, why)` only with `why` set, and both call sites return before that. Line ~439 is the
self-test's `row(True)`, which is intentional.

### n2 — backlog wording (NIT)

"273 s, hand-priced at 13 s each" is right in total: 19 × 13 + 13 + 13 = 273. But read literally, 273 / 13 = 21 runs,
not 19. Say "13 s per run: control, re-control and 19 mutations".

## Checked and clean

- **Fail-open:** I found no path to exit 0 without measuring. Every failure branches to `cannot()` (rc 2): a missing
  base, an unreadable tree, a non-regular file, no cost table, a manifest that does not load on either side, and a base
  ledger that does not parse. An empty manifest set is refused by `load_manifests`. The CI checkout has
  `fetch-depth: 0` (`ci.yml:83`), and the step passes `origin/$GITHUB_BASE_REF`.
- **Ledger:** base rows are checked unchanged as a multiset, and rows already on the base allow nothing. A malformed
  head row refuses (rc 1) with the reason printed.
- **CI wiring:** the ratchet step runs on `pull_request` only, and the `--self-test` step runs unconditionally, like
  its siblings. `check-merge-ready`'s PR-only count goes 4 → 5 and is matched by its real-workflow case.
- **Collateral:** the shipping-sets pin (363 → 365) passes its own self-test, and the manifest count goes 108 → 109.
  The `check-fixture-variation` entry is a pin of examined keys, not an exemption. `EXPECTED_MUTATIONS` 19 matches the
  manifest.
- **The hand price:** 13 s is above the defaults (11.656 s per mutation) and above my local self-test time (7.4 s).
  The ledger row's 273 s equals the measured growth exactly.
- **Loosening:** I found nothing that master refused and this branch accepts. Every edit adds a refusal or pins the new
  file.

VERDICT: NOT CONVERGED
