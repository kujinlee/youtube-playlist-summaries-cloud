# Transcript titles (backlog #973, #974, #975): round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: build-transcript-lows-1224
halves:
  codex: ran
  claude: "GAP: alternation"
findings:
  - id: CX-1
    severity: Low
    aim: deliverable
    fix_induced: true
    component: refresh-answers
    disposition: fixed
    summary: "the account promises that the next Refresh asks again for the failed titles, and a full call budget can leave them out"
  - id: CX-2
    severity: Low
    aim: deliverable
    fix_induced: false
    component: refresh-answers
    disposition: declined
    summary: "a reader who closes the page before the 409 arrives sees no account of the pass on the old page"
```

REVIEW GAP: claude — alternation

The Codex half ran the suite green (149/149).

**CX-1: Low, accepted, fix-caused.** The sentence came with round 1's fold. With 60 newer sections due, the next pass
spends its whole budget on them. The account must not promise what the next pass does.

**CX-2: Low, declined.** Nothing is lost but a message: the titles are kept and the next Refresh shows them. The person
has to press Refresh and leave before the answer. Saving the account in the shared state from outside the lock would also
race with the build that holds it, which clears that state when it ends.

**What the fold must do.**

1. The words in brackets say the failed ones are still due and that a later pass may call the model again for them, and
   promise nothing about the next press. One case with two failed counts already covers the text; its expected strings move.
2. `pass_note` says "the titles it saved are shown" for a pass that may have saved none. It becomes "any titles it saved
   are shown", in both of its sentences. Codex noted this without counting it; it is the same fault as CX-1.

**Loosening.** Three answers are findings and describe the rows' intended behaviour: backlog #974 waits for a build that
took the page during a pass whose calls are spent, and backlog #975 gives the child a duration in place of a clock time.

**Not verified by this half, owed by round 3 (Claude):** every report shape against the code that prints it; an exception
after the pass; the lock's release on every path; zero, negative and huge durations and a child that starts slowly; two
breaks per case; mutations 150 to 156 one by one.
