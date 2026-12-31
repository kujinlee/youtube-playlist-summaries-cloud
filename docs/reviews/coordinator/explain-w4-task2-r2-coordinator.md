# Explain wave 4, Task 2: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: false
subject: explain-w4-task2
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX2-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: page guard
    disposition: declined
    summary: "With a valid runner in the running tree, a malformed registration in the main checkout is not named."
  - id: CX2-2
    severity: Major
    aim: deliverable
    fix_induced: true
    component: cases of cut 1
    disposition: declined
    summary: "The runner's case makes the failure marker by calling mark_pages itself, not through a failing run."
```

REVIEW GAP: claude — alternation

Codex read `5bcf7a227`, which holds the round 1 fold: NOT CONVERGED, no Blocker, two Majors. Both are declined with a reason, so no code changes and the code it read is the code that merges. The Blocker of round 1 is closed: Codex found no direct run that replaces a served page.

**CX2-1, declined.** Its own output shows the run refused, with nothing logged or written. The refusal names a tree whose runner works, so what it tells the reader to run is right. The guard asks "does either tree register a runner"; one yes answers it. The broken file in the main checkout is named by the next run made there. What was wrong is the claim in the review's prompt, which promised more than the ruling of round 1: a registration that is READ and refused is named with its tree.

**CX2-2, declined.** The case asks WHERE the marker lands beside the page and the fragment, for two page roots. That a failing run makes the marker is held by other cases of the same suite, and the mutations "backlog #493: main never marks the pages a run did not rebuild" and "backlog #493: a CANNOT RUN marks no page, though none was rebuilt" go red when that call is dropped.

**Loosening.** Codex names one in five of its seven answers: a direct run to the served path passes where neither tree registers a runner. It is what the approved specification asks for (question 1, answer B), and this repository registers one.

The bet in the decision log named one way to lose: a direct run in this repository can still replace the served page. None was found. The review ends here.
