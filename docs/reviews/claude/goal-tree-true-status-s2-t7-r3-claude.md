Reviewed head: 7be4654567a3c09703df0f85e3f2a7fdfec78145

# Goal-tree true-status S2 Task 7, round 3, Claude half

Subject: the round-2 fold, `git diff 29e832078 4e1a5d3c2` (commits 99d4a321a, 920a7101c, 4e1a5d3c2). The stance was
to refute. Every probe ran on a `git archive HEAD` copy under the session scratchpad. The owner's ledger and the
served pages were never touched.

Probes (scratch, not committed):
- `probe/cls.py` crosses 7 ref shapes × 13 src shapes × leaf/agenda-step × fix/side × wait/no wait × 4 entry kinds
  (live, parked, live+after, live+waits): 2,912 pairs. Each pair runs `derive_thread` twice: once with the ledger READ
  and an entry naming the thread, once with `errors["ledger"]` set and the ledger empty. A pair is flagged when the
  state or `bucket()` differs and the unread line has no `NOT READ`. It is also flagged when a `NOT READ` leaf buckets
  `older` or `later`.
- `probe/landed.py`: one goal, through `derive` and `render_text`.
- `probe/walk.py`: the exact `walk_marks` source taken from `_cases_1000_t7` and run on copies of `collect`, each with
  one write shape inserted.
- `probe/mut.py`: applies one manifest entry, runs `--self-test` and greps for the case named in `expect`.

## Findings

### CL-1: MEDIUM. The CX-1 class table judges `state` only. A landed leaf with work in flight folds silently when the ledger is unread

`scripts/goal-tree.py:1714-1721` (the class table) and `:1481` (`bucket`'s in-flight lift).

**Evidence.** Across the 2,912 pairs, NO pair has a different `state` and no NOT READ, so the table holds as a
statement about `state`. Every claimed-silent state checks out: merged by a PR, a subject or an agenda step's cells;
open; closed; cannot; inflight. No `ledger_unread` leaf ever buckets `older`/`later`, so the fold's `bucket` branch
holds.

The flagged pairs all differ in BUCKET. A live entry naming a landed leaf (merged by a PR, merged by a subject,
merged by an agenda step's cells, or closed) sets `inflight`. `bucket` then returns `now` FIRST (r1 X1: "work in
flight on a thread that already landed is current, never folded"). With the ledger unread, that leaf is `older` or
`recent` and carries no NOT READ. `probe/landed.py` shows it end to end, for PR #442 merged 10-30 with a live
follow-up entry:

```
=== read    [['PR', 442]] merged now   | merged 10-30 09:00 · cccc333 · in flight: follow-up on PR #442 regression
=== unread  [['PR', 442]] merged older | merged 10-30 09:00 · cccc333
            └─ … 1 older merged (collapsed on the page)
```

The fold's new `bucket` branch argues that a fold hides the detail, so a leaf the ledger could have changed must
never fold. That argument applies word for word to this leaf. Yet the table calls "merged by a PR … `flying` never
moves it" and "closed … no ledger entry moves them" not warned. Both are true of `state` and false of where the leaf
is drawn. A smaller case goes the other way: a parked entry on an open or cannot leaf makes it bucket `parked`, and
unread it buckets `now`. That over-reports and hides nothing.

**Mitigation.** The header (`⚠ NOT READ — ledger: …`) and the in-flight groups do print NOT READ with the reason in
the same output. The reader is told the ledger was not read, just not on this leaf.

**Fold-caused?** Not by a changed line of code: the folding predates the fold. But a line the fold changed, the
class table comment at :1714-1721, asserts that the class search is complete, and that assertion is refuted on the
bucket axis.

**Fix (pick one, and write it down).**
(a) Mark `ledger_unread` (with NOT READ) on every leaf `bucket` would lift with a live entry, meaning every landed
leaf when the ledger is unread. That is consistent, but it unfolds every old merge.
(b) Recommended: keep the behaviour and add a row to the class table: "a landed leaf's in-flight lift (`bucket` →
`now`): not warned per leaf; the header and the in-flight groups say NOT READ". Add a case that pins those two lines
for this world, so the bound is enforced rather than prose.

### CL-2: MEDIUM. Row 3's "recognised read" `X[k]` accepts a STORE subscript, so a `with … as` or comprehension write gets through

`scripts/goal-tree.py:7844`, plus the key loop at `:7785`.

**Evidence.** `probe/walk.py` inserted each shape below into a copy of `collect`. All five leave row 3 GREEN, with no
unlisted key and no refusal:

```
with contextlib.nullcontext("x") as errors["newkey"]:      GREEN (MISSED)
with contextlib.nullcontext(None) as src["new_error"]:     GREEN (MISSED)
[None for errors["newkey"] in ["x"]]                       GREEN (MISSED)
list(None for src["new_error"] in [None])                  GREEN (MISSED)
{0: 0 for errors["newkey"] in ["x"]}                       GREEN (MISSED)
```

Two things combine:
1. The key loop collects targets only from `Assign`, `AugAssign`, `AnnAssign`, `NamedExpr` and `For`. It never looks
   at `withitem.optional_vars` or `comprehension.target`.
2. The fold's "every mention" pass sees the inner `errors`/`src` Name. Its parent is a Subscript with `q.value is m`,
   so it passes as a "recognised read" (`(isinstance(q, ast.Subscript) and q.value is m)`). That check never looks at
   `q.ctx`, and here the Subscript is a `Store`.

The fold's own comment at :7822 says holders built by "comprehension, `with … as`" are refused. That is true for a
bare Name target (verified: `with … as errors` and `[0 for errors in …]` go red) and false for a subscript target.

**What the probe confirmed held.** Each of these goes red:
- a walrus alias
- `for k, errors[k] in …`
- `for errors["newkey"] in …`
- a nested `def` writing `errors[...]`
- a lambda calling `__setitem__`
- `nonlocal`
- `match errors: case _e:`
- a starred target
- `src["errors"][k] +=`
- an annotated target
- IfExp, BoolOp and List holders

`locals()` stays green, as the stated reflection bound says it will.

**Fold-caused?** Partly. The predicate that lets the write through is a line the fold added, and it was meant to be
this refusal. The write was also invisible before the fold, so this is an incomplete fix, not a regression.

**Fix.** In the read predicate, require `isinstance(q.ctx, ast.Load)`. A Store or Del subscript then passes only
when `id(q) in targeted`, that is, when the key loop resolved it. Also add `withitem` and `comprehension` targets
to `targeted` and to the key loop, or refuse them by name. Add the with-as and comprehension shapes to `shapes`.

### CL-3: LOW. A `match` pattern rebinds a protected name and is not refused

`scripts/goal-tree.py:7858-7864`.

**Evidence.** `match {}: case errors: pass`, `match [1]: case [*src]: pass` and `match {"a": 1}: case {**errors}:
pass` each leave row 3 GREEN. `MatchAs.name`, `MatchStar.name` and `MatchMapping.rest` hold the name as a `str`, so
neither the Name pass nor the parameter/except/import/global loop sees it. After such a rebinding, every later
`errors["ledger"] = …` writes a different dict from `src["errors"]`, so the mark is silently lost. That is the
failure Task 7 exists to prevent, by a shape no one is likely to write.

**Fold-caused?** Partly, the same way as CL-2. The rebinding loop and its list of forms ("a parameter, `except …
as`, `import … as`, global") are the fold's, and `match` is missing from them.

**Fix.** Add `m.name` for `ast.MatchAs`/`ast.MatchStar` and `m.rest` for `ast.MatchMapping` to that loop's `names`,
and add one probe.

### CL-4: LOW. The `expected_mutations.py` note says "none re-bound", but 920a7101c re-binds an existing entry

`scripts/mutations/expected_mutations.py:509`.

**Evidence.** 920a7101c moves the anchor of the EXISTING entry "backlog #1000 T7 r1 CX-1: with the ledger unread a
thread line reads a silent ⬜ queued" from `and state in _LEDGER_FED_STATES:` to `and (state in _LEDGER_FED_STATES`.
Its other re-anchor is one of the fold's own 10 new entries. So the count note should say 1 re-bound. The mutation
still dies by its named case (see Counts).

**Fold-caused?** Yes, documentation only.

**Fix.** "None retired; 1 re-bound (the r1 CX-1 silent ⬜ queued line, same intent)."

### Not findings (checked)

- **A false positive on a legitimate future read.** `len(errors)`, `for k in errors:` and `errors.items()` are
  refused by name ("held by Call/For", "errors.items(…)"). This is the refuse-not-resolve rule working as designed:
  it fails loudly, names the line, and the fix is to extend the recognised reads. It is not a silent defect.
- **A readable ledger.** `ledger_unread` is set only when `errors["ledger"]` is truthy. `out["ledger_unread"]` is
  written only when true, so fingerprints are unchanged. The new `bucket` branch is gated on the flag. No path
  changes output or fold counts for a read ledger. The 2,912-pair probe and the unchanged control (956/956) agree.
- **`bucket()` and the `--print` fold.** `_goal_blocks` (:4495) is the only folding consumer of `bucket`. VISIBLE is
  `now, parked, queued, recent`. A `blocked` `ledger_unread` leaf stays `queued`, which is visible. No
  `ledger_unread` leaf folds.

## Counts

| Claim | Command | Result |
|---|---|---|
| 956 cases | `python3 scripts/goal-tree.py --self-test` on the archive copy | `956/956 self-test cases passed`, rc 0 |
| 933 mutations | `len(json.load(scripts/mutations/goal-tree.json))` | 933, which equals `EXPECTED_MUTATIONS["scripts/goal-tree.py"]` |
| growth row | `python3 scripts/check-sweep-growth.py` | growth 761.1 s, allowance 762 s from 7 rows, `OK — covered by the allowance`. The new row is 129 s = 10 × 12.9 |
| mutations killed | `probe/mut.py` on the copy, each entry applied alone with `--self-test` run | **11 of 11 killed by the case `expect` names**: all 10 new entries plus the re-bound r1 CX-1 entry. File restored and verified with `cmp` |

## Verdict

The fold's CX-1 fix is correct for `state`. Every claimed-silent state was verified silent-by-right, and no
NOT-READ leaf folds. The CX-2 refusal catches the review's tuple alias and a wide range of indirect holders.

Two claims are refuted. First, the class table's completeness on the bucket axis (CL-1, MEDIUM). Second, the "every
mention is a recognised read or write" rule, which recognises a Store subscript as a read (CL-2, MEDIUM). CL-2 and
CL-3 sit in lines the fold added, and they are incomplete coverage of what the fold claimed, not regressions.

On the thrashing question: if the coordinator rules CL-2 fold-caused, that is a second consecutive fix-caused round
in the row-3 walker. CL-1 is pre-existing behaviour that a fold comment over-claims.

VERDICT: NOT CONVERGED
