# The nightly sweep's one slow mutation and two prices: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: sweep-red-reap
halves:
  codex: ran
  claude: ran
findings:
  - id: CL-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: sweep-costs notes
    disposition: fixed
    summary: "The two new price notes state wrong mutation counts: 499 for 530, 358 for 360, 336 for 338, and some control figures are slightly off."
```

Both halves read `f33709777` and both say CONVERGED. Codex has no finding, the Claude half one Minor.

**CL-1 holds, and its cause is known.** The coordinator's script left out every mutation whose name holds the word "control". With that fault removed it counts 530, 360 and 338, as the Claude half did.
The means move by 0.1 s at most, so the prices of 57 s and 27 s stand.
The notes take the corrected counts. Their control figures go: they came from all shards that held the script, not from the shards the sentence names.

**One repair of form.** The first line of the Claude half named the commit in words the recorder does not accept, because the brief did not give the exact form. The coordinator changed that line only.

FOLD: coordinator — the one finding names its fix, and the change is the figures of two notes in `scripts/sweep-costs.json`: no price, no code, no mutation

The next round is Codex's, on the notes alone.
