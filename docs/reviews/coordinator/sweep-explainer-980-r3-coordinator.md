# Round 3 — `sweep-explainer-980` (backlog #980) — coordinator — NOT CONVERGED (Codex), folded at the round cap

```yaml
round: 3
fixes_nontrivial: true
subject: sweep-explainer-980
halves:
  codex: ran
  claude: gap
findings:
  - {id: R3-CX-H1, severity: High, aim: deliverable, fix_induced: false, component: holder-pin, disposition: fixed}
  - {id: R3-CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: naming-targets, disposition: fixed}
  - {id: R3-CX-L1, severity: Low, aim: deliverable, fix_induced: true, component: backlog-row, disposition: fixed}
```

REVIEW GAP: claude — alternation

Codex half: `docs/reviews/codex/sweep-explainer-980-r3-codex.md` (1 High, 1 Medium, 1 Low, NOT CONVERGED).
This is the LAST bug-hunt round (`review-method.md` §0 Q4c), so each fold closes the finding's CLASS rather than its instance. Each
finding was reproduced on a `git archive` copy before folding.

**fix_induced, as Codex gave it and re-checked.**
- R3-CX-H1: **false**. The pin read each target's own text from the first declaration (`dde081070`), and no fold narrowed that.
- R3-CX-M1: **false**. The r2 `_names_page` matched over the raw source. It did not create the comment case. It only failed to exclude a quoted name inside a comment.
- R3-CX-L1: **true**. The r2 fold changed the pin (29 → 74), and row 980's prose kept the 29.

## Q5: thrashing or not

**NOT thrashing.** The arming shape is *fix-induced findings, two rounds running, ONE component* (Q5; the shapes
table under *The arming condition — full account*). Two rounds do run with a fix-induced finding: r2 has R2-CL-L1 and r3 has R3-CX-L1. But they are in different components.
R2-CL-L1 is in `naming-targets`, the code that seeds the page namers. R3-CX-L1 is in `backlog-row`, prose in `docs/backlog.md` that
restated a number. Both are Low. The r3 High and Medium are not fix-induced: each is a blind spot the original
declaration already had. The architecture review is therefore not armed.

## Decision-log bet

The r2 row's bet was that r3 finds no BLOCKER or High, and nothing caused by the r2 fold. It **LOST on R3-CX-H1** (a High). It
would also have lost on R3-CX-L1, which is fold-caused, although Low.

## Dispositions

| Finding | Outcome | Evidence |
|---|---|---|
| **R3-CX-H1**: a new target whose IMPORTED helper globs and reads the pages is not selected, and the pin stays fresh | **FIXED, class: the import closure** | New `_reaching(seeds, readers, mods)` computes each target's IMPORT CLOSURE within `scripts/`: its own text plus every module it imports or loads, followed transitively. It reads the import spellings `_import_spellings` lists, through one regex `_import_names`, which a case proves equal to that function over 11 spellings. A target is in when its closure holds a seed, or holds a module whose loads cannot be resolved (`_loads_unresolved`: a loader call carrying no string literal, or unparseable source naming a loader). That second condition is the fail-safe rule; 7 modules qualify today. Both the reader pin (`_data_literal_holders`, both key kinds) and the page namers (`select_manifests`) use this closure. A STALE declaration now also selects its new holders (`live - pinned`), because the ordinary rules quote-match only a target's own text and would miss the helper reader again. **Pins, before → after:** `docs/explainers/` 74 → **116, every target**. `scripts/fixture_git.py`, imported by most targets, quotes `docs/explainers` in fixtures. `docs/backlog.md`: 19 → **60**. **Codex's input** (helper `zh_pages` globs and reads `docs/explainers/*.html`; target `check-zh` imports it): before, 5 of 119 were selected, `check-zh` was omitted and there was no `stale:` line. After, 75 of 119 are selected, `check-zh` is in, and there is a `stale:` line. **Re-audit:** the same open hook ran on the self-tests of all 116 targets, in a staged tree holding a new dated page. None of the 42 targets the closure added opens or lists a live path under `docs/explainers/` or opens `docs/backlog.md`. The openers are the declared readers, so the declared readers are unchanged. Two of the 116 needed a 1500 s alarm (check-fixture-variation, check-run-hook); both ended rc 0 with no hit. **Transitional:** since the pin is every target, ANY new target flips the declaration stale until it is re-measured. That fails SAFE, never open. The kept bound is unchanged: a target ALREADY in the pin that starts reading is seen only by the nightly FULL sweep (backlog #979). |
| **R3-CX-M1**: a quoted page name inside a COMMENT of a widely imported module selects about 49 targets | **FIXED, class: string tokens only** | `_names_page` now matches over `_string_text(src)`, which keeps only the `tokenize` STRING tokens, plus each f-string's quotes and literal parts. Comments are dropped. **A docstring counts**, because it is a string: telling it from a value needs the AST. Measured over all 129 dated pages, a docstring is the only naming string for no page and target. Source that does not tokenize is used whole, which is fail safe. **Codex's input** (`# Example: "2099-01-01-topic-new.html"` appended to `scripts/page_markup.py`): before, 49 of 118; after, **5 of 118**. |
| **R3-CX-L1**: row 980 says the pin is 29 | **FIXED** | Row 980 now describes the closure pin (116, all targets; backlog 19 → 60), the re-audit, the stale selection of new holders, and the string-only namers with docstrings counting. Row 979's two mentions of the pin say the same. |

## Mutations

481 → 489. There are eight new entries:
- H1: the pin read over own text; a stale declaration not selecting new holders; an unresolved load ignored; the closure
  walked over non-targets only; `from x import` consuming `import`.
- M1: the name matched over the whole source; f-string literal parts dropped; untokenizable source naming nothing.

Three entries were re-bound to the fold's text, with their names unchanged: r1 CL-L2 (`named = _reaching(...)`), r2 R2-CL-L1 (the closing quote, now over
`_string_text`), and #978's staleness pin (`fresh[path] = (...)`).

Kills: each of the 11 was applied alone inside a `git ls-files` copy of the fold tree. That copy's `--self-test` was run directly,
beside an unmutated control. The harness was not used, and `--allow-long-local` was not used. At `95787c47e`, the control passed 697/700. Its 3 failures are the
`HARNESS_TREE` cases, which need `node_modules`, and a `git ls-files` copy does not carry it. They fail the same way in every run. **All 11 were KILLED**, each
by a case its `expect` names, with 3 to 5 failures beyond the control's 3.

## Gates

All at `95787c47e`:
- self-test 700/700, about 2 min locally;
- `--anchors .` 118 manifests, 9367 entries, each resolving once;
- check-fixture-variation OK;
- check-reference-namespace `--base origin/master` OK;
- check-docs OK;
- gen-backlog-page `--self-test` 284/284;
- check-sweep-growth: REFUSED by 280 s at first, so a row was appended to `scripts/sweep-growth.jsonl` for the 980 s that 8 mutations add;
- check-review-rounds: 0 silent gaps (run on the commit that adds this document).
