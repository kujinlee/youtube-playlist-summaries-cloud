# Backlog #1087: round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: record-paths-1087
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX-1
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: check-plan-code selection fixture
    disposition: filed
    summary: "the comment beside the new example gives the wrong reason: the naming rule alone would select six targets, and rule 7 is what makes it the whole manifest; filed as backlog 1093"
```

REVIEW GAP: claude — alternation

FOLD: coordinator — the change under review was one fixture and one case, named exactly by the failing shard; nothing else was edited.

**Why there was a round 4.** Shard 30 of PR #810 went red: the mutation "backlog #978: an UNDECLARED .md path is taken as DATA with no readers" was caught, but not by the case it names. Backlog #1087 had made the stale check reach the example that case used. Rounds 1 to 3 re-ran the new and re-bound mutations only, and missed it.

**What was run.** The 72 mutations whose edit is in a function this branch changed, or whose name holds #978, #980 or #1087: each caught by the case it names. Codex applied the failing one by hand before and after the change and saw the named case join the red ones. It also named one mutation outside the 72, "#565 r1 Claude M1", and ran it: its case catches it.

**The bet of this round held:** the one finding is MINOR, and no other mutation of the changed functions is missed by its case. The finding is filed and not fixed, by the round cap.

Not run in any round: the whole sweep, and Linux. CI covers Linux, and the nightly sweep runs every manifest.
