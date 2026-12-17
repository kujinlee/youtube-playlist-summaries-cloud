# Round 1 — `status-s2a-ask` (backlog #471 slice S2a) — coordinator — fold

```yaml
round: 1
subject: status-s2a-ask
fixes_nontrivial: true
halves:
  codex: ran
  claude: ran
findings:
  - id: R1-CX-H1
    severity: high
    aim: deliverable
    fix_induced: false
    component: ask-answer-protocol
    disposition: fixed
  - id: R1-CL-M2
    severity: major
    aim: deliverable
    fix_induced: false
    component: ask-answer-protocol
    disposition: fixed
  - id: R1-CX-M1
    severity: major
    aim: deliverable
    fix_induced: false
    component: gen-status-ask-page
    disposition: fixed
  - id: R1-CL-M1
    severity: major
    aim: deliverable
    fix_induced: false
    component: gen-status-ask-page
    disposition: fixed
  - id: R1-CX-M2
    severity: major
    aim: deliverable
    fix_induced: false
    component: gen-status-ask-page
    disposition: fixed
  - id: R1-CL-M3
    severity: major
    aim: instrument
    fix_induced: false
    component: gen-status-ask-page
    disposition: fixed
  - id: R1-CL-m1
    severity: minor
    aim: deliverable
    fix_induced: false
    component: ask-answer-protocol
    disposition: fixed
  - id: R1-CL-m2
    severity: minor
    aim: deliverable
    fix_induced: false
    component: gen-status-ask-page
    disposition: fixed
  - id: R1-CL-i1
    severity: info
    aim: instrument
    fix_induced: false
    component: gen-status-ask-page
    disposition: fixed
  - id: R1-CL-i2
    severity: info
    aim: instrument
    fix_induced: false
    component: sweep-costs
    disposition: fixed
```

All ten findings were confirmed by reading the code before folding, and none was caused by an earlier fix. The ask
`docs/asks/2026-12-17-backlog-status-facet.md` is not merged yet, so its "How to answer" section was regenerated
from `ask_text`. Everything above that section is byte-identical, which was checked by regenerating and comparing.
After the merge, every answer is an append.

## R1-CX-H1 = R1-CL-M2 — partial answers, and the first answer closing the whole ask

Answers now collect under `## Answers so far` (`backlog_status.PROGRESS`). That heading is not the ask store's closing
line, so the ask stays open. One line per answer, in four shapes: `- backlog #N: <value>`, `- backlog #N: item <g>`,
`- backlog #N: <value>; item <g>` and `- backlog #N: other <words>`, plus `- word map: <choice>`. `read_answers`
merges per field. It refuses only when one field is answered twice with different values, and an identical repeat
counts as one answer. `apply` writes a row only once its answer is complete. Otherwise it reports `waiting, no
value/item yet` (never an error). A row this ask already decided is reported `applied earlier`. The exact
`## Answer` is appended only after the last row, or when the owner withdraws the rest. The needs-you skill gained
one line about this.

## R1-CX-M1 = R1-CL-M1 — the page could not be rebuilt after the first `--apply`

`gather` now accepts a listed row that left `pending` only when `decided` names THIS ask and the ask holds its
value. The page draws that row as "Applied from this ask", in its own last group. Every other departure is still
refused (case `_left`, and a row another ask decided, in case `_applied`). An applied row missing from the file is
refused too.

## R1-CX-M2 = R1-CL-m2 — word-map and ✎ Other… answers had no way into the ask

The word-map card reads `answers.word_map`. An Other answer is drawn as `other: <words>` on its card, with a note
that the row stays pending. `apply` never writes an Other answer.

## R1-CL-m1 — two readers of one boundary

The new `_answer_lines` calls `check-ask-store.answer_line` and `fenced_lines` rather than re-implementing them.
`## Answer ` with a trailing space now reads its answers, and a fenced `## Answer` is no boundary (case
`_one_boundary`).

## R1-CL-M3 — seven surviving mutants

The fixture gained row 6 (pending, no reason now) and row 7 (an item row with a recorded severity). A new case reads
each card's status cell, Item text, today's reading, Item options, recorded severity and the header's answered
count. All eight of the reviewer's mutants are now killed, rerun with their own harness on a copy. Seven entered the
manifest, joined by four for the fold's own logic. The other one, "item answer not drawn", was already covered. That
makes gen-status-ask-page 8 → 19 entries; locally 19/19 were killed, each by the case it names. backlog_status went
67 → 76: four entries re-anchored and nine added. The full sweep was REFUSED locally (13.7 min against the 10-min
budget), so I hand-applied the 11 new or re-anchored entries plus one existing entry whose case changed. All 12 were
killed by their named cases. The full sweep runs in CI. Pins in `expected_mutations.py` equal the manifests.
`check-plan-code --anchors` resolves every anchor.

## R1-CL-i1, R1-CL-i2

The page was rebuilt after the content commit and committed separately, so its stamp names a commit. The
`sweep-growth.jsonl` row's reason was rewritten to the true counts and the 0.89 s median; its 129 s still covers the
measured 128.9 s growth.

## The two LOOSENING-CHECK lines (4c98b3f0a14b, 62bc8c1c158e)

Both point to `backlog_status.py`'s case-count guard, `if ok + fail != 64` (now 67), and its `[DRIFT]` print.
Commit `b0e0d9f2f` raised 64 → 65 on purpose for its one new case, `_quoted_refs`. The guard still refuses any count
other than the declared one. These are intended new counts, so they were NOT reverted. This fold raises the count
to 67 for two new cases.

## Simulation (scratch copy)

Visit 1 answered five item rows with a status only. Visit 2 added their severities plus three plain rows. Visit 3
answered the remaining 84 and appended `## Answer`. Each visit was a pure append (`f1_problems` against the previous
bytes). Apply reported 5 waiting, then 8 applied, then 84 applied plus 8 applied earlier. The page rebuilt every
time with 92 cards. `goal-tree.py --snapshot --print` listed the ask under NEEDS YOU after visits 1 and 2, and not
after visit 3.
