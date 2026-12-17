Reviewed head: 40dc2cd102c2deb7facf8ab3ed9d203b588fc676

# sweep-explainer-980 — round 1 — Claude half

Reviewed range: `origin/master...40dc2cd10` (commits dde081070, 40dc2cd10): the `docs/explainers/` directory key
in `DATA_PATHS`, `DATED_PAGE`, `_data_key`, the directory form of `_data_literal_holders`, the `named` union in
`select_manifests`, ten new mutations (461 -> 471), and one sweep-growth row.

Everything was run against the worktree read-only, or against a scratch copy
(`git archive HEAD` into `.../scratchpad/sx980-review/tree/`, with a NEW dated pair
`docs/explainers/2099-01-01-topic-new{,.fragment}.html` copied in). Python 3.14.4, no `node_modules`.

## Gates run

- `python3 scripts/check-plan-code.py --self-test` -> **684/687**. The 3 failures are the known `node_modules`
  ones (HARNESS_TREE present, complete stage, every entry arrives). No other failure; every `#980` case passes.
- `python3 scripts/check-plan-code.py --anchors .` -> rc 0, "every mutation anchor resolves exactly once — 118
  manifests, 9349 entries".

## The reader audit — re-run independently, over ALL 117 targets (not only the 74)

A `sitecustomize.py` audit hook (`sys.addaudithook` on `open`, `os.listdir`, `os.scandir`, `glob.glob`,
`pathlib.Path.glob/rglob`, `os.walk`), loaded via `PYTHONPATH` so child Python processes inherit it, logged
every access under the scratch tree's `docs/explainers`. Every target's `--self-test` except the harness was
run; the six that hit the 240 s limit under 8-way load (batch-ci, check-fixture-variation, check-merge-ready,
check-publishability, check-run-hook, check-shipping-sets) were re-run alone with 600 s and all finished.

| Target | Touches under `docs/explainers` | Dated page? |
|---|---|---|
| brief-compose | 76 events, 15 opens of the new 2099 pair | yes — declared |
| check-canonical-source | 826 events, 12 opens of the 2099 pair | yes — declared |
| gen-backlog-page | 90 events, 1 open of the 2099 page | yes — declared |
| goal-tree | glob + scandir; opens the 2099 page twice, plus 3 standing pages | yes — declared |
| ask_answerer | glob + scandir; opens `2026-09-08-brief-comprehensibility-state{,.fragment}.html` (first usable) | yes — declared |
| regen-pages | `dashboard-archive.html`, `work-lines-archive.html` only | no — standing pages, ordinary rules |
| check-shipping-sets | `docs/explainers/_restyle.py` only (a whole-tree `.py` walk) | no — not `DATED_PAGE` |
| the other 110 | nothing | — |

**The five declared readers are exactly the five that open a dated page.** batch-ci's suite FINISHED here (rc 0,
600 s limit, run alone) and touched nothing under the directory, which closes the brief's "NOT audited" gap for it;
its code loads only `check-plan-code.py` and `check-features.py` and shells to `check-merge-ready.py`, none a reader.

Bounds of this audit (what it could not see): a reader in a NON-Python child (node, `grep -r`, `find`) or a Python
child launched with a scrubbed environment (no `PYTHONPATH`); cases that ended early on `CANNOT RUN` for the
missing `node_modules` — build-shipped-corpus (21/74), check-paid-caller-arrival (12/32), check-shipping-sets
(201/241), check-main-drivable (458/462), compaction-state (128/129). Their sources were read instead:
build-shipped-corpus rglobs only its own output dir, check-paid-caller-arrival walks `lib app worker components
scripts types` for `.ts/.tsx/.mjs`, check-shipping-sets walks for `.py`, the other two rglob temp dirs. None reaches a
dated page. ⚠ The sweep's stage is a copy WITHOUT `.git` (`stage_tree`), and my scratch tree had one, with the new
pair untracked; a case that discovers pages through `git` would behave as "no repo" in CI and as "untracked" here —
both see no tracked new page, so the difference does not change a reader verdict.

## Every script that reads or names `docs/explainers`, and how it is reached

`grep -l explainers scripts/*.py`: 30 files. 24 QUOTE the directory (`_quotes_dir`): the 23 of the pin plus the
harness itself — `pin - quoters = []`, `quoters - pin = [check-plan-code.py]`. The 7 that only mention it
(check-fixture-variation, check-reference-namespace, check-selftest-counts, codex-review,
`mutations/expected_mutations.py`, page_chrome, transcript_browser) do so in prose, a link label, or `~/explainers`;
none opens the folder (audit above). Readers that read the REAL folder outside the sweep's self-test —
check-explain-wave1 (`--run --require … page-root-per-project`, ci.yml:1033), check-page-types / check-unlinked-keys /
check-explainer-inventory (real-tree PR gates via `--base origin/master`) — are CI STEPS, not the mutation sweep's
`--self-test` command (`run_suite_raw`, check-plan-code.py:1616), so the selector rightly ignores them.

## What I tried to break and could not

- **Mixed diffs (real tree, `select_manifests` called directly).** A new dated page plus each of
  `scripts/page_markup.py` (56), `scripts/goal-tree.py` (59), `docs/backlog.md` (5 -> 8), and the standing
  `work-lines-archive.html` (86): every combined selection is a superset of the page's 5 united with the other
  path's own selection.
- **A page a target names.** `2026-10-15-brief-marketplace-inventory-walkthrough.fragment.html` (named by
  `check-claim-propagation.PAGE`) selects 6: the 5 readers + check-claim-propagation, with the #980 log line.
- **Renames and deletions.** CI lists the diff with `git diff --name-only -z --no-renames` (ci.yml:1767), so a
  rename yields BOTH paths and the old name's namers are selected; a deletion lists the path and its namers too.
- **Classifier.** Uppercase `.HTML`, `.md`, a bare date, a subdirectory, a look-alike directory, a stylesheet and
  a standing page all fall to the ordinary rules (MORE, never fewer). Stem-only references to a dated page exist
  only as fixtures (`2026-01-02-*`, `2026-08-17-brief-old`) for pages that do not exist in the real folder.
  The 11 non-target modules (prior-art, subject_status, build-m4-schema, …) name no dated explainer.
- **Staleness.** The real-tree case "⭐ #978 on the real tree: the DATA declaration … is current" iterates
  `DATA_PATHS.items()` and so now also asserts the directory key's pin — a pin drift turns check-plan-code's own
  suite red, not only a log line. The stale branch keeps the declared readers and the ordinary rules (FAIL SAFE),
  tested both ways (new holder, gone reader).
- **Sweep-growth row.** 10 mutations x 35 s = 350 s, the same per-suite figure the #978 rows used; the manifest
  gained exactly 10 entries and `expected_mutations.py` moved 461 -> 471.

## Findings

### L1 (LOW) — a `fullmatch` -> `match` mutant on `DATED_PAGE` survives every #980 case
`scripts/check-plan-code.py:890`. `DATED_PAGE.match(base)` (prefix) answers identically to `fullmatch` on every
name in `_END` (`[True, True, True, True]` for the four relevant ones, run), but classifies
`2026-12-17-x.html.orig` (or `.html~`, `.html.bak`) as a dated page. Scenario: such a stray file in a diff selects
only the 5 readers instead of every quoter. Today that is harmless — no reader opens a non-`.html` suffix — but it is
a clause of the classifier no case pins. **Fix:** add `docs/explainers/2026-12-17-topic-new.html.orig` to `_END`
(it then reds the `match` mutant), and optionally a mutation entry for it.

### L2 (LOW) — `named` scans manifest targets only, not the import closure rule 7 uses
`scripts/check-plan-code.py:940-941`. The ordinary branch computes namers over `mods` (targets + non-target
modules) and closes them with `_importers`; the dated-page branch looks for the page's name only in `readers`. A
non-target helper that names a dated page, imported by a target, would not select that target. No live instance:
none of the 11 non-target modules names a dated explainer (grepped). **Fix:** compute `named` as the ordinary branch
does — `{t for t in namers | _importers(...) if t in readers}` with `namers` over `mods` — or state the bound in the
comment block at :662-680 beside the two it already names.

### L3 (LOW) — the pin cannot see a new `docs` walker that globs pages
`scripts/check-plan-code.py:897-898` (directory form of `_data_literal_holders`). The pin is "targets quoting
`docs/explainers`". Ten targets already WALK `docs` (`_walks_dir(s, "docs")`: check-docs, check-goal-status,
check-merge-ready, check-review-decision, check-review-rounds, check-roadmap-consistency, explainer-serve,
gen-features-page, gen-goals-page — plus the non-target prior-art); each filters to `.md`/`.yml`/its own subdirectory
today (read). One of them changing `glob("*.md")` to `rglob("*")`, or a new target doing
`(ROOT / "docs").rglob("*.html")`, would start reading dated pages with the pin unmoved, and a page-only PR would no
longer sweep it. The in-code comment already names this BOUND ("a new walker of `docs` does not move the pin"), so
this is the documented residual, not a hidden one. **Fix (cheap):** make the directory pin
`quoters(docs/explainers) | walkers(docs)` so a NEW walker at least flips the declaration stale; a pin member
gaining a read stays an accepted bound (the nightly FULL sweep catches it within ~38 h).

No BLOCKER, HIGH or MEDIUM.

**Verdict: CONVERGED** — no Blocking/High findings; three LOW, each a pinning or documentation gap with no live
instance on the current tree.
