# Explain wave 3 Task 4: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: false
subject: explain-w3-task4
halves:
  codex: ran
  claude: REVIEW GAP: claude — alternation, round 3 is Codex's, the coordinator having written the fold
findings:
  - id: CX-1
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: gen-features-page.py
    disposition: declined
    summary: "a file named goals with no extension, linking to another page, is served in place of goals.html"
  - id: CX-2
    severity: MINOR
    aim: deliverable
    fix_induced: true
    component: gen-features-page.py
    disposition: fixed
    summary: "the legend says the five newest commits, but the order is git log's and not strictly by date"
  - id: CX-3
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: gen-features-page.py
    disposition: fixed
    summary: "the legend says matches are links, but a commit is plain text in a project with no GitHub remote"
```

REVIEW GAP: claude — alternation

FOLD: coordinator — two findings about one legend sentence, each naming its fix; only that sentence and its held copy changed

**CX-1 is declined, and lowered from BLOCKER.** It needs a hand-made file with a page's name, no extension, and another page behind it. No generator writes one.
Whoever makes it has told the server to answer `/goals` with that other page, everywhere, so the link goes where the owner sent it. No page is lost, none
is written in a wrong place and nothing reports a false success. Round 2 declined the same file for the same reason.

**CX-2 and CX-3 are fixed**, in the page and in the held words together: at most five are shown, and matches are listed rather than only counted.

**The four loosening findings** are those of round 1, ruled there and in Task 3.

**Run by the coordinator at the fold:** the generator's suite, 126 of 126; the three page targets on real builds; every anchor resolves. The five mutations
of this task were killed at round 2's tree, and no line they touch has changed since.

**The loop closes here.** This fold changed words only. The tree that joins master gets its own review round if `check-review-recorded.py` asks for one.

**Thrashing or prose floor?** Prose floor: one finding came from round 2's fold, one legend phrase; round 2 had none caused by a fix.
