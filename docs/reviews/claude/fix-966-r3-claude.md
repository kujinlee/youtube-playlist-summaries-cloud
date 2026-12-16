Reviewed head: 7ce9db3c9621e62cd0cbbfaee74f1391b0ba9cf6

# fix-966 (Standing pages block on the explainer index): round 3, Claude half

Subject: `git diff origin/master...HEAD` on branch `fix-966-standing-block`. The changes are `index_html` and `_index_row`
and the dated-key refusal in `_runner_tables` (`scripts/explainer-serve.py`), the `966:` cases, and the mutations in
`scripts/mutations/explainer-serve.json`. `scripts/regen-pages.py` is NOT in the diff. Its real `REGENERABLE`
(`backlog-table`, `goals`, `features`, `goal-tree`) has no dated key, so the new refusal does not reject the real
registration (`scripts/explainer-pages.json` names `regen-pages.py` and `transcript_browser.py`).

The acceptance criterion is the FAILS IF clause of backlog #966: a page in `REGENERABLE`, or the transcripts page when one
is registered, is missing from the block, or a dated page appears in it.

## Gate run

`python3 scripts/explainer-serve.py --self-test`: **571/571 passed, rc=0**, on this head. That count matches the
USAGE line. I did not run the full mutation sweep, per the brief.

## What I tried to break (refute, not confirm)

- **A page missing from the block.** `standing` iterates `REGENERABLE` itself, so an unbuilt page is listed as "not
  built yet". Transcripts has three states, and each one is cased:
  - installed: a link;
  - registered but not installed: an unlinked row reading "registered, not installed";
  - unregistered: absent.

  The not-installed row carries no `href`. The pre-existing case `transcripts: the index … links /transcripts only
  when … registered AND installed` runs `index_under(source=False)` and asserts `'href="/transcripts"' not in page`,
  so the r1 fold's "give that row a link" mutation dies for the reason its name gives.
- **A dated page in the block.** The only way in is a dated `REGENERABLE` key, and `_runner_tables` now refuses one at
  the single place the table is read. That holds only for a key that STARTS with a date (`DATED` is anchored at `^`).
  The control case `report-2026-01-01` still registers, which is correct, because `DATED` also governs the dated list.
- **A page in the wrong list.**
  - DATED goes to the dated list.
  - Undated and registered goes to the block only.
  - Undated and unregistered goes to "Other undated pages".

  The three predicates partition `listed`. A retired or aliased name never reaches `listed`, because `explainers` uses
  `classify` and `page_list` uses `_RETIRED_FOLDED`. Of the undated pages in this checkout's `docs/explainers/`, two
  go to the Other list (`dashboard-archive`, `work-lines-archive`), and `frag-plan-mode-question.html` is a page by
  `is_fragment` (its suffix is not the fragment suffix), so it is listed there too. That is correct: no runner
  rewrites it.
- **Unescaped HTML.** Every row derived from a file or a key goes through `_index_row`:
  - the href through `urllib.parse.quote`, whose safe set is only `/`, so `"` and `<` are encoded;
  - the label through `page_markup.escape`.

  The two transcripts rows and the three headings are constants. A hostile `REGENERABLE` key (whose characters
  `_runner_tables` does not constrain) is therefore escaped in the block, as a hostile filename is.
- **Cases that could pass for an ambient reason.**
  - The expected sets are literals.
  - The identity case swaps in a second runner table (`gamma-page`) and expects the old `alpha-page` to move to the
    Other list. A block spelled from fixed names, or built from `listed` rather than the table, goes red there.
  - The placeholder case asserts the text INSIDE `<ul id="dated">` and its absence when dated pages exist.
  - The "block first" bit compares the offsets of the `standing` and `dated` lists.
- **Mutations.** I read every added or re-anchored entry against the code. Each edit's anchor occurs once, and each
  named case asserts the exact property the edit breaks:
  - `standing = [] and …` breaks the identity and contents case;
  - the `0.0` default breaks `built_966`'s "not built yet";
  - `elif False` breaks the not-installed case;
  - `if False` breaks the refusal message case and the Task 3 trigger.

  I also ran a mutant that is **not** in the manifest by hand, on a scratch copy outside the repository: the Other
  list's `not DATED.match(n)` clause removed, so dated pages are listed twice. The case set killed it (result below).
- **Regressions against master's index.**
  - `/latest` (`latest_target`, `latest_of`) is untouched.
  - The old `<p>` transcripts paragraph is removed, and its guard moved verbatim into `installed`.
  - The old empty-state text "No explainers yet" changed, and its one case was updated.
  - With no registration (an install without `explainer-pages.json`), `REGENERABLE` is empty. The block is then
    omitted, and every undated page goes to the Other list. That is a sensible degradation and no worse than master.

## Findings

| # | Severity | Where | Failure scenario | Fix | Caused by r1 fold? |
|---|---|---|---|---|---|
| I1 | Info | `scripts/explainer-serve.py` `_runner_tables` (the `if DATED.match(key)` refusal) | Someone adds a dated key to `REGENERABLE` in `scripts/regen-pages.py`. Nothing in regen-pages' own suite objects. The next server `start` refuses the WHOLE registration (rc 2), and a server already running keeps its old tables until restart. This is loud, not silent, so it does not violate FAILS IF. | None required. Optionally, a case in regen-pages' suite that no key matches `^\d{4}-\d{2}-\d{2}-` would move the failure to the edit. | Yes: the refusal is the fold's (R1-CX-M1). This is a consequence, not a defect. |
| I2 | Info | `index_html`, `mtimes.get(f"{key}.html")` | A registered page whose file exists in the served root but that `classify` does not call "live" (an alias or a refused symlink chain) is not in `listed`. It reads "not built yet" although a file is there, and its link goes wherever the server sends that name. This is the same rule master's index used (it never listed such a file), so it is not a regression. | None. The I5 bound in the docstring already covers the near case (a different served root). | No |

No BLOCKER, High, Medium or Low. Both FAILS IF clauses hold:
- every `REGENERABLE` key is in the block, with transcripts present in every registered state;
- a dated name cannot enter the block, because registration refuses it.

Each clause is pinned by a case that goes red against a broken variant.

Hand mutant (the Other list loses `not DATED.match`), run on a scratch copy outside the repository: **569/571, rc=1**.
It went red on exactly two cases, `966: the Standing block holds EVERY registered page …` and `966 identity: …`,
because their expected Other lists are literals that hold no dated page. The case set kills this mutant even though
it has no manifest entry.

VERDICT: CONVERGED
