# Round 1 — `subject-s2-backlinks` (backlog #475 slice S2) — coordinator

```yaml
round: 1
fixes_nontrivial: true
subject: subject-s2-backlinks
halves:
  claude: ran
  codex: ran
findings:
  - {id: CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: page-markup-subject-pages, disposition: fixed}
  - {id: CX-L1, severity: Low, aim: deliverable, fix_induced: false, component: page-markup-subject-pages, disposition: fixed}
  - {id: CL-F1, severity: Low, aim: deliverable, fix_induced: false, component: page-markup-subject-pages, disposition: fixed}
  - {id: CL-F2, severity: Low, aim: deliverable, fix_induced: false, component: backlog-explained-links, disposition: fixed}
  - {id: CL-F3, severity: Low, aim: deliverable, fix_induced: false, component: page-markup-mutations, disposition: fixed}
  - {id: CL-F4, severity: Low, aim: deliverable, fix_induced: false, component: page-markup-mutations, disposition: fixed}
  - {id: CL-F5, severity: Low, aim: deliverable, fix_induced: false, component: page-markup-title, disposition: fixed}
```

Codex: NOT CONVERGED (1 Medium, 1 Low). Claude: CONVERGED (5 Low). Both ran all three self-tests (309/264/104);
Claude ran the page_markup (138/138) and gen-goals-page (47/47) mutation sweeps. Both confirmed case 1.17's
re-shaped mutation dies for the clause it names (known defect (b): not a finding). Neither refuted the masked
two-build diff.

**Plan for the r1 fold (one agent):**
- **CX-M1** — `subject_pages` reads a page whole, no bound: a huge or sparse `*.html` can kill a home-page build.
  Bound the read (refuse past a cap with a note, like the FIFO refusal); a case with an over-cap file.
- **CX-L1 = CL-F1** — the fstat refusal's note says "so it is not opened" where the file WAS opened: its own text.
- **CL-F2** — a subject page whose file name `key_link` refuses is drawn as plain text with no warning: warn.
- **CL-F3** — the regular-file mutation still says "(and blocks)": rename (two-file edit with its case label).
- **CL-F4** — no manifest entry for removing `O_NONBLOCK` (case 1.18 kills it by hand) or for leaking the
  refused descriptor (no case observes it): add both, with a case that observes the close.
- **CL-F5** (inherited from S1) — the size bound covers `page_title`'s unbounded read too; an SVG `<title>` taken
  as the page title when the head has none: fold if the head-scoped read is small, else file it.
