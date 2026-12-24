# Backlog #998, the owner stop inside the gate: redesign round 3 ruling (coordinator)

Round 3 alternates, so only the Claude half ran, on head `4fde201ba`: CONVERGED, with one Minor and one Nit. Neither is a
wrong exit code and neither was caused by a fold. Both are fixed all the same: the first left the remedy's own condition
uncheckable, the second refuted reasons this ruling's author had given for a decline.

REVIEW GAP: codex — alternation

```yaml
round: 3
fixes_nontrivial: true
subject: build-998-redesign
halves:
  codex: gap
  claude: ran
findings:
  - {id: CL3-1, severity: Medium, aim: deliverable, fix_induced: false, component: check-inventory, disposition: fixed, summary: "with no recorded answer, the stop asks whether an answered ask covers THIS checkpoint and prints nothing to tell"}
  - {id: CL3-2, severity: Low, aim: deliverable, fix_induced: false, component: check-inventory, disposition: fixed, summary: "two of the three reasons for declining CX2-1 are false for the exception path under --render"}
```

The reviewer's MINOR reads `Medium` and its NIT reads `Low`, words the round header takes.

| Finding | Ruling |
|---|---|
| CL3-1 | **Accepted.** After the stop line the gate prints the checkpoint's two id sets as they are now: the phase-1 rows and the rows at >= 3x. One function computes them, and the comparison with `fired_over` uses the same one. The line is printed on every path of the stop, not only the reported one, because whoever writes the ask needs it too: the needs-you skill now says an ask for this stop lists both sets, and to compare those. |
| CL3-2, and CX2-1 of round 2 | **Accepted; the decline is withdrawn.** The status stream is chosen in `main` before anything can fail. Under `--render` a load error and the unexpected-exception net print to stderr; without it nothing moved. |

**Fixed in `42643c3f1`.** No exit code changed. Cases 383 -> 386, each red before the code; mutations 202 -> 209, 7 new,
each killed by its named case on a copy beside a passing control. One older case ("a row that CROSSED the 3x line") read
any mention of the row after the word "different", which the new line would have satisfied; it now reads the clause that
names what moved.

**What this does not do:** the gate still does not read an ask's text. An ask that lists no sets, or the wrong ones, passes
as before; the comparison is the reader's.

**Thrashing or prose floor?** Neither. No finding of rounds 2 or 3 was caused by a fold, so the arming condition (two
consecutive rounds of fold-caused findings) is not met; and both findings here needed code, so it is not the prose floor.

The bet written before this round is LOST: it said nothing open would need code. Of its named failure observations, the
refuted decline reason was produced (CL3-2), and the remedy that turns the gate green without the owner's answer was
produced in part (CL3-1: a person had to record the old answer over today's sets by hand).
