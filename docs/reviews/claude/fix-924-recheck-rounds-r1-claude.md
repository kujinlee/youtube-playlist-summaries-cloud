Reviewed head: ac9157b50315c9a4664ae0c2b0952648aa26b869

# fix-924-recheck-rounds, round 1, Claude half

Range: `e9fdbea1f..ac9157b50`. All findings are caused by this branch unless a finding says otherwise. There is no previous fold.
"Base" is `e9fdbea1f`. Probes used small real git repositories in scratch and called the branch's own functions.

## Findings

### CL1-H1 — High — BLOCKER: yes — the merge gate now skips a round that base refused to judge

`scripts/check-review-decision.py:293` (`hidden_rounds`), used at `scripts/check-merge-ready.py:1979`.

`thrash_gate` refuses a round as "cannot judge" when a finding carries a misspelled `fix_induced` / `component` field, a `<<`
merge key, or a ` #` comment in either value. `hidden_rounds` uses `clean_read`, which has none of these checks. It hides
the round, so `last_two_docs` never hands it to the stricter reader.

Input: r3 has a fix-induced finding in component `c`. One line then moves, so r4 is a re-check, and r4 records
`{…, fix_induced: false, fix-induced: true, component: c, …}`. I called each version's `thrash_gate` on the same commit:

| r4's finding also carries | base | branch |
|---|---|---|
| nothing (control) | `[]` | `[]` |
| `"fix_induced": true` | HOLD, cannot judge r4 | `[]` |
| `fix-induced: true` | HOLD, cannot judge r4 | `[]` |
| `<<: *x` | HOLD, cannot judge r4 | `[]` |
| `component: c # was d` | HOLD, cannot judge r4 | `[]` |

The docstring says "an unreadable re-check is never left out"; that is false for these four shapes. The self-test covers only a
document with no header. The input is unlikely by accident, but these are the shapes the gate's earlier review (backlog #680)
closed on purpose.

Fix: hide a round only if the gate's own reader accepts it. Either judge readability in `thrash_gate` before dropping a
hidden round, or give `clean_read` the same three refusals. Add one case per shape.

### CL1-M1 — Medium — BLOCKER: no — the 60-line allowance repeats without limit

`scripts/check-review-decision.py:139` (`round_kind`), `docs/review-method.md` §0 Q4c.

Input: r1 clean; r2 to r8 each add 60 new lines to a guarded file. Result: all seven rounds are re-checks, one bug hunt is
counted, `decide` says STOP. 420 new lines used none of the cap. The stated bound covers one fold of 60 lines or fewer and does
not mention repetition. This is the "way around the cap" the owner's ruling warned about. Base counted all eight rounds.

Fix: count the lines since the commit the last bug hunt reviewed, not since the previous round.

### CL1-M2 — Medium — BLOCKER: no — one empty re-check removes the zero-line rule

`scripts/check-review-decision.py:139` (`round_kind` reads only round N−1).

Input: r1 files a High; r2 is an empty re-check (same commit, one flagged answer); r3 adds the 60-line fix of that High.
Result: r3 is a re-check ("r2 folded nothing, and 60 changed line(s)"). Control, the same fix made directly in r2: bug hunt
("0 allowed, because r1 left a finding unfixed"). `decide` still says ROUND_OWED here, because r1's High is open; what is wrong
is the count.

Fix: take "left a finding unfixed" over every round since the last bug hunt, that hunt included.

### CL1-M3 — Medium — BLOCKER: no — any flagged answer makes a same-commit round a re-check, without limit

`scripts/check-review-decision.py:240` (`facts`, the `answers` entry).

Input: the same commit reviewed in r2 to r7, each verdict carrying the made-up id `000000000000`. Result: six re-checks, one bug
hunt. With a High filed in every round they are still all re-checks. Nothing checks that the id belongs to a line flagged in
this diff, or that an earlier round had not answered it. An ordinary full hunt after a clean round also becomes a re-check if
its prompt carried the flagged-lines block (by reading).

Fix: count only ids no earlier round of the subject answered. A round that recorded a new finding on an unmoved tree was a
hunt; consider saying so in the rule.

### CL1-M4 — Medium — BLOCKER: no — "undecidable is a bug hunt" is sometimes the looser side

`scripts/check-review-decision.py:453` (`round_blockers`), `:651` (`capped`), `:871` (`FILED_ANSWERS_FROM`).

More hunts use up the cap, but they also make `filed` an answer and stop non-trivial fixes from owing a round. Input: r1 folds
a High; r2 clean; r3 clean after 20 lines; r4 (200 lines) files a High.

| Where | Kinds | `decide` |
|---|---|---|
| repository with the commits | hunt, hunt, re-check, hunt | ROUND_OWED, "r4's High is still open" |
| `--depth 1` clone, same records | four hunts | **STOP**, converged |
| base | not applicable | ROUND_OWED |

So the result depends on the machine, and the fallback is the looser one. Not a BLOCKER in my judgement: `decide` is the
coordinator's tool, not a CI or merge gate, and the old cap text already filed findings at round 4.

Fix: keep "undecidable" apart from "hunt". Count it towards the cap, but not towards the 4 hunts that let `filed` answer or
that give CAPPED. Or answer CANNOT RUN when the outcome differs between the two readings.

### CL1-M5 — Medium — BLOCKER: no — a branch that followed the method ends in HOLD

`scripts/check-review-decision.py:651` (`capped`), `docs/review-method.md` §0 Q3 and Q4c.

Q3 lets rounds 1 to 3 file a finding. `filed` before the 4th hunt stays open, and `capped` scans every round. Input: r1 files
a deliverable Medium and fixes a High; r2 and r3 make non-trivial fixes; r4 files a Low. Result: HOLD, "r1 left a defect open
in the deliverable". Adding an empty r5 gives STOP with the same Medium still open, because `converged` looks only at the
last rounds. So the way out is a round the cap table says never runs.

In the real records, with full-loop scope and the tree question answered yes, 9 subjects go from ROUND_OWED to HOLD. In 7 of
them the only open findings are Medium or Low, filed in rounds 1 to 3: `603-decision-tags`, `backlog-kinds`,
`dashboard-retire-s3`, `hook-args-shell`, `merge-ready-thrash-hold`, `node-tree-s3`, `serve-signed-stop`. Base did not finish
these either (ROUND_OWED); the HOLD for the human is new.

Fix: once the cap is reached, let `filed` answer a Medium or Low from any round, and keep HOLD for an open Blocking or High. If
the HOLD is intended, say so in the cap table and make the empty extra round not clear it.

### CL1-L1 — Low — BLOCKER: no — the cap accepts a High that was fixed, not filed, at hunt 4 with no round after it

`scripts/check-review-decision.py:651`. Input: three hunts with non-trivial fixes, then r4 with a High `fixed` and
`fixes_nontrivial: true`. Result: STOP when the tree question passes; base ROUND_OWED. Q4c says such a finding is filed. For
code, the tree question still protects. For prose it does not: `guarded_changes` drops `docs/specs/x.md`, so by reading the tree
question passes. Recorded examples: `velocity-doc-consistency`, `explain-wave1-plan`, `explain-wave1-spec`.
Fix: at the cap, a non-trivial fold in the last round gives a distinct answer, or the method text says it is accepted.

### CL1-L2 — Low — BLOCKER: no — behaviours the self-test does not hold

In a scratch copy I broke 25 behaviours of `check-review-decision.py`, one at a time. 18 went red. These seven passed 246/246:

- `max(l …)` to `min(l …)`: two halves that reviewed different commits, judged by the smaller change (looser)
- `any(m …)` to `all(m …)` for `moved`, and `any` to `all` for `answers` (both stricter)
- `--no-renames` removed, which hides the deleted side of a rename (looser, by reading)
- a document that cannot be placed no longer makes the subject undecidable (looser)
- `main` ignoring `--base` when it asks for the kinds
- `capped` not treating a `filed` BLOCKER as one (gives HOLD where a round is owed)

Fix: a round with two halves on two commits, a rename, an unplaceable document, and a `main` run with another `--base`.

### CL1-L3 — Low — BLOCKER: no — other documents still count rounds, not bug hunts

`docs/dev-process.md:29`, `docs/plugins.md:103`, `docs/process-checklists.md:19`, `docs/review-method.md:740` and `:959` say "from
round 4" or "from r4". `docs/review-method.md:262` says "Round 4 is the tree-identity round". Most point to Q4c, which is right. A
reader of the always-loaded files will still file at round 4 when only three hunts are recorded, where the script says ROUND_OWED.
Fix: "from the 4th bug hunt" in each.

## Pressed and held

- Old against new `decide` over every readable subject: nothing left ARCHITECTURE_REVIEW or CANNOT_RUN for a looser answer.
  Final decisions: 30 ROUND_OWED to STOP, 9 to HOLD, 1 to ARCHITECTURE_REVIEW, and 1 STOP to ARCHITECTURE_REVIEW
  (`b730-post-cutover`, stricter and as intended). 145 subjects are unreadable in both versions.
- The rule finds 44 re-checks in the records, as the method text says.
- Endings walked: r4 BLOCKER fixed owes a round; r5 BLOCKER `filed` or `fixed` is HOLD; `declined` there is STOP, which can stand
  for the human's answer. A clean r6 after a fixed r5 BLOCKER is STOP.
- A merge of master with 61 extra lines, 500 unguarded prose lines, a 100-line edit reverted to master's version, and a rebased
  branch are all bug hunts.

## What I ran

- `check-review-decision.py --self-test` 246/246, `check-decision-scheme.py --self-test` 282/282, `check-merge-ready.py --self-test`
  468/468 (112 s).
- `check-decision-scheme.py`: exit 0, warnings only. `check-sweep-growth.py`: growth 635.2 s, allowance 636 s, OK.
- Scratch probes: round kinds and `decide` in real git repositories; `decide` old against new over all subjects and all prefixes
  (647); `thrash_gate` old against new; the 25 breaks above.

## Not run

- The mutation sweep, and the added manifest entries one by one; I did not read the manifest diffs.
- `check-merge-ready.py` end to end (it asks GitHub). CL1-H1 was run at `thrash_gate`.
- The baseline claim of 0 re-checks at the pinned commit, and the "1,409 recorded rounds" figure (I counted 1,295 with a
  coordinator document or a verdict file, a different set).
- `check-decision-scheme.py` in a clone without the old commits, so whether its median differs in CI is not measured.
- The per-run price rises in `sweep-costs.json` (2.2 s and 1.2 s) were not re-timed.

## Loosening answers
LOOSENING-CHECK 08af6dd5797d: not a loosening
LOOSENING-CHECK 6414d2c20a3b: not a loosening
LOOSENING-CHECK 130a6b31c135: finding: CL1-H1, a re-check round whose finding has a misspelled fix_induced or component field, a merge key or a comment in the value is skipped, where master held it as cannot judge
LOOSENING-CHECK bcee5ee0e3bb: not a loosening
LOOSENING-CHECK 30368e27af1a: not a loosening
LOOSENING-CHECK 59a65ed97834: not a loosening
VERDICT: NOT CONVERGED
