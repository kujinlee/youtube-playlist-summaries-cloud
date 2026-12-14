# Round 1 — `subject-s3-gate` (backlog #475 slice S3) — coordinator

```yaml
round: 1
fixes_nontrivial: true
subject: subject-s3-gate
halves:
  claude: ran
  codex: ran
findings:
  - {id: R1-CX-H1, severity: High, aim: deliverable, fix_induced: false, component: page-types-backlinks, disposition: fixed}
  - {id: R1-CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: page-types-backlinks, disposition: fixed}
  - {id: R1-CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: page-types-subject, disposition: fixed}
  - {id: R1-CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: page-types-backlinks, disposition: fixed}
  - {id: R1-CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: page-types-docs, disposition: fixed}
  - {id: R1-CL-L4, severity: Low, aim: deliverable, fix_induced: false, component: page-types-output, disposition: fixed}
```

Codex: NOT CONVERGED (1 High). Claude: NOT CONVERGED (1 Medium, 4 Low). Claude ran both self-tests (78/78,
241/241), Task 5 Step 6's recipe (exit 0 both ways), killed all 11 new mutations by hand, and confirmed the
check-shipping-sets pin 423 -> 425 is exactly the two intended `_sibling` edges (gen-backlog-page, gen-goals-page).
Codex answered all four LOOSENING-CHECK lines "not a loosening".

**Folded in e8dae3ebe (one agent):**
- **R1-CX-H1** — a card is now only the element its generator draws (`CARD_ELEMENTS`: `article.item` on
  /backlog-table, `article.goal` / `div.goal` on /goals, quoted from the generators). Case 5.17 (Codex's exact
  input, plus a classed div and a classless article); two mutations (tag not asked, class not asked), both killed.
- **R1-CL-M1** — case 5.16 (link in the right card, outside `explained`); mutations for the `inside` clause and the
  class check, both killed.
- **R1-CL-L1** — case 5.5 gains a fragment declaring `goal:x`; one mutation, killed.
- **R1-CL-L2** — case 5.18 (`i7x` refused by the round trip; `<br class="explained">` is not a container); two
  mutations, killed. The six real non-node `goal-*` ids are `span.sid`, no longer cards after H1; the remaining
  case is stated as a BOUND in `_card_subject`'s docstring.
- **R1-CL-L3** — the plan's Task 5 BOUND, backlog row 475 and the checklists row say HEAD tracks no typed topic
  page (7 walkthroughs, 14 files with fragments), so part (b) on real pages runs over zero pages today.
- **R1-CL-L4** — the summary line and the "last line" comment corrected.

Self-test 81/81; anchors resolve; Step 6 recipe exit 0 both ways (fold agent). Round 2: Codex (alternation).
