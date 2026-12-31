# Explain wave 4 Tasks 9 and 10, the threads template and the command file: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: false
subject: explain-w4-task9
halves:
  claude: alternation
  codex: ran
findings:
  - id: CX2-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the goal-tree command file
    disposition: fixed
    summary: "Moving the threads file to its place can replace a broken link that stands there. Codex called it Major."
  - id: CX2-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the goal-tree command file
    disposition: fixed
    summary: "Where no snapshot exists the second command is refused, and the file speaks of a replayed snapshot."
  - id: CX2-3
    severity: Major
    aim: deliverable
    fix_induced: true
    component: the mutations of the copy command
    disposition: fixed
    summary: "A mutation's name claims a behaviour that the case which kills it does not hold."
```

REVIEW GAP: claude — alternation

Codex on 89a466af5: NOT CONVERGED. Three small repairs by the coordinator, in the commit before this one: two sentences in the command file, and one mutation's name with its growth row. No code and no case changed, so `fixes_nontrivial` is false.

**CX2-1, fixed, lowered to Minor.** A broken link holds no work, so nothing but the link is lost. But it says where the threads are, so the command file now stops there. `mv -n` was tried as the fix and does not help: on this Mac it replaces a broken link too.

**CX2-2, fixed.** In a new project the first refusal can come before any snapshot. The command file says what to tell the reader then.

**CX2-3, fixed by the name.** The mutation makes the command a plain `cp`, and the case that kills it compares the command's text. That is what it now says. That an existing file is kept is held by a case of goal-tree.py, which runs the printed command; a second such case in gen-features-page.py would hold the same helper twice.

**Claim B of round 1's question.** Codex saw wave 3's P3 go NOT MET with a plain `cp`: the red that was owed.

**Is this thrashing?** CX2-3 is the only finding that comes from a repair. The two others are about sentences of the command file: one stood there in round 1's text, one is older than the repair's wording. No component has two rounds with a finding of its own repair.

**Loosening.** The five lines Codex names again are Task 2's change, approved by the owner (Q1 B). Nothing in this subject is a loosening.
