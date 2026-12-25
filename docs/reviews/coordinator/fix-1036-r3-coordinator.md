# Backlog #1036 (the one-pass task reader): round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: false
subject: fix-1036
halves:
  codex: gap
  claude: ran
findings:
  - {id: CL-1, severity: Low, aim: deliverable, fix_induced: false, component: plan-landed, disposition: fixed, summary: "no case held that the list goes on after a range that is refused but readable"}
  - {id: CL-2, severity: Low, aim: deliverable, fix_induced: true, component: plan-landed, disposition: fixed, summary: "the plan note said descending where the rule is not ascending"}
```

REVIEW GAP: codex — alternation

Reviewed head: b9ac06b4cf4e56b03e5f460593e3f5a967f81a35.

Claude: CONVERGED, two nits. No wrong answer on a real subject or plan: 0 differences between the old and the new reader
over 8,404 distinct subjects on all refs, and the same `--landed` output over 251 plan files.

| Finding | Ruling | Evidence |
|---|---|---|
| CL-1 nit: a break that ends the list after a refused, readable range survives | FIXED | `Tasks 9-3, 5` and `Tasks 1-30, 5`, each naming 5, added to the "second dash" case. The coordinator applied both of the reviewer's breaks to a copy: each now turns exactly that one case red, beside a green control. |
| CL-2 nit: "descending" leaves out `Tasks 3-3` | FIXED | The plan note says "not ascending" in both places, as the docstring of `_ids_at` already did. |

After the reviewed head, two inputs were added to one case and two phrases of the plan note changed. No function was
touched, so the fixes are trivial. 1075/1075 cases pass and every anchor resolves once.

## The round 2 bet

It predicted nothing above Low, and nothing the round 1 fold caused. The first half held. The second did not: CL-2's
"two cases" sentence is the fold's, a wording slip on an invented subject.

## Thrashing

No. One finding of this round came from a fix, and none of round 2 did.
