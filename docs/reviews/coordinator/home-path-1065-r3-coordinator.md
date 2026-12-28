# Backlog #1065: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: false
subject: home-path-1065
halves:
  claude: ran
  codex: alternation
findings:
  - id: CL3-1
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: check-plan-code
    disposition: declined
    summary: "A replacement holding a lone surrogate and no home path passes --anchors, then --mutate crashes mid-run instead of at load."
```

REVIEW GAP: codex — alternation

**The loop is closed at 54e731552**, whose code is that of 2962893ac. Claude refuted none of the seven claims, and ran what round 2's ruling had only read: an entry with no edits is reported SURVIVED, rc 1. The bet of this round held.

Its one finding is declined for this branch: it fails closed, no manifest holds such a text, and it is one more shape for the loader's check, so it is added to backlog #1098.
