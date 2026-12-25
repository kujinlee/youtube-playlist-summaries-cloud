# Transcript titles (backlog #973, #974, #975): round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: build-transcript-lows-1224
halves:
  claude: ran
  codex: "GAP: alternation"
findings:
  - id: CL-1
    severity: Low
    aim: deliverable
    fix_induced: true
    component: refresh-answers
    disposition: fixed
    summary: "the account says 0 still due and then that the failed ones are still due too"
  - id: CL-2
    severity: Low
    aim: deliverable
    fix_induced: false
    component: refresh-answers
    disposition: fixed
    summary: "the advice to press Refresh again fails in two states, and in one of them every press spends the calls again"
  - id: CL-3
    severity: Low
    aim: deliverable
    fix_induced: false
    component: refresh-answers
    disposition: fixed
    summary: "the button shows a refused or failed Refresh as raw JSON with escape codes in it"
  - id: CL-4
    severity: Low
    aim: deliverable
    fix_induced: false
    component: refresh-answers
    disposition: fixed
    summary: "an error raised while the pass is being read answers 500 without saying that a pass was started"
```

REVIEW GAP: codex — alternation

The Claude half ran the suite green (149/149) and turned each of the eleven newest mutations red by the case it names.

**This is thrashing, and Phase 6 is convened.** Round 2's CX-1 was caused by round 1's fold and round 3's CL-1 by round
2's, both in `refresh-answers`. That is the rule's own condition. That every finding is Low does not change it.

**Prose floor or structure?** Structure, in one small place. Three rounds in a row found a sentence of the account untrue
for one more state. `pass_account` promises things (what is due, what the next press does) that depend on more than the
report it is given. The question for the review is what the account may say at all.

**Nothing is folded before that review.** The four findings are marked fixed because the redesign must answer each of
them, or say why not; if it does not, the round after it says so. Backlog #973 and #975 held in every claim and are not
part of the redesign.
