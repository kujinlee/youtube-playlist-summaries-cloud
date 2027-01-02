# Explain plugin wave 5, the plan: round 2 ruling (coordinator)

REVIEW GAP: claude — alternation

```yaml
round: 2
fixes_nontrivial: true
subject: explain-w5-plan
halves:
  claude: gap
  codex: ran
findings:
  - id: CX2-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: Task 4
    disposition: fixed
    summary: "No case requires the conventions page to say that the newest commit of a pull request number wins, which spec section 9, CX4-4 promises."
  - id: CX2-2
    severity: Major
    aim: harness
    fix_induced: true
    component: sweep price
    disposition: fixed
    summary: "The way out of raising SHARD_CEILING leaves out the capacity table and its assertion, so the capacity gate would go red."
  - id: CX2-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: Task 6
    disposition: fixed
    summary: "A data-file case expects a node of this repository, so it fails in a right used world where the plan wants it to run."
  - id: CX2-4
    severity: Major
    aim: deliverable
    fix_induced: true
    component: Task 3
    disposition: fixed
    summary: "The widened header pattern takes ordinary words for a claim: 'the —' and 'none' at the end of a line both match."
  - id: CX2-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: slice map
    disposition: fixed
    summary: "The slice map says 'merged first' for two tasks that it also lets share a pull request."
```

Codex says NOT CONVERGED. All five findings are accepted; "fixed" means that the fold which follows makes the change.

**What I read myself.** `scripts/ci-capacity.json` holds 146, and the suite of `scripts/ci-capacity.py` asserts 146. The suite of
`scripts/gen-goals-page.py` filters the real data file's roots by `stable-blob-addressing` and requires at least one. The plan's
pattern accepts a bare word before an em dash or a line end. Spec CX4-4 says "The conventions page says so".

**How each is settled**

- **CX2-4.** A bare slug counts as a claim only where the header's own next part follows it, `— **ADR:**`. That is the form spec
  R10 names ("no backticks"). A line with neither backticks nor an `ADR:` part is not promised by the spec and stays unread.
- **CX2-2.** The plan names what moves by the gate that finds it, not by a list written from memory.
- **CX2-3.** The expectation comes from the world's own data file; the NOT RUN cases stay as they are.

**The bet is lost** (at most two Majors; there are four). Two of them, CX2-2 and CX2-4, are in lines that round 1's fold wrote.
The bet said that the targets are then looked at as a whole. Neither of the two is in a target, but Codex did not finish the
clause audit and ran few trials, so that look is still owed. Round 3 is the Claude half, and its first claim is that whole look:
each clause of G1 to G8 against its target, with the trials Codex lists under *Not checked*.

**Thrashing or prose floor?** Not armed: this is the first round with findings caused by a fold, and the two are in different
components.
