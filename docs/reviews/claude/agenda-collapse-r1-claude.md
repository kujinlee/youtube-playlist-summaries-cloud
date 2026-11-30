Reviewed head: 0cb75cc7c5b8d77da78d5f724d303c47d206ba28

# PR #669 (branch `agenda-history-collapsed`): review r1, the Claude half

**Subject:** head `0cb75cc7c5b8d77da78d5f724d303c47d206ba28`, diff `origin/master...HEAD` (fork point `c9be0fe0`).
**What it changes:** `agenda_html` in `scripts/goal-tree.py` now wraps the earlier-agenda history in ONE closed
`<details class="fold agenda-hist-all">` titled "Earlier agendas (N), newest first". Each history row is still its
own `details.fold.agenda-hist` inside it. The PR also adds two CSS rules, strengthens one self-test case, adds one
mutation, re-binds one mutation, moves the pin from 582 to 583 and adds one sweep-growth row.
**Mandate:** an adversarial review. I tried to refute each claim below. All mutation work was done in a
`git archive HEAD` copy under the scratch directory, never in the worktree.

## What I tried to refute, and what happened

| Claim | How I tested it | Result |
|---|---|---|
| The wrapper opens once and closes once, starts closed, encloses every row, and is absent when there is no history | I read `scripts/goal-tree.py:3220-3229`. The opener and the `</details>` are both inside `if hist:`, and the loop sits between them. The opener has no `open` attribute. | Holds |
| `<details>` tags are balanced for 0, 1 and many entries | With 0 entries nothing is emitted. With N entries there is 1 + N openers and N + 1 closers. `page_markup.require_subset` also refuses an unbalanced page when it is written. I proved that by duplicating the closer (ad-hoc mutant below): the subset check raised `OutsideSubset: </details> while <section> is open`. | Holds |
| The strengthened case (`goal-tree.py:7532-7540`) goes red if the wrapper is dropped | Two mutants. (1) The manifest mutant drops the closer. (2) An ad-hoc mutant puts back the old `<h3>` in place of the opener. | Both red, on this case by name |
| …if the wrapper is left open | Two ad-hoc mutants: `<details open class=…>` and `<details class=… open>`. | Both red, on this case by name. The exact-string `.count(...) == 1` catches the second form. |
| …if the wrapper is closed early | Ad-hoc mutant: the wrapper closes after the first row, so later rows sit outside it. | Red, on this case by name (the `rfind("</details></details>")` ordering clause) |
| …if the count in the title is wrong | Ad-hoc mutant: `len(hist)+1`. | Red, on this case by name |
| The wrapper is absent with no history | Ad-hoc mutant: `if True:`. | Red, on "an agenda with no change-if draws every step…". Its `"earlier agendas" in _ah0.lower()` clause witnesses the absence. |
| The new mutation is killed | "earlier agendas drawn without the one collapsed title (owner 11-30)", applied by hand. | Killed: rc=1, its `expect` case failed |
| The re-bound mutation is killed | "the page omits the earlier agendas (backlog #499, slice 2)", applied by hand. | Killed: rc=1, its `expect` case failed. The `main … --page` integration case also failed. |
| Each anchor is unique | I resolved every edit anchor in every `scripts/mutations/*.json` against its file at HEAD. | 7059 edits, 0 with a count other than 1 |
| The pin equals the manifest count | Entries in `goal-tree.json` whose `file` is `scripts/goal-tree.py`, compared with `EXPECTED_MUTATIONS["scripts/goal-tree.py"]`. | 583 and 583 |
| The sweep-growth row is a faithful count | `python3 scripts/check-sweep-growth.py --base origin/master` reported growth of 1.8 s, which is 1 mutation × the `mutation` price of 1.797 s in `scripts/sweep-costs.json`. The allowance is 2 s from the 1 added row, so the row rounds 1.8 s up. | Faithful (rc=0) |
| Nothing else reads the old `<h3>Earlier agendas` | `grep -rn 'Earlier agendas\|agenda-hist'` over the repository, excluding `goal-tree.py`. | No other consumer |
| The CSS does not misstyle the nested rows | `details.fold summary` (`:3580`) still applies to the inner rows. The new `>summary` rule (`:3584`) applies only to the wrapper's own title, and `>details.agenda-hist` (`:3585`) only indents the direct children. | Holds |

`python3 scripts/goal-tree.py --self-test`: rc=0, 656/656 cases passed.

## Findings

**L1 (Low): the re-bound "omit" mutation is anchored on a comment.**
- Where: `scripts/mutations/goal-tree.json`, entry "the page omits the earlier agendas (backlog #499, slice 2)". Its
  anchor is `"    if hist:\n        # owner 11-30"`, which matches `scripts/goal-tree.py:3220-3221`.
- Failure scenario: someone rewords or deletes the `# owner 11-30` comment, which is a pure prose edit, and the mutation
  unbinds.
- Why it is only Low: an unbound anchor fails loudly in the sweep (`check-plan-code.py`), so this costs one re-bind and
  hides nothing.
- Possible fix: a code-only anchor, for example `"    if hist:\n        # owner 11-30"` → `"    if hist:\n"` plus the
  opener line, or the opener alone written as `parts.append(f'<details class="fold agenda-hist-all"`. That string is
  unique once the `parts.append(f'` prefix is included; without the prefix it also appears in the test case.

**L2 (Low, informational): the named case does not assert balance.**
- Where: `scripts/goal-tree.py:7532-7540`.
- Failure scenario: a duplicated closer passes this case. It is caught only when `page_markup.require_subset` raises
  inside the `main … --page` integration case, and that raise takes the self-test down rather than failing a case by
  name (rc=1, a traceback, no `[FAIL]` line).
- Why it is only Low: the defect is still refused, both by the suite and by every real page write. Nothing ships
  unbalanced. If a named failure matters, one more clause would do it:
  `_ah.count("<details") == _ah.count("</details>")`.

There are no Blocking, High or Medium findings.

VERDICT: CONVERGED
