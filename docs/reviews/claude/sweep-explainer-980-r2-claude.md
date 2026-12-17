Reviewed head: a84530e1020fe1c7d767651029b997f698d619e0

# Round 2 — `sweep-explainer-980` (backlog #980) — Claude half — NOT CONVERGED

Subject: `git diff origin/master...HEAD` at `a84530e10` (the r1 fold is `d436161a2`). Mandate: refute.

## Findings (severity-ordered)

### R2-CL-M1 (MEDIUM) — a NEW walker of `docs` that walks through a function PARAMETER (its own, or an imported helper's) is in neither the pin nor the selection, and the undeclared rules selected it

- `fix_induced: false`. The fold did not cause it. It left it in place while the comment at
  `scripts/check-plan-code.py:682` now states "a NEW walker of `docs` flips the declaration stale", and this
  input refutes that.
- Where: `scripts/check-plan-code.py:907` (`_data_literal_holders`, directory branch: `_quotes_dir(s, "docs/explainers") or _walks_dir(s, "docs")`).
  `_walks_dir`'s own docstring (`:751`) says "NOT SEEN: a lister applied to a bare PARAMETER".
- **Failing input 1.** Add a new target `scripts/check-zz-probe.py`:
  ```python
  import pathlib
  ROOT = pathlib.Path(__file__).parent.parent
  def pages(d):
      return sorted(d.rglob('*.html'))
  X = pages(ROOT / 'docs')
  ```
  Use the real tree's `sweep_sources`/`module_sources` plus this target, with the diff `docs/explainers/2099-01-01-topic-new.html`.
  Result: **selected=False, stale=False, 5 selected**. With `data={}` (the undeclared rules, what master does today)
  the same target **is selected**, because rule 7 selects every quoter of `docs`, a directory above the path.
- **Failing input 2, a shared helper.** This is the realistic shape. Non-target `scripts/zz_walk.py` holds
  `def html_under(d): return sorted(d.rglob('*.html'))`. The new target does
  `from zz_walk import html_under; PAGES = html_under(ROOT / 'docs')`. Result: selected False, stale False.
  `_walks_dir(src, 'docs')` is False and `_quotes_dir(src, 'docs/explainers')` is False. Undeclared: selected True.
- Why it matters: the declaration swapped "quotes `docs`" (74 targets) for "quotes `docs/explainers` or walks `docs`
  as `_walks_dir` sees it" (29). So `_walks_dir`'s known blind spot (a parameter) used to cost nothing here, and now it is
  a silent narrowing. The bound written at `:682-685` and in the docstring at `:902-903` covers only "a target ALREADY in the
  pin". It does not cover this NEW target, nor any of the ~45 existing `docs` quoters outside the pin that start walking `docs`
  through a parameter. The nightly FULL sweep still catches it, up to ~38 h later.
- Cheap fix, conservative: pin the directory key over the quoters of the TOP directory (`_quotes_dir(s, top)`, the set rule 7
  would select, about 74) instead of `_quotes_dir(s, key) or _walks_dir(s, top)`. Then any new quoter of `docs` flips it stale.
  The cost is more re-measures. Or keep the narrower pin, and correct the comment at `:682` and the bound to say that
  parameter walkers are not seen.
- Controls run in the same probe, so the finding is specific. These were caught (selected and stale):
  `glob.glob('docs/*/2*.html')`, a module-level `os.walk(ROOT / 'docs')`, `(ROOT / 'docs').glob('**/*.html')` with an
  imported ROOT, and `os.path.join('docs', 'expl'+'ainers')`. These were not caught, but the undeclared rules miss them
  too, so they are not regressions: `ROOT.rglob('2*-*.fragment.html')` and `git ls-files '*.fragment.html'`.

### R2-CL-L1 (LOW) — the fold's importer closure counts PROSE mentions, so one page edit selects 50 targets

- `fix_induced: true`, from the CL-L2 fold.
- Where: `scripts/check-plan-code.py:951-952`. `pn` matches `_names_of(path)` as a bare substring over `mods`, and the
  fold then closes it with `_importers`. The `named` set has no `SHARED_FULL_FRACTION` check, unlike rule 7's branch.
- **Input.** On the real tree, the diff is `docs/explainers/2026-10-05-topic-why-x-not-y.fragment.html` (an edit of an existing page).
  Result: **50 of 118 selected**. Before the fold (`40dc2cd10`, `named` over targets only) it was the 5 readers, plus
  `page_chrome` and `brief-compose`. The only link is a **comment** at `page_chrome.py:107`. `page_chrome` is a target imported by
  ~45 others. The `.html` sibling selects 5, and `2026-10-15-brief-marketplace-inventory-walkthrough.html` selects 10.
- Toward MORE, so this costs CI time and is not a miss. But it contradicts the stance this same key takes for its pin, at
  `:79-80`: "prose that only mentions the file is not counted". Fix: match the quoted forms (the `_import_spellings`
  style of quoting) for `pn`, or accept it and say so.

### R2-CL-L2 (LOW) — the dated-page log's count is unpinned when a namer exists, and a mutant survives

- `fix_induced: false`.
- Where: `scripts/check-plan-code.py:958`, `only the {len(fresh[path][1])} target(s)`.
- **Mutant** (probe, not in the manifest): `{len(fresh[path][1])}` → `{len(declared)}`. **SURVIVED**, 690/690 green.
  The only log case ("#980: the log names the dated page, its directory key, and the readers' count") uses a NEW page that
  nothing names, so `named` is empty and the two counts are equal. The line therefore under-reports exactly in the case
  R2-CL-L1 describes (it says 5 while 50 are selected), and nothing would notice.
- Fix: assert the log line once with the `_esel(["docs/explainers/2026-01-02-topic-old.html"])` input. That input
  is named by e2, so the count is 2. Then add the mutant.

## Gates run

| Check | Result |
|---|---|
| `python3 scripts/check-plan-code.py --self-test` (worktree, `a84530e10`) | **690/690 passed**, rc 0 (node_modules symlinked) |
| `python3 scripts/check-plan-code.py --anchors .` | every anchor resolves exactly once — 118 manifests, 9354 entries |
| `--mutate <copy> --only scripts/check-plan-code.py` | **NOT RUN through the harness.** On a `git archive` copy trimmed to the 15 #980 entries and re-pinned, the harness refused before any mutation: `CANNOT RUN — control run of scripts/check-plan-code.py did not finish in 120.0s`. The suite takes longer than the harness's local per-suite timeout. No `--allow-long-local` was used. |
| Kills by hand (substitute for the row above) | Each of the 15 #980 manifest entries was applied by exact single-occurrence replacement to a separate copy `scripts/check-plan-code-mNN.py`, inside a `git archive` copy of HEAD, and that copy's `--self-test` was run directly. A control copy (`-ctl`, unmutated, placed the same way) passed **690/690**. **15/15 KILLED, each by every case its `expect` names** (2/2 for the two entries that name two). |
| My own probe mutants | A: `DATED_PAGE` with `.*` before the date, SURVIVED. No real page has a date mid-name (`ls docs/explainers`: the six non-dated names carry no date), so this is noted and not filed. B: namers computed for a FILE key too, KILLED by three #978 cases. E: non-target namers kept, KILLED. F: R2-CL-L2, SURVIVED. |

## What I tried to break and could not

- **The identity on the real tree.** A new dated pair selects exactly the 5 declared readers, with a `data:` line and not `stale:`.
  Undeclared, it selects 74 of 118, which matches the claim.
- **Real targets that name a real dated page** (I grepped every dated stem in `scripts/*.py` against `ls docs/explainers`).
  These are check-canonical-source and check-claim-propagation, which name both the `.html` and the `.fragment.html`,
  and brief-compose, page_chrome and check-unlinked-keys, which name a page only in comments. An edit of each named page
  selects its namer. A namer that names only the STEM and derives `.fragment.html` would be missed, but none exists, and a
  quoter of the directory that starts doing so falls under the stated bound (backlog #979).
- **The fold's three changes are each killed** (above), and the fold's new cases hold on the real tree.

VERDICT: NOT CONVERGED
