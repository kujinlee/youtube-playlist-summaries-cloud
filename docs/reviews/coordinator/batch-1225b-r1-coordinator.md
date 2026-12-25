# Batch of 12-25, the joined tree: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: batch-1225b
halves:
  codex: ran
  claude: gap
findings:
  - id: CX-1
    severity: BLOCKER
    aim: deliverable
    fix_induced: false
    component: check-rm-backup.py in_scratch
    disposition: refuted
    summary: "the older scratch layout is exempt under any project folder that carries this session's id"
  - id: CX-2
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: check-shipping-sets.py
    disposition: fixed
    summary: "the edge pin was 483, the joined tree has 485 edges"
```

REVIEW GAP: claude — each part had its own Claude half; round 2 of this subject is the Claude half over the joined tree

FOLD: coordinator — one pinned pair and its history line; no logic changes.

**CX-1, refuted.** The rule asks for `<temp folder of this user>/<project>/<session id>/scratchpad`, and the session id comes from the hook's own
payload and must be a full UUID (`SESSION_ID`). A folder with this session's id under another project name is still this session's scratch folder:
Claude Code names the project part after the working directory. The probe in the review used the current session's id in both paths. Master
exempts any path anywhere that contains `/<session id>/scratchpad/`, so the new rule is the narrower one.

**CX-2, fixed.** 483 was measured on the split-runner branch. The nightly-start branch added two edges, and nobody measured the join. The pin is now
(485, 57abc78048316dc7) and names both; the suite passes 241 of 241.

**Not taken as a full reading.** The review ran about three minutes and lists claims A, C, D and F as not completed. Round 2 is asked for exactly those.
