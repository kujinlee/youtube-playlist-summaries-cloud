# Explain wave 3, features page plan: round 5 ruling (coordinator)

```yaml
round: 5
fixes_nontrivial: false
subject: explain-w3-page-plan
converged_plan: docs/superpowers/plans/2026-12-25-explain-plugin-wave-3-page.md c51b6d3e684b9a12eae068fbd1bfc276aa941554
halves:
  codex: gap
  claude: ran
findings:
  - id: CL-1
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: composer-guard
    disposition: filed
    summary: "with the composer absent or raising on import, the plan does not say an existing page with its tray must be kept"
  - id: CL-2
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: composer-guard
    disposition: filed
    summary: "K15 needs --out, and K16's raising composer must load and then raise"
  - id: CL-3
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: page-root
    disposition: filed
    summary: "a relative root used from a subfolder loses the tray on a first build"
  - id: CL-4
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: composer-guard
    disposition: filed
    summary: "the fragment's name for an --out other than features.html is not stated"
  - id: CL-5
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: footer
    disposition: filed
    summary: "the case count in each script's docstring is a third pin"
  - id: CL-6
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: comments
    disposition: filed
    summary: "regen-pages.py holds three more notes that cut J makes false"
```

REVIEW GAP: codex — alternation

**No BLOCKER, so the plan has converged at the round cap.** This is the 5th bug hunt. All six findings are filed as backlog #1077, and the
plan's text is unchanged: the bytes recorded above are the bytes round 5 read.

**CL-1 is binding on the builder, not optional.** Spec P8 forbids replacing a page that has its tray, and the plan leaves one path to it open.
Backlog #1077 states the rule and the case. The Task 2 and Task 3 briefs carry the row whole, and each task's own review checks it.

**The two loosening ids are answered here.** c648ae32c940 and 87d62672d29a: a dispatch passes with the plan marker present once a merged round
records the plan's present bytes as converged. That is the purpose of backlog #954, and `check-plan-gate-marker.py` refuses on anything it cannot read.
