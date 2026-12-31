# Backlog #1089: round 5 ruling (coordinator)

```yaml
round: 5
fixes_nontrivial: false
subject: features-note-1089
halves:
  claude: alternation
  codex: ran
findings:
  - id: CX5-1
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: the goal tree's refusal of a direct run
    disposition: declined
    summary: "Where no page runner is registered and no page root is set, a direct run replaces the page in the home folder, which another project may have built."
```

REVIEW GAP: claude — alternation

Codex read `5c2342491` for the two-line fix: the case of backlog #1089 joins `W3_SUITE_LISTS`, and its count goes from 132 to 133. The fix holds: both wave 3 targets are MET, no other list or count is behind, and the gate got no looser. The bet held for the fix.

FOLD: coordinator — the two lines were written by the coordinator, so Codex read them.

**Declined, CX5-1.** What it shows is true. It is not a defect of this branch:

- The plain command builds the page where no runner is registered: that is question 1, answer B, of the wave 4 specification, approved by the owner on 2026-12-29. The proposed fix, to refuse the home folder also there, takes that answer away from every project that has set no page root.
- Round 1 of Task 2 had the same point as a Minor, declined there; the comment above the refusal states it.
- In this repository a runner is registered, so its served page is refused as before, also from a worktree whose branch lacks the registration.

What the specification does not say is that two projects on one machine, both without a page root, replace each other's page. No second project has one yet. A narrower repair (refuse only when the page there was built by another project) is filed as backlog #1131.

**Loosening.** Five of the seven flagged lines name CX5-1, one and the same narrower refusal, approved as above. Two are not a loosening.
