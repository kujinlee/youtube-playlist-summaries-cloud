# Round 4 — `plan-967-titles` (backlog #967 plan) — coordinator

```yaml
round: 4
fixes_nontrivial: true
subject: plan-967-titles
halves:
  claude: gap
  codex: ran
findings:
  - {id: R4-CX-H1, severity: High, aim: deliverable, fix_induced: true, component: titles-plan-bound, disposition: fixed}
  - {id: R4-CX-M1, severity: Medium, aim: deliverable, fix_induced: true, component: titles-plan-bound, disposition: fixed}
  - {id: R4-CX-M2, severity: Medium, aim: deliverable, fix_induced: true, component: titles-plan-bound, disposition: fixed}
  - {id: R4-CX-L1, severity: Low, aim: deliverable, fix_induced: false, component: titles-cache, disposition: fixed}
```

REVIEW GAP: claude — alternation (round 4 runs one half; Codex reviewed `88003d710`, the Phase 6 fold).

Codex: VERDICT CONVERGED under the round cap (no BLOCKER) — with 1 High, 2 Medium, 1 Low, three of them caused by
the redesign. **Round cap:** from this round findings are FILED unless a BLOCKER. R4-CX-H1 is traced by hand and
treated as blocker-grade for the deliverable: `read_pass` calls `end_pass` on EOF, which SIGKILLs the group before
`wait`, so a child that printed its report and closed stdout but has not exited returns −9 and the pass reads
`broken` — the success path itself (Codex: 100/100 in a probe). A plan whose main path reports every success as a
failure is not one to build, so the round cap does not file it.

**The pre-agreed retreat fired.** The Phase 6 review (`architecture-review-2026-12-15-transcript-titles-pass.md`)
fixed in advance: a redesign-caused defect in this component in the round after the fold → fall back to
command-line-only titling, asked of the owner. Asked: `docs/asks/2026-12-15-transcript-titles-retreat.md`
(A keep + fix [recommended], B retreat). The fold below is option A, done while the ask is open because it is
reversible; it does not presume the answer, and nothing is built from this plan until the ask is answered.

Fold (option A): on EOF wait for the child's exit within a short grace before `end_pass`; cap the bytes read from
the report pipe (over the cap → `broken`, then `end_pass`); state the cleanup bound the code enforces, including
the unreaped case; narrow "a page load never writes" to "never writes the title cache".
