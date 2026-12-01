# Round 1 — `agenda-collapse` — coordinator — one defect (found by both halves) fixed, one Low fixed

Subject: PR #669, branch `agenda-history-collapsed`: the goal-tree page's earlier-agenda history folds under ONE closed
`<details>` titled "Earlier agendas (N), newest first" (owner 11-30).

- Codex: `docs/reviews/codex/agenda-collapse-r1-codex.md`. 1 Medium (C1). NOT CONVERGED.
- Claude: `docs/reviews/claude/agenda-collapse-r1-claude.md`. 2 Low (L1, L2). CONVERGED.

C1 and L2 are one defect, recorded once per half with the same fix.

```yaml
round: 1
fixes_nontrivial: true
subject: agenda-collapse
halves:
  codex: ran
  claude: ran
findings:
  - {id: C1, severity: Medium, aim: instrument, fix_induced: false, component: agenda-history-case, disposition: fixed}
  - {id: L1, severity: Low, aim: instrument, fix_induced: false, component: agenda-history-mutations, disposition: fixed}
  - {id: L2, severity: Low, aim: instrument, fix_induced: false, component: agenda-history-case, disposition: fixed}
```

**C1 / L2 (Medium): the case tested a substring, not the nesting.** With the wrapper closed after the first row, the
final row and the closing tag still produce `</details></details>`, so the named case passed while the last rows sat
outside the wrapper; only `page_markup.require_subset` raising took the suite down, unnamed. Fixed: the case walks the
`<details>` tags as a stack (`_hist_nested`) and asserts every row opens inside the wrapper and every tag closes. A new
mutation (the wrapper closed after the first row) is killed by the named case; the control — the old case under the
same mutation — is not failed by name. Pin 583 -> 584.

**L1 (Low): a mutation anchored on a comment.** The re-bound "page omits the earlier agendas" mutation anchored on
`if hist:` plus the following comment line, so rewording the comment would unbind it. Fixed: the comment moved above
`if hist:` and the anchor is `if hist:` plus the wrapper's `parts.append`, same intent; killed by its named case.

All three touched mutations were killed by hand on a `git archive HEAD` copy with the fold laid over it.
