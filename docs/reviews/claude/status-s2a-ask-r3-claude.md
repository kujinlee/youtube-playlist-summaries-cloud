Reviewed head: 69fe49614788229bd0c2ccfe549b02c4dda77d28

# Round 3 — `status-s2a-ask` (backlog #471 slice S2a) — Claude half

Stance: adversarial. All the sequences below were built on a scratch copy (`git worktree add --detach`, under
`scratchpad/s2a/copy-r3`). Each one appended to the copy's `docs/asks/2026-12-17-backlog-status-facet.md`, then ran
`backlog_status.py --apply --ask` / `gen-status-ask-page.py --ask` against the copy's record. The copy was reset
between sequences.

## Findings

### R3-CL-M1 — Major — a hand edit made after the apply is overwritten if it lands on an earlier answer (fix_induced: yes)

`scripts/backlog_status.py:792` (`applied_state`). The function does not know what was applied. It guesses from the
answer history: a row that reads ANY value this ask was ever given counts as `changed`. So an edit made after the
apply that happens to land on an earlier answer is overwritten. There are only four values, so this collision is
the common case, not a corner. The report then credits the overwrite to "a later answer line" that does not exist.
The docstring of `apply`, the ask's own "How to answer", and the coordinator record all promise the opposite:
"it never writes over an edit made to `backlog.md` after the apply".

Input: `## Answers so far` / `- backlog #822: open` / `- backlog #822: done`. `--apply` printed
`backlog #822: done`. Then the row was reopened by hand: its Status cell became `open 🟢 REOPENED by hand …`.
`--apply` was then run again, with no new answer line, and printed:

```
backlog #822: changed from open to done (a later answer line)
```

The row read `done 🟢 REOPENED by hand …` afterwards. Every later `--apply` repeats this. The page draws the same
false `changed` state ("your latest answer … is written by the next --apply").

Fix direction: record what each apply WROTE, for example as `decided[k] = {ask, value, item}`. Then `changed` means
"the row reads the last APPLIED value and the latest answer differs", and anything else means `edited`.

### R3-CL-M2 — Major — a row's Item field blocks a later status correction for good (fix_induced: yes)

`scripts/backlog_status.py:784-785,792` (`applied_state`). Status and Item are two separate fields in
`read_answers`, but `applied_state` judges them as one:

- **(i) An Item Other freezes the status.** `num in answers.item_others` returns `other` for the whole row, so a
  later status answer is never written. Input on row #13, which needs an Item:
  `- backlog #13: done; item 🟠`, then `--apply` → `backlog #13: done`. Then
  `- backlog #13: item other check with the filer` and `- backlog #13: open` were appended, and `--apply` printed
  `backlog #13: applied earlier and reads done; the latest answer is an Other, which is never applied`. The row
  stays `done`. But the latest STATUS answer is `open`, and the page's status element shows `open` while the card
  text says "Your latest answer is an Other … the row keeps done". This is reachable from the page, because the
  Item card of an applied row offers ✎ Other….
- **(ii) An item given on a row that needs none never reads `current`.** `migrate_line` leaves the Item cell alone
  unless it leads with ✅, while `has_item` makes `applied_state` compare it anyway. Input on row #822, which needs
  no Item: `- backlog #822: done; item 🟡`, then `--apply` → `backlog #822: done`. The very next `--apply`, with no
  edit in between, printed `applied earlier; the row now reads done, an edit made after the apply, so the later
  answer done is not written over it`. After appending `- backlog #822: open; item 🟡`, `--apply` again printed
  "edited", and `open` was never written.
- **(iii) The obvious recovery fails as well.** After (i) on #822 (`done`, `item other …`, `open`), appending
  `- backlog #822: item none` to clear the Other gives `edited`, because the cell's 🟠 is not in `{none}`. `open`
  is still never written.

The only escape is to append an item equal to the glyph the cell happens to show now. No instruction tells the owner
that. This breaks the r2 fold's own principle: every state an append reaches should be recoverable by an append the
owner can find. Fix direction: judge the status and the Item separately, and compare the Item only where apply wrote
it (`needs_item`).

### R3-CL-M3 — Major — deleting a listed row makes the ask's page unbuildable for good (fix_induced: no)

`scripts/gen-status-ask-page.py:116` and `:125` (`gather`). `--check` names deletion as a legitimate way out for a
pending row ("revert the edit, or delete the row"; "remove it from `pending` in this PR",
`backlog_status.py:1041`), and `apply` handles it (`backlog #17: deleted`). The page builder handles neither case:

- Delete row #17 (pending) → `gen-status-ask-page: REFUSED — backlog #17 is pending and its line is missing or
  differs from its pin` (rc 2).
- Run `--apply`, which drops #17 from `pending` → `REFUSED — backlog #17 has left the pending set or its pin moved
  since this ask was written` (rc 2).
- The same happens for a row this ask applied and that was later deleted (`:125`).

No append to the ask can clear this, and restoring the row does not either, because `pending` no longer holds it.
From then on the owner's answer surface for the other 91 rows cannot be rebuilt. Fix direction: draw a listed row
that is absent from the file as a "deleted" card, or leave it out, instead of raising.

### R3-CL-m1 — minor — an ✎ Other answer counts as "unanswered" when the ask closes (fix_induced: yes)

`scripts/backlog_status.py:830` (`closed_early` via `complete`). An ask closed with
`- backlog #822: other keep it, it regressed` raises
`⛔ CLOSED EARLY … unanswered (… backlog #822 …)`. Because Other is never complete, an owner who answers every row,
some of them with Other, can never close the ask without the alarm. `--ask --followup` then re-asks #822 in a fresh
ask that carries neither the owner's words nor a pointer to them. It also re-asks the `word map` question that was
already answered. The alarm's word "unanswered" is false for these rows.

### R3-CL-m2 — minor — the `edited` message names a "later answer" that was never given (fix_induced: yes)

`scripts/backlog_status.py:923`, `scripts/gen-status-ask-page.py:173`. Input: a single answer
`- backlog #822: done`, applied, then the row hand-edited to `open`. The output was
`… an edit made after the apply, so the later answer done is not written over it`, and the page says "your later
answer <code>done</code>". There is no later answer: `done` is the answer that was applied.

### R3-CL-m3 — minor — the Item clause of the `changed` test can be removed with no case going red (fix_induced: yes)

`scripts/backlog_status.py:792`. I changed
`if now in seen and (not has_item or now_item in seen_items):` to `if now in seen:` on the copy and ran
`backlog_status.py --self-test`: 73/73 passed, so the mutant SURVIVED. No case covers "the status reads an earlier
answer but the Item was hand-edited", and this clause is all that stands between such an edit and an overwrite.

### R3-CL-i1 — info — an answer naming a row the ask does not list is not shown on the page (fix_induced: no)

Input: `- backlog #8222: done` (a typo). `--apply` reports it as `backlog #8222: skipped, not pending`. The page's
"Lines not read" box does not list it, so an owner working from the page never learns that the line did nothing.
It is never counted as an answer: the header count reads entries only. So this is a visibility gap only.

## What held (checked, not assumed)

- Self-tests: `backlog_status.py` 73/73, `gen-status-ask-page.py` 27/27, `check-fixture-variation.py` 87/87.
  `check-plan-code.py --self-test` 678/678.
- `check-plan-code.py --anchors .`: every anchor resolves exactly once (119 manifests).
- Mutations, page: `check-plan-code --mutate . --only scripts/gen-status-ask-page.py` on the copy gave
  26/26 killed, each attributed to its named case. The `backlog_status` manifest takes more than 10 minutes locally,
  so instead I hand-ran 13 of my own mutants against the r2 clauses:
  - 12 were killed: the follow-up's still-open and complete-unapplied refusals, `current` ignoring the item,
    `reanswer_line` ignoring the item, an unknown value or item accepted, `closed_early` ignoring completeness, the
    no-item-needed report, the edited report, the changed report's item, the page's `elsewhere` branch and the
    page's changed note;
  - 1 SURVIVED: R3-CL-m3.
- Sequences that behaved as specified:
  - later-wins per field;
  - a fenced line, a malformed line and an unknown value are each NOT READ and reported;
  - an Item Other on a pending row waits, `(item other: …)`;
  - an early `## Answer` gives CLOSED EARLY;
  - `--ask --followup` wrote `docs/asks/2026-12-17-backlog-status-facet-followup.md` over the pending rows, and a
    second `--followup` was refused;
  - the follow-up's page builds (92 cards), and the original's page draws the rows as asked later.
- `check-ask-store.py --base origin/master` printed `ok — …` at the head. On the copy it also printed `ok — …`, with
  the follow-up ask committed, against `--base 69fe49614`: the original ask only grew, and the new file passes
  grammar A1.
- Page: a rebuild of the committed page into the copy differs only in the build stamp (time and commit). The
  rebuilt page's 3 inline scripts each pass `node --check`.

## Q5 and Phase 6

R3-CL-M1, R3-CL-M2, m1, m2 and m3 were caused by the r2 fold's `applied_state` / `changed` / `item_others` /
`closed_early` changes, in `ask-answer-protocol` (M1, M2, m2, m3) and `ask-closing` (m1). The r2 coordinator record
says Phase 6 arms if round 3 reports a fix-induced finding in either of its named components. I leave that
classification to the coordinator.

VERDICT: NOT CONVERGED
