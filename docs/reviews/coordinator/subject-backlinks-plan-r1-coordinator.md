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

## Fold of round 1

Plan line refs are to `docs/superpowers/plans/2026-12-12-explainer-subject-backlinks.md` after the fold.

| Finding | What changed |
|---|---|
| R1-CX-H1 = R1-CL-A1 | Decision 5 restated: delivery is AFTER MERGE (regen-pages builds `origin/master`) (L91–L104). Task 2 Step 3's delivery sentence states it, no rebuild instruction (L297). Task 4 Step 3 builds both pages from HEAD and from the fork point (`git worktree add --detach`) with `--out` into a temp dir (L450–L457). Task 5 Step 3 builds all four generated pages from HEAD into `$T` and runs `--built "$T"` (L531–L540). S2 BOUNDS 1 and 3 rewritten (L467–L478). Task 6 FAILS IF uses the HEAD build. `~/explainers` is never read. |
| R1-CX-H2 + R1-CL-M2 | OPEN QUESTION 1 answered option C (L111–L124). New Task 2b: `subject_line_html` + `with_subject_line` in brief-compose, the line drawn into the topic page only and never into the fragment. Hrefs come only from `page_markup.key_link`. Cases 2b.1–2b.9, 4 mutations, pin 199 (L306–L364). `explainer-serve.py` not edited. Task 6 drops it from row 475's Touches cell. Self-review row added (L591). |
| R1-CX-H3 | Direct attachment-boundary cases 3.9 (L395) and 4.8 (L444) feed backlog, PR and concept keys straight into `attach_explainers`. Both kind-blind mutations now name them (L405, L460). |
| R1-CX-M1 | The measured table's commands were rewritten with the literal pattern, re-run at d8cad635e and their outputs recorded. The placeholder `F` is explained (L44–L66). |
| R1-CX-M2 | Byte-identity is whole-page. The `.explained` CSS rule is emitted only when a card carries a link (L128, L383, L429). Cases 3.1/3.10 (L387, L396) and 4.1 (L437) are whole-page. An unconditional-emit mutation was added in each generator. |
| R1-CL-M1 | `snapshot` is left unchanged. A separate `fragment_texts(repo, rev)` reader is called only on HEAD (L495–L508). Case 5.15 (L526) and an 11th mutation were added. Pin 81 (L541–L543). |
| R1-CL-L1 | Case 1.12's pages declare page-type topic (L228). |
| R1-CL-L2 | The tech stack names each suite's real case helper (L31). Each Step 1 names its helper (L346, L398, L446, L529). |
| R1-CL-L3 | `~/explainers` is a symlink to the main checkout's `docs/explainers`: counted once, totals re-derived (163 html: 104 pages, 59 fragments) (L56, L67–L69). |
| R1-CL-L4 | Decision 8: a bare node stays bare, and `is_bare` is not edited (L105). Case 4.3 is expanded (L439). |
| R1-CL-L5 | `subject_pages` skips the generated pages by name (L207). Case 1.15 (L231) and its mutation were added. Pin 131 (L240). |

Adapted rather than literal:
- The ruling's `/backlog#…` is what `key_link` really emits: `/backlog-table#i<N>`.
- The PR href needs `origin_repo`. With no GitHub origin the subject is drawn as plain text.
- `concept` draws no line.
- `--built` needs all four generated pages, because `built_pages` refuses a partial directory. The ruling names only the two home pages.
