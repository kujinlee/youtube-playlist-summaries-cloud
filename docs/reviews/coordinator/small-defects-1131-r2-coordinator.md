# Small defects 1131, 1132, 1135: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: small-defects-1131
halves:
  claude: alternation
  codex: ran
findings:
  - id: CX2-1
    severity: Blocker
    aim: deliverable
    fix_induced: true
    component: whose page the home folder holds
    disposition: fixed
    summary: "On the first build after this change a full disk leaves no page: the old one was deleted before the new one was written."
  - id: CX2-2
    severity: Major
    aim: deliverable
    fix_induced: true
    component: whose page the home folder holds
    disposition: fixed
    summary: "The lock is held on the owner file, which the refusal tells a person to remove, so two builds can hold it at once."
  - id: CX2-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: a slash command read back
    disposition: fixed
    summary: "A person who types both command elements still sees them shortened."
```

REVIEW GAP: claude — alternation

Codex on 4083ce57f: NOT CONVERGED. CX2-1 and CX2-2 were caused by round 1's repair.

**CX2-1 and CX2-2, fixed by a simpler design** (0ab42fd11, 609451fe2, 6bc384e2f). The lock is an empty file of its own that no message names and no code removes. The owner file is replaced whole. No build deletes the page or its fragment: when the owner changes, the owner file goes first and comes back last. A build that dies in between leaves a page without an owner, which is what a page of the version before looks like, and the next build of either project replaces it. By the builder's run of Codex's probes, the page after a full disk is the same byte for byte, and the second lock is refused.

**CX2-3, fixed** (0ab42fd11). The transcript's own `promptSource` field decides. By the builder's count, 198 of 198 typed texts have it and 0 of 4 commands do. Four is a small sample. If a later version of the harness adds the field to commands, they are shown with their tags, and nothing is lost.

**Brought in from the joined branch:** the entry of the compaction suite is one isolated block again. CI's isolation check refused it in both trees.

**The decision log's row of round 1 is corrected** from `redesign` to `accrete`: that repair added a lock and an owner file to the design it found. Round 2's repair is the redesign.
