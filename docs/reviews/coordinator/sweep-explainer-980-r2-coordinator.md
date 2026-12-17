# Round 2 — `sweep-explainer-980` (backlog #980) — coordinator — NOT CONVERGED (Claude)

```yaml
round: 2
fixes_nontrivial: true
subject: sweep-explainer-980
halves:
  codex: gap
  claude: ran
findings:
  - {id: R2-CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: holder-pin, disposition: fixed}
  - {id: R2-CL-L1, severity: Low, aim: deliverable, fix_induced: true, component: naming-targets, disposition: fixed}
  - {id: R2-CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: log, disposition: fixed}
```

REVIEW GAP: codex — alternation

Claude half on `a84530e10`: `docs/reviews/claude/sweep-explainer-980-r2-claude.md` (1 Medium, 2 Low, NOT CONVERGED).
Each finding re-measured before folding.

**fix_induced, answered honestly.** R2-CL-M1: **false**. The parameter blind spot was introduced by the original
declaration (`dde081070`), which swapped "quotes `docs`" for a narrower pin. The r1 fold widened the pin rather than
narrowing it; its fault was a comment claiming more than the code did. R2-CL-L1: **true**. The r1 CL-L2 fold seeded the
importer closure with bare substrings over `mods`, so a comment in `page_chrome` reached every importer. R2-CL-L2:
**false**. The log line predates the fold, and no case had a namer.

## Dispositions

| Finding | Outcome | Evidence |
|---|---|---|
| **R2-CL-M1**: a new walker of `docs` through a parameter (its own, or an imported helper's) is neither selected nor makes the pin stale | **FIXED, option (b) fail safe** | Precise detection (a) would need inter-procedural flow and the import graph inside `_walks_dir`. Not tractable cheaply. `_data_literal_holders` for a DIRECTORY key now pins every target quoting the directory **or its top-level directory `docs`** (`_quotes_dir(s, top)`), plus `_walks_dir(s, top)`. In practice that adds only unparseable source, or a literal that no quote spells. This pin is the set rule 7 selects undeclared, so a NEW target that names `docs` in a quote flips the declaration stale, whatever it does with the name. Real-tree pin: 29 → **74**. That equals the undeclared selection's 74 of 118. The comment above `DATA_PATHS["docs/explainers/"]` and the docstring now say so, and the bound for targets ALREADY in the pin is unchanged (backlog #979). New cases: (1) the holder case, which covers the reviewer's parameter form `pages(ROOT / 'docs')`, a visible walker, an implicitly joined `'do' 'cs/*.html'`, unparseable source and a bare `ROOT / 'docs'`; (2) the reviewer's imported-helper form (`from zz_walk import html_under; html_under(ROOT / 'docs')`), which makes the declaration STALE and runs the ordinary rules. |
| **R2-CL-L1**: one edit of an existing page selects 50 | **FIXED** | New `_names_page(src, path)`: the page's file name must close a quote that opens at it or runs through a `/`. That covers a quoted path, a quoted name, `ROOT / 'x.html'` and an f-string tail. A comment or a backticked name does not count. **Measured on the real tree, edit of `docs/explainers/2026-10-05-topic-why-x-not-y.fragment.html`: before 50 of 118, after 5 of 118.** Its `.html` sibling: 5 before and 5 after. `2026-10-15-brief-marketplace-inventory-walkthrough.html`: 10 before and 10 after, because it is quoted. A new page: 5 before and 5 after. New cases: a helper and a target naming the page only in a comment or backticks select nothing beyond the readers; `_names_page` is checked over 7 spellings. |
| **R2-CL-L2**: the log's count is unpinned when a namer exists | **FIXED** | New case: the old page named by e2 logs `only the 2 target(s)`. The reviewer's mutant (`{len(declared)}`) is now a manifest entry, and that case kills it. |

## Mutations

476 → 481. There are five new entries: M1 drops the pin's quote of `docs`, and M1 narrows that quote to a path below `docs`. Both are expected to die by both M1 cases. L1 seeds the namers from an unquoted mention. L1 drops the page name's closing quote. L2 is the log counting the declared readers.

Three entries were re-bound to the fold's text, with their names unchanged: the prose pin, the namers over targets only, and the
file-name pin's expect. Three were re-pointed: the prose pin and the file-name pin go to the renamed holder case, and the two r1 CX-H2 walker entries go to the new parameter case. That case kills them through the joined literal, which only `_walks_dir` sees.

Kills: every one of the 20 #980 entries was applied alone to a copy of the script inside a `git archive` copy of the fold commit, and that copy's
`--self-test` was run directly, beside an unmutated control. The harness was not used: its control
times out at 120 s against a suite of about 124 s, and `--allow-long-local` was not used.

- At `5471d7d24`: the control passed 694/694, and 18 of 20 were KILLED by every case their `expect` names. The two R2-CL-M1 entries were killed
  only by the parameter case. The imported-helper STALE case ran on a fixture pin that both mutants also read as
  stale, so it could not fail. That was a test defect, found by this run.
- At `175173942`, the helper case was rebuilt to pin what `_data_literal_holders` measures before the new target, and it now asserts
  fresh, then stale. The control passed 694/694, and both R2-CL-M1 entries were **KILLED 2/2**. None of the other 18 names that case.

Gates at `175173942`: self-test 694/694; `--anchors .` 118 manifests, 9359 entries, each resolving once;
check-fixture-variation OK; check-reference-namespace OK (the r1 fold's two bare `#980` in backlog #979's row were
qualified, and that row now names the 74-target pin); gen-backlog-page `--self-test` 284/284; check-docs OK; check-review-rounds
0 silent gaps.
