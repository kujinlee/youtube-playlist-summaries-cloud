# Explain wave 3 Task 5: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: explain-w3-task5
halves:
  codex: ran
findings:
  - id: CX-1
    severity: MAJOR
    aim: deliverable
    fix_induced: true
    component: check-explain-waves.py
    disposition: fixed
    summary: "a failed first build behind a server that cannot start is NOT RUN at the links, where it was NOT MET"
```

REVIEW GAP: claude — alternation

FOLD: coordinator — the architecture review names the exact two lines and where they go; with them only the case, its mutation and the counts

**Thrashing, so the design was reviewed first.** Rounds 2 and 3 each carry a finding caused by the fix before it, in one component. The narrow architecture review
(`docs/reviews/architecture-review-2026-12-26-wave-3-acceptance.md`) finds that rounds 1 and 2 were one fault, a fact about the first page read late from a shared
folder, and that their fixes already are the redesign that removes it. Round 3 is a missing branch, not that fault. A copy of the folder for each step was tried and
fails: the generator's output names the folder it was built in. The review also lists what each step writes that a later one reads, from one real run with every file
hashed: the only write that could hide a fault of the first page is a file added before the links are followed, closed in round 2.

**CX-1.** `first_followed` now answers "no links" for a page that was not built and starts no server. The links target then says NOT MET, by the build, as before.
The coordinator ran the real target twice: the generator and the server both broken gives NOT MET, "first build: no page"; the server alone broken gives NOT RUN.

**The new case differs from the one the review drafted.** That one passed the same stand-ins at every call, which the fixture-variation check refuses. The case now calls
`first_followed` at three pages. What the whole target says was seen in the two real runs above, not in a case.

**Run by the coordinator at the fold:** the suite passes (369); the new mutation and the one on late following are killed; one real acceptance is accepted, rc 0, and
leaves no HOME. Not run: the older mutations, `--wave 3 --run`, wave 2's real acceptance, the full gates before a push.

**The loosening answer** is round 1's declined CX-3 again (wave 2's port finder, a stand-in for cases only); no new evidence.

**The next round goes to Codex**, since the coordinator wrote this fold. It is the fourth bug hunt: a finding is filed unless it is a BLOCKER.
