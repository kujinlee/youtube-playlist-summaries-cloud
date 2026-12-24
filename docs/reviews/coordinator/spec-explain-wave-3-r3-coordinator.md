# Explain plugin wave 3 spec: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: spec-explain-wave-3
halves:
  codex: "GAP: alternation"
  claude: ran
findings:
  - id: CL-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: done-items
    disposition: fixed
    summary: "item 9 forbids every slug of this repository's features file and item 5 requires the word goal-tree, which is one of them"
  - id: CL-2
    severity: High
    aim: deliverable
    fix_induced: true
    component: cuts
    disposition: fixed
    summary: "Q3 does not say that a failed compose will replace a good page and clear its failure banner"
  - id: CL-3
    severity: Low
    aim: deliverable
    fix_induced: true
    component: cuts
    disposition: fixed
    summary: "the retry is described as unconditional and the code retries for one kind of failure only"
  - id: CL-4
    severity: Low
    aim: deliverable
    fix_induced: false
    component: cuts
    disposition: fixed
    summary: "more than one sentence of the page is false without the hook, and installed is not defined"
  - id: CL-5
    severity: Low
    aim: deliverable
    fix_induced: true
    component: done-items
    disposition: fixed
    summary: "item 10 sets aside a provenance line that is two elements, one of them holding the hook sentence"
  - id: CL-6
    severity: Low
    aim: deliverable
    fix_induced: false
    component: cuts
    disposition: fixed
    summary: "cut J behaviour 5 holds only from the project's top folder"
  - id: CL-7
    severity: Low
    aim: deliverable
    fix_induced: true
    component: cuts
    disposition: fixed
    summary: "cut L does not list its mutation manifest"
```

REVIEW GAP: codex — alternation (rounds 2 and later run one half; this round is Claude's)

Claude: NOT CONVERGED (2 MAJOR, 5 MINOR). It built the page in a scratch world and ran what it reports.

All seven are accepted. CL-2 matters most, since the owner would choose between Q3's options on a description that leaves out
their main difference: with A a good page is replaced and its failure banner is cleared, with A′ the old page and the banner stay.

Round 2's findings were fix-caused in `cuts` and in `done-items`, and so are CL-2, CL-3, CL-5 and CL-7 here. That is two
rounds running in the same two components, so the architecture review is owed before any fold. It is asked one question: why
does each fold of this spec write new untrue sentences about the code, and what form of spec would stop that?

REDESIGNED → spec-explain-wave-3-redesign
