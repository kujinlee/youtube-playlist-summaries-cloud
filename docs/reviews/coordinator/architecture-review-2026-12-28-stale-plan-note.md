# Architecture review (Phase 6, narrow): the stale-plan note (`plan-age-1096`, backlog #1096)

**Verdict: LAND WITH A NAMED SMALL EDIT.** The note's design is sound and no finding of rounds 2 and 3 is a fault
of what the note says. The three fix-induced findings come from the note's TESTS: a hand-written stand-in for
goal-tree, and a mutation that has to invent a fault. The edit below is five lines in two files, test and manifest
only, and removes the stand-in's part of the cause. Moving the note's code is not worth its cost.

**Subject:** `scripts/check-stalled-work.py` (`agenda_stale`, `agenda_item`, `agenda_facts`, their cases) and
`scripts/goal-tree.py` (`plan_stale`, `plan_overage`, `plan_done`, `late_text`) at `a2b4e1089`. **Armed by** rounds 2
and 3, each with a fold-caused finding in `stale-plan note`. Runs: a scratch clone, scratch `HOME`, now deleted.

## 1. Each fix-induced finding: design, tests, or one edit
| Finding | Fault of | Evidence I ran |
|---|---|---|
| CX2-4 | the tests' design | At `eb799c156` I removed `and not plan_done(ag)` from `plan_overage` in goal-tree.py: the hook suite stayed 383/383. At `a2b4e1089` the same fault turns the new case red, alone (383 passed, 1 failed). So the hole was real and wider than reported: the hook held nothing about a finished plan, neither its text nor its age. |
| CX2-5 | one edit | A comment and a mutation's name kept the old implementation's words. No code path is involved. |
| CX3-1 | the tests' design | The manifest's finished-plan mutation, applied at `a2b4e1089`: 382 passed, 2 failed. The second is `#647: the subject is read off the goal-tree GIVEN`, with `AttributeError: 'types.SimpleNamespace' object has no attribute 'plan_done'`. |
| CX2-1 (other component) | one edit | Shares a cause with CX2-5 and CX2-3 only: round 1's fold changed code and left the words around it. It shares nothing with CX2-4 and CX3-1. |

Two causes, not one:
- **Words that lag a fold** (CX2-1, CX2-3, CX2-5). This is the prose floor. No redesign removes it.
- **A rule in one file, tested from another** (CX2-4, CX3-1). The rule "a finished plan is not stale by age" is one
  clause in goal-tree.py. `check-plan-code.py` refuses a manifest entry whose `file` is not the manifest's own script
  (`e.get("file") != target`, in the manifest loader). I counted entries that cross files in all 126 manifests: 0.
  So a hook mutation for that rule cannot remove the clause. It must ADD code to the hook, here a call to
  `gt.plan_done`. The stand-in goal-tree listed three functions by hand and lacked that one.

Round 3's reading of the sweep rule is right: the comment above the `expect` check says "A mutation may legitimately
break several behaviours". Two red cases with one named is a kill.

## 2. Can a redesign remove the cause
**The stand-in: yes, in three lines.** Make it the real goal-tree with one function replaced. Then it has whatever
`agenda_stale` calls, today and after the next change. This is the edit I recommend, with one case renamed (section 4).

```diff
-    GT_STUB = types.SimpleNamespace(
-        snap_agenda=lambda snap: ("ok", {}), late_text=lambda names: ", ".join(names),
-        plan_stale=lambda snap, ag, now: {"merges": [], "late": ["PR #7"], "age": None, "unread": None})
+    # the REAL goal-tree with ONE function replaced, so the stand-in has whatever else agenda_stale calls (r3 CX3-1)
+    GT_STUB = types.SimpleNamespace(**dict(vars(GT), plan_stale=lambda snap, ag, now: {
+        "merges": [], "late": ["PR #7"], "age": None, "unread": None}))
```
In the case name and in its `expect` line in `scripts/mutations/check-stalled-work.json`, replace
`a plan whose every step is done gives the note no fact, neither a late merge nor an age past 24 h` with
`a plan whose every step is done, and whose one merge a step names, gives the note no fact: no late merge, and no age past 24 h`.
Tried, both together, at `a2b4e1089`:
| Run | Result |
|---|---|
| hook self-test, no mutation | 384/384 |
| the finished-plan mutation | 383 passed, 1 failed: the named case only |
| `agenda_stale reads its own goal-tree, not the one given` | 383 passed, 1 failed: the stand-in case, as named |
| `check-plan-code.py --anchors .` | every anchor resolves once, 126 manifests |

Cost: 5 lines changed, 0 cases added, 0 mutations added, no production statement. One suite run is 48 s.

**Should `agenda_stale` exist, or should goal-tree.py make the note: not now.** `agenda_stale` is the only place
where "no agenda", "malformed agenda" and "which facts are worth a line" are decided for the hook. Five mutations
anchor inside it and nine cases call it. Moving it into goal-tree.py would remove the invented mutation, since the
finished-plan clause would then be in the mutated file. It would cost five mutations re-anchored in a second manifest,
nine cases moved, both pins in `expected_mutations.py`, a new line in `sweep-growth.jsonl`, and a non-trivial fold in
the armed component, so a further review round at the cap. The goal-tree suite is no cheaper per mutation: 53 s
against 48 s, measured. It buys the removal of one mutation that now kills cleanly. I did not prototype the move;
these counts are read from the manifest and the case list, not from a run. The manifests' cross-file rule is the
deeper cause, and it is not this branch's to change.

## 3. What would show this verdict wrong
- A later finding in this component that is a fault of the note's OUTPUT: a wrong line, a silent clear, a forged
  field. Rounds 1 to 3 hold one such (CX1-5), and round 1's redesign removed it.
- The next change to `agenda_stale` needs a second invented mutation, or breaks the stand-in again: then move it.
- The edit, applied on the branch tip, gives any result other than the four rows above.

## 4. Decided here and not written down
- **A finished plan is still stale by a merge that no step names.** Only its AGE is exempt. I ran a plan with every
  step merged and one unnamed merge after it: the note says `backlog #40 (merged 11-04 10:00) merged after the plan
  was set; re-plan it`, at 24 h and at 49 h, and the page prints its STALE line and "every step is done" together.
  The round 2 case is named as if a finished plan gives no fact at all. Its fixture has one merge, and a step names
  it. The rename above says what the fixture holds. No case holds the finished plan with an unnamed merge.
- **The hook's finished-plan case is the only hook case that fails when goal-tree's clause is removed**, and no
  manifest entry can say so, because of the cross-file rule. Its kill is attributed to an invented fault instead.
- **The stand-in case proves one thing only: that `plan_stale` is taken from the goal-tree given.** With the edit,
  `snap_agenda` and `late_text` are the real ones there. No mutation asked more of it before.
- **How a sweep kill is counted** (named cases red once, others allowed) is in the harness's comment and in no
  review prompt; round 3's prompt asked for more.

## NOT RUN
- `check-plan-code.py --mutate`, whole or partial: I applied three faults by hand with my own runner.
- The goal-tree suite under any mutation; the move of `agenda_stale`; any document guard; anything on GitHub.
- `check-review-recorded` and `pre-ci-gates.py` on a tree with the edit. The edit changes a reviewed script after
  round 3, and whether the final-tree gate then asks for more is NOT VERIFIED.
