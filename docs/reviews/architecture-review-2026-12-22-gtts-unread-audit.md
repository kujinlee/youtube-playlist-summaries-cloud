# Architecture review (Phase 6) — how `UNREAD_AUDIT` is held to what `collect` really sets, and where a NOT READ can be folded away (backlog #1000, goal-tree true-status S2 Task 7; branch `goal-tree-true-status-s2`)

Convened 2026-12-22 by round 3 of Task 7
(`docs/reviews/coordinator/goal-tree-true-status-s2-t7-r3-coordinator.md`): rounds 2 and 3 each carry findings
caused by the fold before them, in one component, the row-3 walk (`walk_marks`, `scripts/goal-tree.py:7755-7867`).
Subject: `scripts/goal-tree.py` at `44291fe65`. Nothing in `scripts/` was edited. Every measurement below ran on a
`git archive` copy of that commit in the session scratch folder, never on the worktree and never against the
owner's real ledger, served pages or port.

No ADR is reopened. Of the 16 decisions in `docs/adr/`, the redesign leans on ADR-0014 (a guard's `main` is
drivable: the new identity drives the real `collect`) and keeps ADR-0010 and ADR-0016 untouched. `CONTEXT.md`
has no term for a "mark"; this document uses it as the plan does: a key `collect` sets to say a source was not
read.

## Summary — verdict per component

| Component | Verdict | One line |
|---|---|---|
| Row 3, the identity between `UNREAD_AUDIT` and `collect` (`walk_marks`) | **REDESIGN** | The defect is the mechanism. A static walk must know every Python spelling of a write, and that set is open. Replace it with an identity over what the real `collect` is observed to set. |
| `bucket()` leaf placement (round 3 finding CL-1) | **FIX + exhaustiveness pass** | The mechanism (`ledger_unread`, never fold) is sound. The class table judged one axis (`state`) and missed the other (placement). The pass is pinned as a differential case, not as a comment. |
| Round 3 finding CL-4 (`expected_mutations.py` note) | **FIX** (editorial) | Carried into the build list as one line. |

The one test from `docs/review-method.md` (*can a redesign remove it?*) answers yes for row 3 and no for
`bucket()`. For row 3 the measured evidence is that four more unrecognised spellings were found at this head in
minutes, after three rounds of adding spellings. For `bucket()` no shape removes the question "which outputs does
the ledger feed"; a case can only pin the answer.

## Evidence

All scripts are in `/Users/kujinlee/.claude-tmp/claude-501/s/642214957085/scratchpad/p6-gtts/probe/` (session
scratch: it can be cleared, so the numbers below are the record). Control at this head, on the copy:
`python3 scripts/goal-tree.py --self-test` printed `956/956 self-test cases passed` in about 39 s.

### E1 — the walk is still open at this head: four new spellings pass it

`walk.py` runs the current `walk_marks` over copies of `collect` with one statement inserted, as the existing
25-shape case does. A shape is caught when the walk refuses it or the mark sets differ.

| Inserted into a copy of `collect` | Walk at `44291fe65` | Known before this review |
|---|---|---|
| a `with … as errors["newkey"]` subscript write | passes | yes, round 3 CL-2 |
| a `match` capture that rebinds `errors` | passes | yes, round 3 CL-3 |
| a nested `def src(): pass` (rebinds `src`) | **passes** | no |
| a nested `class errors: pass` (rebinds `errors`) | **passes** | no |
| `src.get("errors")["newkey"] = "x"` | **passes** | no |
| `src.get("errors").update(newkey="x")` | **passes** | no |
| `src["behind_unread"] = "x"` (a mark not named `*_error`) | passes | a naming bound, see *not decided* 4 |
| `errors.__setitem__`, `dict.__setitem__(errors, …)`, a walrus alias, a BoolOp or IfExp holder, a key by name, an implicit-concat key, a for-else write, a lambda default, a module-constant key, an annotated rebinding | caught | — |

Rounds 1 to 3 each added spellings (14 shapes after round 1, 25 after round 2) and each next round found more.
This review found four in one pass with no special effort. That is the signature of an enumeration over an open
set, not of a list that is nearly complete.

### E2 — what the real `collect` sets can be observed exactly, and cheaply

A mark is observable in `collect`'s return value: a key in `src["errors"]`, or a `src` key ending `_error`.

- **One all-fail world is not enough** (`behav.py`: every command fails, empty root). It sets 8 of the 11 marks.
  `answered asks`, `documents` and `branch_rows_error` stay unset because earlier failures mask them. 0.11 s.
- **One world per mark is exact** (`worlds.py`: a fake `run` and a temp directory per world, through the real
  `collect`). All 11 listed marks are driven, the control world sets none, and no world sets a key outside the
  literal. 12 worlds in 0.19 s. Ten marks need only the filesystem and `run`. `answered asks` needs the sibling
  `check-ask-store.read_answered_asks` patched to raise, inside `_sibling_sweep()` (outside a sweep `_sibling`
  re-imports a fresh module per call and the patch is lost). This is the one mark the plain world cannot build;
  the existing suite already drives it the same way.
- **The existing suite already drives everything** (`suite_obs.py`: `collect` wrapped, the whole self-test run).
  113 `collect` calls, 20 distinct mark sets, every one of the 11 marks observed, none unlisted.

### E3 — the observed identity goes red for every spelling the walk missed

The same shapes, inserted at an unconditional line of `collect` and observed through the worlds:

| Shape | Walk | Observed identity |
|---|---|---|
| plain `errors["newkey"] = …`, plain `src["new_error"] = …` | caught | red (unlisted key) |
| round 2 tuple alias | caught since r2 | red |
| round 3 `with … as` subscript, comprehension-target subscript | passes | red |
| `src.get("errors")["newkey"] = …`, `.update(…)` through `.get` | passes | red |
| `locals()[…]`, `vars()[…]` (the walk's stated reflection bounds) | stated bound | red |
| `match` capture or nested `class` rebinding `errors` | passes | red (the mark `plans` is no longer driven) |
| nested `def src` | passes | red (`collect` raises) |
| `del src["fates_error"]` where the value is `None` | caught since r2 | **green** |

The last row is the only spelling case where the walk sees more. Deleting a key whose value is `None` changes
nothing a consumer reads (`scripts/goal-tree.py:794` reads these keys with `.get`). It is a stated bound of the
new shape, not a hole in what the owner is told.

### E4 — the price of observing: a mark on a path no world runs

`sites.py` traces which of `collect`'s 20 mark write sites each corpus executes.

- The 12 per-mark worlds run **12 of 20** sites. Eight sites are second failure branches of a mark another site
  already sets (for example `scripts/goal-tree.py:2878`, the `git log` exit branch of `merged`).
- The whole self-test runs **20 of 20** sites. (Under the trace function the suite printed `942/956`; 14 cases
  do not survive `sys.settrace`. Not investigated; the site coverage is what was measured.)

So a per-mark table alone would miss a NEW key written only on one of those eight branches. Observing every
`collect` call the self-test makes closes that for any path some case runs. What remains is a new mark on a path
no case runs at all, which is untested code by definition. The walk catches that one case when it is spelled
plainly; the observed identity does not. The runtime seal in the recommended shape is what makes it loud.

### E5 — candidates (b) and (c)

- **(b) `collect` receives a recording mapping.** `misc.py`: a `dict` subclass recording `__setitem__` saw 1 of
  5 writes (`update`, `|=`, `setdefault` and `dict.__setitem__` bypass it in CPython). To be complete it must
  compare final state, which is candidate (a) with a parameter added to `collect`. No gain; rejected.
- **(c) one allowed write form plus a lint refusing every other mention.** This is what round 2 built: the
  "every mention is a recognised read or write" pass at `scripts/goal-tree.py:7820-7850`. Round 3 CL-2 and CL-3
  and the four shapes in E1 all landed in that pass. The lint is the open enumeration. Rejected as the
  mechanism; see *not decided* 2 for a much smaller advisory form.

### E6 — the identity case is not mutation-bound today

Of the 933 entries in `scripts/mutations/goal-tree.json`, six anchor inside the walk, and all six expect the
25-shape case. **No entry expects the main row-3 case** (`UNREAD_AUDIT's errors-key and src-key columns equal
collect's assignments`). Nothing proves that deleting a literal row, or adding a mark, turns the identity red.
The rebuild adds those.

### E7 — `bucket()`: the hole is one branch, and it is on the placement axis

`misc.py`, a leaf merged by a PR on 10-30, drawn at 12-22: with `inflight` (ledger read, a live follow-up entry)
`bucket` returns `now`; without it (ledger unread) it returns `older`. `VISIBLE` is
`('now', 'parked', 'queued', 'recent')`, so the unread leaf is folded, and it carries no NOT READ, because
`scripts/goal-tree.py:1722-1723` warns only for `_LEDGER_FED_STATES` and `merged` by cell. Round 3's
2,912-pair differential (a lead; the single pair above was re-run here) reports that every unmarked difference
is of this kind: a landed leaf (merged by a PR, a subject or an agenda step's cells, or closed) whose in-flight
lift is lost.

`derive_thread` has four outputs the ledger feeds: `state`, `inflight`, `parked` and the detail text. The class
table at `scripts/goal-tree.py:1712-1721` enumerates `state` only. `parked` is covered by accident (bucket reads
it only for leaves that have not landed, whose states are all warned). `inflight` on a landed leaf is the gap.

## Recommended shape

**Row 3 becomes an observed identity.** `UNREAD_AUDIT` stays the hand-written, independent literal. It is held
to what the real `collect` returns, in both directions, instead of to a reading of `collect`'s source.

```
UNREAD_AUDIT (literal)  ──equal as sets──  marks OBSERVED in collect's return value
                                             ├─ MARK_WORLDS: one named world per listed mark + a control
                                             └─ every collect call the self-test makes (a tap)
collect ── seal at its one `return src` ──  an unlisted mark becomes one LISTED errors key, said in the header
```

It keeps the plan's independence requirement (an independent literal and an identity case) and strengthens it:
the other side of the identity is now the producer's behaviour, which no spelling can hide from.

Functions and cases replaced: `walk_marks` and both of its cases (`scripts/goal-tree.py:7742-7912`), and the six
mutations anchored in it. Added: `observed_marks`, `MARK_WORLDS`, the tap, the seal, and their cases.

### Ordered build list (test-first; a fresh Opus builder, one item at a time)

1. **`observed_marks(src)`**, pure, at module level next to `UNREAD_AUDIT`. Returns two sets per kind: keys
   PRESENT (any key in `src["errors"]`; any `src` key ending `_error`) and keys SET (present and truthy).
   Case first, at two distinct inputs in one case (an empty read and one with both kinds set).
2. **`MARK_WORLDS` and row 3a.** A table in the self-test: one named world per `errors` and `src` row of the
   literal, plus a control. Each world builds a temp root and a fake `run` and calls the real `collect` inside
   `_sibling_sweep()`. Row 3a asserts, each by name: every listed mark has a world; every world names a listed
   mark; each world SETS its mark; the control SETS none; no world has a key PRESENT outside the literal. Write
   the red corpus first: copies of `collect` with a shape inserted at an unconditional line must turn 3a red
   (take at least the eight non-plain shapes of E3). `worlds.py` in the scratch folder is a working sketch,
   not code to paste.
3. **The tap and row 3b.** For the length of the self-test, wrap the module's `collect` so every return value
   is passed to `observed_marks`. Row 3b runs LAST and asserts: no call had a key PRESENT outside the literal,
   and every listed mark was SET by some call. Red first: a case-local `collect` copy that sets a new key.
4. **The seal.** At `collect`'s single `return src` (`scripts/goal-tree.py:3095`): if `observed_marks` finds a
   PRESENT key the literal does not list, set one listed `errors` key (a new `UNREAD_AUDIT` row, kind `errors`,
   scope `both`) naming the unlisted keys. It never raises (`collect`'s contract). Being an `errors` key it
   reaches `cannot` (`:1892`), the header line (`:4696`), the page warning (`:5497`) and blocks logging with no
   new renderer code. Row 1 gains the row. Case: `collect` patched to set an unlisted `src` key says so in the
   print header and the snapshot is not logged. Skip this item if *not decided* 1 is answered "no".
5. **Retire the walk.** Delete `walk_marks`, its two cases and its six mutations. Rewrite the comment at
   `scripts/goal-tree.py:920` (it promises an AST walk). Add mutations, each expecting the case it names:
   a literal row deleted (expects 3a "no world names a listed mark" or 3b), `observed_marks` ignoring the `src`
   kind, ignoring the `errors` kind, 3a's unlisted check disabled, the tap disabled, the seal disabled. Update
   the count in `scripts/mutations/expected_mutations.py` with a note that states what was retired and added.
6. **`bucket()`, round 3 CL-1.** Case first, a differential: for a fixed set of leaves (one per state
   `derive_thread` returns, landed ones by each of the four routes) and a ledger entry naming each, derive once
   with the ledger read and once with `errors["ledger"]` set; wherever state OR bucket differs, the unread
   rendering must say NOT READ on a line that is drawn. It is red at `44291fe65` for the landed leaves. Then
   the fix chosen under *not decided* 3. Rewrite the class table comment as two axes (state, placement).
7. **Round 3 CL-4.** `scripts/mutations/expected_mutations.py:509`: the note reads "None retired; 1 re-bound
   (the r1 CX-1 silent queued line, same intent)". Folded into the same note item 5 rewrites.
8. **Plan fold** (the coordinator, not the builder): Task 7 row 3's text ("an AST walk of `collect` … any OTHER
   key shape FAILS the case by name"), the bounds line ("Task 7 row 3 walks `collect` only") and Task 8
   (`src["behind_error"]` now needs a `MARK_WORLDS` row, and 3a is what goes red without one).
9. **Gates.** The full self-test; `check-plan-code.py --anchors .`; the mutation manifests the diff touches
   with `--only`, never `--allow-long-local` and never the full `--mutate`.

Nine items. Items 1 to 5 are the redesign, 6 and 7 the fixes, 8 and 9 the close.

## What is not decided

1. **The seal changes runtime behaviour, which Task 7 did not plan.** *Recommend: build it.* An unlisted
   `errors` key is already said generically through `cannot`; an unlisted `src[*_error]` key is silent
   everywhere. The seal is the only thing that makes the E4 residue loud. Cost: about ten lines, one literal
   row, one case, one mutation.
2. **Keep a small source census as well?** A check with no totality claim: every plain
   `errors[<constant>] = …` in `collect` names a listed key. It would keep test-time detection of a plainly
   spelled mark on a path no case runs. *Recommend: no.* It re-admits source reading, it needs the one-element
   `for key …` loop at `:2956` resolved or unrolled, and the tap plus the seal cover the same ground.
3. **Round 3 CL-1: what the owner sees for a landed leaf when the ledger is unread.** (a) Mark every landed
   leaf `ledger_unread`: honest, and it unfolds every old merge of the tree whenever the ledger fails. (b) Keep
   behaviour and state in the class table that the header says NOT READ. (c) The fold line itself says it: the
   `older` fold of `_goal_blocks` (`:4497-4511`) appends that work in flight on a folded leaf cannot be seen,
   driven by a second leaf flag that does not unfold. *Recommend (c)*: the warning sits on the one line that
   hides the leaf, and the tree keeps its shape. (b) is the fallback if (c) proves to touch the page renderer
   more than the text form. Either way item 6's differential case is the gate.
4. **A mark is defined by its name.** `observed_marks`, like the walk, sees only `errors` keys and `src` keys
   ending `_error`. `src["behind_unread"]` is invisible to both. *Recommend: write the convention next to the
   literal as the rule ("an unread mark is an `errors` key or a `src` key ending `_error`"), and leave it a
   stated bound.*
5. **Deleting a falsy mark key is not seen** (E3, last row). *Recommend: stated bound.* Nothing a reader sees
   changes.
6. **The commit trailer.** The brief names Opus 5.5; the harness attribution for this session names Fable 5.2,
   which is the model that wrote this. This commit uses the harness line.

### What was decided in this task and is written nowhere

- **A mark is a naming convention**, not a type (item 4 above). `src["fates"] = None` also means "not read" and
  is outside the audit.
- **The two kinds are not symmetric.** `errors` keys are said generically (`cannot`); `src[*_error]` keys are
  said only where a renderer was written for them. The literal's `kind` column encodes this and no text says
  why.
- **Row 1 never meets `collect`.** It renders a hand-built `src`. Row 3 is the only link from the literal to the
  producer, which is why its mechanism matters more than its line count suggests.
- **"Refuse, not resolve" was a claim of totality** (round 1). It was adopted in a fold and never written as a
  bound with the observation that would break it. Three rounds broke it.
- **A NOT READ may be said at three levels** (the leaf, the fold line, the header) and nothing says which level
  is owed when. Round 2 CX-1 chose the leaf for state; round 3 CL-1 is the same question for placement.
- **The scope column stays `both`** for marks whose sections exist on the page only.

## Stop condition for the redesign's own review

The redesign has failed, and the retreat below applies, if its review observes any of these:

- **(a) A spelling finding.** A reviewer writes a statement into a copy of `collect` that sets a new truthy
  `errors` key or `src[*_error]` key on a path a world or a case runs, and rows 3a and 3b both stay green.
  One such finding refutes the shape, not a branch of it.
- **(b) Enumeration returns.** A fold answers a finding by adding a recognised form, an AST node type or a
  special case to `observed_marks`, the tap or the seal.
- **(c) The worlds need production hooks.** Driving a mark requires a parameter or branch added to `collect`
  for the test's sake (patching a sibling inside a sweep, as today, does not count).
- **(d) The cases can pass for an ambient reason.** 3a or 3b is green when run alone, or when the tap is not
  installed, or 3b is green when it is not the last case.
- **(e) Two consecutive rounds** carry findings caused by the previous fold in `observed_marks`, `MARK_WORLDS`,
  the tap or the seal.

Findings that do NOT count against the shape: a mark on a path no case runs (the stated bound, covered by the
seal), a name outside the convention (*not decided* 4), and deletion of a falsy key (*not decided* 5).

**Retreat, pre-committed:** keep the literal and row 1; replace row 3 with the tap alone (the suite-wide
observation, measured at 20 of 20 sites) and file the rest as a backlog row. Do not restore `walk_marks`.

## What this review did not verify

- The recommended shape was prototyped from outside the module (`worlds.py`, `suite_obs.py`), not built in the
  self-test. Whether the tap composes with the mutation harness's per-case expectations is not run.
- The seal was not prototyped. Its reach through `cannot` is read from the code at the cited lines.
- Option (c) for CL-1 was not prototyped; the page renderer's fold was not read.
- Round 3's 2,912-pair differential was not re-run; one pair was.
- The 14 cases that fail under `sys.settrace` were not investigated.
- No mutation was run. Codex round 1 and round 2 review bodies were read through the coordinator documents only.
