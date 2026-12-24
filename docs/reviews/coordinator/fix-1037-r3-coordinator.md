# Backlog #1037 (the sweep alert run with no values): round 3 ruling, and the redesign (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: fix-1037
halves:
  codex: "GAP: alternation"
  claude: ran
findings:
  - {id: CL-1, severity: Low, aim: deliverable, fix_induced: true, component: sweep-red-alert, disposition: fixed, summary: "a run: continued on the next line keeps the ci.yml case green"}
  - {id: CL-2, severity: Low, aim: deliverable, fix_induced: true, component: sweep-red-alert, disposition: fixed, summary: "the reader's docstring says any other form reads as nothing, and a continued needs: does not"}
```

REVIEW GAP: codex — alternation

REDESIGNED → fix-1037-literal-r1

Reviewed head: e39d4a2e9ce6365ece768e71466bbfbcad966a1d.

Claude: NOT CONVERGED, 1 minor and 1 nit, both in `alert_wiring`. The refusal in `main` held in every round.

| Finding | Ruling |
|---|---|
| CL-1 minor: `run:` continued on the next line | FIXED by the redesign, which deletes the reader. No patch to it. |
| CL-2 nit: a false sentence in the reader's docstring | FIXED the same way. |

`fixed` above names what the redesign removes. It is not built at the commit that adds this file; the redesign's own
review (`fix-1037-literal`) judges it.

## Thrashing: yes

`alert_wiring` came from the round 1 fold. Both findings of round 2 and both of round 3 are in it, so two rounds in a row
have findings a fix brought in, in one component. By the reviewer's account CL-1's escape is as old as the reader (the
round 1 fold); round 2's fold closed the same continuation for `env:` and not for `run:`.

## The architecture review

`docs/reviews/architecture-review-2026-12-24-alert-wiring.md`: the findings of rounds 2 and 3 are one finding, a YAML
shape that GitHub reads one way and the reader another, and a reader of part of YAML has no last such shape. Its choice,
accepted: compare the alert step's 11 lines and the job's `needs:` with literals, and read no YAML. Of its 20 harmful
edits the reader misses 6 and the comparison 1, the job's own `if:`, a stated bound.

The price is accepted too: any edit of the step, harmless ones included, turns the case red until its literal is updated
in the same commit. The step has changed three times since 11-04, and not in the last 40 days.

## The round 2 bet: LOST

It said round 3 finds nothing in a line the round 2 fold changed. CL-2's sentence is that fold's.
