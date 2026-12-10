# Round 1 — `fix-886-ask-mark` — coordinator — ⟳ NOT CONVERGED (a stale side fragment can still be recomposed)

```yaml
round: 1
fixes_nontrivial: true
subject: fix-886-ask-mark
halves:
  codex: ran
  claude: ran
findings:
  - {id: X-H1, severity: High, aim: deliverable, fix_induced: false, component: side-fragment, disposition: fixed}
  - {id: X-M2, severity: Medium, aim: deliverable, fix_induced: false, component: mark, disposition: no_change}
  - {id: CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: mark, disposition: fixed}
  - {id: CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: backlog-row, disposition: fixed}
```

Both halves reviewed head `5511ea28`. **Claude: CONVERGED** — the real generators plus the real ask path answered on all
three pages with 0 composer calls; the control (mark stripped) recomposed (57.6 s on the backlog table); hostile titles
keep the mark readable or are refused; the 5 mutations each die by their named case; the shipping-sets pin gained exactly
the three edges. **Codex: NOT CONVERGED.** The halves disagree on X-H1; per the house rule, trust the finding until traced.

- **X-H1 (Codex), `gen-backlog-page.py:4488`, `gen-features-page.py:2345`, `gen-goals-page.py:1759`.** Normal generation
  writes the marked fragment to a temporary file and deletes it: the `.html` is updated but `<page>.fragment.html` is not.
  An unmarked side fragment left from before the fix is what `ask_answerer.write_into_page()` reads (`ask_answerer.py:752`),
  so the page is still recomposed. Claude's run started from a fresh folder, where no stale side file exists. Fix: trace it;
  if real, the generators write (or refresh) the side fragment, with a case that seeds a stale unmarked one.
- **X-M2 (Codex), `ask_answerer.py:701-705`.** The mark is forgeable: a hand-written page carrying it is never recomposed.
  NO CHANGE: this is backlog #851's design, the pages are local and owner-written, and Claude measured the only effect as
  the answer staying in the panel.
- **CL-L1** the helper's docstring says it is "the ONE place the head is written", but goal-tree writes its own — make
  goal-tree call it, or narrow the docstring; **CL-L2** backlog #886's row is not marked fixed.
