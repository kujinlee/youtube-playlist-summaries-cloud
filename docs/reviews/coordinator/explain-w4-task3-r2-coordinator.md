# Explain wave 4, Task 3: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: explain-w4-task3
halves:
  claude: alternation
  codex: ran
findings:
  - id: CX2-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the backlog page compared
    disposition: fixed
    summary: "The Built stamp is not found where the zone's short name holds a small letter, as ChST of Guam does."
```

REVIEW GAP: claude — alternation

Codex read the tree at `e23c6de3e`: NOT CONVERGED, one Blocker.

**CX2-1, fixed. Ruled Minor, not Blocker.** The finding is true: two equal pages are called NOT MET. I asked this Mac for the short name of every zone it knows, in January and in July: 598 zones, 86 names, and `ChST` is the only one the pattern misses. So the target is wrongly red on a machine whose zone is Guam or Saipan. CI runs in UTC, and nothing here is said falsely to a reader of a page. The pattern takes small letters too, and the case holds `ChST`.

It is what round 1's CL-5 left undone, not something that its fix broke: the pattern before that fix missed this name as well.

**The bet of round 1 is lost.** It said that no required target would be shown red for an unchanged page, and this one was.

**Loosening.** Not one. Codex calls the setting aside of the age's words a loosening against the state before the fix. That state was never in master, and round 1 ruled the change: the time that the words are made from is still compared.

FOLD: coordinator — CX2-1, with the fix that the finding names, in `scripts/check-explain-waves.py` alone. Round 3 goes to Codex again: the reader must not be the side that wrote the fix.
