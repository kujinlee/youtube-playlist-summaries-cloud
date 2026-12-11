# Round 1 — `fix-476-unlinked-keys` — coordinator — both halves NOT CONVERGED; one redesign answers five findings

```yaml
round: 1
fixes_nontrivial: true
subject: fix-476-unlinked-keys
halves:
  claude: ran
  codex: ran
findings: [CX1-H1, CX1-H2, CX1-M1, CX1-M2, CL1-H1, CL1-M1, CL1-L1, CL1-L2, CL1-L3, CL1-L4]
```

**Subject:** `d74d3127f`. Reviews: `docs/reviews/codex/fix-476-unlinked-keys-r1-codex.md`, `docs/reviews/claude/fix-476-unlinked-keys-r1-claude.md`.

**One root cause, five findings.** The check reads one HTML text node at a time, while carrying a qualifier window
across every element. So it misses a key split across nodes (CX1-H1, `backlog <b>#</b>123`), lets a word in an earlier
paragraph or cell suppress a key (CX1-M1, CL1-H1, five real keys dropped: #350, #403, #400, #407, #168), and misjudges
a code span split by a node (CX1-M2, CL1-L3). **FIX (redesign):** build ONE string per block (p, li, td, th, dt, dd,
h1–h6, blockquote, div, tr, br, and the fragment's top level), where text inside a skipped element (`<a href>`, code,
pre, kbd, samp) is masked, and run the shared rule over that string. Cases: each reviewer's input, plus a key split
across two inline elements in ONE block that IS reported and a qualifier in the previous cell that does NOT suppress.

- **CX1-H2 (High) → DECLINED as a bound.** The shared `BARE` pattern stops at four digits, and the reference-namespace
  check depends on that. The highest backlog row is 941 and the highest PR is 739, so no key reaches five digits; the
  docstring states the bound.
- **CL1-M1 → FIXED as text:** the docstring says what is read. Hand-written pages from before the spec that have no
  fragment are not read; they are backlog #814's scope.
- **CL1-L1 → FIXED:** only an `<a>` with an `href` counts as a link.
- **CL1-L2 → FIXED:** an unclosed `style`, `script` or `title` is reported, like an unclosed `a` or `code`.
- **CL1-L4 → FIXED:** the window length and the strip pattern are imported from `check-reference-namespace.py`, not
  typed again (exported there as names if they are inline literals).

**Next:** a fresh Opus fold, then a round-2 Claude review (alternation).
