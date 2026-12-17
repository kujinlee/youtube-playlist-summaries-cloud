# Round 2 — `status-s2a-ask` (backlog #471 slice S2a) — coordinator — fold

REVIEW GAP: claude — alternation

Rounds 2 and later run one half each, and round 1 ran both. Round 3 owes the Claude half.

```yaml
round: 2
subject: status-s2a-ask
fixes_nontrivial: true
halves:
  codex: ran
  claude: gap
findings:
  - id: R2-CX-H1
    severity: high
    aim: deliverable
    fix_induced: true
    component: ask-answer-protocol
    disposition: fixed
  - id: R2-CX-M1
    severity: major
    aim: deliverable
    fix_induced: true
    component: gen-status-ask-page
    disposition: fixed
  - id: R2-CX-M2
    severity: major
    aim: deliverable
    fix_induced: false
    component: ask-closing
    disposition: fixed
  - id: R2-CX-M3
    severity: major
    aim: deliverable
    fix_induced: true
    component: gen-status-ask-page
    disposition: fixed
```

The design principle for this fold: **in a store that only grows, every state the owner can reach by appending
must be recoverable by appending.** Each finding was a state that an append could reach and no append could leave.
All four were confirmed by reproducing them on a scratch copy before folding. The ask
`docs/asks/2026-12-17-backlog-status-facet.md` is still not on `origin/master`. Only its "How to answer" section was
regenerated, and every byte above that section is identical.

## R2-CX-H1 — a conflicting answer blocked the ask for good (the later line wins)

`read_answers` never raises now. Each field (status, item, word map) takes its LATER line, so a correction is just
another appended line. `apply` re-applies a row whose answer changed since the last apply, and reports it as
`changed from <old> to <new> (a later answer line)`. It never writes over an edit made to `backlog.md` after the
apply. That row is reported as `an edit made after the apply, so the later answer … is not written over it`.
A malformed line, an unknown value or item, and a fenced or indented answer-like line used to be refused. Each now
lands in `Answers.problems` and prints first as `⚠ NOT READ — … it is not read; append a corrected line`. The page
shows the same lines in a "Lines not read" box. A refusal here would be permanent, because the bad line can never be
removed. New cases: 3.2d (later wins, re-applied), 3.2e (fenced), plus a `reanswer` case.

## R2-CX-M1 — the Item card's Other was recorded against the status

The grammar gained a field-scoped `- backlog #N: item other <text>` (`Answers.item_others`). The Item card draws its
own Other. The row waits with `waiting, no item yet (item other: …)`, and apply never writes it. Cases: 3.2f, and the
page's `_item_other`.

## R2-CX-M2 — an early `## Answer` dropped unanswered rows from NEEDS YOU

The closing rule is unchanged: `## Answer` still closes the ask. `apply` on a closed ask with listed rows unanswered
prints `⛔ CLOSED EARLY — … with N listed row(s) unanswered (…)`, and the page shows an alarm. The recovery is
another append-only act: `backlog_status.py --ask --followup <ask>` writes a NEW ask under a free name
(`followup_path`) over the rows still pending. `followup_errors` refuses, with rc 2, any ask that would list a row
already asked in an open ask. Cases: 3.2g (closed), 3.2h (followup).

## R2-CX-M3 — an applied card claimed a stale status

`gather` reads the row's CURRENT status line for an applied row. `applied_state` names one of four states: current,
other, changed or edited. The card says which one it is, and it adds a "changed from" note when a later answer line
changed it. A row that a LATER ask decided is drawn as handled elsewhere. Cases: `_applied_states`, `_later` and
`_superseded`.

## Q5 — did round 1's fold cause these? (`docs/review-method.md` Q5)

| Finding | Caused by r1's fold? | Why |
|---|---|---|
| R2-CX-H1 | **yes** | r1 made answers arrive over several visits (`## Answers so far`). Its per-field merge refused a conflict, and in a store that only grows that refusal is permanent. |
| R2-CX-M1 | **yes** | r1 added `other` answers at row level, while the page offered Other on every card, the Item card included. |
| R2-CX-M2 | no | The closing rule (`## Answer` closes the ask) predates r1. r1 narrowed when the owner appends it, and did not create the early close. |
| R2-CX-M3 | **yes** | r1's fix for the page rebuild accepted any row `decided` by this ask, and read only the applied value. |

So three of the four findings are fix-induced. They fall in `ask-answer-protocol` (one) and `gen-status-ask-page`
(two). Round 1 had none, so this is not yet two consecutive fix-induced rounds. **Phase 6 is not armed.** If round 3
reports a fix-induced finding in either component, it arms.

## The 16 LOOSENING-CHECK lines — one verdict per class

| Lines | What loosened | Verdict | fix_induced | Component |
|---|---|---|---|---|
| 7936cb2e2728, c7654540ffcd | a fenced answer-like line is no longer refused | **real loosening, now reported:** each fenced or indented answer-like line is listed as NOT READ by apply and on the page. A refusal cannot be undone by an append. | true (r1) | answer-protocol |
| 66f81441f139, 8aec231563ea, 4a0fa7c40440, a141e652ed63, e80eeefd08ad | item-only and Other lines parse | intended (the R1-CX-H1 partial-answer grammar; Other is now field-scoped by R2-CX-M1) | true (r1) | answer-protocol |
| 8f568d2d7f47, cc1193171924, 06cbab16cd7d, ce618bdfa61f | repeated answers pass | intended. Since R2-CX-H1 the later line wins, and a changed repeat is reported as a correction. | true (r1) | answer-protocol |
| 4dc0684f8461 | an already-decided row is reported "applied earlier" | intended. It now reads the row's current status (R2-CX-M3). | true (r1) | closing |
| ccf145f87b63, c448eaac1a1c | a partial answer waits instead of raising | intended. The row is reported as `waiting`, and an early close is caught by CLOSED EARLY (R2-CX-M2). | true (r1) | answer-protocol |
| 4c98b3f0a14b, 62bc8c1c158e | the case-count guard accepts a new count | intended. The guard still refuses every count except the declared one, which is now 73 for six new cases. | false | page |

For the class this round adds, malformed lines and unknown values or items: they were refused, and are now NOT READ
warnings. A refusal would be permanent, as with the fenced lines.

## Mutations, pins and costs

- `backlog_status.json` went from 76 to 92 entries and `gen-status-ask-page.json` from 19 to 26. The pins in
  `expected_mutations.py` match.
- They were run on a copy (`scratchpad/s2a/copy-fold2`):
  - page: `check-plan-code --mutate --only` killed 26/26;
  - backlog_status, the 21 new or rebound entries applied by hand: 21/21 killed;
  - backlog_status, the 71 unchanged entries: 71/71 killed, each by the case it names.
- `--allow-long-local` was not used. Every anchor resolves.
- In `sweep-costs.json`, backlog_status is priced at 16 s (not re-timed cleanly, because a mutation run shared the
  machine; the price is scaled by case count) and the page keeps its 3 s price.
- `check-sweep-growth` needed 745 s more. A row with that figure and its reason is in `sweep-growth.jsonl`. Of it,
  321 s is the page, which the check charges at the base defaults because the page is a new target.

## Simulation (scratch worktree, five visits plus two follow-up commands)

Each visit was a pure append (`f1_problems` against the previous bytes). The apply and the page rebuild returned rc 0
every time.

1. **Visit 1.** Five item rows got a status only. Row #17 got a conflicting answer, `open` then `done`, and row #335
   got `item other …`. Apply applied #17 as `done`, and its card said "changed from open (line 150) … now reads
   done". Six rows were waiting, and #335 showed `(item other: …)`.
2. **Visit 2.** The five severities were given, plus three plain rows: 8 applied. Row #20 was then edited on
   `backlog.md` by hand.
3. **Visit 3.** This visit appended a corrected answer for #17 (now `open`), a different answer for #20, ten more
   rows, and an early `## Answer`.
   - #17 was reported `changed from done to open`.
   - #20 was reported as an edit made after the apply, so the later answer was not written over it. Its card says
     the same.
   - `⛔ CLOSED EARLY` listed 73 unanswered rows, and the ask left NEEDS YOU.
4. **Follow-up.** `--ask --followup` wrote `…-facet-followup.md`. It lists 73 rows: none answered in the first ask,
   and #335 among them. It was listed under NEEDS YOU. A second `--followup` was refused with rc 2.
5. **Visit 4 (the follow-up ask).** 73 applied, then `## Answer`. It left NEEDS YOU.
6. **Visit 5.** A note was appended to the first ask after it closed: 0 applied, and #20 was still reported as
   edited.

After all visits, `backlog_status.py --check` reported 0 problems and `check-ask-store` returned ok.
