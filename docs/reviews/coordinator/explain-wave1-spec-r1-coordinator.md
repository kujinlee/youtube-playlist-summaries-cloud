# Round 1 — `explain-wave1-spec` — coordinator — NOT CONVERGED (both halves); folded, 6 owner forks

Subject: `docs/superpowers/specs/2026-11-29-explain-plugin-wave-1-design.md` (DRAFT) at `4a45cadf`. Both halves ran
on that head: Codex (`docs/reviews/codex/explain-wave1-spec-r1-codex.md`, 11 findings) and Claude
(`docs/reviews/claude/explain-wave1-spec-r1-claude.md`, 11 findings). Both NOT CONVERGED.

```yaml
round: 1
fixes_nontrivial: true
subject: explain-wave1-spec
halves:
  codex: ran
  claude: ran
findings:
  - {id: F1, severity: Blocking, aim: deliverable, fix_induced: false, component: cut-a-serve-copy, disposition: fixed}
  - {id: X1+F2, severity: Blocking, aim: deliverable, fix_induced: false, component: acceptance-run, disposition: fixed}
  - {id: X2, severity: High, aim: deliverable, fix_induced: false, component: acceptance-run, disposition: fixed}
  - {id: X3, severity: High, aim: deliverable, fix_induced: false, component: q1-table, disposition: fixed}
  - {id: X4+F8, severity: High, aim: deliverable, fix_induced: false, component: fails-if, disposition: fixed}
  - {id: X5, severity: High, aim: deliverable, fix_induced: false, component: fails-if, disposition: fixed}
  - {id: X6, severity: High, aim: deliverable, fix_induced: false, component: calibration, disposition: fixed}
  - {id: X7, severity: High, aim: deliverable, fix_induced: false, component: q4-explainers, disposition: fixed}
  - {id: X8, severity: High, aim: deliverable, fix_induced: false, component: q2-cut-c, disposition: fixed}
  - {id: F3, severity: High, aim: deliverable, fix_induced: false, component: acceptance-run, disposition: fixed}
  - {id: F4, severity: High, aim: deliverable, fix_induced: false, component: gate, disposition: fixed}
  - {id: F5, severity: High, aim: deliverable, fix_induced: false, component: q3-declaration, disposition: fixed}
  - {id: F6, severity: High, aim: deliverable, fix_induced: false, component: cut-d, disposition: fixed}
  - {id: F7, severity: High, aim: deliverable, fix_induced: false, component: measurement, disposition: fixed}
  - {id: X9, severity: Medium, aim: deliverable, fix_induced: false, component: measurement, disposition: fixed}
  - {id: X10, severity: Medium, aim: deliverable, fix_induced: false, component: prose, disposition: fixed}
  - {id: X11, severity: Medium, aim: deliverable, fix_induced: false, component: prose, disposition: fixed}
  - {id: F9, severity: Medium, aim: deliverable, fix_induced: false, component: calibration, disposition: fixed}
  - {id: F10, severity: Medium, aim: deliverable, fix_induced: false, component: calibration, disposition: fixed}
  - {id: F11, severity: Low, aim: deliverable, fix_induced: false, component: prose, disposition: fixed}
```
**YAML values** are the decision schema's (`check-review-decision.py:610-615`): Blocking/High/Medium/Low stand for the
reviews' BLOCKER/MAJOR/MINOR/NIT. An OWNER FORK row is recorded `fixed`: the defect each one names is that the spec
was silent on a real choice, and the spec now states it as a §8 question. The choice itself stays the owner's.

**Counts.** 22 raw findings (Codex 1 BLOCKER, 7 MAJOR, 3 MINOR; Claude 1 BLOCKER, 6 MAJOR, 3 MINOR, 1 NIT). Two pairs
are duplicates: Codex BLOCKER (X1) with Claude F2, and Codex M4 (X4) with Claude F8. **20 unique: 2 BLOCKER, 12
MAJOR, 5 MINOR, 1 NIT.** Dispositions: **0 REJECTED; 14 ACCEPTED and fixed in the spec; 6 OWNER FORK**, each now a
§8 question (or a widened one). An owner-fork row is accepted as a real defect: the spec is changed to state it,
and the choice among fixes is the owner's.

Codex ids X1–X11 are its findings in file order. Every finding was verified against the code before it was acted on.

## Findings

| Id | Sev | Finding (short) | Verified at | Disposition |
|---|---|---|---|---|
| F1 | BLOCKER | The server needs `regen-pages.py` on every page GET (serve copy), not only for Refresh; cut A's target is reached only by deleting that edge | `explainer-serve.py:1748-1758` (`_regen`), `:2070-2072` (`serve_state` calls `_regen().serve_copy_path()`), `:2322`, `:2345`, `:2379` (callers), `:3460`. Re-measured on a scratch copy: all five edges cut → 8 / 4.25 h; table's four only → **20 / 14.25 h** | **OWNER FORK** → new §8 Q6 (move into server, recommended / optional serve copy / ship it). §4 gains the row, §5 states the true target per Q6 (8 / 4.25 h, or 9 / ~5.25 h) |
| X1+F2 | BLOCKER | The delivery contract names files outside the set (`bootstrap-explainers.sh`), and on the owner's machine `~/explainers` IS this repo's `docs/explainers/` | `explainer-delivery.md:58-60`; `explainer-serve.py:142-143` (ROOT); `bootstrap-explainers.sh` is in no component of `components.json` (checked). The contract's executable edges are only `ask_answerer.py`, `brief-compose.py`, `explainer-serve.py` (exec_edges on the .md, scratch run); it also names `check-claim-propagation.py`, `check-explainer-delivery.py`, `docs/backlog.md`, `docs/reviews/…`, `docs/explainers/…` | **OWNER FORK** → §8 Q4 rewritten (what `~/explainers` IS, per-project recommended). §6 step 2 now requires every **command** the contract runs to resolve; step 3 lists the named-not-run files with a count |
| X2 | MAJOR | §6 "reads no file outside" claims what the capture cannot observe | `mkt_isolate.py:57-62` (`ALWAYS`: non-Python processes, network, start-up) | ACCEPTED: §6 "What the run can observe" bounds the claim to Python reads, adds two narrowing checks (env, absolute paths), and prints the `ALWAYS` lines with the result |
| X3 | MAJOR | Q1-A's data-file table is invisible to the measure; needs a trust and absent-table design | `check-shipping-sets.py:644-656` reads literals only | ACCEPTED: Q1-A's cost now states the trust rule (bare names, resolves in `scripts/`, malformed refused, absent = nothing rebuildable); the runner dependency points to Q6 |
| X4+F8 | MAJOR | "red before, green after" is false for B and for the four-page case | `brief-compose.py:606-609`; `explainer-serve.py:3647` | ACCEPTED: §5 FAILS IF split into red-to-green cases and regression guards, each guard with a named mutation |
| X5 | MAJOR | Promised behaviours (names the page, key-only request, named NOT RUN counts, D's report) have no failing observation | `explainer-serve.py:2464-2469` (today's 400 naming the legal set) | ACCEPTED: each now has a FAILS IF line with the request, the rc / status and the line it must print |
| X6 | MAJOR | Calibration divides elapsed whole-wave time (incl. unpriced cuts) by a component price | spec §7 as drafted | ACCEPTED: §7 separates the cut row from the component row, measures the **sum of agent-run durations** (parallel runs each counted, waits excluded), keeps elapsed time labelled and unused, keeps re-priced figures `argued` |
| X7 | MAJOR | Q4-B overstates "S2 fix becomes wave-1 work"; Q4-A does not say where the seed page comes from | spec §8 Q4 as drafted | **OWNER FORK** (merged into rewritten §8 Q4): the S2 consequence is stated as a question for the plan, not an 8 h fix; option B names the seed page as a run fixture, not part of the set |
| X8 | MAJOR | Q2 omits a third option: keep C as originally described without claiming a closure drop | inventory plan `:1153` (H4 Q2) | **OWNER FORK**: §8 Q2 gains option C, with H4's text quoted; the H4 answer is not changed |
| F3 | MAJOR | Three self-tests read this repo's `docs/explainers/` and cannot pass in a fresh repo | `ask_answerer.py:2403-2407`; `brief-compose.py:2992-2999`; `explainer-serve.py:3645-3649`; inventory row explainer-serve, defect `:4:1` | **OWNER FORK** → new §8 Q7 (self-tests build their own fixtures, recommended / seed the exact files) |
| F4 | MAJOR | The gate's FAILS IF ("leaves rc 0") counts rc 2 as a pass | `check-shipping-sets.py:1303-1305` (CANNOT RUN → 2), `:1708-1728` (decision-5 needs `node_modules`); `gap:` format `:885` | ACCEPTED: FAILS IF now requires rc **1** with a `gap:` line naming `scripts/goal-tree.py`; rc 2 is NOT RUN; an rc 1 without that line is a gate failure |
| F5 | MAJOR | Q3-A (own package) is refused by the map rules | `check-shipping-sets.py:828-829` ("only a library is shared_with"), `:104-110`; `components.json` roles (all eight in `comprehensibility`; `brief-compose`, `explainer-serve`, `skill-explain-topic` entry-points); `gen-features-page.py` → `brief-compose.py` (measured) | **OWNER FORK**: §8 Q3 recommendation reversed to the subset mode, with the schema change and the product consequence stated as option B's cost |
| F6 | MAJOR | Cut D (and A's self-test) reverses a deliberate red control; rc 0 with cases not run | `gen-features-page.py:1671-1679` | **OWNER FORK** → new §8 Q8 (rc contract for NOT RUN: a distinct rc, recommended / rc 0 only where declared). §5 D states the reversal |
| F7 | MAJOR | §9 states the method as `exec_edges` on code only; that gives 2 / 1.0 h | re-run on a scratch copy: code-only → 2 / 1.0 h; with `exec_edges` on Markdown → 22 / 15.75 h; `check-shipping-sets.py:945-958` (`closure_edges` applies `EXEC_RE` to .md) | ACCEPTED: §9 names the Markdown exec edge and the warning; done items 1 and 2 name their two instruments |
| X9 | MINOR | "re-measured after the cut" overstates graph simulations | spec §5 | ACCEPTED: §5 says "computed by deleting the named edges", and that a target is not evidence |
| X10 | MINOR | "any dict of bare script names" overstates `name_tables` | `check-shipping-sets.py:644-656` (every value a bare name) | ACCEPTED: §5 wording corrected |
| X11 | MINOR | §1 omits that the old spec's exclusion bounds that milestone (§7 "PR 1 explicitly does NOT do") | `2026-10-15-marketplace-inventory-design.md:1236`, `:1298` | ACCEPTED: §1 says the scope bound is the milestone's and cites §7 |
| F9 | MINOR | Re-pricing after wave 1 alone contradicts H4 ("re-priced after waves 1–2") | inventory plan `:1153` | ACCEPTED: §2 item 4 and §7 follow H4; wave 1's ratio is recorded, waves 3–7 re-priced after waves 1–2. Not a fork: the spec now matches the owner's answer |
| F10 | MINOR | Q5's premise is false: the inventory defines the unit | every wave-1 row of `inventory.json`: "Hours are agent-implemented work including review to convergence under the round cap" | ACCEPTED: **Q5 removed** (settled by the inventory); §3 and §7 state the unit. Q5 is kept as a "removed" stub so the reviews' numbering still resolves |
| F11 | NIT | Cut C's backlog edge is wider than the NEEDS-YOU box | `goal-tree.py:1623`, `:1743`, `:1767`, `:3832` | ACCEPTED: §4 cites the four call sites |

## Re-measurement (step 3 of the brief)

On a scratch copy (`git archive 4a45cadf` outside the repository; `scripts/` and `docs/marketplace/` are identical to
`2f5cb23a`, checked by `git diff --stat`), with a copy of `check-shipping-sets.py` imported, never edited:

| Measure | Result |
|---|---|
| `skill-explain-topic`, `exec_edges` on code only | 2 components, 1.0 h |
| `skill-explain-topic`, `exec_edges` on code and Markdown (§9's method now) | 22, 15.75 h (public 78.25) |
| `explainer-serve`, no cuts | 20, 14.75 h |
| cut A, all five edges | `skill-explain-topic` 8, 4.25 h (public 19.75); `explainer-serve` 6, 3.25 h |
| cut A, the table's four edges only | `skill-explain-topic` 20, 14.25 h; `explainer-serve` 18, 13.25 h |
| cut A's table + `regen-pages` kept, its generator / session-state edges cut | `skill-explain-topic` 9, 5.25 h |
| `brief-compose` | 3, 1.5 h |
| cut D (with or without A) | `gen-features-page` 9, 6.25 h |
| cut C, first edge / both edges | `goal-tree` 13, 9.25 h / 11, 6.75 h |

## §8 after the fold

Q1 kept (Q1-A's cost widened by X3; scoped to the table's four edges). Q2 kept, option C added (X8). Q3 kept,
recommendation reversed (F5). Q4 rewritten (X1+F2, X7). **Q5 removed** — settled by `inventory.json` (F10). New: Q6
serve copy (F1), Q7 self-test fixtures (F3), Q8 NOT RUN rc (F6). The owner's H4 answer is not changed anywhere:
whether cut C stays in wave 1 remains Q2, with both reviews' evidence (they agree on every measured fact in §4).

## Not done in this round

`check-shipping-sets.py --closure` stays NOT RUN in this worktree (`node_modules` absent), as §9 says.
