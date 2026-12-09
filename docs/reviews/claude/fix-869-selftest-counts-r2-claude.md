Reviewed head: 1d16eb818d92ed7e0a62f8603427e206c69e1956

# Round 2: `fix-869-selftest-counts`, Claude half (adversarial)

Subject: `scripts/check-selftest-counts.py`, `scripts/mutations/check-selftest-counts.json` and the pin line, as folded in
`1d16eb81`. Round 1's binding decisions are in `docs/reviews/coordinator/fix-869-selftest-counts-r1-coordinator.md`.

## What I ran

| Check | Result |
|---|---|
| `python3 scripts/check-selftest-counts.py --self-test` (worktree, HEAD 1d16eb81) | **74/74**, rc 0, 5.6 s |
| The same in a scratch copy of `scripts/`, before any edit | 74/74 |
| Clean clone (`git archive HEAD`, no `node_modules`), `--only` the 16 NODE_BINARY_ONLY suites plus 2 NODE_SUITES, `--jobs 8` | rc 2. **"16 suite(s) ran and agree"**. The 2 node suites are NOT RUN by name: "missing typescript, markdown-it, jsdom under …/node_modules". stdout is empty, and everything is on stderr. 2m20s |
| The same clean clone, `check-paid-caller-arrival.py --self-test` run directly | rc 1, "12 of 32 self-test cases passed". A real node suite without its packages reads RED, never green |

The fold's evidence for the 16 holds: each one agrees on a clean clone with no `node_modules`.

## The deviation: 16 exceptions out of 21 marker hits

The coordinator asked three questions. Each answer below was measured in a scratch copy, outside the worktree.

**1. Does a new node-dependent suite still go red?** Yes. I added `scripts/new-node.py`, which runs
`subprocess.run(["node", "scripts/uses-jsdom.mjs"])`, and pinned it in POPULATION. It is in neither list. Result:
**73/74, rc 1.** The drift case kills it. A suite that builds the argv from a variable
(`shutil.which("no" + "de")`) passes **74/74**. That gap is the stated bound ("builds the argv from a variable"), so the
bound holds.

**2. Does a real node suite that wrongly sits in NODE_BINARY_ONLY escape?** **Yes, every case.** I removed it from
the `NODE_SUITES` block and added it to `NODE_BINARY_ONLY` with `_BINARY`:

| Moved suite | Self-test |
|---|---|
| `transcript_browser.py` | **74/74, rc 0** |
| `check-paid-caller-arrival.py` | **74/74, rc 0** |
| `check-shipping-sets.py` | **74/74, rc 0** |

(Adding it to NODE_BINARY_ONLY *without* removing it from NODE_SUITES is caught by the intersection check, at 73/74.)

**3. Would a narrower marker separate the 5 from the 16 with no list?** **No.** Measured over the 102 pinned sources:

| Candidate marker | Real NODE_SUITES hit | Missed | False hits |
|---|---|---|---|
| `node_modules/[A-Za-z@]` | build-shipped-corpus, check-plan-code | 3 | explainer-serve, strace_reads |
| `'node_modules' / '<pkg>'` | none | 5 | check-selftest-counts |
| `\b(jsdom\|markdown-it\|typescript)\b` | 4 | check-shipping-sets | 5 (begin-plan, check-memory-shape, check-selftest-counts, page_chrome, strace_reads) |
| `require(`/`import` of a package in the `.py` source | none | 5 | none |

The suite's own text cannot express what separates them. `check-paid-caller-arrival.py:189`'s only marker is
`["node", str(SPANS_TOOL), …]`. That has the same shape as `page_chrome.py:2163`'s `["node", "--check", path]`. The
dependency lives in `scripts/ts-comment-spans.mjs:34` (`import ts from 'typescript'`), one hop away.
`transcript_browser.py:711`'s only marker is `shutil.which("node")`, the same as `gen-features-page.py:583`. Its jsdom
use lives in a JS string it writes out. `check-shipping-sets.py` reaches the packages only through another module, which
is the stated bound. Its marker hits are a `node_modules` description and a symlink that lends the directory to a
fixture.

**Judgement.** Not widening the marker was right, and pinning by name was the only honest option. But the fold's
framing overclaims. The drift case enforces an exhaustive **partition** of the marker-matching suites into two
hand-kept lists. It does **not** check the **classification** between them. "Hold NODE_SUITES to the source" (commit
subject) is true of the union of the two lists, not of NODE_SUITES. The split between the 5 and the 16 is exactly the
hand-kept judgement that round 1's CX-M1 objected to. It now sits in a dict with reasons, and the only check on a reason
is the prose "a new name here needs the same evidence". The consequence of a misclassification is LOUD, not silent: on
a checkout without `node_modules`, the misfiled suite runs and reads red. That is the original #869 false accusation,
never a false pass. That is why the finding below is MEDIUM, not HIGH.

## Findings

### R2-CL-M1: MEDIUM. The STATED BOUND omits the hole it most needs to state: a misclassification into NODE_BINARY_ONLY
`scripts/check-selftest-counts.py:627-635` (and the FAILS IF item at `:63`, and the drift case at `:1275`).

The bound lists what the drift case cannot see: node reached through another module, or a package outside
NODE_PACKAGES. It does not say that the case cannot tell a NODE_SUITES member from a NODE_BINARY_ONLY member, and that
moving one of the five into the exception dict passes every case. Fixture: the three moves above, each 74/74 rc 0. A
reader of the bound comes away believing NODE_SUITES itself is now derived from source. Fix: state it in the bound. A
NODE_BINARY_ONLY entry is a measured claim the self-test does not re-check. A wrong entry reads RED, never green, on a
checkout without `node_modules`. The 16 were measured on a clean clone on 2026-12-08 (this round reproduced it: 16
agree). Reword the commit subject's claim in the PR body to match. No code change is required. An automated re-check
(run each NODE_BINARY_ONLY suite with no `node_modules`) is a real option, but it costs about 2 min of suite time, so
FILE it rather than fold it.

### R2-CL-L1: LOW. The "stale exception" half of the drift case has no fixture
`scripts/check-selftest-counts.py:1276`, the `sorted(set(NODE_BINARY_ONLY) - marked)` component.

Hand mutation: I replaced that component with `[]`. Result: **74/74, survives.** The component is checked only against
the live tree, where it happens to be empty. A NODE_BINARY_ONLY name whose suite stopped naming node, or was renamed,
would therefore no longer be caught once this half regresses. Fix: drive `node_marked` over a two-entry fixture
sources dict, as the marker case at `:1279` already does, and assert that the stale name is reported. Then pin the
mutation.

### R2-CL-L2: LOW. The probe's `is_file()` is not distinguished from `exists()`
`scripts/check-selftest-counts.py:684`.

Hand mutation: `.is_file()` → `.exists()`. Result: **74/74, survives.** Measured directly with `node_half`:
`jsdom/package.json` as a DIRECTORY counts as missing (correct), and a DANGLING symlink counts as missing (correct). A
symlinked package dir (pnpm-style) counts as present (correct). A `node_modules` that is a FILE counts as missing all
three (correct). All of this is right today, and none of it is pinned. A 0-byte `package.json` counts as present. That
is defensible, since the probe is presence and not integrity, but the bound should say so: "an installed `package.json`
over an incomplete package (an `npm ci` killed mid-extract) still runs and reads RED". The same holds for jsdom's own
dependencies (`check-plan-code.py:500-503` stages about 20 of them), which are not probed. Fix: one fixture with
`package.json` as a directory, plus a sentence in the bound.

### R2-CL-L3: LOW. The drift case couples this self-test to every other suite's prose
`scripts/check-selftest-counts.py:1272` reads all 102 pinned sources from the live tree.

A PR that adds a comment mentioning `node_modules`, or a `"node"` dict key, to any pinned script turns
**this** suite's self-test red. That PR never touched this file, so the `--changed` local gate, scoped to the changed
suite, will not show it. CI will. This is the intended classification tax, and it is loud. Record it in the bound so
the author of that unrelated PR knows why `check-selftest-counts --self-test` went red. No code change.

## Also tried, no finding

- **The agreement line under `--only`, with one timed-out suite and one node suite NOT RUN.** By `audit` (`agreed =
  sum(o is None …)`): the NOT RUN suite never enters `outcomes`, and the timed-out one is `("cannot", …)`, so the count
  is 0. The output is "no suite ran to a verdict". Correct. The new case at `:1201` covers the timed-out arm, and the
  `report` case at `:1363` covers 0 and 2.
- **The stream split.** On success, the summary line is still on stdout, unchanged. On CANNOT RUN with no red, stdout
  is now EMPTY, and the agreement line and the NOT RUN list are both on stderr (seen on the clean clone). The only
  consumer is `.github/workflows/ci.yml:826`/`:829`, which shows both streams and gates on the exit code (2). Nothing
  reads stdout alone. No regression.
- **Hand mutations that died:** `agreed = len(outcomes)` → **73/74 (killed)**. Probing only `packages[:1]` →
  **72/74 (killed)**.

## Hand mutations (scratch copy, outside the worktree)

| Mutation | Result |
|---|---|
| `agreed = sum(o is None …)` → `len(outcomes)` | killed, 73/74 |
| `missing = [p for p in packages …]` → `packages[:1]` | killed, 72/74 |
| drift case: drop the `NODE_BINARY_ONLY - marked` component | **survived**, 74/74 (R2-CL-L1) |
| probe `.is_file()` → `.exists()` | **survived**, 74/74 (R2-CL-L2) |
| move a NODE_SUITES name into NODE_BINARY_ONLY (×3 suites) | **survived**, 74/74 (R2-CL-M1, by design, but unstated) |
| new pinned suite with a literal `["node", …]`, unclassified | killed, 73/74 |
| new pinned suite with node built from a variable | survived, 74/74 (inside the stated bound) |

VERDICT: NOT CONVERGED
