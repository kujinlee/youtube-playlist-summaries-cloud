# Round 1 — `fix-847-goal-tree-tray` — coordinator

```yaml
round: 1
fixes_nontrivial: true
subject: fix-847-goal-tree-tray
halves:
  claude: ran
  codex: ran
findings:
  - {id: R1-H1, severity: HIGH, aim: deliverable, fix_induced: false, component: goal-tree-page, disposition: fixed}
  - {id: R1-M1, severity: MEDIUM, aim: deliverable, fix_induced: false, component: goal-tree-page, disposition: fixed}
  - {id: R1-M2, severity: MEDIUM, aim: deliverable, fix_induced: false, component: ask-answerer, disposition: filed}
  - {id: R1-L1, severity: LOW, aim: deliverable, fix_induced: false, component: goal-tree-page, disposition: fixed}
  - {id: R1-L2, severity: LOW, aim: deliverable, fix_induced: false, component: goal-tree-page, disposition: fixed}
  - {id: R1-L3, severity: LOW, aim: deliverable, fix_induced: false, component: goal-tree-page, disposition: fixed}
```

Subject `fdcffab1..1b4d1a74`. Halves: `docs/reviews/claude/fix-847-goal-tree-tray-r1-claude.md`,
`docs/reviews/codex/fix-847-goal-tree-tray-r1-codex.md`. Neither half found a BLOCKER. The splice is correct: on the real
page it is byte-identical to a whole compose, markers inside snapshot text are escaped, and every tray-less path shows
`#tray-missing`.

- **R1-H1** (Claude F1). The build still grows with the log: `page_fragment` runs `page_chrome.assert_wired` on the whole
  26.5 MB fragment (24-26 s of a 38.9 s `--page`; one run took 62.9 s under load, over the Refresh's 60 s). Fix: run it on
  the shell (0.18 s, same verdict), and add a case that the checked input does not grow with the timeline.
- **R1-M1** (Codex MEDIUM = Claude F3). A tray-less build leaves the previous sidecar fragment, or brief-compose's
  timeline-less shell, beside the new page. Fix: a tray-less build writes (or removes) the sidecar so it never describes
  another build.
- **R1-M2** (Claude F2) — FILED as backlog #851, not fixed here. It is in `ask_answerer.write_into_page`, another
  component: the answerer recomposes the whole 27 MB sidecar (75.4 s against 120 s, growing), and a Refresh overwrites the
  answer it wrote. It existed before this PR; this PR only makes the tray reachable again.
- **R1-L1** (Codex LOW). The byte-identity case compares against a compose of the sidecar the same build wrote, so with
  the split disabled it still passes. Fix: the reference is an independent whole compose of the page input.
- **R1-L2** (Claude F4). Nothing covers the seam-count branch: `!= 1` → `> 1` ships a page with no timeline and no
  warning. Fix: cases for zero and two seams, and a mutation.
- **R1-L3** (Claude F5). The splice rewrites the served file non-atomically after brief-compose wrote it. Fix: build the
  final page in a temp file and rename it into place once.
