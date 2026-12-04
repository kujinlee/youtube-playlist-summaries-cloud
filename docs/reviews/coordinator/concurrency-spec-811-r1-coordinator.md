# Round 1 — `concurrency-spec-811` (backlog #811) — coordinator — both halves NOT CONVERGED; folded

```yaml
round: 1
fixes_nontrivial: true
subject: concurrency-spec-811
halves:
  codex: ran
  claude: ran
findings:
  - {id: X-F1, severity: Blocking, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
  - {id: X-F2, severity: High, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
  - {id: X-F3, severity: High, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
  - {id: X-F4, severity: High, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
  - {id: X-F5, severity: High, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
  - {id: X-F6, severity: High, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
  - {id: X-F7, severity: Medium, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
  - {id: X-F8, severity: Medium, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
  - {id: X-F9, severity: Medium, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
  - {id: C-H1, severity: High, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
  - {id: C-H2, severity: High, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
  - {id: C-H3, severity: High, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
  - {id: C-H4, severity: High, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
  - {id: C-H5, severity: High, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
  - {id: C-H6, severity: High, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
  - {id: C-M1, severity: Medium, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
  - {id: C-M2, severity: Medium, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
  - {id: C-M3, severity: Medium, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
  - {id: C-M4, severity: Medium, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
  - {id: C-L1, severity: Low, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
  - {id: C-L2, severity: Low, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
  - {id: C-L3, severity: Low, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
```

Subject: `docs/superpowers/specs/2026-12-03-concurrency-control-design.md` and its walkthrough page at `a0b08d66`.

- Codex half: `docs/reviews/codex/concurrency-spec-811-r1-codex.md` (findings 1-9, recorded here as X-F1..X-F9): 1 Blocking, 5 High, 3 Medium. NOT CONVERGED.
- Claude half: `docs/reviews/claude/concurrency-spec-811-r1-claude.md` (H1-H6, M1-M4, L1-L3): 6 High, 4 Medium, 3 Low. NOT CONVERGED.

Both halves found independently that a CI capacity gate keyed on the git command that sends a branch misses
`gh pr create` (X-F6, C-H1). The fold (a fresh agent, `79072072`) made the capacity gate the first slice, narrowed
tickets to declared exclusive resources, and re-ran the replay over a stated commit range. Coordinator decisions given
to the fold: the old Q3 and Q7 are mechanical and are decided in the spec (D1, D2), not put to the owner. None of the
22 findings is fix-induced: this is the first round.

## Dispositions

| Finding | Severity | Disposition |
|---|---|---|
| **X-F1** | Blocking | FIXED. window is the commit range `f9979fa0..a26af4c6` of single-parent squash commits; replay is a runnable block in Appendix A; re-run, every number replaced. The draft's `--since=2026-11-26` was time-of-day dependent |
| **X-F2** | High | FIXED. each row file carries its section and its cutover order; loader sorts by them, so byte equality is satisfiable |
| **X-F3** | High | FIXED. loader reads an old commit in either shape; history walk covers both paths; citation compatibility stated; named open risk with falsifier |
| **X-F4** | High | FIXED. P6 replaced by a whole-tree validation (filename, row number, section header, uniqueness), removed only with it; one `flock` for every ticket-store operation, raced self-test |
| **X-F5** | High | FIXED. `agent_id` on Edit/Write labelled NOT MEASURED; hook gated on a real-subagent probe of Edit, Write, Bash and a symlinked path; realpath on both sides; audit names its four sets |
| **X-F6** | High | FIXED. gate covers every CI-starting command; a reservation under `flock` closes the race in one clone; elsewhere bounded by layer 4 |
| **X-F7** | Medium | FIXED. "13 open sites" replaced by a stated grep (27 direct read lines) plus a NOT MEASURED complete list; 5 manifests added as a path-keyed place; `check-review-recorded.py` described correctly |
| **X-F8** | Medium | FIXED. each layer's coverage narrowed to what its falsifier observes |
| **X-F9** | Medium | FIXED. section 2.4 measures same-row pairs (6) and gives both columns; the tickets' "seven-pair ceiling" claim removed |
| **C-H1** | High | FIXED. as X6; the target PR's own run excluded from the count; a seeded `gh pr create --draft` case in the falsifier |
| **C-H2** | High | FIXED. capacity gate is now S1; spec section 8 and the page state what the backlog split would and would NOT have changed on 12-03 |
| **C-H3** | High | FIXED. as X2; the second (3-column) table is a section of the row store |
| **C-H4** | High | FIXED. tickets only for declared exclusive resources; ordinary files left to git; overlap symptom uses `git merge-tree` of the two heads |
| **C-H5** | High | FIXED. a ticket binds to the first `agent_id` that uses it; the pre-binding bound is stated |
| **C-H6** | High | FIXED. Q2 card and spec state which 2026-09-10 reasons option A keeps, defeats (the single rendered table on GitHub), and keeps only through new work (row history) |
| **C-M1** | Medium | FIXED. file write sets removed; description of today's briefs (deny lists) corrected |
| **C-M2** | Medium | FIXED. expiry never kills a working holder; liveness by last-seen, no awake coordinator needed; FAILS IF added |
| **C-M3** | Medium | FIXED. as X4 |
| **C-M4** | Medium | FIXED. `codex-review.py` and `check-schema-gates.sh` take their own resource |
| **C-L1** | Low | FIXED. old Q3 (log split) and Q7 (refuse vs warn) are DECIDED as D1 and D2; off the cards |
| **C-L2** | Low | FIXED. questions renumbered in page order (Q1..Q5); each option's text and consequence in the card body |
| **C-L3** | Low | FIXED. capacity table lists the master-push jobs and the `schema-gates` job |

Round 2: the Codex half (the Claude half is skipped by alternation). Bet in the decision log: no High.
