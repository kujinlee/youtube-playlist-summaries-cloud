# Round 4 — `status-s2a-ask` (backlog #471 slice S2a) — coordinator — the pre-agreed retreat to plain B

REVIEW GAP: claude — alternation

Round 4 ran the Codex half only (`docs/reviews/codex/status-s2a-ask-r4-codex.md`, VERDICT: NOT CONVERGED). It is the
one review round that the Phase 6 review's stop condition allowed after its fold
(`docs/reviews/architecture-review-2026-12-17-backlog-status-answer-protocol.md`, §"Stop condition and pre-agreed
retreat", item 1).

```yaml
round: 4
subject: status-s2a-ask
fixes_nontrivial: true
halves:
  codex: ran
  claude: gap
findings:
  - id: R4-CX-H1
    severity: High
    aim: deliverable
    fix_induced: true
    component: ask-answer-protocol
    disposition: fixed
  - id: R4-CX-M1
    severity: Medium
    aim: deliverable
    fix_induced: true
    component: ask-answer-protocol
    disposition: filed
  - id: R4-CX-M2
    severity: Medium
    aim: instrument
    fix_induced: true
    component: gen-status-ask-page
    disposition: fixed
```

## R4-CX-H1 — `--apply --base` deletes hand edits: the retreat is taken

Codex found that `rederive` restores the whole row from the base before applying the answer again. A hand edit made to
that row after the first apply (its Item text, in the Codex run) is lost without a word. `rederive` was introduced by
the Phase 6 redesign, so this is a defect **caused by the redesign**: "a row `rederive` touches that it should not".
That is the trigger of the pre-agreed retreat, item 3, quoted whole:

> If that round finds a defect CAUSED BY the redesign (a state the table does not cover, a row `rederive` touches that
> it should not, a disagreement between page and apply), the route is not retried and no further review loop runs.
> Fall back to **plain B**: delete `rederive` and the `--base` argument; `apply` decides pending rows only; a decided
> card shows "decided; reads X" and nothing else; a correction before the merge is the written recovery "restore
> `docs/backlog.md` and the record from the base, run `--apply` again", which worked in every one of the 226 histories
> that needed it. `other` and `item other` lines stay as shown words. Anything else found is FILED as a backlog row.

What plain B changed (`cbacec197`, `2c83c1d2f`, `876ba716a`, `1e3b38b4c`):

- `rederive` is deleted. `apply(text, record, ask_path, ask_text)` takes no base and writes only rows whose
  `row_states` state is `ready`, that is, pending rows. `row_states` is kept.
- `--apply` given `--base` is REFUSED (rc 2) with the written recovery, which is one constant, `RECOVERY_TEXT`, in
  `scripts/backlog_status.py`. The gate's red sentence in `pending_errors`, the ask's "How to answer" paragraph
  (`ask_text`), the walkthrough page's intro and the needs-you skill all quote it.
- A decided row reports `backlog #N: decided; reads X`, and its card shows "Decided; reads X." and nothing else. The
  table's report sentence for `decided` also named the ask; plain B drops that, so the report and the card say the
  same thing. The "latest answer … not written" wording is gone from both.
- `other` and `item other` lines are unchanged: shown words that leave their field undecided.

## R4-CX-M1 — `row_states` is not total for a malformed listed row: FILED as backlog #990

A registered pending row whose line has too few cells reaches `_now`, which raises `ValueError: not a table row`.
The retreat says that anything else found is filed, so this is filed and not fixed: **backlog #990**, area
`(comprehensibility)`, with a FAILS IF clause. The number is one more than the highest row number on `origin/master`
and every remote branch (989).

## R4-CX-M2 — the property harness exempted the data loss: moot, the exemption is removed

The exemption (`if n in dirty and str(n) in base[1]["pending"]: pass`) existed only because `rederive` rebuilt such
rows. It went when `rederive` did. P9 now checks the written recovery itself. When the gate is red, the harness
restores the departed rows' base lines and the base record, keeping the current asks, applies every ask again, and
flags a class if that raises or if the gate stays red.

- Seeds 1000–1599, 22 steps: **0 classes** (19.5 s).
- Seeds 2000–2599, 30 steps: **0 classes** (25.9 s).
- Control: with the recovery step disabled, the same harness reports 2 P9 classes, so P9 can fail.

## The LOOSENING-CHECK lines — one verdict per family

The spec cited is the Phase 6 review that redesigned S2a,
`docs/reviews/architecture-review-2026-12-17-backlog-status-answer-protocol.md` (written AR below), together with the
plan's S2a row, `docs/superpowers/plans/2026-12-13-backlog-status-facet.md:409`.

| Lines | Family | Verdict |
|---|---|---|
| 7936cb2e2728, d091e9b162ed, f2131e7c7636, 18c772059adb, ebd664f57a1d, 377fb5bf8e65, 4c98b3f0a14b, 62bc8c1c158e | Codex: not a loosening | no action |
| 66f81441f139, 4a0fa7c40440, 4eb6d9e62c67, f28edde34cec, ce618bdfa61f, a6984a526083 | a malformed line, or an invalid status or item, is reported and skipped instead of refusing the apply | **intended.** AR:96 puts every pending row with "anything else" in `waiting`, which never writes. AR:153–154 make the page, "any subset per visit" and the store's only-grows rule fixed. A refusal of an appended line could not be undone by a later append, so a refusal would end the ask. |
| 8aec231563ea, a141e652ed63, e80eeefd08ad | item-only and Other answer lines are accepted | **intended.** AR:98–99: `value` and `item` are read per field, and "an Other leaves its field undecided". AR:150: "`other` and `item other` lines stay as shown words". |
| 8f568d2d7f47, cc1193171924, 06cbab16cd7d (and the repeat half of ce618bdfa61f, a6984a526083) | repeated answers are accepted and the later one wins | **intended.** AR:98–99: "`value` and `item` are the LATER line per field". Under plain B this holds only while the row is pending. Once it is written, a later line is not written (self-test case "a decided row is not written by a later answer line, nor over a hand edit of any cell"). |
| 8e06e2094ed9, 4dc0684f8461, ccf145f87b63, 3a68c7b3099a, 5aa9e7eb15c1 | base re-derivation rewrites a decided row that master skipped | **removed by the retreat.** `rederive` is deleted and `--apply --base` is refused (case "--apply with --base is refused with the written recovery"). A decided row is never written again. |
| beb9b379f19f, 8214f3a9da6e, fbec6e020e28, c448eaac1a1c, 9f7f8efcd099, 1c33b335dc54, 493472d35e6e, c5c67aa1375f, 1c65cb07b5f3, 4e12d67d6e6d | an item answer on a row that needs none is accepted and applied, where master refused | **intended.** AR:95: a row is `ready` with "a value, and an Item where one is needed", and `ready` writes. An Item where none is needed does not block the row. `apply` reports it with a ⚠ line and `migrate_line` uses it only where the Item cell leads with ✅ (`scripts/backlog_status.py`, `apply`). Refusing it would hit the same only-grows problem as above (AR:153–154). |

No family is filed: each one is either stated by the spec or removed by the retreat.

## Q5 — thrashing

Phase 6 already ran for this subject (`docs/reviews/architecture-review-2026-12-17-backlog-status-answer-protocol.md`,
fold record `status-s2a-ask-p6-fold.md`). R4-CX-H1 and R4-CX-M2 are caused by its fold, in `ask-answer-protocol` and
the page's property harness. The stop condition answers what happens next: the route is not retried and **no further
review loop runs**. The retreat ends the loop. There is no round 5. Anything found later is filed, and a defect that
could only be fixed by changing the page, "any subset per visit" or the only-grows rule goes to the owner as an ask
(AR item 4).

## Verification of the retreat

- Self-tests: `backlog_status.py` 74/74, `gen-status-ask-page.py` 28/28.
- Mutations: 6 entries bound to deleted code were removed and 4 added. The pins are now 97 (`backlog_status.py`) and
  20 (`gen-status-ask-page.py`), and every anchor resolves (119 manifests, 9390 entries).
  - `check-plan-code.py --mutate <copy> --only scripts/backlog_status.py` was **REFUSED LOCALLY** (predicted 18.4 min,
    over the 10-min budget). **NOT RUN.** It goes to CI. `--allow-long-local` was not used.
  - Run by hand on the copy instead, the 7 new or re-expected `backlog_status.py` entries: 7/7 killed, each by the case
    it names.
  - The whole `gen-status-ask-page.py` manifest by hand: 19/20 killed by name at first. The survivor, "P6: a decided
    card shows the answer, not what the row reads", was anchored to the line that sets `now` for the full card, which a
    decided card now never reaches, so it could not die. It is re-anchored to the decided card's own `reads` and is
    killed by its named case. 20/20.
- Walkthrough page: rebuilt from the committed code. Its 3 inline scripts pass `node --check`.
- Five-visit simulation (`sim5.py`), on a detached copy with a `node_modules` symlink. Visit 3's pre-merge correction
  now uses the written recovery instead of `--apply --base`.
  - `--apply --base HEAD` is refused, rc 2, with the recovery sentence.
  - After `git checkout HEAD -- docs/backlog.md scripts/backlog-status-migration.json` and `--apply` again, the
    corrected row reads `parked` and `--check` reports 0 problems.
  - A row edited by hand to `parked` after its apply keeps `parked` when a later line says `done`. Its card reads
    "Decided; reads parked."
  - The follow-up ask, its refusal of a second follow-up, and the final `--check` (0 problems) and `check-ask-store`
    (ok) behave as in the fold record.
