# Backlog #1036 (the one-pass task reader): round 1 ruling and fold (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: fix-1036
halves:
  codex: ran
  claude: ran
findings:
  - {id: CL-1, severity: Low, aim: deliverable, fix_induced: false, component: plan-landed, disposition: fixed, summary: "a range whose high end cannot be read names its low end or nothing, by the reason it is unreadable, and the docstring says otherwise"}
  - {id: CL-2, severity: Low, aim: deliverable, fix_induced: false, component: plan-landed, disposition: fixed, summary: "the property case generates no underscore, accented letter or non-ASCII digit, so three breaks of the word edge survive"}
  - {id: CL-3, severity: Low, aim: deliverable, fix_induced: false, component: plan-landed, disposition: fixed, summary: "an accent written as a combining mark is not part of the word, so its id is read (the same finding as CX-1)"}
  - {id: CL-4, severity: Low, aim: deliverable, fix_induced: false, component: plan-landed, disposition: fixed, summary: "MAX_SPAN's exact value is pinned by no case; the em dash is CX-2's; the other listed breaks are declined"}
  - {id: CX-1, severity: Low, aim: deliverable, fix_induced: false, component: plan-landed, disposition: fixed, summary: "a combining accent after an id is cut off and the id is read"}
  - {id: CX-2, severity: Low, aim: deliverable, fix_induced: false, component: plan-landed, disposition: fixed, summary: "no case holds a separator the reader must stop at, so an em dash could join a list unseen"}
```

Reviewed head: 3ab4daf3f06f366d04a46956e9e43e635ea17aeb (both halves). Folded at 867f405cc (code, cases, mutations, the
sweep-growth row, the plan note); the decision-log row and this file are in the commit after it.

Claude: CONVERGED, 2 minor, 2 nit. Codex: NOT CONVERGED, 2 minor. The block uses the log's words: minor and nit are Low.

**These could have been filed.** The architecture review's stop condition files a grammar finding that no subject on
`origin/master` shows, and none of these is shown there. They were folded because one sentence in the docstring was
false (CL-1) and each fix is small.

| Finding | Ruling | What changed | Evidence |
|---|---|---|---|
| CL-1 minor: two answers for an unreadable high end | FIX, one rule | A range whose high end cannot be read (too many digits, glued to more letters, or the start of a date) names nothing and ends the list; the ids before it stay. The digit limit moved into the one id pattern, so the separate length check is gone and the rule is one `if`. A dash with no number after it still opens no range. | Before: `Tasks 12-9B` named 12, `Tasks 1-3rd` 1, `Tasks 3-2026-12-23` 3. Now nothing. `Tasks 2, 1-12026` names 2. Case `r1 CL-1`, nine inputs. |
| CL-3 = CX-1: a combining mark | FIX | `_id_at` refuses an id followed by any Unicode mark, at either end of a range. | Before: `Task 5e` + U+0301 named 5e. Case `r1 CL-3/CX-1`, both forms of the accent. |
| CL-2 minor: the property case is blind to the word edge | FIX | One- and two-number tails also meet `_`, `é`, a combining mark and a full-width 5. The oracle counts a mark as part of its word and refuses a non-ASCII id. 20,720 tails became 21,136. | The three breaks CL-2 names each turn it red. `_plan_landed_cases`: 0.79 s before, 0.87 s after. |
| CX-2 minor: no unsupported separator | FIX | One case: an em dash with and without spaces, a minus sign, `;`, `.`, `or`, a space alone. | An em dash added to the list separators, or to the range dash, turns it red. |
| CL-4 nit: other uncaught breaks | MAX_SPAN pinned, rest declined | `Tasks 1-21` is read, `Tasks 1-22` is not. The em dash is CX-2's. | Declined: spaces around a dash, a plain `&`, the date check at a high end alone, repeats, `SubTask`. Each is a small step in the grammar no subject shows wrong, and the old suite missed them too. |

A range that is readable but descending or too wide keeps its answer: it names nothing and the list goes on, so
`Tasks 9-3, 5` names 5. The docstring, the bounds comment and the plan note all state both halves.

## What the CL-1 rule costs

A dash used as punctuation before a word that begins with a number now drops the id before it:
`Tasks 1 and 2 – 3rd attempt` named 1 and 2, and names 1. That follows from the rule. No subject on `origin/master` has
the shape.

## Bounds that remain

- A combining mark is read as part of the word for an id only. The word `Task` and the phrase are matched as before.
- A digit with an emoji keycap mark after it names nothing, since that mark is a combining one.

## Old and new readers over master

`d91cb2971` against `867f405cc`, every subject of `git log origin/master --format=%s`, each asked with itself as the
phrase: 1,992 subjects, 112 name an id, 0 differences.

## Mutations

1075 -> 1084: 10 added, 1 retired, 4 re-bound with the same intent (the en dash, the two digit-limit entries, the
lettered id). The retired one held only the low end to the digit limit; both ends now use the one pattern, so it has no
clause left. All 38 entries that anchor in the reader were applied one by one on a copy with `_plan_landed_cases` run:
38 of 38 turned the named case red, beside a green control. The 10 new entries and three
of the re-bound ones were also run against the whole self-test, each killed by its named case. Some of those runs had one or
two more reds. The one looked at is the backlog #862 wall-clock case, which also failed once on the unmutated copy while the
machine was busy; the unmutated file passes 1075 of 1075 in this worktree.
The full `--mutate` was NOT RUN.

## Thrashing

No: this is the first round. Round 2 is the Codex half only, and the last, unless it finds a BLOCKER or a wrong answer on
a real subject of `origin/master`.
