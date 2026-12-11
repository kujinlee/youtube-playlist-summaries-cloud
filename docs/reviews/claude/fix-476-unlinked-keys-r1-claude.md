Reviewed head: d74d3127ff37cd6b409bc1a5f645620d9271d009

# fix-476-unlinked-keys — round 1, Claude half (adversarial)

Subject: `git diff origin/master...HEAD` (backlog #476, `scripts/check-unlinked-keys.py` + CI step + ledgers).

## What was run against this head

| Check | Result |
|---|---|
| `python3 scripts/check-unlinked-keys.py --self-test` | 26/26 passed |
| `python3 scripts/check-unlinked-keys.py` | rc 0, `unlinked keys: 1120 in 44 of 44 hand-written fragment(s)` |
| `python3 scripts/check-plan-code.py --mutate . --only scripts/check-unlinked-keys.py` (harness copies the tree) | 15 mutations, 15 killed, 15 attributed to the case each names, 0 survivors |
| `python3 scripts/check-sweep-growth.py` | growth 195.1 s, allowance 196 s, OK — the jsonl row is accurate |
| shipping-sets: count the set holding `check-unlinked-keys.json` | 117 files, `expected_count` 117 (the non-json member is `expected_mutations.py`; every path exists) |
| `check-fixture-variation.py`, `check-ratchet-contract.py`, `check-guard-coverage.py` | OK |
| CI step (`.github/workflows/ci.yml:453-457`) | in the `verify` job (no job- or step-level `if:`, no `continue-on-error`), triggered on `pull_request` and `push`; the script returns `OK` unconditionally after scanning (`check-unlinked-keys.py:182`) and `CANNOT_RUN` (2) on missing dir / zero fragments / non-UTF-8 (`:160-171`), so it cannot go red on a finding and a CANNOT RUN reds the step. An uncaught parser exception would exit 1 (loud, not silent) |

Rule reuse: `BARE`, `QUALIFIER`, `in_inline_code` are imported from `check-reference-namespace.py` (`check-unlinked-keys.py:68-76, 82, 124-125`), not copied — with the two small exceptions in CL1-L4.

## Findings

### CL1-H1 — High — a bare `#N` table chip is silently dropped when the PREVIOUS cell ends in a qualifier word (backlog #476's own FAILS IF, observed on the shipped corpus)

`check-unlinked-keys.py:121-135`: `tail` carries the last 40 characters of visible text across EVERY element boundary, including `</td><td>`, `</tr><tr>`, `</li><li>`, `</p><p>`. `key_kind(tail + text[:m.start()])` (`:127`) then lets a qualifier word that ends the previous cell/row/item "qualify" a chip that starts the next one; a non-linkable qualifier (`step`, `section`, `round`, `mutation`, `row`, `task` …) returns `None` and the key is dropped.

Failing inputs (constructed):
- `<ul><li>Task</li><li>#5 is open</li></ul>` → `[]` (want `line 1: #5`)
- `<table><tr><th>Row</th></tr><tr><td>#5</td></tr></table>` → `[]`

Failing inputs (REAL, measured by comparing `key_kind(tail+…)` against `key_kind(text[:…])` over all 44 fragments — 5 keys dropped):
- `2026-10-02-topic-recent-prs-found-solved…fragment.html:162` — `#350` in `<td>#350</td>`, dropped because the previous ROW ends "…routed to a retired section"
- `2026-10-29-topic-dev-speed-monitor.fragment.html:310` `#403` ("…a Claude final round"), `:311` `#400` ("…losing a paid review)"), `:337` `#407` (previous row ends "…a staleness mutation")
- `2026-09-23-topic-pr-336-338.fragment.html:546` `#168` (previous cell "…dashboard step")

These are exactly the "bare `#N` chip outside a code span and outside an `<a>`" the backlog row's FAILS IF names, and the check does not report them. The self-test only exercises the qualifying direction across an inline element (`backlog <b>#5</b>`, `:220-221`), never a block boundary.

Fix: carry `tail` only across PHRASING elements. Reset `tail = ""` in `handle_starttag`/`handle_endtag` for block/cell tags (`p div li ul ol tr td th table h1-h6 br section article header footer dt dd blockquote figure figcaption`) — e.g. record a boundary marker node and clear `tail` on it. Add the adjacent-negative case `<td>step</td><td>#5</td>` → reported, beside the existing `backlog <b>#5</b>` → qualified, and a mutation that removes the reset.

### CL1-M1 — Medium — the docstring's claim that every page without a fragment is generated is false; ~40 hand-written legacy pages are outside the scan

`check-unlinked-keys.py:11-13`: "the generated pages (goal tree, backlog table, features, goals) are built by their generators and have no fragment." Measured: of the 130 `.html` under `docs/explainers/`, the ones with no `<name>.fragment.html` include ~40 dated pages that none of those generators produce — e.g. `2026-08-24-brief-slice-a-merged.html` (43 lines with `#\d`), `2026-08-12-explanation-absence-protection-enforced-5cbedcf.html`, `2026-08-27-explainer-rls.html`, `2026-09-05-brief-pr225-reviews.html`, `frag-plan-mode-question.html`. They are pages "written before this spec" (spec §6 row 7, line 211-212) and hold unlinked keys a reader cannot follow, yet `FRAGMENT_GLOB = "*.fragment.html"` (`:55`) never reads them.

Spec row 8 (line 213) literally says "fragments", so the narrower scope may be intended — but then the docstring must say so honestly instead of asserting the remainder is generated. Failing input: `2026-08-24-brief-slice-a-merged.html` exists, is not generated, and contributes 0 to the report.

Fix: either (a) correct the docstring to a stated BOUND — "pages composed before fragments existed (dated `2026-08-*`/`2026-09-0*` pages with no `.fragment.html`) are NOT scanned; spec row 8 scopes to fragments" — and add it to the backlog row's DONE text; or (b) add those pages to the scan (they are full HTML; the parser handles them), keeping the composed and generated pages out by an explicit list. (b) is a scope question for the spec owner; (a) is the minimum.

### CL1-L1 — Low — an `<a>` with no `href` is treated as a link

`check-unlinked-keys.py:59` puts every `a` in `SKIP`. `<p><a id="x">backlog #12</a></p>` and `<a name="x">PR #3</a>` → `[]`; neither is a link. 0 occurrences in today's fragments (regex `<a\b(?![^>]*\bhref)[^>]*>[^<]*#\d`). Fix: count `a` toward depth only when `attrs` has an `href`.

### CL1-L2 — Low — an unclosed `<style>`, `<script>` or `<title>` hides the rest of the fragment silently

The BOUND (`:32-33`) and the unclosed report (`:136`) cover only `a code pre kbd samp`. `<style>p{} <p>backlog #4</p>` and `<script>x <p>backlog #4</p>` → `[]`, no `unclosed` line. Fix: include every `SKIP` tag in the unclosed set at `:136` (HTMLParser leaves the cdata depth open), and add a case.

### CL1-L3 — Low — `in_inline_code` is asked per text node, and HTMLParser splits a node at a bare `<`

`:124-125`. `<p>`a < b` then #5</p>` parses as nodes `'`a '`, `'<'`, `' b` then #5'`, so the third node has one backtick before `#5` and the key (which is OUTSIDE the span) is dropped. A lone backtick in prose does the same (`<p>the ` key, see backlog #7</p>` → `[]`). Measured 0 keys suppressed by `in_inline_code` across the 44 fragments today. Fix: count backticks over the joined visible text of the enclosing block, or state it as a BOUND in the docstring.

### CL1-L4 — Low — two pieces of the namespace rule are re-typed, not imported; the docstring says "never copied"

`:65` `WINDOW = 40` and `:82` `re.sub(r"[`*_\[\]]", "", before[-WINDOW:])` duplicate `check-reference-namespace.py:232` (`re.sub(r"[`*_\[\]]", "", body[max(0, m.start() - 40):m.start()])`), while the docstring (`:15-17`) states the rule is "imported, never copied". If the namespace rule widens its window or its strip set, this check silently diverges. Inherited, not introduced, but worth noting while here: `BARE`'s `(?<![\w/#])` means `PR#12` / `backlog#12` are never keys (0 in today's fragments). Fix: extract `def qualifier_before(text_before: str) -> re.Match | None` in `check-reference-namespace.py` (window + strip + `QUALIFIER.search`), call it from both `violations` and `key_kind`; or correct the docstring to name the two copied pieces.

## Ledger rows

- sweep-growth `196 s`: accurate (`check-sweep-growth.py` measured 195.1 s against the fork point `e2acf4482b29`).
- shipping-sets `116 → 117`: accurate (117 files in the set, all exist).
- pin `419 → 421`: `python3 scripts/check-shipping-sets.py --self-test` → 241/241 passed at this head (the pin case included); the two gained edges named (`-> check-reference-namespace.py`, `-> fixture_git.py`) match the script's two imports (`:72`, `:188`).
- `expected_mutations.py` `15` = the manifest's 15 entries; all 15 killed by the case each names.

VERDICT: NOT CONVERGED
