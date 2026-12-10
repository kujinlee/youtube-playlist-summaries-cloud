# Round 2 — `comp-suite-s4-gate` — coordinator — Codex half; one BLOCKER: a declaration hides a visible section

```yaml
round: 2
fixes_nontrivial: true
subject: comp-suite-s4-gate
halves:
  claude: gap
  codex: ran
findings:
  - {id: X2-H1, severity: High, aim: deliverable, fix_induced: true, component: page-type-gate, disposition: fixed}
  - {id: X2-M1, severity: Medium, aim: deliverable, fix_induced: false, component: page-type-gate, disposition: fixed}
  - {id: X2-M2, severity: Medium, aim: deliverable, fix_induced: true, component: page-type-gate, disposition: fixed}
  - {id: X2-M3, severity: Medium, aim: deliverable, fix_induced: false, component: page-type-gate, disposition: declined}
```

REVIEW GAP: claude — alternation (round 2 runs one half; round 3 is Claude's).

**Subject:** `39e798b6`. Review: `docs/reviews/codex/comp-suite-s4-gate-r2-codex.md` (NOT CONVERGED).

**`disposition: fixed` records what the fold is briefed to do; it is true once that fold lands.**

- **X2-H1 (BLOCKER, caused by the round-1 fold).** Python's HTML parser reads `<![CDATA[><section class="needs">…` as one
  declaration; a browser ends it at the first `>` and shows the section. The fold stops asking the parser WHERE tags are. On
  every page but the goal tree, each literal `<section` in the source is read as a tag from that point, whatever surrounds it.
  A browser cannot open a section without those characters in the source, so context can no longer hide one.
- **The cost of that rule is a deliberate false red:** a section quoted unescaped in a comment, a script or a textarea is
  refused. Measured on the 86 tracked pages with a scratch copy of the rule, on Python 3.14 and 3.12: no page is hit.
- **X2-M1.** Python 3.12 and 3.14 disagree about a section inside `<textarea>`. Under the new rule both refuse it, stated as a
  bound. This answers the disagreement, not the reviewer's wish that the text should pass.
- **X2-M2 (caused by the round-1 fold).** Class names are split on HTML's ASCII whitespace only.
- **X2-M3** (declined; the reviewer calls it a blocker). A `--built` file holding only an inert button passes for the page it is
  named for. That check exists to catch an empty or misnamed file from our own page builders, not a forged one, and `--built`
  is run by hand. The fold states it as a bound.

**Thrashing or not?** This is the first round with findings caused by the previous fold. A second in this component, in round 3,
arms Phase 6.

**Next:** one fold, then round 3 (Claude).
