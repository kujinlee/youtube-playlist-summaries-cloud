# Plan-gate marker, recorded convergence (backlog #954): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: build-954-plan-converged-record
halves:
  codex: ran
  claude: ran
findings:
  - id: CX-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: git-reading
    disposition: fixed
    summary: "a local replacement ref makes git answer with a record that origin/master does not hold"
  - id: CX-2
    severity: High
    aim: deliverable
    fix_induced: false
    component: refusal-text
    disposition: fixed
    summary: "the by-hand steps delete the marker while an unreadable plan path line is still in it"
  - id: CL-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: rule-cases
    disposition: fixed
    summary: "five weakenings of the rule that open the gate leave the suite green"
  - id: CL-2
    severity: Low
    aim: deliverable
    fix_induced: false
    component: round-placing
    disposition: fixed
    summary: "a newer round whose file name is off the pattern is passed over although its header names the subject"
  - id: CL-3
    severity: Low
    aim: deliverable
    fix_induced: false
    component: git-reading
    disposition: fixed
    summary: "the same as CX-1"
  - id: CL-4
    severity: Low
    aim: deliverable
    fix_induced: false
    component: refusal-text
    disposition: fixed
    summary: "a plan that proceeds at round 3 with filed findings has no written way to clear the marker"
  - id: CL-5
    severity: Low
    aim: deliverable
    fix_induced: false
    component: git-reading
    disposition: fixed
    summary: "a submodule entry or a missing blob gives a traceback in place of a reason"
  - id: CL-6
    severity: Low
    aim: deliverable
    fix_induced: false
    component: refusal-text
    disposition: fixed
    summary: "a plan armed from a removed worktree refuses for good and the text does not name the case"
  - id: CL-7
    severity: Low
    aim: deliverable
    fix_induced: false
    component: record-reading
    disposition: fixed
    summary: "a second record in another YAML spelling is not seen and a quoted one counts"
  - id: CL-8
    severity: Low
    aim: deliverable
    fix_induced: false
    component: plan-path
    disposition: fixed
    summary: "three clauses that no wrong pass depends on"
```

Both halves ran the suite (90/90). None of the findings is fix-caused (first round of the redesign).

**CX-1 and CL-3 are one defect: High.** Codex gave it BLOCKER, Claude MINOR. The bet's failure observation is met by its
letter: a dispatch is allowed on a record that origin/master does not hold. It is not BLOCKER because it needs a
replacement ref written on purpose in this clone, which a fetch does not bring, and whoever writes one can as easily
delete the marker. The fix is one entry in one place.

**CX-2: High, accepted.** The text tells the reader to throw away a refusal.

**CL-1: High, accepted.** The shipped rule is right in all five. This branch loosens a gate, so its cases must notice
the rule weakening.

**What the fold must do.**

1. `git()` sets `GIT_NO_REPLACE_OBJECTS=1`. A case replaces a round's blob and one replaces the commit; both refuse.
2. The refusal text says: delete the marker only when neither a `plan: ` line nor an `unreadable plan path` line is left,
   and says how an unreadable line is resolved (find the plan it stood for, check it by hand, delete that line). Look
   for the same instruction everywhere else it is written and correct each.
3. Five worlds, each through `on_master` and `report`, one per row of CL-1's table, each with a mutation entry.
4. A file with no owner whose header declares a subject counts as an unplaceable round of that subject, so it refuses.
   Measure on origin/master how many plans that changes (Claude found one such file). If a real finished subject would be
   blocked by it, stop and report before going on.
5. An answer from git that is not a blob with a size becomes `Unknown`, with the object named.
6. The refusal text names three more cases, a short line each: a plan that proceeded with filed findings, a plan whose
   worktree was removed, and the by-hand way out of both (check it, delete its line). The checklist says the first one too.
7. The docstring's bounds say that the header is read line by line and not as YAML, so a second record in another
   spelling is not seen. No new parsing.
8. The three clauses stay, because they give the reader the true reason. The docstring says that this is their purpose
   and the three control and separator cases become one.

**Loosening.** Both flagged lines (c648ae32c940, 87d62672d29a) are the change that backlog #954 asks for: a dispatch passes
while a marker exists when every plan it names is finished.

**Not verified by either half:** what the harness does when the dispatch hook runs out of its own time.
