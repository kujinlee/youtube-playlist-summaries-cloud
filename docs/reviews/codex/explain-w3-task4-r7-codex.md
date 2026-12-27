<!-- codex-review: model=gpt-6.1-terra effort=high -->

No findings in the reviewed change.

## Held

- **A:** The self-test passed **358/358**, its declared count, in the checkout and in a tree produced by `stage_tree`. The staged run also passed with `mutation_env`.
- **B:** In a staged-tree copy, adding “Unexpected azure parrots gather.” to the generator’s footer made the held-words case fail and name the added sentence.
- **C:** The wave 1 non-Git case passed. Its source is made by `_map_files` without `_commit`, and its assertion requires exit 2 and `CANNOT RUN: git ls-files`.
- **D:** I found no checkout-Git dependency in the reviewed cases. The staged self-tests passed for `gen-features-page.py` (126/126) and `page_markup.py` (340/340), as well as `check-explain-waves.py`.
- **E:** `--anchors .` exited 0: all 10,943 anchors across 126 manifests resolved exactly once. No edit in `check-explain-waves.json` overlaps a removed line in this change.

## Not checked

- **A, C:** The successful suite runs do not prove behavior under every environment or filesystem condition.
- **B:** The sentence probe checks that a generator edit reaches the case; it does not prove that every possible page-word change is detected or that every possible source-tree difference is preserved.
- **D:** I did not exhaustively prove the meaning of every case under every staged-tree condition.
- **E:** I did not run the mutation suite or whole waves, as requested. Rows 1085, 1088 and 1089 remain with CI.

## Loosening answers
LOOSENING-CHECK 32657f49a577: not a loosening
LOOSENING-CHECK bdd03ed89616: not a loosening
VERDICT: CONVERGED
