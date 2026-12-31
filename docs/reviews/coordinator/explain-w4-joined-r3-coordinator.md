# Explain wave 4, Tasks 3 to 11 joined: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: explain-w4-joined
halves:
  claude: ran
  codex: alternation
findings:
  - id: CL3-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the wave 4 rules
    disposition: fixed
    summary: "The target w4-served sends a header written in the check, so it stays MET when the page's script sends another one."
  - id: CL3-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the lookup of the default branch
    disposition: fixed
    summary: "The printed repair fails where the remote's HEAD names a branch that the remote does not have."
  - id: CL3-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the needs-you skill
    disposition: fixed
    summary: "The skill says that the plain command prints NEEDS YOU, and only --print does."
```

REVIEW GAP: codex — alternation

Claude on 20ad0ed1d: NOT CONVERGED, no Blocker. Folded in 53eaa5cb5.

**CL3-2, fixed by asking less, not by one more condition.** The repair ended in `git remote set-head origin -a`, which asks the remote for its HEAD. That fails exactly where the remote's HEAD is the broken part. It now names the branch: `git remote set-head origin <default-branch>`. The words are one constant that every message reads, so the message about a branch that origin no longer has is right too. A case takes the commands out of the printed sentence, runs them on a remote whose HEAD names no branch, and looks again, for `main` and for `trunk`. A mutation puts `-a` back.

**CL3-1, fixed by the words.** The rule's docstring now says that the header is the server's, and that goal-tree.py's suite holds the page to it.

**CL3-3, fixed.** The skill names `--print`.

**Is this thrashing?** No. CL3-2 is in the component of CX2-1, and is not caused by its repair: the state was refused with a repair that failed before round 1, after round 1 and after round 2. But the bet of round 2 (no Major in this lookup) is LOST. Two repairs in a row added a clause for the state just reported, so this one removes the step that could fail. If round 4 finds the repair wrong again, the component goes to an architecture review whatever the cause.

**What held.** All 31 required targets went NOT MET for a wrong product, except as CL3-1 says. The joins lost and doubled nothing. No gate is loosened beyond the owner's answer Q1 B.

**Not looked at by any round:** a remote over ssh or https, and another git than 2.49.0.
