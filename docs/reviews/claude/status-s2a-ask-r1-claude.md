Reviewed head: b0e0d9f2fb0970c32aa18336ed087fd1fb3a0cd6

# status-s2a-ask, review round 1, Claude half (backlog #471, slice S2a)

Adversarial review of one commit, `b0e0d9f2f`. Builds and mutants ran in a scratch clone at the same head
(`scratchpad/s2a/copy-claude`, `node_modules` symlinked in), never in the worktree.

## What was run, and what held

| Check | Result |
|---|---|
| `check-ask-store.py --base origin/master` (worktree, head) | `ok — the ask store under docs/asks/ is well-formed and every ask at the merge base with origin/master only grew` |
| `decisions()` of check-ask-store on the ask | one decision, 2 options, `answer the listed rows…` recommended |
| `goal-tree.py --snapshot --print` | `NEEDS YOU — blocking now: 1`, the ask and both options render |
| ask rows against `owner_list` over head's backlog | 92 rows = `record["pending"]` = `record["asks"][ask]`, pins identical; every row's Proposed and Reasons cells equal `owner_list` (0 differ); counts 56+25+2+0+9 = 92 |
| `check-reference-namespace` `violations()` on the ask | `[]` |
| page rebuilt at head in the clone | 92 cards; diff against the committed page is ONLY the build stamp (see i1); fragment byte-identical |
| committed page: 3 inline scripts `node --check` | all rc 0; `page_markup.subset_problems` `[]`; type `walkthrough`, walks the ask; 105 distinct decision labels (92 + 12 item + word map) |
| self-tests | gen-status-ask-page 18/18, backlog_status 65/65, check-fixture-variation 87/87, check-plan-code 678/678 (3 failed first in the clone only because it had no `node_modules`; green once linked) |
| `check-fixture-variation.py` (real run) | OK, 3428 parameters / 125 files |
| `check-plan-code.py --anchors .` | every anchor resolves once, 119 manifests |
| `--mutate . --only scripts/gen-status-ask-page.py` (clone) | 8/8 killed, each by its named case |
| backlog_status new mutation, hand-applied (clone) | killed by `a row's own bare #N, quoted in the ask, …` (and the pipe/backtick case) |
| check-page-types, check-docs, check-reference-namespace, check-sweep-growth (`--base origin/master`, clone) | all rc 0 |

The ask itself is correct as written: the rows, counts, grammar and NEEDS YOU rendering all check out. The findings
are about what happens AFTER the first answer, and about what the page's suite does not test.

## Findings

### R1-CL-M1 (Major) — after the first `--apply`, the page can never be rebuilt for this ask

`scripts/gen-status-ask-page.py:92-94` (`gather`) refuses every listed row that is no longer in `record["pending"]`.
`--apply` moves each answered row from `pending` to `decided`. So once any subset is applied (plan, *Slices*: "S2b,
S2c, … one small PR per answered ask"), every later build of this ask's page is REFUSED. The plan (S2a row) and the
page itself ("Answer any subset, in any visit") promise an owner who answers in several visits.

Repro, real tree, pure functions in memory:
```
ask text + "## Answer\n\n- backlog #60: open\n"
gather(...)                -> before apply: cards 92 answered 1
BS.apply(...)              -> report ['backlog #60: open']; pending 91, decided ['60']
gather(after apply)        -> REFUSED: backlog #60 has left the pending set or its pin moved since this ask was written
```
The self-test case `a listed row that has left the pending set is refused` pins exactly this, so it is designed, but
the design contradicts the subset workflow. Either a listed row that is in `decided` (applied from THIS ask) is drawn
as answered/applied and the refusal kept for every other departure, or the ask and page must say answers are applied
once, after the owner is done, and the plan's S2b line changes. The coordinator should pick before merge, since the
ask's text (immutable once merged) says "any subset".

### R1-CL-M2 (Major, ask) — the first answer line closes the WHOLE ask, so NEEDS YOU drops the other 91 rows

The ask tells the coordinator to put answers "Below a line that is exactly the answer heading (`## Answer`)". That
same line is the ask store's closing mark: `check-ask-store.answered()` (`scripts/check-ask-store.py:417`, via
`answer_line`) is True as soon as it exists.
```
answered(ask)                                   -> False
answered(ask + "\n## Answer\n\n- backlog #60: open\n") -> True
```
So answering one row on the page and copying it in removes the ask from goal-tree's NEEDS YOU while 91 rows are still
unanswered; nothing then surfaces them until the 14-day stop condition. With M1 this makes the multi-visit path
unworkable on both ends. Weighed up one level because the ask's text cannot be corrected after merge. A fix is either
an ask text that says answers are copied in ONE batch when the owner is done (and the page says so), or a new ask
per batch.

### R1-CL-M3 (Major) — tests that cannot fail: the card's spec-named contents and a silent row drop are unguarded

Eight extra mutants of `scripts/gen-status-ask-page.py`, each applied alone in the clone and the self-test run
(`scratchpad/s2a/cl-mutants.py`). One killed (item answer not drawn), seven SURVIVED:

| Mutant | Where | Why it matters |
|---|---|---|
| `order = list(BS.REASONS)` (the `""` group dropped) | `:103` | a pending row with no reason now is SILENTLY OMITTED from the page, while the header still says "92 rows are listed". Reachable: `ask_entries` builds such entries on purpose, and the ask's own option B ("change the word map first") is the path that empties an unmapped row's reasons |
| Item card offers `BS.STATUSES` instead of `ITEM_ANSWERS` | `:138` | the owner clicks `open` for a severity; `read_answers` then refuses the whole ask (`item open`) |
| Status cell not drawn | `:129` | the row's text is one of the four things the plan's S2a row says a card shows |
| Item body `<details>` never drawn | `:131` | same |
| `reads = "open"` always | `:119` | "what it reads as today" — the plan's third named card element |
| `answered = 0` | `:205` | the header's answered count |
| `proposed_item` shown as `none` | `:140` | the item card names the wrong `(was …)` severity |

The fixture has no row without a reason, and the only content assertions are on decision labels and values. One
fixture row with no reason (`_grouping` then expects the `""` group last), and one case that reads a card's status
cell, today's reading and item options, kill all seven. Minor also: case `…one decision tag per card…` (`:417`)
asserts `>= 6` tags where exactly 6 are composed.

### R1-CL-m1 (minor) — `## Answer ` with a trailing space closes the ask but reads zero answers

`backlog_status.read_answers` (`scripts/backlog_status.py`, `"## Answer" in lines`, exact) and
`check-ask-store.answer_line` (`rstrip()`, trailing whitespace and CR allowed) disagree:
```
read_answers(ask + "\n## Answer \n- backlog #60: open\n") -> Answers(values={}, items={})
answered(same)                                            -> True
```
The ask closes, the page draws nothing answered, `--apply` applies nothing, and nothing reports it. Pre-existing S2
code, but this ask is the first input it reads, and a hand-copied heading is where a trailing space appears. Two
readers of one boundary: `read_answers` should call `answer_line`.

### R1-CL-m2 (minor) — the word-map decision and ✎ Other… have no path into the ask

`fragment()` (`:228`) hard-codes the word-map card as `data-decision` with no value, and the ask's answer grammar has
no line for it (any non `- backlog` line is a note). The owner's click on it can never be recorded per
explainer-delivery §3a ("record it as the attribute's value and recompose"), so every rebuild redraws it OPEN. Every
row card also offers the composer's ✎ Other… free text, whose answer the ask grammar refuses. The page should say
which answers it can carry, or the word-map card should read its answer from somewhere.

### R1-CL-i1 (info) — the committed page was built before the commit

The committed page's stamp reads `073c40b33 · uncommitted changes` (01:18); a rebuild at head reads `b0e0d9f2f`
(04:23). Nothing else differs.

### R1-CL-i2 (info) — two figures for one timing

`scripts/sweep-costs.json` gives the self-test median as 1.47 s; the `sweep-growth.jsonl` row says 1.7 s. The price
(3 s) holds under either.

### Drift between ask and page (hunt item c)

Pins are content hashes (`row_pin`), not line numbers, so rows inserted above on master move nothing; the page
re-derives every entry from the live backlog only while each pin still matches, so the page and the ask cannot
disagree about a row's reasons or proposal (checked: 0 of 92 differ). The one disagreement path is M1/M2 (after an
answer), not line drift.

### check-plan-code / check-fixture-variation edits (hunt item d)

Additive only: one target added to the `docs/backlog.md` DATA readers set and the expected-targets list, the bound
comment re-counted (15 of 20), sixteen EXAMINED keys and four EXEMPT reasons scoped to `gen-status-ask-page.py`.
No other script's behaviour changes; both suites green.

VERDICT: NOT CONVERGED
