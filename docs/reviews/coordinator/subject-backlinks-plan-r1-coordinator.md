# Round 1 — `subject-backlinks-plan` — coordinator — ❌ NOT CONVERGED (both halves)

```yaml
round: 1
fixes_nontrivial: true
subject: subject-backlinks-plan
halves:
  codex: ran
  claude: ran
findings: [R1-CX-H1, R1-CX-H2, R1-CX-H3, R1-CX-M1, R1-CX-M2, R1-CL-A1, R1-CL-M1, R1-CL-M2, R1-CL-L1, R1-CL-L2, R1-CL-L3, R1-CL-L4, R1-CL-L5]
```

Plan `docs/superpowers/plans/2026-12-12-explainer-subject-backlinks.md` at 2a03bba71. Codex: 3 High, 2 Medium.
Claude: 1 High, 2 Medium, 5 Low. The two halves found the same High independently.

## Rulings (all ACCEPTED; the fold applies them)

| Finding | Ruling |
|---|---|
| R1-CX-H1 = R1-CL-A1 | **Accept.** `regen-pages.py` builds from a fresh `origin/master` clone (backlog #408), so Decision 5 is false: a home page gains a link only after the topic page MERGES. Restate Decision 5 and Task 2's delivery step that way. The gate's real-repo `--built` check must build the two home pages from HEAD into a temp directory, never read `~/explainers` (the main checkout's folder). Task 4's real-page check runs after S2's code is on the branch, against HEAD. |
| R1-CX-H2 + R1-CL-M2 | **Accept — option A is withdrawn.** Spec §2 and the topic-page row (spec:137) say a topic page links out to its declared subject; backlog #475 owns it. **Option C, the composer writes it:** `brief-compose.py` already validates the subject (Task 2), so it renders a visible link block from the meta: backlog row → `/backlog#…`, PR → GitHub PR URL, node → `/goals#goal-<slug>`, the same targets `key_link` uses. Add a task and a failing case for each subject form. `explainer-serve.py` stays untouched; say so in the row's touched files. |
| R1-CX-H3 | **Accept.** Add a direct adversarial case that feeds `attach_explainers` a `found` map carrying BOTH a backlog key and a `PR #7` key, so the by-number mutation is reachable; keep the end-to-end case too. |
| R1-CX-M1 | **Accept.** Write the counting commands with the real pattern, re-run them, and record their output. |
| R1-CX-M2 | **Accept.** Emit the CSS rule only when a card carries a back-link, and test that the WHOLE page is byte-identical when no subject page exists. |
| R1-CL-M1 | **Accept.** Leave `snapshot` alone (it is also called on the fork point, check-page-types.py:436/:450); add a separate fragment reader. |
| R1-CL-L1 | **Accept.** Case 1.12's fixture declares `page-type topic` on pages A–E. |
| R1-CL-L2 | **Accept.** Name each suite's real helper signature (brief-compose `case(name, ok, detail)`, gen-backlog-page `case(name, fn)`). |
| R1-CL-L3 | **Accept.** `~/explainers` is a symlink to the main checkout's `docs/explainers`; count it once and re-derive the totals. |
| R1-CL-L4 | **Accept: decide explicitly.** A node with a topic page and no other content stays bare (`is_bare` is about the node's own content); the back-link renders and does not un-bare it. State it, with a case. |
| R1-CL-L5 | **Accept.** The subject reader skips the generated home pages by name. |

Round 2 alternates to **Codex**; `REVIEW GAP: claude — alternation` will be recorded there.
