<!-- codex-review: model=gpt-6.1-terra -->

## Findings

**R3-H1 — SVG `<tspan>` boundaries hide visible keys.** The r2 fold treats every `<tspan>` as a block boundary, but a `<tspan>` can style part of a single SVG text label. Splitting a key across that boundary makes the checker miss it entirely:

```html
<svg><text>backlog #<tspan>123</tspan></text></svg>
```

Output from `unlinked_keys`: `[]`

The reader sees `backlog #123`, but the checker reports no key. This regression was introduced by adding `tspan` to `BLOCK`.

The requested checks completed: self-test **37/37 passed**, the report exited 0 with **1,125 findings in 44 fragments**, and the mutation run killed **19/19 mutations**.

VERDICT: NOT CONVERGED
