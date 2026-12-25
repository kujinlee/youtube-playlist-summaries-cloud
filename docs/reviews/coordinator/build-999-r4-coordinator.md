# Backlog #999, a plan's tasks named by merged subjects: round 4 ruling (coordinator)

Round 4 alternates, so only the Codex half ran, on head `e10f5b723`: NOT CONVERGED, two Minors, no BLOCKER. This is the
fourth bug hunt, so under the round cap both are filed, as backlog #1036. Both were reproduced by the coordinator.

REVIEW GAP: claude — alternation

```yaml
round: 4
fixes_nontrivial: false
subject: build-999
halves:
  codex: ran
  claude: gap
findings:
  - {id: CX4-1, severity: Low, aim: deliverable, fix_induced: true, component: plan-landed, disposition: filed, summary: "a date inside a longer number is removed, leaving a leading digit read as a task"}
  - {id: CX4-2, severity: Low, aim: deliverable, fix_induced: false, component: plan-landed, disposition: filed, summary: "a range endpoint over 4,300 digits raises instead of naming nothing"}
```

The reviewer's MINOR reads `Low`, the word the round header takes.

| Finding | Ruling |
|---|---|
| CX4-1 | Filed. `Tasks 12026-12-23` names 1. Before the round 2 fold it named 23, also wrong, but the 1 comes from the date rule that fold added, so it is marked fold-caused. No subject on master holds a number of five or more digits followed by a dash and a digit. |
| CX4-2 | Filed. The same input raises on `966c4e4f2`. |

**This half was thin, and that is a limit on what it shows.** It finished in 84 seconds. It ran the goal-tree suite
(1066/1066), the anchors and the 14 of 18, and answered the three flagged lines "not a loosening". It says nothing of the
overlap check, the exit codes, the new mutations or false sentences, which it was asked about. Round 3 covered the overlap
check and the mutations at length; the code is unchanged since then.

**Thrashing or prose floor?** Prose floor. Rounds 3 and 4 each hold one finding traced to the round 2 fold: a sentence
in round 3, and an input no subject carries in round 4. Neither comes from the fold of the round just before it, since
round 3's fold changed only wording.

**The bet written before this round** held: no BLOCKER, no Major, and none of its failure observations occurred.

## Architecture review, and its ruling (2026-12-24)

`check-review-decision.py --subject build-999` answered ARCHITECTURE_REVIEW, so the review ran:
`docs/reviews/architecture-review-2026-12-24-plan-landed.md`. It recommends KEEP, with one small change made later.

**Accepted.** The slice goes on as written, and its reviews stop here. Backlog #1036 is fixed as the one-pass reader the
review describes, in its own branch. After that, a grammar finding is filed unless a subject on master shows it.

The coordinator checked these claims by running them at `c3928c463`: `Task 3rd pass` names `3r`; `Tasks 1-1-1` names 1;
1 of 112 committed plans declares `lands-as`; the subjects of PR #734 and PR #735 name no task. The prototype's
comparison with the shipped reader was not re-run here.

The decision script still answers ARCHITECTURE_REVIEW after the review. That is left as it is.
