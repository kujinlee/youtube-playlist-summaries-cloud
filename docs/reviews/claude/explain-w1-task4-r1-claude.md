Reviewed head: 0e8e5da94ffee7c542d990c25deaaea68aeca9f6

# Explain wave 1, plan Task 4, review round 1 — Claude half (adversarial)

Subject: PR #670, branch `explain-w1-s3-task4`, plan Task 4 "The server's suite writes its own registration"
(slice S3, backlog #762). The change is `git diff origin/master...HEAD`: `scripts/explainer-serve.py` (suite only)
and `scripts/mutations/explainer-serve.json` (two `expect` re-binds).

Read: the plan's Global Constraints, Footer, Task 3 and Task 4; the spec §5 *Server self-test*; the whole diff;
`register_pages`, `_runner_tables`, `start`, `_registration_cases._kept`, `_as_script`, the `#631` `_cli` helper,
`regen-pages.py`'s tables and its "real page table" case, `check-retired-references.py`'s page-table cases.

## What was run (every command in a COPY under the scratch dir, never in the worktree)

| Check | Where | Result |
|---|---|---|
| `explainer-serve.py --self-test` | this worktree, HEAD | rc 0, `417/417 passed` |
| `regen-pages.py --self-test` | this worktree, HEAD | rc 0, `128/128 self-test cases passed` |
| Behaviour 1: server suite in a `wave1_tree` (Task 1's `check-explain-wave1.wave1_tree`, over a `git archive HEAD` copy) | the tree holds `ask_answerer.py`, `brief-compose.py`, `explainer-serve.py`, `fixture_git.py`, `page_chrome.py`, `page_markup.py` — no runner, no generator | rc 1, `415/417`; the only reds are `...and its archive record is a real, tracked file that says it is ARCHIVED` and `...and the archive it redirects to is a real, tracked file that says it is ARCHIVED` (the two Task 9 re-homes), each a `FileNotFoundError` caught by the runner; no `Traceback` in the output. **Holds.** |
| Behaviour 2: `scripts/explainer-pages.json` renamed away | `git archive HEAD` copy | rc 0, `417/417`. **Holds.** |
| Behaviour 2, harder: `scripts/explainer-pages.json` = `not json` | same copy | rc 1, `406/417` — 11 `#631` lifecycle cases red. See L1. |
| Behaviour 3 | `regen-pages.py --self-test` | the case `the real page table is the runner's own REGENERABLE: the four live pages, the retired dashboard absent` passes. **Holds** for REGENERABLE; see H1 for the other two tables. |
| Count 418 → 417 | the diff; Task 3's head `fec86e6f` reports `413/418` in my control below, HEAD `417/417` | exactly one `case(` removed (`the regenerable pages are the four live ones`); `#389`, `15.15`, the two `#497` cases and 5.4 are reworded or re-pointed, not removed. The FAILS IF bound ("fell by more than the two moved assertions") holds. |
| Mutation `backlog #497: the goal tree's 60 s rebuild bound is ignored`, by hand in a `git archive HEAD` copy, reds read with `check-plan-code.parse_fail_names` | copy | rc 1, `414/417`; reds include its `expect` `backlog #497: a page with a registered bound of its own is rebuilt within it, not the 300 s default`. **Dies by the named case.** |
| Mutation `backlog #497: the timeout reply names the default, not the bound it waited`, same way | copy | rc 1, `416/417`; the one red is its `expect` `…and a bounded page's timeout names the 45 s it actually waited`. **Dies by the named case.** |
| Real-table control (H1): the same three edits to `regen-pages.py` applied at HEAD and at Task 3's head `fec86e6f` | two copies | HEAD: `regen-pages.py --self-test` 128/128, `check-retired-references.py` rc 0, `register_pages()` accepts it. `fec86e6f`: server suite `413/418`, five reds. |

Not run: the full `check-plan-code.py --mutate . --only scripts/explainer-serve.py` sweep (184 entries; over the
~270 s per-command bound). Every anchor of the manifest occurs exactly once in HEAD's file (checked by a script).

## Findings

### H1 — High — the real `PAGE_SOURCES` / `REGEN_TIMEOUTS` are no longer checked by ANY suite (a gate loosened)

`scripts/explainer-serve.py`, `_self_test_body` — the cases `⭐ every regenerable page declares where it is built
FROM`, `...and every declared source is a real file in the repo, or a DIR_SOURCES directory`, `an EMPTY source list
is exactly the STALE_EXEMPT set, each with a reason`, and the `#497` pair; `scripts/regen-pages.py`, the comment
above `PAGE_SOURCES` and the case `the real page table is the runner's own REGENERABLE: …`.

Before this change the server's suite registered this checkout's runner (Task 3's interim `register_pages()` at the
top of the suite), so these cases asserted the REAL tables. Now they assert `_SUITE_TABLE` / `_SUITE_SOURCES` /
`_SUITE_TIMEOUTS`, which the same file writes so that they hold — `_SUITE_SOURCES` is keyed exactly as
`_SUITE_TABLE` and `_fixture_registration` writes every source, so the first two can go red only if the fixture
literal itself is edited. `regen-pages.py`'s suite asserts only `sorted(regenerable())` and `"dashboard"`'s absence.
`register_pages` refuses a `PAGE_SOURCES` key outside `REGENERABLE` but never a `REGENERABLE` key with NO sources, a
source that does not exist, or a missing bound.

**Measured failure scenario.** In a copy, edit `regen-pages.py`: `"goals"` → `["docs/no-such-file.md"]`; delete the
`"features"` entry of `PAGE_SOURCES`; `REGEN_TIMEOUTS = {}` (the backlog #497 60 s bound gone).
- At HEAD: `regen-pages.py --self-test` 128/128 rc 0; `check-retired-references.py` rc 0; `register_pages()`
  returns `regen-pages.py` with `PAGE_SOURCES` keys `['backlog-table', 'goal-tree', 'goals']` and `REGEN_TIMEOUTS {}`.
  The server's suite cannot see it at all. Every gate is green; in production `/_stale` silently stops covering the
  features page, names a source that never exists for `goals`, and a goal-tree Refresh waits 300 s, not 60.
- At `fec86e6f` (Task 3's head), the same edit: server suite rc 1, `413/418`, red on `⭐ every regenerable page
  declares where it is built FROM`, `...and every declared source is a real file in the repo…`, `the goal tree's
  rebuild is bounded by its own 60 s…`, `…and a goal-tree timeout names the 60 s…`, and the `review r2 X2` case.

So five reds become zero: a check lost, not moved. The plan named only TWO real-table assertions to move (the four
keys and `dashboard`'s absence); its list was incomplete, and Global Constraints ("A cut removes no feature") plus
Task 4 behaviour 3 ("The real table is still asserted") state the intent this misses. The `regen-pages.py` comment
`KEYED BY THE SAME KEYS AS REGENERABLE, AND THAT IS CHECKED (_stale_sources_covered in the server's self-test)` is
now false in substance (and `_stale_sources_covered` exists nowhere, on master either).

**Smallest fix, in the suite that owns the table, within the plan's intent and its "count does not change" pin:**
widen the existing `regen-pages.py` case `the real page table is the runner's own REGENERABLE: …` (no new case, so
`regen-pages`' 128 stays) to also assert, over `SCRIPTS.parent`: `sorted(PAGE_SOURCES) == sorted(REGENERABLE)`;
`_server().unwatchable(PAGE_SOURCES, SCRIPTS.parent) == []`; the empty-source keys equal
`sorted(_server().STALE_EXEMPT)`; and `REGEN_TIMEOUTS == {"goal-tree": 60}` (the value the server suite pinned
before). Rename the case so it says it covers all three tables, add a `regen-pages.json` mutation per clause
(e.g. drop a `PAGE_SOURCES` entry; `REGEN_TIMEOUTS = {}`) that the case kills, and correct the comment to name this
case. It edits `regen-pages.py`'s suite beyond Task 4's Files line (which allows only a rename), so the fold should
record it as a divergence; it is the reading of behaviour 3 the plan intended, not a change of goal.

### L1 — Low — 11 lifecycle cases still depend on the INSTALL's registration, through a subprocess `start`

`scripts/explainer-serve.py`, the `#631` block: `_SELF = str(SCRIPT_FILE)` and `_cli(port, root, *args)` run the
real script as a child; its `start` calls the unswapped `register_pages()` over the install's `scripts/`. Behaviour 2
holds only for an ABSENT registration. With `scripts/explainer-pages.json` = `not json` (or naming a runner that is
not installed) the suite is `406/417`: `#631 control: OUR server is recognised…`, `#631 r2 Y4 two concurrent
starts…`, `#631 r1 X6 one root on two ports…` and eight more go red, none of them about pages. No case reads the
real TABLES — the in-process path is swapped (divergence 1) — but "no case reads the real registration" is not
literally true. Scenario: a user's install carrying the registration file without its runner fails eleven
lifecycle cases with a misleading cause. Fix if wanted: running those children from a scripts directory of their
own would change what `#631` measures (identity by `SCRIPT_FILE`), so a stated bound in the comment at `_as_script`
is enough.

### L2 — Low — the re-homed coverage cases keep names that read as claims about the install

`⭐ every regenerable page declares where it is built FROM` and `...and every declared source is a real file in the
repo` now speak of the suite's four invented pages. Rename them (e.g. "the REGISTERED table: …") so a reader of a
green suite does not take them as H1's missing check. Cosmetic once H1 is fixed.

## Rulings on the implementer's four divergences

1. **`_as_script` swaps `register_pages` — SOUND.** The swap is the first statement inside the `try`, `real` is
   captured before it, and the `finally` restores all four globals in one assignment, so a raise in any command
   restores it. `start` resolves `register_pages` as a module global at call time, so the swap is what it calls;
   the lambda re-registers the suite's own directory (clear + update of the same dict objects every case holds).
   With the install's registration corrupted, no in-process case went red (the 11 reds are all the subprocess
   `_cli` children — L1). A case cannot see the real registration in-process.
2. **The #627 footer case and 5.4 re-homed — SOUND, and required.** `#627`'s "generated" label is decided by
   `REGENERABLE` membership (the helper at the `A page a generator in REGENERABLE writes` docstring), so `/goals`
   is no longer generated once the suite registers its own table; `fixture-one` is. 5.4 needs a repository holding
   `docs/asks` (absent from a `wave1_tree`); the fixture repo holds it, and `docs` is still a real directory there,
   so the `(["docs"], [])` contrast is not vacuous. Both fall under the plan's "every case that read REGENERABLE …
   reads the tables registered from that directory".
3. **`"work-lines" not in REGENERABLE` dropped — SOUND.** `regen-pages.py`'s case pins `sorted(regenerable())` to
   exactly the four live keys, which implies `work-lines`' absence. The other dropped clause, `"dashboard" not in
   PAGE_SOURCES`, is still guarded: `register_pages` refuses a `PAGE_SOURCES` key outside `REGENERABLE`, and
   `check-retired-references.py` (CI) refuses a `dashboard` key in any `PAGE_SOURCES` table (its `15.8` cases).
4. **The real `PAGE_SOURCES` coverage runs over the fixture only — DEFECT (H1).** A lost check, measured: five reds
   at Task 3's head, zero at this head, for the same edit to the real table. Smallest fix and its fit with the plan:
   H1 above.

VERDICT: NOT CONVERGED
