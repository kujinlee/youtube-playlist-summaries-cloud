# Round 2 — `fix-476-unlinked-keys` — coordinator — Claude NOT CONVERGED on one Medium the fold caused; fixed

```yaml
round: 2
fixes_nontrivial: true
subject: fix-476-unlinked-keys
halves:
  claude: ran
  codex: gap
findings: [R2-M1]
```

REVIEW GAP: codex — alternation (round 2 is the Claude half).

**Subject:** `d5952a8db`. Review: `docs/reviews/claude/fix-476-unlinked-keys-r2-claude.md`.

**Every round-1 finding is confirmed closed.** The reviewer tried to break each one with new inputs and could not. On the
real fragments, the five keys round 1 named as dropped are now reported.

- **R2-M1 (Medium, caused by the round-1 fold) → FIXED** in `f0f64481b`'s parent. The block list had no SVG text
  tags and no form labels, so `<svg><text>open</text><text>#12</text></svg>` became the one string `open#12` and
  the key went unreported. `svg`, `g`, `text`, `tspan`, `foreignobject`, `label`, `button`, `legend`, `fieldset` and
  `option` now end a block. A case drives three inputs, and a mutation that removes the line is killed by it.
  It changes nothing on today's 44 fragments (1125 keys before and after).
  **Bound kept and stated in the docstring:** two adjacent inline pills with no space between them
  (`<span>open</span><span>#12</span>`) still read as `open#12`. Joining inline elements with a space would break
  the round-1 case `backlog <b>#</b>123`. No fragment has that shape today.
- **The fold's choice that a word inside `<code>` or a link can qualify the key after it:** the reviewer judged it
  not a defect. It matches the Markdown rule, and blanking that text changes no finding.
- **`check-selftest-counts.py` red on `check-usage-pace.py`:** it reproduces only under that gate's parallel load,
  and this branch does not touch that script. Filed as backlog #942.

**Thrashing check:** one fix-induced finding (r2 from r1's fold). Phase 6 needs two consecutive rounds of them, so
it does not arm. Round 3 is a Codex re-check of the fold (alternation).
