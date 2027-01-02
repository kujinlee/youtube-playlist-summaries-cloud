# Explain wave 5 Task 2 (backlog #1147): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w5-task2
halves:
  claude: ran
  codex: ran
findings:
  - id: CX1-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: write_page of gen-goals-page.py
    disposition: fixed
    summary: "When the page's rename fails after the fragment's, the fragment is of the new build and the run does not say so."
  - id: CL1-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: write_page of gen-goals-page.py
    disposition: fixed
    summary: "The same fault as CX1-1, also shown with a locked page; the docstring and the case's name say that nothing changes."
  - id: CL1-2
    severity: Major
    aim: instrument
    fix_induced: false
    component: the three goals rules of check-explain-waves.py
    disposition: fixed
    summary: "The rules stay MET on an observation without home, wrote, calls, page or before; the plan asks for NOT MET."
  - id: CL1-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: main of gen-goals-page.py
    disposition: fixed
    summary: "With the composer absent or broken the plain command ends in a traceback; the start commit printed a FAILED line when it was absent."
  - id: CL1-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the page writers of the four generators
    disposition: filed
    summary: "The writing of the page and its fragment is copied from the features page, which has the faults CL1-1 and CL1-3 too; backlog #1161."
```

Both halves on f791ecd37: NOT CONVERGED. Codex: one Major. Claude: two Majors, two Minors. CX1-1 and CL1-1 are one fault, found by each half alone.

**CX1-1 and CL1-1, agreed; the fix is to say it, not to undo it.** Two renames cannot be one step, and putting the old fragment back is a third step that can fail too. The FAILED line names the fragment that is of the newer build, or that stands alone; the docstring and the name of the case say what happens. The next build repairs the pair, as the docstring says already.

**CL1-2, agreed.** No fetch of today leaves a field out, so no answer is wrong today. It is a Major because the plan names this behaviour for each rule.

**CL1-3, agreed as a Minor.** One FAILED line in place of the traceback.

**CL1-4, filed.** The plan named the features page as the model, so the copy was asked for. By reading, `scripts/gen-features-page.py` renames in the same order and catches only `SystemExit` around `default_out()`. One shared writer is its own piece of work.

**The bet is lost in one of its three parts:** a failed build can change a file. The other two parts held, and the count held: no Blocker, two Majors as ruled.

**Flagged lines.** 71 of 78 "not a loosening". Codex calls the other seven a finding: an absent backlog data file is taken as empty. That is what the spec of wave 5 asks for, and the Claude half says so too. The words of both halves agree that no other check passes what the start commit refused.

**Thrashing or prose floor?** Neither: this is the first round.
