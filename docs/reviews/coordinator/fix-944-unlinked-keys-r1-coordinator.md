# Round 1 — `fix-944-unlinked-keys` (backlog #944) — coordinator

```yaml
round: 1
fixes_nontrivial: false
subject: fix-944-unlinked-keys
halves:
  claude: ran
  codex: ran
findings:
  - {id: R1-CX-1, severity: Medium, aim: deliverable, fix_induced: false, component: unlinked-keys-reader, disposition: declined}
  - {id: R1-CX-2, severity: Low, aim: deliverable, fix_induced: false, component: unlinked-keys-reader, disposition: fixed}
  - {id: R1-CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: unlinked-keys-reader, disposition: fixed}
  - {id: R1-CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: unlinked-keys-reader, disposition: declined}
  - {id: R1-CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: unlinked-keys-reader, disposition: fixed}
```

Codex: CONVERGED (1 Medium, 1 Low). Claude: CONVERGED (1 Medium, 2 Low). Both ran the self-test (48/48), the
real tree byte-identical to `origin/master`, and the mutation slice (30/30 killed and attributed).

**Declined:**
- **R1-CX-1** — telling an opened child tag from a closing tag does not separate the cases: `#1<br>23` opens a
  child (`br` is void, a line break) and should stop, yet that rule would join it; `<font>#1</font>23` crosses a
  close tag a reader reads straight through. Only a tag-name list separates them, which rule 1 forbids. The
  R4-M1 behaviour and its stated bound stay.
- **R1-CL-L1** — a report-only line for a nested `<a>` is optional, and no such shape is in any fragment. Nothing filed.

**Fixed (wording plus one input added to an existing case):**
- **R1-CL-M1** — rule 2, the R4-M1 bound and the comment beside `ends` now state what the code does: the `#`'s own
  block is read first and wins whenever it yields a key; only when it holds no digit after the `#` does the
  reading run on across block ends, longest first. The converse is its own bound
  (`<td>#</td><td>1</td><td>2</td>` is `#12`), pinned as a third input of the R4-L1 case.
- **R1-CX-2** — the `&#10;` bound now says the count is taken only in the key's own decoded text segment:
  `<p>x&#10;#12</p>` is line 2, `<p>x&#10;<b>#12</b></p>` is line 1 (both run).
- **R1-CL-L2** — "the 44 fragments" in the R4-M1 bound is dated 2026-12-13.

Self-test 48/48; real-tree output byte-identical (1173 lines); mutation slice 30/30 killed, 30 attributed; anchors,
check-docs, fixture-variation and sweep-growth OK.
