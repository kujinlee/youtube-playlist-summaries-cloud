<!-- codex-review: model=gpt-6.1-terra -->

The required suites all passed with a temporary HOME:

- `page_markup.py`: 336/336
- `brief-compose.py`: 347/347
- `ask_answerer.py`: 138/138
- `check-page-types.py`: 89/89
- `check-explainer-inventory.py`: 45/45

I did not complete the requested review, so the results below do not establish that the change is safe to merge.

## Held

- **Claim 1, partial:** I compared the old and new markup readers on 336 generated combinations of declaration name, value, placement, and repetition. None that the old reader refused was accepted by the new reader combined with `unread_declaration`. This did not cover all requested gate and compose paths or Python versions.
- **Claim 3:** `brief-compose.py --title -hello ...` exited 2 with `argument --title: expected one argument`, a clear refusal.
- **Claim 4, partial:** `unread_declaration` returned no refusal for the 134 HTML files found recursively under `docs/explainers`. This did not compare every gate’s old and new outcome.

## Not checked

- Claim 1’s complete cross-product, including replaced pages, inventory members, second values, and the completeness of the Python-version bound.
- Claim 2’s two end-to-end scratch-repository cases.
- Claim 5’s two specified mutants and three additional mutants.
- Claim 6’s full sentence-by-sentence verification.
- The six flagged paths could not be established conclusively as preserving every master refusal. Their answers remain unresolved.

## Loosening answers

VERDICT: NOT CONVERGED
