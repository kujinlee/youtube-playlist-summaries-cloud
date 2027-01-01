# The goal tree page with an older git (backlog #1144): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: false
subject: git-too-old-1144
halves:
  claude: ran
  codex: ran
findings:
  - id: CX1-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: what an old git passes over
    disposition: declined
    summary: "A dangling and a looping symbolic ref give no warning with an old git."
  - id: CX1-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the words from 2.47 on
    disposition: fixed
    summary: "When the version command times out too, the message has more words than before."
  - id: CL1-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: what an old git passes over
    disposition: fixed
    summary: "A ref file whose name begins with a dot and the private refs of another worktree are silent too; docstring and row name only one kind."
  - id: CL1-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the cases
    disposition: fixed
    summary: "One new case expects git's word fatal and is red in German and French."
  - id: CL1-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: what an old git passes over
    disposition: fixed
    summary: "Any word on stderr counts as a warning, GIT_TRACE's too; now stated."
  - id: CL1-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the words from 2.47 on
    disposition: fixed
    summary: "The same as CX1-2."
```

Both halves on bf2bd3b29. Codex: NOT CONVERGED over two Majors. Claude: CONVERGED with four Minors, after runs with real gits 2.39.5, 2.43.0, 2.49.0 and 2.56.1.

**CX1-1, declined.** It is no loss against the newer git. I planted both refs in a scratch repository under git 2.49.0: `git refs verify` ends with 0 and says nothing for `ref: refs/heads/absent` and for `ref: refs/heads/loop`. The Claude half found the same for a dangling `origin/HEAD` with 2.56.1. What `refs verify` passes, the page passed before this change.

**CX1-2 and CL1-4.** The refusal stays; the added words say that the version could not be read, which the claim on unreadable versions asks for. The row now says when they appear. No Major.

**CL1-1 and CL1-3.** The docstring and the row name the three kinds, and the docstring says that any word counts. No code changed for them: git makes none of the three, and a wrong name for the cause errs to the safe side.

**CL1-2.** The expected text ends before git's own word. The rest of the message is the script's and is not translated.

The one changed line of code is in a case. It is read again in the round on the joined branch.

**Thrashing or prose floor?** Neither: this is the first round.
