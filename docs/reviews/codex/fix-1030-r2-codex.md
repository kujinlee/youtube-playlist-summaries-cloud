<!-- codex-review: model=gpt-6.1-terra -->

**CX-1 — MAJOR — [scripts/goal-tree.py:4875](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-1030-agenda-one-snapshot/scripts/goal-tree.py:4875), `_agenda_body_lines` and `agenda_html`.** For the exact snapshot `{"agenda": null, "agenda_history": ""}`, the earlier-agendas list is malformed, but `agenda_lines` and `agenda_view_lines` return only `AGENDA — none recorded`; `agenda_html` also omits the earlier-agendas warning. With `agenda: {"malformed": "torn"}` and the same history, they report the current agenda failure but still omit the history failure. Each output should say that earlier agendas were not read independently of the current agenda’s state. I reproduced both inputs by importing the module and calling the three renderers.

**CX-2 — MINOR — [scripts/goal-tree.py:6469](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-1030-agenda-one-snapshot/scripts/goal-tree.py:6469), `main` exclusivity guard.** `--agenda --suite-stop /tmp/goal-review.X92qND/stop` passes the guard even though `--suite-stop` is documented for `--self-test` only. `--agenda --out /tmp/goal-review.X92qND/out` also passes it. In an imported `main`, I replaced `main_checkout` with a harmless marker stand-in: both inputs reached it and printed `MAIN CHECKOUT READ` before returning 2 for the stand-in’s unrelated failure. The requested refusal should happen before that call. The existing exclusivity test covers modes but neither flag.

## Held

- The required complete run, `HOME=<temporary folder> python3 scripts/goal-tree.py --self-test`, passed **1097/1097**, exit 0.
- Direct renderer probes distinguished an absent agenda, explicit null, and a malformed current agenda. The history combination in CX-1 remains a hole.
- The page’s head selection uses the live reading when present and the newest logged reading otherwise; its `tree_numbers` map is constructed on a copied head in `render_page`. The existing tests exercise differing goal sets and ordering.
- The changed status line in `check-plan-progress.py` retains its original first-line text; the added line follows it.

## Not checked

I did not complete the requested exhaustive cross-product of live and logged readings, goal renames and anchor destinations, all source failures, or every help and comment claim. I did not run the individual manifest mutations on copies, so their attribution to named cases is unverified. I also did not finish checking every repository consumer of the changed output. `docs/backlog.md` in this worktree returned no matches for `1030` or `1032`, so I could not read those two rows there.

## Loosening answers
LOOSENING-CHECK e7afe24ee241: not a loosening
LOOSENING-CHECK 48bac9ada42e: not a loosening
LOOSENING-CHECK 1b44b224eed6: not a loosening
LOOSENING-CHECK 0ab476c60434: not a loosening
LOOSENING-CHECK 45cea1cdaaf2: not a loosening
VERDICT: NOT CONVERGED
