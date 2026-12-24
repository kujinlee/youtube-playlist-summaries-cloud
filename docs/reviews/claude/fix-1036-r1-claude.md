Reviewed head: 3ab4daf3f06f366d04a46956e9e43e635ea17aeb

Round 1, Claude half, backlog #1036. Scope: `d91cb2971..3ab4daf3f`, the one-pass task reader in `scripts/goal-tree.py`,
its cases and its mutations. The self-test ran: 1071 of 1071 cases passed.

## Findings

No subject on `origin/master` (1,992 read) shows any of these. Nothing raises or hangs.

### CL-1 — MINOR — a range with an unreadable high end has two answers, and no text states either

- **Where:** `scripts/goal-tree.py:2899` (`_ids_at` and its docstring) and the bounds comment at `:2885`.
- **Input and result:**

| Subject tail | Names | Why the high end is not an id |
|---|---|---|
| `Tasks 12-9B` | 12 | glued to a letter |
| `Tasks 1-3rd` | 1 | glued to letters |
| `Tasks 3-2026-12-23` | 3 | it is a date |
| `Tasks 1-12026` | nothing | five digits |
| `Tasks 5b-12026` | nothing | five digits |
| `Tasks 12-12026B` | 12 | five digits and glued |

- **What is wrong:**
  - The docstring says a refused range names nothing, "not its two endpoints, which would be a guess". The first three
    rows name an endpoint of a range the reader could not read.
  - The docstring also says "A dash beside a lettered id (`5b-5c`) names the two ids". `Tasks 5b-12026` names neither,
    though `Tasks 5b, 12026` names `5b`.
  - The bounds comment and the plan say only that the list "ends" at such a number. They do not say what happens to the
    low end already read.
- **It is also not pinned.** I made a glued or dated high end name nothing (`if dash and not hi: break`). All 30 cases of
  `_plan_landed_cases` stayed green. So the deliberate choice `Tasks 12-9B` names 12 can be reversed unseen.
- **Proposed fix:** choose one answer for every unreadable high end, state it in the docstring, and add `Tasks 12-9B` and
  `Tasks 3-2026-12-23` to the second-dash case. Naming nothing agrees with the docstring's own reason. If the present
  split is kept, one sentence stating it and the same two inputs are enough.

### CL-2 — MINOR — the property case cannot see the word edge fail for an underscore, an accented letter or a non-ASCII digit

- **Where:** `scripts/goal-tree.py:11235` (`_generated_task_tails`). The only characters it generates beyond digits are
  ASCII letters, space, comma, slash and the two dashes. The word-edge case has no such input either.
- **Survivors**, each leaving all 30 cases green and breaking the claimed property or a deliberate choice:

| Break in `TASK_ID` | Input | Now | Broken reader |
|---|---|---|---|
| `(?!\w)` to `(?![0-9A-Za-z_])` | `Task 5é x` | nothing | `5` |
| `(?!\w)` to `(?![^\W_])` | `Tasks 5_1` | nothing | `5` |
| `([0-9]+)` to `(\d+)` | `Task ５` (full-width) | nothing | `５` |

- **Why it matters:** "underscores and accented letters are part of a word" is a stated choice with no case behind it. The
  oracle would catch the first two; the generator never gives it the chance.
- **Proposed fix:** add `_` and `é` as separators in the generator (and update its count, 20,720), or add the three
  inputs to the word-edge case. One mutation for the edge class.

### CL-3 — NIT — an accent written as a separate mark is not part of the word

- **Where:** `scripts/goal-tree.py:2892`, `(?!\w)`.
- **Input:** `Task 5e` followed by U+0301 (a decomposed `5é`). It names `5e`. The composed form names nothing.
- **What should happen:** by the stated choice, nothing. Python's `\w` does not match a combining mark, and the oracle
  uses `isalnum()`, which agrees with it, so the property case could not report this.
- **Proposed fix:** none in code. If the choice is written down, say "a letter Python counts as a word character".

### CL-4 — NIT — other breaks of the reader that no case catches

Each leaves `_plan_landed_cases` and `_plan_clause_cases` green. The old suite had the same inputs missing, so this is
not lost coverage.

| Break | Input whose answer changes |
|---|---|
| no spaces allowed around a dash | `Tasks 1 - 3`: 1, 2, 3 becomes 1 |
| `MAX_SPAN` 20 to 5, 21 or 28 | `Tasks 1-12` becomes nothing at 5 |
| a plain `&` no longer joins (only `, &` is cased) | `Tasks 3 & 4` becomes 3 |
| the high end's date check dropped | `Tasks 2020-2026-12-23` becomes 2020 to 2026 |
| repeats kept | `Task 5, Task 5` becomes 5, 5 |
| `\b` before `Task` dropped | `SubTask 5` names 5 |
| an em dash opens a range | `Tasks 1—3` names 1, 2, 3 |

**Proposed fix:** add the `MAX_SPAN` edge (`Tasks 1-21` read, `Tasks 1-22` not), `Tasks 1 - 3` and `Tasks 3 & 4` to the
lists-and-ranges case. The rest can stay.

## Held

- **Same answers on master:** old and new readers agree on all 1,992 subjects of `git log origin/master`; 112 name an id.
- **Never raises:** 400,000 random tails over 25 tokens, including combining marks and an Arabic digit, raised 0 times.
- **Whole token or inside a range:** the same tails gave 0 ids outside the property, judged by a second oracle of mine.
  "Whole token" means a run of `\w`: `Task 1.5` names 1 and `Task 3-way merge` names 3, as the old reader did.
- **Speed:** 12 subjects of about 100,000 characters (long digits, long spaces, long lists, many `Task` words) took at
  most 0.14 s each.
- **The deliberate choices behave as described:** `Task 5B` names nothing, `Tasks 1-3-5` names 1 to 3, four digits are
  read and five are not.
- **The oracle is independent.** It splits the subject by character and uses none of the reader's patterns. It cannot
  see an id that is missing, or a range wider than `MAX_SPAN`; other cases cover both.
- **The old reader is red** on the four new cases that describe changed behaviour, and green on the real-shapes case.
- **Mutations:** 29 manifest entries anchor in the reader's block, all 17 new ones among them. Each anchor is unique, and
  each `expect` matches exactly one failing case. No duplicate names among 1,075 entries. `--anchors .` passes.
- **The two retired mutations lose nothing.** The singular id has no pattern of its own now. The date mark's input,
  `Tasks 2026-12-23 5 fixes`, is still in the date case.
- **`TASK_SHAPES`:** all 22 subjects are on `origin/master`, and they cover every shape I could classify there but
  one: a lone id lettered `c`, the same rule as `5b`.
- **The sweep row and the pin comment add up:** 4 + 3 + 7 + 1 + 2 = 17 added, 2 retired, 1060 to 1075, 193 s.
- **No unused name is left:** `TASK_LIST`, `TASK_DATE`, `TASK_RANGE` and `_expand_range` are gone with no caller.

## Not checked

- No `--mutate` run. The kill check ran `_plan_landed_cases` only, not all 1,071 cases per mutation.
- The per-mutation price of 12.9 s in the sweep row was not re-derived.
- `check-plan-code.py --self-test`, the other gates and CI were not run.
- The Codex half's files appeared in this worktree during the review. I did not open them.

VERDICT: CONVERGED
